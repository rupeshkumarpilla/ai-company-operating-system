"""Policy gate: may this agent use this tool now? (stdlib only, pure functions).

Checks, in order: kill switch (paused / quarantined), control surface (subagents may not touch the ops folder or
run the command centre / approval commands), authority level for the tool, daily token budget for the agent and
its department. The human's own session ("main") is never limited by authority level; the kill switch for "all"
and the session budget still apply to it.
"""
import re
from fnmatch import fnmatch
from pathlib import Path

from .store import LEVELS


def level_index(level, unknown=0):
    return LEVELS.index(level) if level in LEVELS else unknown


def tool_level(tool, cfg):
    levels = cfg["tool_levels"]
    if tool in levels:
        return levels[tool] if levels[tool] in LEVELS else "A4"  # a typo must not open the tool to everyone
    for pat, lvl in levels.items():
        if pat.startswith("_"):
            continue
        if any(ch in pat for ch in "*?[") and fnmatch(tool, pat):
            return lvl if lvl in LEVELS else "A4"
    return "A4"


def default_level(agent, cfg):
    """Highest level among the agent's declared tools, capped at max_default_level."""
    tools = agent.get("tools") or ""
    tools = tools if isinstance(tools, list) else [t.strip() for t in tools.split(",") if t.strip()]
    top = max((level_index(tool_level(t, cfg)) for t in tools), default=level_index(cfg["new_agent_level"]))
    return LEVELS[min(top, level_index(cfg["max_default_level"]))]


CONTROL_FILES = re.compile(r"(command_centre\.py|registry\.json|events\.jsonl|spend\.json|canary\.json|"
                           r"ops-defaults\.json|anchors\.log|\.company-os|companies/[^/\s]+/ops\b|run_ledger\.py\S*\s+approve)")
VERIFY_CMD = re.compile(r"run_ledger\.py\S*\s+verify\b")
VERIFIER_ARG = re.compile(r"--verifier[=\s]+['\"]?([^\s'\"]+)")


def verify_as_other(agent, tool, tool_input):
    """A subagent may run `run_ledger.py verify` only under its own name (so it can never vouch as another)."""
    if tool != "Bash":
        return False
    cmd = (tool_input or {}).get("command") or ""
    if not VERIFY_CMD.search(cmd):
        return False
    names = VERIFIER_ARG.findall(cmd)
    return not names or any(n.split(":")[-1].strip().lower() != agent for n in names)


def touches_control(tool, tool_input, ops=None):
    """True when a call would read-write the command centre's own state or run its control commands."""
    ti = tool_input if isinstance(tool_input, dict) else {}
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        p = ti.get("file_path") or ti.get("notebook_path") or ""
        if ops:
            try:
                if Path(ops).resolve() in Path(p).resolve().parents:
                    return True
            except (OSError, ValueError):
                return True
        return bool(CONTROL_FILES.search(p))
    if tool == "Bash":
        cmd = ti.get("command") or ""
        return bool(CONTROL_FILES.search(cmd) or (ops and str(Path(ops).resolve()) in cmd))
    return False


def decide(agent, tool, reg, cfg, spent=None, tool_input=None, ops=None):
    """Return (allow: bool, reason: str). `spent` = {"agent": tokens, "department": tokens, "session": tokens}."""
    spent = spent or {}
    agents = reg.get("agents", {})
    if agents.get("*", {}).get("status") == "paused":
        return False, f"kill switch: all agents paused ({agents['*'].get('reason', 'no reason given')})"
    rec = agents.get(agent)
    b = cfg["budgets"]
    if b.get("session_tokens") and spent.get("session", 0) >= b["session_tokens"]:
        return False, f"session token budget used up ({spent['session']:,} of {b['session_tokens']:,})"
    if agent == "main":
        return True, "main session"
    if rec is None:
        rec = {"status": "active", "level": cfg["new_agent_level"], "department": None}
    if rec.get("status") in ("paused", "quarantined", "retired"):
        return False, f"{agent} is {rec['status']}: {rec.get('reason', 'no reason given')}"
    if touches_control(tool, tool_input, ops):
        return False, "agents may not change the command centre or record approvals; a person does"
    if verify_as_other(agent, tool, tool_input):
        return False, f"{agent} may verify only under its own name (--verifier {agent})"
    dept = rec.get("department")
    if dept and agents.get(f"dept:{dept}", {}).get("status") in ("paused", "quarantined"):
        return False, f"department {dept} is paused: {agents[f'dept:{dept}'].get('reason', '')}"
    need = tool_level(tool, cfg)
    if level_index(rec.get("level", "A0")) < level_index(need, unknown=len(LEVELS)):
        return False, f"{agent} has authority {rec.get('level')}; {tool} needs {need}"
    if b.get("agent_tokens_per_day") and spent.get("agent", 0) >= b["agent_tokens_per_day"]:
        return False, f"{agent} daily token budget used up ({spent['agent']:,} of {b['agent_tokens_per_day']:,})"
    if dept and b.get("department_tokens_per_day") and spent.get("department", 0) >= b["department_tokens_per_day"]:
        return False, f"department {dept} daily token budget used up"
    return True, "allowed"
