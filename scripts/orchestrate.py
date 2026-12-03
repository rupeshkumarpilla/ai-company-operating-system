#!/usr/bin/env python3
"""Resolve a business objective into an executable, verified plan (stdlib only).

This is the deterministic half of the orchestrator: it selects a workflow, checks that
every referenced agent and skill exists in this repository, orders steps into
dependency "waves" (steps in the same wave may run in parallel) and lists approval
gates. The reasoning half (research, drafting, review) is done by Claude Code following
skills/executive/company-orchestrator/SKILL.md.

Usage:
  orchestrate.py plan "<objective>" [--workflow ID] [--company companies/x/company.json] [--json]
  orchestrate.py list
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_workflows():
    return {json.loads(p.read_text())["id"]: json.loads(p.read_text())
            for p in sorted((ROOT / "workflows").glob("*/*.workflow.json"))}


def skill_names():
    return {p.parent.name for p in (ROOT / "skills").glob("*/*/SKILL.md")}


def agent_names():
    names = set()
    for p in (ROOT / "agents").glob("*/*.md"):
        m = re.search(r"^name:\s*(\S+)", p.read_text(), re.M)
        if m:
            names.add(m.group(1))
    return names


def match(objective, workflows):
    words = set(re.findall(r"[a-z]+", objective.lower()))
    best, best_score = None, 0
    for wf in workflows.values():
        score = 0
        for t in wf.get("triggers", []):
            tw = set(re.findall(r"[a-z]+", t.lower()))
            if t.lower() in objective.lower():
                score += 10
            score += len(words & tw)
        if score > best_score:
            best, best_score = wf, score
    return best, best_score


def waves(steps):
    done, order, remaining = set(), [], {s["id"]: s for s in steps}
    while remaining:
        ready = [sid for sid, s in remaining.items() if set(s["depends_on"]) <= done]
        if not ready:
            raise ValueError(f"dependency cycle or unknown dependency among: {sorted(remaining)}")
        order.append(sorted(ready))
        done.update(ready)
        for sid in ready:
            del remaining[sid]
    return order


def build_plan(objective, workflow_id=None, company=None):
    wfs = load_workflows()
    if workflow_id:
        wf, score = wfs[workflow_id], None
    else:
        wf, score = match(objective, wfs)
        if wf is None:
            return {"objective": objective, "workflow": None,
                    "message": "No workflow matched; compose one with the company-orchestrator skill."}
    skills, agents = skill_names(), agent_names()
    missing_skills = sorted({k for s in wf["steps"] for k in s["skills"]} - skills)
    missing_agents = sorted({s["agent"] for s in wf["steps"]} - agents)
    gated = {g["before_step"] for g in wf["approval_gates"]}
    ungated = [s["id"] for s in wf["steps"] if s["action"] == "external_action" and s["id"] not in gated]
    plan = {
        "objective": objective,
        "workflow": wf["id"],
        "match_score": score,
        "company": None,
        "waves": waves(wf["steps"]),
        "steps": {s["id"]: {"agent": s["agent"], "skills": s["skills"], "action": s["action"],
                            "requires_approval": s["id"] in gated} for s in wf["steps"]},
        "approval_gates": wf["approval_gates"],
        "missing_skills": missing_skills,
        "missing_agents": missing_agents,
        "ungated_external_actions": ungated,
        "valid": not (missing_skills or missing_agents or ungated),
    }
    if company:
        c = json.loads(Path(company).read_text())
        plan["company"] = c.get("company", {}).get("name")
        avail = set(c.get("integrations", {}).get("available", []))
        plan["integrations_available"] = sorted(avail)
    return plan


def main(argv):
    if not argv or argv[0] not in {"plan", "list"}:
        print(__doc__)
        return 2
    if argv[0] == "list":
        for wid, wf in load_workflows().items():
            print(f"{wid:<34} {wf['category']:<22} {wf['name']}")
        return 0
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else None
    plan = build_plan(argv[1], opt("--workflow"), opt("--company"))
    if "--json" in argv:
        print(json.dumps(plan, indent=2))
    else:
        if not plan.get("workflow"):
            print(plan["message"])
            return 1
        print(f"Objective: {plan['objective']}\nWorkflow:  {plan['workflow']}  valid={plan['valid']}")
        for i, w in enumerate(plan["waves"], 1):
            for sid in w:
                s = plan["steps"][sid]
                gate = "  [HUMAN APPROVAL REQUIRED]" if s["requires_approval"] else ""
                print(f"  wave {i}: {sid:<16} {s['agent']:<30} {s['action']}{gate}")
    return 0 if plan.get("valid") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
