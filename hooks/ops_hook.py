#!/usr/bin/env python3
"""Command centre hook for the company-os plugin (stdlib only, no network).

Off unless the project enables the command centre (COMPANY_OS_OPS, or COMPANY_OS_COMPANY with a
companies/<slug>/ops folder). Then, per Claude Code hook event:
  PreToolUse        policy gate: kill switch, authority level, daily token budget -> allow or deny
  PostToolUse       records the tool call (tool name and a short target only; never contents or full commands)
  SubagentStart/Stop records agent start and stop; Stop adds token usage from the agent's transcript
  Stop              records the main session's token usage (delta since the last Stop) and unrouted prompts
  UserPromptSubmit  records the prompt's likely department (not its text) for the skills-gap radar
  SessionStart      assigns the session to a canary arm, if a canary rollout is running
Errors never block a session: the gate fails open and the error goes to stderr.
"""
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(os.environ.get("CLAUDE_PLUGIN_ROOT") or Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(ROOT / "scripts"))


def target_of(tool, ti):
    ti = ti if isinstance(ti, dict) else {}
    if tool in ("Read", "Write", "Edit", "MultiEdit", "NotebookEdit", "NotebookRead"):
        p = ti.get("file_path") or ti.get("notebook_path") or ""
        return Path(p).name or None
    if tool == "Skill":
        return ti.get("skill") or ti.get("name")
    if tool in ("Agent", "Task"):
        return ti.get("subagent_type")
    if tool == "Bash":
        # first word that is a program name: skip VAR=value prefixes (they can hold secrets) and sudo/env
        for tok in (ti.get("command") or "").strip().split():
            if "=" in tok or tok in ("sudo", "env", "nohup", "time"):
                continue
            return Path(tok).name[:40] if tok.replace("/", "").replace(".", "").replace("-", "").replace("_", "").isalnum() else None
        return None
    if tool == "WebFetch":
        return urlparse(ti.get("url") or "").hostname or None  # hostname drops user:password@
    return None


def failed(resp):
    if isinstance(resp, dict):
        return bool(resp.get("is_error") or resp.get("error") or resp.get("interrupted"))
    return False


def main():
    try:
        d = json.load(sys.stdin)
    except ValueError:
        return 0
    from opsc import store
    ops = store.ops_dir(cwd=d.get("cwd"))
    if ops is None or not (ops.is_dir() or os.environ.get("COMPANY_OS_OPS")):
        return 0
    from opsc import policy, usage
    ev = d.get("hook_event_name")
    agent = store.short_agent(d.get("agent_type"))
    common = {"session": d.get("session_id"), "agent": agent, "agent_id": d.get("agent_id"),
              "prompt_id": d.get("prompt_id"), "model": d.get("model")}
    cfg = store.load_config(ops)

    if ev == "PreToolUse":
        tool = d.get("tool_name", "")
        reg = store.registry(ops, cfg)
        dept = reg["agents"].get(agent, {}).get("department")
        spent = usage.spent_cached(ops, agent, dept, d.get("session_id"))
        if spent is None:  # no cache yet: count from the log once
            spent = usage.spent_today(store.events(ops, types={"usage"}), agent, dept, d.get("session_id"), cfg)
        allow, reason = policy.decide(agent, tool, reg, cfg, spent, d.get("tool_input"), ops)
        if not allow:
            # deny first: a damaged log must never turn a denial into an allow
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                     "permissionDecisionReason": f"Command centre: {reason}"}}))
            sys.stdout.flush()
            try:
                store.append(ops, "gate", **common, tool=tool, target=target_of(tool, d.get("tool_input")),
                             decision="deny", reason=reason, department=dept)
            except Exception as e:
                print(f"company-os ops hook: denial not logged: {e!r}", file=sys.stderr)
        return 0

    if ev == "PostToolUse":
        tool = d.get("tool_name", "")
        store.append(ops, "tool", **common, tool=tool, target=target_of(tool, d.get("tool_input")),
                     ok=not failed(d.get("tool_response")), duration_ms=d.get("duration_ms"))
        return 0

    if ev == "SubagentStart":
        store.append(ops, "agent_start", **common)
        return 0

    if ev == "SubagentStop":
        by_model = usage.transcript_usage(d.get("agent_transcript_path"))
        record_usage(ops, cfg, common, by_model, store)
        store.append(ops, "agent_stop", **common)
        return 0

    if ev == "Stop":
        by_model = usage.transcript_usage(d.get("transcript_path"))
        prev = {}
        for e in store.events(ops, types={"usage"}):
            if e.get("session") == d.get("session_id") and e.get("agent") == "main":
                prev = e.get("cumulative", {})
        delta = {}
        for m, t in by_model.items():
            p = prev.get(m, {})
            dm = {k: max(0, v - p.get(k, 0)) for k, v in t.items()}
            if any(dm.values()):
                delta[m] = dm
        if delta:
            record_usage(ops, cfg, common, delta, store, cumulative=by_model)
        pid = d.get("prompt_id")
        if not pid:
            return 0
        evts = store.events(ops, types={"prompt", "tool"})
        p = next((e for e in evts if e["type"] == "prompt" and e.get("prompt_id") == pid and e.get("department")),
                 None)
        from opsc import gaps
        if p and not any(e["type"] == "tool" and e.get("tool") in gaps.ROUTING_TOOLS and e.get("prompt_id") == pid
                         for e in evts):
            store.append(ops, "unrouted", **common, department=p["department"])
        return 0

    if ev == "UserPromptSubmit":
        from opsc import gaps
        prompt = d.get("prompt") or ""
        if prompt.lstrip().startswith("<"):  # system notifications, not a person's request
            return 0
        dept, score = gaps.classify(prompt)
        extra = {"text": prompt[:500]} if cfg.get("capture", {}).get("prompt_text") else {}
        store.append(ops, "prompt", **common, department=dept, score=score, chars=len(prompt), **extra)
        return 0

    if ev == "SessionStart":
        from opsc import canary
        ctx = canary.session_context(ops, d.get("session_id") or "", store)
        if ctx:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}))
        return 0
    return 0


def record_usage(ops, cfg, common, by_model, store, cumulative=None):
    from opsc import usage
    if not by_model:
        return
    reg = store.registry(ops, cfg)
    total = {k: sum(t.get(k, 0) for t in by_model.values()) for k in ("input", "output", "cache_write", "cache_read")}
    dept = reg["agents"].get(common["agent"], {}).get("department")
    n = usage.weighted(total, cfg)
    store.append(ops, "usage", **common, department=dept, tokens=total, by_model=by_model, budget_tokens=n,
                 est_cost_usd=usage.est_cost(by_model, cfg), cumulative=cumulative)
    usage.add_spend(ops, common["agent"], dept, common.get("session"), n)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # never block a session
        print(f"company-os ops hook: {e!r}", file=sys.stderr)
        sys.exit(0)
