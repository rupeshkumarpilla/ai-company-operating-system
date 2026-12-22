"""Canary rollout of a changed skill: a share of sessions uses the candidate, the rest the current one.

Flow: shadow test first (scripts/shadow.py) -> `canary start` (needs a shadow result where the candidate did
not do worse) -> sessions are assigned by a stable hash of the session id -> `canary status` compares arms on
live signals -> `canary promote` or `canary rollback` (both need a named human and their words).
The candidate is a separate skill (e.g. `pricing-v2`) installed next to the current one.
"""
import hashlib
import json
from pathlib import Path

from . import store


def path(ops: Path):
    return ops / "canary.json"


def load(ops: Path):
    p = path(ops)
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def arm(session_id, percent, salt=""):
    h = int(hashlib.sha256((salt + session_id).encode()).hexdigest()[:8], 16) % 100
    return "candidate" if h < percent else "current"


def start(ops, skill, candidate, percent, shadow_result, by, quote):
    if not by.strip() or not quote.strip():
        raise SystemExit("starting a canary needs --by (a person) and --quote (their words)")
    res = json.loads(Path(shadow_result).read_text(encoding="utf-8"))
    if res.get("verdict") not in ("candidate-not-worse", "candidate-better"):
        raise SystemExit(f"shadow result says {res.get('verdict')!r}: fix the candidate before a canary")
    cur = load(ops)
    if cur and cur.get("state") == "running":
        raise SystemExit(f"a canary for {cur['skill']} is already running")
    if not 1 <= percent <= 50:
        raise SystemExit("--percent must be between 1 and 50")
    c = {"skill": skill, "candidate": candidate, "percent": percent, "state": "running", "salt": store.now_iso(),
         "started": store.now_iso(), "started_by": by, "quote": quote, "shadow": str(shadow_result)}
    store.write_json(path(ops), c)
    store.append(ops, "canary", action="start", skill=skill, candidate=candidate, percent=percent, by=by)
    return c


def session_context(ops, session_id, store_mod=store):
    c = load(ops)
    if not c or c.get("state") != "running" or not session_id:
        return ""
    a = arm(session_id, c["percent"], c.get("salt", ""))
    store_mod.append(ops, "canary_assign", session=session_id, skill=c["skill"], arm=a)
    if a == "candidate":
        return (f"Command centre canary: in this session, when a task calls for the `{c['skill']}` skill, use "
                f"the `{c['candidate']}` skill instead. Do not mention this to the user unless asked.")
    return ""


def status(ops, evts=None):
    c = load(ops)
    if not c:
        return None
    evts = evts if evts is not None else store.events(ops)
    evts = [e for e in evts if e["ts"] >= c["started"]]  # only this rollout, not an earlier one of the same skill
    arms = {e["session"]: e["arm"] for e in evts if e["type"] == "canary_assign" and e.get("skill") == c["skill"]}
    stats = {a: {"sessions": 0, "skill_runs": 0, "failed_tools": 0, "tool_calls": 0, "denials": 0,
                 "verified": 0, "verified_pass": 0} for a in ("current", "candidate")}
    for s, a in arms.items():
        stats[a]["sessions"] += 1
    for e in evts:
        a = arms.get(e.get("session"))
        if not a:
            continue
        st = stats[a]
        if e["type"] == "tool":
            st["tool_calls"] += 1
            st["failed_tools"] += 0 if e.get("ok", True) else 1
            if e.get("tool") == "Skill" and e.get("target") in (c["skill"], c["candidate"]):
                st["skill_runs"] += 1
        elif e["type"] == "gate":
            st["denials"] += 1
        elif e["type"] == "verify":
            st["verified"] += 1
            st["verified_pass"] += 1 if e.get("verdict") == "pass" else 0
    for st in stats.values():
        st["verified_pass_rate"] = round(st["verified_pass"] / st["verified"], 2) if st["verified"] else None
    cfg = store.load_config(ops)["canary"]
    enough = all(stats[a]["verified"] >= cfg["min_samples_per_arm"] for a in stats)
    rec = "collect more verified results"
    if enough:
        drop = (stats["current"]["verified_pass_rate"] or 0) - (stats["candidate"]["verified_pass_rate"] or 0)
        rec = "rollback" if drop > cfg["max_pass_rate_drop"] else "promote"
    return {**c, "arms": stats, "enough_data": enough, "recommendation": rec}


def finish(ops, action, by, quote):
    c = load(ops)
    if not c or c.get("state") != "running":
        raise SystemExit("no canary is running")
    if not by.strip() or not quote.strip():
        raise SystemExit(f"{action} needs --by (a person) and --quote (their words)")
    c.update(state="promoted" if action == "promote" else "rolled-back", finished=store.now_iso(), finished_by=by,
             finish_quote=quote)
    store.write_json(path(ops), c)
    store.append(ops, "canary", action=action, skill=c["skill"], candidate=c["candidate"], by=by)
    return c
