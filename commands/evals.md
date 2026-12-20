---
description: Run the AI Company OS evals (skill routing + judgment scenarios) headless and report pass rates.
argument-hint: "[routing|scenarios|all] [--k 3]"
allowed-tools: Bash(python3:*)
---

Arguments: $ARGUMENTS

1. Show the plan first: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/run_evals.py" --suite <suite> --dry-run`
   (suite from the arguments, default `routing`).
2. The run uses the user's Claude usage (one headless session per item, plus a grader call per scenario).
   Ask the user to confirm before starting.
3. On confirmation run it without `--dry-run`, with any extra arguments given, in the background, and report
   the summary path, pass@k per suite and each failure in one line.
