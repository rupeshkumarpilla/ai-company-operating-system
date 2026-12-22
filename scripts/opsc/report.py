"""Status page, task traces and the weekly executive brief (stdlib only; static HTML, no scripts).

Everything shown comes from the event log, the registry, incidents, outcomes and run ledgers. Empty sections
say so: the page never fills gaps with sample numbers.
"""
import html
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from . import canary, gaps, incidents, metrics, store

CSS = """
:root{--bg:#0b0d10;--panel:#12161b;--line:#1f262e;--text:#e6e9ee;--muted:#8a95a3;--green:#3fb37f;--amber:#e0a23b;
--red:#e5534b;--accent:#7aa2f7}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);
font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,sans-serif}header{padding:24px 32px;border-bottom:1px
solid var(--line);display:flex;justify-content:space-between;align-items:baseline}h1{font-size:20px;margin:0;
letter-spacing:.02em}h2{font-size:13px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin:28px
0 12px}main{padding:0 32px 40px;max-width:1400px}.grid{display:grid;grid-template-columns:repeat(auto-fill,
minmax(240px,1fr));gap:12px}.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:
14px 16px}.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:8px}.green{background:
var(--green)}.amber{background:var(--amber)}.red{background:var(--red)}.k{color:var(--muted);font-size:12px}
table{width:100%;border-collapse:collapse;background:var(--panel);border:1px solid var(--line);border-radius:10px;
overflow:hidden}th,td{text-align:left;padding:8px 12px;border-bottom:1px solid var(--line);font-size:13px}th{color:
var(--muted);font-weight:500}.tag{padding:1px 8px;border-radius:99px;border:1px solid var(--line);font-size:12px}
.empty{color:var(--muted);font-style:italic}.tl{border-left:2px solid var(--line);margin-left:6px;padding-left:16px}
.tl div{margin:6px 0}.mono{font-family:ui-monospace,Menlo,monospace;font-size:12px}
"""


def e(x):
    return html.escape(str(x if x is not None else "—"))


def table(headers, rows, empty="Nothing recorded yet."):
    if not rows:
        return f'<p class="empty">{e(empty)}</p>'
    h = "".join(f"<th>{e(x)}</th>" for x in headers)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><tr>{h}</tr>{b}</table>"


def trace_html(ops: Path, run_id):
    run_path = ops.parent / "runs" / f"{run_id}.json"
    if not run_path.is_file():
        return f'<p class="empty">Run {e(run_id)} not found.</p>'
    run = json.loads(run_path.read_text(encoding="utf-8"))
    items = []
    for ev in run.get("events", []):
        who = ev.get("by") or (run["steps"].get(ev.get("step"), {}).get("agent") if ev.get("step") else "")
        what = ev.get("event") + (f" · {ev.get('step') or ev.get('gate')}" if ev.get("step") or ev.get("gate") else "")
        items.append(f'<div><span class="mono k">{e(ev["at"])}</span> &nbsp;{e(what)} <span class="k">{e(who)}</span></div>')
    steps = [[e(sid), e(s["agent"]), f'<span class="tag">{e(s["status"])}</span>',
              e((s.get("verification") or {}).get("verdict")), e(", ".join(s.get("outputs", [])))]
             for sid, s in run["steps"].items()]
    return (f"<h2>Trace · {e(run['workflow'])} · {e(run['objective'])}</h2>"
            + table(["Step", "Agent", "Status", "Verified", "Outputs"], steps)
            + f'<h2>Timeline</h2><div class="card tl">{"".join(items)}</div>')


def status_html(ops: Path, run_id=None):
    reg = store.registry(ops)
    depts = metrics.department_status(ops)
    incs = incidents.all_incidents(ops)
    evts = store.events(ops)
    ok, problems = store.verify_chain(ops)
    st = metrics.agent_stats(store.events(ops, since=metrics.since_days(1)))
    cards = []
    for d, s in depts.items():
        reasons = "<br>".join(e(r) for r in s["reasons"]) or "No issues"
        cards.append(f'<div class="card"><div><span class="dot {s["colour"]}"></span><b>{e(d)}</b></div>'
                     f'<div class="k">{len(s["agents"])} agents · {s["tool_calls"]} tool calls today · '
                     f'{s["tokens_today"]:,} tokens</div><div class="k" style="margin-top:6px">{reasons}</div></div>')
    agents = []
    for n, a in sorted(reg["agents"].items()):
        if n == "*" or n.startswith("dept:"):
            continue
        s = st.get(n, {})
        agents.append([e(n), e(a.get("department")), f'<span class="tag">{e(a.get("status"))}</span>',
                       e(a.get("level")), e(s.get("tool_calls", 0)), e(s.get("tokens", 0)),
                       e(f"{s['verified_pass']}/{s['verified']}" if s.get("verified") else "—")])
    open_incs = [[e(i["id"]), e(i["agent"]), e(i.get("severity")), e(i.get("root_cause")), e(i["summary"]),
                  e(i.get("consequence"))] for i in incs if i["status"] == "open"]
    pending = []
    runs = ops.parent / "runs"
    for p in sorted(runs.glob("*.json")) if runs.is_dir() else []:
        r = json.loads(p.read_text(encoding="utf-8"))
        pending += [[e(r["id"]), e(g), e(x["reason"])] for g, x in r.get("gates", {}).items() if not x.get("approval")
                    and r["steps"].get(x["before_step"], {}).get("status") == "pending"]
    recent = [[f'<span class="mono">{e(x["ts"][11:19])}</span>', e(x["type"]), e(x.get("agent")),
               e(x.get("tool") or x.get("action") or x.get("step")), e(x.get("target") or x.get("reason") or "")]
              for x in evts[-25:][::-1]]
    radar = [[e(d), e(v["prompts"]), e(v["unrouted"]), e(f"{v['unrouted_rate']:.0%}")]
             for d, v in gaps.radar(evts).items()]
    c = canary.status(ops, evts)
    canary_html = ('<p class="empty">No canary running.</p>' if not c else
                   table(["Skill", "Candidate", "State", "Share", "Current pass", "Candidate pass", "Advice"],
                         [[e(c["skill"]), e(c["candidate"]), e(c["state"]), e(f"{c['percent']}%"),
                           e(c["arms"]["current"]["verified_pass_rate"]), e(c["arms"]["candidate"]["verified_pass_rate"]),
                           e(c["recommendation"])]]))
    chain = (f'<span class="dot green"></span>audit chain intact ({len(evts)} events)' if ok else
             f'<span class="dot red"></span>audit chain BROKEN: {e(problems[0])}')
    body = (f'<h2>Departments</h2><div class="grid">{"".join(cards) or "<p class=empty>No departments.</p>"}</div>'
            f'<h2>Agent floor</h2>{table(["Agent", "Department", "Status", "Authority", "Tool calls today", "Tokens today", "Verified"], agents)}'
            f'<h2>Open incidents</h2>{table(["ID", "Agent", "Severity", "Root cause", "Summary", "Consequence"], open_incs, "No open incidents.")}'
            f'<h2>Waiting for your approval</h2>{table(["Run", "Gate", "Why"], pending, "Nothing waiting.")}'
            f'<h2>Skills-gap radar</h2>{table(["Department", "Business prompts", "No skill loaded", "Rate"], radar)}'
            f'<h2>Canary</h2>{canary_html}'
            + (trace_html(ops, run_id) if run_id else "")
            + f'<h2>Recent activity</h2>{table(["Time (UTC)", "Event", "Agent", "What", "Detail"], recent)}'
            f'<p class="k" style="margin-top:24px">{chain}</p>')
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1"><title>Command centre</title><style>{CSS}</style></head>'
            f'<body><header><h1>Command centre</h1><span class="k">Generated {e(store.now_iso())} · real data '
            f'only</span></header><main>{body}</main></body></html>')


def write_status(ops: Path, run_id=None):
    out = ops / "reports" / "status.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(status_html(ops, run_id), encoding="utf-8")
    return out


def brief(ops: Path, days=7):
    since = metrics.since_days(days)
    evts = store.events(ops, since=since)
    reg = store.registry(ops)
    st = metrics.agent_stats(evts)
    incs = incidents.all_incidents(ops)
    new_inc = [i for i in incs if i["opened"] >= since]
    outs = [o for o in metrics.outcomes(ops) if o["ts"] >= since]
    tokens = sum(s["tokens"] for s in st.values())
    costs = [x.get("est_cost_usd") for x in evts if x["type"] == "usage" and x.get("est_cost_usd") is not None]
    ver = sum(s["verified"] for s in st.values())
    ver_pass = sum(s["verified_pass"] for s in st.values())
    depts = metrics.department_status(ops)
    runs = ops.parent / "runs"
    pending = []
    for p in sorted(runs.glob("*.json")) if runs.is_dir() else []:
        r = json.loads(p.read_text(encoding="utf-8"))
        pending += [f"{r['id']} · {g}: {x['reason']}" for g, x in r.get("gates", {}).items() if not x.get("approval")
                    and r["steps"].get(x["before_step"], {}).get("status") == "pending"]
    busiest = Counter({a: s["tool_calls"] for a, s in st.items() if a != "main"}).most_common(3)
    L = [f"# Weekly brief — {datetime.now(timezone.utc).date()} (last {days} days)", "",
         "## What the organisation did",
         f"- {sum(s['tool_calls'] for s in st.values())} tool calls, {sum(s['tasks'] for s in st.values())} agent runs, "
         f"{tokens:,} budget tokens" + (f", about ${sum(costs):.2f} estimated" if costs else " (no prices set)"),
         f"- verified work: {ver_pass} of {ver} checks passed" if ver else "- no work was verified this week",
         "- busiest agents: " + (", ".join(f"{a} ({n})" for a, n in busiest) or "none")]
    L += ["", "## Results"] + ([f"- {o['metric']}: {o['value']:g} {o['unit']} ({o['agent']}, verified by "
                                f"{o['verified_by']})" for o in outs] or ["- no verified outcomes recorded"])
    L += ["", "## What went wrong"] + ([f"- {i['id']} {i['agent']}: {i['summary']} (sev {i.get('severity')}, "
                                        f"cause {i.get('root_cause')}, {i['status']})" for i in new_inc]
                                       or ["- no new incidents"])
    red = [d for d, s in depts.items() if s["colour"] == "red"]
    L += [f"- departments in red: {', '.join(red)}"] if red else []
    L += ["", "## Needs your decision"] + ([f"- {x}" for x in pending] or ["- nothing waiting"])
    quarantined = [n for n, a in reg["agents"].items() if a.get("status") == "quarantined"]
    L += [f"- quarantined, review needed: {', '.join(quarantined)}"] if quarantined else []
    gap = [f"{d} ({v['unrouted']} of {v['prompts']})" for d, v in gaps.radar(evts).items() if v["unrouted"]]
    L += ["", "## Skills gaps"] + ([f"- requests that loaded no skill: {', '.join(gap)}"] if gap else ["- none seen"])
    out = ops / "reports" / f"brief-{datetime.now(timezone.utc).date()}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    return out


def audit_pack(ops: Path, month):
    """Export one month (YYYY-MM): events, incidents, approvals and the chain check, as one JSON file."""
    import re
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month or ""):
        raise SystemExit("month must look like 2026-12")
    ok, problems = store.verify_chain(ops)
    evts = [x for x in store.events(ops) if x["ts"].startswith(month)]
    pack = {"month": month, "generated": store.now_iso(), "chain_ok": ok, "chain_problems": problems,
            "first_seq": evts[0]["seq"] if evts else None, "last_seq": evts[-1]["seq"] if evts else None,
            "last_hash": evts[-1]["hash"] if evts else None, "events": evts,
            "incidents": [i for i in incidents.all_incidents(ops) if i["opened"].startswith(month)],
            "approvals": [x for x in evts if x["type"] in ("approval", "registry", "canary")]}
    out = ops / "reports" / f"audit-{month}.json"
    store.write_json(out, pack)
    return out
