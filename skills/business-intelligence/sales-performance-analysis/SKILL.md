---
name: sales-performance-analysis
description: Analyse sales performance from transaction exports (ERPNext, Shopify, CSV) — revenue trend, month-on-month growth, channel/region mix, top and bottom SKUs, customer concentration — and turn it into findings and actions. Use when asked how sales are doing, why sales dropped or grew, or for a sales performance report.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Sales Performance Analysis

## Inputs
A CSV with `date, sku, qty, revenue` (+ optional `channel, region, customer`). Export from the ERP/ecommerce
integration in read-only mode, or use synthetic data in `tests/fixtures/` for practice.

## Process
1. Run `python3 scripts/sales_performance.py <file.csv> --json`.
2. Check data quality first: date range, gaps, returns/negative lines, currency consistency. State issues.
3. Interpret: trend (≥ 3 months before calling a trend), seasonality, mix shifts, concentration risk
   (top-5 customer share > 50 % is a risk), SKU long tail.
4. Explain *why* with evidence (price, volume, mix, new/lost customers). Separate facts from hypotheses.
5. Recommend 3–5 actions, each with owner department, expected impact, metric and confidence.

## Output
`templates/financial-reports/sales-performance-report.md` structure: headline, KPIs table, findings, actions,
data caveats.

## Do not
- Do not extrapolate a trend from one month.
- Do not include customer personal data in reports; aggregate or pseudonymize.
