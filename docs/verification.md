# Verification and Gates

## Principle

A rule without a mechanical check eventually returns. Every recurring error
class should become a gate: a real command with an explicit pass condition.

Verification has two independent halves:

- **Judgment:** separate reviewer, tester, and security agents evaluate quality
  and risk.
- **Mechanics:** deterministic commands check facts such as syntax, permission
  order, schema, drift, and acceptance criteria.

Neither half validates its own producer.

## Gate registry

`gates.json` is a versioned registry consumed by a runner script (see the
starter validator/runner in `examples/scripts/run-gates.py`). A gate entry
defines what class of failure it prevents, how to run it, and what must be true.

```json
{
  "id": "swarm-guard",
  "severity": "notify",
  "failure_class": "leaf subagent can spawn its own swarm with a fresh budget",
  "cwd": ".",
  "command": "python3 scripts/check-swarm-guard.py",
  "expected": "only sanctioned fan-out agents hold subagent permission",
  "incident_source": "orchestration audit"
}
```

Required fields:

| Field | Meaning |
| --- | --- |
| `id` | Stable short identifier |
| `severity` | Explicit `notify` or `report`; no implicit default |
| `failure_class` | Failure class being prevented |
| `cwd` | Working directory for the command (relative to harness root) |
| `command` | Exact command to execute |
| `expected` | The invariant that must hold |
| `incident_source` | Why the gate exists |

The runner executes every entry, reports each status, and exits non-zero when
any gate fails. Support `--check-schema` for offline validation and `--gate <id>`
for fast iteration.

## Gate categories

| Category | Example invariant |
| --- | --- |
| Registry schema | Every gate has an explicit severity and command |
| Permissions | Effective agent permissions preserve ask and deny order |
| Swarm guard | Leaf agents cannot call `subagent`; only sanctioned spawners can |
| Secrets | No credential-shaped string in tracked files |
| Config | JSON and JSONC configuration parse and referenced files exist |
| Routing | Fast-path rows reference existing agents and skills |
| Model catalog | Router ladder and default model exist in the live catalog |
| Harness drift | Prompt references, registries, and scripts match the real tree |
| Memory hygiene | Buffers are fresh and dreaming output is not stale |
| Observability | Cost ledger and traces are fresh and schema-valid |
| Loop controller | State machine selftest passes |
| Code hygiene | No dead scripts or stale documentation references |

Project-specific gates belong in the project's own registry, not in the generic
reference layer.

## Judge separation and adversarial gates

| Output | Mandatory judge |
| --- | --- |
| Code changes | `reviewer` (`critic`), then `tester` |
| Complex or milestone code | `critic`, `challenger` (stress/failure-path tests), and `auditor` |
| Security-sensitive code | `security` + `challenger`; stop on `FAIL` |
| Documentation or content | `reviewer` or a dedicated content gate |
| Memory operations | `memory-manager` plus review |
| Long-horizon milestone project | `auditor` per milestone + `success-auditor` end-to-end gate |
| Autonomous loop | Verify command and optional hidden oracle |

Confidence is not a substitute for a gate. Mandatory gates are always delegated.
In `demo` and `benchmark` integrity modes, `auditor` verifies test results
against real execution logs and flags mocked or reverse-engineered passes.

## Verification rule for the orchestrator

- Read the real command output and exit code.
- Test exit codes without a pipe. A pipe such as `| tail` hides the real exit
  status; use `${PIPESTATUS[0]}` or avoid piping the command under test.
- A `grep` over a README, a nearby test, or "the file exists" does not prove
  the deliverable works.
- Run the actual acceptance command or test suite.
- If verification fails twice on the same subtask, stop retrying blindly and
  escalate with the exact failure and evidence.

## Eval suite

Mechanical evals collect critical invariants into one runnable suite. Each case
has an id, a command or check, and expected behavior. Results are appended as
one snapshot to an eval ledger.

Typical cases include:

- gate registry schema validation
- swarm permission check
- autonomous loop selftest
- harness probe baseline comparison
- permission order check
- secret scan

Eval runs are offline, do not spawn agents, and do not modify the harness
configuration.

## Hidden oracle

Visible tests can be gamed by a loop that edits assertions. The loop controller
therefore supports an oracle command whose output is never shown to the model.
Only exit status and a digest enter loop state. Full logs are written with
restricted permissions outside the workspace.

## Harness probe

A deterministic probe measures fixed dimensions of the harness and emits a
baseline snapshot. Running in check mode fails closed when the baseline is
missing, corrupt, or a dimension regresses from pass to fail. This makes
harness changes measurable instead of anecdotal.

## Verification anti-patterns

- Treating a subagent's "done" as proof.
- Re-running a failing check with weaker criteria.
- Hiding stderr or exit codes.
- Testing only a sample adjacent to the changed code.
- Adding many gates without testing that each gate fails on a bad sample.
- Adopting a harness change without a before and after measurement.
