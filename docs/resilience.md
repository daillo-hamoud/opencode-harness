# Resilience

## Layered model

Failures are handled in layers rather than one retry loop:

```text
Orchestrator
  -> Circuit breaker
    -> Retry
      -> Timeout
        -> Fallback
```

Each dependency gets its own breaker: provider, model, region, or tool
endpoint. Retries happen inside the breaker, not around it.

## Circuit breaker for delegation

A circuit breaker in a system prompt is a suggestion, not a breaker. Delegation
caps are therefore enforced in a plugin keyed by session.

Reference defaults per session or milestone orchestrator instance:

| Budget | Default |
| --- | --- |
| Total delegations per session / milestone | 20 |
| Delegations to one agent per session / milestone | 8 |
| Resumes of known child sessions | 12 |

Resuming a known child does not consume the normal spawn count, because the
work is already inside that session. It still consumes the resume cap. In
long-horizon `milestone-team` runs, handing off to a fresh
`project-orchestrator` between milestones resets working context cleanly via
structured artifacts instead of stretching one session to 50+ delegations.

When a cap is crossed, the guard blocks the tool call with a clear message:

- do not call the same agent again in this session
- verify existing output first
- resume the unfinished session instead of spawning a new one
- hand off to a fresh milestone orchestrator or summarize and stop if no
  progress is possible

The guard is fail-open for internal errors: a bug in the guard should not block
all work. The prompt also states the budget so the model does not treat the cap
as a surprise.

## Loop guard and stall detection

Long-running autonomy can fail in two ways: infinite iteration and repeated
attempts that make no real progress (including minor flag or wording tweaks).

The harness uses:

- **Iteration bound:** default maximum eight loop turns.
- **Stall and zero-progress detector:** combine three signals:
  1. normalized tool-call argument hashing (three identical calls in a short
     window trigger a warning),
  2. repository state diff hashing (`git status` / `git diff` unchanged across
     consecutive implementation turns), and
  3. normalized failure signatures (two identical verification errors stop the
     loop).
- **Explicit exit:** `DONE` requires verify success; `BLOCKED` requires a
  concrete blocker description.
- **State file:** loop state is stored as structured JSON on disk, not only in
  model prose.

## Model failover

Provider failures are common: quota exhaustion, delisted models, hangs, and
authentication or gateway errors. A model router plugin observes retry events,
classifies failures, and cools down failing models or providers in a state
file.

Routing strategy:

1. Prefer the same model ID on another provider when available.
2. Otherwise choose the highest-tier alive model.
3. Prefer the same provider when capability is equal.
4. Skip paid providers unless explicitly allowed.
5. Never override a model the user chose manually; pin manual choices for the
   session.

The ladder is a JSON file with model IDs, estimated tiers, and tags. Tiers are
estimates for ordering, not claims of measured truth. The plugin reloads the
ladder on restart.

## Tool routing and fallback

When the harness provides MCP tools, shell workarounds such as `curl`, `wget`,
or `git clone` bypass those tools. A tool router detects command-position
bypasses while ignoring comments, heredoc data, quoted text, and argument-only
mentions.

If MCP tools are unavailable, the tool router should fail open so the shell
remains usable as a fallback. Health is measured after calls rather than
guessed from configuration alone.

## Permission and environment safety

### Destructive command policy

Permission rules use last-match-wins semantics. Define broad allow rules first,
then narrow ask rules, then explicit deny rules for irreversible damage.

- `ask` for reversible but risky commands: `sudo`, package managers, service
  managers, recursive removal, force push.
- `deny` for irreversible targets: formatting disks, writing to block devices,
  deleting the filesystem root.

Glob rules alone are Layer 1 only: flag reordering (`rm -fr` vs `rm -rf`),
subshells, or alternative commands (`find -delete`) can bypass naive patterns.
Pair static rules with a `destructive-permissions` plugin hook that parses and
normalizes shell commands before execution.

A subtle trap: an agent's own permission block can override the top-level
policy. A guard plugin transforms agent permissions so destructive shell rules
still apply to every agent.

### Secret and environment protection

A dedicated hook blocks reading real environment files and commands that dump
or exfiltrate secrets:

- path segments exactly matching `.env` and variants
- direct reads, uploads, and command substitutions involving those files
- environment dumping commands such as `printenv`, `env`, or `set`
- reading protected vault paths

The matcher is tested against a positive and negative corpus so it does not
produce false positives on ordinary filenames while still catching real
exfiltration paths.

### Tool call normalization

Defense in depth requires matching the real tool name and input shape, not
guessing legacy names. Hooks run in a fixed registration order. Document that
order because the first blocking hook wins.

## Failure signals

Breakers and guards can be triggered by:

- error rate: a large share of failures in a sliding window
- cost velocity: spend per hour above a cap
- repeated calls: the same tool and arguments looping
- no progress: step counter rises without state change
- latency: p95 above a multiple of baseline

## Degradation and escalation

- Label degraded roles visibly: `[DEGRADED: role]`.
- Allow at most one degraded role before asking for arbitration.
- A subtask that fails verification twice is not retried a third time blindly.
- Contradicting worker results beyond supplied context stop the run.
- A required scope change in the plan goes back to the user or owner.

## Testing resilience

Each guard should have:

- positive cases that must be blocked or capped
- negative cases that must pass unchanged
- a failure-mode test: internal guard error behavior
- a selftest or gate entry so regressions are visible
