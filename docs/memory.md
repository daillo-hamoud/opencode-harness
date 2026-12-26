# Memory

## Three pillars

| Pillar | Stores | Typical form |
| --- | --- | --- |
| Episodic | What happened: sessions, projects, decisions, outcomes | Append-only session log and project status |
| Semantic | What is true: distilled facts, rules, incidents, patterns | Index, invariants, failure heuristics, error log, quality log |
| Procedural | How to do something: step-by-step workflows | Skills with `SKILL.md`, scripts, references |

The memory system is not a transcript dump. A session writes a memory entry
only when it produced a decision, a change, or a reusable lesson.

## Adoption profiles: start lean

Do not enable the full memory machinery on day one. Adopt in two stages:

- **Minimal viable profile (recommended default):**
  1. **Core invariants** (short, injected at start and after compaction)
  2. **Incident log** (append-only error -> root cause -> rule entries)
  3. **Skill registry / map** (which agent owns which procedural skill)
- **Advanced profile (add only when session volume justifies it):**
  episodic rotation, SQLite FTS5 search index, dreaming buffer/proposals,
  bi-temporal validity, and adaptive forgetting.

## File roles

A clean layout separates fast-loading indexes from detailed stores:

| Role | Behavior |
| --- | --- |
| Compact index | Small, read at bootstrap; points to detailed stores |
| Core invariants | Short, never compacted away, injected at start and preserved through compaction |
| Episodic log | Append-only, rotated by size and by month; never truncated in place |
| Project tracker | Current status per project; update existing lines instead of duplicating blocks |
| Failure heuristics | Distilled rules read before routing and action; newest entries only |
| Incident log | Source of truth for what happened: date, symptom, cause, lesson, rule |
| Pattern log | Only new reusable successes; never a place for errors |
| Quality log | Score, model, agents, what worked, what failed |
| Skill registry and map | Which agent owns which skill and where it lives |

Files with personal or operational content stay outside any public repository.
A `.gitignore` or equivalent publication filter blocks memory, documents, data,
state, credentials, logs, and binary artifacts.

## Failure-first learning loop

After any error:

1. Append a complete incident to the incident log: date, symptom, root cause,
   lesson, and the rule that prevents recurrence.
2. Extract one actionable rule into the failure heuristics file, only if no
   existing rule already covers the case.
3. Never mix an incident into the pattern log. One error teaches more than one
   success.

Recovery follows a fixed order to avoid false negatives:

1. Search the local full-text index.
2. Check the current episodic and project files.
3. Check archived files.
4. Only then conclude that no trace exists.

An index-first search (for example SQLite FTS5 with ranked snippets and
file:line references) replaces opening dozens of files. `grep` is the fallback.

## Dreaming and consolidation

Memory maintenance runs out of band, separate from interactive requests:

- **Buffer triage:** collect raw learnings in a bounded buffer. Items older than
  a threshold are marked due; items surviving too long trigger a gate.
- **Dream pass:** periodically inspect memory deltas and propose improvements:
  duplicate heuristics, recurring error clusters, stale decisions, registry
  drift.
- **Proposal review:** proposals are written as dated files and are never
  applied automatically. An owner or memory manager reviews, accepts, or
  rejects them.
- **Adoption timeout:** an unapplied proposal is re-surfaced at the next cycle
  and escalated to the owner after a fixed age, for example 14 days.
- **Rotation:** session logs rotate by month and by size through scheduled jobs.
  Never run rotation manually while the timers are active.
- **Adaptive forgetting:** low-frequency, low-utility entries are pruned during
  monthly maintenance while core invariants and decisions remain.

## Bi-temporal validity

Facts can change. Memory entries therefore have validity ranges
`[valid_from, valid_to)`. When a fact changes, mark the old entry as invalid
and name its replacement instead of deleting it. This supports questions such
as "what was true on a given date" without losing history.

## Compaction

Long sessions get compacted. The compaction layer must preserve:

- core invariants
- current task state and verified results
- the latest memory decisions

Compaction telemetry records only count and trigger metadata, never the summary
text. Invariants are injected again mechanically after compaction so they do
not depend on the summary retaining them.

## Bootstrap state

At the start of a session, a plugin computes a compact state summary once and
injects it into context:

- last session summary
- closed or inactive projects that should not be reopened
- overdue buffer items
- maintenance counters at threshold
- pending decisions
- freshness of the compact index

The summary is computed, not trusted to prose. If injection fails, the failure
is visible in one line instead of being silently skipped.

## Single-writer rule

Only the orchestrator, the memory manager, and dedicated memory plugins write
to memory stores. Subagents read and return findings to the orchestrator. This
prevents concurrent writes, duplicate blocks, and contradictory state.

## Privacy mode

When privacy mode is active:

- no memory reads
- no memory writes
- no session log
- no pattern extraction
- no state persistence from the private session

The privacy gate blocks memory tools and filters injected content. A dedicated
private agent can be used so the restriction is attached to the session role.
