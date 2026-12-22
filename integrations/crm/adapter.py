#!/usr/bin/env python3
"""CRM adapter: HubSpot CRM v3 deals -> pipeline rows and a pipeline summary (stdlib only, read-only).

Input: `GET /crm/v3/objects/deals?properties=amount,dealstage,pipeline,closedate,createdate` JSON
({"results": [{"id", "properties": {...}}]}). Output rows: deal_id, pipeline, stage, status (open/won/lost),
amount, created, close_date. Deal names, contacts and owners are not copied (personal data stays in the CRM).

Stage status comes from a map (default HubSpot pipeline: closedwon / closedlost); pass your own pipeline's
stage ids with --stages stages.json ({"won": [...], "lost": [...]}). Unknown stages count as open.

Usage: adapter.py deals.json [--stages stages.json] [--target 50000] [--csv out.csv]
"""
import argparse
import csv
import json
import sys
from pathlib import Path

FIELDS = ["deal_id", "pipeline", "stage", "status", "amount", "created", "close_date"]
DEFAULT_STAGES = {"won": ["closedwon"], "lost": ["closedlost"]}


def deals_to_rows(deals, stages=None):
    stages = stages or DEFAULT_STAGES
    won, lost = set(stages.get("won", [])), set(stages.get("lost", []))
    results = deals.get("results", []) if isinstance(deals, dict) else deals
    rows = []
    for d in results:
        p = d.get("properties") or {}
        stage = p.get("dealstage") or ""
        amount = p.get("amount")
        rows.append({"deal_id": str(d.get("id")), "pipeline": p.get("pipeline") or "default", "stage": stage,
                     "status": "won" if stage in won else "lost" if stage in lost else "open",
                     "amount": float(amount) if amount not in (None, "") else None,
                     "created": (p.get("createdate") or "")[:10], "close_date": (p.get("closedate") or "")[:10]})
    return rows


def summary(rows, target=None):
    open_ = [r for r in rows if r["status"] == "open"]
    closed = [r for r in rows if r["status"] != "open"]
    won = [r for r in closed if r["status"] == "won"]
    s = {"deals": len(rows), "open": len(open_), "won": len(won), "lost": len(closed) - len(won),
         "open_amount": round(sum(r["amount"] or 0 for r in open_), 2),
         "won_amount": round(sum(r["amount"] or 0 for r in won), 2),
         "win_rate_pct": round(len(won) / len(closed) * 100, 1) if closed else None,
         "missing_amount": sum(1 for r in rows if r["amount"] is None)}
    if target:
        s["coverage_x"] = round(s["open_amount"] / target, 2)
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("deals", type=Path)
    ap.add_argument("--stages", type=Path)
    ap.add_argument("--target", type=float, help="revenue target for the period, for pipeline coverage")
    ap.add_argument("--csv", type=Path)
    a = ap.parse_args(argv)
    stages = json.loads(a.stages.read_text(encoding="utf-8")) if a.stages else None
    rows = deals_to_rows(json.loads(a.deals.read_text(encoding="utf-8")), stages)
    if a.csv:
        with a.csv.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
    print(json.dumps(summary(rows, a.target), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
