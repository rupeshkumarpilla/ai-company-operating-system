---
name: business-model-analysis
description: Design or stress-test a business model — value proposition, segments, channels, revenue streams, cost structure and unit economics (contribution margin, CAC, LTV, payback, break-even, cash conversion) with sensitivity analysis and model comparison (D2C, wholesale, marketplace, subscription). Use when choosing between business models, pricing a new offer, checking whether economics work, or preparing the model section of a business plan.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 2.0.0
---

# Business Model Analysis

## When to use
New model, new channel, new pricing, investor/bank plan, or "does this make money?". For per-SKU margins on
existing sales data use `product-profitability-analysis`; for channel cost-to-serve use `channel-economics`.

## Inputs
Price points; unit costs (COGS, packaging, fulfilment, payment fees, returns rate); acquisition spend and
new customers by channel; purchase frequency and retention; fixed costs; working-capital terms (supplier,
inventory days, customer payment terms). Missing COGS blocks the work.

## Method
0. **Recall first** (company memory, ≈ 2 KB): if `companies/<slug>/memory/` exists, run
   `python3 "${CLAUDE_SKILL_DIR}/../company-memory/scripts/memory.py" context "<the business model and channel>"`
   (plugin install: `${CLAUDE_SKILL_DIR}/../../shared/company-memory/scripts/memory.py`). Apply active
   decisions, cite `[memory:<id>]`, and name open or overdue items it lists. Then use current data.
1. **Canvas in one line per block** — and mark which blocks are evidenced vs assumed.
2. **Unit economics per segment × channel** (`references/unit-economics-formulas.md`):
   contribution per order → contribution per customer over a stated horizon → CAC → LTV:CAC and payback.
3. **Cash conversion**: inventory days + receivable days − payable days. Wholesale and inventory-heavy models
   can be profitable yet cash-starved; quantify the working capital needed per £/$/€ of growth.
4. **Break-even**: fixed costs ÷ contribution per unit; months to break-even at the sales plan.
5. **Model comparison** table (D2C / wholesale / marketplace / subscription / hybrid): margin per unit,
   volume potential, CAC, cash cycle, control of brand/customer data, operational complexity.
6. **Sensitivity**: ±20 % on price, COGS, CAC, conversion, retention; tornado ranking of what moves
   contribution most. Name the single variable to protect or test.
7. Recommend the model (or mix) with conditions to revisit.

## Decision rules
- LTV horizon ≤ 24–36 months unless retention data supports longer; never infinite-horizon LTV.
- LTV:CAC < 1 → unprofitable growth; 1–3 → workable if payback fits cash; ≥ 3 with payback < 12 months → strong (state as rule of thumb, adjust to sector and cash position).
- Gross margin after fulfilment below the company floor → fix price/cost before scaling volume.
- Wholesale: our margin must stay ≥ floor **after** retailer margin; otherwise D2C-only or reprice.
- Subscription: only if there is a natural replenishment cycle; model churn explicitly.

## Quality bar
- [ ] Formulas visible and reproducible; units and periods stated.
- [ ] Each input tagged `[source]/[calc]/[assumption]`.
- [ ] Cash conversion and working capital addressed, not just P&L.
- [ ] Sensitivity with the top driver named.
- [ ] Recommendation with explicit conditions.

## Failure modes
Blended CAC hiding an expensive channel; ignoring returns, discounts and payment fees; revenue-based
"margins" without fulfilment; LTV from optimistic retention; forgetting cash tied up in inventory;
modelling scale economies not yet earned.

## Output
Model brief: canvas, unit-economics table per segment/channel, cash cycle, break-even, sensitivity tornado
(as a table), recommendation, assumptions register.
