# OpenCode Harness Architecture

Reference architecture for a multi-agent coding and research harness built on
[OpenCode](https://opencode.ai) v2. It explains how routing, delegation,
deterministic verification, memory, guardrails, resilience, and observability
fit together.

This repository is an architecture reference and starter blueprint. It is not a
dump of a personal harness. There are no personal agents or business skills, no
project data, no credentials, no operational scripts, and no runtime state.

## Repository map

| Path | Purpose |
| --- | --- |
| `README.md` | System overview, invariants, and reading guide |
| `docs/architecture.md` | Layers, component map, request lifecycle, extension points |
| `docs/orchestration.md` | Orchestrator model, Teamwork-style delegation, milestone handoffs, loop, budgets |
| `docs/verification.md` | Deterministic gates, adversarial judges, evals, hidden oracle |
| `docs/memory.md` | Episodic, semantic, and procedural memory; adoption profiles; dreaming; privacy |
| `docs/resilience.md` | Circuit breakers, zero-progress stall detection, failover, degradation |
| `docs/security.md` | Trust boundaries, permissions, secret protection, swarm guard |
| `docs/observability.md` | Session brief, telemetry, traces, harness probe, drift checks |
| `examples/opencode.example.jsonc` | Minimal configuration skeleton and permission ordering |
| `examples/gates.example.json` | Gate registry schema and representative entries |
| `examples/agent.example.md` | Read-only reviewer agent template with frontmatter and output contract |
| `examples/skill.example/SKILL.md` | Skill definition template |
| `examples/scripts/run-gates.py` | Minimal runnable gate schema validator and deterministic runner |
| `examples/plugins/guards.example.ts` | Minimal out-of-band circuit breaker and `.env` guard plugin skeleton |

## High-level architecture

```mermaid
flowchart LR
    U[User request] --> O[Orchestrator / Scoping Interview]
    O --> R{Pattern Router}
    R -->|Direct / Iterative| W[Direct edit or iterative worker]
    R -->|Distributed / Milestone Team| S[Sentinel & Project Orchestrator]
    S -->|Exclusive file ownership + artifact handoffs| W
    W --> G{Adversarial gates}
    G -->|critic / challenger / auditor / security| V[Deterministic verification]
    G -->|FAIL| W
    V -->|exit 0| D[Success Auditor -> DONE and memory update]
    V -->|FIX| W
    V -->|ESCALATE| O
    H[Plugins and hook layer] -. out-of-band guards .-> O
    H -. budgets, failover, privacy .-> W
    M[(Memory: episodic, semantic, procedural)] <--> O
    M <--> H
    S_DIR[(State directory)] <--> H
```

## Core invariants

1. **One orchestrator owns the outcome.** The primary agent frames the task,
   chooses the smallest sufficient pattern, delegates only when there is a
   real benefit, and reports the verified result.
2. **Producer and judge are separate.** Code or content is never validated by
   the agent that produced it. `critic`/`reviewer`, `tester`, `challenger`,
   `auditor`, and `security` gates are separate agents.
3. **DONE requires deterministic proof.** A run is complete only after a real
   verification command exits 0. An autonomous loop cannot emit DONE while its
   verify command fails.
4. **Rules need mechanisms.** A rule that lives only in prose eventually gets
   skipped. Important constraints are enforced out of band by hooks, gates,
   permission checks, and tests.
5. **Gates are mandatory, not confidence-based.** Review and test gates are
   always delegated. A security or integrity gate that fails stops the pipeline.
6. **Guardrails live outside the prompt.** Circuit breakers, permission
   transforms, secret protection, and loop stopping logic run in the harness
   layer, not in model instructions.
7. **Memory has one writer.** The orchestrator, memory manager, and dedicated
   memory plugins write memory. Subagents read and return findings.
8. **Privacy mode is hermetic.** A private session performs no memory read or
   write, emits no session log, extracts no pattern, and avoids private MCP
   surfaces.
9. **No unbounded swarm.** Delegation is capped per session/milestone, leaf
   subagents cannot spawn their own children, and long-horizon projects hand off
   between milestones via clean artifacts instead of bloating one session.
10. **Measure before adopting.** Harness changes are compared against a
    deterministic baseline; a regression is fixed or reverted.
11. **Evidence before claims.** Never report success without reading the real
    command output and exit code, without hiding failures behind a pipe.
12. **Degradation is visible.** When a role is unavailable, the output is
    labelled degraded instead of pretending the normal pipeline ran.

## Layers at a glance

| Layer | Main components | Responsibility |
| --- | --- | --- |
| Interface | Primary orchestrator, user request | Frame the deliverable and success criteria |
| Routing | Keyword fast path, LLM fallback, domain pre-check | Choose agents and skills; reject uncovered domains |
| Orchestration | Planner, architect, worker agents, loop controller | Decompose, execute, verify, iterate |
| Procedural knowledge | Skill library, skill intelligence | Reusable workflows, checklists, references |
| Mechanism | Plugins, hooks, plugin libraries | Enforce behavior, budgets, privacy, failover |
| Verification | Gate registry, deterministic checks, evals | Turn recurring mistakes into mechanical checks |
| Memory | Episodic, semantic, procedural stores | Remember decisions, incidents, and workflows |
| Resilience | Circuit breaker, retries, fallbacks, cooldowns | Contain failures without infinite loops |
| Observability | Computed state, traces, cost telemetry, probes | Make runs inspectable and regressions visible |
| Security | Permissions, secret guard, privacy mode, trust boundary | Keep destructive or private actions controlled |

## Execution flow

1. **Frame.** State the deliverable and 3 to 5 verifiable success criteria.
2. **Bootstrap.** Load invariants and a compact computed state summary, not a
   full memory dump.
3. **Route.** Check domain and skill coverage before delegating; pick the
   smallest pipeline that can satisfy the task.
4. **Execute.** Work directly for small tasks, or delegate independent or
   isolated work with a structured four-field brief.
5. **Verify.** Run the real acceptance command, use separate review and test
   gates, and stop on a failed security gate.
6. **Iterate.** Failures are redispatched with the failed criterion; stall and
   budget guards bound the loop.
7. **Persist.** Update episodic memory only when a decision, change, or lesson
   exists. Do not journal for the sake of journaling.

## Start here

- Understand the system: `docs/architecture.md`
- Understand how work is routed and delegated: `docs/orchestration.md`
- Understand why the harness can be trusted: `docs/verification.md`
- Understand memory and learning: `docs/memory.md`
- Understand failure containment: `docs/resilience.md`
- Understand safety boundaries: `docs/security.md`
- Understand measurement and maintenance: `docs/observability.md`
- Copy starter shapes: `examples/`
