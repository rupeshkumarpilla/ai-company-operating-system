#!/usr/bin/env python3
"""Find the AI Company OS home and run one of its scripts (stdlib only).

Skills are installed in different layouts: as a plugin (the repository is the plugin root), copied or
symlinked into <project>/.claude/ by install.py (which writes <project>/.claude/company-os.json with the
repository path), or used inside the repository itself. This finds the home in that order:
  1. $COMPANY_OS_HOME
  2. walking up from this file: a directory with scripts/orchestrate.py and workflows/ (plugin, repository)
  3. walking up from this file: a company-os.json marker written by install.py

Usage:
  python3 os_run.py --home                     print the home (then read <home>/catalog/, <home>/workflows/)
  python3 os_run.py <script.py> [args...]      run <home>/scripts/<script.py> with the args
"""
import json
import os
import subprocess
import sys
from pathlib import Path


def is_home(p: Path):
    return (p / "scripts" / "orchestrate.py").is_file() and (p / "workflows").is_dir()


def find_home():
    env = os.environ.get("COMPANY_OS_HOME")
    if env:
        if not is_home(Path(env).expanduser()):
            raise SystemExit(f"COMPANY_OS_HOME={env} is not an AI Company OS repository")
        return Path(env).expanduser().resolve()
    here = Path(__file__).resolve()
    for p in here.parents:
        if is_home(p):
            return p
    for p in Path(__file__).absolute().parents:  # unresolved too: symlinked installs keep the marker path
        marker = p / "company-os.json"
        if not marker.is_file():
            continue
        # Only the nearest marker counts (the install's own .claude/), never one further up.
        try:
            home = json.loads(marker.read_text(encoding="utf-8"))["home"]
        except (ValueError, KeyError, TypeError, OSError):
            home = None
        if isinstance(home, str) and Path(home).is_absolute() and is_home(Path(home)):
            return Path(home)
        raise SystemExit(f"{marker} does not point to an AI Company OS repository; rerun scripts/install.py")
    raise SystemExit("AI Company OS home not found: set COMPANY_OS_HOME to the repository path, or rerun "
                     "scripts/install.py (it writes .claude/company-os.json)")


def main(argv):
    home = find_home()
    if not argv or argv[0] == "--home":
        print(home)
        return 0
    name = argv[0]
    script = home / "scripts" / name
    if "/" in name or "\\" in name or not name.endswith(".py") or not script.is_file():
        raise SystemExit(f"unknown script {name!r}; available: "
                         f"{', '.join(sorted(p.name for p in (home / 'scripts').glob('*.py')))}")
    return subprocess.call([sys.executable, str(script), *argv[1:]])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
