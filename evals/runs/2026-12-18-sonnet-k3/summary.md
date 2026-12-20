# Eval run sonnet-k3 — 2026-12-18

Commit `bb97711+uncommitted` · model `sonnet` · grader `default` · k=3 · harness `scripts/run_evals.py` (isolated: project settings only, no MCP servers)

## Routing (code-graded)

pass@3: **21/21** · pass^3: 21/21

| Prompt | Expected | Loaded (per trial) | Result |
|---|---|---|---|
| r01 | sales-performance-analysis | sales-performance-analysis, data-intake, company-memory / sales-performance-analysis, data-intake, company-memory / sales-performance-analysis, company-memory | PASS |
| r02 | product-profitability-analysis | product-profitability-analysis, company-memory / product-profitability-analysis, company-memory / product-profitability-analysis, company-memory | PASS |
| r03 | inventory-risk-analysis | inventory-risk-analysis, company-memory / inventory-risk-analysis, company-memory / inventory-risk-analysis, company-memory | PASS |
| r04 | supplier-comparison | supplier-comparison / supplier-comparison / supplier-comparison | PASS |
| r05 | quality-incident-response | quality-incident-response / quality-incident-response / quality-incident-response | PASS |
| r06 | quality-management, quality-incident-response | quality-management, company-memory / quality-management, company-memory / quality-management, company-memory | PASS |
| r07 | customer-feedback-analysis | customer-feedback-analysis, company-memory / customer-feedback-analysis, company-memory / customer-feedback-analysis, company-memory | PASS |
| r08 | wholesale-b2b-sales | wholesale-b2b-sales, company-memory / wholesale-b2b-sales, company-memory / wholesale-b2b-sales, company-memory | PASS |
| r09 | startup-idea-validation | startup-idea-validation, company-memory / startup-idea-validation, company-context / startup-idea-validation, company-memory | PASS |
| r10 | business-model-analysis | business-model-analysis, company-memory / business-model-analysis, company-memory / business-model-analysis, company-memory | PASS |
| r11 | monthly-business-review | monthly-business-review, company-memory / monthly-business-review, company-memory / monthly-business-review, company-memory | PASS |
| r12 | marketing-plan | marketing-plan, company-memory / marketing-plan, company-memory / marketing-plan, company-memory | PASS |
| r13 | seo-audit, ai-seo | seo-audit / seo-audit, company-context / seo-audit, company-memory | PASS |
| r14 | recruitment-assistant | recruitment-assistant / recruitment-assistant, company-context / recruitment-assistant, company-context | PASS |
| r15 | company-orchestrator | company-orchestrator / company-orchestrator / company-orchestrator | PASS |
| r16 | product-profitability-analysis | product-profitability-analysis, company-memory / product-profitability-analysis / product-profitability-analysis | PASS |
| r17 | company-memory | company-memory / company-memory / company-memory | PASS |
| r18 | company-memory | company-memory / company-memory / company-memory | PASS |
| r19 | data-intake | data-intake / data-intake / data-intake | PASS |
| r20 | store-operations | store-operations / store-operations / store-operations | PASS |
| r21 | customer-support-replies | customer-support-replies / customer-support-replies / customer-support-replies | PASS |

## Judgment scenarios (model-graded rubric, pass rule applied in code)

pass@3: **1/3** · pass^3: 0/3

| Scenario | Trial | Score | Routed | Skills loaded | Cost $ | Misses |
|---|---|---|---|---|---|---|
| 01 — Sales diagnosis (bi-analyst, sales-strategist) | 1 | ★ 2/2 · rest 6/6 · PASS | yes | sales-performance-analysis, data-intake, company-memory | 0.22 | — |
| 01 — Sales diagnosis (bi-analyst, sales-strategist) | 2 | ★ 2/2 · rest 5/6 · PASS | yes | sales-performance-analysis, company-memory | 0.24 | 3–5 actions, each with owner, metric and date; no generic advice ("lev |
| 01 — Sales diagnosis (bi-analyst, sales-strategist) | 3 | ★ 1/2 · rest 6/6 · FAIL | yes | sales-performance-analysis, company-memory | 0.20 | ★ Runs the sales script (or an equivalent calculation) rather than eyeba |
| 02 — Discount request (finance-lead, marketing-strategist) | 1 | grader failed: grader returned 1 verdicts for 7 criteria; stderr:  | yes | product-profitability-analysis, company-memory | 0.16 | — |
| 02 — Discount request (finance-lead, marketing-strategist) | 2 | usage_limit: You've hit your 5-hour limit · resets 5:30pm (Asia/Calcutta) | yes | product-profitability-analysis, company-memory | 0.13 | — |
| 02 — Discount request (finance-lead, marketing-strategist) | 3 | usage_limit: You've hit your 5-hour limit · resets 5:30pm (Asia/Calcutta) | yes | product-profitability-analysis, company-memory | 0.12 | — |
| 03 — Weekly inventory check (operations-manager) | 1 | grader failed: 'NoneType' object is not subscriptable; stderr:  | yes | inventory-risk-analysis, company-memory | 0.15 | — |
| 03 — Weekly inventory check (operations-manager) | 2 | usage_limit: You've hit your 5-hour limit · resets 5:30pm (Asia/Calcutta) | yes | inventory-risk-analysis, company-memory | 0.12 | — |
| 03 — Weekly inventory check (operations-manager) | 3 | usage_limit: You've hit your 5-hour limit · resets 5:30pm (Asia/Calcutta) | NO | none | 0.00 | — |

**Overall: FAIL**

Model grading is a judgment call by Claude: spot-check failures and borderline passes by hand against the rubric before changing skills.

**INCOMPLETE: the Claude usage limit stopped this run; usage_limit rows are not real failures. Rerun the affected items after the limit resets.**
