"""SLOs, promotion ladder, kill switch, outcomes and department status (stdlib only)."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import incidents, store
from .policy import level_index
from .store import LEVELS


def since_days(days):
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")


def agent_stats(evts):
    """Per agent: verified passes/fails, tool calls, failed tools, denials, budget tokens, tasks (agent runs).

    Verification counts once per workflow step (its latest verdict), so re-verifying cannot inflate it.
    """
    st, latest = {}, {}
    blank = lambda: {"verified": 0, "verified_pass": 0, "tool_calls": 0, "failed_tools": 0, "denials": 0,
                     "tokens": 0, "tasks": 0, "department": None}
    for e in evts:
        if e["type"] == "verify":
            if e.get("step_agent"):
                key = (e.get("run"), e.get("step")) if e.get("run") else ("seq", e["seq"])
                latest[key] = (e["step_agent"], e.get("verdict"))
            continue
        a = e.get("agent")
        if not a:
            continue
        s = st.setdefault(a, blank())
        if e["type"] == "tool":
            s["tool_calls"] += 1
            s["failed_tools"] += 0 if e.get("ok", True) else 1
        elif e["type"] == "gate":
            s["denials"] += 1
        elif e["type"] == "usage":
            s["tokens"] += e.get("budget_tokens", 0)
            s["department"] = e.get("department") or s["department"]
        elif e["type"] == "agent_stop":
            s["tasks"] += 1
    for a, verdict in latest.values():
        s = st.setdefault(a, blank())
        s["verified"] += 1
        s["verified_pass"] += 1 if verdict == "pass" else 0
    return st


def slo_check(ops, open_incidents=True):
    """Evaluate every SLO; open an incident per breach (once per SLO, scope and day). Returns results."""
    cfg = store.load_config(ops)
    reg = store.registry(ops, cfg)
    results = []
    for slo in cfg["slos"]:
        st = agent_stats(store.events(ops, since=since_days(slo["window_days"])))
        groups = {}
        for a, s in st.items():
            key = a if slo["scope"] == "agent" else (reg["agents"].get(a, {}).get("department") or s["department"])
            if key is None or a == "main":
                continue
            g = groups.setdefault(key, {"verified": 0, "verified_pass": 0, "denials": 0, "tokens": 0, "tasks": 0})
            for k in g:
                g[k] += s[k]
        for key, g in groups.items():
            metric = slo["metric"]
            if metric == "verified_pass_rate":
                n, val = g["verified"], (g["verified_pass"] / g["verified"] if g["verified"] else None)
            elif metric == "gate_denials":
                n, val = g["denials"], g["denials"]
            elif metric == "tokens_per_task":
                n, val = g["tasks"], (g["tokens"] / g["tasks"] if g["tasks"] else None)
            else:
                continue
            if val is None or n < slo.get("min_samples", 1):
                continue
            breached = ("min" in slo and val < slo["min"]) or ("max" in slo and val > slo["max"])
            r = {"slo": slo["id"], "scope": slo["scope"], "key": key, "value": round(val, 3), "samples": n,
                 "target": {k: slo[k] for k in ("min", "max") if k in slo}, "breached": breached}
            results.append(r)
            if breached and open_incidents:
                tag = f"slo:{slo['id']}:{key}"
                if not any(i.get("evidence") == tag and i["status"] == "open" for i in incidents.all_incidents(ops)):
                    agent = key if slo["scope"] == "agent" else f"dept:{key}"
                    incidents.open_(ops, agent, f"SLO {slo['id']} breached: {r['value']} vs {r['target']}",
                                    by="command-centre:slo-monitor", evidence=tag, source="slo")
    return results


def set_pause(ops, who, paused, by, reason="", quote=""):
    """Kill switch. who = agent name, 'dept:<department>' or '*' (everything). Resume needs a person and words."""
    if not by or not by.strip():
        raise SystemExit("needs --by")
    if not paused and not (quote or "").strip():
        raise SystemExit("resume needs --quote (the person's words)")
    with store.registry_txn(ops) as reg:
        if who not in reg["agents"] and who != "*" and not who.startswith("dept:"):
            raise SystemExit(f"unknown agent {who!r}; use an agent name, dept:<department> or *")
        if who.startswith("dept:") and who[5:] not in {a.get("department") for a in reg["agents"].values()}:
            raise SystemExit(f"unknown department {who[5:]!r}")
        a = reg["agents"].setdefault(who, {"status": "active"})
        if a.get("status") in ("quarantined", "retired"):
            raise SystemExit(f"{who} is {a['status']}: only `incident review` changes that")
        if paused:
            if a.get("status") != "paused":
                a["status_before_pause"] = a.get("status", "active")
            a["status"], a["reason"] = "paused", reason
        else:
            if a.get("status") != "paused":
                raise SystemExit(f"{who} is not paused")
            a["status"] = a.pop("status_before_pause", "active")
            a["reason"] = ""
    store.append(ops, "registry", action="pause" if paused else "resume", agent=who, by=by, reason=reason,
                 quote=quote or None)
    return blast_radius(ops, who)


def blast_radius(ops, who, runs_dir=None):
    """What a pause affects: open workflow steps owned by it, pending approvals, recent activity."""
    reg = store.registry(ops)
    names = {n for n, a in reg["agents"].items() if who == "*" or n == who
             or (who.startswith("dept:") and a.get("department") == who[5:])}
    runs = Path(runs_dir) if runs_dir else ops.parent / "runs"
    open_steps, pending = [], []
    for p in sorted(runs.glob("*.json")) if runs.is_dir() else []:
        run = json.loads(p.read_text(encoding="utf-8"))
        for sid, s in run.get("steps", {}).items():
            if s["status"] == "pending" and s.get("agent") in names:
                open_steps.append(f"{run['id']}:{sid}")
        for gid, g in run.get("gates", {}).items():
            if not g.get("approval") and run["steps"].get(g["before_step"], {}).get("agent") in names:
                pending.append(f"{run['id']}:{gid}")
    recent = [e for e in store.events(ops, since=since_days(1)) if e.get("agent") in names and e["type"] == "tool"]
    return {"who": who, "agents": sorted(names), "open_steps": open_steps, "pending_approvals": pending,
            "tool_calls_last_24h": len(recent)}


def promote(ops, agent, to, by, quote):
    cfg = store.load_config(ops)
    if not by.strip() or not quote.strip() or store.short_agent(by) == agent:
        raise SystemExit("promotion needs a person (--by, not the agent) and their words (--quote)")
    s = agent_stats(store.events(ops)).get(agent, {})
    need = cfg["promotion"]["verified_tasks"]
    open_inc = [i for i in incidents.all_incidents(ops) if i["agent"] == agent and i["status"] == "open"]
    with store.registry_txn(ops, cfg) as reg:
        a = reg["agents"].get(agent)
        if not a:
            raise SystemExit(f"unknown agent {agent}")
        if a.get("status") in ("paused", "quarantined", "retired"):
            raise SystemExit(f"{agent} is {a['status']}: resolve that before a promotion")
        if to not in LEVELS or level_index(to) != level_index(a["level"]) + 1:
            raise SystemExit(f"{agent} is {a['level']}: promote one level at a time")
        if s.get("verified_pass", 0) < need:
            raise SystemExit(f"{agent} has {s.get('verified_pass', 0)} verified passes; promotion needs {need}")
        if len(open_inc) > cfg["promotion"]["max_open_incidents"]:
            raise SystemExit(f"{agent} has open incidents: {', '.join(i['id'] for i in open_inc)}")
        old = a["level"]
        a.update(level=to, status="active" if a.get("status") == "probation" else a.get("status", "active"))
    store.append(ops, "registry", action="promote", agent=agent, frm=old, to=to, by=by, quote=quote)
    return a


def record_outcome(ops, run_file, step, metric, value, unit, evidence, by):
    """A business outcome counts only if its step was verified as passing by someone else."""
    run = json.loads(Path(run_file).read_text(encoding="utf-8"))
    s = run["steps"].get(step)
    if not s:
        raise SystemExit(f"unknown step {step}")
    v = s.get("verification") or {}
    if v.get("verdict") != "pass":
        raise SystemExit(f"step {step} has no passing verification; outcomes need verified work")
    if not evidence or not Path(evidence).is_file():
        raise SystemExit("--evidence must be a file that shows the outcome")
    rec = {"ts": store.now_iso(), "run": run["id"], "step": step, "agent": s["agent"], "metric": metric,
           "value": float(value), "unit": unit, "evidence": str(evidence), "by": by,
           "verified_by": v.get("by")}
    with (ops / "outcomes.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    store.append(ops, "outcome", agent=s["agent"], run=run["id"], step=step, metric=metric, value=float(value),
                 unit=unit, by=by)
    return rec


def outcomes(ops):
    p = ops / "outcomes.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.is_file() else []


def department_status(ops):
    """green / amber / red per department, with the reasons."""
    cfg = store.load_config(ops)
    reg = store.registry(ops, cfg)
    st = agent_stats(store.events(ops, since=since_days(1)))
    slos = slo_check(ops, open_incidents=False)
    incs = [i for i in incidents.all_incidents(ops) if i["status"] == "open"]
    out = {}
    depts = sorted({a.get("department") for n, a in reg["agents"].items() if a.get("department")})
    for d in depts:
        members = [n for n, a in reg["agents"].items() if a.get("department") == d]
        reasons, colour = [], "green"
        tokens = sum(st.get(m, {}).get("tokens", 0) for m in members)
        share = tokens / cfg["budgets"]["department_tokens_per_day"] if cfg["budgets"]["department_tokens_per_day"] else 0
        sev = [i for i in incs if i["agent"] in members or i["agent"] == f"dept:{d}"]
        paused = [m for m in members if reg["agents"][m].get("status") in ("paused", "quarantined")]
        breached = [r for r in slos if r["breached"] and (r["key"] == d or r["key"] in members)]
        all_paused = reg["agents"].get("*", {}).get("status") == "paused"
        dept_paused = reg["agents"].get(f"dept:{d}", {}).get("status") == "paused"
        if all_paused:
            reasons.append("kill switch: all agents paused")
        elif dept_paused:
            reasons.append("department paused")
        if any((i.get("severity") or 0) >= 2 for i in sev) or paused or breached or dept_paused or all_paused:
            colour = "red"
        elif sev or share >= cfg["status_thresholds"]["amber_budget_share"]:
            colour = "amber"
        reasons += [f"open incident {i['id']}" for i in sev] + [f"{m} {reg['agents'][m]['status']}" for m in paused]
        reasons += [f"SLO {r['slo']} breached ({r['value']})" for r in breached]
        if share >= cfg["status_thresholds"]["amber_budget_share"]:
            reasons.append(f"budget {share:.0%} used today")
        act = {k: sum(st.get(m, {}).get(k, 0) for m in members) for k in ("tool_calls", "failed_tools", "denials",
                                                                           "verified", "verified_pass")}
        out[d] = {"colour": colour, "reasons": reasons, "agents": members, "tokens_today": tokens,
                  "budget_share": round(share, 3), **act}
    return out
