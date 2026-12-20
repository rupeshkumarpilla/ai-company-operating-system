#!/usr/bin/env python3
"""SessionStart hook for the company-os plugin (stdlib only, read-only, no network).

Plugins cannot install a CLAUDE.md, so this hook adds the runtime routing guide (runtime/CLAUDE.md) to the
session as additional context. It stays silent when the project already has the guide (installed by
scripts/install.py), so the guide is never loaded twice. Any error → exit 0 with no output: a hook must never
block a session.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_PLUGIN_ROOT") or Path(__file__).resolve().parent.parent)


def project_has_guide(cwd: Path):
    for p in (cwd / ".claude" / "CLAUDE.md", cwd / "CLAUDE.md"):
        try:
            if "AI Company OS — runtime guide" in p.read_text(encoding="utf-8", errors="replace"):
                return True
        except OSError:
            continue
    return False


def memory_brief(cwd: Path):
    """Short brief of open/overdue actions and recent decisions, if the project has a memory store."""
    import re
    import subprocess
    store = os.environ.get("COMPANY_OS_MEMORY")
    slug = os.environ.get("COMPANY_OS_COMPANY", "")
    if not store and re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
        store = str(cwd / "companies" / slug / "memory")
    if not store or not Path(store).is_dir():
        return ""
    script = ROOT / "skills" / "shared" / "company-memory" / "scripts" / "memory.py"
    r = subprocess.run([sys.executable, str(script), "--store", store, "brief", "--max-chars", "1200"],
                       capture_output=True, text=True, timeout=8)
    return r.stdout.strip() if r.returncode == 0 else ""


def main():
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        event = {}
    cwd = Path(event.get("cwd") or os.getcwd())
    brief = memory_brief(cwd)
    if project_has_guide(cwd):
        if brief:
            sys.stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                                                "additionalContext": brief}}) + "\n")
        return 0
    guide = (ROOT / "runtime" / "CLAUDE.md").read_text(encoding="utf-8")
    if brief:
        guide += "\n\n" + brief
    note = ("[company-os plugin] Skills and agents below are namespaced `company-os:<name>` "
            "(e.g. `company-os:sales-performance-analysis`). OS home for catalog/, workflows/ and "
            f"scripts/: {ROOT}\n\n")
    out = json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                             "additionalContext": note + guide}}, ensure_ascii=True)
    sys.stdout.write(out + "\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # never block a session; say why on stderr
        sys.stderr.write(f"company-os SessionStart hook skipped: {e!r}\n")
        sys.exit(0)
