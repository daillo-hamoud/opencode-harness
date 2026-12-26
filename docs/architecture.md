# Architecture

## Design goals

The harness wraps a capable model with structure that makes long-running work
predictable:

- **Small default pipeline.** Direct execution for small tasks; more roles only
  when scope, isolation, or independent verification requires them.
- **Bounded autonomy.** Loops have iteration limits, stall detection, and real
  verification before completion.
- **Independent judgment.** Producers and judges are different agents.
- **Mechanical guarantees.** Important policies become hooks, permission rules,
  or gate commands.
- **Lean memory.** A compact index and computed bootstrap replace large static
  context dumps.
- **Explicit failure handling.** Failures are classified, contained, visibly
  labelled, and escalated when needed.

## Component map

```text
opencode config/
  AGENTS.md                  global protocol and invariants
  opencode.jsonc             providers, permissions, agents, MCP servers
  agents/                    primary and subagent definitions in Markdown
  skills/                    reusable procedural workflows
  plugins/                   hook facades loaded by the runtime
  plugin-libs/               implementation modules behind plugin facades
  scripts/                   deterministic checks, eval runner, loop controller
  gates.json                 registry of mechanical checks
  commands/                  slash command entry points
  evals/                     mechanical eval case definitions
  memory/                    episodic, semantic, and procedural memory
```

Runtime state lives outside the config tree, for example under a user state
directory such as `~/.opencode-state/`. Large runtime data, session databases,
credentials, project files, and generated artifacts stay out of the code tree.

## Layers

### 1. Interface and orchestration

The primary orchestrator receives the request. It frames the deliverable and
acceptance criteria, loads only the minimal required context, and decides
whether to act directly or delegate.

The orchestrator is the only role responsible for the final answer. Subagents
return structured results; they do not address the end user directly.

### 2. Routing and skill selection

Routing has three levels:

1. A deterministic fast path maps common task keywords to an agent and skill
   pipeline.
2. If no keyword matches, a lightweight research step clarifies the domain and
   then routing resumes.
3. Before delegation, the router checks whether a dedicated domain agent or a
   skill covering at least most of the task exists. If coverage is missing, the
   harness gathers references or builds the missing capability instead of
   silently falling back to a generic agent.

Skills are checked for coverage, required tools, and freshness. A stale or
incomplete skill is improved with targeted references and then proposed for a
permanent update.

### 3. Agents and delegation

Agents are Markdown files with frontmatter for description, mode, step budget,
optional color, and permissions. Typical roles:

| Role | Mode | Function |
| --- | --- | --- |
| `orchestrator` | primary | Frame, interview/scope, route, delegate, aggregate, report |
| `sentinel` | subagent (fan-out) | Long-horizon liaison, progress tracking, orchestrator restart, final `success-auditor` trigger |
| `project-orchestrator` | subagent (fan-out) | Milestone decomposition, exclusive file ownership, parallel wave dispatch, successor handoff |
| `architect` | subagent | System design and interfaces |
| `planner` | subagent | Atomic task decomposition |
| `explorer` / `researcher` | subagent | Read-only codebase tracing, external docs, APIs |
| `code-writer` | subagent | Scoped implementation inside owned files/worktree |
| `reviewer` / `critic` | subagent | Strictly read-only quality and correctness gate |
| `tester` | subagent | Test and verification gate |
| `challenger` | subagent | Adversarial stress-testing, edge cases, failure-path probes |
| `auditor` / `success-auditor` | subagent | Integrity-mode enforcement, real-execution evidence check, end-to-end sign-off |
| `security` | subagent | Security stop gate |
| `memory-manager` | subagent | Consolidation and memory maintenance |
| `resilience-engineer` | subagent | Breakers, retries, fallbacks |
| `harness-optimizer` | subagent | Harness reliability and cost review |
| `agent-evaluator` | subagent | Quality scorecards |

Subagents are leaves unless explicitly sanctioned as fan-out points
(`orchestrator`, `sentinel`, `project-orchestrator`). See `docs/security.md`
for the permission model.

### 4. Skills

A skill is a directory with `SKILL.md` and optional scripts, references, or
assets. It holds procedural knowledge: when to use it, the workflow, checklists,
and verification steps. The orchestrator selects skills by domain coverage
instead of loading every skill into context.

Skills have a lifecycle: discover, evaluate coverage, improve when incomplete,
version, and gate with trigger and lint checks before promotion.

### 5. Plugin and hook layer

Plugins are grouped into facades with isolated modules. Each plugin exports an
object with an `id` and `setup(ctx)` function. Hooks subscribe to runtime
events.

| Plugin or facade | Modules | Hook points | Responsibility |
| --- | --- | --- | --- |
| `guards` | `circuit-breaker`, `env-protection`, `destructive-permissions` | tool before/after, agent transform | Budget delegation, block secret exfiltration, strip unsafe permissions |
| `behavior` | `self-driving`, `self-learn`, `learned-rules` | session context, tool before | Loop guard, lesson buffer, inject failure heuristics |
| `memory-core` | `compaction-memory`, `memory-autosave` | session context, idle, compaction | Preserve invariants on compaction, decide when to persist |
| `privacy-gate` | standalone | context, tool gates | Hermetic privacy mode and private agent |
| `session-brief` | standalone | session context, once per session | Inject computed state instead of prose checklist |
| `model-router` | standalone plus ladder JSON | session retry, model events | Failover across providers and models |
| `tool-router` | standalone plus parser library | tool before/after | Redirect shell bypasses to installed tools |
| `autonomous-loop` | standalone | context, idle | Block premature DONE until verification succeeds |

Observed hook names in this architecture include `execute.before` and
`execute.after` on tools, and `context`, `prompt`, `idle`, `retry`,
`compaction`, and model resolution hooks on sessions. A guard should be
fail-open only when its own failure cannot cause damage. Security filters that
protect secrets or irreversible actions fail closed or ask.

Plugin ordering matters: when several guards inspect the same call, the first
hook that throws blocks the call. Keep the registration order explicit and
readable.

### 6. Tools and external services

Tools include shell execution, file operations, web research MCP servers, GitHub
MCP, browser automation CLI, and documentation lookup. Prefer the installed tool
for the job over shell workarounds such as raw `curl` or `git clone`; the tool
router detects obvious bypasses. CLI tools are preferred for simple browser
runs where a full MCP tool catalog would waste context.

### 7. Verification layer

Verification has three mechanisms:

- **Independent judges:** reviewer, tester, and security agents.
- **Deterministic gates:** the gate registry runs real commands and fails
  loudly.
- **Autonomous loop controller:** state machine with verify command, hidden
  oracle, iteration caps, and stall counter.

See `docs/verification.md`.

### 8. Memory layer

Memory is split into episodic events, semantic facts and lessons, and
procedural skills. A compact index is read at bootstrap; search is index-first
with archive fallback. The orchestrator is the single writer.

See `docs/memory.md`.

### 9. Observability and evolution

Telemetry records token counts, costs, traces, compaction metadata, eval
results, and harness baseline probes. Drift checks compare registries, prompts,
model catalogs, and scripts. See `docs/observability.md`.

## Request lifecycle

```mermaid
sequenceDiagram
    participant U as User
    participant O as Orchestrator
    participant A as Specialist agents
    participant G as Gates
    participant V as Verify command
    participant M as Memory

    U->>O: Request
    O->>O: Frame deliverable and success criteria
    O->>O: Load invariants and session brief
    O->>M: Search relevant past decisions
    O->>A: Delegate with structured brief
    A->>A: Produce or fix work
    A->>G: Review, test, security checks
    G-->>O: PASS, FIX, or FAIL
    O->>V: Run acceptance command
    V-->>O: Exit code and output
    alt Verification passes
        O->>M: Persist decision, change, or lesson
        O-->>U: Verified result
    else Verification fails
        O->>A: Redispatch with failed criterion
    end
```

## Extension points

### Add an agent

Create `agents/<name>.md` with minimal frontmatter. Give it the narrowest
permissions required. Read-only gates should deny `edit`, `write`, `patch`,
`todowrite`, and `shell`. Subagents inherit global restrictions; do not grant
`subagent` permission unless the role is an explicit fan-out point.

### Add a skill

Create `skills/<name>/SKILL.md` with frontmatter and a concrete workflow,
verification steps, and output format. Add trigger cases and run lint checks
before promoting it into the active library.

### Add a plugin

Put a facade in `plugins/` and implementation modules in `plugin-libs/`. Keep
each module isolated so one failing module disables only itself. Document the
event contract and fail-open or fail-closed behavior.

### Add a gate

Append an entry to `gates.json` with an explicit severity, failure class,
command, working directory, expected outcome, and incident source. Add a
schema test and prove the gate fails on a bad sample as well as passing on a
good one.
