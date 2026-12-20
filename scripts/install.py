#!/usr/bin/env python3
"""Install AI Company OS skills and agents into a Claude Code directory (stdlib only).

Claude Code discovers skills at <dir>/skills/<name>/SKILL.md and agents at <dir>/agents/<name>.md,
so department folders are flattened on install.

Usage:
  install.py --target <project>/.claude [--departments marketing,sales|all] [--mode copy|symlink]
             [--force] [--dry-run]

--profile companies/<slug>/company.json applies its os_profile (departments + exclude_skills).
Defaults: departments=all, mode=symlink (updates follow `git pull`).
Also installs the runtime routing guide runtime/CLAUDE.md as <target>/CLAUDE.md (Claude Code reads
.claude/CLAUDE.md as project instructions). An existing CLAUDE.md there is kept unless --force;
skip the guide entirely with --no-runtime-guide.
Also writes <target>/company-os.json ({"home": <repository path>}) so skills can find the repository scripts,
workflows and catalog (skills/*/scripts/os_run.py reads it). Keep the repository where it is, or rerun.
`executive` and `shared` are always included (orchestrator, company context, document skills).
It never edits settings.json, never installs MCP servers and never writes outside --target.
Prefer a project directory over ~/.claude until you have reviewed the content.
"""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALWAYS = {"executive", "shared"}


def departments(arg):
    all_depts = {p.name for p in (ROOT / "skills").iterdir() if p.is_dir()} | \
                {p.name for p in (ROOT / "agents").iterdir() if p.is_dir()}
    if arg == "all":
        return sorted(all_depts)
    chosen = {d.strip() for d in arg.split(",") if d.strip()}
    unknown = chosen - all_depts
    if unknown:
        raise SystemExit(f"unknown departments: {sorted(unknown)}; available: {sorted(all_depts)}")
    return sorted(chosen | ALWAYS)


def place(src: Path, dst: Path, mode, force, dry):
    if dst.exists() or dst.is_symlink():
        same = dst.is_symlink() and Path(os.readlink(dst)) == src
        if same:
            return "unchanged"
        if not force:
            return "skipped-exists"
        if not dry:
            if dst.is_dir() and not dst.is_symlink():
                shutil.rmtree(dst)
            else:
                dst.unlink()
    if dry:
        return "would-install"
    dst.parent.mkdir(parents=True, exist_ok=True)
    if mode == "symlink":
        dst.symlink_to(src, target_is_directory=src.is_dir())
    elif src.is_dir():
        shutil.copytree(src, dst)
    else:
        shutil.copy2(src, dst)
    return "installed"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", required=True, type=Path)
    ap.add_argument("--departments", default="all")
    ap.add_argument("--mode", choices=["copy", "symlink"], default="symlink")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-runtime-guide", action="store_true")
    ap.add_argument("--profile", type=Path, help="company.json whose os_profile selects departments and excludes skills")
    ap.add_argument("--home", type=Path, help="OS home to record in company-os.json (default: this repository)")
    a = ap.parse_args(argv)
    target = a.target.expanduser().resolve()
    results = {}
    exclude = set()
    if a.profile:
        prof = json.loads(a.profile.read_text()).get("os_profile") or {}
        if prof.get("departments"):
            a.departments = ",".join(prof["departments"])
        exclude = set(prof.get("exclude_skills", []))
    for d in departments(a.departments):
        for sk in sorted((ROOT / "skills" / d).glob("*/SKILL.md")) if (ROOT / "skills" / d).is_dir() else []:
            if sk.parent.name in exclude:
                continue
            r = place(sk.parent, target / "skills" / sk.parent.name, a.mode, a.force, a.dry_run)
            results.setdefault(r, []).append(f"skill:{sk.parent.name}")
        for ag in sorted((ROOT / "agents" / d).glob("*.md")) if (ROOT / "agents" / d).is_dir() else []:
            if ag.name.startswith(("THIRD", "README")):
                continue
            r = place(ag, target / "agents" / ag.name, a.mode, a.force, a.dry_run)
            results.setdefault(r, []).append(f"agent:{ag.stem}")
    if not a.no_runtime_guide:
        r = place(ROOT / "runtime" / "CLAUDE.md", target / "CLAUDE.md", a.mode, a.force, a.dry_run)
        results.setdefault(r, []).append("guide:CLAUDE.md")
    home = (a.home or ROOT).expanduser().resolve()
    if not (home / "scripts" / "orchestrate.py").is_file():
        raise SystemExit(f"--home {home} is not an AI Company OS repository")
    marker = target / "company-os.json"
    text = json.dumps({"home": str(home), "mode": a.mode}, indent=1) + "\n"
    current = marker.read_text(encoding="utf-8") if marker.is_file() and not marker.is_symlink() else None
    if current == text:
        r = "unchanged"
    elif (current is not None or marker.is_symlink()) and not a.force:
        r = "skipped-exists"
    elif a.dry_run:
        r = "would-install"
    else:
        target.mkdir(parents=True, exist_ok=True)
        if marker.is_symlink():
            marker.unlink()
        tmp = marker.with_suffix(".json.tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, marker)
        r = "installed"
    results.setdefault(r, []).append("marker:company-os.json")
    for k, v in sorted(results.items()):
        print(f"{k}: {len(v)}")
        if k == "skipped-exists":
            print("  " + ", ".join(v) + "\n  (existing entries kept; re-run with --force to replace)")
    print(f"target: {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
