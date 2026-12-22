---
description: Command centre overview — department status, agent floor, incidents, approvals waiting, skills gaps (read-only).
argument-hint: "[status|agents|gaps|brief|audit verify]"
allowed-tools: Bash(python3:*)
---

Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/command_centre.py" $ARGUMENTS` (default: `status`).
If it says there is no ops folder, explain that the command centre is off for this project and that a person
enables it with `command_centre.py init` after setting `COMPANY_OS_COMPANY`.

Then summarise in at most eight lines: departments in red or amber and why, open incidents, approvals waiting,
and anything the brief says needs a decision. Use only what the command printed; never invent activity.

Read-only: do not run `slo` (it opens incidents), and do not pause, resume, promote, classify or close anything yourself. Those change who may do what,
so a person runs them (`command_centre.py pause|resume|promote|incident …`) with their name and words.
