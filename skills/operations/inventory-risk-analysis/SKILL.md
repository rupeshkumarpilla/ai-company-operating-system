---
name: inventory-risk-analysis
description: Identify inventory risks — stockouts, overstock, dead stock and expiry — from stock levels, demand and lead times (CSV or ERPNext stock data), and propose reorder quantities and clearance actions. Use for inventory monitoring, reorder planning, stock health checks or "what will run out".
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Inventory Risk Analysis

## Inputs
`sku, on_hand, on_order, lead_time_days, avg_daily_demand, unit_cost[, expiry_date]` as CSV, or ERPNext Bin-like
JSON (see `integrations/erpnext/mock/bins.json`). Average daily demand = last 30–90 days of sales ÷ days.

## Process
1. `python3 scripts/inventory_risk.py stock.csv --safety-days <n> --json` (or `--erpnext-json bins.json`).
2. Validate data: negative stock, missing lead times, demand spikes. Report data gaps first.
3. Prioritise: stockouts on top-revenue SKUs → expiry → overstock by tied-up value.
4. Recommend: reorder quantities (round to supplier MOQ — see `supplier-comparison`), transfers, promotions or
   bundles for overstock/expiry (coordinate with marketing), and parameter changes (safety stock, lead times).

## Approval
Purchase orders, stock adjustments and ERP writes are **proposals only**. Creating them in ERPNext requires a
human approval gate (`docs/permissions/approval-gates.md`).
