#!/usr/bin/env python3
"""Inventory risk classification (stdlib only).

stock.csv columns: sku, on_hand, on_order, lead_time_days, avg_daily_demand, unit_cost[, expiry_date]
  or --erpnext-json FILE: list of ERPNext Bin-like records
  {item_code, actual_qty, ordered_qty, lead_time_days, avg_daily_demand, valuation_rate[, expiry_date]}
Usage: inventory_risk.py (stock.csv | --erpnext-json bins.json) [--safety-days 7] [--overstock-days 120]
       [--today YYYY-MM-DD] [--json]
"""
import csv
import json
import math
import sys
from datetime import date


def from_erpnext(path):
    recs = json.load(open(path))
    return [{"sku": r["item_code"], "on_hand": r.get("actual_qty", 0), "on_order": r.get("ordered_qty", 0),
             "lead_time_days": r.get("lead_time_days", 0), "avg_daily_demand": r.get("avg_daily_demand", 0),
             "unit_cost": r.get("valuation_rate", 0), "expiry_date": r.get("expiry_date", "")} for r in recs]


def analyse(items, safety_days=7, overstock_days=120, today=None):
    today = today or date.today()
    out = []
    for it in items:
        on_hand = float(it["on_hand"])
        on_order = float(it.get("on_order") or 0)
        lead = float(it.get("lead_time_days") or 0)
        demand = float(it.get("avg_daily_demand") or 0)
        cost = float(it.get("unit_cost") or 0)
        cover = math.inf if demand == 0 else (on_hand + on_order) / demand
        risks = []
        if demand > 0 and cover < lead + safety_days:
            risks.append("stockout")
        if cover > overstock_days:
            risks.append("overstock" if demand > 0 else "no_demand")
        exp = it.get("expiry_date") or ""
        if exp:
            days_left = (date.fromisoformat(exp) - today).days
            if demand == 0 or on_hand / demand > days_left:
                risks.append("expiry")
        target = demand * (lead + safety_days)
        reorder = max(0.0, math.ceil(target - on_hand - on_order)) if "stockout" in risks else 0
        out.append({"sku": it["sku"], "days_of_cover": None if cover == math.inf else round(cover, 1),
                    "risks": risks, "suggested_reorder_qty": reorder,
                    "stock_value": round(on_hand * cost, 2)})
    out.sort(key=lambda r: (not r["risks"], r["days_of_cover"] if r["days_of_cover"] is not None else 1e9))
    return {"items": out,
            "at_risk": [r["sku"] for r in out if r["risks"]],
            "total_stock_value": round(sum(r["stock_value"] for r in out), 2)}


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    items = from_erpnext(opt("--erpnext-json", None)) if "--erpnext-json" in argv else list(csv.DictReader(open(argv[0], newline="")))
    today = date.fromisoformat(opt("--today", date.today().isoformat()))
    res = analyse(items, float(opt("--safety-days", 7)), float(opt("--overstock-days", 120)), today)
    if "--json" in argv:
        print(json.dumps(res, indent=2))
    else:
        for r in res["items"]:
            cover = "n/a" if r["days_of_cover"] is None else f"{r['days_of_cover']}d"
            print(f"{r['sku']:<12} cover {cover:>8}  risks {','.join(r['risks']) or '-':<22} reorder {r['suggested_reorder_qty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
