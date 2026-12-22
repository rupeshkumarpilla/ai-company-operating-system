# AI Company Operating System

An extensible AI-powered company operating system containing specialist skills, agents, workflows,
integrations and business automation capabilities — built for **Claude Code**, organised like a company.

> Status: **Phase 1 foundation** (see `PROGRESS.md`). Private repository. Nothing here connects to your
> systems by itself; integrations are documented templates until you configure them.

## What is inside

| Area | Contents |
|---|---|
| `skills/` | 84 skills in 12 departments plus `shared` (used by all) — 63 vendored from licensed open-source repos (with provenance), 21 original (incl. company memory, data intake, store operations, support replies) |
| `agents/` | 27 agents — 23 original, 4 reused (MIT), each on a model tier (`catalog/model-policy.json`); 70 org-chart roles mapped in `catalog/roles.json` |
| `workflows/` | 17 JSON workflows with inputs, steps, dependencies, approval gates, failure handling, verification |
| `integrations/` | 14 integration specs (GitHub, Claude Code, browser, Figma, Blender, ERPNext, GA4, Search Console, CRM, social, email, ecommerce, accounting, local data) |
| `companies/` | Company config template, schema, and a synthetic HONEISH example |
| `catalog/` | Researched repositories, skills, agents, licences, integrations, routing, external (non-vendored) skills |
| `scripts/` | Planner, installer, doctor, eval runner, importer, catalog/plugin/doc builders, company config tool (Python stdlib only) |
| `.claude-plugin/`, `commands/`, `hooks/` | Claude Code plugin `company-os`: manifest, marketplace, 4 commands, SessionStart routing hook |
| `tests/` | Repository validator and unit + end-to-end tests on synthetic data and a mock ERPNext (eval scenarios live in `evals/`) |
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

## Install
As a plugin (namespaced `company-os:`, recommended):
```
/plugin marketplace add rupeshkumarpilla/ai-company-operating-system
/plugin install company-os@company-os
```
or into one project's `.claude/` with `python3 scripts/install.py --target <project>/.claude`.
Then `/company-os:doctor`. Details, company setup and integrations: `docs/installation/claude-code.md`.

To load only the skills a company selected in its `os_profile`, build a trimmed plugin outside the repository:
`python3 scripts/build_plugin.py --profile companies/<slug>/company.json --out ~/company-os-<slug>`, then
`claude --plugin-dir ~/company-os-<slug>` (or install it from that folder's local marketplace). Workflows whose
skills the profile leaves out are not included; the build lists them.

## Expert standard (Phase 2)
Every original skill and agent follows `docs/quality/expert-standard.md`: explicit method with formulas,
decision rules, quality bar, failure modes and output spec (skills); mandate, operating principles,
standards of evidence, self-review and escalation rules (agents). The validator enforces the structure;
`evals/` holds 8 judgment scenarios with rubrics and 16 routing prompts; `scripts/run_evals.py` runs them headless
in Claude Code (code-graded routing, model-graded rubrics, pass@k).

## Quality gates
```bash
python3 tests/validate.py               # structure, licences, duplicates, workflows, integrations, secrets, links, docs
python3 -m unittest discover -s tests -v
python3 scripts/build_plugin.py --check  # plugin manifests match the repository
claude plugin validate .                 # official plugin check (needs the claude CLI)
python3 scripts/run_evals.py --suite all # live evals (uses Claude usage; needs a logged-in claude CLI)
```
CI runs the first three on every push and pull request.

## Governance
Least privilege, human approval gates, no secrets in the repo, synthetic data only — see `SECURITY.md` and
`docs/permissions/`. Third-party content keeps its licence — see `THIRD_PARTY_NOTICES.md`.

## Licence
Original content: MIT (`LICENSE`). Third-party skills/agents: their own licences (MIT or Apache-2.0), noted per folder.
