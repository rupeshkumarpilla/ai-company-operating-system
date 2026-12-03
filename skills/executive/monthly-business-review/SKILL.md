---
name: monthly-business-review
description: Prepare a monthly or quarterly business review / management report that consolidates sales, marketing, finance, operations, customer and quality results against targets, explains material variances by driver, surfaces risks early and asks leadership for specific decisions. Use for monthly or quarterly reviews, board or owner updates, management reports or "how did we do this month".
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 2.0.0
---

# Monthly Business Review (MBR)

An MBR exists to change decisions, not to report activity.

## When to use
Month/quarter close, owner or board update. Not for a deep dive on one function — use that function's skill.

## Inputs
Targets from company.json `objectives`; read-only exports: sales lines, P&L/cash, marketing metrics,
inventory snapshot, support/complaints. Same definitions as last month (note any change).

## Method
1. **Lock definitions**: each KPI's formula, source system, period; flag any restatement vs last month.
2. **KPI table**: actual · target · prior month · same month last year · variance (abs and %) · RAG
   (green ≥ 100 % of target; amber 90–99 %; red < 90 % — or the company's own thresholds) · trend (3-month).
3. **Materiality**: explain only variances above threshold (e.g. > 5 % and > a fixed amount). Explain each
   with a driver bridge (revenue: volume, price, mix, new vs returning customers; margin: price, cost, mix;
   cash: profit, working capital, capex).
4. **Department sections** from their analyses: `sales-performance-analysis`, `product-profitability-analysis`,
   `inventory-risk-analysis`, `campaign-analytics`, `customer-feedback-analysis`, `financial-analyst`.
   Each section: 3 bullets max — what happened, why, what we do.
5. **Forward look**: next-month forecast vs target, leading indicators (pipeline, traffic, stock cover,
   backlog), top 3 risks with probability × impact and owner.
6. **Decisions requested**: explicit, each with options, recommendation, deadline.
7. **Commitments review**: last month's actions — done / late / dropped, with reason.

## Decision rules
- Red KPI two months running → mandatory corrective-action item with owner and date.
- Variance explained by "timing" twice in a row → treat as a real miss.
- Forecast below target with no plan → escalate as a decision, not a footnote.
- Data quality issue affecting a KPI → show the KPI greyed with the issue, never silently patched.

## Quality bar
- [ ] One-page summary readable in 2 minutes; KPIs with targets and RAG.
- [ ] Every material variance has a quantified driver bridge.
- [ ] Decisions requested are explicit and dated.
- [ ] Last month's commitments tracked.
- [ ] Sources and definitions listed in appendix.

## Failure modes
Activity lists ("we posted 30 times"); vanity metrics; explaining every small variance; changing KPI
definitions silently; narrative not backed by numbers; no decisions asked; good news first, bad news buried.

## Output
`templates/financial-reports/monthly-business-review.md`. Distribution beyond the user is an external
action → approval.
