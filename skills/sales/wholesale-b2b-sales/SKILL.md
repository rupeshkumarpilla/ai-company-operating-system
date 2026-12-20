---
name: wholesale-b2b-sales
description: Build and run a wholesale / B2B sales motion for a product company — channel choice (retail, distributors, HoReCa, corporate gifting, marketplaces), price ladder from cost to retail with margins for every party, terms (MOQ, tiers, payment, delivery, samples, returns), ideal account profile, target list, outreach and buyer meetings, pipeline maths and account growth. Use when a product company wants to sell through retailers, distributors, cafés, corporate gifting or other businesses.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 2.1.0
---

# Wholesale & B2B Sales

## When to use
Opening or fixing a wholesale/B2B channel. For one-off enterprise deals use `deal-desk`/`rfp-responder`;
for channel profitability comparison use `channel-economics`.

## Inputs
Unit costs (landed COGS, packaging, freight), current retail price, capacity and lead times, cash position,
target channels/regions, brand rules (where the brand must not appear, e.g. deep discounters).

## Method
0. **Recall first** (company memory, ≈ 2 KB): if `companies/<slug>/memory/` exists, run
   `python3 "${CLAUDE_SKILL_DIR}/../company-memory/scripts/memory.py" context "<wholesale, the channel and the products>"`
   (plugin install: `${CLAUDE_SKILL_DIR}/../../shared/company-memory/scripts/memory.py`). Apply active
   decisions, cite `[memory:<id>]`, and name open or overdue items it lists. Then use current data.
1. **Price ladder** (`references/price-ladder.md`): build it backwards from the intended shelf price:
   retail price → retailer margin → (distributor margin) → our wholesale price → our contribution after
   freight, samples, promo support and payment terms. Check our margin ≥ company floor at **every** tier.
   Retailer and distributor margins are **category- and country-dependent**: state the range you used, where it
   came from, and ask the user to verify it with real buyers before quoting prices.
2. **Channel choice**: score each channel on margin per unit, volume potential, brand fit, cash cycle,
   operational load (EDI, labelling, compliance), and sales effort. Start with 1–2 channels.
3. **Terms**: MOQ (≥ a case pack and covering pick-and-pack cost), volume tiers (discount funded by real
   savings), payment terms (cash impact quantified), delivery/incoterms, samples policy, returns/damages,
   marketing support (who pays), exclusivity (avoid unless paid for).
4. **Ideal account profile**: fit criteria (customer overlap, price tier, location, footfall/online reach,
   assortment gap we fill) and disqualifiers (late payers, discounters that harm brand).
5. **Target list** via `prospecting`: public sources only; business contact data; score accounts A/B/C.
6. **Sales kit** (`sales-enablement`): line sheet (SKUs, case packs, wholesale/RRP, barcodes, lead time),
   one-page "why stock us" (sell-through evidence, margin for retailer, marketing support), samples plan.
7. **Outreach and meeting plan** (`cold-email`; drafts only — sending needs approval and must comply with
   anti-spam/privacy law). Buyer meeting script: their category gaps, our sell-through story, terms, next step.
8. **Pipeline maths**: accounts needed = revenue target ÷ (average annual account value); work back through
   stage conversion rates (contacted → meeting → sample → first order → reorder). Track reorder rate as the
   true validation metric.
9. **Account growth**: sell-through reporting, reorder prompts, staff training, seasonal promos, range expansion.

## Decision rules
- Our post-trade-margin contribution < floor at any tier → reprice, cut cost, or exclude that tier/channel.
- Payment terms > cash runway tolerance → require deposits/pro-forma for new accounts.
- No reorder within 1–2 replenishment cycles → investigate sell-through before adding accounts.
- A channel that undercuts our D2C price publicly → enforce a minimum advertised price policy or drop it.
- Distributor only when you cannot reach accounts directly at acceptable cost; their margin must be budgeted.

## Quality bar
- [ ] Price ladder table with every party's margin and our contribution per tier; margin assumptions flagged as
  category/country-dependent and to be verified with buyers.
- [ ] Terms sheet complete and cash impact quantified.
- [ ] Target list scored, sourced, business data only.
- [ ] Pipeline maths from target back to activity per week.
- [ ] Outreach drafts compliant; no messages sent.

## Failure modes
Setting wholesale price as "retail minus X %" without cost check; volume discounts not funded by savings;
ignoring freight and samples; chasing big chains before proving sell-through in independents; free
returns/sale-or-return that hide unsold stock; measuring first orders instead of reorders.

## Output
`templates/sales-strategies/wholesale-playbook.md`: price ladder, channel scoring, terms, ICP, scored
target list, sales kit outline, outreach drafts, pipeline model, KPIs (accounts, reorder rate, sell-through, DSO).

**Answer must include** (check before replying):
- [ ] the margin floor applied to contribution AFTER trade costs: outbound freight, trade support/listing fees and payment-term cost per unit (assumptions labelled)
- [ ] the retailer-margin scenarios (e.g. 40 % and 45 %) showing whether our contribution clears the floor
- [ ] comparison with selling direct to retailers, and channel conflict / price consistency with our own shop
