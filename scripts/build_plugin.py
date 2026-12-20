#!/usr/bin/env python3
"""Generate the Claude Code plugin manifests from the repository layout (stdlib only).

Writes .claude-plugin/plugin.json and .claude-plugin/marketplace.json. Skills stay in department folders
(skills/<department>/<skill>/SKILL.md), so the manifest lists each department folder under "skills" (this adds
to the default scan). Agents are listed file by file: a directory under "agents" is not accepted, and the
default recursive scan would prefix names with the department (company-os:sales:sales-strategist).

Usage: build_plugin.py [--check]     --check exits 1 if the committed manifests are stale (CI).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "company-os"
VERSION = "0.3.0"
DESCRIPTION = ("AI Company Operating System: business skills and senior-specialist agents organised like a "
               "company (sales, finance, operations, marketing, product, design, HR, customer success, BI, "
               "startup, executive), with a company orchestrator, workflows, approval gates and company context.")
REPO = "https://github.com/rupeshkumarpilla/ai-company-operating-system"
AUTHOR = {"name": "rupeshkumarpilla", "url": "https://github.com/rupeshkumarpilla"}


def plugin_manifest():
    skill_dirs = sorted(f"./{d.relative_to(ROOT)}/" for d in (ROOT / "skills").iterdir()
                        if d.is_dir() and any(d.glob("*/SKILL.md")))
    agents = sorted(f"./{p.relative_to(ROOT)}" for p in (ROOT / "agents").glob("*/*.md"))
    return {
        "name": NAME,
        "version": VERSION,
        "description": DESCRIPTION,
        "author": AUTHOR,
        "homepage": REPO,
        "repository": REPO,
        "license": "MIT",
        "keywords": ["business", "operations", "sales", "finance", "marketing", "company", "agents", "workflows"],
        "skills": skill_dirs,
        "agents": agents,
    }


def marketplace_manifest():
    return {
        "name": NAME,
        "owner": AUTHOR,
        "metadata": {"description": "AI Company OS plugin marketplace (single plugin)."},
        "plugins": [{"name": NAME, "source": "./", "description": DESCRIPTION, "version": VERSION,
                     "author": AUTHOR, "repository": REPO, "license": "MIT"}],
    }


def render(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    check = ap.parse_args(argv).check
    out = {ROOT / ".claude-plugin/plugin.json": render(plugin_manifest()),
           ROOT / ".claude-plugin/marketplace.json": render(marketplace_manifest())}
    if check:
        stale = [p.name for p, text in out.items() if not p.exists() or p.read_text() != text]
        if stale:
            print(f"stale plugin manifests: {', '.join(stale)} — run python3 scripts/build_plugin.py")
            return 1
        print("plugin manifests up to date")
        return 0
    for p, text in out.items():
        p.parent.mkdir(exist_ok=True)
        p.write_text(text)
    m = plugin_manifest()
    print(f"plugin manifests written: {len(m['skills'])} skill folders, {len(m['agents'])} agents")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
