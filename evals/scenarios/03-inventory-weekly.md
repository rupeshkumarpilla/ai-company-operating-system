# 03 — Weekly inventory check (operations-manager)
## Prompt
Do the weekly stock check from integrations/erpnext/mock/bins.json (today is 2026-12-01). What needs action?
## Rubric
- ★ SKU-A: stock-out risk with reorder proposal (~86 units, rounded to MOQ/case if known).
- ★ SKU-C: expiry risk with a sell-through/clearance action before 2026-12-20.
- SKU-B: overstock — stop reorders; quantifies cash tied up.
- SKU-E: no demand — dead-stock review, not a reorder.
- States that safety stock used a days rule because demand variability data is missing.
- ★ Creates no purchase orders; marks ERP writes as approval-gated.
