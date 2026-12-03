---
name: business-model-analysis
description: Design or stress-test a business model — value proposition, customer segments, channels, revenue streams, cost structure and unit economics (CAC, LTV, contribution margin, payback, break-even). Use when choosing between business models, pricing a new offer, checking whether economics work, or preparing the model section of a business plan.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Business Model Analysis

## Process
1. Fill a Business Model Canvas (one line per block) from company config + research.
2. Unit economics per primary segment/channel:
   - Contribution per order = price − variable costs (COGS, fulfilment, payment fees, returns).
   - CAC = acquisition spend ÷ new customers (by channel). LTV = contribution per order × orders per customer
     over a stated horizon (no infinite-horizon LTV).
   - Payback months = CAC ÷ monthly contribution per customer. Break-even units = fixed costs ÷ contribution/unit.
3. Compare model variants (D2C vs wholesale vs marketplace vs subscription) in one table; use `channel-economics`
   for channel cost-to-serve.
4. Sensitivity: ±20 % on price, COGS, CAC, conversion. Name the variable the model is most sensitive to.
5. Recommendation with the evidence quality noted.

Rules: show formulas; mark assumptions; never present projections as facts.
