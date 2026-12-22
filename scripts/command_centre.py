#!/usr/bin/env python3
"""Command centre for AI Company OS agents (stdlib only). Works on the company's ops folder.

Enable it for a company: `command_centre.py init` (creates companies/<slug>/ops). The plugin hook then records
activity and enforces the gate in every session where COMPANY_OS_COMPANY (or COMPANY_OS_OPS) points to it.

Commands:
  init                                 create the ops folder and registry
  status [--html] [--run RUN_ID]       department status (green/amber/red); --html writes reports/status.html
  agents                               agent floor: status, authority, activity today
  pause WHO --by NAME --reason TEXT    kill switch (WHO = agent, dept:<department> or *); prints blast radius
  resume WHO --by NAME --quote TEXT
  promote AGENT --to A? --by NAME --quote TEXT      one level up; needs verified work and no open incidents
  incident open AGENT --summary TEXT --by NAME [--severity N] [--evidence PATH] [--run RUN_ID]
  incident classify ID --severity N --root-cause CAUSE --by NAME [--note TEXT]
  incident close ID --fix TEXT --eval-case PATH --by NAME
  incident review AGENT --decision confirm|clear --by NAME --quote TEXT   (quarantined agents)
  incident list
  slo                                  evaluate SLOs; opens an incident for each breach
  outcome add RUN_FILE STEP --metric M --value V --unit U --evidence PATH --by NAME
  outcome list
  handover AGENT                       write the position handover pack
  gaps                                 skills-gap radar
  canary start SKILL CANDIDATE --percent N --shadow RESULT.json --by NAME --quote TEXT
  canary status | canary promote|rollback --by NAME --quote TEXT
  brief [--days 7]                     weekly executive brief (markdown)
  audit verify | audit anchor | audit pack YYYY-MM
                                       check the chain (and anchors) / record the head outside the project /
                                       export a month. Anchor regularly (e.g. daily): it catches rewrites and
                                       truncation that a plain hash chain cannot.
Ops folder: --ops DIR, $COMPANY_OS_OPS, or companies/$COMPANY_OS_COMPANY/ops.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from opsc import canary, gaps, handover, incidents, metrics, report, store  # noqa: E402


def need_ops(a, create=False):
    ops = store.ops_dir(a.ops)
    if ops is None:
        raise SystemExit("no ops folder: pass --ops, or set COMPANY_OS_COMPANY / COMPANY_OS_OPS")
    if not ops.is_dir() and not create:
        raise SystemExit(f"{ops} does not exist; run `command_centre.py init` first")
    return ops


def show(obj):
    print(json.dumps(obj, indent=1, ensure_ascii=False, default=str))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ops")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    p = sub.add_parser("status"); p.add_argument("--html", action="store_true"); p.add_argument("--run")
    sub.add_parser("agents")
    p = sub.add_parser("pause"); p.add_argument("who"); p.add_argument("--by", required=True)
    p.add_argument("--reason", required=True)
    p = sub.add_parser("resume"); p.add_argument("who"); p.add_argument("--by", required=True)
    p.add_argument("--quote", required=True)
    p = sub.add_parser("promote"); p.add_argument("agent"); p.add_argument("--to", required=True)
    p.add_argument("--by", required=True); p.add_argument("--quote", required=True)
    inc = sub.add_parser("incident").add_subparsers(dest="sub", required=True)
    p = inc.add_parser("open"); p.add_argument("agent"); p.add_argument("--summary", required=True)
    p.add_argument("--by", required=True); p.add_argument("--severity", type=int); p.add_argument("--evidence")
    p.add_argument("--run")
    p = inc.add_parser("classify"); p.add_argument("id"); p.add_argument("--severity", type=int, required=True)
    p.add_argument("--root-cause", required=True); p.add_argument("--by", required=True); p.add_argument("--note")
    p = inc.add_parser("close"); p.add_argument("id"); p.add_argument("--fix", required=True)
    p.add_argument("--eval-case"); p.add_argument("--by", required=True)
    p = inc.add_parser("review"); p.add_argument("agent"); p.add_argument("--decision", required=True)
    p.add_argument("--by", required=True); p.add_argument("--quote", required=True)
    inc.add_parser("list")
    sub.add_parser("slo")
    out = sub.add_parser("outcome").add_subparsers(dest="sub", required=True)
    p = out.add_parser("add"); p.add_argument("run_file"); p.add_argument("step")
    for f in ("--metric", "--value", "--unit", "--evidence", "--by"):
        p.add_argument(f, required=True)
    out.add_parser("list")
    p = sub.add_parser("handover"); p.add_argument("agent")
    sub.add_parser("gaps")
    can = sub.add_parser("canary").add_subparsers(dest="sub", required=True)
    p = can.add_parser("start"); p.add_argument("skill"); p.add_argument("candidate")
    p.add_argument("--percent", type=int); p.add_argument("--shadow", required=True)
    p.add_argument("--by", required=True); p.add_argument("--quote", required=True)
    can.add_parser("status")
    for n in ("promote", "rollback"):
        p = can.add_parser(n); p.add_argument("--by", required=True); p.add_argument("--quote", required=True)
    p = sub.add_parser("brief"); p.add_argument("--days", type=int, default=7)
    aud = sub.add_parser("audit").add_subparsers(dest="sub", required=True)
    aud.add_parser("verify")
    aud.add_parser("anchor")
    p = aud.add_parser("pack"); p.add_argument("month")
    a = ap.parse_args(argv)

    if a.cmd == "init":
        ops = need_ops(a, create=True)
        ops.mkdir(parents=True, exist_ok=True)
        reg = store.registry(ops)
        store.save_registry(ops, reg)
        if not (ops / "config.json").exists():
            store.write_json(ops / "config.json", {"_comment": "Overrides of catalog/ops-defaults.json"})
        store.append(ops, "registry", action="init", agents=len(reg["agents"]))
        print(f"command centre ready: {ops} ({len(reg['agents'])} agents registered)")
        return 0
    ops = need_ops(a)
    if a.cmd == "status":
        if a.html:
            print(report.write_status(ops, a.run))
        else:
            for d, s in metrics.department_status(ops).items():
                print(f"{s['colour']:6} {d:24} {'; '.join(s['reasons']) or 'ok'}")
    elif a.cmd == "agents":
        reg = store.registry(ops)
        st = metrics.agent_stats(store.events(ops, since=metrics.since_days(1)))
        for n, x in sorted(reg["agents"].items()):
            s = st.get(n, {})
            print(f"{n:34} {x.get('status', ''):12} {x.get('level', ''):3} tools today {s.get('tool_calls', 0):4}"
                  f"  tokens {s.get('tokens', 0):>9,}")
    elif a.cmd == "pause":
        show(metrics.set_pause(ops, a.who, True, a.by, a.reason))
    elif a.cmd == "resume":
        show(metrics.set_pause(ops, a.who, False, a.by, quote=a.quote))
    elif a.cmd == "promote":
        show(metrics.promote(ops, a.agent, a.to, a.by, a.quote))
    elif a.cmd == "incident":
        if a.sub == "open":
            show(incidents.open_(ops, a.agent, a.summary, a.by, a.severity, a.evidence, a.run))
        elif a.sub == "classify":
            show(incidents.classify(ops, a.id, a.severity, a.root_cause, a.by, a.note))
        elif a.sub == "close":
            show(incidents.close(ops, a.id, a.fix, a.eval_case, a.by))
        elif a.sub == "review":
            show(incidents.review_quarantine(ops, a.agent, a.decision, a.by, a.quote))
        else:
            for i in incidents.all_incidents(ops):
                print(f"{i['id']} {i['status']:6} sev {i.get('severity')} {i['agent']:28} {i['summary']}")
    elif a.cmd == "slo":
        res = metrics.slo_check(ops)
        for r in res:
            print(f"{'BREACH' if r['breached'] else 'ok':6} {r['slo']:20} {r['key']:28} {r['value']} {r['target']}")
        if not res:
            print("not enough data for any SLO yet")
    elif a.cmd == "outcome":
        if a.sub == "add":
            show(metrics.record_outcome(ops, a.run_file, a.step, a.metric, a.value, a.unit, a.evidence, a.by))
        else:
            for o in metrics.outcomes(ops):
                print(f"{o['ts'][:10]} {o['agent']:24} {o['metric']}: {o['value']:g} {o['unit']}")
    elif a.cmd == "handover":
        print(handover.build(ops, a.agent))
    elif a.cmd == "gaps":
        r = gaps.radar(store.events(ops))
        for d, v in r.items():
            print(f"{d:24} prompts {v['prompts']:4}  no skill loaded {v['unrouted']:4}  ({v['unrouted_rate']:.0%})")
        if not r:
            print("no business prompts recorded yet")
    elif a.cmd == "canary":
        cfg = store.load_config(ops)["canary"]
        if a.sub == "start":
            show(canary.start(ops, a.skill, a.candidate, a.percent or cfg["default_percent"], a.shadow, a.by, a.quote))
        elif a.sub == "status":
            show(canary.status(ops) or "no canary")
        else:
            show(canary.finish(ops, a.sub, a.by, a.quote))
    elif a.cmd == "brief":
        print(report.brief(ops, a.days))
    elif a.cmd == "audit":
        if a.sub == "verify":
            ok, problems = store.verify_chain(ops)
            problems += store.check_anchors(ops)
            print("audit chain intact" + ("" if store.anchor_file().is_file() else " (no anchors yet)")
                  if not problems else "audit chain BROKEN:\n" + "\n".join(problems))
            return 0 if not problems else 1
        if a.sub == "anchor":
            show(store.anchor(ops))
            return 0
        print(report.audit_pack(ops, a.month))
    return 0


if __name__ == "__main__":
    sys.exit(main())
