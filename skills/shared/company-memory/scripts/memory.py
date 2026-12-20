#!/usr/bin/env python3
"""Company memory for the AI Company OS: linked markdown notes + retrieval (stdlib only).

Every decision, action, incident, entity (product, supplier, customer, channel), metric snapshot, meeting and
lesson is one small markdown note with a short header and [[links]] to other notes. Sessions do not remember
each other; this store does. Agents recall before answering and record after deciding.

Retrieval (RAG) without a vector database:
  search   BM25 over title + tags + body, with a recency boost and a bonus for open items
  context  the top hits PLUS the notes they link to and the notes that link to them (1 hop), packed into a
           character budget, so an agent reads ~2 KB instead of the whole store
  graph    writes index.json (links and backlinks); if the `graphify` CLI is installed it also builds
           graphify-out/graph.json (no LLM needed for markdown) for `graphify query/path/explain`

Store location (first that applies): --store, $COMPANY_OS_MEMORY, ./companies/$COMPANY_OS_COMPANY/memory.

Usage:
  memory.py add --type decision --title "No December discount" --body "..." [--owner X] [--due YYYY-MM-DD]
                [--links sku-a,margin-floor] [--tags pricing] [--source path] [--status open]
  memory.py update <id> [--status done|open|superseded|cancelled] [--note "..."] [--superseded-by <id>]
  memory.py list [--type action] [--status open] [--overdue]
  memory.py search "<query>" [-k 5] [--type decision]
  memory.py context "<topic>" [-k 4] [--max-chars 2500]
  memory.py brief [--max-chars 1200]          open/overdue actions, open incidents, recent decisions
  memory.py graph                              rebuild index.json (+ graphify graph if available)
  memory.py check                              broken links, missing fields, stale open items
  memory.py init                               create the store folders
Add --json to search/list/context/brief/check for machine-readable output.
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

TYPES = {
    "decision": "decisions", "action": "actions", "incident": "incidents", "entity": "entities",
    "metric": "metrics", "meeting": "meetings", "lesson": "lessons",
}
STATUSES = {"open", "done", "superseded", "cancelled", "active"}
DEFAULT_STATUS = {"action": "open", "incident": "open", "decision": "active", "entity": "active",
                  "metric": "active", "meeting": "done", "lesson": "active"}
REQUIRED = {"action": ["owner", "due"], "decision": ["owner"], "incident": ["owner"]}
HEADER_KEYS = ["id", "type", "title", "date", "status", "owner", "due", "tags", "links", "source",
               "superseded_by"]
LINK = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]")
TOKEN = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*")
STOP = set("""a an and are as at be but by for from has have how i if in into is it its of on or our so that the
their them then there these this to was we were what when which who why will with you your do does did not no
yes can should would could about after before over under than""".split())
SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|"
                    r"(?i:password|api[_-]?key|secret)\s*[:=]\s*\S{6,})")
MAX_BODY = 8000


# ---------- store ----------

def store_path(arg):
    if arg:
        return Path(arg).expanduser()
    if os.environ.get("COMPANY_OS_MEMORY"):
        return Path(os.environ["COMPANY_OS_MEMORY"]).expanduser()
    slug = os.environ.get("COMPANY_OS_COMPANY")
    if slug and re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
        return Path("companies") / slug / "memory"
    raise SystemExit("no memory store: pass --store, set COMPANY_OS_MEMORY, or set COMPANY_OS_COMPANY "
                     "(store = ./companies/<slug>/memory)")


def slugify(text, n=48):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (s[:n].rstrip("-")) or "note"


def today():
    return dt.date.today().isoformat()


def parse_note(path: Path):
    text = path.read_text(encoding="utf-8", errors="replace")
    meta, body = {}, text
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            for ln in text[4:end].splitlines():
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    meta[k.strip()] = v.strip()
            body = text[end + 4:].lstrip("\n")
    for k in ("tags", "links"):
        meta[k] = [x.strip() for x in meta.get(k, "").split(",") if x.strip()]
    meta.setdefault("id", path.stem)
    meta.setdefault("title", path.stem)
    meta["path"] = str(path)
    meta["body"] = body
    meta["links"] = sorted(set(meta["links"]) | {m.group(1).strip() for m in LINK.finditer(LINKS_LINE.sub("", body))})
    return meta


LINKS_LINE = re.compile(r"\n*^Links: .*$", re.M)


def render_note(meta, body):
    """Header + body. Header links are repeated as a `Links: [[id]]` body line so graph tools that read
    only body wikilinks (graphify) see every edge."""
    body = LINKS_LINE.sub("", body.rstrip())
    if meta.get("links"):
        body += "\n\nLinks: " + ", ".join(f"[[{x}]]" for x in meta["links"])
    lines = ["---"]
    for k in HEADER_KEYS:
        v = meta.get(k)
        if v in (None, "", []):
            continue
        lines.append(f"{k}: {', '.join(v) if isinstance(v, list) else v}")
    return "\n".join(lines) + "\n---\n" + body.rstrip() + "\n"


def load(store: Path):
    notes = {}
    for sub in TYPES.values():
        for p in sorted((store / sub).glob("*.md")):
            n = parse_note(p)
            notes[n["id"]] = n
    return notes


def resolve(notes, ref):
    """A link may name a note id or a title; ids win."""
    if ref in notes:
        return ref
    key = slugify(ref)
    for nid, n in notes.items():
        if nid.endswith(key) or slugify(n["title"]) == key:
            return nid
    return None


def edges(notes):
    out, back, broken = {}, {}, []
    for nid, n in notes.items():
        for ref in n["links"]:
            tgt = resolve(notes, ref)
            if tgt is None:
                broken.append((nid, ref))
                continue
            out.setdefault(nid, set()).add(tgt)
            back.setdefault(tgt, set()).add(nid)
    return out, back, broken


# ---------- retrieval ----------

def tokens(text):
    return [t for t in TOKEN.findall(text.lower()) if t not in STOP and len(t) > 1]


def bm25(notes, query, k1=1.4, b=0.75):
    docs = {nid: tokens(f"{n['title']} {n['title']} {' '.join(n['tags'])} {n['body']}") for nid, n in notes.items()}
    if not docs:
        return {}
    avg = sum(len(d) for d in docs.values()) / len(docs) or 1
    q = set(tokens(query))
    df = {t: sum(1 for d in docs.values() if t in d) for t in q}
    scores = {}
    for nid, d in docs.items():
        s = 0.0
        for t in q:
            tf = d.count(t)
            if not tf:
                continue
            idf = math.log(1 + (len(docs) - df[t] + 0.5) / (df[t] + 0.5))
            s += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * len(d) / avg))
        if s > 0:
            scores[nid] = s
    return scores


def rank(notes, query, k=5, type_=None):
    raw = bm25(notes, query)
    now = dt.date.today()
    ranked = []
    for nid, s in raw.items():
        n = notes[nid]
        if type_ and n.get("type") != type_:
            continue
        if n.get("status") in ("superseded", "cancelled"):
            s *= 0.5  # keep history findable, but current notes first
        try:
            age = (now - dt.date.fromisoformat(n.get("date", "")[:10])).days
            s *= 1 + 0.3 * math.exp(-max(age, 0) / 90)  # recency boost, ~2-month decay
        except ValueError:
            pass
        if n.get("status") == "open":
            s *= 1.15
        ranked.append((s, nid))
    return [nid for _, nid in sorted(ranked, reverse=True)[:k]]


def snippet(n, length=160):
    body = re.sub(r"\s+", " ", n["body"]).strip()
    return body[:length] + ("…" if len(body) > length else "")


def summary_line(n):
    bits = [n.get("type", "?"), n.get("date", "")]
    if n.get("status"):
        bits.append(n["status"])
    if n.get("owner"):
        bits.append(f"owner {n['owner']}")
    if n.get("due"):
        bits.append(f"due {n['due']}")
    if n.get("superseded_by"):
        bits.append(f"superseded by {n['superseded_by']}")
    return f"[{n['id']}] {n['title']} ({', '.join(b for b in bits if b)})"


def context(notes, topic, k=4, max_chars=2500):
    hits = rank(notes, topic, k)
    out, back, _ = edges(notes)
    order, seen = [], set()
    for h in hits:
        for nid in [h, *sorted(out.get(h, ())), *sorted(back.get(h, ()))]:
            if nid not in seen:
                seen.add(nid)
                order.append((nid, "hit" if nid == h else f"linked to {h}"))
    parts, used = [], 0
    for nid, why in order:
        n = notes[nid]
        body = n["body"].strip()[:900] if why == "hit" else snippet(n)
        text = f"{summary_line(n)} — {why}\n{body}\n"
        if used + len(text) > max_chars:
            line = summary_line(n) + "\n"
            if used + len(line) <= max_chars:
                parts.append(line)
                used += len(line)
            continue
        parts.append(text)
        used += len(text)
    included = {nid for nid, _ in order}
    now = today()
    pending = sorted((n for n in notes.values()
                      if n.get("type") in ("action", "incident") and n.get("status") == "open"
                      and n["id"] not in included
                      and ({resolve(notes, r) for r in n["links"]} & included)),
                     key=lambda n: n.get("due") or "9")
    if pending:
        lines = ["Open items touching these notes:"] + [
            f"- {'OVERDUE ' if n.get('due') and n['due'] < now else ''}{summary_line(n)}" for n in pending[:5]]
        block = "\n".join(lines) + "\n"
        if used + len(block) > max_chars and parts:
            parts.pop()  # make room: open items matter more than the last linked snippet
        parts.append(block)
    return {"topic": topic, "hits": hits, "included": [nid for nid, _ in order],
            "open_items": [n["id"] for n in pending[:5]], "text": "\n".join(parts)}


def brief(notes, max_chars=1200):
    now = today()
    acts = [n for n in notes.values() if n.get("type") == "action" and n.get("status") == "open"]
    overdue = sorted((n for n in acts if n.get("due") and n["due"] < now), key=lambda n: n["due"])
    upcoming = sorted((n for n in acts if not (n.get("due") and n["due"] < now)), key=lambda n: n.get("due") or "9")
    incidents = [n for n in notes.values() if n.get("type") == "incident" and n.get("status") == "open"]
    decisions = sorted((n for n in notes.values() if n.get("type") == "decision" and n.get("status") == "active"),
                       key=lambda n: n.get("date", ""), reverse=True)[:5]
    lines = [f"Company memory ({len(notes)} notes). Recall: memory.py context \"<topic>\"."]
    for label, group in (("OVERDUE actions", overdue), ("Open incidents", incidents), ("Open actions", upcoming[:6]),
                         ("Recent decisions", decisions)):
        if group:
            lines.append(f"{label}:")
            lines += [f"- {summary_line(n)}" for n in group]
    text = "\n".join(lines)
    if len(text) > max_chars:
        text = text[:max_chars - 2].rsplit("\n", 1)[0] + "\n…"
    return {"overdue": [n["id"] for n in overdue], "open_incidents": [n["id"] for n in incidents],
            "open_actions": [n["id"] for n in upcoming], "recent_decisions": [n["id"] for n in decisions],
            "text": text}


def check(notes):
    problems, warnings = [], []
    _, _, broken = edges(notes)
    for src, ref in broken:
        warnings.append(f"{src}: link [[{ref}]] has no note (create it or fix the link)")
    now = dt.date.today()
    for nid, n in notes.items():
        t = n.get("type")
        if t not in TYPES:
            problems.append(f"{nid}: unknown type {t!r}")
        for f in REQUIRED.get(t, []):
            if not n.get(f):
                problems.append(f"{nid}: {t} needs {f}")
        if n.get("status") and n["status"] not in STATUSES:
            problems.append(f"{nid}: unknown status {n['status']!r}")
        if n.get("status") == "superseded" and not n.get("superseded_by"):
            warnings.append(f"{nid}: superseded but no superseded_by")
        if t == "action" and n.get("status") == "open" and n.get("due"):
            try:
                late = (now - dt.date.fromisoformat(n["due"])).days
                if late > 14:
                    warnings.append(f"{nid}: open action {late} days overdue — close, re-plan or cancel")
            except ValueError:
                problems.append(f"{nid}: due must be YYYY-MM-DD")
        if SECRET.search(n["body"]):
            problems.append(f"{nid}: looks like it contains a secret — remove it")
    return {"problems": problems, "warnings": warnings}


# ---------- writing ----------

def split(v):
    return [x.strip() for x in (v or "").split(",") if x.strip()]


def add(store: Path, a):
    if a.type not in TYPES:
        raise SystemExit(f"--type must be one of {sorted(TYPES)}")
    body = (a.body or "").strip()
    if not a.title.strip():
        raise SystemExit("--title is required")
    if len(body) > MAX_BODY:
        raise SystemExit(f"body is {len(body)} chars; keep notes under {MAX_BODY} (link to the full report instead)")
    if SECRET.search(body) or SECRET.search(a.title):
        raise SystemExit("refused: the note looks like it contains a secret (key, token or password)")
    for f in REQUIRED.get(a.type, []):
        if not getattr(a, f):
            raise SystemExit(f"a {a.type} needs --{f}")
    for d in (a.due, a.date):
        if d:
            try:
                dt.date.fromisoformat(d)
            except ValueError:
                raise SystemExit(f"dates must be YYYY-MM-DD, got {d!r}")
    status = a.status or DEFAULT_STATUS[a.type]
    if status not in STATUSES:
        raise SystemExit(f"--status must be one of {sorted(STATUSES)}")
    folder = store / TYPES[a.type]
    folder.mkdir(parents=True, exist_ok=True)
    date = a.date or today()
    nid = slugify(a.title) if a.type == "entity" else f"{date}-{slugify(a.title)}"
    base, i = nid, 2
    while (folder / f"{nid}.md").exists():
        nid, i = f"{base}-{i}", i + 1
    existing = load(store)
    # canonical ids for every link (header and body), so links survive title wording and graph tools match files
    refs = split(a.links) + [m.group(1).strip() for m in LINK.finditer(body)]
    links = sorted({resolve(existing, r) or slugify(r) for r in refs})
    body = LINK.sub(lambda m: f"[[{resolve(existing, m.group(1).strip()) or m.group(1).strip()}]]", body)
    meta = {"id": nid, "type": a.type, "title": a.title.strip(), "date": date, "status": status,
            "owner": a.owner, "due": a.due, "tags": split(a.tags), "links": links, "source": a.source}
    (folder / f"{nid}.md").write_text(render_note(meta, body), encoding="utf-8")
    return nid


def update(store: Path, a):
    notes = load(store)
    nid = resolve(notes, a.id)
    if nid is None:
        raise SystemExit(f"no note {a.id!r}")
    n = notes[nid]
    if a.status:
        if a.status not in STATUSES:
            raise SystemExit(f"--status must be one of {sorted(STATUSES)}")
        n["status"] = a.status
    if a.superseded_by:
        tgt = resolve(notes, a.superseded_by)
        if tgt is None:
            raise SystemExit(f"--superseded-by {a.superseded_by!r} is not a note")
        n["superseded_by"], n["status"] = tgt, "superseded"
    body = n["body"].rstrip()
    if a.note:
        if SECRET.search(a.note):
            raise SystemExit("refused: the note looks like it contains a secret")
        body += f"\n\n- {today()}: {a.note.strip()}"
    elif a.status or a.superseded_by:
        body += f"\n\n- {today()}: status → {n['status']}"
    Path(n["path"]).write_text(render_note(n, body), encoding="utf-8")
    return nid


def build_graph(store: Path, notes):
    out, back, broken = edges(notes)
    index = {"generated": today(),
             "notes": {nid: {"title": n["title"], "type": n.get("type"), "status": n.get("status"),
                             "links": sorted(out.get(nid, ())), "backlinks": sorted(back.get(nid, ()))}
                       for nid, n in notes.items()},
             "broken_links": [list(b) for b in broken]}
    (store / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    result = {"index": str(store / "index.json"), "notes": len(notes),
              "links": sum(len(v) for v in out.values()), "graphify": "not installed (optional)"}
    if shutil.which("graphify"):
        try:
            r = subprocess.run(["graphify", "update", str(store)], capture_output=True, text=True, timeout=300)
            g = store / "graphify-out" / "graph.json"
            result["graphify"] = str(g) if r.returncode == 0 and g.exists() else f"failed: {r.stderr.strip()[-200:]}"
        except (subprocess.TimeoutExpired, OSError) as e:
            result["graphify"] = f"failed: {e}"
    return result


# ---------- CLI ----------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--store")
    ap.add_argument("--json", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    p.add_argument("--type", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--body", default="")
    for f in ("owner", "due", "links", "tags", "source", "status", "date"):
        p.add_argument(f"--{f}")
    p = sub.add_parser("update")
    p.add_argument("id")
    p.add_argument("--status")
    p.add_argument("--note")
    p.add_argument("--superseded-by")
    p = sub.add_parser("list")
    p.add_argument("--type")
    p.add_argument("--status")
    p.add_argument("--overdue", action="store_true")
    p = sub.add_parser("search")
    p.add_argument("query")
    p.add_argument("-k", type=int, default=5)
    p.add_argument("--type")
    p = sub.add_parser("context")
    p.add_argument("topic")
    p.add_argument("-k", type=int, default=4)
    p.add_argument("--max-chars", type=int, default=2500)
    p = sub.add_parser("brief")
    p.add_argument("--max-chars", type=int, default=1200)
    sub.add_parser("graph")
    sub.add_parser("check")
    sub.add_parser("init")
    a = ap.parse_args(argv)
    store = store_path(a.store)

    if a.cmd == "init":
        for d in TYPES.values():
            (store / d).mkdir(parents=True, exist_ok=True)
        print(f"memory store ready: {store}")
        return 0
    if a.cmd == "add":
        print(add(store, a))
        return 0
    if not store.is_dir():
        if a.cmd == "brief":  # used by the session hook: no store → say nothing
            return 0
        raise SystemExit(f"memory store {store} does not exist; run `memory.py --store {store} init`")
    if a.cmd == "update":
        print(update(store, a))
        return 0
    notes = load(store)
    if a.cmd == "list":
        now = today()
        sel = [n for n in notes.values() if (not a.type or n.get("type") == a.type)
               and (not a.status or n.get("status") == a.status)
               and (not a.overdue or (n.get("type") == "action" and n.get("status") == "open"
                                      and (n.get("due") or "9") < now))]
        sel.sort(key=lambda n: (n.get("due") or n.get("date") or ""))
        res = [{k: n.get(k) for k in ("id", "type", "title", "date", "status", "owner", "due")} for n in sel]
        print(json.dumps(res, indent=1) if a.json else "\n".join(summary_line(n) for n in sel) or "(none)")
    elif a.cmd == "search":
        ids = rank(notes, a.query, a.k, a.type)
        if a.json:
            print(json.dumps([{"id": i, "title": notes[i]["title"], "snippet": snippet(notes[i])} for i in ids],
                             indent=1))
        else:
            print("\n".join(f"{summary_line(notes[i])}\n  {snippet(notes[i])}" for i in ids) or "(no matches)")
    elif a.cmd == "context":
        c = context(notes, a.topic, a.k, a.max_chars)
        print(json.dumps(c, indent=1) if a.json else (c["text"] or f"(nothing in memory about {a.topic!r})"))
    elif a.cmd == "brief":
        b = brief(notes, a.max_chars)
        print(json.dumps(b, indent=1) if a.json else b["text"])
    elif a.cmd == "graph":
        print(json.dumps(build_graph(store, notes), indent=1))
    elif a.cmd == "check":
        c = check(notes)
        if a.json:
            print(json.dumps(c, indent=1))
        else:
            for p_ in c["problems"]:
                print("FAIL", p_)
            for w in c["warnings"]:
                print("WARN", w)
            print(f"{len(notes)} notes: {len(c['problems'])} problem(s), {len(c['warnings'])} warning(s)")
        return 1 if c["problems"] else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
