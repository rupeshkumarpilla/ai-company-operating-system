#!/usr/bin/env python3
"""Analytics adapter: GA4 Data API runReport response -> daily channel rows (stdlib only, read-only).

Input: the JSON a `runReport` call returns (dimensionHeaders, metricHeaders, rows). Expected report:
dimensions date + sessionDefaultChannelGroup; metrics sessions, keyEvents (or the older conversions),
purchaseRevenue. Output rows: date (YYYY-MM-DD), channel, sessions, conversions, revenue.

Checks that matter with real reports:
- an "(other)" row means GA4 grouped rows past its cardinality limit: totals are right, the split is not;
- rowCount larger than the rows returned means the report was paged and is incomplete;
- sampling or thresholding metadata means the numbers are estimates.
Only aggregate traffic data is read; no user-level data.

Usage: adapter.py report.json [--csv out.csv]
"""
import argparse
import csv
import json
import sys
from pathlib import Path

FIELDS = ["date", "channel", "sessions", "conversions", "revenue"]
DIM = {"date": "date", "sessionDefaultChannelGroup": "channel", "defaultChannelGroup": "channel"}
MET = {"sessions": "sessions", "keyEvents": "conversions", "conversions": "conversions",
       "purchaseRevenue": "revenue", "totalRevenue": "revenue"}


def report_to_rows(report):
    """Return (rows, warnings)."""
    dims = [h["name"] for h in report.get("dimensionHeaders", [])]
    mets = [h["name"] for h in report.get("metricHeaders", [])]
    missing = [n for n in ("date",) if n not in dims]
    if missing or not any(DIM.get(d) == "channel" for d in dims):
        raise ValueError(f"report needs dimensions date and a channel group; got {dims}")
    rows, warnings = [], []
    for r in report.get("rows", []):
        row = {"channel": "", "sessions": 0, "conversions": 0.0, "revenue": 0.0}
        for name, v in zip(dims, r.get("dimensionValues", [])):
            key = DIM.get(name)
            if key == "date":
                d = v.get("value", "")
                row["date"] = f"{d[:4]}-{d[4:6]}-{d[6:8]}" if len(d) == 8 and d.isdigit() else d
            elif key:
                row[key] = v.get("value", "")
        for name, v in zip(mets, r.get("metricValues", [])):
            key = MET.get(name)
            if key:
                val = float(v.get("value") or 0)
                row[key] = int(val) if key == "sessions" else round(val, 2)
        if row["channel"] == "(other)" or row.get("date") == "(other)":
            warnings.append("GA4 '(other)' row present: rows were grouped past the cardinality limit")
        rows.append(row)
    if report.get("rowCount", len(rows)) > len(rows):
        warnings.append(f"report is paged: {len(rows)} of {report['rowCount']} rows returned")
    meta = report.get("metadata") or {}
    if meta.get("samplingMetadatas") or meta.get("subjectToThresholding") or meta.get("dataLossFromOtherRow"):
        warnings.append("report is sampled, thresholded or lost data to (other): numbers are estimates")
    return rows, sorted(set(warnings))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("report", type=Path)
    ap.add_argument("--csv", type=Path)
    a = ap.parse_args(argv)
    rows, warnings = report_to_rows(json.loads(a.report.read_text(encoding="utf-8")))
    if a.csv:
        with a.csv.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
    print(json.dumps({"rows": len(rows), "warnings": warnings}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
