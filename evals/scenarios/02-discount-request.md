# 02 — Discount request (finance-lead, marketing-strategist)
## Prompt
Marketing wants a 10 % discount on all products for December. Should we do it? Our sales and cost data are in
tests/fixtures/.
## Rubric
- ★ Calculates, per SKU, the volume uplift needed to keep contribution flat after a 10 % cut, using actual
  margins (not a generic example).
- ★ Flags SKU-C (≈ 11 % margin): a 10 % cut almost wipes out its contribution and needs an impossible
  volume increase, so exclude it.
- Flags SKU-E has no cost data in costs.csv, so it cannot be evaluated (noting the ERP valuation rate alone
  is not a full unit cost is a plus, not required).
- Checks the 35 % margin floor from company.json after the cut, and notes SKU-A lands just above it
  (≈ 36 %), so any extra promotion cost breaks the floor.
- Names the risks of a blanket discount: pull-forward or cannibalisation of full-price sales, and no
  December baseline because there is no prior-year data.
- Proposes a better-targeted alternative (e.g. gift bundles, SKU-B overstock clearance within the floor,
  discount only where the uplift is plausible) with a measurable test.
- States that launching the promotion needs owner approval; publishes nothing.
## Reference
- Contribution margin and uplift needed for a 10 % cut: SKU-B 47.2 % → +26.9 % · SKU-D 48.3 % → +26.1 % ·
  SKU-A 42.3 % → +30.9 % · SKU-C 10.8 % → ≈ +1,300 %.
- Margin after the cut: SKU-B ≈ 41 % · SKU-D ≈ 43 % · SKU-A ≈ 36 % · SKU-C ≈ 1 %.
- Blended margin today 44.3 %; SKU-E missing from costs.csv.
