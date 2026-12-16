# Orchestration

## Single-loop-first

The default mode is one strong loop that can inspect, edit, run commands, and
verify. Delegation is not a ritual. Spawn a subagent only when at least one of
these benefits is real:

1. **Independent parallel work:** two or more non-overlapping subtasks can run
   at the same time.
2. **Context isolation:** exploring a very large repository or running a large
   autonomous build would flood the main context.
3. **Mandatory independent judgment:** a separate reviewer, tester, or security
   agent must evaluate the result.
4. **Code wins over debate:** two or three competing implementations can be
   tested in separate worktrees and judged by results.

For a small task in one to three files, act directly and verify.

## Routing pipeline

1. **Coverage pre-check.** Identify the domain agent and skill. If no agent or
   skill covers the task, build or research the capability first.
2. **Keyword fast path.** Common task categories map deterministically to an
   agent and skill pipeline with zero model calls.
3. **LLM fallback.** If no keyword matches, run a short research step and then
   route explicitly.
4. **Research depth.** Use no external research for stable facts or trivial
   edits; use one quick source for a point fact; use parallel multi-source
   research for travel, market, science, or broad comparisons.
5. **Model policy.** Choose the configured model whose capability matches the
   task. Do not override the model of a delegated agent unless explicitly
   requested.

## Pipeline selection

Use the smallest pipeline that can satisfy the task while keeping gates:

| Task shape | Typical pipeline |
| --- | --- |
| One file, known design | `code-writer` -> `reviewer` -> `tester` |
| One to three files, known design | `architect` -> `code-writer` -> `reviewer` -> `tester` |
| Multi-file feature | `researcher` -> `architect` -> `code-writer` -> `reviewer` -> `tester` |
| Large or unfamiliar feature | add `planner` before implementation |
| Unknown bug | `openclaw` or explorer -> `debugger` -> `code-writer` -> `reviewer` -> `tester` |
| Known bug | `code-writer` -> `reviewer` -> `tester` |
| Test-driven new feature | `researcher` -> `architect` -> `planner` -> `tdd-guide` -> `code-writer` -> `tester` |
| Security-sensitive feature | normal pipeline -> `security` -> `tester`; stop if security fails |

`planner` is added only when scope exceeds a few files or the execution order
is ambiguous. `researcher` is omitted when the design is already known.

## Delegation contract

Every worker prompt has four fields:

| Field | Content |
| --- | --- |
| `SUBTASK` | One line describing the single job |
| `INPUTS` | Complete inline context; the worker sees nothing else |
| `ACCEPTANCE CRITERIA` | Numbered checks; output fails if any check fails |
| `OUTPUT FORMAT` | Exact expected structure |

Rules:

- The worker does only its subtask and does not expand scope.
- If an input is missing, write `INPUT GAP` at the top and continue with what
  is available.
- A fix goes into a new brief that names the failed criterion. Do not hand
  patch a substantive failure by replying to the old prompt.
- Do not treat an empty subagent output as success. Retry once with the same
  session, then mark the role degraded and report it.

## Topologies

### Sequential

`A -> B -> C` when each step depends on the previous output.

### Parallel fan-out

Launch independent subagents in one batch. Keep batches bounded, for example
up to five agents. Parallel batches reduce latency without increasing total
tokens much.

### Hybrid

Sequential at the top, parallel leaves. Example: `architect` -> `planner` ->
parallel `code-writer` and documentation lookup.

### One builder, one judge

Two roles minimum for critical output: a producer and a separate verifier. The
agent that finds a defect is not the agent that declares it fixed.

### Worktree isolation

When multiple agents edit code concurrently, give each agent its own Git
worktree. Verify the deliverable inside its worktree, integrate only after
verification, and remove the worktree only after integration is confirmed.

### Session reuse

For a review, fix, re-review loop, resume the existing child session so it
keeps its context and decisions. Start a cold session only when the role
changes or the context is contaminated.

## Autonomous loop contract

A one-prompt autonomous task can start a loop controller with:

- goal and working directory
- deterministic verify command
- optional hidden oracle command
- maximum iterations, default around eight

The loop controller stores structured JSON state. It refuses `DONE` until:

1. the assistant emits the completion promise, and
2. the verify command exits 0.

The hidden oracle is not shown to the model. Only its exit code and a digest
are stored; its full output goes to a private log outside the workspace. This
prevents a model from weakening an assertion it can read.

Limits:

- iteration cap
- identical-failure stall breaker; two identical failures stop the loop
- explicit `BLOCKED` exit path
- privacy mode respected; no disk writes in private sessions

## Budgets and circuit breaker

Delegation limits are enforced by a plugin keyed by session:

- total delegation cap, reference default 50 per session
- per-agent cap, reference default 20 per session
- session resume cap, reference default 20

Resuming a known child session does not consume the normal spawn budget, but it
counts against the resume cap. Once the spawn budget is exhausted, resume an
existing session with unfinished work instead of spawning a new one.

At the frame step, state the expected delegation budget. If the budget is
exceeded, announce the extra cost; do not exceed it silently.

## Escalation and cross-check

Worker response statuses are:

`PASS | FAIL | NEEDS_REVISION | ESCALATE | NEEDS_CROSS_CHECK`

An escalation is a capability boundary, not a task failure. Apply the coverage
pre-check to the specific subtask, route it to a more capable agent or build the
missing skill, then resume the run from where it stopped.

Cross-checks are targeted and mediated by the orchestrator: one agent asks a
precise question about another agent, the orchestrator relays only that
question, and injects the answer back. No direct agent-to-agent mesh. Cap
cross-checks per run, for example two.

## Degradation

If a role cannot run because of quota, breaker saturation, or a missing tool,
do the work locally only when safe and label the section and result
`[DEGRADED: role]`. Only one role may be degraded silently; two missing roles
means the team is no longer operational, so stop and ask for arbitration.
