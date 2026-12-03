#!/usr/bin/env python3
"""Sales performance analysis from a transactions CSV (stdlib only).

Required columns: date (YYYY-MM-DD), sku, qty, revenue
Optional columns: channel, region, customer
Outputs: totals, monthly trend, MoM growth, channel/region mix, SKU ranking, customer concentration
(top-5 share, HHI), new vs returning customer revenue in the latest month, and a price-volume-mix
bridge between the last two months.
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


def pvm_bridge(rows, m0, m1):
    """Revenue bridge m0 -> m1: price + volume + mix (common SKUs) + new/lost SKUs = total change."""
    q, rev = defaultdict(float), defaultdict(float)
    for r in rows:
        if r["month"] in (m0, m1):
            q[(r["month"], r["sku"])] += r["qty"]
            rev[(r["month"], r["sku"])] += r["revenue"]
    skus0 = {s for (m, s) in q if m == m0}
    skus1 = {s for (m, s) in q if m == m1}
    common = skus0 & skus1
    p = {k: rev[k] / q[k] for k in q if q[k]}
    Q0 = sum(q[(m0, s)] for s in common)
    Q1 = sum(q[(m1, s)] for s in common)
    R0c = sum(rev[(m0, s)] for s in common)
    P0avg = R0c / Q0 if Q0 else 0.0
    price = sum(q[(m1, s)] * (p[(m1, s)] - p[(m0, s)]) for s in common)
    volume = (Q1 - Q0) * P0avg
    mix = sum(q[(m1, s)] * p[(m0, s)] for s in common) - Q1 * P0avg
    new = sum(rev[(m1, s)] for s in skus1 - skus0)
    lost = -sum(rev[(m0, s)] for s in skus0 - skus1)
    total = sum(v for (m, s), v in rev.items() if m == m1) - sum(v for (m, s), v in rev.items() if m == m0)
    return {"from": m0, "to": m1, "price": round(price, 2), "volume": round(volume, 2), "mix": round(mix, 2),
            "new_skus": round(new, 2), "lost_skus": round(lost, 2), "total_change": round(total, 2)}


def customers(rows, latest):
    first_seen = {}
    for r in sorted(rows, key=lambda x: x["date"]):
        c = r.get("customer")
        if c and c not in first_seen:
            first_seen[c] = r["month"]
    new = ret = 0.0
    for r in rows:
        c = r.get("customer")
        if r["month"] == latest and c:
            if first_seen[c] == latest:
                new += r["revenue"]
            else:
                ret += r["revenue"]
    return {"latest_month_new_customer_revenue": round(new, 2),
            "latest_month_returning_customer_revenue": round(ret, 2),
            "customers_total": len(first_seen)}


def analyse(rows):
    total = sum(r["revenue"] for r in rows)
    by_month = dict(sorted(group(rows, "month").items()))
    months = list(by_month)
    mom = None
    if len(months) >= 2 and by_month[months[-2]]:
        mom = round((by_month[months[-1]] / by_month[months[-2]] - 1) * 100, 1)
    by_sku = group(rows, "sku")
    by_customer = {k: v for k, v in group(rows, "customer").items() if k != "unknown"}
    shares = [v / total for v in by_customer.values()] if total else []
    res = {
        "total_revenue": round(total, 2),
        "units": round(sum(r["qty"] for r in rows), 2),
        "lines": len(rows),
        "by_month": {k: round(v, 2) for k, v in by_month.items()},
        "latest_month_mom_growth_pct": mom,
        "by_channel": {k: round(v, 2) for k, v in group(rows, "channel").items()},
        "by_region": {k: round(v, 2) for k, v in group(rows, "region").items()},
        "sku_revenue": {k: round(v, 2) for k, v in by_sku.items()},
        "top_skus": list(by_sku)[:5],
        "bottom_skus": list(by_sku)[-3:],
        "top5_customer_share_pct": round(sum(sorted(shares, reverse=True)[:5]) * 100, 1),
        "customer_hhi": round(sum(s * s for s in shares) * 10000),
        "data_quality": {"negative_or_zero_lines": sum(1 for r in rows if r["revenue"] <= 0 or r["qty"] <= 0),
                         "months_covered": len(months)},
    }
    if len(months) >= 2:
        res["pvm_bridge_last_two_months"] = pvm_bridge(rows, months[-2], months[-1])
        res.update(customers(rows, months[-1]))
    res["trend_note"] = ("insufficient history for a trend (< 3 months)" if len(months) < 3 else "3+ months available")
    return res


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    res = analyse(load(argv[0]))
    if "--json" in argv:
        print(json.dumps(res, indent=2))
    else:
        print(f"Total revenue: {res['total_revenue']:,.2f} over {res['lines']} lines")
        print(f"Latest month MoM growth: {res['latest_month_mom_growth_pct']}%")
        if "pvm_bridge_last_two_months" in res:
            b = res["pvm_bridge_last_two_months"]
            print(f"Bridge {b['from']}->{b['to']}: price {b['price']:+,.2f} volume {b['volume']:+,.2f} "
                  f"mix {b['mix']:+,.2f} new {b['new_skus']:+,.2f} lost {b['lost_skus']:+,.2f} = {b['total_change']:+,.2f}")
        print(f"Top SKUs: {', '.join(res['top_skus'])}")
        print(f"Top-5 customer share: {res['top5_customer_share_pct']}%  HHI: {res['customer_hhi']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
