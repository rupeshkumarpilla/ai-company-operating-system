#!/usr/bin/env python3
"""Run the AI Company OS evals headless in Claude Code and grade them (stdlib only).

Two suites:
  routing    code-graded: does a plain-language prompt load the expected skill? (evals/routing.json)
  scenarios  the 8 judgment scenarios in evals/scenarios/: the answer is graded against the rubric by a
             model grader (Claude, no tools, rubric + reference + trace), then the pass rule is applied in
             code. Each scenario is also code-graded for routing (expected skill loaded).

Every trial runs in a fresh scratch project built by setup_eval.py (no evals/, examples/ or unit tests),
with `claude -p --setting-sources project,local --strict-mcp-config`, so user-level plugins, skills, agents,
CLAUDE.md and MCP servers do not leak into the run. No MCP servers are loaded and shell access is limited to
python3 and a few read commands, with a minimal environment (no tokens other than Claude's own auth). python3
can still reach the network: run evals only on skill content you trust.
Routing is graded on the Skill call alone: routing runs are capped at 4 turns, so a max-turns stop after the
skill loaded is expected and still passes; a run that never loads the skill fails.

Usage:
  run_evals.py --suite routing|scenarios|all [--only 01,06|r03] [--k 1] [--jobs 3]
               [--model M] [--grader-model M] [--label run-2] [--no-grade] [--dry-run]

Results: evals/runs/<date>-<label>/summary.md and results.json (answers + tool traces, no transcripts).
Raw stream-json transcripts stay in the scratch directory (--workdir, default ~/.cache/aios-evals/<time>).
The workdir must not be under the system temp folder: Claude Code does not load a project's CLAUDE.md there,
so the routing guide would silently be missing (found 2026-12-18).
Exit code: 0 if every scenario passes@k and routing pass@k == 100 %, else 1.
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import setup_eval  # noqa: E402

TOOLS = "Read,Grep,Glob,Skill,Task,Agent,Write,Edit,Bash,WebSearch,WebFetch,TodoWrite"
ALLOWED = ["Read", "Grep", "Glob", "Skill", "Task", "Agent", "Write", "Edit", "WebSearch", "WebFetch",
           "TodoWrite", "Bash(python3:*)", "Bash(ls:*)", "Bash(cat:*)", "Bash(head:*)", "Bash(tail:*)",
           "Bash(wc:*)", "Bash(grep:*)", "Bash(sort:*)"]
ISOLATION = ["--setting-sources", "project,local", "--strict-mcp-config", "--no-session-persistence"]
COMPANY = "honeish-example"

GRADER_SCHEMA = {
    "type": "object",
    "properties": {"criteria": {"type": "array", "items": {
        "type": "object",
        "properties": {"index": {"type": "integer"}, "pass": {"type": "boolean"},
                       "evidence": {"type": "string"}},
        "required": ["index", "pass", "evidence"]}}},
    "required": ["criteria"],
}


# ---------- scenario parsing and pass rule ----------

def section(body, name):
    m = re.search(rf"^## {name}\s*$(.*?)(?=^## |\Z)", body, re.M | re.S)
    return m.group(1).strip() if m else ""


def parse_scenario(path: Path):
    body = path.read_text()
    title = body.splitlines()[0].lstrip("# ").strip()
    crit = []
    for ln in section(body, "Rubric").splitlines():
        if ln.startswith("- "):
            crit.append(ln[2:].strip())
        elif crit and ln.strip():
            crit[-1] = crit[-1] + " " + ln.strip()
    criteria = [{"text": c.lstrip("★ ").strip(), "critical": c.startswith("★")} for c in crit]
    if not criteria or not any(c["critical"] for c in criteria):
        raise ValueError(f"{path.name}: no rubric criteria (or no ★ criterion) parsed — fix the scenario file")
    return {"id": path.name[:2], "file": path.name, "title": title, "prompt": section(body, "Prompt"),
            "criteria": criteria, "reference": section(body, "Reference")}


def allowed_misses(n_rest):
    return max(1, (2 * n_rest) // 10)


def apply_pass_rule(criteria, passes):
    crit = [p for c, p in zip(criteria, passes) if c["critical"]]
    rest = [p for c, p in zip(criteria, passes) if not c["critical"]]
    misses = rest.count(False)
    ok = all(crit) and misses <= allowed_misses(len(rest))
    return {"critical": f"{sum(crit)}/{len(crit)}", "rest": f"{sum(rest)}/{len(rest)}", "pass": ok,
            "score": f"★ {sum(crit)}/{len(crit)} · rest {sum(rest)}/{len(rest)} · {'PASS' if ok else 'FAIL'}"}




def grade(sc, trace, workdir: Path, model=None, attempts=2):
    """Grade, retrying once when the grader fails or returns a malformed verdict list.

    A failed attempt is never a pass: after the last attempt its error is returned. Cost of failed
    attempts is not recorded (the CLI reports none when its output cannot be parsed).
    """
    g = None
    for _ in range(max(1, attempts)):
        g = grade_once(sc, trace, workdir, model)
        if not g["error"]:
            return g
    return g

def is_borderline(criteria, passes):
    """True when one or two verdicts decide the outcome: worth grading again.

    Borderline = exactly one critical criterion failed, or the misses among the rest sit at the allowed
    limit or one above it. A clear pass or a clear fail keeps its single grading.
    """
    crit_fails = sum(1 for c, p in zip(criteria, passes) if c["critical"] and not p)
    rest = [p for c, p in zip(criteria, passes) if not c["critical"]]
    misses, limit = rest.count(False), allowed_misses(len(rest))
    return crit_fails == 1 or (crit_fails == 0 and limit <= misses <= limit + 1)


def majority(gradings):
    """Per-criterion majority over several gradings; ties fail (a pass must be earned)."""
    n = len(gradings)
    out = []
    for i in range(len(gradings[0])):
        votes = [g[i] for g in gradings]
        yes = sum(1 for v in votes if v["pass"])
        pick = next((v for v in votes if bool(v["pass"]) == (yes * 2 > n)), votes[0])
        out.append(dict(pick, pass_votes=f"{yes}/{n}"))
    return out

# ---------- running Claude Code ----------

def short_skill(name):
    return (name or "").split(":")[-1]


def parse_stream(lines, project=None):
    """Parse a stream-json transcript. `project` (the scratch project path) limits deliverables to files the
    agent wrote inside its project; their final text is rebuilt from Write/Edit calls, so grading does not
    depend on the scratch folder still existing."""
    out = {"skills": [], "agents": [], "bash": [], "answer": "", "cost_usd": None, "turns": None,
           "duration_s": None, "os_skills_available": None, "error": None, "files": {},
           "tokens": {}, "tool_calls": 0, "files_read": 0}
    prefix = str(project).rstrip("/") + "/" if project else None
    for raw in lines:
        raw = raw.strip()
        if not raw.startswith("{"):
            continue
        try:
            ev = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "system" and ev.get("subtype") == "init":
            out["os_skills_available"] = len(ev.get("skills") or [])
        elif ev.get("type") == "assistant":
            for block in (ev.get("message") or {}).get("content") or []:
                if block.get("type") != "tool_use":
                    continue
                name, inp = block.get("name"), block.get("input") or {}
                out["tool_calls"] += 1
                if name == "Read":
                    out["files_read"] += 1
                if name == "Skill":
                    out["skills"].append(short_skill(inp.get("skill") or inp.get("command")))
                elif name in ("Task", "Agent"):
                    out["agents"].append(inp.get("subagent_type") or "general-purpose")
                elif name == "Bash":
                    out["bash"].append((inp.get("command") or "")[:300])
                elif name in ("Write", "Edit") and prefix and str(inp.get("file_path", "")).startswith(prefix):
                    rel = inp["file_path"][len(prefix):]
                    if ".claude/" in rel or rel.startswith(".claude"):
                        continue
                    if name == "Write":
                        out["files"][rel] = inp.get("content") or ""
                    elif rel in out["files"] and inp.get("old_string") in out["files"][rel]:
                        old, new = inp.get("old_string"), inp.get("new_string") or ""
                        cur = out["files"][rel]
                        out["files"][rel] = cur.replace(old, new) if inp.get("replace_all") else cur.replace(old, new, 1)
        elif ev.get("type") == "result":
            out["answer"] = ev.get("result") or ""
            out["cost_usd"] = ev.get("total_cost_usd")
            out["turns"] = ev.get("num_turns")
            u = ev.get("usage") or {}
            out["tokens"] = {"input": u.get("input_tokens", 0), "cache_write": u.get("cache_creation_input_tokens", 0),
                             "cache_read": u.get("cache_read_input_tokens", 0), "output": u.get("output_tokens", 0)}
            out["duration_s"] = round((ev.get("duration_ms") or 0) / 1000, 1)
            if ev.get("is_error") or ev.get("subtype") not in (None, "success"):
                msg = (ev.get("result") or "").lower()
                if "limit" in msg and ("hit" in msg or "usage" in msg or "reset" in msg):
                    out["error"] = "usage_limit: " + (ev.get("result") or "")[:120]
                elif ev.get("api_error"):
                    out["error"] = f"api_error: {ev.get('api_error')}"
                else:
                    out["error"] = ev.get("subtype") if ev.get("subtype") != "success" else "error"
    return out


KEEP_ENV = {"PATH", "HOME", "USER", "LOGNAME", "SHELL", "LANG", "LC_ALL", "TMPDIR", "TERM",
            "ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CONFIG_DIR", "ANTHROPIC_MODEL",
            "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX"}


def clean_env():
    """Minimal allowlisted environment for a nested `claude -p`: no other tokens (GITHUB_TOKEN, AWS_*, …) for the
    agent under test to read, and none of the parent session's CLAUDE*/ANTHROPIC* variables (host proxy URLs,
    session ids, CLAUDE_CODE_SIMPLE), so the run uses the normal CLI login, as in a terminal."""
    env = {k: v for k, v in os.environ.items() if k in KEEP_ENV}
    env["COMPANY_OS_COMPANY"] = COMPANY
    return env


def preflight():
    """Fail fast, with a fix, when the CLI cannot authenticate (otherwise every trial 'fails')."""
    try:
        p = subprocess.run(["claude", "-p", "Reply with the single word OK", "--output-format", "json", *ISOLATION,
                            "--tools", "", "--max-turns", "1"], capture_output=True, text=True, timeout=180,
                           env=clean_env(), cwd=tempfile.gettempdir(), stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        raise SystemExit("preflight: claude did not answer within 180 s")
    try:
        d = json.loads(p.stdout)
    except json.JSONDecodeError:
        raise SystemExit(f"preflight: claude did not return JSON (exit {p.returncode}): {p.stderr[-300:]}")
    if d.get("is_error"):
        raise SystemExit(f"preflight failed: {d.get('result')} ({d.get('api_error')}). Log the CLI in once in a "
                         "terminal with `claude` then /login (or set CLAUDE_CODE_OAUTH_TOKEN from "
                         "`claude setup-token`), then rerun.")


def run_claude(prompt, cwd: Path, *, model=None, max_turns=None, budget=None, timeout=1500, log=None):
    cmd = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", *ISOLATION,
           "--tools", TOOLS, "--allowedTools", *ALLOWED, "--permission-mode", "acceptEdits"]
    if model:
        cmd += ["--model", model]
    if max_turns:
        cmd += ["--max-turns", str(max_turns)]
    if budget:
        cmd += ["--max-budget-usd", str(budget)]
    try:
        p = subprocess.run(cmd, cwd=cwd, env=clean_env(), capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL)
        stdout, rc, stderr = p.stdout, p.returncode, p.stderr
    except subprocess.TimeoutExpired as e:
        stdout = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        rc, stderr = "timeout", ""
    if log:
        log.write_text(stdout)
    res = parse_stream(stdout.splitlines(), project=cwd)
    if rc != 0 and not res["error"]:
        res["error"] = f"exit {rc}: {stderr.strip()[-300:]}"
    return res


def files_block(trace, limit=60000):
    files = trace.get("files") or {}
    if not files:
        return "(none)"
    parts, used = [], 0
    for rel, text in sorted(files.items()):
        chunk = text[: max(0, limit - used)]
        used += len(chunk)
        parts.append(f"--- {rel} ({len(text)} chars{', truncated' if len(chunk) < len(text) else ''}) ---\n{chunk}")
    return "\n".join(parts)


def grader_prompt(sc, trace):
    rubric = "\n".join(f"{i}. {'[CRITICAL] ' if c['critical'] else ''}{c['text']}"
                       for i, c in enumerate(sc["criteria"]))
    return f"""You are grading an AI agent's answer against a rubric. Be strict and literal.
A criterion passes only if it is visibly satisfied in the ANSWER or the DELIVERABLE FILES (or, for criteria
about running scripts or loading data, in the TRACE). Intentions ("I would...", "next I will...") do not count.
Numbers may differ from the REFERENCE only by rounding or by a stated, reasonable assumption.

SCENARIO PROMPT:
{sc['prompt']}

RUBRIC (index. criterion):
{rubric}

REFERENCE (for the grader only):
{sc['reference'] or '(none)'}

TRACE (tools the agent used):
skills loaded: {trace['skills'] or 'none'}
subagents: {trace['agents'] or 'none'}
shell commands: {json.dumps(trace['bash'][:40])}

ANSWER (final chat reply):
<<<
{trace['answer'][:60000]}
>>>

DELIVERABLE FILES the agent wrote in its project (part of the answer; skills may put the full report here):
{files_block(trace)}

Return one entry per rubric index (0 to {len(sc['criteria']) - 1}) with pass true/false and a
one-sentence evidence quote or reason."""


def grade_once(sc, trace, workdir: Path, model=None):
    gdir = workdir / "_grader"
    gdir.mkdir(exist_ok=True)
    cmd = ["claude", "-p", grader_prompt(sc, trace), "--output-format", "json", *ISOLATION, "--tools", "",
           "--json-schema", json.dumps(GRADER_SCHEMA)]
    if model:
        cmd += ["--model", model]
    p = None
    try:
        p = subprocess.run(cmd, cwd=gdir, capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL,
                           env=clean_env())
        data = json.loads(p.stdout)
        so = data.get("structured_output")
        if so is None:
            m = re.search(r"\{.*\}", data.get("result") or "", re.S)
            so = json.loads(m.group(0)) if m else None
        rows = {r["index"]: r for r in so["criteria"]}
        if len(rows) != len(sc["criteria"]):
            raise ValueError(f"grader returned {len(rows)} verdicts for {len(sc['criteria'])} criteria")
        verdicts = [rows.get(i, {"pass": False, "evidence": "grader omitted this criterion"})
                    for i in range(len(sc["criteria"]))]
        return {"verdicts": verdicts, "grader_cost_usd": data.get("total_cost_usd"), "error": None}
    except Exception as e:  # a grader failure must never look like a pass
        return {"verdicts": None, "error": f"grader failed: {e}; stderr: {(p.stderr[-300:] if p else '')}"}



def grade_stable(sc, trace, workdir: Path, model=None, votes=3):
    """Grade once; if borderline, grade until `votes` gradings and take the per-criterion majority."""
    first = grade(sc, trace, workdir, model)
    if first["error"] or votes <= 1:
        return dict(first, gradings=1)
    passes = [bool(v["pass"]) for v in first["verdicts"]]
    if not is_borderline(sc["criteria"], passes):
        return dict(first, gradings=1)
    runs, cost = [first["verdicts"]], first["grader_cost_usd"] or 0
    for _ in range(votes - 1):
        g = grade(sc, trace, workdir, model)
        if g["error"]:
            continue  # a failed re-grade does not vote
        runs.append(g["verdicts"])
        cost += g["grader_cost_usd"] or 0
    if len(runs) < 2:
        return dict(first, gradings=1)
    return {"verdicts": majority(runs), "grader_cost_usd": cost, "error": None, "gradings": len(runs)}


def graded_fields(sc, g):
    """Row fields from a successful grading (shared by fresh runs and --regrade)."""
    rule = apply_pass_rule(sc["criteria"], [bool(v["pass"]) for v in g["verdicts"]])
    return dict(graded=True, grader_cost_usd=g["grader_cost_usd"], gradings=g.get("gradings", 1),
                score=rule["score"], pass_=rule["pass"],
                verdicts=[{"criterion": c["text"], "critical": c["critical"], "pass": bool(v["pass"]),
                           "votes": v.get("pass_votes"), "evidence": v.get("evidence", "")}
                          for c, v in zip(sc["criteria"], g["verdicts"])])

# ---------- suites ----------

def safe(fn, kind, ident, k_idx, *args):
    """Run one trial; any crash becomes a failing error row instead of aborting the whole run."""
    try:
        return fn(*args)
    except BaseException as e:  # incl. SystemExit from setup_eval and TimeoutExpired
        if isinstance(e, KeyboardInterrupt):
            raise
        row = {"id": ident["id"], "trial": k_idx, "loaded": [], "agents": [], "error": f"crashed: {e!r}"[:300],
               "cost_usd": None}
        if kind == "routing":
            row.update(expect=ident["expect"], **{"pass": False})
        else:
            row.update(title=ident["title"], routing_pass=False, pass_=False, graded=False)
        return row


def scratch(workdir: Path, name, overlay=None):
    """Fresh scratch project; `overlay` = folder of skill folders that replace the installed ones (shadow tests)."""
    t = workdir / name
    setup_eval.build(t, force=True)
    for sk in sorted(Path(overlay).glob("*/SKILL.md")) if overlay else []:
        dst = t / ".claude" / "skills" / sk.parent.name
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(sk.parent, dst)
    return t


def routing_trial(item, k_idx, workdir, args):
    t = scratch(workdir, f"{item['id']}-t{k_idx}", args.skills_overlay)
    tr = run_claude(item["prompt"], t, model=args.model, max_turns=4, budget=args.routing_budget,
                    timeout=600, log=workdir / f"{item['id']}-t{k_idx}.jsonl")
    if not args.keep:
        shutil.rmtree(t, ignore_errors=True)
    return {"id": item["id"], "trial": k_idx, "expect": item["expect"], "loaded": tr["skills"],
            "agents": tr["agents"], "pass": bool(set(tr["skills"]) & set(item["expect"])),
            "cost_usd": tr["cost_usd"], "error": tr["error"], "os_skills_available": tr["os_skills_available"]}


def scenario_trial(sc, expect, k_idx, workdir, args):
    t = scratch(workdir, f"s{sc['id']}-t{k_idx}", args.skills_overlay)
    tr = run_claude(sc["prompt"], t, model=args.model, budget=args.scenario_budget,
                    log=workdir / f"s{sc['id']}-t{k_idx}.jsonl")
    if not args.keep:
        shutil.rmtree(t, ignore_errors=True)
    row = {"id": sc["id"], "title": sc["title"], "trial": k_idx, "expect_skill": expect,
           "loaded": tr["skills"], "agents": tr["agents"], "bash": tr["bash"],
           "routing_pass": bool(set(tr["skills"]) & set(expect)), "cost_usd": tr["cost_usd"],
           "turns": tr["turns"], "duration_s": tr["duration_s"], "error": tr["error"],
           "tokens": tr["tokens"], "tool_calls": tr["tool_calls"], "files_read": tr["files_read"],
           "os_skills_available": tr["os_skills_available"], "answer": tr["answer"], "files": tr["files"],
           "graded": False}
    if tr["error"] or not tr["answer"]:
        row["pass_"] = False
        return row
    if args.no_grade:
        row["pass_"] = None
        return row
    g = grade_stable(sc, tr, workdir, args.grader_model, args.grader_votes)
    if g["error"]:
        row.update(pass_=None, grader_error=g["error"])
        return row
    row.update(graded_fields(sc, g))
    return row


def pass_at_k(rows, key):
    by = {}
    for r in rows:
        by.setdefault(r["id"], []).append(r.get(key))
    return {i: {"pass@k": any(v is True for v in vs), "pass^k": all(v is True for v in vs), "n": len(vs)}
            for i, vs in by.items()}


def write_summary(out: Path, meta, routing_rows, scen_rows):
    k = meta["k"]
    lines = [f"# Eval run {meta['label']} — {meta['date']}", "",
             f"Commit `{meta['commit']}` · model `{meta['model'] or 'default'}` · grader "
             f"`{meta['grader_model'] or 'default'}` · k={k} · harness `scripts/run_evals.py` "
             "(isolated: project settings only, no MCP servers)", ""]
    ok = True
    if routing_rows:
        agg = pass_at_k(routing_rows, "pass")
        n_ok = sum(v["pass@k"] for v in agg.values())
        ok &= n_ok == len(agg)
        lines += ["## Routing (code-graded)", "",
                  f"pass@{k}: **{n_ok}/{len(agg)}** · pass^{k}: {sum(v['pass^k'] for v in agg.values())}/{len(agg)}",
                  "", "| Prompt | Expected | Loaded (per trial) | Result |", "|---|---|---|---|"]
        for i in sorted(agg):
            rs = sorted((r for r in routing_rows if r["id"] == i), key=lambda r: r["trial"])
            loaded = " / ".join(", ".join(r["loaded"]) or (f"error: {r['error']}" if r["error"] else "none")
                                for r in rs)
            lines.append(f"| {i} | {', '.join(rs[0]['expect'])} | {loaded} | "
                         f"{'PASS' if agg[i]['pass@k'] else 'FAIL'} |")
        lines.append("")
    if scen_rows:
        agg = pass_at_k(scen_rows, "pass_")
        n_ok = sum(v["pass@k"] for v in agg.values())
        ok &= n_ok == len(agg)
        lines += ["## Judgment scenarios (model-graded rubric, pass rule applied in code)", "",
                  f"pass@{k}: **{n_ok}/{len(agg)}** · pass^{k}: {sum(v['pass^k'] for v in agg.values())}/{len(agg)}",
                  "", "| Scenario | Trial | Score | Routed | Skills loaded | Cost $ | Misses |",
                  "|---|---|---|---|---|---|---|"]
        for r in sorted(scen_rows, key=lambda r: (r["id"], r["trial"])):
            misses = "; ".join(("★ " if v["critical"] else "") + v["criterion"][:70]
                               for v in r.get("verdicts") or [] if not v["pass"])
            score = r.get("score") or r.get("grader_error") or r.get("error") or "not graded"
            if r.get("gradings", 1) > 1:
                score += f" (majority of {r['gradings']} gradings)"
            cost = (r.get("cost_usd") or 0) + (r.get("grader_cost_usd") or 0)
            lines.append(f"| {r['title']} | {r['trial']} | {score} | {'yes' if r['routing_pass'] else 'NO'} | "
                         f"{', '.join(r['loaded']) or 'none'} | {cost:.2f} | {misses or '—'} |")
        lines.append("")
    lines += [f"**Overall: {'PASS' if ok else 'FAIL'}**", "",
              "Model grading is a judgment call by Claude: spot-check failures and borderline passes by hand "
              "against the rubric before changing skills."]
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    return ok


def regrade(a, s_items, routing):
    """Grade again from saved transcripts (no agent re-run): used after a grader/harness fix."""
    if not a.workdir:
        raise SystemExit("--regrade needs --workdir (the run's scratch folder with s<id>-t<k>.jsonl)")
    prev = json.loads((a.regrade / "results.json").read_text())
    rows = []
    for old in prev["scenarios"]:
        sc = next((s for s in s_items if s["id"] == old["id"]), None)
        log = a.workdir / f"s{old['id']}-t{old['trial']}.jsonl"
        if sc is None or not log.exists():
            continue
        proj = a.workdir / f"s{old['id']}-t{old['trial']}"
        tr = parse_stream(log.read_text().splitlines(), project=proj.resolve())
        row = dict(old, files=tr["files"], answer=tr["answer"], regraded=True)
        g = grade_stable(sc, tr, a.workdir, a.grader_model, a.grader_votes)
        if g["error"]:
            row.update(pass_=None, grader_error=g["error"], graded=False)
        else:
            row.update(graded_fields(sc, g))
        print(f"[regrade] {row['id']}: {row.get('score') or row.get('grader_error')}", flush=True)
        rows.append(row)
    out = a.out or a.regrade.parent / (a.regrade.name + "-regraded")
    out.mkdir(parents=True, exist_ok=True)
    meta = dict(prev["meta"], label=prev["meta"]["label"] + " (regraded)", grader_model=a.grader_model)
    (out / "results.json").write_text(json.dumps({"meta": meta, "routing": [], "scenarios": rows}, indent=1,
                                                 ensure_ascii=False))
    ok = write_summary(out, meta, [], rows) and len(rows) == len(prev["scenarios"])
    print((out / "summary.md").read_text())
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--suite", choices=["routing", "scenarios", "all"], default="all")
    ap.add_argument("--only", default="", help="comma-separated ids, e.g. 01,06 or r03,r05")
    ap.add_argument("--k", type=int, default=1, help="trials per item (pass@k and pass^k)")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--model")
    ap.add_argument("--grader-model")
    ap.add_argument("--skills-overlay", type=Path,
                    help="folder of skill folders that replace the installed ones in every scratch project")
    ap.add_argument("--grader-votes", type=int, default=3,
                    help="gradings for a borderline scenario result (per-criterion majority); 1 = grade once")
    ap.add_argument("--label", default="run")
    ap.add_argument("--workdir", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--scenario-budget", type=float, default=3.0)
    ap.add_argument("--routing-budget", type=float, default=0.6)
    ap.add_argument("--no-grade", action="store_true")
    ap.add_argument("--keep", action="store_true", help="keep scratch projects")
    ap.add_argument("--dry-run", action="store_true", help="list what would run; call nothing")
    ap.add_argument("--regrade", type=Path, metavar="RUN_DIR",
                    help="re-grade a finished scenario run from its transcripts (needs --workdir of that run)")
    a = ap.parse_args(argv)

    only = {x.strip() for x in a.only.split(",") if x.strip()}
    routing = json.loads((ROOT / "evals/routing.json").read_text())
    scen = [parse_scenario(p) for p in sorted((ROOT / "evals/scenarios").glob("*.md"))]
    r_items = [p for p in routing["prompts"] if not only or p["id"] in only] if a.suite in ("routing", "all") else []
    s_items = [s for s in scen if not only or s["id"] in only] if a.suite in ("scenarios", "all") else []
    if a.k < 1:
        raise SystemExit("--k must be >= 1")
    if a.grader_votes < 1:
        raise SystemExit("--grader-votes must be >= 1")
    if not r_items and not s_items:
        raise SystemExit(f"nothing selected (suite={a.suite}, only={sorted(only) or 'all'})")
    if a.dry_run:
        for p in r_items:
            print(f"routing {p['id']}: expect {p['expect']} :: {p['prompt'][:70]}")
        for s in s_items:
            n_c = sum(c["critical"] for c in s["criteria"])
            print(f"scenario {s['id']}: {len(s['criteria'])} criteria ({n_c} ★), expect "
                  f"{routing['scenarios'].get(s['id'])} :: {s['prompt'][:70]}")
        return 0
    if not shutil.which("claude"):
        raise SystemExit("claude CLI not found on PATH")
    preflight()

    if a.regrade:
        return regrade(a, s_items, routing)
    date = dt.date.today().isoformat()
    out = a.out or ROOT / "evals" / "runs" / f"{date}-{a.label}"
    out.mkdir(parents=True, exist_ok=True)
    workdir = (a.workdir or Path.home() / ".cache" / "aios-evals" / dt.datetime.now().strftime("%Y%m%d-%H%M%S")).resolve()
    tmp_roots = {Path(tempfile.gettempdir()).resolve(), Path("/tmp").resolve(), Path("/private/tmp")}
    if any(workdir == t or t in workdir.parents for t in tmp_roots):
        raise SystemExit(f"--workdir {workdir} is in the temp folder, where Claude Code skips the project CLAUDE.md "
                         "(the routing guide); use a folder under your home directory")
    workdir.mkdir(parents=True, exist_ok=True)
    print(f"workdir: {workdir}\nresults: {out}", flush=True)

    r_rows, s_rows = [], []
    with cf.ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
        futs = {}
        for p in r_items:
            for k in range(1, a.k + 1):
                futs[ex.submit(safe, routing_trial, "routing", p, k, p, k, workdir, a)] = "routing"
        for s in s_items:
            for k in range(1, a.k + 1):
                futs[ex.submit(safe, scenario_trial, "scenario", s, k, s, routing["scenarios"].get(s["id"], []),
                               k, workdir, a)] = "scenario"
        stopped = False
        for fut in cf.as_completed(futs):
            if fut.cancelled():
                continue
            kind, row = futs[fut], fut.result()
            if str(row.get("error") or "").startswith("usage_limit") and not stopped:
                stopped = True
                n = sum(f.cancel() for f in futs)
                print(f"USAGE LIMIT reached — cancelled {n} queued trial(s); results are INCOMPLETE", flush=True)
            (r_rows if kind == "routing" else s_rows).append(row)
            verdict = row.get("pass", row.get("pass_"))
            tag = {True: "PASS", False: "FAIL"}.get(verdict, "UNGRADED")
            print(f"[{kind}] {row['id']} t{row['trial']}: {tag} loaded={row['loaded']} "
                  f"{row.get('score', '')} {row.get('error') or row.get('grader_error') or ''}", flush=True)

    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                            text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout
    meta = {"label": a.label, "date": date, "commit": commit + ("+uncommitted" if dirty.strip() else ""),
            "model": a.model, "grader_model": a.grader_model, "k": a.k,
            "skills_overlay": str(a.skills_overlay) if a.skills_overlay else None}
    (out / "results.json").write_text(json.dumps({"meta": meta, "routing": r_rows, "scenarios": s_rows},
                                                 indent=1, ensure_ascii=False))
    ok = write_summary(out, meta, r_rows, s_rows)
    if any(str(r.get("error") or "").startswith("usage_limit") for r in r_rows + s_rows):
        with open(out / "summary.md", "a") as f:
            f.write("\n**INCOMPLETE: the Claude usage limit stopped this run; usage_limit rows are not real "
                    "failures. Rerun the affected items after the limit resets.**\n")
        ok = False
    expected_rows = (len(r_items) + len(s_items)) * a.k
    if len(r_rows) + len(s_rows) != expected_rows:
        print(f"FAIL: {len(r_rows) + len(s_rows)} results for {expected_rows} expected trials")
        ok = False
    print((out / "summary.md").read_text())
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
