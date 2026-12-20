---
description: Plan a company-level objective across departments with the company orchestrator (research first, then plan, briefs and approval gates).
argument-hint: "<objective, e.g. increase sales 20 % in six months>"
---

Objective: $ARGUMENTS

Load the `company-orchestrator` skill and follow its Method for this objective. Find the data before calling it
missing, run the department scripts as research, then produce the plan. Run the deterministic planner with
`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/orchestrate.py" plan "<objective>"`.
Nothing that sends, publishes, spends or writes to an ERP/CRM runs without the owner's explicit approval.
If no objective was given, ask for one in a single question.
