# Architecture overview

## Layers

```
companies/<slug>/company.json      ← company-specific context (only place for business facts)
        │
        ▼
company-orchestrator skill (main Claude Code session)
  1 understand objective → 2 match/compose workflow (scripts/orchestrate.py)
  3 assign steps to agents → 4 run research → analysis → drafts → review
  5 resolve conflicts → 6 STOP at approval gates → 7 consolidate
        │                         ▲
        ▼                         │ ≤15-line summaries + files in out/<run-id>/
department agents (agents/<dept>/*.md, least-privilege tools)
        │ load by name
        ▼
skills (skills/<dept>/<name>/SKILL.md; scripts are stdlib-only)
        │ read-only by default
        ▼
integrations (integrations/<id>/integration.json; MCP/API documented, writes gated)
```

## Key design decisions

| Decision | Why |
|---|---|
| Orchestrator is a **skill run by the main session**, not a subagent | Claude Code subagents cannot spawn subagents; only the main session can dispatch in parallel. |
| One agent per department + a few specialists; 70 roles mapped in `catalog/roles.json` | Avoids dozens of empty agent files; roles are modes of an agent briefed with role + skills. |
| Workflows in JSON with a deterministic planner | Validated with the Python standard library only; plans are checkable before any LLM work. |
| Approval gates are data (`approval_gates`) and enforced by tests | External actions can't be added without a human gate — CI fails otherwise. |
| Third-party skills vendored unmodified with `PROVENANCE.md` + licence | Attribution, reproducibility (`scripts/import_skills.py`, pinned SHAs) and easy upstream updates. |
| Company config separate from capabilities | Same repo serves any company; HONEISH is only a synthetic example. |
| Progressive discovery (`catalog/skills.json`, department guides) | Token economy: load one-line descriptions first, full skills only when used. |

## Data flow and storage
- Inputs: user-provided exports or read-only integration calls.
- Working files: `out/<run-id>/` in the user's project (git-ignored), one file per step.
- Decisions: `decision-logger` skill output; approvals recorded with approver and timestamp in the run folder.

## Portability
Skills follow the Agent Skills `SKILL.md` format and agents use Claude Code subagent frontmatter. Only Claude
Code compatibility is targeted; other platforms are **untested** and not claimed.

## Execution model of a run
See `docs/operating-guide/running-workflows.md` and the example `examples/increase-sales-run.md`.
