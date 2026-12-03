---
name: monthly-business-review
description: Prepare a monthly business review / management report that consolidates sales, marketing, finance, operations, customer and quality results against targets, with variances explained and decisions requested. Use for monthly or quarterly reviews, board or owner updates, management reports or "how did we do this month".
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Monthly Business Review (MBR)

## Inputs (read-only exports or provided files)
Sales lines, P&L/cash summary, marketing metrics, inventory snapshot, support/complaint counts, targets from
company config `objectives`.

## Process
1. Department sections are produced by their analyses: `sales-performance-analysis`,
   `product-profitability-analysis`, `inventory-risk-analysis`, `campaign-analytics`, `customer-feedback-analysis`,
   `financial-analyst`.
2. KPI table: actual vs target vs last month vs last year; variance % and RAG status.
3. Explain the 3 biggest variances with evidence (not narrative guesses).
4. Risks and issues, with owner. Decisions requested from leadership (explicit list).
5. Next-month priorities (max 5), each tied to an objective.

## Output
`templates/financial-reports/monthly-business-review.md`. One page summary first; appendices after.
Distribution to anyone outside the user is an external action → approval.
