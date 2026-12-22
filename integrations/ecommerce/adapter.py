#!/usr/bin/env python3
"""Ecommerce adapter: Shopify Admin API orders -> sales rows for the analysis scripts (stdlib only).

Read-only. Turns order JSON (REST `GET /admin/api/<version>/orders.json` shape, or the same fields from
GraphQL) into one row per line item in the schema `sales-performance-analysis` and `data-intake` use:
date, sku, qty, revenue, channel, region, currency.

Rules (each one a common mistake with real exports):
- test orders and cancelled orders are left out;
- revenue = quantity x price - line discount, net of refunded quantity and refunded amount;
- the date is the order's local calendar date (from created_at), not converted to UTC;
- no customer fields are copied (names, emails and addresses stay in the store).

Usage: adapter.py orders.json [--csv out.csv]     (prints a summary; --csv writes the rows)
"""
import argparse
import csv
import json
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

FIELDS = ["date", "sku", "qty", "revenue", "channel", "region", "currency"]


def money(v):
    return Decimal(str(v or "0"))


def orders_to_sales_rows(orders):
    """Return (rows, report). `orders` is a list of order dicts or {"orders": [...]}."""
    if isinstance(orders, dict):
        orders = orders.get("orders", [])
    rows, report = [], {"orders": 0, "skipped_test": 0, "skipped_cancelled": 0, "missing_sku": 0,
                        "refunded_lines": 0, "currencies": set()}
    for o in orders:
        report["orders"] += 1
        if o.get("test"):
            report["skipped_test"] += 1
            continue
        if o.get("cancelled_at"):
            report["skipped_cancelled"] += 1
            continue
        refunded = {}
        for r in o.get("refunds") or []:
            for rl in r.get("refund_line_items") or []:
                q, amt = refunded.get(rl["line_item_id"], (0, Decimal("0")))
                refunded[rl["line_item_id"]] = (q + int(rl.get("quantity") or 0), amt + money(rl.get("subtotal")))
        date = str(o.get("created_at", ""))[:10]
        channel = o.get("source_name") or "unknown"
        region = ((o.get("shipping_address") or {}).get("country_code")) or "unknown"
        currency = o.get("currency") or "unknown"
        report["currencies"].add(currency)
        for li in o.get("line_items") or []:
            qty = int(li.get("quantity") or 0)
            gross = money(li.get("price")) * qty - money(li.get("total_discount"))
            rq, ramt = refunded.get(li.get("id"), (0, Decimal("0")))
            if rq or ramt:
                report["refunded_lines"] += 1
            net_qty, net_rev = qty - rq, gross - ramt
            if net_qty <= 0 and net_rev <= 0:
                continue  # fully refunded line
            sku = li.get("sku") or ""
            if not sku:
                report["missing_sku"] += 1
                sku = f"NO-SKU:{li.get('title') or li.get('id')}"
            rows.append({"date": date, "sku": sku, "qty": net_qty,
                         "revenue": float(net_rev.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
                         "channel": channel, "region": region, "currency": currency})
    report["currencies"] = sorted(report["currencies"])
    return rows, report


def write_csv(rows, path: Path):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("orders", type=Path)
    ap.add_argument("--csv", type=Path)
    a = ap.parse_args(argv)
    rows, rep = orders_to_sales_rows(json.loads(a.orders.read_text(encoding="utf-8")))
    if a.csv:
        write_csv(rows, a.csv)
    print(json.dumps({**rep, "rows": len(rows)}, indent=1))
    if len(rep["currencies"]) > 1:
        print("warning: more than one currency; convert before adding revenue", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
