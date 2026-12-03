---
name: token-economy
description: Keep AI Company OS sessions cheap and focused — progressive skill discovery, selective loading, short agent briefs, file-based hand-offs and minimal agent spawning. Use when planning a multi-department run, when context is getting long, or when choosing which skills and agents to load.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Token Economy

1. **Discover progressively**: read `catalog/skills.json` (names + one-line descriptions) or
   `docs/department-guides/<dept>.md`; open a SKILL.md only when it will be used now. Skill `references/` are
   loaded only when the SKILL.md points to them for the current step.
2. **Brief by reference**: agent briefs name skills and file paths; never paste skill or file bodies.
3. **Hand off through files**: each step writes `out/<run-id>/<step>.md`; the next step reads only what it needs.
   Summaries ≤ 15 lines go back to the orchestrator.
4. **Spawn sparingly**: a subagent only for isolated heavy research or true parallelism. Short steps run inline.
5. **Install selectively**: `scripts/install.py --departments marketing,sales` installs only what a company uses.
6. **Never trade away** verification, security review or approval gates to save tokens.
