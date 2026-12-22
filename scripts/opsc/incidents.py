"""Incidents and blameless post-mortems, with the three-level consequence rules (stdlib only).

Separation of duties: the agent an incident is about can never report, classify or close it. Only a root cause
of `agent` (the agent itself failed, the others are not its fault) has consequences:
  severity 1 (bad)     improvement plan; two more chances; a third severity-1 within 30 days -> review
  severity 2 (severe)  authority drops to A1, status probation, every result needs verification
  severity 3 (extreme) quarantine: paused at A0 until a human confirms or clears the classification
Closing needs the fix and a new eval case (a file that exists) unless the cause is infrastructure.
"""
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import store

ROOT_CAUSES = ["agent", "instructions", "model", "tool", "data", "workflow", "infrastructure", "unknown"]
ID = re.compile(r"^INC-\d{4,}$")
# stricter statuses win: a consequence never lifts a quarantine, a retirement or a pause
RANK = {"active": 0, "probation": 1, "paused": 2, "quarantined": 3, "retired": 4}


def folder(ops: Path):
    return ops / "incidents"


def load(ops, iid):
    if not ID.match(iid or ""):
        raise SystemExit(f"invalid incident id {iid!r} (expected INC-0001)")
    p = folder(ops) / f"{iid}.json"
    if not p.is_file():
        raise SystemExit(f"incident {iid} not found")
    return json.loads(p.read_text(encoding="utf-8"))


def all_incidents(ops):
    f = folder(ops)
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(f.glob("*.json"))] if f.is_dir() else []


def _not_self(agent, who, what):
    if not who or not who.strip():
        raise SystemExit(f"{what} needs --by")
    if who.strip() == agent or store.short_agent(who.strip()) == agent:
        raise SystemExit(f"{agent} cannot {what} its own incident")


def open_(ops, agent, summary, by, severity=None, evidence=None, run=None, source="manual"):
    """Open an incident. A severity given here is the reporter's view only: it has no consequence until the
    incident is classified with a root cause (separation of reporting and classification)."""
    _not_self(agent, by, "report")
    if severity not in (None, 1, 2, 3):
        raise SystemExit("severity must be 1, 2 or 3")
    folder(ops).mkdir(parents=True, exist_ok=True)
    with store.locked(ops, ".incidents.lock"):
        nums = [int(p.stem[4:]) for p in folder(ops).glob("INC-*.json") if p.stem[4:].isdigit()]
        iid = f"INC-{(max(nums) if nums else 0) + 1:04d}"
        inc = {"id": iid, "agent": agent, "summary": summary, "reported_by": by, "opened": store.now_iso(),
               "status": "open", "severity": None, "reported_severity": severity, "root_cause": None,
               "evidence": evidence, "run": run, "source": source, "history": []}
        with open(folder(ops) / f"{iid}.json", "x", encoding="utf-8") as f:  # never overwrite an incident
            json.dump(inc, f, indent=1, ensure_ascii=False)
    store.append(ops, "incident", action="open", incident=iid, agent=agent, by=by, source=source,
                 reported_severity=severity)
    return inc


def classify(ops, iid, severity, root_cause, by, note=None):
    inc = load(ops, iid)
    _not_self(inc["agent"], by, "classify")
    if inc["status"] == "closed":
        raise SystemExit(f"{iid} is closed")
    if severity not in (1, 2, 3):
        raise SystemExit("severity must be 1 (bad), 2 (severe) or 3 (extreme)")
    if root_cause not in ROOT_CAUSES:
        raise SystemExit(f"root cause must be one of {ROOT_CAUSES}")
    inc.update(severity=severity, root_cause=root_cause, classified_by=by)
    inc["history"].append({"at": store.now_iso(), "action": "classify", "severity": severity,
                           "root_cause": root_cause, "by": by, "note": note})
    consequence = apply_consequence(ops, inc) if root_cause == "agent" else "none: not the agent's fault"
    inc["consequence"] = consequence
    store.write_json(folder(ops) / f"{iid}.json", inc)
    store.append(ops, "incident", action="classify", incident=iid, agent=inc["agent"], severity=severity,
                 root_cause=root_cause, by=by, consequence=consequence)
    return inc


def _tighten(a, status, level, reason):
    """Apply a stricter status and a lower level only; never loosen."""
    if RANK.get(status, 0) > RANK.get(a.get("status", "active"), 0):
        a["status"], a["reason"] = status, reason
    if store.LEVELS.index(level) < store.LEVELS.index(a.get("level", "A0") if a.get("level") in store.LEVELS
                                                      else "A0"):
        a["level"] = level


def apply_consequence(ops, inc):
    with store.registry_txn(ops) as reg:
        a = reg["agents"].setdefault(inc["agent"], {"status": "active", "level": "A1"})
        if inc["severity"] == 3:
            _tighten(a, "quarantined", "A0", f"{inc['id']}: extreme incident, awaiting human review")
            result = "quarantined at A0 until a human reviews it"
        elif inc["severity"] == 2:
            _tighten(a, "probation", "A1", f"{inc['id']}: severe incident")
            result = "probation at A1; results need verification"
        else:
            cutoff = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
            recent = [i for i in all_incidents(ops) if i["agent"] == inc["agent"] and i.get("severity") == 1
                      and i.get("root_cause") == "agent" and i["opened"] >= cutoff and i["id"] != inc["id"]]
            result = ("third bad result in 30 days: review the agent (retrain or replace)" if len(recent) >= 2
                      else f"improvement plan; chances left: {2 - len(recent)}")
    return result


def close(ops, iid, fix, eval_case, by, root=None):
    inc = load(ops, iid)
    _not_self(inc["agent"], by, "close")
    if inc.get("severity") is None:
        raise SystemExit("classify the incident before closing it")
    if not fix or not fix.strip():
        raise SystemExit("closing needs --fix: what changed so it does not happen again")
    if inc.get("root_cause") != "infrastructure":
        evals = (Path(root or store.ROOT) / "evals").resolve()
        case = (Path(root or store.ROOT) / (eval_case or "")).resolve()
        if not eval_case or evals not in case.parents or not case.is_file():
            raise SystemExit("closing needs --eval-case: a file under evals/ with the case that would catch this")
    inc.update(status="closed", fix=fix, eval_case=eval_case, closed=store.now_iso(), closed_by=by)
    store.write_json(folder(ops) / f"{iid}.json", inc)
    store.append(ops, "incident", action="close", incident=iid, agent=inc["agent"], by=by)
    return inc


def review_quarantine(ops, agent, decision, by, quote):
    """A human confirms (retire) or clears (back to probation at A1) a quarantined agent."""
    if not by.strip() or not quote.strip():
        raise SystemExit("needs --by (a person) and --quote (their words)")
    if decision not in ("confirm", "clear"):
        raise SystemExit("decision must be confirm or clear")
    if store.short_agent(by) == agent:
        raise SystemExit(f"{agent} cannot review its own quarantine")
    with store.registry_txn(ops) as reg:
        a = reg["agents"].get(agent)
        if not a or a.get("status") != "quarantined":
            raise SystemExit(f"{agent} is not quarantined")
        if decision == "confirm":
            a.update(status="retired", level="A0", reason=f"retired after review by {by}")
        else:
            a.update(status="probation", level="A1", reason=f"cleared by {by}; on probation")
    store.append(ops, "registry", action=f"quarantine-{decision}", agent=agent, by=by, quote=quote)
    return a
