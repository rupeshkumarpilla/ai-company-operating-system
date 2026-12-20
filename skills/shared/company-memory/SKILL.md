---
name: company-memory
description: Recall and record the company's memory across sessions — past decisions, open actions and owners, incidents, suppliers, products, KPIs and lessons — as linked notes with cheap retrieval (search, linked context, graphify graph). Use before answering any business question that may depend on earlier decisions ("what did we decide", "why did we", "what's open", "who owns"), at the start of a work session, and after any decision, action, incident or lesson worth keeping.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Company Memory

Sessions forget; the company must not. Recall a little before you answer, record a little after you decide.
Read ~2 KB of relevant notes instead of re-deriving or re-asking — that is the token saving.

## When to use
- **Recall**: before any business recommendation (an earlier decision may already settle it or constrain it),
  when the user asks what was decided, what is open, who owns what, or why something was done.
- **Record**: after a decision, a new action with an owner and date, an incident, a lesson, or a fact about a
  product, supplier, customer or channel that future work will need.
- Not for raw data (sales exports stay files), secrets, personal data about customers beyond a reference id,
  or long reports (store the report as a file and link to it with `--source`).

## Inputs
- The store: `--store`, `$COMPANY_OS_MEMORY`, or `companies/$COMPANY_OS_COMPANY/memory/` (real companies keep
  it private; it is gitignored). No store yet → `memory.py --store <path> init`.
- Script: `python3 "${CLAUDE_SKILL_DIR}/scripts/memory.py"` (below: `memory.py`). Optional: `graphify` CLI.
- Note types and fields: `references/note-schema.md`.

## Method
1. **Recall first (cheap)**: `memory.py context "<topic in plain words>"` → the best-matching notes plus their
   linked notes within 2,500 characters. Use `memory.py search "<words>" --type decision` for a narrow lookup
   and `memory.py brief` for "what's open". For "how is X connected to Y" use the graph:
   `memory.py graph` then `graphify path "X" "Y" --graph <store>/graphify-out/graph.json` or `graphify explain "X"`.
2. **Use what you found**: cite note ids `[memory:<id>]`. An active decision binds unless new evidence
   contradicts it — then say so and propose superseding it; never silently ignore it. Overdue actions and open
   incidents relevant to the question are part of the answer.
3. **Record after deciding** (`references/recall-protocol.md` for when): one note per decision/action/incident:
   `memory.py add --type decision --title "<short, specific>" --owner <role> --links <ids> --body "<what, why,
   evidence, alternatives rejected>"`. Actions need `--owner` and `--due YYYY-MM-DD`. Link every note to the
   entities it concerns (product, supplier, customer, channel) so the graph connects.
4. **Keep it true**: close actions (`memory.py update <id> --status done --note "<result>"`); supersede, don't
   edit, old decisions (`--superseded-by <new id>`); run `memory.py check` weekly and fix what it reports.
5. **Rebuild the graph** after a batch of changes: `memory.py graph` (index + graphify, no LLM needed).

## Decision rules
- Recall before recommending: always for pricing, suppliers, hiring, spending, customer incidents and anything
  the user says was "discussed before". Skip only for pure calculations with no business choice.
- Memory vs data: memory says what was decided and why; numbers come from current data. A remembered
  number older than its source data is stale — re-run the analysis.
- Record only what a future session would need and could not cheaply re-derive. One fact, one note; ≤ 8,000
  characters; link instead of copying.
- Conflicting notes: the newer active decision wins only if it explicitly supersedes; otherwise flag the
  conflict to the owner.
- Never store secrets, credentials, bank details or personal data (the script refuses obvious secrets).

## Quality bar
- [ ] Recall ran before the recommendation; relevant notes cited by id, or "nothing in memory" stated.
- [ ] Every new decision has owner, reason and links; every action has owner and due date.
- [ ] Superseded decisions point to their successor; no orphan notes (each links to ≥ 1 entity).
- [ ] `memory.py check` shows no problems after recording.

## Failure modes
Answering from memory without checking current data; recording everything (noise drowns signal); editing a
past decision instead of superseding it; vague titles ("pricing update"); notes with no links (invisible to the
graph); storing customer personal data; treating a synthetic example note as real company history.

## Output
Recall: a short "From memory" block (note ids, what they settle, what is open) placed before the analysis.
Record: the ids of notes created or updated, listed at the end of the answer.
