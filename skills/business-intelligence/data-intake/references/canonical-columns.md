# Canonical columns (what the analysis scripts read)

| Kind | Required | Optional |
|---|---|---|
| sales | date, sku, qty, revenue | channel, region, customer, currency |
| costs | sku, unit_cogs | unit_shipping, unit_fees |
| stock | sku, on_hand, avg_daily_demand, lead_time_days | on_order, unit_cost, expiry_date |
| suppliers | supplier, unit_price, lead_time_days | on_time_rate, defect_rate, moq, payment_terms_days |

Common export names are mapped automatically (e.g. Shopify `Lineitem sku`, `Lineitem quantity`, `Created at`;
ERPNext `item_code`, `actual_qty`, `posting_date`). Anything else: `--map map.json` with
`{"canonical": "their column"}`.
