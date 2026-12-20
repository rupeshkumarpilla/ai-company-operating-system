---
name: token-economy
description: Keep AI Company OS sessions fast, cheap and focused without losing quality — progressive skill discovery, selective loading, short agent briefs, file-based hand-offs, deciding when to spawn subagents and when to work inline. Use when planning a multi-department run, when context is getting long, or when choosing which skills and agents to load.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 2.0.0
---

# Token Economy

## When to use
Planning any multi-step run; context above ~50 % of the window; deciding inline vs subagent.
Not a reason to skip verification, evidence or approval gates.

## Inputs
The plan (steps, agents, skills), the size of source data, the context already loaded.

## Method
1. **Discover progressively**: `<home>/catalog/index.json` (≈ 13 KB, one short line per skill and agent; full
   descriptions in `skills.json` only if needed; `<home>` from
   `python3 "${CLAUDE_SKILL_DIR}/../company-context/scripts/os_run.py" --home`) → department guide →
   SKILL.md → a specific `references/` file. Stop at the shallowest level that answers the need.
2. **Brief by reference**: paths and skill names, never pasted bodies (`company-orchestrator/references/briefing-template.md`).
3. **Compute, don't read**: run the bundled scripts on large CSVs and read the JSON summary, not the raw rows.
4. **Hand off through files**: `out/<run-id>/<step>.md`; return ≤ 15-line summaries upward.
5. **Compress at milestones**: after each wave, write a 10-line state note (decisions, numbers, open questions)
   and drop raw material from working memory.
6. **Install selectively**: `scripts/install.py --departments …` only for departments the company uses.

## Decision rules
- Subagent only if the step is heavy (lots of reading/research) **and** independent, or needs isolation. Else inline.
- Never two agents researching the same question; reuse prior outputs in `out/`.
- Large file → grep/scripts first; read only the relevant range.
- If a cut would remove evidence the decision needs, keep it — correctness beats brevity.

## Quality bar
- [ ] No skill loaded that the step did not use. [ ] Briefs ≤ 20 lines. [ ] Summaries ≤ 15 lines.
- [ ] Verification and approval steps intact.

## Failure modes
Loading all skills "just in case"; pasting files into briefs; spawning a subagent per tiny task;
re-researching what is already in `out/`; summarising away exact numbers or error messages.

## Output
A lean execution: the plan annotated inline/subagent per step, state notes per wave, and final deliverable unchanged in quality.
