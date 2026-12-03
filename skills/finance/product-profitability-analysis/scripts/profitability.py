#!/usr/bin/env python3
"""Per-SKU contribution margin, portfolio classification and price-change break-even (stdlib only).

sales.csv : sku, qty, revenue            (extra columns ignored; lines are summed per sku)
costs.csv : sku, unit_cogs[, unit_shipping, unit_fees, unit_other]
Usage: profitability.py sales.csv costs.csv [--floor 30] [--price-change -10] [--json]

Classes (median split on revenue and margin %): star (high/high), volume-driver (high rev, low margin),
niche (low rev, high margin), review (low/low). Pareto: SKUs producing 80 % of contribution.
Price change p %: required volume change to keep contribution flat = m / (m + p) - 1, where m is the
SKU's contribution margin as a fraction of price (p negative for a cut).
"""
import csv
import json
import statistics
import sys
from collections import defaultdict

COST_COLS = ("unit_cogs", "unit_shipping", "unit_fees", "unit_other")


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def breakeven_volume_change(margin_frac, price_change_frac):
    """Volume change needed to keep total contribution constant after a price change."""
    new_margin = margin_frac + price_change_frac
    if new_margin <= 0:
        return None  # price change wipes out unit contribution
    return round((margin_frac / new_margin - 1) * 100, 1)


def analyse(sales, costs, floor_pct=30.0, price_change_pct=None):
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
        row = {"sku": sku, "qty": a["qty"], "revenue": round(a["revenue"], 2),
               "avg_price": round(a["revenue"] / a["qty"], 2) if a["qty"] else 0.0,
               "unit_variable_cost": round(unit_cost[sku], 2),
               "variable_cost": round(variable, 2), "contribution": round(contrib, 2),
               "margin_pct": round(margin, 1), "below_floor": margin < floor_pct}
        if price_change_pct is not None:
            row["volume_change_needed_pct"] = breakeven_volume_change(margin / 100, price_change_pct / 100)
        rows.append(row)
    rows.sort(key=lambda x: -x["contribution"])
    if rows:
        med_rev = statistics.median(r["revenue"] for r in rows)
        med_m = statistics.median(r["margin_pct"] for r in rows)
        for r in rows:
            hi_rev, hi_m = r["revenue"] >= med_rev, r["margin_pct"] >= med_m
            r["class"] = ("star" if hi_rev and hi_m else "volume-driver" if hi_rev
                          else "niche" if hi_m else "review")
    tot_rev = sum(r["revenue"] for r in rows)
    tot_con = sum(r["contribution"] for r in rows)
    pareto, running = [], 0.0
    for r in rows:
        if tot_con > 0 and running / tot_con < 0.8:
            pareto.append(r["sku"])
            running += r["contribution"]
    return {"floor_pct": floor_pct, "price_change_pct": price_change_pct, "skus": rows,
            "missing_cost_skus": sorted(missing),
            "total_revenue": round(tot_rev, 2), "total_contribution": round(tot_con, 2),
            "blended_margin_pct": round(tot_con / tot_rev * 100, 1) if tot_rev else 0.0,
            "pareto_80pct_contribution_skus": pareto,
            "below_floor_skus": [r["sku"] for r in rows if r["below_floor"]]}


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
    pc = opt("--price-change")
    res = analyse(read(argv[0]), read(argv[1]), float(opt("--floor", 30)), float(pc) if pc else None)
    if "--json" in argv:
        print(json.dumps(res, indent=2))
    else:
        print(f"Blended margin {res['blended_margin_pct']}% on revenue {res['total_revenue']:,.2f}")
        for r in res["skus"]:
            flag = "  <-- below floor" if r["below_floor"] else ""
            extra = f"  vol needed {r['volume_change_needed_pct']}%" if pc else ""
            print(f"{r['sku']:<12} {r['class']:<14} margin {r['margin_pct']:>6}% contribution {r['contribution']:>12,.2f}{extra}{flag}")
        print("Pareto (80% of contribution):", ", ".join(res["pareto_80pct_contribution_skus"]))
        if res["missing_cost_skus"]:
            print("Missing cost data:", ", ".join(res["missing_cost_skus"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
