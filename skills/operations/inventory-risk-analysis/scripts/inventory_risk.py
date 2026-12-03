#!/usr/bin/env python3
"""Inventory risk, safety stock, reorder point, ABC class and EOQ (stdlib only).

stock.csv columns: sku, on_hand, on_order, lead_time_days, avg_daily_demand, unit_cost
  optional: expiry_date (YYYY-MM-DD), demand_std (daily std dev), order_cost, holding_rate (annual, e.g. 0.25)
  or --erpnext-json FILE: list of ERPNext Bin-like records
  {item_code, actual_qty, ordered_qty, lead_time_days, avg_daily_demand, valuation_rate[, expiry_date, demand_std]}

Safety stock: z(service level) × demand_std × sqrt(lead time) when demand_std is given,
otherwise avg_daily_demand × safety_days. Reorder point = demand × lead time + safety stock.
Stockout risk when (on_hand + on_order) < reorder point. ABC by annual consumption value (80/15/5).
EOQ = sqrt(2 × annual demand × order_cost / (unit_cost × holding_rate)) when both are given.

Usage: inventory_risk.py (stock.csv | --erpnext-json bins.json) [--service-level 0.95] [--safety-days 7]
       [--overstock-days 120] [--today YYYY-MM-DD] [--json]
"""
import csv
import json
import math
import sys
from datetime import date
from statistics import NormalDist


def from_erpnext(path):
    recs = json.load(open(path))
    return [{"sku": r["item_code"], "on_hand": r.get("actual_qty", 0), "on_order": r.get("ordered_qty", 0),
             "lead_time_days": r.get("lead_time_days", 0), "avg_daily_demand": r.get("avg_daily_demand", 0),
             "unit_cost": r.get("valuation_rate", 0), "expiry_date": r.get("expiry_date", ""),
             "demand_std": r.get("demand_std", "")} for r in recs]


def f(v, default=0.0):
    return float(v) if v not in (None, "") else default


def abc(items):
    ranked = sorted(items, key=lambda r: -r["annual_value"])
    total = sum(r["annual_value"] for r in ranked) or 1
    running = 0.0
    for r in ranked:
        share_before = running / total
        r["abc"] = "A" if share_before < 0.80 else "B" if share_before < 0.95 else "C"
        running += r["annual_value"]


def analyse(items, safety_days=7, overstock_days=120, today=None, service_level=0.95):
    today = today or date.today()
    z = NormalDist().inv_cdf(service_level)
    out = []
    for it in items:
        on_hand, on_order = f(it["on_hand"]), f(it.get("on_order"))
        lead, demand, cost = f(it.get("lead_time_days")), f(it.get("avg_daily_demand")), f(it.get("unit_cost"))
        std = it.get("demand_std")
        if std not in (None, ""):
            safety = z * float(std) * math.sqrt(lead)
            method = f"z={z:.2f} x std x sqrt(LT)"
        else:
            safety = demand * safety_days
            method = f"{safety_days} safety days"
        rop = demand * lead + safety
        position = on_hand + on_order
        cover = math.inf if demand == 0 else position / demand
        risks = []
        if demand > 0 and position < rop:
            risks.append("stockout")
        if cover > overstock_days:
            risks.append("overstock" if demand > 0 else "no_demand")
        exp = it.get("expiry_date") or ""
        if exp:
            days_left = (date.fromisoformat(exp) - today).days
            if demand == 0 or on_hand / demand > days_left:
                risks.append("expiry")
        reorder = max(0, math.ceil(rop - position)) if "stockout" in risks else 0
        row = {"sku": it["sku"], "days_of_cover": None if cover == math.inf else round(cover, 1),
               "safety_stock": round(safety, 1), "safety_method": method, "reorder_point": round(rop, 1),
               "risks": risks, "suggested_reorder_qty": reorder, "stock_value": round(on_hand * cost, 2),
               "annual_value": round(demand * 365 * cost, 2)}
        oc, hr = it.get("order_cost"), it.get("holding_rate")
        if oc not in (None, "") and hr not in (None, "") and cost > 0 and demand > 0:
            row["eoq"] = round(math.sqrt(2 * demand * 365 * float(oc) / (cost * float(hr))))
        out.append(row)
    abc(out)
    out.sort(key=lambda r: (not r["risks"], r["days_of_cover"] if r["days_of_cover"] is not None else 1e9))
    return {"service_level": service_level, "items": out,
            "at_risk": [r["sku"] for r in out if r["risks"]],
            "total_stock_value": round(sum(r["stock_value"] for r in out), 2),
            "overstock_value": round(sum(r["stock_value"] for r in out if {"overstock", "no_demand"} & set(r["risks"])), 2)}


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    items = from_erpnext(opt("--erpnext-json", None)) if "--erpnext-json" in argv else list(csv.DictReader(open(argv[0], newline="")))
    today = date.fromisoformat(opt("--today", date.today().isoformat()))
    res = analyse(items, float(opt("--safety-days", 7)), float(opt("--overstock-days", 120)), today,
                  float(opt("--service-level", 0.95)))
    if "--json" in argv:
        print(json.dumps(res, indent=2))
    else:
        for r in res["items"]:
            cover = "n/a" if r["days_of_cover"] is None else f"{r['days_of_cover']}d"
            print(f"{r['sku']:<12} {r['abc']} cover {cover:>8}  ROP {r['reorder_point']:>7}  risks "
                  f"{','.join(r['risks']) or '-':<18} reorder {r['suggested_reorder_qty']}")
        print(f"Overstock/no-demand value tied up: {res['overstock_value']:,.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
