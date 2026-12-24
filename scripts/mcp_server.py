#!/usr/bin/env python3
"""AI Company OS as an MCP server (stdio, stdlib only).

Lets any MCP client (Claude Desktop, Claude Code, Cursor, VS Code, other agents) use the OS without the
Claude Code plugin: find and read skills, load agent roles, plan workflows with their approval gates, and
search or add notes in a company memory store.

Run:    python3 scripts/mcp_server.py            (speaks MCP JSON-RPC on stdin/stdout; logs go to stderr)
Env:    COMPANY_OS_MEMORY   absolute path of a company memory store (for the memory_* tools)
        COMPANY_OS_COMPANY  or a company slug: the store is then <repo>/companies/<slug>/memory
        COMPANY_OS_MCP_READONLY=1   hide memory_add (the server then never writes)

Setup for each client: docs/operating-guide/mcp-server.md
"""
import importlib.util
import json
import math
import os
import re
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_catalog import frontmatter  # noqa: E402
import orchestrate  # noqa: E402

def _version():
    try:
        return json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        return "0.0.0"


SERVER = {"name": "company-os", "title": "AI Company OS", "version": _version()}
PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")
MAX_TEXT = 60000
TEXT_SUFFIXES = {".md", ".txt", ".json", ".csv", ".py", ".yaml", ".yml"}
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,80}$")
NOTE_TYPES = ["action", "decision", "entity", "incident", "lesson", "meeting", "metric"]


class ToolError(Exception):
    """A tool failed on its input: reported to the client as a tool result with isError."""


class RpcError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def log(*a):
    print("[company-os mcp]", *a, file=sys.stderr, flush=True)


# ---------- catalog ----------

_cache = {}


def catalog(name):
    if name not in _cache:
        _cache[name] = json.loads((ROOT / "catalog" / f"{name}.json").read_text(encoding="utf-8"))
    return _cache[name]


def skills():
    return {s["name"]: s for s in catalog("skills")["skills"]}


def agents():
    return {a["name"]: a for a in catalog("agents")["agents"]}


def words(text):
    return re.findall(r"[a-z0-9]+", str(text or "").lower())


def clip(text, n=MAX_TEXT):
    return text if len(text) <= n else text[:n] + f"\n\n[... cut at {n} characters]"


def need_name(args, key="name"):
    v = args.get(key)
    if not isinstance(v, str) or not NAME_RE.match(v):
        raise ToolError(f"'{key}' must be a lowercase name like 'cash-flow-forecast'")
    return v


def need_text(args, key):
    v = args.get(key)
    if not isinstance(v, str) or not v.strip():
        raise ToolError(f"'{key}' is required")
    return v.strip()


def bounded(args, key, default, hi):
    v = args.get(key, default)
    if v is None:
        v = default
    if isinstance(v, bool) or not isinstance(v, int):
        raise ToolError(f"'{key}' must be a whole number")
    return max(1, min(v, hi))


# ---------- tools ----------

STOP = set("a an and the to of for in on with by or is are be as at from it this that use when user users "
           "whenever asks wants your you my our we i".split())


def terms(text):
    return {w[:-1] if len(w) > 4 and w.endswith("s") else w for w in words(text) if w not in STOP}


def find_skills(args):
    q = terms(args.get("query"))
    dept = args.get("department")
    limit = bounded(args, "limit", 10, 50)
    docs = {n: (terms(n.replace("-", " ")), terms(s.get("description"))) for n, s in skills().items()}
    df = {}
    for name_t, desc_t in docs.values():
        for t in name_t | desc_t:
            df[t] = df.get(t, 0) + 1
    idf = {t: math.log(1 + len(docs) / c) for t, c in df.items()}
    rows = []
    for s in skills().values():
        if dept and s["department"] != dept:
            continue
        name_t, desc_t = docs[s["name"]]
        in_name = {t for t in q if any(n == t or (len(t) > 4 and n.startswith(t)) for n in name_t)}
        score = (sum(3 * idf.get(t, 1.0) for t in in_name)
                 + sum(idf.get(t, 0) for t in (q & desc_t) - in_name)) if q else 1
        if score:
            rows.append((-score, s["name"], s))
    rows.sort(key=lambda r: (r[0], r[1]))
    out = [{"name": s["name"], "department": s["department"], "description": s.get("description", "")[:300]}
           for _, _, s in rows[:limit]]
    return {"count": len(out), "skills": out,
            "departments": sorted({s["department"] for s in skills().values()})}


def skill_files(folder):
    return [str(p.relative_to(folder)) for p in sorted(folder.rglob("*"))
            if p.is_file() and not p.is_symlink() and p.suffix in TEXT_SUFFIXES and p.name != "SKILL.md"]


def get_skill(args):
    name = need_name(args)
    s = skills().get(name)
    if not s:
        raise ToolError(f"no skill named {name!r}; use find_skills")
    folder = (ROOT / s["path"]).resolve()
    rel = args.get("file")
    if rel:
        target = (folder / str(rel)).resolve()
        if folder not in target.parents or not target.is_file() or target.suffix not in TEXT_SUFFIXES:
            raise ToolError(f"{rel!r} is not a text file of skill {name}; files: {skill_files(folder)}")
        return clip(target.read_text(encoding="utf-8", errors="replace"))
    body = (folder / "SKILL.md").read_text(encoding="utf-8", errors="replace")
    files = skill_files(folder)
    more = ("\n\n---\nMore files in this skill (read one with get_skill and file=...): " + ", ".join(files)
            if files else "")
    return clip(body + more)


def list_agents(args):
    dept = args.get("department")
    return {"agents": [{"name": a["name"], "department": a["department"],
                        "description": a.get("description", "")[:300]}
                       for a in agents().values() if not dept or a["department"] == dept]}


def agent_text(name):
    a = agents().get(name)
    if not a:
        raise ToolError(f"no agent named {name!r}; use list_agents")
    text = (ROOT / a["path"]).read_text(encoding="utf-8", errors="replace")
    body = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.S).strip()
    return a, frontmatter(text), body


def get_agent(args):
    a, fm, body = agent_text(need_name(args))
    return clip(f"# Agent: {a['name']} ({a['department']})\n{fm.get('description', '')}\n\n{body}")


def list_workflows(args):
    return {"workflows": [{"id": wid, "category": wf["category"], "name": wf["name"],
                           "triggers": wf.get("triggers", [])[:4]}
                          for wid, wf in orchestrate.load_workflows().items()]}


def plan_workflow(args):
    objective = need_text(args, "objective")[:500]
    wid = args.get("workflow_id")
    if wid is not None and wid not in orchestrate.load_workflows():
        raise ToolError(f"no workflow {wid!r}; use list_workflows")
    return orchestrate.build_plan(objective, wid)


_memory = None


def memory_mod():
    global _memory
    if _memory is None:
        spec = importlib.util.spec_from_file_location(
            "company_memory", ROOT / "skills/shared/company-memory/scripts/memory.py")
        _memory = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_memory)
    return _memory


def memory_store():
    if os.environ.get("COMPANY_OS_MEMORY"):
        return Path(os.environ["COMPANY_OS_MEMORY"]).expanduser()
    slug = os.environ.get("COMPANY_OS_COMPANY")
    if slug and NAME_RE.match(slug):
        return ROOT / "companies" / slug / "memory"
    raise ToolError("no memory store: set COMPANY_OS_MEMORY (absolute path) or COMPANY_OS_COMPANY in the "
                    "server's env (see docs/operating-guide/mcp-server.md)")


def memory_search(args):
    query = need_text(args, "query")
    m, store = memory_mod(), memory_store()
    notes = m.load(store)
    if args.get("mode") == "context":
        return m.context(notes, query, k=4)["text"] or "No matching notes."
    hits = m.rank(notes, query, k=bounded(args, "k", 5, 20), type_=args.get("type"))
    return "\n".join(f"{m.summary_line(notes[h])}\n  {m.snippet(notes[h])}" for h in hits) or "No matching notes."


def memory_add(args):
    m, store = memory_mod(), memory_store()
    opt = lambda k: (str(args[k]) if args.get(k) is not None else None)  # noqa: E731
    a = types.SimpleNamespace(type=opt("type"), title=opt("title") or "", body=opt("body") or "",
                              owner=opt("owner"), due=opt("due"), links=opt("links"), tags=opt("tags"),
                              source=opt("source") or "mcp", status=opt("status"), date=None)
    try:
        nid = m.add(store, a)
    except SystemExit as e:  # memory.py reports bad input this way
        raise ToolError(str(e))
    return f"Saved note {nid}"


def _p(**props):
    return props


STR = {"type": "string"}
NOTE_TYPE = {"type": "string", "enum": NOTE_TYPES}
# name: (function, description, properties, required, read_only)
TOOLS = {
    "find_skills": (find_skills, "Find AI Company OS skills (playbooks for business tasks) by keywords and/or "
                    "department. Returns names and short descriptions; read one with get_skill.",
                    _p(query={"type": "string", "description": "Keywords, e.g. 'cash flow forecast'"},
                       department={"type": "string", "description": "e.g. finance, sales, operations"},
                       limit={"type": "integer", "minimum": 1, "maximum": 50}), [], True),
    "get_skill": (get_skill, "Read a skill's instructions (SKILL.md), or one of its reference files, and follow "
                  "them to do the task.",
                  _p(name=STR, file={"type": "string",
                                     "description": "Optional file inside the skill, e.g. references/x.md"}),
                  ["name"], True),
    "list_agents": (list_agents, "List the OS's specialist agent roles (finance lead, sales strategist, ...).",
                    _p(department=STR), [], True),
    "get_agent": (get_agent, "Read an agent role's full instructions, to act as that specialist.",
                  _p(name=STR), ["name"], True),
    "list_workflows": (list_workflows, "List multi-step business workflows (business plan, product launch, ...).",
                       _p(), [], True),
    "plan_workflow": (plan_workflow, "Turn a business objective into a checked plan: the matching workflow, its "
                      "steps in dependency waves with their agent and skills, and the human approval gates.",
                      _p(objective=STR, workflow_id={"type": "string", "description": "Optional, from list_workflows"}),
                      ["objective"], True),
    "memory_search": (memory_search, "Search the company's memory (decisions, actions, incidents, lessons, ...). "
                      "mode=context returns the best notes with linked notes and open items.",
                      _p(query=STR, k={"type": "integer", "minimum": 1, "maximum": 20}, type=NOTE_TYPE,
                         mode={"type": "string", "enum": ["list", "context"]}), ["query"], True),
    "memory_add": (memory_add, "Save a note in the company's memory. Actions need owner and due (YYYY-MM-DD); "
                   "decisions and incidents need owner. Notes that look like secrets are refused.",
                   _p(type=NOTE_TYPE, title=STR, body=STR, owner=STR, due=STR, status=STR,
                      tags={"type": "string", "description": "comma-separated"},
                      links={"type": "string", "description": "comma-separated note ids or titles"}),
                   ["type", "title"], False),
}


def enabled_tools():
    ro = os.environ.get("COMPANY_OS_MCP_READONLY") == "1"
    return {k: v for k, v in TOOLS.items() if v[4] or not ro}


def tool_list():
    return [{"name": name, "description": desc,
             "inputSchema": {"type": "object", "properties": props, "required": req},
             "annotations": {"readOnlyHint": ro, "destructiveHint": False, "idempotentHint": ro,
                             "openWorldHint": False}}
            for name, (_, desc, props, req, ro) in enabled_tools().items()]


def call_tool(params):
    name, args = params.get("name"), params.get("arguments")
    args = {} if args is None else args
    tool = enabled_tools().get(name)
    if not tool:
        raise RpcError(-32602, f"unknown tool {name!r}")
    if not isinstance(args, dict):
        raise RpcError(-32602, "arguments must be an object")
    try:
        result = tool[0](args)
    except ToolError as e:
        return {"content": [{"type": "text", "text": str(e)}], "isError": True}
    text = result if isinstance(result, str) else json.dumps(result, indent=1, ensure_ascii=False)
    return {"content": [{"type": "text", "text": text}], "isError": False}


# ---------- prompts: one per agent role ----------

def prompt_list():
    return [{"name": a["name"], "description": a.get("description", "")[:300],
             "arguments": [{"name": "task", "description": "What you want this specialist to do",
                            "required": False}]}
            for a in agents().values()]


def get_prompt(params):
    name = params.get("name")
    if not isinstance(name, str) or name not in agents():
        raise RpcError(-32602, f"unknown prompt {name!r}")
    _, fm, body = agent_text(name)
    task = str((params.get("arguments") or {}).get("task") or "").strip()
    text = (f"Act as the AI Company OS agent '{name}'. Its instructions follow; skills it mentions can be read "
            f"with the get_skill tool.\n\n{body}")
    if task:
        text += f"\n\n---\nTask: {task}"
    return {"description": fm.get("description", "")[:300],
            "messages": [{"role": "user", "content": {"type": "text", "text": clip(text)}}]}


# ---------- JSON-RPC over stdio ----------

def initialize(params):
    asked = params.get("protocolVersion")
    return {"protocolVersion": asked if asked in PROTOCOLS else PROTOCOLS[0],
            "capabilities": {"tools": {"listChanged": False}, "prompts": {"listChanged": False}},
            "serverInfo": SERVER,
            "instructions": "AI Company OS: business skills, specialist agent roles and workflows. Start with "
                            "find_skills or plan_workflow, then read a skill with get_skill and follow it. Steps "
                            "marked requires_approval need the human's OK before you act."}


METHODS = {
    "initialize": initialize,
    "ping": lambda p: {},
    "tools/list": lambda p: {"tools": tool_list()},
    "tools/call": call_tool,
    "prompts/list": lambda p: {"prompts": prompt_list()},
    "prompts/get": get_prompt,
}


def handle(msg):
    """One JSON-RPC message in, its response out (None for notifications and for responses sent to us)."""
    if isinstance(msg, dict) and "method" not in msg and ("result" in msg or "error" in msg):
        return None  # a response; this server sends no requests
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "invalid request"}}
    is_note, mid = "id" not in msg, msg.get("id")
    try:
        fn = METHODS.get(msg["method"])
        if fn is None:
            raise RpcError(-32601, f"method not found: {msg['method']}")
        params = msg.get("params") or {}
        if not isinstance(params, dict):
            raise RpcError(-32602, "params must be an object")
        result = fn(params)
    except RpcError as e:
        return None if is_note else {"jsonrpc": "2.0", "id": mid, "error": {"code": e.code, "message": str(e)}}
    except Exception as e:  # one bad request must not stop the server
        log("internal error:", type(e).__name__, e)
        return None if is_note else {"jsonrpc": "2.0", "id": mid,
                                     "error": {"code": -32603, "message": "internal error"}}
    return None if is_note else {"jsonrpc": "2.0", "id": mid, "result": result}


def serve(inp=None, out=None):
    inp, out = inp or sys.stdin, out or sys.stdout
    log(f"ready: {len(skills())} skills, {len(agents())} agents")
    for line in inp:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            resp = handle(msg)
        if resp is not None:
            out.write(json.dumps(resp, ensure_ascii=False) + "\n")
            out.flush()


if __name__ == "__main__":
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
        sys.exit(0)
    serve()
