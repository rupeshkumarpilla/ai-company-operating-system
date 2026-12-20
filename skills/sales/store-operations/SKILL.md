---
name: store-operations
description: Run the online store day to day (Shopify or similar) — product listing quality, prices and stock shown, promotions and discount codes set up correctly, checkout and shipping settings, order problems and store KPIs (conversion, AOV, abandoned checkouts). Use for "check the shop", product page updates, setting up a sale or code, order issues, or a weekly store review. Prepares changes as drafts for approval; never publishes or changes live prices itself.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Store Operations

The shop is the till. Small listing and setup errors cost sales every day; catch them weekly.

## When to use
- Weekly store review; new or changed product listing; a promotion or discount code; order or checkout issues.
- Not for pricing strategy (`product-profitability-analysis`, `pricing`) or campaign planning (`marketing-plan`).

## Inputs
- Store exports (products, orders, abandoned checkouts) checked with `data-intake`; company.json (margin floor,
  approvals); memory (`company-memory`) for active promotion and pricing decisions.
- Live store access only through the ecommerce integration, read-only by default.

## Method
0. Recall active pricing/promotion decisions from company memory; they bind.
1. **Listing audit** (`references/listing-checklist.md`) for each active product: title, photos, price = approved
   price, stock shown = stock on hand, honest claims only (no unverified health or origin claims), shipping info.
2. **Promotion setup check**: code, scope (which SKUs), dates, stacking, minimum order, margin after discount ≥
   floor (`[calc]` with `product-profitability-analysis`); excluded SKUs really excluded.
3. **Orders**: unfulfilled > 2 days, failed payments, refunds, repeated complaints → route safety/quality issues to
   `quality-incident-response`, others to `customer-support-replies`.
4. **KPIs** (week vs previous 4-week average): sessions, conversion rate, AOV, abandoned checkout rate, top
   products; state the data stamp.
5. **Change list**: each proposed store change as a draft with before/after, reason and expected effect, for
   owner approval.

## Decision rules
- Any live change (price, stock, publish, discount code, theme) → draft + owner approval; never apply directly.
- Discount below the margin floor → reject or escalate to finance-lead.
- Conversion down > 20 % week on week with stable traffic → check checkout, shipping costs and stock-outs first.
- Product claims (health, organic, origin, awards) need evidence on file; otherwise remove from the draft.

## Quality bar
- [ ] Every finding cites the export or page. [ ] Promotions checked against the margin floor.
- [ ] Changes are drafts with approval listed. [ ] Data stamp present.

## Failure modes
Changing live settings; trusting the store's stock figure over the warehouse; promotions that stack below
cost; unverified claims on product pages; reporting KPIs from stale exports.

## Output
Store review: issues (severity, evidence, fix), KPI table, draft change list awaiting approval.
