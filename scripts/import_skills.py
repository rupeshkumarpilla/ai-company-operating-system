#!/usr/bin/env python3
"""Vendor third-party skills/agents listed in catalog/import-manifest.json.

Usage:
    python3 scripts/import_skills.py --clones DIR [--dry-run]

DIR must contain local clones named after the manifest source keys
(e.g. DIR/marketingskills, DIR/claude-skills), checked out at the pinned commit.
The script refuses to run if a clone's HEAD differs from the pinned commit.

For each entry it copies the upstream folder (or agent file), places the
upstream licence next to it, and writes PROVENANCE.md. It never fetches from
the network and never executes upstream code.
"""
import argparse
import json
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "catalog" / "import-manifest.json"
SKIP = {".git", "__pycache__", "node_modules", ".DS_Store"}


def head(clone: Path) -> str:
    return subprocess.run(["git", "-C", str(clone), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()


def provenance(src: dict, key: str, path: str, kind: str) -> str:
    return (
        f"# Provenance\n\n"
        f"This {kind} is **third-party work**, vendored unmodified except for this file and the licence copy.\n\n"
        f"| Field | Value |\n|---|---|\n"
        f"| Upstream repository | {src['repo']} |\n"
        f"| Upstream path | `{path}` |\n"
        f"| Pinned commit | `{src['commit']}` |\n"
        f"| Licence | {src['licence']} |\n"
        f"| Copyright | {src['copyright']} |\n"
        f"| Source key | `{key}` |\n"
        f"| Imported | {date.today().isoformat()} |\n\n"
        f"Do not present this as original work of this repository. Report issues upstream.\n"
    )


def copy_tree(src: Path, dst: Path):
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=lambda d, names: [n for n in names if n in SKIP or n.endswith(".zip")])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clones", required=True, type=Path)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    m = json.loads(MANIFEST.read_text())
    for key, src in m["sources"].items():
        clone = args.clones / key
        if not clone.is_dir():
            print(f"ERROR missing clone {clone}")
            return 1
        if head(clone) != src["commit"]:
            print(f"ERROR {key} is at {head(clone)}, manifest pins {src['commit']}")
            return 1

    for e in m["skills"]:
        src = m["sources"][e["source"]]
        upstream = args.clones / e["source"] / e["path"]
        name = Path(e["path"]).name
        dst = ROOT / "skills" / e["department"] / name
        print(f"skill  {e['source']}:{e['path']} -> {dst.relative_to(ROOT)}")
        if args.dry_run:
            continue
        copy_tree(upstream, dst)
        lic = src["licence_file"]
        if lic.startswith("<skill>/"):
            if not (dst / lic.split("/", 1)[1]).exists():
                print(f"ERROR {name}: expected per-skill licence missing")
                return 1
        else:
            shutil.copy(args.clones / e["source"] / lic, dst / "LICENSE")
        (dst / "PROVENANCE.md").write_text(provenance(src, e["source"], e["path"], "skill"))

    for e in m["agents"]:
        src = m["sources"][e["source"]]
        upstream = args.clones / e["source"] / e["path"]
        dst_dir = ROOT / "agents" / e["department"]
        dst = dst_dir / Path(e["path"]).name
        print(f"agent  {e['source']}:{e['path']} -> {dst.relative_to(ROOT)}")
        if args.dry_run:
            continue
        dst_dir.mkdir(parents=True, exist_ok=True)
        text = upstream.read_text()
        note = (f"\n\n<!-- Third-party agent: {src['repo']} @ {src['commit'][:7]} "
                f"path {e['path']} ({src['licence']}). See agents/THIRD_PARTY_AGENTS.md. -->\n")
        dst.write_text(text.rstrip() + note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
