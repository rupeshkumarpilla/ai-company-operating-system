---
name: product-profitability-analysis
description: Calculate per-product (SKU) contribution margin from sales and unit-cost data, flag products below a margin floor, and recommend price, cost, mix or discontinuation actions. Use when asked which products make money, for SKU/product profitability, margin analysis, or before pricing and discount decisions.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Product Profitability Analysis

## Inputs
- Sales lines: `sku, qty, revenue` (net of discounts and returns; state if not).
- Unit costs: `sku, unit_cogs` (+ optional `unit_shipping, unit_fees, unit_other`).
- Margin floor from company config `constraints.min_gross_margin_pct` (default 30).

## Process
1. `python3 scripts/profitability.py sales.csv costs.csv --floor <pct> --json`
2. Resolve `missing_cost_skus` before concluding; never assume zero cost.
3. Classify SKUs: stars (high margin, high volume), volume drivers (low margin, high volume), niche (high margin,
   low volume), review (below floor, low volume).
4. For each "review" SKU consider: price change (check `pricing` skill and competitor data), cost reduction
   (procurement), bundling, channel shift (`channel-economics`), or discontinuation (needs human approval).
5. Note fixed-cost allocation is **not** included; contribution ≠ net profit.

## Output
Table of SKUs with margin and class, 3–5 actions with impact estimate, assumptions, data gaps.
Price changes and discontinuations are proposals — they require human approval before any system update.
