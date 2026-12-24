# AI Company Operating System

Business skills and specialist agents for [Claude Code](https://docs.claude.com/en/docs/claude-code/overview),
organised like a company. You describe your business once. Then you ask for an outcome, such as "increase sales",
and the right departments plan it, analyse your data and draft the work. Nothing is sent, published, paid or
written to a business system until a human approves it.

It is for founders and small teams who already use Claude Code and want repeatable, checkable business work.

> **Status:** working library, tested on synthetic data. It is not yet used on a real company: a read-only pilot
> comes next ([roadmap](#status-and-roadmap)). Nothing connects to your systems until you set it up.

## Contents
- [What's inside](#whats-inside)
- [Requirements](#requirements)
- [Install](#install)
- [Set up your company](#set-up-your-company)
- [First run](#first-run)
- [How it works](#how-it-works)
- [Safety and permissions](#safety-and-permissions)
- [Tests and evals](#tests-and-evals)
- [Project structure](#project-structure)
- [Status and roadmap](#status-and-roadmap)
- [Contributing, security, licence](#contributing)

## What's inside

| Part | Count | What it is |
|---|---|---|
| Departments | 12 + shared | Executive, startup, product, design, development, marketing, sales, finance, operations, customer success, business intelligence, HR. `shared` skills serve all of them. |
| Skills | 84 | 21 written here, 63 reused from licensed open-source repos (each folder keeps its licence and source). |
| Agents | 27 | 23 written here, 4 reused (MIT). Each has a model tier: Haiku, Sonnet or Opus ([why](docs/operating-guide/cost-and-models.md)). |
| Roles | 72 | Job titles mapped to agents and skills in `catalog/roles.json`. |
| Workflows | 17 | JSON plans with steps, dependencies and approval gates ([schema](workflows/schema.md)). |
| Integrations | 15 | Specs for GitHub, ERPNext, Shopify-style stores, GA4, CRM and more. See [status](#integrations). |
| Commands | 5 | `/company-os:plan`, `/company-os:company`, `/company-os:doctor`, `/company-os:evals`, `/company-os:ops` |

Browse by department in [`docs/department-guides/`](docs/department-guides/). A one-line index of every
skill and agent is in `catalog/index.json`.

## Requirements
- [Claude Code](https://docs.claude.com/en/docs/claude-code/overview), signed in.
- Python 3.9 or newer. All scripts use the standard library only; there is nothing to `pip install`.
  CI runs on Python 3.12.
- Git, to clone the repository.

## Install

**1. Clone and check the repository.**
```bash
git clone https://github.com/rupeshkumarpilla/ai-company-operating-system.git
cd ai-company-operating-system
python3 tests/validate.py
```
The last line should read `0 errors, 5 warnings`. The 5 warnings are known broken links inside reused files,
which are kept unmodified.

**2. Install it. Pick one way.**

*As a plugin (recommended).* Inside Claude Code:
```
/plugin marketplace add rupeshkumarpilla/ai-company-operating-system
/plugin install company-os@company-os
```
This loads all 84 skills in every session of that scope. To load only what one company needs, build a trimmed
plugin from its profile (see [Set up your company](#set-up-your-company)).

*Into one project's `.claude/` folder.*
```bash
python3 scripts/install.py --target /path/to/your-project/.claude
```
Add `--profile companies/<slug>/company.json` to install only the departments and skills that company chose.
Add `--mode copy` to copy files instead of linking them (links follow `git pull`).

*As an MCP server, for other AI apps.* Claude Desktop, Cursor, VS Code and other MCP clients can use the
skills, agents, workflows and company memory through `scripts/mcp_server.py`:
```bash
claude mcp add company-os -- python3 "$PWD/scripts/mcp_server.py"   # Claude Code; other clients: see the guide
```
Setup for each client: [docs/operating-guide/mcp-server.md](docs/operating-guide/mcp-server.md).

**3. Check the install.**
```bash
python3 scripts/doctor.py --target /path/to/your-project/.claude   # project install
python3 scripts/doctor.py --plugin                                 # plugin, from the repository
```
Expect `HEALTHY: 0 problem(s)`. Until you set a company, it warns that `COMPANY_OS_COMPANY` is not set.

Full guide, including partial installs: [docs/installation/claude-code.md](docs/installation/claude-code.md).

## Set up your company
Your company is described in one file, `company.json`. Keep real ones private: outside this repository, or in
a folder git ignores.
```bash
cp -r companies/_template companies/<your-company>
python3 scripts/company_config.py validate companies/<your-company>/company.json   # prints: valid
export COMPANY_OS_COMPANY=<your-company>
```
The `os_profile` section picks which departments and skills to install. Fewer skills mean fewer tokens in
every session. To build a trimmed plugin from it:
```bash
python3 scripts/build_plugin.py --profile companies/<your-company>/company.json --out ~/company-os-<your-company>
claude --plugin-dir ~/company-os-<your-company>
```
The build lists any workflow it leaves out because a skill it needs isn't in the profile.

A complete synthetic example lives in `companies/honeish-example/`. Its figures are invented for testing.

## First run
Plan an objective without calling Claude at all:
```bash
python3 scripts/orchestrate.py plan "Increase company sales" --company companies/honeish-example/company.json
```
Expected output (shortened):
```
Objective: Increase company sales
Workflow:  company-growth-program  valid=True
  wave 1: baseline         bi-analyst                     analysis
  wave 1: competitors      market-research-analyst        research
  ...
  wave 6: qa               chief-of-staff                 review
```
Steps in the same wave can run in parallel. Then, in Claude Code inside your project:
> Use the company-orchestrator skill: increase company sales over the next 6 months.

A full synthetic walk-through is in [examples/increase-sales-run.md](examples/increase-sales-run.md).

## How it works
1. **Company file.** `company.json` holds the facts about your business. It is the only company-specific input.
2. **Orchestrator.** The `company-orchestrator` skill runs in your main Claude Code session. It turns an
   objective into a workflow, gives each step to a department agent, then reviews and combines their work.
3. **Skills do the method.** Agents load skills by name. Skills that need numbers ship small scripts, so the
   maths is deterministic, not guessed.
4. **Memory.** Decisions and open actions are saved as notes in the company's `memory/` folder. Decision skills
   check them before answering ([company-memory](skills/shared/company-memory/SKILL.md)).
5. **Run ledger.** `scripts/run_ledger.py` records each workflow step. A step counts as done only when its
   output files exist. A gated step needs a recorded human approval first.

6. **Command centre.** Optional. A plugin hook records what every agent does and can stop it: kill switch,
   authority levels, token budgets, independent verification, incidents, SLOs, canaries and a weekly brief
   ([guide](docs/operating-guide/command-centre.md)). Turn it on with `python3 scripts/command_centre.py init`.

More: [architecture](docs/architecture/overview.md) · [running workflows](docs/operating-guide/running-workflows.md) · [MCP server](docs/operating-guide/mcp-server.md).

## Safety and permissions
- **Human approval** before anything is sent, published, paid, deployed, or written to an ERP or CRM
  ([approval gates](docs/permissions/approval-gates.md)).
- **Never automated:** payments, transfers, journal postings, filings, trades and entering credentials.
- **Least privilege:** every agent lists its tools; integrations start read-only.
- **No secrets in git:** the validator scans for them on every CI run.
- **Your data stays private:** company memory, data and run records are git-ignored. Only synthetic examples
  are in the repository.

With the command centre on, a paused agent, an agent below a tool's authority level or one over its daily
token budget is refused that tool, and every action lands in a hash-chained log.

The ledger records who approved and their exact words, but it cannot prove a human typed them. Approval gates
rely on the agent following the rules, and evals check that it does.

### Integrations
| Status | Integrations |
|---|---|
| Tested live | GitHub |
| Tested locally | data analytics (files), graphify (memory graph) |
| Tested against a mock only | ERPNext, ecommerce (Shopify shape), analytics (GA4 shape), CRM (HubSpot shape) |
| Documented, not tested | Blender, browser, Claude Code, email marketing, Figma, accounting, Search Console, social media |

Connect them one at a time, read-only first, against a demo or staging system. Each folder in
`integrations/` explains how.

## Tests and evals
```bash
python3 tests/validate.py                  # structure, licences, workflows, secrets, links, company isolation
python3 -m unittest discover -s tests      # unit and end-to-end tests on synthetic data
python3 scripts/build_catalog.py --check   # generated catalog matches the repository
python3 scripts/build_plugin.py --check    # plugin manifests match the repository
claude plugin validate .                   # official plugin check
```
CI runs the first four on every push and pull request.

**Evals** run real Claude Code sessions, so they use your Claude usage:
```bash
python3 scripts/run_evals.py --suite all --dry-run     # list what would run, call nothing
python3 scripts/run_evals.py --suite all --label my-run
```
There are 21 routing prompts (does the right skill load?) and 10 business scenarios graded against a rubric.
Latest results, with costs: [evals/RESULTS.md](evals/RESULTS.md). On Sonnet, every scenario has passed three
runs in a row (the last two after a skill fix).

## Project structure
```
agents/        27 agents, one folder per department
skills/        84 skills: skills/<department>/<skill>/SKILL.md
workflows/     17 JSON workflows and their schema
integrations/  15 integration specs; adapters and mocks where tested
companies/     template, schema and the synthetic example company
catalog/       generated index of skills, agents, roles, licences and routing
scripts/       planner, installer, doctor, run ledger, command centre, evals, shadow tests, builders
commands/      plugin slash commands
hooks/         session start (routing guide, memory brief) and the command centre hook
runtime/       routing guide installed as .claude/CLAUDE.md
evals/         routing prompts, scenarios, results and benchmarks
tests/         validator, unit and end-to-end tests
docs/          architecture, installation, operating guide, permissions, department guides
```

## Status and roadmap
Done: foundation, expert-standard skills and agents, plugin, evals, company memory, model tiers, token savings,
run ledger, mock adapters, command centre. Next:
1. Read-only pilot on a real company's anonymised exports.
2. Private company setup for real data.
3. ERPNext read-only against a demo site.
4. More depth: a Blender skill, development plugins, a food-safety skill reviewed by a qualified person.

Details and history: [PROGRESS.md](PROGRESS.md) · [CHANGELOG.md](CHANGELOG.md).

## Contributing
Read [CONTRIBUTING.md](CONTRIBUTING.md) before adding a skill, agent or workflow. In short: third-party content
needs a licence file that allows reuse, scripts stay standard-library only, and every external action needs an
approval gate. Run the checks above before opening a pull request.

## Security
Please don't report vulnerabilities in public issues. Use a private security advisory on this repository.
See [SECURITY.md](SECURITY.md).

## Licence
Original content is MIT ([LICENSE](LICENSE)). Reused skills and agents keep their own licences (MIT or
Apache-2.0), noted in each folder and in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Support
Questions and bug reports: open an issue on [GitHub](https://github.com/rupeshkumarpilla/ai-company-operating-system/issues).
