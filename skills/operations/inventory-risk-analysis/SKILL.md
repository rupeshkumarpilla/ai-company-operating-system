---
name: inventory-risk-analysis
description: Identify and prioritise inventory risks — stockouts, overstock, dead stock and expiry — using demand, demand variability, lead times and service level; compute safety stock, reorder points, ABC classes and EOQ from CSV or ERPNext stock data; propose reorder quantities and clearance actions. Use for inventory monitoring, reorder planning, stock health checks, working-capital reduction or "what will run out".
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 2.0.0
---

# Inventory Risk Analysis

## When to use
Weekly stock health, reorder planning, cash tied up in stock, expiring goods. For supplier choice use
`supplier-comparison`; for production capacity use `capacity-planner`.

## Inputs
Per SKU: on hand, on order, lead time (days, actual not quoted), average daily demand (last 8–13 weeks,
excluding stock-out days), optional daily demand std dev, unit cost, expiry date, order cost and annual
holding rate. ERPNext Bin-shaped JSON supported (`integrations/erpnext/mock/bins.json`).

## Method
0. **Recall first** (company memory, ≈ 2 KB): if `companies/<slug>/memory/` exists, run
   `python3 "${CLAUDE_SKILL_DIR}/../company-memory/scripts/memory.py" context "<the items and suppliers>"`
   (plugin install: `${CLAUDE_SKILL_DIR}/../../shared/company-memory/scripts/memory.py`). Apply active
   decisions, cite `[memory:<id>]`, and name open or overdue items it lists. Then use current data.
1. `python3 "${CLAUDE_SKILL_DIR}/scripts/inventory_risk.py" stock.csv --service-level <0.90–0.99> --json` (or `--erpnext-json`).
2. **Validate data**: negative stock, zero lead times, demand spikes from one-off orders, stale on-order
   lines. Fix or flag before acting.
3. **Safety stock**: SS = z × σ_daily × √LT (script uses `demand_std` when present); without variability
   data it falls back to safety days — say so. Service level by ABC: A 97–99 %, B 95 %, C 90 % (heuristic).
4. **Reorder logic**: reorder when inventory position (on hand + on order) < ROP = d × LT + SS.
   Order quantity = max(ROP − position, EOQ, MOQ), rounded to case packs.
5. **Prioritise**: stock-outs on A items → expiry (value at risk) → overstock by tied-up value.
6. **Actions**: reorders (proposals), expedite vs accept stock-out (compare margin lost vs expedite cost),
   transfers, clearance via bundles/promotions (with marketing, respecting margin floor), parameter fixes
   (lead times, SS, MOQs), and dead-stock write-down proposals for finance.

## Decision rules
- Position < ROP on an A item → reorder now; if lead time > days of cover → also evaluate expediting.
- Cover > overstock threshold → stop reorders, propose clearance only if margin floor is kept.
- Expiry: projected sell-through days > days to expiry → act at least one promotion cycle ahead.
- Demand with high variability (σ/d > 1) and low volume → consider make/buy-to-order instead of stocking.
- Any PO or stock adjustment → proposal; ERP write requires approval.

## Quality bar
- [ ] Data issues listed first. [ ] SS method stated per SKU. [ ] Every at-risk SKU has an action.
- [ ] Reorder qty respects MOQ/case pack. [ ] Overstock value quantified.

## Failure modes
Average demand including stock-out days (understates demand); quoted instead of actual lead times; one
safety-days rule for all SKUs; ignoring on-order stock; clearing stock below cost without approval.

## Output
Risk table (SKU, ABC, cover, ROP, risks, reorder), cash tied up in overstock, prioritised action list,
parameter changes. All ERP actions are proposals.
