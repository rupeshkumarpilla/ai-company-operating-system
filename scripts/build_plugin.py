#!/usr/bin/env python3
"""Generate the Claude Code plugin manifests from the repository layout (stdlib only).

Writes .claude-plugin/plugin.json and .claude-plugin/marketplace.json. Skills stay in department folders
(skills/<department>/<skill>/SKILL.md), so the manifest lists each department folder under "skills" (this adds
to the default scan). Agents are listed file by file: a directory under "agents" is not accepted, and the
default recursive scan would prefix names with the department (company-os:sales:sales-strategist).

Usage: build_plugin.py [--check]     --check exits 1 if the committed manifests are stale (CI).
       build_plugin.py --profile companies/<slug>/company.json --out DIR [--force]

--profile builds a trimmed, self-contained plugin outside the repository: only the departments and
skills the company's os_profile selects (same rules as install.py --profile), the agents of those
departments, and the workflows whose skills and agents are all present. Company data, evals and tests
are left out. Load it with `claude --plugin-dir DIR`, or install it from DIR (it holds a local marketplace).
"""
import json
import shutil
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


# Copied whole into a profile plugin (everything else is left out).
PROFILE_DIRS = ("scripts", "hooks", "commands", "runtime", "docs", "catalog", "integrations", "templates")


def profile_selection(profile: Path):
    """(skill dirs, agent files) chosen by a company's os_profile, as install.py --profile picks them."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import install
    prof = json.loads(profile.read_text(encoding="utf-8")).get("os_profile") or {}
    depts = install.departments(",".join(prof["departments"]) if prof.get("departments") else "all")
    exclude = set(prof.get("exclude_skills", []))
    unknown = exclude - {p.parent.name for p in (ROOT / "skills").glob("*/*/SKILL.md")}
    if unknown:
        raise SystemExit(f"exclude_skills not found: {sorted(unknown)}")
    skills = [sk.parent for d in depts for sk in sorted((ROOT / "skills" / d).glob("*/SKILL.md"))
              if sk.parent.name not in exclude]
    agents = [ag for d in depts for ag in sorted((ROOT / "agents" / d).glob("*.md"))
              if not ag.name.startswith(("THIRD", "README"))]
    return skills, agents


def build_profile(profile: Path, out: Path, force=False):
    out = out.expanduser().resolve()
    if out == ROOT or ROOT in out.parents:
        raise SystemExit("--out must be outside the repository")
    if out.exists() and any(out.iterdir()):
        if not force:
            raise SystemExit(f"{out} is not empty; pass --force to replace it")
        if not (out / ".claude-plugin" / "plugin.json").is_file():
            raise SystemExit(f"{out} does not look like a profile plugin; refusing to replace it")
        shutil.rmtree(out)
    skills, agents = profile_selection(profile)
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")
    for d in PROFILE_DIRS:
        if (ROOT / d).is_dir():
            shutil.copytree(ROOT / d, out / d, ignore=ignore)
    for sk in skills:
        shutil.copytree(sk, out / sk.relative_to(ROOT), ignore=ignore)
    for ag in agents:
        (out / ag.relative_to(ROOT)).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ag, out / ag.relative_to(ROOT))
    skill_names = {sk.name for sk in skills}
    agent_names = {ag.stem for ag in agents}
    kept_wf, dropped = 0, {}
    for wf in sorted((ROOT / "workflows").glob("*/*.workflow.json")):
        w = json.loads(wf.read_text(encoding="utf-8"))
        missing = sorted({k for s in w["steps"] for k in s["skills"]} - skill_names) + \
            sorted({s["agent"] for s in w["steps"]} - agent_names)
        if missing:
            dropped[w["id"]] = missing
            continue
        (out / wf.relative_to(ROOT)).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(wf, out / wf.relative_to(ROOT))
        kept_wf += 1
    for doc in (ROOT / "workflows").glob("*.md"):
        shutil.copy2(doc, out / "workflows" / doc.name)
    for f in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        shutil.copy2(ROOT / f, out / f)
    slug = profile.resolve().parent.name
    manifest = plugin_manifest()
    manifest["description"] = f"{DESCRIPTION} Profile build for {slug}: {len(skills)} skills, {len(agents)} agents."
    manifest["skills"] = sorted({f"./{sk.parent.relative_to(ROOT)}/" for sk in skills})
    manifest["agents"] = sorted(f"./{ag.relative_to(ROOT)}" for ag in agents)
    market = marketplace_manifest()
    market["name"] = f"{NAME}-{slug}"
    market["metadata"]["description"] = f"Local AI Company OS profile build for {slug}."
    market["plugins"][0]["description"] = manifest["description"]
    (out / ".claude-plugin").mkdir(parents=True, exist_ok=True)
    (out / ".claude-plugin/plugin.json").write_text(render(manifest))
    (out / ".claude-plugin/marketplace.json").write_text(render(market))
    print(f"profile plugin for {slug}: {len(skills)} skills, {len(agents)} agents, {kept_wf} workflows -> {out}")
    for wid, missing in dropped.items():
        print(f"  workflow left out: {wid} (needs {', '.join(missing)})")
    print(f"load: claude --plugin-dir {out}")
    print(f"install: claude plugin marketplace add {out} && claude plugin install {NAME}@{market['name']}")
    return out


def render(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--profile", type=Path, help="company.json whose os_profile selects what to include")
    ap.add_argument("--out", type=Path, help="output folder for the --profile build (outside the repository)")
    ap.add_argument("--force", action="store_true", help="replace an existing --out profile build")
    args = ap.parse_args(argv)
    if args.profile or args.out:
        if not (args.profile and args.out):
            ap.error("--profile and --out go together")
        build_profile(args.profile, args.out, args.force)
        return 0
    check = args.check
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
