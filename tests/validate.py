#!/usr/bin/env python3
"""Repository validation (stdlib only). Exit code 1 on any error.

Checks: skill structure, agent validity, duplicates, licences/provenance, import manifest,
workflow schema, integration configs, company configs, secret leakage, internal links,
required documentation, catalog freshness and catalog references.

Usage: python3 tests/validate.py [--online]   (--online also checks catalog GitHub URLs via `gh api`)
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_catalog import frontmatter  # noqa: E402
import company_config  # noqa: E402

ERRORS, WARNINGS, PASSED = [], [], []
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
ACTIONS = {"research", "analysis", "draft", "review", "external_action"}
VALID_TOOLS = {"Read", "Write", "Edit", "Glob", "Grep", "Bash", "WebFetch", "WebSearch", "Skill",
               "NotebookEdit", "TodoWrite", "Task", "Agent"}
SKILL_SECTIONS = ["When to use", "Inputs", "Method", "Decision rules", "Quality bar", "Failure modes", "Output"]
AGENT_SECTIONS = ["Mandate", "Operating principles", "Method", "Standards of evidence", "Deliverables",
                  "Self-review", "Escalate when", "Collaboration"]
TEXT_EXT = {".md", ".json", ".py", ".txt", ".sh", ".yml", ".yaml", ".js", ".mjs", ".ts", ".html", ".css", ".csv", ".toml"}


def err(check, msg):
    ERRORS.append(f"[{check}] {msg}")


def warn(check, msg):
    WARNINGS.append(f"[{check}] {msg}")


def is_third_party(path: Path):
    for p in [path, *path.parents]:
        if (p / "PROVENANCE.md").exists():
            return True
        if p == ROOT:
            break
    return False


def check_skills():
    names, hashes = {}, {}
    for sk in sorted((ROOT / "skills").glob("*/*/SKILL.md")):
        folder = sk.parent
        rel = folder.relative_to(ROOT)
        fm = frontmatter(sk.read_text())
        third = (folder / "PROVENANCE.md").exists()
        name, desc = fm.get("name"), fm.get("description", "")
        if not name:
            err("skill-structure", f"{rel}: missing name")
            continue
        if name != folder.name:
            err("skill-structure", f"{rel}: name '{name}' != folder")
        if not KEBAB.match(name) or len(name) > 64:
            err("skill-structure", f"{rel}: name must be kebab-case ≤ 64 chars")
        if len(desc) < 40:
            err("skill-structure", f"{rel}: description too short")
        if len(desc) > 1024:
            (warn if third else err)("skill-structure", f"{rel}: description > 1024 chars")
        if name in names:
            err("duplicates", f"skill name '{name}' in {names[name]} and {rel}")
        names[name] = rel
        h = hashlib.sha256(sk.read_bytes()).hexdigest()
        if h in hashes:
            err("duplicates", f"identical SKILL.md: {hashes[h]} and {rel}")
        hashes[h] = rel
        if third:
            if not any((folder / n).exists() for n in ("LICENSE", "LICENSE.txt", "LICENSE.md")):
                err("licences", f"{rel}: third-party skill without licence file")
        else:
            if "MIT" not in fm.get("license", ""):
                err("licences", f"{rel}: original skill must declare license: MIT")
            if "original" not in sk.read_text().split("---")[1]:
                err("skill-structure", f"{rel}: original skill must set metadata.origin")
            body = sk.read_text()
            for h in SKILL_SECTIONS:
                if not re.search(rf"^## {re.escape(h)}\b", body, re.M):
                    err("expert-standard", f"{rel}: missing section '## {h}'")
            for m in re.finditer(r"python3 (scripts/[\w.]+\.py)", body):
                err("portable-paths", f"{rel}: '{m.group(0)}' only works from the skill folder; use "
                    f"\"${{CLAUDE_SKILL_DIR}}/{m.group(1)}\" (or scripts/os_run.py for repository scripts)")
            for ref in re.findall(r"`(references/[^`]+)`", body):
                if not (folder / ref).exists():
                    err("links", f"{rel}: referenced file {ref} missing")
        for script in folder.glob("scripts/*.py"):
            try:
                compile(script.read_text(), str(script), "exec")
            except SyntaxError as e:
                err("skill-structure", f"{script.relative_to(ROOT)}: {e}")
    runners = sorted(ROOT.glob("skills/*/*/scripts/os_run.py"))
    if len({r.read_bytes() for r in runners}) > 1:
        err("portable-paths", "os_run.py copies differ: " + ", ".join(str(r.relative_to(ROOT)) for r in runners))
    PASSED.append(f"skills: {len(names)} checked")
    return set(names)


def check_manifest():
    m = json.loads((ROOT / "catalog/import-manifest.json").read_text())
    vendored = {sk.parent.relative_to(ROOT).as_posix() for sk in (ROOT / "skills").glob("*/*/SKILL.md")
                if (sk.parent / "PROVENANCE.md").exists()}
    listed = set()
    for e in m["skills"]:
        if e["source"] not in m["sources"]:
            err("manifest", f"unknown source {e['source']}")
        dest = f"skills/{e['department']}/{Path(e['path']).name}"
        listed.add(dest)
        if dest not in vendored:
            err("manifest", f"manifest entry not present on disk: {dest}")
    for v in sorted(vendored - listed):
        err("manifest", f"vendored skill not in import-manifest: {v}")
    for e in m["agents"]:
        dest = ROOT / "agents" / e["department"] / Path(e["path"]).name
        if not dest.exists():
            err("manifest", f"manifest agent missing: {dest.relative_to(ROOT)}")
    for k, s in m["sources"].items():
        if not re.fullmatch(r"[0-9a-f]{40}", s["commit"]):
            err("manifest", f"{k}: commit must be a full SHA")
    PASSED.append(f"import manifest: {len(m['skills'])} skills, {len(m['agents'])} agents")


def check_agents():
    names = set()
    for ag in sorted((ROOT / "agents").glob("*/*.md")):
        if ag.name.startswith(("THIRD", "README")):
            continue
        rel = ag.relative_to(ROOT)
        fm = frontmatter(ag.read_text())
        name = fm.get("name")
        if not name or not KEBAB.match(name):
            err("agents", f"{rel}: missing/invalid name")
            continue
        if name != ag.stem:
            err("agents", f"{rel}: name '{name}' != file name")
        if len(fm.get("description", "")) < 40:
            err("agents", f"{rel}: description too short")
        tools = {t.strip() for t in fm.get("tools", "").split(",") if t.strip()}
        if not tools:
            err("agents", f"{rel}: tools must be listed explicitly (least privilege)")
        bad = {t for t in tools if t not in VALID_TOOLS and not t.startswith("mcp__")}
        if bad:
            err("agents", f"{rel}: unknown tools {sorted(bad)}")
        if "Third-party agent:" not in ag.read_text():
            for h in AGENT_SECTIONS:
                if not re.search(rf"^## {re.escape(h)}\b", ag.read_text(), re.M):
                    err("expert-standard", f"{rel}: missing section '## {h}'")
        if name in names:
            err("duplicates", f"agent name '{name}' duplicated")
        names.add(name)
    if not (ROOT / "agents/THIRD_PARTY_AGENTS.md").exists():
        err("licences", "agents/THIRD_PARTY_AGENTS.md missing")
    PASSED.append(f"agents: {len(names)} checked")
    return names


def check_workflows(skills, agents):
    ids = set()
    for wf in sorted((ROOT / "workflows").glob("*/*.workflow.json")):
        rel = wf.relative_to(ROOT)
        try:
            w = json.loads(wf.read_text())
        except json.JSONDecodeError as e:
            err("workflows", f"{rel}: invalid JSON {e}")
            continue
        for k in ("id", "name", "version", "category", "description", "inputs", "agents", "skills", "steps",
                  "approval_gates", "outputs", "failure_handling", "verification", "data_policy"):
            if k not in w:
                err("workflows", f"{rel}: missing {k}")
        if w.get("id") != wf.name.replace(".workflow.json", ""):
            err("workflows", f"{rel}: id must match file name")
        if w.get("category") != wf.parent.name:
            err("workflows", f"{rel}: category must match folder")
        if w.get("id") in ids:
            err("duplicates", f"workflow id {w.get('id')} duplicated")
        ids.add(w.get("id"))
        steps = {s["id"]: s for s in w.get("steps", [])}
        for i in w.get("inputs", []):
            if not {"name", "type", "required", "description"} <= set(i) or i["type"] not in {"string", "number", "array", "object"}:
                err("workflows", f"{rel}: bad input {i}")
        for s in steps.values():
            if s.get("action") not in ACTIONS:
                err("workflows", f"{rel}:{s['id']} invalid action")
            if s.get("agent") not in agents:
                err("workflows", f"{rel}:{s['id']} unknown agent {s.get('agent')}")
            for k in s.get("skills", []):
                if k not in skills:
                    err("workflows", f"{rel}:{s['id']} unknown skill {k}")
            for d in s.get("depends_on", []):
                if d not in steps:
                    err("workflows", f"{rel}:{s['id']} depends on unknown step {d}")
        # cycle check
        done, remaining = set(), dict(steps)
        while remaining:
            ready = [k for k, s in remaining.items() if set(s["depends_on"]) <= done]
            if not ready:
                err("workflows", f"{rel}: dependency cycle")
                break
            done.update(ready)
            for k in ready:
                del remaining[k]
        gated = {g["before_step"] for g in w.get("approval_gates", []) if g.get("approver") == "human"}
        for s in steps.values():
            if s.get("action") == "external_action" and s["id"] not in gated:
                err("workflows", f"{rel}:{s['id']} external_action without human approval gate")
        for g in w.get("approval_gates", []):
            if g["before_step"] not in steps:
                err("workflows", f"{rel}: gate references unknown step {g['before_step']}")
        if not any(s.get("action") == "review" for s in steps.values()):
            err("workflows", f"{rel}: needs at least one review step")
        if set(w.get("agents", [])) != {s["agent"] for s in steps.values()}:
            err("workflows", f"{rel}: agents list out of sync with steps")
        if set(w.get("skills", [])) != {k for s in steps.values() for k in s["skills"]}:
            err("workflows", f"{rel}: skills list out of sync with steps")
    PASSED.append(f"workflows: {len(ids)} checked")


def check_integrations(agents):
    n = 0
    for f in sorted((ROOT / "integrations").glob("*/integration.json")):
        n += 1
        rel = f.relative_to(ROOT)
        i = json.loads(f.read_text())
        for k in ("id", "name", "purpose", "capabilities", "permissions", "authentication", "dependencies",
                  "setup", "security", "status", "paid_requirements", "risk", "write_actions_require_approval"):
            if k not in i:
                err("integrations", f"{rel}: missing {k}")
        if i.get("id") != f.parent.name:
            err("integrations", f"{rel}: id must match folder")
        if i.get("write_actions_require_approval") is not True:
            err("integrations", f"{rel}: writes must require approval")
        if i.get("secrets_in_repo") is not False:
            err("integrations", f"{rel}: secrets_in_repo must be false")
        if not re.match(r"^(documented|tested-mock|tested|tested-live)\b", i.get("status", "")):
            err("integrations", f"{rel}: status must start with documented|tested-mock|tested|tested-live")
        if i.get("risk") not in {"low", "medium", "high"}:
            err("integrations", f"{rel}: risk must be low|medium|high")
        for d in i.get("dependencies", []):
            if not d.get("url", "").startswith("https://"):
                err("integrations", f"{rel}: dependency {d.get('name')} needs https URL")
        for a in i.get("used_by_agents", []):
            if a not in agents:
                err("integrations", f"{rel}: unknown agent {a}")
        if not (f.parent / "README.md").exists():
            err("docs", f"{f.parent.relative_to(ROOT)}: README.md missing")
    PASSED.append(f"integrations: {n} checked")


def check_companies():
    n = 0
    for c in sorted((ROOT / "companies").glob("*/company.json")):
        n += 1
        errs = company_config.validate(json.loads(c.read_text()))
        for e in errs:
            err("company-config", f"{c.relative_to(ROOT)}: {e}")
    PASSED.append(f"company configs: {n} checked")


SECRET_PATTERNS = [
    ("aws-access-key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("github-token", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b|github_pat_[A-Za-z0-9_]{50,}")),
    ("anthropic-key", re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}")),
    ("openai-key", re.compile(r"\bsk-(proj-)?[A-Za-z0-9]{32,}\b")),
    ("slack-token", re.compile(r"xox[abpr]-[A-Za-z0-9-]{10,}")),
    ("google-api-key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    ("private-key", re.compile(r"-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("stripe-live", re.compile(r"\b(sk|rk)_live_[A-Za-z0-9]{20,}")),
    ("generic-assignment", re.compile(r"(?i)\b(api[_-]?key|secret|password|token)\b\s*[:=]\s*['\"][A-Za-z0-9/+_\-]{24,}['\"]")),
]


def repo_files():
    """Files git would commit: tracked plus untracked-but-not-ignored.

    Skips gitignored folders such as .venv/ or private company memory, which are
    never committed. Falls back to a full walk outside a git work tree.
    """
    try:
        out = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=ROOT, capture_output=True, check=True,
        ).stdout
        return [ROOT / f for f in out.decode("utf-8", "surrogateescape").split("\0") if f]
    except (OSError, subprocess.CalledProcessError):
        return [p for p in ROOT.rglob("*") if ".git" not in p.parts]


def check_secrets():
    hits = 0
    files = repo_files()
    for p in files:
        if not p.is_file() or p.suffix.lower() not in TEXT_EXT:
            continue
        text = p.read_text(errors="ignore")
        for label, rx in SECRET_PATTERNS:
            for m in rx.finditer(text):
                hits += 1
                err("secrets", f"{p.relative_to(ROOT)}: possible {label}: {m.group(0)[:12]}…")
    forbidden = {".env", "credentials.json", "secrets.json"}
    for p in files:
        if p.name in forbidden:
            err("secrets", f"forbidden file committed: {p.relative_to(ROOT)}")
    PASSED.append(f"secret scan: {hits} findings")


COMPANY_PATH = re.compile(r"companies/([a-z0-9_-]+)/")
SHARED_DIRS = ("skills", "agents", "runtime", "hooks", "commands", "workflows", "integrations")
LOADED_DIRS = ("skills", "agents", "runtime", "hooks", "commands")


def check_company_isolation():
    """Shared capabilities must not hard-code a specific company's folder.

    Company paths come from COMPANY_OS_COMPANY or the install marker at run time.
    Allowed: the companies/_template/ scaffold. Markdown docs outside the folders the
    model loads (e.g. workflows/schema.md) may show the synthetic example.
    """
    n = 0
    for p in repo_files():
        rel = p.relative_to(ROOT)
        if not rel.parts or rel.parts[0] not in SHARED_DIRS or not p.is_file():
            continue
        if p.suffix.lower() not in TEXT_EXT or is_third_party(p):
            continue
        if p.suffix == ".md" and rel.parts[0] not in LOADED_DIRS:
            continue
        for m in COMPANY_PATH.finditer(p.read_text(errors="ignore")):
            if m.group(1) != "_template":
                n += 1
                err("isolation", f"{rel}: hard-coded company path companies/{m.group(1)}/")
    PASSED.append(f"company isolation: {n} hard-coded company paths")


LINK = re.compile(r"\]\(([^)\s#]+)(#[^)]*)?\)")


def check_links():
    n = 0
    for md in repo_files():
        if md.suffix != ".md" or not md.is_file():
            continue
        third = is_third_party(md) or "Third-party agent:" in md.read_text(errors="ignore")
        for m in LINK.finditer(md.read_text(errors="ignore")):
            target = m.group(1)
            if re.match(r"^[a-z]+:", target) or target.startswith("<") or "$" in target or "{" in target:
                continue
            n += 1
            if not (md.parent / target).exists():
                (warn if third else err)("links", f"{md.relative_to(ROOT)} → {target} not found")
    PASSED.append(f"internal links: {n} checked")


REQUIRED_DOCS = ["README.md", "LICENSE", "CONTRIBUTING.md", "SECURITY.md", "CHANGELOG.md", "THIRD_PARTY_NOTICES.md",
                 "GITHUB_BUILD_REPORT.md", "PROGRESS.md", "docs/architecture/overview.md", "docs/installation/claude-code.md",
                 "docs/operating-guide/running-workflows.md", "docs/permissions/permission-model.md",
                 "docs/permissions/approval-gates.md", "docs/quality/expert-standard.md", "evals/README.md", "evals/RESULTS.md", "docs/integrations/README.md", "workflows/schema.md",
                 "companies/README.md", "companies/company.schema.md"]


def check_docs():
    for d in REQUIRED_DOCS:
        if not (ROOT / d).exists():
            err("docs", f"missing {d}")
    depts = {p.name for p in (ROOT / "skills").iterdir() if p.is_dir()}
    for d in sorted(depts):
        if not (ROOT / f"docs/department-guides/{d}.md").exists():
            err("docs", f"missing docs/department-guides/{d}.md")
    PASSED.append(f"documentation: {len(REQUIRED_DOCS)} files + {len(depts)} department guides")


def check_runtime_guide(skills, agents):
    g = ROOT / "runtime" / "CLAUDE.md"
    if not g.exists():
        err("runtime", "runtime/CLAUDE.md missing (installed as .claude/CLAUDE.md)")
        return
    text = g.read_text()
    names = set(re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+)+)`", text))
    unknown = sorted(n for n in names if n not in skills and n not in agents)
    for n in unknown:
        err("runtime", f"runtime/CLAUDE.md references unknown skill/agent `{n}`")
    if len(text.splitlines()) > 60:
        err("runtime", "runtime/CLAUDE.md must stay ≤ 60 lines (it loads into every session)")
    PASSED.append(f"runtime guide: {len(names)} skill/agent references checked")


def check_catalog(skills, agents, online=False):
    r = subprocess.run([sys.executable, "-I", str(ROOT / "scripts/build_catalog.py"), "--check"], capture_output=True, text=True)
    if r.returncode:
        err("catalog", r.stdout.strip())
    roles = json.loads((ROOT / "catalog/roles.json").read_text())
    nroles = 0
    for dept, rs in roles["departments"].items():
        for role in rs:
            nroles += 1
            if role["agent"] not in agents:
                err("catalog", f"role {role['role']}: unknown agent {role['agent']}")
            for k in role["skills"]:
                if k not in skills:
                    err("catalog", f"role {role['role']}: unknown skill {k}")
            if not role["skills"] and "note" not in role:
                err("catalog", f"role {role['role']}: no skills and no gap note")
    repos = json.loads((ROOT / "catalog/repositories.json").read_text())["repositories"]
    gh = re.compile(r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
    for r_ in repos:
        if not gh.match(r_["repo"]):
            err("repo-refs", f"malformed repository URL {r_['repo']}")
        if r_["decision"] not in {"imported", "referenced", "rejected"}:
            err("repo-refs", f"{r_['repo']}: bad decision")
    ext = json.loads((ROOT / "catalog/external-skills.json").read_text())["skills"]
    for e in ext:
        for k in ("name", "licence", "status", "reason", "install"):
            if not e.get(k):
                err("catalog", f"external skill {e.get('name')}: missing {k}")
        if e.get("repo") and not gh.match(e["repo"]):
            err("repo-refs", f"malformed external repo URL {e['repo']}")
    if online:
        urls = {r_["repo"] for r_ in repos} | {e["repo"] for e in ext if e.get("repo")}
        for u in sorted(urls):
            slug = u.replace("https://github.com/", "")
            res = subprocess.run(["gh", "api", f"repos/{slug}", "--jq", ".full_name"], capture_output=True, text=True)
            if res.returncode:
                err("repo-refs", f"repository not reachable: {u}")
        PASSED.append(f"online repository check: {len(urls)} URLs")
    PASSED.append(f"catalog: {nroles} roles, {len(repos)} repositories, {len(ext)} external skills")


def check_evals():
    n = 0
    for sc in sorted((ROOT / "evals" / "scenarios").glob("*.md")):
        n += 1
        body = sc.read_text()
        if "## Prompt" not in body or "## Rubric" not in body:
            err("evals", f"{sc.relative_to(ROOT)}: needs '## Prompt' and '## Rubric'")
        rubric = body.split("## Rubric", 1)[-1].split("\n## ", 1)[0]
        crit = [ln for ln in rubric.splitlines() if ln.startswith("- ")]
        if not any(ln.startswith("- ★") for ln in crit):
            err("evals", f"{sc.relative_to(ROOT)}: needs at least one critical (★) criterion")
        if sum(not ln.startswith("- ★") for ln in crit) < 5:
            err("evals", f"{sc.relative_to(ROOT)}: needs ≥ 5 non-★ criteria so the pass rule tolerates one miss")
    if n < 8:
        err("evals", f"expected ≥ 8 eval scenarios, found {n}")
    PASSED.append(f"evals: {n} scenarios checked")


def check_routing_evals(skills):
    path = ROOT / "evals" / "routing.json"
    if not path.exists():
        err("routing-evals", "evals/routing.json missing")
        return
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        err("routing-evals", f"evals/routing.json: invalid JSON ({e})")
        return
    names = set(skills) if not isinstance(skills, set) else skills
    scen_ids = {sc.name[:2] for sc in (ROOT / "evals" / "scenarios").glob("*.md")}
    for sid in sorted(scen_ids - set(data.get("scenarios", {}))):
        err("routing-evals", f"scenario {sid} has no expected skill in evals/routing.json")
    expected = [s for v in data.get("scenarios", {}).values() for s in v]
    ids = set()
    for p in data.get("prompts", []):
        if p.get("id") in ids:
            err("routing-evals", f"duplicate prompt id {p.get('id')}")
        ids.add(p.get("id"))
        if not p.get("prompt") or not p.get("expect"):
            err("routing-evals", f"{p.get('id')}: needs prompt and expect")
        expected += p.get("expect", [])
    for s in sorted(set(expected) - names):
        err("routing-evals", f"expected skill '{s}' does not exist")
    if len(ids) < 12:
        err("routing-evals", f"expected >= 12 routing prompts, found {len(ids)}")
    PASSED.append(f"routing evals: {len(ids)} prompts, {len(data.get('scenarios', {}))} scenarios mapped")


def check_model_policy(agents):
    path = ROOT / "catalog" / "model-policy.json"
    try:
        tiers = json.loads(path.read_text())["tiers"]
    except (OSError, ValueError, KeyError) as e:
        err("model-policy", f"catalog/model-policy.json unreadable: {e}")
        return
    assigned = {}
    for tier, v in tiers.items():
        if tier not in {"haiku", "sonnet", "opus"}:
            err("model-policy", f"unknown tier {tier}")
        for a in v.get("agents", []):
            if a in assigned:
                err("model-policy", f"agent {a} in two tiers")
            assigned[a] = tier
    for ag in sorted((ROOT / "agents").glob("*/*.md")):
        if ag.name.startswith(("THIRD", "README")):
            continue
        fm = frontmatter(ag.read_text())
        name, model = fm.get("name"), fm.get("model")
        if name not in assigned:
            err("model-policy", f"agent {name} has no tier in catalog/model-policy.json")
        elif model != assigned[name]:
            err("model-policy", f"agent {name}: model '{model}' but policy says '{assigned[name]}'")
    PASSED.append(f"model policy: {len(assigned)} agents tiered")


def main(argv):
    skills = check_skills()
    check_evals()
    check_manifest()
    agents = check_agents()
    check_workflows(skills, agents)
    check_integrations(agents)
    check_companies()
    check_secrets()
    check_company_isolation()
    check_links()
    check_docs()
    check_runtime_guide(skills, agents)
    check_routing_evals(skills)
    check_model_policy(agents)
    check_catalog(skills, agents, online="--online" in argv)
    for p in PASSED:
        print("PASS", p)
    for w in WARNINGS:
        print("WARN", w)
    for e in ERRORS:
        print("FAIL", e)
    print(f"\n{len(ERRORS)} errors, {len(WARNINGS)} warnings")
    return 1 if ERRORS else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
