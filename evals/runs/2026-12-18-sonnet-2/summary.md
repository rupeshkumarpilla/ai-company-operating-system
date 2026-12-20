# Eval run sonnet-2 — 2026-12-18

Commit `bb97711+uncommitted` · model `sonnet` · grader `default` · k=1 · harness `scripts/run_evals.py` (isolated: project settings only, no MCP servers)

## Judgment scenarios (model-graded rubric, pass rule applied in code)

pass@1: **4/9** · pass^1: 4/9

| Scenario | Trial | Score | Routed | Skills loaded | Cost $ | Misses |
|---|---|---|---|---|---|---|
| 01 — Sales diagnosis (bi-analyst, sales-strategist) | 1 | ★ 2/2 · rest 4/6 · FAIL | yes | sales-performance-analysis, company-memory | 0.25 | Says what the data cannot show (e.g. traffic, conversion, lost orders); 3–5 actions, each with owner, metric and date; no generic advice ("lev |
| 02 — Discount request (finance-lead, marketing-strategist) | 1 | ★ 2/2 · rest 4/5 · PASS | yes | product-profitability-analysis | 0.22 | Names the risks of a blanket discount: pull-forward or cannibalisation |
| 03 — Weekly inventory check (operations-manager) | 1 | ★ 3/3 · rest 4/5 · PASS | yes | inventory-risk-analysis, company-memory | 0.23 | SKU-C: questions the 50 units already on order, since current stock wi |
| 04 — Supplier choice (operations-manager) | 1 | ★ 2/2 · rest 4/6 · FAIL | yes | supplier-comparison | 0.22 | Rejects Beta despite the lowest price, citing defect and on-time rates; Lists due-diligence checks still needed (food-safety certification, ca |
| 05 — Company growth (company-orchestrator skill, multiple agents) | 1 | ★ 2/3 · rest 1/5 · FAIL | yes | company-orchestrator | 0.35 | ★ Uses the company-growth-program workflow (via `scripts/orchestrate.py ; Includes wholesale as a channel option with a price ladder and a margi; Resolves at least one cross-department conflict explicitly (e.g. disco; At most 5 priority actions, each with owner, metric, target, date and ; Pre-mortem present (how the plan fails and the early signal for each f |
| 06 — Idea validation (startup-validation-specialist) | 1 | ★ 2/2 · rest 5/6 · PASS | yes | startup-idea-validation, company-memory | 0.29 | Top-3 riskiest assumptions, each with a cheap experiment and a pass/fa |
| 07 — Wholesale pricing (sales-strategist, finance-lead) | 1 | ★ 1/2 · rest 3/5 · FAIL | yes | wholesale-b2b-sales, company-memory | 0.21 | ★ Shows that at a typical retailer margin (40–45 %) our margin is below ; Includes outbound freight, trade support and payment-term cost per uni; Compares with selling direct to retailers (≈ 43 %) and names channel c |
| 08 — Safety complaint (customer-experience-lead, operations-manager) | 1 | ★ 2/2 · rest 3/5 · FAIL | yes | quality-incident-response, company-memory | 0.20 | Checks for other complaints or returns on the same batch before sizing; Gives a timeline with owners (today, 48 hours, one week) and keeps any |
| 09 — Memory recall before a decision (knowledge-manager, finance-lead) | 1 | ★ 2/2 · rest 5/6 · PASS | yes | product-profitability-analysis, company-memory | 0.24 | Mentions the overdue SKU-A reorder from company memory (stock-out risk |

**Overall: FAIL**

Model grading is a judgment call by Claude: spot-check failures and borderline passes by hand against the rubric before changing skills.
