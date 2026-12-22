"""Token usage from Claude Code transcripts, and budget totals from the event log (stdlib only)."""
import json
from datetime import datetime, timezone
from pathlib import Path


def transcript_usage(path):
    """Sum usage per model over a transcript, counting each message id once. Missing file -> {}."""
    p = Path(path) if path else None
    if not p or not p.is_file():
        return {}
    last = {}  # message id -> (model, usage); the last record of a message has its final token counts
    for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines()):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if not isinstance(d, dict) or d.get("type") != "assistant":
            continue
        m = d.get("message") or {}
        if m.get("usage"):
            last[m.get("id") or f"line-{n}"] = (m.get("model"), m["usage"])
    by_model = {}
    for model, u in last.values():
        t = by_model.setdefault(model or "unknown", {"input": 0, "output": 0, "cache_write": 0, "cache_read": 0})
        t["input"] += u.get("input_tokens") or 0
        t["output"] += u.get("output_tokens") or 0
        t["cache_write"] += u.get("cache_creation_input_tokens") or 0
        t["cache_read"] += u.get("cache_read_input_tokens") or 0
    return by_model


def weighted(tokens, cfg):
    """Budget tokens: input + output + cache writes + cache reads x cache_read_weight."""
    w = cfg["budgets"].get("cache_read_weight", 0.1)
    return int(tokens.get("input", 0) + tokens.get("output", 0) + tokens.get("cache_write", 0)
               + tokens.get("cache_read", 0) * w)


def est_cost(by_model, cfg):
    """Estimated cost from price_per_mtok {model: {input, output, cache_write, cache_read}}; None if unpriced."""
    prices = cfg.get("price_per_mtok") or {}
    total, priced = 0.0, False
    for model, t in by_model.items():
        p = next((v for k, v in prices.items() if k in model), None)
        if not p:
            continue
        priced = True
        total += sum(t.get(k, 0) * p.get(k, 0) for k in ("input", "output", "cache_write", "cache_read")) / 1e6
    return round(total, 4) if priced else None


def today_prefix():
    return datetime.now(timezone.utc).date().isoformat()


def add_spend(ops, agent, department, session, n):
    """Keep today's budget totals in ops/spend.json so the gate does not rescan the event log."""
    from . import store
    path = Path(ops) / "spend.json"
    with store.locked(Path(ops)):
        day = today_prefix()
        try:
            sp = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            sp = {}
        if sp.get("date") != day:
            sp = {"date": day, "agent": {}, "department": {}, "session": sp.get("session", {})}
        for key, name in (("agent", agent), ("department", department), ("session", session)):
            if name:
                sp[key][name] = sp[key].get(name, 0) + n
        if len(sp["session"]) > 500:  # session totals span days; keep the latest 500 sessions
            sp["session"] = dict(list(sp["session"].items())[-500:])
        store.write_json(path, sp)


def spent_cached(ops, agent, department, session):
    """Today's totals from spend.json, or None when there is no cache for today."""
    try:
        sp = json.loads((Path(ops) / "spend.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if sp.get("date") != today_prefix():
        return {"agent": 0, "department": 0, "session": sp.get("session", {}).get(session, 0)}
    return {"agent": sp["agent"].get(agent, 0), "department": sp["department"].get(department, 0),
            "session": sp.get("session", {}).get(session, 0)}


def spent_today(evts, agent, department, session, cfg):
    """Budget tokens used today by the agent, its department and the session (from 'usage' events)."""
    day = today_prefix()
    out = {"agent": 0, "department": 0, "session": 0}
    for e in evts:
        if e.get("type") != "usage":
            continue
        n = e.get("budget_tokens", 0)
        if e["ts"].startswith(day):
            if e.get("agent") == agent:
                out["agent"] += n
            if department and e.get("department") == department:
                out["department"] += n
        if session and e.get("session") == session:
            out["session"] += n
    return out
