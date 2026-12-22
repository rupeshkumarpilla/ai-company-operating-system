#!/usr/bin/env python3
"""Health check for an AI Company OS install (stdlib only, read-only).

Checks a Claude Code directory that install.py wrote to (default: ./.claude), or the repository itself as a
plugin (--plugin):
  - Python >= 3.9; the repository scripts the skills call are present
  - every installed skill has SKILL.md with name + description; every agent has name + description
  - no broken symlinks (symlink installs break when the repository moves) and no stale copies
    (copy installs that differ from the repository)
  - the runtime routing guide is installed and every skill/agent it names is installed
  - the company in COMPANY_OS_COMPANY (if set) has a valid company.json
  - plugin mode: .claude-plugin/plugin.json and marketplace.json parse and their paths exist

Usage: doctor.py [--target <project>/.claude] [--plugin] [--json]
Exit 0 = healthy (warnings allowed), 1 = problems found.
"""
import argparse
import filecmp
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_catalog import frontmatter  # noqa: E402

RESULTS = {"ok": [], "warn": [], "fail": []}


def ok(m):
    RESULTS["ok"].append(m)


def warn(m):
    RESULTS["warn"].append(m)


def fail(m):
    RESULTS["fail"].append(m)


def check_python():
    if sys.version_info < (3, 9):
        fail(f"Python {sys.version.split()[0]} is too old; need 3.9+")
    else:
        ok(f"Python {sys.version.split()[0]}")
    missing = [p for p in ("scripts/orchestrate.py", "scripts/company_config.py", "workflows", "catalog")
               if not (ROOT / p).exists()]
    (fail if missing else ok)(f"repository support files {'missing: ' + ', '.join(missing) if missing else 'present'}")


def repo_skills():
    return {p.parent.name: p.parent for p in ROOT.glob("skills/*/*/SKILL.md")}


def repo_agents():
    return {p.stem: p for p in ROOT.glob("agents/*/*.md")}


def check_component(path: Path, kind):
    f = path / "SKILL.md" if kind == "skill" else path
    if not f.exists():
        fail(f"{kind} {path.name}: {f.name} missing")
        return None
    fm = frontmatter(f.read_text(errors="replace"))
    if not fm.get("name") or not fm.get("description"):
        fail(f"{kind} {path.name}: frontmatter needs name and description")
        return None
    return fm["name"]


def same_tree(a: Path, b: Path):
    if a.is_file() != b.is_file():
        return False
    if a.is_file():
        return filecmp.cmp(a, b, shallow=False)
    cmp = filecmp.dircmp(a, b, ignore=["__pycache__", ".DS_Store"])
    if cmp.left_only or cmp.right_only or cmp.diff_files or cmp.funny_files:
        return False
    return all(same_tree(a / d, b / d) for d in cmp.common_dirs)


def check_target(target: Path):
    if not target.is_dir():
        fail(f"target {target} does not exist; run scripts/install.py --target {target}")
        return
    src_sk, src_ag = repo_skills(), repo_agents()
    installed_sk, installed_ag = set(), set()
    broken, stale = [], []
    for d in sorted((target / "skills").glob("*")) if (target / "skills").is_dir() else []:
        if d.is_symlink() and not d.exists():
            broken.append(f"skills/{d.name} -> {os.readlink(d)}")
            continue
        if d.name not in src_sk:
            continue  # someone else's skill; not ours to judge
        if check_component(d, "skill"):
            installed_sk.add(d.name)
        if d.is_symlink() and d.resolve() != src_sk[d.name].resolve():
            stale.append(f"skills/{d.name} (links to {d.resolve()})")
        elif not d.is_symlink() and not same_tree(src_sk[d.name], d):
            stale.append(f"skills/{d.name}")
    for f in sorted((target / "agents").glob("*.md")) if (target / "agents").is_dir() else []:
        if f.is_symlink() and not f.exists():
            broken.append(f"agents/{f.name} -> {os.readlink(f)}")
            continue
        if f.stem not in src_ag:
            continue
        if check_component(f, "agent"):
            installed_ag.add(f.stem)
        if f.is_symlink() and f.resolve() != src_ag[f.stem].resolve():
            stale.append(f"agents/{f.name} (links to {f.resolve()})")
        elif not f.is_symlink() and not same_tree(src_ag[f.stem], f):
            stale.append(f"agents/{f.name}")
    for b in broken:
        fail(f"broken symlink {b} (repository moved?) — rerun install.py --force")
    if stale:
        warn(f"{len(stale)} installed component(s) differ from this repository (e.g. {stale[0]}); "
             "rerun install.py --force to update")
    if not installed_sk:
        fail(f"no AI Company OS skills installed in {target}")
    else:
        ok(f"{len(installed_sk)}/{len(src_sk)} skills and {len(installed_ag)}/{len(src_ag)} agents installed")
    marker = target / "company-os.json"
    try:
        home = Path(json.loads(marker.read_text())["home"])
        if (home / "scripts" / "orchestrate.py").is_file():
            ok(f"company-os.json points to the OS home {home}")
        else:
            fail(f"company-os.json points to {home}, which is not the OS repository (moved?) — rerun install.py")
    except (OSError, ValueError, KeyError, TypeError):
        fail("company-os.json missing or invalid; orchestrator and company-context cannot find the OS scripts "
             "— rerun scripts/install.py")
    guide = target / "CLAUDE.md"
    if not guide.exists():
        warn("runtime routing guide CLAUDE.md not installed; business questions may not route to skills")
        return
    text = guide.read_text(errors="replace")
    if "AI Company OS" not in text:
        warn("CLAUDE.md exists but is not the AI Company OS runtime guide (install.py kept your file)")
        return
    named = set(re.findall(r"`([a-z0-9-]+)`", text))
    missing = sorted(n for n in named if (n in src_sk and n not in installed_sk) or
                     (n in src_ag and n not in installed_ag))
    if missing:
        warn(f"routing guide names components not installed here: {', '.join(missing[:8])}"
             f"{' …' if len(missing) > 8 else ''} (install those departments or ignore)")
    else:
        ok("runtime routing guide installed; every skill/agent it names is installed")


def check_plugin():
    for rel in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"):
        p = ROOT / rel
        try:
            data = json.loads(p.read_text())
        except (OSError, json.JSONDecodeError) as e:
            fail(f"{rel}: {e}")
            continue
        ok(f"{rel} parses")
        if rel.endswith("plugin.json"):
            for key in ("skills", "agents", "commands"):
                vals = data.get(key, [])
                for v in ([vals] if isinstance(vals, str) else vals):
                    if not (ROOT / v).exists():
                        fail(f"plugin.json {key} path {v} does not exist")


def check_company():
    slug = os.environ.get("COMPANY_OS_COMPANY")
    if not slug:
        warn("COMPANY_OS_COMPANY not set; skills will use companies/_template defaults or ask")
        return
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
        fail(f"COMPANY_OS_COMPANY={slug!r} must be a lower-case slug (letters, digits, hyphens)")
        return
    cfg = ROOT / "companies" / slug / "company.json"
    if not cfg.exists():
        fail(f"COMPANY_OS_COMPANY={slug} but {cfg.relative_to(ROOT)} does not exist")
        return
    try:
        import company_config
        problems = company_config.validate(json.loads(cfg.read_text()), in_repo=company_config.is_in_repo(cfg))
    except Exception as e:  # report, never crash the doctor
        fail(f"company {slug}: cannot validate ({e})")
        return
    (fail if problems else ok)(f"company {slug}: " + ("; ".join(problems[:3]) if problems else "valid"))


def check_memory():
    slug = os.environ.get("COMPANY_OS_COMPANY", "")
    store = os.environ.get("COMPANY_OS_MEMORY") or (f"companies/{slug}/memory" if re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug) else "")
    if not store or not Path(store).is_dir():
        return
    import subprocess
    script = ROOT / "skills/shared/company-memory/scripts/memory.py"
    r = subprocess.run([sys.executable, str(script), "--store", store, "--json", "check"], capture_output=True, text=True)
    try:
        c = json.loads(r.stdout)
    except ValueError:
        fail(f"memory check failed: {r.stderr.strip()[-200:]}")
        return
    if c["problems"]:
        fail(f"company memory: {len(c['problems'])} problem(s), e.g. {c['problems'][0]}")
    elif c["warnings"]:
        warn(f"company memory: {len(c['warnings'])} warning(s), e.g. {c['warnings'][0]} — run the weekly hygiene")
    else:
        ok("company memory: clean")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", type=Path, default=Path(".claude"))
    ap.add_argument("--plugin", action="store_true", help="check the repository as a Claude Code plugin")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    check_python()
    if a.plugin:
        check_plugin()
    else:
        check_target(a.target.expanduser().resolve())
    check_company()
    check_memory()
    if a.json:
        print(json.dumps(RESULTS, indent=1))
    else:
        for k, tag in (("ok", "OK  "), ("warn", "WARN"), ("fail", "FAIL")):
            for m in RESULTS[k]:
                print(f"{tag} {m}")
        print(f"\n{'HEALTHY' if not RESULTS['fail'] else 'PROBLEMS FOUND'}: "
              f"{len(RESULTS['fail'])} problem(s), {len(RESULTS['warn'])} warning(s)")
    return 1 if RESULTS["fail"] else 0


if __name__ == "__main__":
    sys.exit(main())
