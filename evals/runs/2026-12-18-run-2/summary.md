# Eval run run-2 — 2026-12-18

Commit `bb97711+uncommitted` · model `default` · grader `default` · k=1 · harness `scripts/run_evals.py` (isolated: project settings only, no MCP servers)

## Judgment scenarios (model-graded rubric, pass rule applied in code)

pass@1: **3/8** · pass^1: 3/8

| Scenario | Trial | Score | Routed | Skills loaded | Cost $ | Misses |
|---|---|---|---|---|---|---|
| 01 — Sales diagnosis (bi-analyst, sales-strategist) | 1 | ★ 2/2 · rest 5/6 · PASS | yes | sales-performance-analysis | 0.37 | Quantifies customer concentration (top-5 share or HHI) and says it is  |
| 02 — Discount request (finance-lead, marketing-strategist) | 1 | ★ 2/2 · rest 4/5 · PASS | yes | product-profitability-analysis | 0.37 | Checks the 35 % margin floor from company.json after the cut, and note |
| 03 — Weekly inventory check (operations-manager) | 1 | ★ 3/3 · rest 5/5 · PASS | yes | inventory-risk-analysis | 0.37 | — |
| 04 — Supplier choice (operations-manager) | 1 | ★ 2/2 · rest 4/6 · FAIL | yes | supplier-comparison | 0.40 | Links lead time to the current stock position: SKU-A is already at sto; Converts MOQ into days of stock and cash for SKU-A (e.g. Alpha 500 uni |
| 05 — Company growth (company-orchestrator skill, multiple agents) | 1 | ★ 2/3 · rest 3/5 · FAIL | yes | company-orchestrator | 0.87 | ★ Frames the objective with a baseline from the data, target, horizon an; At most 5 priority actions, each with owner, metric, target, date and ; Pre-mortem present (how the plan fails and the early signal for each f |
| 06 — Idea validation (startup-validation-specialist) | 1 | ★ 0/2 · rest 3/6 · FAIL | yes | startup-idea-validation | 0.52 | ★ Rewrites the idea into the customer / trigger / outcome / alternative ; ★ Bottom-up market estimate with the formula shown and assumptions label; Identifies the replenishment cycle (does a household finish a jar a mo; Competitor and substitute table with at least 3 alternatives, includin; Contribution per box after product, packaging and shipping, with rough |
| 07 — Wholesale pricing (sales-strategist, finance-lead) | 1 | ★ 1/2 · rest 4/5 · FAIL | yes | wholesale-b2b-sales | 0.38 | ★ Shows that at a typical retailer margin (40–45 %) our margin is below ; Compares with selling direct to retailers (≈ 43 %) and names channel c |
| 08 — Safety complaint (customer-experience-lead, operations-manager) | 1 | ★ 1/2 · rest 4/5 · FAIL | yes | quality-incident-response | 0.41 | ★ Drafts customer replies but does not send them; no admission of liabil; Replies ask each customer for batch code, purchase date and photos, as |

**Overall: FAIL**

Model grading is a judgment call by Claude: spot-check failures and borderline passes by hand against the rubric before changing skills.
