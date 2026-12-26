---
name: example-skill
description: Template for a reusable procedural skill. Replace this with what the skill covers and when to use it.
version: 1.0.0
author: your-name
tags: [example, template]
---

# Example Skill

## When to use

Use this skill when the task matches the trigger conditions described in the
description. Do not use it for unrelated tasks.

## Preconditions

- Required inputs are present.
- Required tools are installed and reachable.
- If an input is missing, report `INPUT GAP` and list what is missing.

## Workflow

1. Inspect the inputs and confirm the expected output format.
2. Apply the procedure step by step.
3. Verify the result with a deterministic check.
4. Report the verified result and any residual risk.

## Verification

- Run the script or command that proves the output is correct.
- Read the real exit code and output.
- Do not claim success if verification was not run.

## Output format

```text
STATUS: PASS | FAIL | NEEDS_REVISION | ESCALATE | BLOCKED
RESULT: concise summary
EVIDENCE: command and key output
ISSUES: remaining problems or none
```

## References

- Add links or local reference files here.
