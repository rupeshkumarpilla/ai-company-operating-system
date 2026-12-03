#!/usr/bin/env python3
"""Sales performance summary from a transactions CSV (stdlib only).

Required columns: date (YYYY-MM-DD), sku, qty, revenue
Optional columns: channel, region, customer
Usage: sales_performance.py sales.csv [--json]
"""
import csv
import json
import sys
from collections import defaultdict


def load(path):
    rows = []
    with open(path, newline="") as f:
        r = csv.DictReader(f)
        missing = {"date", "sku", "qty", "revenue"} - set(r.fieldnames or [])
        if missing:
            raise SystemExit(f"missing columns: {sorted(missing)}")
        for row in r:
            row["qty"] = float(row["qty"])
            row["revenue"] = float(row["revenue"])
            row["month"] = row["date"][:7]
            rows.append(row)
    if not rows:
        raise SystemExit("no rows")
    return rows


def group(rows, key):
    out = defaultdict(float)
    for r in rows:
        out[r.get(key) or "unknown"] += r["revenue"]
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def analyse(rows):
    total = sum(r["revenue"] for r in rows)
    by_month = dict(sorted(group(rows, "month").items()))
    months = list(by_month)
    mom = None
    if len(months) >= 2 and by_month[months[-2]]:
        mom = round((by_month[months[-1]] / by_month[months[-2]] - 1) * 100, 1)
    by_sku = group(rows, "sku")
    by_customer = group(rows, "customer")
    top5 = sum(list(by_customer.values())[:5])
    return {
        "total_revenue": round(total, 2),
        "units": round(sum(r["qty"] for r in rows), 2),
        "orders": len(rows),
        "by_month": {k: round(v, 2) for k, v in by_month.items()},
        "latest_month_mom_growth_pct": mom,
        "by_channel": {k: round(v, 2) for k, v in group(rows, "channel").items()},
        "by_region": {k: round(v, 2) for k, v in group(rows, "region").items()},
        "top_skus": list(by_sku)[:5],
        "bottom_skus": list(by_sku)[-3:],
        "top5_customer_share_pct": round(top5 / total * 100, 1) if total else 0.0,
    }


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    res = analyse(load(argv[0]))
    if "--json" in argv:
        print(json.dumps(res, indent=2))
    else:
        print(f"Total revenue: {res['total_revenue']:,.2f} over {res['orders']} lines")
        print(f"Latest month MoM growth: {res['latest_month_mom_growth_pct']}%")
        print(f"Top SKUs: {', '.join(res['top_skus'])}")
        print(f"Top-5 customer share: {res['top5_customer_share_pct']}%")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
