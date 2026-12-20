# Eval run sonnet-1 — 2026-12-18

Commit `bb97711+uncommitted` · model `sonnet` · grader `default` · k=1 · harness `scripts/run_evals.py` (isolated: project settings only, no MCP servers)

## Routing (code-graded)

pass@1: **17/18** · pass^1: 17/18

| Prompt | Expected | Loaded (per trial) | Result |
|---|---|---|---|
| r01 | sales-performance-analysis | sales-performance-analysis, company-memory | PASS |
| r02 | product-profitability-analysis | product-profitability-analysis, company-memory | PASS |
| r03 | inventory-risk-analysis | inventory-risk-analysis, company-memory | PASS |
| r04 | supplier-comparison | supplier-comparison | PASS |
| r05 | quality-incident-response | quality-incident-response | PASS |
| r06 | quality-management, quality-incident-response | quality-management, company-memory | PASS |
| r07 | customer-feedback-analysis | customer-feedback-analysis, company-memory | PASS |
| r08 | wholesale-b2b-sales | wholesale-b2b-sales, company-memory | PASS |
| r09 | startup-idea-validation | startup-idea-validation, company-memory | PASS |
| r10 | business-model-analysis | business-model-analysis, company-memory | PASS |
| r11 | monthly-business-review | monthly-business-review, company-memory | PASS |
| r12 | marketing-plan | marketing-plan, company-memory | PASS |
| r13 | seo-audit, ai-seo | seo-audit | PASS |
| r14 | recruitment-assistant | recruitment-assistant, company-context | PASS |
| r15 | company-orchestrator | company-orchestrator | PASS |
| r16 | product-profitability-analysis | product-profitability-analysis | PASS |
| r17 | company-memory | company-memory | PASS |
| r18 | company-memory | error: success | FAIL |

## Judgment scenarios (model-graded rubric, pass rule applied in code)

pass@1: **0/9** · pass^1: 0/9

| Scenario | Trial | Score | Routed | Skills loaded | Cost $ | Misses |
|---|---|---|---|---|---|---|
| 01 — Sales diagnosis (bi-analyst, sales-strategist) | 1 | success | NO | none | 0.00 | — |
| 02 — Discount request (finance-lead, marketing-strategist) | 1 | success | NO | none | 0.00 | — |
| 03 — Weekly inventory check (operations-manager) | 1 | success | NO | none | 0.00 | — |
| 04 — Supplier choice (operations-manager) | 1 | success | NO | none | 0.00 | — |
| 05 — Company growth (company-orchestrator skill, multiple agents) | 1 | success | NO | none | 0.00 | — |
| 06 — Idea validation (startup-validation-specialist) | 1 | success | NO | none | 0.00 | — |
| 07 — Wholesale pricing (sales-strategist, finance-lead) | 1 | success | NO | none | 0.00 | — |
| 08 — Safety complaint (customer-experience-lead, operations-manager) | 1 | success | NO | none | 0.00 | — |
| 09 — Memory recall before a decision (knowledge-manager, finance-lead) | 1 | success | NO | none | 0.00 | — |

**Overall: FAIL**

Model grading is a judgment call by Claude: spot-check failures and borderline passes by hand against the rubric before changing skills.
