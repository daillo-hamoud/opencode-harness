# Orchestration

## Single-loop-first

The default mode is one strong loop that can inspect, edit, run commands, and
verify. Delegation is not a ritual. Spawn subagents or an agent team only when
at least one of these benefits is real:

1. **Independent parallel work:** two or more non-overlapping subtasks can run
   at the same time.
2. **Context isolation:** exploring a very large repository, running a large
   build, or managing multi-milestone execution would flood a single context.
3. **Mandatory independent judgment:** a separate reviewer, tester, challenger,
   or auditor must evaluate the result.
4. **Competitive search / code wins over debate:** two or three competing
   strategies can be implemented or falsified in isolation and judged by results.

For a small task in one to three files with a known design, the orchestrator
executes the change directly and delegates only the independent verification
gates (`reviewer`, `tester`).

## Routing pipeline

1. **Coverage pre-check.** Identify the domain agent and skill. If no agent or
   skill covers the task, build or research the capability first.
2. **Keyword fast path.** Common task categories map deterministically to an
   agent, execution pattern, and skill pipeline with zero model calls.
3. **LLM fallback.** If no keyword matches, run a short research step and then
   route explicitly.
4. **Research depth.** Use no external research for stable facts or trivial
   edits; use one quick source for a point fact; use parallel multi-source
   research for broad comparisons or unfamiliar domains.
5. **Model policy.** Choose the configured model whose capability matches the
   task. Do not override a user-selected model unless explicitly requested.

## Execution patterns (decoupled from agent specs)

Orchestration logic is decoupled from individual agent definitions. Instead of
forcing every problem through one static pipeline, the harness selects an
execution pattern at runtime based on scope, coupling, and horizon:

| Pattern | Best for | Coordination & verification |
| --- | --- | --- |
| `direct` | 1 to 3 files, known design | Primary orchestrator edits directly -> `reviewer` -> `tester` |
| `iterative` | Tightly coupled bug, race condition, or hard single-track refactor | Implement -> adversarial challenge -> fix -> re-verify (no task splitting) |
| `distributed` | Broad, cleanly separable work across files, packages, or test suites | Named parallel workers with exclusive file ownership + shared status board + `reviewer` / `tester` |
| `milestone-team` | Multi-milestone projects, repo-scale migrations, simulations, deep research | Two-phase workflow: scoping interview -> `sentinel` + `project-orchestrator` handoffs + `critic` / `challenger` / `auditor` / `success-auditor` |
| `document-review` | RFCs, specs, papers, architecture docs | Multi-angle independent critiques -> synthesis -> factual audit |
| `tournament` | Open-ended algorithms, proofs, or hard optimization | Parallel candidate strategies paired with falsifiers -> synthesis tree -> pitfall registry |

### Task-shape quick reference

| Task shape | Typical pipeline |
| --- | --- |
| One file, known design | `direct` (orchestrator edits) -> `reviewer` -> `tester` |
| One to three files, known design | `direct` or `architect` -> `code-writer` -> `reviewer` -> `tester` |
| Multi-file feature | `explorer` -> `architect` -> `distributed` workers -> `reviewer` -> `tester` |
| Unknown bug | `explorer` -> `debugger` -> `iterative` fix & challenge -> `reviewer` -> `tester` |
| Multi-milestone / repo migration | `milestone-team` (scoping interview -> `sentinel` -> `project-orchestrator` waves -> adversarial gates) |
| Security-sensitive feature | normal pipeline -> `security` + `challenger` -> `tester`; stop if security fails |

`planner` is added when scope exceeds a few files or dependency order is
ambiguous. `explorer` (read-only) is omitted when the relevant call chains are
already verified.

## Teamwork-style two-phase workflow

For long-horizon or multi-milestone projects (`milestone-team` pattern), split
execution into two explicit phases so the team never guesses requirements or
burns context on misaligned work.

### Phase 1: Scoping interview ("specify what, not how")

Before spawning execution workers, the primary agent conducts a short scoping
interview with the user to establish:

1. **Objective and audience:** what is being built and whether it is a
   prototype, production change, or benchmark.
2. **Scoped requirements:** concrete requirement blocks covering only what the
   user actually asked for.
3. **Independent check per requirement:** objective test suite, reference
   oracle/script, or explicit rubric.
4. **Integrity mode:** `development`, `demo`, or `benchmark` (see below).
5. **Isolated workspace:** dedicated project directory or isolated Git worktree.

Phase 1 ends by writing a reviewable `request` artifact. Autonomous execution
starts only after a single explicit user approval (unless an explicit skip flag
was passed).

### Phase 2: Sentinel, project orchestrator, and milestone handoffs

To prevent single-session context rot over long runs, control is split into two
coordination tiers plus clean artifact handoffs:

- **`sentinel` (lightweight coordinator):** Owns the user-approved request,
  tracks milestone progress, posts periodic summaries, spawns or restarts the
  `project-orchestrator` when a milestone finishes or stalls, and triggers the
  final `success-auditor` before reporting completion. It never writes code.
- **`project-orchestrator` (milestone manager):** Breaks the approved brief into
  milestones and non-overlapping parallel workstreams, assigns exclusive file
  ownership, dispatches `explorer`, `worker`, and gate agents, and **hands off
  to a fresh successor** between milestones via structured state artifacts.

Agents coordinate through structured workspace artifacts instead of passing
raw conversation history forward:

| Artifact | Purpose |
| --- | --- |
| `request` | Approved goals, constraints, integrity mode, and testable acceptance criteria |
| `project_plan` | Milestone roadmap, file ownership map, workstreams, and dependency order |
| `progress` | Live milestone status, completed tracks, gate verdicts, and handoff notes |

## Workspace isolation and exclusive ownership

- **Exclusive file ownership:** In parallel waves, the orchestrator assigns
  specific files or directories to individual workers. Two workers never edit
  the same file concurrently.
- **Worktree isolation:** When overlapping edits or competing implementations are
  unavoidable, give each worker its own Git worktree. Verify inside the
  worktree, integrate only after verification, and remove the worktree only
  after integration is confirmed.
- **Per-agent scratch directories:** Each worker writes temporary helper
  scripts, logs, and notes under its own scratch path (outside the repository
  root) so parallel runs do not collide or pollute tracked files.

## Adversarial verification tiers and integrity modes

Verification escalates from standard gates to adversarial audits on milestone
and high-risk work:

- **`critic` (`reviewer`):** Read-only review for correctness, edge cases,
  interface conformance, and maintainability.
- **`challenger`:** Actively stress-tests the change with adversarial inputs,
  boundary cases, failure-path probes, and worst-case runtime/memory checks.
- **`auditor`:** Validates compliance with the selected integrity mode and
  confirms test evidence comes from real execution rather than mocks or skips.
- **`success-auditor`:** Final end-to-end verification spawned by `sentinel`
  before presenting the completed project to the user.

| Integrity mode | Purpose | Enforcement behavior |
| --- | --- | --- |
| `development` | Rapid iteration (default) | Flags fabricated outputs and facade implementations; libraries and code reuse allowed |
| `demo` | Reproducible presentation | Disallows copying core logic, delegating core logic to external tools, or reverse-engineering test sources |
| `benchmark` | Strict evaluation | From-scratch implementation (standard library only unless specified) verified against an air-gapped oracle |

## Delegation contract

Every worker prompt has four fields:

| Field | Content |
| --- | --- |
| `SUBTASK` | One line describing the single job and owned files/scope |
| `INPUTS` | Complete inline context or artifact paths; the worker sees nothing else |
| `ACCEPTANCE CRITERIA` | Numbered checks; output fails if any check fails |
| `OUTPUT FORMAT` | Exact expected structure |

Rules:

- The worker acts only on its subtask and owned files; it does not expand scope.
- If an input is missing, write `INPUT GAP` at the top and continue with what
  is available.
- A fix goes into a new brief that names the failed criterion. Do not hand-patch
  a substantive failure by replying to the old prompt.
- Do not treat an empty subagent output as success. Retry once with the same
  session, then mark the role degraded and report it.

## Topologies and session reuse

- **Sequential:** `A -> B -> C` when each step depends on the previous output.
- **Parallel fan-out (waves):** Launch independent workers in bounded waves
  (for example, up to 5 concurrent workers) using a shared status/message board.
- **Hybrid:** Sequential milestones at the top, parallel workers and explorers
  inside each milestone.
- **Session reuse:** For a review -> fix -> re-review loop, resume the existing
  child session so it keeps its decisions. Start a cold session when the role
  changes, context is contaminated, or a new milestone begins.

## Autonomous loop contract

A bounded autonomous task runs under a loop controller with:

- goal, working directory, and optional integrity mode
- deterministic verify command
- optional hidden oracle command
- maximum iterations, default `8`

The loop controller stores structured JSON state. It refuses `DONE` until:

1. the assistant emits the completion promise, and
2. the verify command exits `0`.

The hidden oracle output is never shown to the model; only its exit code and
a digest enter loop state, while full logs go to a restricted log outside the
workspace.

Limits:

- iteration cap (`8` default)
- identical-failure and zero-progress stall breaker (two identical failures or
  unchanged repo state + normalized error across attempts stop the loop)
- explicit `BLOCKED` exit path
- privacy mode respected; no disk writes in private sessions

## Budgets and circuit breaker

Delegation limits are enforced out of band by a plugin keyed by session (or
milestone orchestrator instance):

- total delegation cap: default `20` per session/milestone
- per-agent cap: default `8` per session/milestone
- session resume cap: default `12`

Resuming a known child session does not consume the normal spawn budget, but it
counts against the resume cap. When a milestone ends in `milestone-team` mode,
handing off to a fresh `project-orchestrator` resets the working context via
clean artifacts rather than stretching one session to 50+ delegations.

At the frame step, state the expected delegation budget. If the budget needs an
override, announce the extra cost explicitly; never exceed it silently.

## Escalation and cross-check

Worker response statuses are:

`PASS | FAIL | NEEDS_REVISION | ESCALATE | NEEDS_CROSS_CHECK`

An escalation is a capability boundary, not a task failure. Apply the coverage
pre-check to the specific subtask, route it to a more capable agent or build the
missing skill, then resume from the saved artifact state.

Cross-checks are targeted and mediated by the orchestrator: one agent asks a
precise question about another agent's output, the orchestrator relays only
that question, and injects the answer back. No direct unmediated agent mesh.
Cap cross-checks per run (for example, `2`).

## Degradation

If a role cannot run because of quota, breaker saturation, or a missing tool,
fall back locally only when safe and label both the section and final report
`[DEGRADED: role]`. Only one role may be degraded silently; two missing roles
means the team is no longer operational, so stop and ask for arbitration.
