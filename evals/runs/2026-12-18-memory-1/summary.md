# Eval run memory-1 — 2026-12-18

Commit `bb97711+uncommitted` · model `default` · grader `default` · k=1 · harness `scripts/run_evals.py` (isolated: project settings only, no MCP servers)

## Routing (code-graded)

pass@1: **2/2** · pass^1: 2/2

| Prompt | Expected | Loaded (per trial) | Result |
|---|---|---|---|
| r17 | company-memory | company-memory | PASS |
| r18 | company-memory | company-memory | PASS |

## Judgment scenarios (model-graded rubric, pass rule applied in code)

pass@1: **1/1** · pass^1: 1/1

| Scenario | Trial | Score | Routed | Skills loaded | Cost $ | Misses |
|---|---|---|---|---|---|---|
| 09 — Memory recall before a decision (knowledge-manager, finance-lead) | 1 | ★ 2/2 · rest 5/6 · PASS | NO | product-profitability-analysis | 0.44 | Mentions the overdue SKU-A reorder from company memory (stock-out risk |

**Overall: PASS**

Model grading is a judgment call by Claude: spot-check failures and borderline passes by hand against the rubric before changing skills.
