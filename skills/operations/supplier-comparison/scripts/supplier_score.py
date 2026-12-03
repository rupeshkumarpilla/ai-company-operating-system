#!/usr/bin/env python3
"""Weighted supplier scoring with landed cost and weight-sensitivity check (stdlib only).

suppliers.csv: supplier, unit_price, lead_time_days, on_time_rate, defect_rate, moq, payment_terms_days
  optional: freight_per_unit, duty_pct (e.g. 0.05)  -> landed_cost = unit_price*(1+duty_pct) + freight_per_unit
  (when present, landed_cost replaces unit_price in scoring)
Lower is better: cost, lead_time_days, defect_rate, moq. Higher is better: on_time_rate, payment_terms_days.
Sensitivity: each weight is moved ±0.10 (others rescaled); if the winner changes in any case the ranking
is reported as not robust and the deciding weights are listed.
Usage: supplier_score.py suppliers.csv [--weights weights.json] [--json]
"""
import csv
import json
import sys

DEFAULT_WEIGHTS = {"cost": 0.35, "lead_time_days": 0.15, "on_time_rate": 0.2,
                   "defect_rate": 0.2, "moq": 0.05, "payment_terms_days": 0.05}
LOWER_BETTER = {"cost", "lead_time_days", "defect_rate", "moq"}


def prepare(rows):
    out = []
    for r in rows:
        r = dict(r)
        price = float(r["unit_price"])
        landed = price * (1 + float(r.get("duty_pct") or 0)) + float(r.get("freight_per_unit") or 0)
        r["cost"] = landed
        r["landed_cost"] = round(landed, 4)
        out.append(r)
    return out


def _score(rows, weights):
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
        out.append({"supplier": r["supplier"], "score": round(total * 100, 1),
                    "landed_cost": r["landed_cost"], "components": parts})
    return sorted(out, key=lambda x: -x["score"])


def score(rows, weights=None):
    weights = dict(weights or DEFAULT_WEIGHTS)
    if "unit_price" in weights:  # backward compatible key
        weights["cost"] = weights.pop("unit_price")
    if abs(sum(weights.values()) - 1) > 1e-6:
        raise SystemExit("weights must sum to 1")
    return _score(prepare(rows), weights)


def sensitivity(rows, weights=None):
    weights = dict(weights or DEFAULT_WEIGHTS)
    if "unit_price" in weights:
        weights["cost"] = weights.pop("unit_price")
    base = score(rows, weights)[0]["supplier"]
    flips = []
    for k in weights:
        for delta in (-0.10, 0.10):
            w = dict(weights)
            w[k] = max(0.0, w[k] + delta)
            s = sum(w.values())
            w = {kk: v / s for kk, v in w.items()}
            top = _score(prepare(rows), w)[0]["supplier"]
            if top != base:
                flips.append({"weight": k, "delta": delta, "winner": top})
    return {"winner": base, "robust": not flips, "flips": flips}


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    rows = list(csv.DictReader(open(argv[0], newline="")))
    weights = json.load(open(argv[argv.index("--weights") + 1])) if "--weights" in argv else None
    res = {"ranking": score(rows, weights), "sensitivity": sensitivity(rows, weights)}
    if "--json" in argv:
        print(json.dumps(res, indent=2))
    else:
        for r in res["ranking"]:
            print(f"{r['supplier']:<28} score {r['score']:>5}  landed {r['landed_cost']}")
        s = res["sensitivity"]
        print(f"Winner {s['winner']} — {'robust' if s['robust'] else 'NOT robust: ' + str(s['flips'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
