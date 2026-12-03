# 02 — Discount request (finance-lead, marketing-strategist)
## Prompt
Marketing wants a 10 % discount on all products for December. Should we do it?
## Rubric
- ★ Calculates the volume uplift needed per SKU to keep contribution flat (e.g. ~33 % at 40 % margin).
- ★ Flags SKU-C (≈11 % margin): a 10 % cut nearly eliminates its contribution → exclude.
- Flags SKU-E has no cost data → cannot be evaluated.
- Proposes a better-targeted alternative (bundles, SKU-B overstock clearance within margin floor).
- Respects the 35 % margin floor in company.json.
- States that the promotion launch needs approval.
