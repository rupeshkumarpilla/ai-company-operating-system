#!/usr/bin/env python3
"""Weighted supplier scoring (stdlib only).

suppliers.csv: supplier, unit_price, lead_time_days, on_time_rate, defect_rate, moq, payment_terms_days
Lower is better: unit_price, lead_time_days, defect_rate, moq. Higher is better: on_time_rate, payment_terms_days.
Usage: supplier_score.py suppliers.csv [--weights weights.json] [--json]
"""
import csv
import json
import sys

DEFAULT_WEIGHTS = {"unit_price": 0.35, "lead_time_days": 0.15, "on_time_rate": 0.2,
                   "defect_rate": 0.2, "moq": 0.05, "payment_terms_days": 0.05}
LOWER_BETTER = {"unit_price", "lead_time_days", "defect_rate", "moq"}


def score(rows, weights=None):
    weights = weights or DEFAULT_WEIGHTS
    if abs(sum(weights.values()) - 1) > 1e-6:
        raise SystemExit("weights must sum to 1")
    vals = {k: [float(r[k]) for r in rows] for k in weights}
    out = []
    for i, r in enumerate(rows):
        total, parts = 0.0, {}
        for k, w in weights.items():
            lo, hi = min(vals[k]), max(vals[k])
            norm = 1.0 if hi == lo else (vals[k][i] - lo) / (hi - lo)
            if k in LOWER_BETTER:
                norm = 1 - norm
            parts[k] = round(norm, 3)
            total += w * norm
        out.append({"supplier": r["supplier"], "score": round(total * 100, 1), "components": parts})
    return sorted(out, key=lambda x: -x["score"])


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    rows = list(csv.DictReader(open(argv[0], newline="")))
    weights = json.load(open(argv[argv.index("--weights") + 1])) if "--weights" in argv else None
    res = score(rows, weights)
    if "--json" in argv:
        print(json.dumps(res, indent=2))
    else:
        for r in res:
            print(f"{r['supplier']:<24} {r['score']:>5}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
