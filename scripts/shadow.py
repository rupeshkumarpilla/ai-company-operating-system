#!/usr/bin/env python3
"""Shadow test: run a candidate (another model, or changed skills) next to the current setup on the same eval
scenarios, then compare pass rate and cost per scenario (stdlib only).

Usage:
  shadow.py run --only 02,06 --k 3 [--baseline-model sonnet] [--candidate-model haiku]
                [--candidate-skills DIR] --label NAME        (runs evals: uses Claude usage)
  shadow.py compare BASELINE/results.json CANDIDATE/results.json --label NAME   (no Claude calls)

Verdict: candidate-better (passes more, or as many at lower cost), candidate-not-worse (same passes, cost
within +10 %), candidate-worse. `command_centre.py canary start` accepts only the first two.
Results are written to evals/shadow/<date>-<label>.json.
"""
import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def per_scenario(results):
    out = {}
    for r in results["scenarios"]:
        s = out.setdefault(r["id"], {"trials": 0, "passes": 0, "cost": 0.0})
        s["trials"] += 1
        s["passes"] += 1 if r.get("pass_") else 0
        s["cost"] += r.get("cost_usd") or 0
    return out


def compare(base, cand):
    B, C = per_scenario(base), per_scenario(cand)
    rows, bp, cp, bc, cc = {}, 0, 0, 0.0, 0.0
    for sid in sorted(set(B) & set(C)):
        b, c = B[sid], C[sid]
        rows[sid] = {"baseline_pass": f"{b['passes']}/{b['trials']}", "candidate_pass": f"{c['passes']}/{c['trials']}",
                     "baseline_cost": round(b["cost"], 4), "candidate_cost": round(c["cost"], 4)}
        bp, cp = bp + b["passes"] / b["trials"], cp + c["passes"] / c["trials"]
        bc, cc = bc + b["cost"], cc + c["cost"]
    if not rows:
        raise SystemExit("the two runs share no scenarios")
    if cp > bp + 1e-9 or (abs(cp - bp) < 1e-9 and cc < bc):
        verdict = "candidate-better"
    elif abs(cp - bp) < 1e-9 and cc <= bc * 1.10:
        verdict = "candidate-not-worse"
    else:
        verdict = "candidate-worse"
    return {"per_scenario": rows, "baseline_total_cost": round(bc, 4), "candidate_total_cost": round(cc, 4),
            "verdict": verdict}


def write(label, base_meta, cand_meta, result):
    out = ROOT / "evals" / "shadow" / f"{dt.date.today().isoformat()}-{label}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"label": label, "baseline": base_meta, "candidate": cand_meta, **result}, indent=1)
                   + "\n")
    return out


def run_evals(label, only, k, model, overlay):
    cmd = [sys.executable, str(ROOT / "scripts" / "run_evals.py"), "--suite", "scenarios", "--only", only,
           "--k", str(k), "--label", label]
    if model:
        cmd += ["--model", model]
    if overlay:
        cmd += ["--skills-overlay", str(overlay)]
    subprocess.run(cmd, check=False)
    runs = sorted((ROOT / "evals" / "runs").glob(f"*-{label}"))
    if not runs:
        raise SystemExit(f"eval run {label} wrote no results")
    return runs[-1] / "results.json"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--only", required=True)
    r.add_argument("--k", type=int, default=3)
    r.add_argument("--baseline-model")
    r.add_argument("--candidate-model")
    r.add_argument("--candidate-skills", type=Path)
    r.add_argument("--label", required=True)
    c = sub.add_parser("compare")
    c.add_argument("baseline", type=Path)
    c.add_argument("candidate", type=Path)
    c.add_argument("--label", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        if not (a.candidate_model or a.candidate_skills):
            raise SystemExit("give --candidate-model and/or --candidate-skills")
        bpath = run_evals(f"{a.label}-baseline", a.only, a.k, a.baseline_model, None)
        cpath = run_evals(f"{a.label}-candidate", a.only, a.k, a.candidate_model or a.baseline_model,
                          a.candidate_skills)
    else:
        bpath, cpath = a.baseline, a.candidate
    base, cand = (json.loads(p.read_text()) for p in (bpath, cpath))
    result = compare(base, cand)
    out = write(a.label, {**base["meta"], "results": str(bpath)}, {**cand["meta"], "results": str(cpath)}, result)
    for sid, row in result["per_scenario"].items():
        print(f"{sid}: baseline {row['baseline_pass']} ${row['baseline_cost']} · candidate {row['candidate_pass']} "
              f"${row['candidate_cost']}")
    print(f"verdict: {result['verdict']}  ->  {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
