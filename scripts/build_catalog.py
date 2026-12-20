#!/usr/bin/env python3
"""Regenerate catalog/{skills,agents,licences,integrations,routing}.json from the repository (stdlib only).

Usage: build_catalog.py [--check]   (--check exits 1 if the committed catalog is stale)
Hand-maintained catalog files: repositories.json, external-skills.json, import-manifest.json, roles.json.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CAT = ROOT / "catalog"


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}
    fm, key = {}, None
    for line in m.group(1).splitlines():
        kv = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if kv:
            key = kv.group(1)
            val = kv.group(2).strip()
            if val in (">-", ">", "|", "|-"):
                val = ""
            fm[key] = val.strip('"').strip("'")
        elif key and line.startswith("  ") and fm.get(key, None) is not None and not re.match(r"^\s+[A-Za-z0-9_-]+:", line):
            fm[key] = (fm[key] + " " + line.strip()).strip()
    return fm


def provenance(folder: Path):
    p = folder / "PROVENANCE.md"
    if not p.exists():
        return None
    t = p.read_text()
    get = lambda f: (re.search(rf"\| {f} \| `?([^`|]+?)`? \|", t) or [None, None])[1]
    return {"repo": get("Upstream repository"), "path": get("Upstream path"), "commit": get("Pinned commit"),
            "licence": get("Licence"), "copyright": get("Copyright")}


def build():
    skills = []
    for sk in sorted((ROOT / "skills").glob("*/*/SKILL.md")):
        fm = frontmatter(sk.read_text())
        prov = provenance(sk.parent)
        skills.append({
            "name": fm.get("name"), "department": sk.parent.parent.name,
            "path": str(sk.parent.relative_to(ROOT)),
            "description": (fm.get("description") or "")[:300],
            "origin": "third-party" if prov else "original",
            "licence": prov["licence"] if prov else "MIT (this repository)",
            "upstream": prov,
            "has_scripts": (sk.parent / "scripts").is_dir(),
        })
    agents = []
    for ag in sorted((ROOT / "agents").glob("*/*.md")):
        if ag.name.startswith(("THIRD", "README")):
            continue
        t = ag.read_text()
        fm = frontmatter(t)
        third = "Third-party agent:" in t
        agents.append({"name": fm.get("name"), "department": ag.parent.name, "path": str(ag.relative_to(ROOT)),
                       "description": (fm.get("description") or "")[:300], "tools": fm.get("tools"),
                       "origin": "third-party" if third else "original",
                       "licence": "MIT (VoltAgent/awesome-claude-code-subagents)" if third else "MIT (this repository)"})
    licences = {}
    for s in skills:
        licences.setdefault(s["licence"], []).append(s["name"])
    integrations = [json.loads(p.read_text()) for p in sorted((ROOT / "integrations").glob("*/integration.json"))]
    integ_summary = [{"id": i["id"], "name": i["name"], "status": i["status"], "risk": i["risk"],
                      "paid_requirements": i["paid_requirements"]} for i in integrations]
    routing = []
    for wf in sorted((ROOT / "workflows").glob("*/*.workflow.json")):
        w = json.loads(wf.read_text())
        routing.append({"workflow": w["id"], "category": w["category"], "triggers": w.get("triggers", []),
                        "departments_agents": w["agents"], "path": str(wf.relative_to(ROOT))})
    def short(desc, n=110):
        first = re.split(r"(?<=[.!?])\s", desc.strip(), maxsplit=1)[0]
        return first if len(first) <= n else first[:n - 1].rsplit(" ", 1)[0] + "…"
    return {
        "index.json": {"$comment": "Compact discovery index (read this first; skills.json/agents.json for full descriptions).",
                       "skills": {s["name"]: f"{s['department']}: {short(s['description'])}" for s in skills},
                       "agents": {a["name"]: short(a["description"]) for a in agents}},
        "skills.json": {"count": len(skills), "skills": skills},
        "agents.json": {"count": len(agents), "agents": agents},
        "licences.json": {"$comment": "Licence of every vendored or original skill. External (non-vendored) skills: external-skills.json.",
                          "by_licence": {k: sorted(v) for k, v in sorted(licences.items())}},
        "integrations.json": {"count": len(integ_summary), "integrations": integ_summary},
        "routing.json": {"$comment": "Objective → workflow routing used by scripts/orchestrate.py and the company-orchestrator skill.",
                         "routes": routing},
    }


def main(argv):
    out = build()
    stale = []
    for name, data in out.items():
        text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        path = CAT / name
        if "--check" in argv:
            if not path.exists() or path.read_text() != text:
                stale.append(name)
        else:
            path.write_text(text)
    if "--check" in argv:
        if stale:
            print("stale catalog files:", ", ".join(stale), "— run python3 scripts/build_catalog.py")
            return 1
        print("catalog up to date")
        return 0
    print("catalog written:", ", ".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
