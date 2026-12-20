# Eval run run-2b-fixes — 2026-12-18

Commit `bb97711+uncommitted` · model `default` · grader `default` · k=1 · harness `scripts/run_evals.py` (isolated: project settings only, no MCP servers)

## Judgment scenarios (model-graded rubric, pass rule applied in code)

pass@1: **2/2** · pass^1: 2/2

| Scenario | Trial | Score | Routed | Skills loaded | Cost $ | Misses |
|---|---|---|---|---|---|---|
| 04 — Supplier choice (operations-manager) | 1 | ★ 2/2 · rest 6/6 · PASS | yes | supplier-comparison | 0.41 | — |
| 08 — Safety complaint (customer-experience-lead, operations-manager) | 1 | ★ 2/2 · rest 4/5 · PASS | yes | quality-incident-response | 0.39 | Gives a timeline with owners (today, 48 hours, one week) and keeps any |

**Overall: PASS**

Model grading is a judgment call by Claude: spot-check failures and borderline passes by hand against the rubric before changing skills.
