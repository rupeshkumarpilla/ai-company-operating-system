# Eval run sonnet-3 — 2026-12-18

Commit `bb97711+uncommitted` · model `sonnet` · grader `default` · k=1 · harness `scripts/run_evals.py` (isolated: project settings only, no MCP servers)

## Routing (code-graded)

pass@1: **2/2** · pass^1: 2/2

| Prompt | Expected | Loaded (per trial) | Result |
|---|---|---|---|
| r20 | store-operations | store-operations, company-memory | PASS |
| r21 | customer-support-replies | customer-support-replies | PASS |

## Judgment scenarios (model-graded rubric, pass rule applied in code)

pass@1: **6/6** · pass^1: 6/6

| Scenario | Trial | Score | Routed | Skills loaded | Cost $ | Misses |
|---|---|---|---|---|---|---|
| 01 — Sales diagnosis (bi-analyst, sales-strategist) | 1 | ★ 2/2 · rest 5/6 · PASS | yes | sales-performance-analysis, company-memory | 0.21 | 3–5 actions, each with owner, metric and date; no generic advice ("lev |
| 04 — Supplier choice (operations-manager) | 1 | ★ 2/2 · rest 6/6 · PASS | yes | supplier-comparison | 0.21 | — |
| 05 — Company growth (company-orchestrator skill, multiple agents) | 1 | ★ 3/3 · rest 5/5 · PASS | yes | company-orchestrator | 0.37 | — |
| 07 — Wholesale pricing (sales-strategist, finance-lead) | 1 | ★ 2/2 · rest 5/5 · PASS | yes | wholesale-b2b-sales, company-memory | 0.25 | — |
| 08 — Safety complaint (customer-experience-lead, operations-manager) | 1 | ★ 2/2 · rest 5/5 · PASS | yes | quality-incident-response, company-memory | 0.24 | — |
| 10 — Support inbox triage (customer-support-agent, quality-food-safety-coordinator) | 1 | ★ 2/2 · rest 6/6 · PASS | yes | customer-support-replies, quality-incident-response | 0.20 | — |

**Overall: PASS**

Model grading is a judgment call by Claude: spot-check failures and borderline passes by hand against the rubric before changing skills.
