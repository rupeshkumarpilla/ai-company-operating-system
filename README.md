# AI Company Operating System

An extensible AI-powered company operating system containing specialist skills, agents, workflows,
integrations and business automation capabilities — built for **Claude Code**, organised like a company.

> Status: **Phase 1 foundation** (see `PROGRESS.md`). Private repository. Nothing here connects to your
> systems by itself; integrations are documented templates until you configure them.

## What is inside

| Area | Contents |
|---|---|
| `skills/` | 79 skills in 13 departments — 63 vendored from licensed open-source repos (with provenance), 16 original |
| `agents/` | 21 agents — 17 original department/specialist agents, 4 reused (MIT); 70 org-chart roles mapped in `catalog/roles.json` |
| `workflows/` | 17 JSON workflows with inputs, steps, dependencies, approval gates, failure handling, verification |
| `integrations/` | 14 integration specs (GitHub, Claude Code, browser, Figma, Blender, ERPNext, GA4, Search Console, CRM, social, email, ecommerce, accounting, local data) |
| `companies/` | Company config template, schema, and a synthetic HONEISH example |
| `catalog/` | Researched repositories, skills, agents, licences, integrations, routing, external (non-vendored) skills |
| `scripts/` | Planner, installer, importer, catalog/doc builders, company config tool (Python stdlib only) |
| `tests/` | Repository validator + 10 end-to-end scenarios on synthetic data and a mock ERPNext |
| `docs/` | Architecture, installation, operating guide, permissions & governance, integrations, department guides |

## How it works
1. `companies/<slug>/company.json` describes the business (the only company-specific input).
2. The **company-orchestrator** skill (run in the main Claude Code session) turns an objective into a workflow,
   assigns department agents, runs research → analysis → drafts → review, resolves conflicts and **stops at
   human approval gates** before anything is sent, published, paid or written to a business system.
3. Agents load skills by name; skills ship small stdlib-only scripts for deterministic analysis.

```bash
python3 scripts/orchestrate.py plan "Increase company sales" --company companies/honeish-example/company.json
```
See `examples/increase-sales-run.md` for a full synthetic walk-through.

## Quick start (later, on your Mac)
`docs/installation/claude-code.md` — clone, validate, install into a **project** `.claude/` folder, configure a
company, connect integrations read-only.

## Expert standard (Phase 2)
Every original skill and agent follows `docs/quality/expert-standard.md`: explicit method with formulas,
decision rules, quality bar, failure modes and output spec (skills); mandate, operating principles,
standards of evidence, self-review and escalation rules (agents). The validator enforces the structure;
`evals/` holds 8 judgment scenarios with rubrics to run in Claude Code.

## Quality gates
```bash
python3 tests/validate.py               # structure, licences, duplicates, workflows, integrations, secrets, links, docs
python3 -m unittest discover -s tests -v
```
CI runs both on every push and pull request.

## Governance
Least privilege, human approval gates, no secrets in the repo, synthetic data only — see `SECURITY.md` and
`docs/permissions/`. Third-party content keeps its licence — see `THIRD_PARTY_NOTICES.md`.

## Licence
Original content: MIT (`LICENSE`). Third-party skills/agents: their own licences (MIT or Apache-2.0), noted per folder.
