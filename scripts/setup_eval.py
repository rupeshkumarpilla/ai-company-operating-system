#!/usr/bin/env python3
"""Build a scratch Claude Code project for running the judgment evals in evals/ (stdlib only).

Skills and scenarios reference repository paths relative to the project root (tests/fixtures/,
integrations/erpnext/mock/, workflows/, catalog/, scripts/, companies/), so the scratch project is a
copy of the repository with the eval answer keys and developer notes left out, plus an installed
.claude/ directory (copy mode, so the scratch project cannot change the repository).

Left out on purpose:
  evals/                  rubrics and reference numbers — an agent that can read them is not being tested
  examples/               worked runs on the same fixtures (e.g. the growth plan) — an answer sheet
  GITHUB_BUILD_REPORT.md  quotes the expected findings
  tests/*.py              unit tests assert expected answers (tests/fixtures/ is kept)
  CLAUDE.md, PROGRESS.md  instructions for developing this repo, not for running a company
  .git, .github, out/, caches, any existing .claude/

Usage: setup_eval.py --target <dir> [--force]
Then: cd <dir> && COMPANY_OS_COMPANY=honeish-example claude
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXCLUDE_TOP = {".git", ".github", ".claude", "evals", "examples", "out", "CLAUDE.md", "PROGRESS.md",
               "GITHUB_BUILD_REPORT.md"}
PROFILE = ROOT / "companies" / "honeish-example" / "company.json"  # eval company; its os_profile applies
EXCLUDE_ANY = {"__pycache__", ".DS_Store", ".venv", "node_modules", ".ruff_cache", ".pytest_cache"}


def ignore(directory, names):
    d = Path(directory).resolve()
    skip = {n for n in names if n in EXCLUDE_ANY or n.endswith(".pyc")}
    if d == ROOT:
        skip |= EXCLUDE_TOP & set(names)
    if d == ROOT / "tests":
        skip |= {n for n in names if n != "fixtures"}
    return skip


def build(target: Path, force=False):
    target = target.expanduser().resolve()
    if target == ROOT or ROOT in target.parents:
        raise SystemExit("target must be outside the repository")
    if target.exists():
        if not force:
            raise SystemExit(f"{target} exists; pass --force to replace it")
        shutil.rmtree(target)
    shutil.copytree(ROOT, target, ignore=ignore)
    r = subprocess.run([sys.executable, "-I", str(ROOT / "scripts/install.py"), "--target",
                        str(target / ".claude"), "--mode", "copy", "--home", str(target),
                        *(["--profile", str(PROFILE)] if PROFILE and PROFILE.exists() else [])],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"install.py failed:\n{r.stderr}")
    return target


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", required=True, type=Path)
    ap.add_argument("--force", action="store_true", help="delete and rebuild an existing target")
    a = ap.parse_args(argv)
    t = build(a.target, a.force)
    print(f"Eval project ready: {t}")
    print(f"Next: cd {t} && COMPANY_OS_COMPANY=honeish-example claude")
    return 0


if __name__ == "__main__":
    sys.exit(main())
