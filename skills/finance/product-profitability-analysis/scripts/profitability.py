#!/usr/bin/env python3
"""Per-SKU contribution margin (stdlib only).

sales.csv : sku, qty, revenue            (extra columns ignored; lines are summed per sku)
costs.csv : sku, unit_cogs[, unit_shipping, unit_fees, unit_other]
Usage: profitability.py sales.csv costs.csv [--floor 30] [--json]
"""
import csv
import json
import sys
from collections import defaultdict

COST_COLS = ("unit_cogs", "unit_shipping", "unit_fees", "unit_other")


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def analyse(sales, costs, floor_pct=30.0):
    agg = defaultdict(lambda: {"qty": 0.0, "revenue": 0.0})
    for r in sales:
        agg[r["sku"]]["qty"] += float(r["qty"])
        agg[r["sku"]]["revenue"] += float(r["revenue"])
    unit_cost = {c["sku"]: sum(float(c.get(k) or 0) for k in COST_COLS) for c in costs}
    rows, missing = [], []
    for sku, a in agg.items():
        if sku not in unit_cost:
            missing.append(sku)
            continue
        variable = unit_cost[sku] * a["qty"]
        contrib = a["revenue"] - variable
        margin = contrib / a["revenue"] * 100 if a["revenue"] else 0.0
        rows.append({"sku": sku, "qty": a["qty"], "revenue": round(a["revenue"], 2),
                     "variable_cost": round(variable, 2), "contribution": round(contrib, 2),
                     "margin_pct": round(margin, 1), "below_floor": margin < floor_pct})
    rows.sort(key=lambda x: -x["contribution"])
    tot_rev = sum(r["revenue"] for r in rows)
    tot_con = sum(r["contribution"] for r in rows)
    return {"floor_pct": floor_pct, "skus": rows, "missing_cost_skus": sorted(missing),
            "total_revenue": round(tot_rev, 2), "total_contribution": round(tot_con, 2),
            "blended_margin_pct": round(tot_con / tot_rev * 100, 1) if tot_rev else 0.0}


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    floor = float(argv[argv.index("--floor") + 1]) if "--floor" in argv else 30.0
    res = analyse(read(argv[0]), read(argv[1]), floor)
    if "--json" in argv:
        print(json.dumps(res, indent=2))
    else:
        print(f"Blended margin {res['blended_margin_pct']}% on revenue {res['total_revenue']:,.2f}")
        for r in res["skus"]:
            flag = "  <-- below floor" if r["below_floor"] else ""
            print(f"{r['sku']:<12} margin {r['margin_pct']:>6}% contribution {r['contribution']:>12,.2f}{flag}")
        if res["missing_cost_skus"]:
            print("Missing cost data:", ", ".join(res["missing_cost_skus"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
