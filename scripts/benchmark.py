#!/usr/bin/env python3
"""Token benchmark for the AI Company OS (stdlib only). Measures, not estimates.

Runs the fixed tasks in evals/benchmark.json headless (same isolation as run_evals.py) and records, per task, the
token totals Claude Code reports (fresh input, cache write, cache read, output), tool calls, files read, turns,
time and cost. Compare two runs with --compare.

Usage:
  benchmark.py --label before [--only start,b-stock] [--model sonnet] [--jobs 3]
  benchmark.py --compare evals/benchmarks/<a>.json evals/benchmarks/<b>.json
Results: evals/benchmarks/<date>-<label>.json and .md. Uses Claude usage.
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import json
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import run_evals  # noqa: E402
import setup_eval  # noqa: E402

METRICS = ["input", "cache_write", "cache_read", "output", "tool_calls", "files_read", "turns", "duration_s", "cost_usd"]
DEV_EXCLUDE = {".git", "evals", "out", "__pycache__", ".DS_Store", "graphify-out"}


def project(task, work: Path):
    t = work / task.get("run_id", task["id"])
    if task["mode"] == "dev":
        if t.exists():
            shutil.rmtree(t)
        shutil.copytree(ROOT, t, ignore=lambda d, names: {n for n in names if n in DEV_EXCLUDE})
    else:
        setup_eval.build(t, force=True)
    return t


def run_task(task, work, model):
    try:
        t = project(task, work)
        tr = run_evals.run_claude(task["prompt"], t, model=model, max_turns=task.get("max_turns", 12), budget=1.5,
                                  timeout=900, log=work / f"{task.get('run_id', task['id'])}.jsonl")
    except BaseException as e:  # a crash is a recorded failure, never a silent gap
        if isinstance(e, KeyboardInterrupt):
            raise
        return {"id": task["id"], "error": f"crashed: {e!r}"[:200]}
    row = {"id": task["id"], "mode": task["mode"], **tr["tokens"], "tool_calls": tr["tool_calls"],
           "files_read": tr["files_read"], "turns": tr["turns"], "duration_s": tr["duration_s"],
           "cost_usd": round(tr["cost_usd"] or 0, 4), "skills": tr["skills"], "error": tr["error"],
           "sanity": task.get("expect", "").lower() in (tr["answer"] or "").lower()}
    shutil.rmtree(work / task.get("run_id", task["id"]), ignore_errors=True)
    return row


def median_rows(trials):
    """One row per task: the median of each metric over its trials (all trials kept alongside)."""
    by = {}
    for r in trials:
        by.setdefault(r["id"], []).append(r)
    rows = []
    for tid, rs in sorted(by.items()):
        ok = [r for r in rs if not r.get("error")]
        row = {"id": tid, "mode": rs[0].get("mode"), "k": len(rs), "ok_trials": len(ok),
               "sanity": bool(ok) and all(r.get("sanity") for r in ok),
               "error": None if ok else rs[0].get("error")}
        for m in METRICS:
            vals = [r[m] for r in ok if isinstance(r.get(m), (int, float))]
            if vals:
                row[m] = round(statistics.median(vals), 4)
        rows.append(row)
    return rows


def table(rows):
    lines = ["| Task | " + " | ".join(METRICS) + " | sanity | error |", "|" + "---|" * (len(METRICS) + 3)]
    for r in sorted(rows, key=lambda r: r["id"]):
        lines.append(f"| {r['id']} | " + " | ".join(str(r.get(m, "")) for m in METRICS) +
                     f" | {'ok' if r.get('sanity') else 'FAIL'} | {r.get('error') or ''} |")
    return "\n".join(lines)


def compare(a_path, b_path):
    a, b = (json.loads(Path(p).read_text()) for p in (a_path, b_path))
    A, B = ({r["id"]: r for r in x["rows"]} for x in (a, b))
    lines = [f"# Benchmark: {a['meta']['label']} → {b['meta']['label']} (model {b['meta']['model']}, measured)", "",
             "| Task | Metric | Before | After | Change |", "|---|---|---|---|---|"]
    for i in sorted(set(A) & set(B)):
        for m in ("input", "cache_write", "cache_read", "output", "tool_calls", "cost_usd"):
            x, y = A[i].get(m) or 0, B[i].get(m) or 0
            ch = f"{(y - x) / x * 100:+.0f} %" if x else "n/a"
            lines.append(f"| {i} | {m} | {x} | {y} | {ch} |")
    tot = {m: (sum((A[i].get(m) or 0) for i in set(A) & set(B)), sum((B[i].get(m) or 0) for i in set(A) & set(B)))
           for m in ("cache_write", "cache_read", "cost_usd")}
    lines += ["", "Totals: " + "; ".join(f"{m} {x:.4g} → {y:.4g}" for m, (x, y) in tot.items()),
              "Single runs vary; treat changes under ~10 % as noise unless repeated."]
    print("\n".join(lines))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--label")
    ap.add_argument("--only", default="")
    ap.add_argument("--model")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--k", type=int, default=1, help="trials per task; rows hold the median of each metric")
    ap.add_argument("--compare", nargs=2)
    a = ap.parse_args(argv)
    if a.compare:
        return compare(*a.compare)
    if not a.label:
        raise SystemExit("--label is required")
    spec = json.loads((ROOT / "evals/benchmark.json").read_text())
    only = {x for x in a.only.split(",") if x}
    tasks = [t for t in spec["tasks"] if not only or t["id"] in only]
    if not tasks:
        raise SystemExit("no tasks selected")
    model = a.model or spec.get("model")
    run_evals.preflight()
    work = Path.home() / ".cache" / "aios-bench" / dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    work.mkdir(parents=True)
    if a.k < 1:
        raise SystemExit("--k must be >= 1")
    runs = [dict(t, run_id=f"{t['id']}-t{i}") for i in range(1, a.k + 1) for t in tasks]
    with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        trials = list(ex.map(lambda t: run_task(t, work, model), runs))
    rows = median_rows(trials) if a.k > 1 else trials
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    meta = {"label": a.label, "date": dt.date.today().isoformat(), "model": model, "commit": commit, "k": a.k}
    out = ROOT / "evals" / "benchmarks"
    out.mkdir(exist_ok=True)
    base = out / f"{meta['date']}-{a.label}"
    base.with_suffix(".json").write_text(json.dumps({"meta": meta, "rows": rows, "trials": trials}, indent=1) + "\n")
    kind = f"median of {a.k} trials" if a.k > 1 else "single run"
    md = f"# Benchmark {a.label} — {meta['date']} (model {model}, commit {commit}, measured, {kind})\n\n{table(rows)}\n"
    base.with_suffix(".md").write_text(md)
    print(md)
    return 0 if all(not r.get("error") and r.get("sanity") for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
