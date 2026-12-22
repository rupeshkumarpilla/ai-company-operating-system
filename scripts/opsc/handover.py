"""Position handover pack: what a replacement needs, owned by the position, not the agent (stdlib only).

Sources: the role map (catalog/roles.json), the agent definition, company memory notes that mention the agent
or its department, its workflow steps from the run ledgers, its incidents with root causes and fixes, its open
work and SLO results. Defective instructions are not copied: the pack lists incidents whose root cause was
`instructions` so the replacement starts from the fixed skill, not the old prompt.
"""
import json
import subprocess
import sys
from pathlib import Path

from . import incidents, metrics, store


def roles_for(agent):
    roles = json.loads((store.ROOT / "catalog" / "roles.json").read_text(encoding="utf-8"))["departments"]
    return [(d, r) for d, rs in roles.items() for r in rs if r.get("agent") == agent]


def memory_notes(company_dir: Path, query, k=6):
    store_dir = company_dir / "memory"
    if not store_dir.is_dir():
        return []
    script = store.ROOT / "skills" / "shared" / "company-memory" / "scripts" / "memory.py"
    r = subprocess.run([sys.executable, str(script), "--store", str(store_dir), "--json", "search", query,
                        "-k", str(k)], capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        return []
    try:
        data = json.loads(r.stdout)
    except ValueError:
        return []
    return data if isinstance(data, list) else data.get("results", [])


def build(ops: Path, agent):
    cat = store.agent_catalog()
    if agent not in cat:
        raise SystemExit(f"unknown agent {agent}")
    a = cat[agent]
    reg = store.registry(ops)
    company_dir = ops.parent
    done, failed_verifications, open_steps = [], [], []
    runs = company_dir / "runs"
    for p in sorted(runs.glob("*.json")) if runs.is_dir() else []:
        run = json.loads(p.read_text(encoding="utf-8"))
        for sid, s in run.get("steps", {}).items():
            if s.get("agent") != agent:
                continue
            tag = f"{run['workflow']} / {sid} ({run['id']})"
            if s["status"] == "pending":
                open_steps.append(tag)
            elif s["status"] == "done":
                done.append(tag + (" — verified" if (s.get("verification") or {}).get("verdict") == "pass" else ""))
            for v in s.get("verifications", []):
                if v["verdict"] == "fail":
                    failed_verifications.append(f"{tag}: {v.get('note')}")
    incs = [i for i in incidents.all_incidents(ops) if i["agent"] == agent]
    slos = [r for r in metrics.slo_check(ops, open_incidents=False) if r["key"] in (agent, a["department"])]
    notes = memory_notes(company_dir, f"{agent} {a['department']}")
    L = [f"# Handover pack: {agent}", "",
         f"Position in **{a['department']}**. Generated {store.now_iso()} from the command centre. "
         "This pack belongs to the position; give it to whoever takes the role.", "",
         "## Job description", a["description"], "",
         "## Roles covered"]
    L += [f"- {r['role']} ({d}): skills {', '.join(r.get('skills') or []) or '—'}" for d, r in roles_for(agent)] or ["- none mapped"]
    rec = reg["agents"].get(agent, {})
    L += ["", "## Current standing", f"- status {rec.get('status')}, authority {rec.get('level')}",
          f"- tools: {a.get('tools')}", "", "## Open work (hand over first)"]
    L += [f"- {x}" for x in open_steps] or ["- none"]
    L += ["", "## What worked (completed steps)"] + ([f"- {x}" for x in done[-15:]] or ["- none recorded"])
    L += ["", "## Mistakes and fixes"]
    for i in incs:
        L.append(f"- {i['id']} sev {i.get('severity')} root cause {i.get('root_cause')}: {i['summary']}"
                 + (f" — fix: {i['fix']} (eval: {i.get('eval_case')})" if i.get("fix") else " — still open"))
    L += [f"- rejected work: {x}" for x in failed_verifications]
    if not incs and not failed_verifications:
        L.append("- none recorded")
    bad_instr = [i["id"] for i in incs if i.get("root_cause") == "instructions"]
    if bad_instr:
        L += ["", f"**Do not reuse the old instructions** behind {', '.join(bad_instr)}: start from the current, "
                  "fixed skill files."]
    L += ["", "## Service levels"] + ([f"- {r['slo']}: {r['value']} vs {r['target']} "
                                        f"({'BREACHED' if r['breached'] else 'ok'})" for r in slos] or ["- no data yet"])
    L += ["", "## Company knowledge to read"]
    L += [f"- [{n.get('id')}] {n.get('title') or n.get('summary') or ''}".rstrip() for n in notes] or \
         ["- no memory notes found for this position"]
    out = ops / "handover" / f"{agent}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    store.append(ops, "handover", agent=agent, file=str(out.relative_to(ops)))
    return out
