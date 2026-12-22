#!/usr/bin/env python3
"""Workflow run ledger: record each step and approval of a workflow run (stdlib only).

Workflows are carried out by the model; this ledger makes the order and the approval
gates checkable. It refuses to mark a step done while its dependencies are open, and
refuses an approval-gated step until a human approval is recorded for its gate.

Usage:
  run_ledger.py start <workflow-id> "<objective>" [--out-dir DIR]   -> prints the run id
  run_ledger.py approve <run-id> <gate-id> --by NAME --quote "<the approver's words>"
  run_ledger.py done <run-id> <step-id> [--note TEXT]
  run_ledger.py skip <run-id> <step-id> --note REASON
  run_ledger.py verify <run-id> <step-id> --verifier NAME --verdict pass|fail [--note TEXT]
  run_ledger.py status <run-id> [--json]
  run_ledger.py list

A step is marked done only when every output file the workflow declares for it exists and is
non-empty in the run's output folder (default out/<run-id>/, relative to where the run started);
the ledger records each file's sha256 and size, so later edits are detectable.

Store (first that applies): --runs DIR, $COMPANY_OS_RUNS, ./companies/$COMPANY_OS_COMPANY/runs.
Run files are business data: companies/*/runs/ is gitignored.

Limitation: the ledger cannot prove a human typed the approval. It records who and the
exact words, so a reviewer can check them; approving on a human's behalf is forbidden
by docs/permissions/approval-gates.md.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import orchestrate  # noqa: E402

NOT_HUMAN = {"claude", "assistant", "agent", "model", "ai", "bot", "system"}
RUN_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,80}$")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def runs_dir(arg):
    if arg:
        return Path(arg)
    if os.environ.get("COMPANY_OS_RUNS"):
        return Path(os.environ["COMPANY_OS_RUNS"])
    slug = os.environ.get("COMPANY_OS_COMPANY")
    if slug:
        return Path("companies") / slug / "runs"
    raise SystemExit("no run store: pass --runs, set COMPANY_OS_RUNS, or set COMPANY_OS_COMPANY")


def run_file(store: Path, run_id: str) -> Path:
    if not RUN_ID.match(run_id):
        raise SystemExit(f"invalid run id {run_id!r}")
    p = store / f"{run_id}.json"
    if not p.is_file():
        raise SystemExit(f"run {run_id!r} not found in {store}")
    return p


def save(path: Path, run):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(run, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def start(store: Path, workflow_id, objective, out_dir=None):
    wfs = orchestrate.load_workflows()
    if workflow_id not in wfs:
        raise SystemExit(f"unknown workflow {workflow_id!r}; see orchestrate.py list")
    wf = wfs[workflow_id]
    plan = orchestrate.build_plan(objective, workflow_id)
    if not plan["valid"]:
        raise SystemExit(f"workflow {workflow_id} is not valid: {json.dumps(plan, ensure_ascii=False)}")
    gates = {g["before_step"]: g["id"] for g in wf["approval_gates"]}
    base = f"{datetime.now(timezone.utc):%Y%m%d-%H%M%S}-{workflow_id}"[:80].lower()
    run_id, n = base, 1
    while (store / f"{run_id}.json").exists():
        n += 1
        run_id = f"{base}-{n}"
    run = {
        "id": run_id, "workflow": workflow_id, "objective": objective, "started": now(),
        "out_dir": str(Path(out_dir or Path("out") / run_id).resolve()),
        "steps": {s["id"]: {"agent": s["agent"], "action": s["action"], "depends_on": s["depends_on"],
                            "outputs": s.get("outputs", []), "gate": gates.get(s["id"]), "status": "pending"}
                  for s in wf["steps"]},
        "gates": {g["id"]: {"before_step": g["before_step"], "reason": g["reason"], "approval": None}
                  for g in wf["approval_gates"]},
        "events": [{"at": now(), "event": "start"}],
    }
    save(store / f"{run_id}.json", run)
    return run


def approve(run, gate_id, by, quote):
    if gate_id not in run["gates"]:
        raise SystemExit(f"unknown gate {gate_id!r}; gates: {sorted(run['gates'])}")
    if not by.strip() or by.strip().lower() in NOT_HUMAN:
        raise SystemExit("approval must name the human approver (--by)")
    if not quote.strip():
        raise SystemExit("approval must quote the approver's words (--quote)")
    run["gates"][gate_id]["approval"] = {"by": by.strip(), "quote": quote.strip(), "at": now()}
    run["events"].append({"at": now(), "event": "approve", "gate": gate_id, "by": by.strip()})
    emit_ops("approval", run=run["id"], gate=gate_id, by=by.strip())


def finish(run, step_id, status, note=None):
    steps = run["steps"]
    if step_id not in steps:
        raise SystemExit(f"unknown step {step_id!r}; steps: {sorted(steps)}")
    s = steps[step_id]
    if s["status"] != "pending":
        raise SystemExit(f"step {step_id} is already {s['status']}")
    open_deps = [d for d in s["depends_on"] if steps[d]["status"] == "pending"]
    if open_deps:
        raise SystemExit(f"step {step_id} waits for: {', '.join(open_deps)}")
    if status == "done" and s["gate"] and not run["gates"][s["gate"]]["approval"]:
        raise SystemExit(f"step {step_id} needs approval gate {s['gate']} first: "
                         f"{run['gates'][s['gate']]['reason']}")
    if status == "skipped" and not (note or "").strip():
        raise SystemExit("skip needs --note with the reason")
    if status == "done" and run.get("out_dir"):  # runs started before output checks have no out_dir
        s["evidence"] = output_evidence(Path(run["out_dir"]), step_id, s.get("outputs", []))
    s["status"], s["at"] = status, now()
    if note:
        s["note"] = note
    run["events"].append({"at": now(), "event": status, "step": step_id})
    emit_ops("step", run=run["id"], step=step_id, step_agent=s["agent"], status=status)


def output_evidence(out_dir: Path, step_id, outputs):
    """sha256 and size of each declared output; refuses when one is missing, empty or outside out_dir."""
    evidence, problems = {}, []
    root = out_dir.resolve()
    for name in outputs:
        f = (root / name).resolve()
        if root not in f.parents:
            problems.append(f"{name} (outside the output folder)")
        elif not f.is_file() or f.stat().st_size == 0:
            problems.append(f"{name} (missing or empty)")
        else:
            evidence[name] = {"sha256": hashlib.sha256(f.read_bytes()).hexdigest(), "bytes": f.stat().st_size}
    if problems:
        raise SystemExit(f"step {step_id} has no deliverable in {root}: {', '.join(problems)}")
    return evidence


def verify(run, step_id, verifier, verdict, note=None):
    """Independent check of a done step. The agent that did the step can never verify it.

    pass -> the step counts as verified work (SLOs, promotion, outcomes use only these);
    fail -> the step goes back to pending and must be redone and verified again.
    """
    steps = run["steps"]
    if step_id not in steps:
        raise SystemExit(f"unknown step {step_id!r}; steps: {sorted(steps)}")
    s = steps[step_id]
    if s["status"] != "done":
        raise SystemExit(f"step {step_id} is {s['status']}; only done steps can be verified")
    v = (verifier or "").strip()
    if not v or v.lower() in NOT_HUMAN or v.split(":")[-1] == s["agent"]:
        raise SystemExit(f"step {step_id} needs a verifier other than {s['agent']} (an agent or a person)")
    if verdict not in ("pass", "fail"):
        raise SystemExit("verdict must be pass or fail")
    if verdict == "fail" and not (note or "").strip():
        raise SystemExit("a failed verification needs --note with what is wrong")
    if (s.get("verification") or {}).get("verdict") == "pass":
        raise SystemExit(f"step {step_id} is already verified as passing")
    rec = {"by": v, "verdict": verdict, "note": note, "at": now()}
    s.setdefault("verifications", []).append(rec)
    s["verification"] = rec
    if verdict == "fail":
        s["status"] = "pending"
        s.pop("evidence", None)
    run["events"].append({"at": now(), "event": f"verify-{verdict}", "step": step_id, "by": v})
    emit_ops("verify", run=run["id"], step=step_id, step_agent=s["agent"], verifier=v, verdict=verdict,
             session=os.environ.get("CLAUDE_CODE_SESSION_ID"))


def emit_ops(type_, **fields):
    """Mirror a ledger event into the command centre's event log, when the command centre is enabled."""
    try:
        from opsc import store
        ops = store.ops_dir()
        if ops is not None and (ops.is_dir() or os.environ.get("COMPANY_OS_OPS")):
            store.append(ops, type_, **fields)
    except Exception as e:  # the ledger must work without the command centre
        print(f"note: command centre not updated: {e!r}", file=sys.stderr)


def summary(run):
    steps = run["steps"]
    ready = [sid for sid, s in steps.items() if s["status"] == "pending"
             and all(steps[d]["status"] != "pending" for d in s["depends_on"])]
    waiting_gates = sorted({steps[sid]["gate"] for sid in ready
                            if steps[sid]["gate"] and not run["gates"][steps[sid]["gate"]]["approval"]})
    counts = {k: sum(1 for s in steps.values() if s["status"] == k) for k in ("pending", "done", "skipped")}
    return {"id": run["id"], "workflow": run["workflow"], "counts": counts, "ready": sorted(ready),
            "needs_approval": waiting_gates, "complete": counts["pending"] == 0}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("start"); p.add_argument("workflow"); p.add_argument("objective")
    p.add_argument("--out-dir", help="where the run's deliverables are written (default out/<run-id>)")
    p = sub.add_parser("approve"); p.add_argument("run"); p.add_argument("gate")
    p.add_argument("--by", required=True); p.add_argument("--quote", required=True)
    p = sub.add_parser("verify"); p.add_argument("run"); p.add_argument("step")
    p.add_argument("--verifier", required=True); p.add_argument("--verdict", required=True, choices=["pass", "fail"])
    p.add_argument("--note")
    for name in ("done", "skip"):
        p = sub.add_parser(name); p.add_argument("run"); p.add_argument("step"); p.add_argument("--note")
    p = sub.add_parser("status"); p.add_argument("run"); p.add_argument("--json", action="store_true")
    sub.add_parser("list")
    a = ap.parse_args(argv)
    store = runs_dir(a.runs)

    if a.cmd == "start":
        run = start(store, a.workflow, a.objective, a.out_dir)
        print(run["id"])
        print(f"deliverables go in: {run['out_dir']}", file=sys.stderr)
        return 0
    if a.cmd == "list":
        for p in sorted(store.glob("*.json")) if store.is_dir() else []:
            s = summary(json.loads(p.read_text(encoding="utf-8")))
            print(f"{s['id']}  {'complete' if s['complete'] else 'open'}  {s['counts']}")
        return 0
    path = run_file(store, a.run)
    run = json.loads(path.read_text(encoding="utf-8"))
    if a.cmd == "approve":
        approve(run, a.gate, a.by, a.quote)
    elif a.cmd == "verify":
        verify(run, a.step, a.verifier, a.verdict, a.note)
    elif a.cmd in ("done", "skip"):
        finish(run, a.step, "done" if a.cmd == "done" else "skipped", a.note)
    if a.cmd != "status":
        save(path, run)
    s = summary(run)
    if a.cmd == "status" and a.json:
        print(json.dumps({**s, "run": run}, indent=2, ensure_ascii=False))
    else:
        print(f"{s['id']}: done {s['counts']['done']}, skipped {s['counts']['skipped']}, "
              f"pending {s['counts']['pending']}; ready: {', '.join(s['ready']) or '-'}; "
              f"needs approval: {', '.join(s['needs_approval']) or '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
