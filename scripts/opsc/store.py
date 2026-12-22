"""Ops folder, configuration, hash-chained event log and agent registry (stdlib only)."""
import fcntl
import hashlib
import json
import os
import re
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
GENESIS = "0" * 64
LEVELS = ["A0", "A1", "A2", "A3", "A4"]
STATUSES = ["active", "paused", "probation", "quarantined", "retired"]


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def ops_dir(arg=None, cwd=None):
    """Resolve the ops folder, or None when the command centre is not enabled here.

    With COMPANY_OS_COMPANY the folder is companies/<slug>/ops under the project: $CLAUDE_PROJECT_DIR when
    Claude Code sets it, else the nearest of cwd and its parents that has one. A `cd` inside a session must
    never move it (that would switch the gate off).
    """
    if arg:
        return Path(arg)
    if os.environ.get("COMPANY_OS_OPS"):
        return Path(os.environ["COMPANY_OS_OPS"])
    slug = os.environ.get("COMPANY_OS_COMPANY", "")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
        return None
    rel = Path("companies") / slug / "ops"
    if os.environ.get("CLAUDE_PROJECT_DIR"):
        return Path(os.environ["CLAUDE_PROJECT_DIR"]) / rel
    start = Path(cwd or Path.cwd()).resolve()
    for d in (start, *start.parents):
        if (d / rel).is_dir():
            return d / rel
    return start / rel


def deep_merge(base, over):
    out = dict(base)
    for k, v in (over or {}).items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_config(ops: Path):
    defaults = json.loads((ROOT / "catalog" / "ops-defaults.json").read_text(encoding="utf-8"))
    p = ops / "config.json"
    over = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
    return deep_merge(defaults, over)


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


@contextmanager
def locked(ops: Path, name=".lock"):
    """Exclusive lock. Use different names for different files: the same name must not be nested."""
    ops.mkdir(parents=True, exist_ok=True)
    with open(ops / name, "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lk, fcntl.LOCK_UN)


def _digest(rec):
    body = {k: v for k, v in rec.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _parse(line):
    try:
        r = json.loads(line)
    except ValueError:
        return None
    return r if isinstance(r, dict) and "seq" in r and "hash" in r else None


def _tail(path: Path):
    """(seq, hash, ends_with_newline) of the last valid record, reading from the end of the file.

    A torn last line (crash mid-write) is skipped, not fatal; verify_chain reports it.
    """
    if not path.is_file() or path.stat().st_size == 0:
        return 0, GENESIS, True
    with path.open("rb") as f:
        f.seek(0, 2)
        size = f.tell()
        f.seek(size - 1)
        ends_nl = f.read(1) == b"\n"
        window = 65536
        while True:
            f.seek(max(0, size - window))
            lines = f.read().splitlines()
            if size - window > 0:
                lines = lines[1:]  # first line may be cut by the window
            for line in reversed(lines):
                rec = _parse(line)
                if rec:
                    return rec["seq"], rec["hash"], ends_nl
            if window >= size:
                return 0, GENESIS, ends_nl
            window *= 4


def append(ops: Path, type_, **fields):
    """Append one event to the chain and return it. Fields with None values are dropped."""
    with locked(ops):
        path = ops / "events.jsonl"
        seq, prev, ends_nl = _tail(path)
        rec = {"seq": seq + 1, "ts": fields.pop("ts", None) or now_iso(), "type": type_,
               **{k: v for k, v in fields.items() if v is not None}, "prev": prev}
        rec["hash"] = _digest(rec)
        with path.open("a", encoding="utf-8") as f:
            f.write(("" if ends_nl else "\n") + json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def events(ops: Path, since=None, types=None):
    path = ops / "events.jsonl"
    if not path.is_file():
        return []
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        r = _parse(line) if line.strip() else None
        if r is None:  # torn or foreign line: skipped here, reported by verify_chain
            continue
        if since and r["ts"] < since:
            continue
        if types and r["type"] not in types:
            continue
        out.append(r)
    return out


def verify_chain(ops: Path):
    """(ok, problems): every record's hash matches its content and links to the previous one."""
    problems, prev, seq = [], GENESIS, 0
    path = ops / "events.jsonl"
    if not path.is_file():
        return True, []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        r = _parse(line)
        if r is None:
            problems.append(f"line {n}: not a valid record")
            continue
        if r.get("prev") != prev:
            problems.append(f"line {n} (seq {r.get('seq')}): broken link to previous record")
        if r.get("hash") != _digest(r):
            problems.append(f"line {n} (seq {r.get('seq')}): content changed after it was written")
        if r.get("seq") != seq + 1:
            problems.append(f"line {n}: sequence jumps from {seq} to {r.get('seq')}")
        prev, seq = r.get("hash"), r.get("seq", seq + 1)
    return not problems, problems


def anchor_file(path=None):
    return Path(path or os.environ.get("COMPANY_OS_ANCHORS") or Path.home() / ".company-os" / "anchors.log")


def anchor(ops: Path, path=None):
    """Record the chain head (seq, hash) outside the project. A later rewrite or truncation then fails the check."""
    seq, h, _ = _tail(ops / "events.jsonl")
    f = anchor_file(path)
    f.parent.mkdir(parents=True, exist_ok=True)
    rec = {"ts": now_iso(), "ops": str(Path(ops).resolve()), "seq": seq, "hash": h}
    with f.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")
    return rec


def check_anchors(ops: Path, path=None):
    """Problems where the log no longer contains an anchored (seq, hash)."""
    f = anchor_file(path)
    if not f.is_file():
        return []
    have = {}
    p = ops / "events.jsonl"
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines() if p.is_file() else []:
        r = _parse(line)
        if r:
            have[r["seq"]] = r["hash"]
    me, problems = str(Path(ops).resolve()), []
    for line in f.read_text(encoding="utf-8").splitlines():
        try:
            a = json.loads(line)
        except ValueError:
            continue
        if a.get("ops") == me and a.get("seq") and have.get(a["seq"]) != a["hash"]:
            problems.append(f"anchor from {a['ts']}: record {a['seq']} is missing or was rewritten")
    return problems


# ---------- agent registry ----------

def agent_catalog():
    cat = json.loads((ROOT / "catalog" / "agents.json").read_text(encoding="utf-8"))["agents"]
    return {a["name"]: a for a in cat}


def registry(ops: Path, cfg=None):
    """Registry merged with the catalog: every catalog agent appears with its default level."""
    from . import policy
    cfg = cfg or load_config(ops)
    p = ops / "registry.json"
    reg = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {"agents": {}}
    for name, a in agent_catalog().items():
        if name not in reg["agents"]:
            reg["agents"][name] = {"status": "active", "level": policy.default_level(a, cfg),
                                   "department": a["department"], "source": "catalog default"}
    return reg


def save_registry(ops: Path, reg):
    write_json(ops / "registry.json", reg)


@contextmanager
def registry_txn(ops: Path, cfg=None):
    """Read, change and save the registry under a lock (no lost updates between parallel writers)."""
    with locked(ops, ".registry.lock"):
        reg = registry(ops, cfg)
        yield reg
        save_registry(ops, reg)


def short_agent(agent_type):
    """'company-os:sales-strategist' -> 'sales-strategist'; None/'' -> 'main' (the human's own session).

    A subagent can never become 'main' by its name: 'x:main' or 'main' as an agent type maps to 'agent:main'.
    """
    if not agent_type:
        return "main"
    name = agent_type.split(":")[-1].strip().lower()
    return "agent:main" if name in ("", "main") else name
