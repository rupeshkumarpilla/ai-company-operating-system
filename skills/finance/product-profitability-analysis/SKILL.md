---
name: product-profitability-analysis
description: Calculate per-product (SKU) contribution margin from sales and unit-cost data, classify the portfolio (stars, volume drivers, niche, review), find the Pareto SKUs, test price changes with volume break-even, and recommend price, cost, mix, bundling or discontinuation actions. Use when asked which products make money, for SKU/product profitability, margin analysis, or before pricing, discount and range decisions.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 2.0.0
---

# Product Profitability Analysis

## When to use
Range reviews, pricing/discount decisions, "which products make money". For whole-company P&L use
`financial-analyst`; for channel cost-to-serve use `channel-economics`.

## Inputs
Sales lines `sku, qty, revenue` (net); unit costs `sku, unit_cogs` (+ shipping, fees, other variable);
margin floor from company.json `constraints.min_gross_margin_pct`; any planned price change.

## Method
0. **Recall first** (company memory, ≈ 2 KB): if `companies/<slug>/memory/` exists, run
   `python3 "${CLAUDE_SKILL_DIR}/../company-memory/scripts/memory.py" context "<pricing, discounts and the products involved>"`
   (plugin install: `${CLAUDE_SKILL_DIR}/../../shared/company-memory/scripts/memory.py`). Apply active
   decisions, cite `[memory:<id>]`, and name open or overdue items it lists. Then use current data.
1. `python3 "${CLAUDE_SKILL_DIR}/scripts/profitability.py" sales.csv costs.csv --floor <pct> [--price-change -10] --json`
2. **Resolve `missing_cost_skus`** before conclusions; never assume zero cost.
3. **Portfolio map** (script `class`):
   - *star* — protect availability and price; first in promotion calendar.
   - *volume-driver* — high revenue, weaker margin: cost-down, small price rises, pack-size changes.
   - *niche* — high margin, low volume: test visibility/bundling; keep if it builds brand.
   - *review* — low/low: reprice, bundle, change channel, or discontinue.
4. **Pareto**: SKUs producing 80 % of contribution — supply and quality priority.
5. **Price tests**: `volume_change_needed_pct` shows the volume change required to keep contribution flat.
   For a cut: compare against realistic elasticity; for an increase it is the volume you can afford to lose.
6. **Allocated view (optional)**: if fixed costs specific to a SKU exist (moulds, listing fees, dedicated
   staff), subtract them to get product profit; keep shared overhead out of SKU decisions.
7. Recommend per class with sized impact and the evidence needed before irreversible moves.

## Decision rules
- A discount whose required volume uplift exceeds plausible demand response → reject the discount.
- A SKU whose margin after the discount falls below the floor → **exclude it from the discount** and say so.
  Do not offer it at or near cost instead, unless inventory data shows aged or expiring stock (then it is a
  clearance decision with its own approval).
- Below-floor SKU that is a traffic driver or bundle anchor → keep only with an explicit cross-sell case.
- Discontinue only if contribution after SKU-specific fixed costs is negative **and** no strategic role;
  discontinuation is a human decision (approval gate).
- Missing cost on a top-revenue SKU → finding is "data gap", not "profitable".

## Quality bar
- [ ] Margins per SKU with floor flags. [ ] Missing costs listed. [ ] Portfolio map and Pareto shown.
- [ ] Price changes tested with break-even volume. [ ] Contribution vs net profit distinction stated.

## Answer must include (discount or price-change requests)
- [ ] Per SKU: margin after the change, required volume uplift, and include / exclude.
- [ ] Every SKU below the floor after the change named and explicitly excluded.
- [ ] Risks: pull-forward (sales moved from later full-price weeks), cannibalisation of full-price sales,
      and a missing baseline for the period (e.g. no prior-year data for the season).
- [ ] A better-targeted alternative with its own test: metric, pass/fail threshold, duration.

## Failure modes
Using list price instead of net; forgetting returns, packaging, payment fees; allocating shared overhead
per unit and killing profitable SKUs; deep discounts on low-margin items; ignoring cannibalisation.

## Output
SKU table (margin, class, contribution, flags), Pareto list, price-test table, 3–5 actions with impact,
assumptions and data gaps. Price changes and discontinuations are proposals pending approval.
