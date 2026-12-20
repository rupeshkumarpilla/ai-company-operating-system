---
name: supplier-comparison
description: Compare, rank and select suppliers on landed cost, lead time, on-time delivery, quality, MOQ and payment terms with transparent weights, a robustness check on the weights, and qualitative risk due diligence (certifications, financial stability, concentration, geography, ethics); produce a shortlist, RFQ and negotiation plan. Use when choosing or reviewing suppliers, sourcing a new material or product, or preparing a supplier shortlist or RFQ.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 2.0.0
---

# Supplier Comparison

## When to use
New sourcing, supplier review, dual-sourcing, cost-down. For spend-category strategy use
`procurement-optimizer`; for ongoing SLA scorecards use `vendor-management`.

## Inputs
Specification (with tolerances and certifications required); quotes normalised to the same quantity,
unit, currency, incoterms; lead time; on-time and defect history (or references); MOQ; payment terms;
freight and duty estimates.

## Method
0. **Recall first** (company memory, ≈ 2 KB): if `companies/<slug>/memory/` exists, run
   `python3 "${CLAUDE_SKILL_DIR}/../company-memory/scripts/memory.py" context "<the supplier and item>"`
   (plugin install: `${CLAUDE_SKILL_DIR}/../../shared/company-memory/scripts/memory.py`). Apply active
   decisions, cite `[memory:<id>]`, and name open or overdue items it lists. Then use current data.
1. **Normalise** quotes: same spec, quantity, currency (dated FX rate), incoterm. Compute landed cost
   (price × (1 + duty) + freight per unit) — the script does this when columns exist.
2. **Weights**: agree with the owner; quality-critical products (food, safety) raise defect/certification
   weight. Write weights down before scoring.
3. `python3 "${CLAUDE_SKILL_DIR}/scripts/supplier_score.py" suppliers.csv --weights w.json --json` → ranking + sensitivity.
4. **Robustness**: if `robust` is false, the decision hinges on the listed weights — say so and decide on
   those criteria explicitly (or get more data).
5. **Due diligence** (`references/due-diligence-checklist.md`): certifications, references, financial health,
   capacity, single-site risk, geography/logistics, ethics/compliance, contract terms.
6. **Total cost of ownership**: add quality failure cost (defect rate × cost per defect), inventory carrying
   from MOQ and lead time, and payment-term financing.
7. **Tie it to stock now**: find the item's current stock and demand (stock file, ERP export or
   `inventory-risk-analysis`). Days of cover = on hand ÷ daily demand `[calc]`; compare with each supplier's lead
   time — if cover < lead time, a stock-out is likely before the first delivery, which favours the shortest lead
   time for the next order even if another supplier wins overall. Convert each MOQ into days of stock
   (MOQ ÷ daily demand) and cash tied up (MOQ × landed unit cost) `[calc]`; flag MOQs above ~90 days or above
   the item's shelf-life window.
8. **Recommend** primary + backup; define RFQ questions and negotiation levers (volume commitment, payment
   terms, MOQ, price breaks, consignment).

## Decision rules
- Missing mandatory certification → exclude regardless of score.
- Ranking not robust → decide on the flipping criteria with the owner; don't hide it behind a single score.
- > 70 % of a critical item from one supplier or region → qualify a backup.
- Lowest price with defect rate ≥ 2× the alternative → compute TCO before choosing it.
- Contacting suppliers, sending RFQs or signing → external actions with approval.

## Quality bar
- [ ] Quotes normalised; landed cost shown. [ ] Weights stated before scoring. [ ] Sensitivity reported.
- [ ] Due-diligence findings per shortlisted supplier. [ ] Primary + backup with rationale.

## Failure modes
Comparing ex-works with delivered prices; ignoring MOQ-driven inventory cost; tuning weights to justify a
favourite; single-sourcing critical items; trusting claimed certifications without evidence.

## Output
Comparison table (landed cost, scores, components), sensitivity note, due-diligence summary, TCO view,
recommendation, RFQ draft and negotiation plan.

**Answer must include** (check before replying):
- [ ] for the cheapest supplier, why it wins or loses on total cost of ownership: defect rate AND on-time rate AND lead time
- [ ] due-diligence checks still open: food-safety/quality certification, capacity, references, financial health
- [ ] primary and backup supplier
