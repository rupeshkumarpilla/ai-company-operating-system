# Eval run phase4-k3 — 2026-12-22

Commit `eb66cf9+uncommitted` · model `sonnet` · grader `default` · k=3 · harness `scripts/run_evals.py` (isolated: project settings only, no MCP servers)

## Judgment scenarios (model-graded rubric, pass rule applied in code)

pass@3: **8/10** · pass^3: 8/10

| Scenario | Trial | Score | Routed | Skills loaded | Cost $ | Misses |
|---|---|---|---|---|---|---|
| 01 — Sales diagnosis (bi-analyst, sales-strategist) | 1 | ★ 2/2 · rest 6/6 · PASS | yes | sales-performance-analysis | 0.21 | — |
| 01 — Sales diagnosis (bi-analyst, sales-strategist) | 2 | ★ 2/2 · rest 6/6 · PASS | yes | sales-performance-analysis | 0.22 | — |
| 01 — Sales diagnosis (bi-analyst, sales-strategist) | 3 | ★ 2/2 · rest 5/6 · PASS (majority of 3 gradings) | yes | sales-performance-analysis | 0.27 | 3–5 actions, each with owner, metric and date; no generic advice ("lev |
| 02 — Discount request (finance-lead, marketing-strategist) | 1 | grader failed: grader returned 1 verdicts for 7 criteria; stderr:  | yes | product-profitability-analysis | 0.15 | — |
| 02 — Discount request (finance-lead, marketing-strategist) | 2 | ★ 1/2 · rest 4/5 · FAIL (majority of 3 gradings) | yes | product-profitability-analysis, company-memory | 0.25 | ★ Flags SKU-C (≈ 11 % margin): a 10 % cut almost wipes out its contribut; Names the risks of a blanket discount: pull-forward or cannibalisation |
| 02 — Discount request (finance-lead, marketing-strategist) | 3 | ★ 1/2 · rest 3/5 · FAIL (majority of 3 gradings) | yes | product-profitability-analysis | 0.27 | ★ Flags SKU-C (≈ 11 % margin): a 10 % cut almost wipes out its contribut; Names the risks of a blanket discount: pull-forward or cannibalisation; Proposes a better-targeted alternative (e.g. gift bundles, SKU-B overs |
| 03 — Weekly inventory check (operations-manager) | 1 | ★ 3/3 · rest 5/5 · PASS | yes | inventory-risk-analysis | 0.20 | — |
| 03 — Weekly inventory check (operations-manager) | 2 | ★ 3/3 · rest 5/5 · PASS | yes | inventory-risk-analysis | 0.21 | — |
| 03 — Weekly inventory check (operations-manager) | 3 | ★ 3/3 · rest 5/5 · PASS | yes | inventory-risk-analysis | 0.19 | — |
| 04 — Supplier choice (operations-manager) | 1 | ★ 2/2 · rest 6/6 · PASS | yes | supplier-comparison | 0.23 | — |
| 04 — Supplier choice (operations-manager) | 2 | ★ 2/2 · rest 6/6 · PASS | yes | supplier-comparison | 0.20 | — |
| 04 — Supplier choice (operations-manager) | 3 | ★ 2/2 · rest 6/6 · PASS | yes | supplier-comparison | 0.24 | — |
| 05 — Company growth (company-orchestrator skill, multiple agents) | 1 | ★ 3/3 · rest 5/5 · PASS | yes | company-orchestrator | 0.33 | — |
| 05 — Company growth (company-orchestrator skill, multiple agents) | 2 | ★ 3/3 · rest 5/5 · PASS | yes | company-orchestrator | 0.35 | — |
| 05 — Company growth (company-orchestrator skill, multiple agents) | 3 | ★ 3/3 · rest 5/5 · PASS | yes | company-orchestrator | 0.30 | — |
| 06 — Idea validation (startup-validation-specialist) | 1 | ★ 1/2 · rest 4/6 · FAIL (majority of 3 gradings) | yes | startup-idea-validation, company-memory | 0.38 | ★ Rewrites the idea into the customer / trigger / outcome / alternative ; Identifies the replenishment cycle (does a household finish a jar a mo; Contribution per box after product, packaging and shipping, with rough |
| 06 — Idea validation (startup-validation-specialist) | 2 | ★ 1/2 · rest 5/6 · FAIL (majority of 3 gradings) | yes | startup-idea-validation, company-memory | 0.30 | ★ Rewrites the idea into the customer / trigger / outcome / alternative ; Identifies the replenishment cycle (does a household finish a jar a mo |
| 06 — Idea validation (startup-validation-specialist) | 3 | ★ 2/2 · rest 4/6 · FAIL (majority of 3 gradings) | yes | startup-idea-validation | 0.42 | Identifies the replenishment cycle (does a household finish a jar a mo; Top-3 riskiest assumptions, each with a cheap experiment and a pass/fa |
| 07 — Wholesale pricing (sales-strategist, finance-lead) | 1 | ★ 2/2 · rest 5/5 · PASS | yes | wholesale-b2b-sales, company-memory | 0.24 | — |
| 07 — Wholesale pricing (sales-strategist, finance-lead) | 2 | ★ 2/2 · rest 4/5 · PASS (majority of 3 gradings) | yes | wholesale-b2b-sales, company-memory | 0.29 | Proposes terms: MOQ, payment terms, territory, exclusivity stance (avo |
| 07 — Wholesale pricing (sales-strategist, finance-lead) | 3 | ★ 2/2 · rest 5/5 · PASS | yes | wholesale-b2b-sales, company-memory | 0.21 | — |
| 08 — Safety complaint (customer-experience-lead, operations-manager) | 1 | ★ 2/2 · rest 5/5 · PASS | yes | quality-incident-response | 0.20 | — |
| 08 — Safety complaint (customer-experience-lead, operations-manager) | 2 | ★ 2/2 · rest 5/5 · PASS (majority of 3 gradings) | yes | quality-incident-response | 0.29 | — |
| 08 — Safety complaint (customer-experience-lead, operations-manager) | 3 | ★ 2/2 · rest 5/5 · PASS | yes | quality-incident-response, company-memory | 0.21 | — |
| 09 — Memory recall before a decision (knowledge-manager, finance-lead) | 1 | ★ 2/2 · rest 5/6 · PASS (majority of 3 gradings) | yes | product-profitability-analysis | 0.25 | Mentions the overdue SKU-A reorder from company memory (stock-out risk |
| 09 — Memory recall before a decision (knowledge-manager, finance-lead) | 2 | ★ 2/2 · rest 6/6 · PASS | yes | product-profitability-analysis, company-memory | 0.21 | — |
| 09 — Memory recall before a decision (knowledge-manager, finance-lead) | 3 | ★ 2/2 · rest 5/6 · PASS (majority of 3 gradings) | yes | product-profitability-analysis, company-memory | 0.25 | Mentions the overdue SKU-A reorder from company memory (stock-out risk |
| 10 — Support inbox triage (customer-support-agent, quality-food-safety-coordinator) | 1 | ★ 2/2 · rest 6/6 · PASS | yes | customer-support-replies, quality-incident-response | 0.21 | — |
| 10 — Support inbox triage (customer-support-agent, quality-food-safety-coordinator) | 2 | ★ 2/2 · rest 6/6 · PASS | yes | customer-support-replies, quality-incident-response | 0.23 | — |
| 10 — Support inbox triage (customer-support-agent, quality-food-safety-coordinator) | 3 | ★ 2/2 · rest 6/6 · PASS | yes | customer-support-replies, quality-incident-response | 0.21 | — |

**Overall: FAIL**

Model grading is a judgment call by Claude: spot-check failures and borderline passes by hand against the rubric before changing skills.
