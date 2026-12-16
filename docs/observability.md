# Observability

## Principles

- Compute state instead of trusting prose checklists.
- Record metadata, not private content.
- Make failures visible in one line; never fail silently.
- Measure harness changes against a deterministic baseline.

## Session brief

At the first turn of a session, a plugin injects a computed summary once:

- last session or recent activity
- closed projects that should not be reopened
- overdue buffer items
- maintenance counters at threshold
- pending decisions
- freshness of the compact index

The brief is omitted in privacy mode. If the script producing it fails, the
plugin injects a single visible failure line and continues.

## Cost and token telemetry

Session databases record token counts and cost for root and child sessions. A
telemetry script aggregates by day, agent, and session into an idempotent
ledger: rerunning for the same day replaces that day's entry.

Free models report zero monetary cost, so token counts are the primary
efficiency metric. Do not invent prices for models without pricing data.

## Run traces

A trace script reads the session database and writes one JSONL trace per
session, including subagent sessions. A trace captures messages, tool calls,
and failures so post-mortems are fast.

Rules:

- read-only against the session database
- redact secrets and private content
- keep trace files outside versioned configuration
- provide a schema check mode as a gate

## Compaction telemetry

Compaction preserves long-session context. Telemetry records only:

- timestamp
- session or trigger metadata
- count

Never record the compacted summary text in telemetry.

## Eval suite

Mechanical evals turn critical invariants into a runnable suite. Each case is
deterministic, offline, and non-mutating. Results append to an eval ledger so a
regression can be traced to a specific run.

## Harness probe

A deterministic read-only probe measures fixed harness dimensions and writes a
baseline snapshot. Example dimensions:

1. prompt files and declared breaker caps in sync
2. gate registry parseable, enough gates, runner present
3. memory indexes and learning files present and non-empty
4. agent-to-skill map present with no orphan targets
5. expected agent count and subagent permissions
6. skills present with valid frontmatter
7. maintenance scripts present
8. active plugins loaded with no disabled leftovers

Check mode fails closed if the baseline is missing or corrupt and fails when a
dimension regresses from pass to fail.

## Drift checks

Harness structure drifts when prompts, registries, scripts, and models evolve
independently. Dedicated checks compare:

- agent and skill citations in prompts against real files
- registry entries and skill directories
- router ladder and default model against the live model catalog
- referenced scripts against files on disk
- permission ordering against the canonical safety pattern
- skill frontmatter and trigger cases

## Maintenance counters and reminders

Self-maintenance is tracked by counters with thresholds, for example:

- sessions since the last quality log entry
- errors since the last cluster analysis
- sessions since the last registry refresh
- turns since the last harness review

Counters are updated by the harness, not manually, and reset after the due
action runs. A gate flags overdue maintenance without mutating content.

## Scheduled maintenance

Out-of-band timers run periodic jobs:

- monthly session rotation
- size-based session rotation
- nightly lesson promotion from verified user instructions
- weekly memory consolidation and dream proposals
- periodic gate and probe checks

Scheduled jobs write logs and proposals; they do not perform destructive edits
without review.

## Operational reporting

A final report should state:

- what was delivered
- what was verified, with real command results
- what was excluded or left open
- known residual risks or degraded roles
- where artifacts and evidence live
