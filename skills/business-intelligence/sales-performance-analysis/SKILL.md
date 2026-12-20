---
name: sales-performance-analysis
description: Diagnose sales performance from transaction exports (ERPNext, Shopify, CSV) — trend and growth, price-volume-mix revenue bridge, new vs returning customers, channel/region/SKU mix, customer concentration (top-5 share, HHI) and data quality — and turn it into quantified findings and actions. Use when asked how sales are doing, why revenue grew, fell, stalled or barely moved ("tell me why", "what happened to sales"), to explain a month-on-month change, for a sales performance report, or before setting sales targets.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 2.1.0
---

# Sales Performance Analysis

## When to use
Any "how are sales / why did revenue change" question. For margin questions add
`product-profitability-analysis`; for pipeline/forecast use `revenue-operations` / `commercial-forecaster`.

## Inputs
Transaction lines `date, sku, qty, revenue` + optional `channel, region, customer` (net of discounts; state
whether returns and tax are included). ≥ 3 months for trends; 13+ months to separate seasonality.

## Method
0. **Recall first** (company memory, ≈ 2 KB): if `companies/<slug>/memory/` exists, run
   `python3 "${CLAUDE_SKILL_DIR}/../company-memory/scripts/memory.py" context "<the period and products>"`
   (plugin install: `${CLAUDE_SKILL_DIR}/../../shared/company-memory/scripts/memory.py`). Apply active
   decisions, cite `[memory:<id>]`, and name open or overdue items it lists. Then use current data.
1. Locate data (user-named file, `companies/<slug>/data/`, `tests/fixtures/`, ERP exports) and run
   `python3 "${CLAUDE_SKILL_DIR}/scripts/sales_performance.py" <sales.csv> --json`. Use the script, not ad-hoc code, so numbers are reproducible.
2. **Data quality first**: months covered, zero/negative lines, gaps, currency mixing, duplicate orders,
   definition changes. If quality issues touch > 2 % of revenue, report them before any conclusion.
3. **Revenue bridge** (last two months, from `pvm_bridge_last_two_months`): price + volume + mix + new SKUs +
   lost SKUs = total change. The largest absolute component is the headline driver.
4. **Customer engine**: revenue from new vs returning customers; if growth relies on new customers while
   returning revenue falls, flag retention (route to `churn-prevention`).
5. **Concentration**: top-5 share and HHI (< 1,500 unconcentrated; 1,500–2,500 moderate; > 2,500 high —
   antitrust convention, used here as a heuristic). High concentration = key-account risk.
6. **Mix**: channel/region/SKU shares and their change; Pareto of SKUs.
7. **Root cause**: for the headline driver, drill down one level (which SKU/channel/region/customer) and
   check one external cause (seasonality, price change, campaign timing). **Always look for stock data**
   (`stock.csv`, ERP bins) and run `inventory-risk-analysis`: a falling-volume SKU at stock-out risk points to a
   supply problem. Separate facts from hypotheses.
8. **Actions**: 3–5, each tied to a driver with sized impact (e.g. "recover volume on SKU-A: +X/month if
   stock-outs eliminated [calc]"), owner, metric, date.

## Decision rules
- < 3 months of data → no trend claims; < 13 months → say seasonality cannot be separated from trend.
- Growth explained mostly by price with falling volume → warn about elasticity and churn risk.
- Volume decline concentrated in one SKU with stock-outs → supply problem, not demand; route to operations.
- Top-5 share > 50 % or HHI > 2,500 → add a key-account risk and diversification action.
- Month-on-month moves within normal noise (compare to the typical monthly change) → don't over-interpret.

## Quality bar
- [ ] Data-quality note first. [ ] Bridge components sum to total change.
- [ ] Headline driver identified with drill-down evidence. [ ] Concentration quantified.
- [ ] Actions sized, owned, dated. [ ] No customer personal data in the report.

## Failure modes
Calling a trend from one month; confusing price with mix effects; ignoring stock-outs as a cause; averaging
away a big-customer loss; presenting gross revenue as net; correlation stories without a mechanism.

## Output
`templates/financial-reports/sales-performance-report.md`: headline, KPI table, revenue bridge table,
drivers with evidence, actions, data caveats.

**Answer must include** (check before replying):
- [ ] what the data cannot show (traffic, conversion, lost orders, stock-outs) and which export would test the main hypothesis
- [ ] 3–5 actions, each with owner, metric, target and date (a "don't do X" is a decision, not an action)
