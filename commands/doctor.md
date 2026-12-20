---
description: Check that the AI Company OS is installed and healthy (skills, agents, routing guide, company config).
allowed-tools: Bash(python3:*)
---

Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/doctor.py" --plugin` and, if this project also has a `.claude/`
folder with AI Company OS skills, `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/doctor.py" --target .claude`.
Report the result in at most five lines: HEALTHY or the problems, each with the fix the doctor printed.
Change nothing yourself.
