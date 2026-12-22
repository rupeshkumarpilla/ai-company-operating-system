"""Skills-gap radar: which business requests reach no skill, by department (stdlib only).

Prompts are classified to a department from the words of that department's skill and agent descriptions in
catalog/index.json. Only the department guess and a score are stored, never the prompt text (unless the company
sets capture.prompt_text). A prompt that looked like business work but loaded no skill is an "unrouted" gap.
A request counts as routed when it loaded a skill or was handed to an agent.
"""
import json
import re
from functools import lru_cache

from .store import ROOT, agent_catalog

STOP = set("""about after again against before being below between could doing during every from have having
into itself more most other over same should some such than that their them then there these they this those
through under until very what when where which while with would your yours using user users when used""".split())


# A request counts as routed when it loaded a skill or was handed to a specialist agent.
ROUTING_TOOLS = {"Skill", "Agent", "Task"}


def words(text):
    return {w for w in re.findall(r"[a-z]{5,}", text.lower()) if w not in STOP}


@lru_cache(maxsize=1)
def vocab():
    idx = json.loads((ROOT / "catalog" / "index.json").read_text(encoding="utf-8"))
    by_dept = {}
    for name, line in idx.get("skills", {}).items():  # "department: description"
        dept, _, desc = line.partition(":")
        if dept.strip() != "shared":
            by_dept.setdefault(dept.strip(), set()).update(words(desc + " " + name.replace("-", " ")))
    for name, a in agent_catalog().items():  # agent lines in the index carry no department
        by_dept.setdefault(a["department"], set()).update(words(a["description"] + " " + name.replace("-", " ")))
    # words that appear in most departments say nothing about the department
    counts = {}
    for ws in by_dept.values():
        for w in ws:
            counts[w] = counts.get(w, 0) + 1
    common = {w for w, n in counts.items() if n > max(3, len(by_dept) // 2)}
    return {d: ws - common for d, ws in by_dept.items()}


def classify(prompt):
    """(department or None, score). Words found in fewer departments count more (1 / departments with it).

    A heuristic for the radar, not a router: needs a score of at least 1.0 (e.g. two words that belong to
    at most two departments each).
    """
    ws = words(prompt or "")
    v = vocab()
    df = {}
    for vs in v.values():
        for w in ws & vs:
            df[w] = df.get(w, 0) + 1
    best, score = None, 0.0
    for dept, vs in v.items():
        s = sum(1 / df[w] for w in ws & vs)
        if s > score:
            best, score = dept, s
    return (best, round(score, 2)) if score >= 1.0 else (None, round(score, 2))


def radar(evts):
    """Per department: business prompts seen, how many loaded no skill, and the rate."""
    prompts = {e["prompt_id"]: e for e in evts if e["type"] == "prompt" and e.get("department") and e.get("prompt_id")}
    routed = {e["prompt_id"] for e in evts if e["type"] == "tool" and e.get("tool") in ROUTING_TOOLS and e.get("prompt_id")}
    out = {}
    for pid, e in prompts.items():
        d = out.setdefault(e["department"], {"prompts": 0, "unrouted": 0})
        d["prompts"] += 1
        if pid not in routed:
            d["unrouted"] += 1
    for d in out.values():
        d["unrouted_rate"] = round(d["unrouted"] / d["prompts"], 2) if d["prompts"] else 0.0
    return dict(sorted(out.items(), key=lambda kv: -kv[1]["unrouted"]))
