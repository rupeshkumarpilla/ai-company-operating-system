---
name: supplier-comparison
description: Compare and rank suppliers on price, lead time, on-time delivery, quality, MOQ and payment terms with transparent weights, plus qualitative risk checks. Use when choosing or reviewing suppliers, sourcing a new material or product, or preparing a supplier shortlist or RFQ.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Supplier Comparison

## Process
1. Gather comparable quotes (same spec, incoterms, currency, quantity). Normalise before scoring.
2. Agree weights with the user (default in script; adjust to company priorities, e.g. quality-critical food
   products → raise `defect_rate`).
3. `python3 scripts/supplier_score.py suppliers.csv --weights w.json --json`
4. Add qualitative checks the score cannot capture: certifications (e.g. ISO 9001, food safety), financial
   stability, single-source dependency, geography/logistics risk, ethical sourcing, contract terms.
5. Recommend primary + backup supplier; list questions for the RFQ round.

Related: `procurement-optimizer`, `vendor-management` (imported). Supplier research uses public sources only;
contacting suppliers is an external action requiring approval.
