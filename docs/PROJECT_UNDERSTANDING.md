# AI Company OS — Project Understanding (current state)

Discovery record as of commit `cb3d85f` (main, 2026-12-20). Evidence-based: every status below was checked
against files, scripts, tests or recorded eval runs. "Verified" means executed in this repository; "documented"
means described but not executed. No improvements are proposed here; see §16 for areas to investigate later.
Complements `docs/architecture/overview.md` (design intent) and `PROGRESS.md` (history and plan).

## 1. Executive overview
A Claude Code capability library "organised like a company": business skills and specialist agents grouped into
12 departments (plus shared skills), a company orchestrator that turns an objective into a gated plan, JSON workflows, integration
specs, a company-profile system that keeps company data separate from reusable capabilities, a file-based company
memory, and an evaluation harness. It runs inside Claude Code (as a plugin or copied into a project's `.claude/`);
it has no server, database or deployment of its own. Deterministic numbers come from small stdlib-Python scripts;
judgment comes from the model following skill instructions.

## 2. Current architecture
| Layer | Location | Role |
|---|---|---|
| Skills | `skills/<department>/<skill>/SKILL.md` (+ `scripts/`, `references/`) | Instructions + deterministic scripts |
| Agents | `agents/<department>/<agent>.md` | Subagent definitions (role, tools, model tier) |
| Workflows | `workflows/<category>/*.workflow.json` | Objective → ordered steps with owners, skills, gates |
| Integrations | `integrations/<id>/integration.json` + README | Specs (permissions, auth, status, risk); no live connectors in repo |
| Companies | `companies/_template`, `companies/honeish-example` (synthetic) | Company profile, data manifest, memory |
| Runtime guide | `runtime/CLAUDE.md` | Routing table + rules, installed as project instructions or injected by hook |
| Plugin | `.claude-plugin/`, `commands/`, `hooks/` | Claude Code plugin `company-os` |
| Catalog | `catalog/*.json` | Generated discovery data + hand-maintained research records |
| Tooling | `scripts/`, `tests/`, `evals/`, `.github/workflows/validate.yml` | Build, install, validate, test, evaluate |

Source → generated: `skills/`, `agents/`, `workflows/`, `integrations/` → `catalog/{index,skills,agents,licences,integrations,routing}.json`
(`build_catalog.py`); → `docs/department-guides/*.md` (`build_department_guides.py`); → `.claude-plugin/{plugin,marketplace}.json`
(`build_plugin.py`). Hand-maintained: `catalog/{repositories,external-skills,import-manifest,roles,model-policy}.json`.
CI checks that generated files are current (`--check`).

## 3. Technology stack
| Item | Role | Evidence |
|---|---|---|
| Claude Code (CLI 2.1.339 on the owner's Mac) | Runtime: loads skills/agents/commands/hooks; headless `claude -p` for evals | plugin validated and loaded live |
| Python 3 standard library | All original scripts (`scripts/`, `hooks/`, original skill scripts) | import scan: only stdlib in original code |
| Third-party Python (vendored skills only) | `docx`, `pdf`, `pptx`, `xlsx`, `skill-creator`, `mcp-builder` import PIL, pypdf, pdfplumber, python-pptx, defusedxml, yaml, anthropic, mcp | import scan; not installed by this repo |
| JSON / Markdown | Workflows, configs, catalogs, manifests / skills, agents, memory notes, docs | validator |
| graphify (`graphifyy` 0.9.127, optional CLI) | Knowledge graph over memory notes | integration status "tested" |
| GitHub + GitHub Actions | Hosting (private repo), CI (ubuntu, Python 3.12) | `.github/workflows/validate.yml` |
| No database, no server, no package manifest | — | repository contents |

## 4. Component inventory
- **Skills: 84**: 63 vendored (with `PROVENANCE.md`, unmodified, pinned in `catalog/import-manifest.json`),
  21 original (expert-standard sections enforced by the validator).
- **Agents: 27**: 23 original, 4 reused MIT agents (`agent-organizer`, `business-analyst`, `legal-advisor`,
  `technical-writer`). Model tiers in `catalog/model-policy.json` (validator-enforced).
- **Workflows: 17** across 9 categories. Keys: `id, name, version, category, description, triggers, inputs, agents,
  skills, steps[{id, name, agent, skills, depends_on, action, outputs}], approval_gates, outputs, failure_handling,
  verification, data_policy`.
- **Integrations: 15** specs (status in §7). **Commands: 4** (`/company-os:plan`, `company`, `doctor`, `evals`).
  **Hooks: 1** (SessionStart).
- **Roles map:** `catalog/roles.json` maps org-chart roles to agents and skills.
- **Evals:** 10 judgment scenarios, 21 routing prompts, 7 benchmark tasks.

## 5. Capability discovery and execution
1. **Discovery (by Claude Code):** every installed skill's and agent's name + description is in the session context
   at start; bodies load on use (progressive disclosure: description → `SKILL.md` → `references/`). Measured: the
   OS adds ≈ 12.2k tokens at session start with all 84 skills; the example install profile (67 skills) cut the
   start-of-session cache write from 28.1k to 20.0k tokens.
2. **Routing:** `runtime/CLAUDE.md` maps question types to skills/agents and adds rules (find data first, assume
   and label, recall memory, approvals). Delivered as `.claude/CLAUDE.md` (install mode) or via the SessionStart
   hook (plugin mode).
3. **Execution:** the model follows the skill Method in the main session; numbers come from scripts called with
   `${CLAUDE_SKILL_DIR}/scripts/…`; repository-level scripts through `os_run.py` (resolves the OS home by env,
   directory walk, or the `.claude/company-os.json` marker).
4. **Workflows:** `scripts/orchestrate.py` is a **planner only** (`list`, `plan "<objective>"` → workflow choice,
   step waves, gates, validity). It does not run agents. The `company-orchestrator` skill instructs the main session
   to execute the plan, optionally delegating to subagents. Workflow execution is model-driven, not engine-driven.
5. **Agents:** Claude Code subagents; they cannot spawn subagents (documented decision). In recorded eval runs the
   main session did the work and subagents were rarely started. No agent-to-agent messaging beyond files in `out/<run-id>/`.

## 6. Multi-company architecture
- One profile per company: `companies/<slug>/company.json` (schema `companies/company.schema.md`), selected with
  `COMPANY_OS_COMPANY`. Validation (`company_config.py`) enforces required fields, approval gates (send/publish/
  spend/pay), integration ids and `os_profile`, and forbids `real-private` data inside the repository.
- Data boundaries (`.gitignore`): `companies/*/data/`, `companies/*/private/`, `companies/*/memory/` are ignored;
  only the synthetic `honeish-example` memory is versioned.
- Per-company install selection: `os_profile` (departments + excluded skills) via `install.py --profile`.
- **Isolation is by convention and file layout, not enforced:** there is no runtime tenant boundary; a session can
  read any company folder it can reach. Real company profiles are meant to live in a private location.

## 7. Current implementation status
| Component | Intended purpose | Actual implementation | Status | Evidence |
|---|---|---|---|---|
| Skills (original) | Expert methods + scripts | 21 skills, stdlib scripts | Implemented and verified | validator, unit/e2e tests, evals |
| Skills (vendored) | Breadth | 63 skills, unmodified | Implemented, not individually verified | provenance and licences checked by validator |
| Agents | Department specialists | 27 definitions, tiers enforced | Implemented; delegation only partially verified | validator; evals show low subagent use |
| Routing | Right skill per question | Runtime guide + descriptions | Implemented and verified | routing 21/21 (Sonnet, with profile); 21/21 pass^3 before profile |
| Judgment quality | Senior-specialist answers | Skills + answer checklists | Implemented and verified (single runs) | all 10 scenarios passed in their latest run; k=3 scenario run incomplete |
| Orchestrator planner | Objective → plan | `orchestrate.py` | Implemented and verified | e2e tests |
| Workflow execution engine | Run steps automatically | None (model-driven) | Not implemented (by design) | source |
| Plugin | Install and namespace | manifests, commands, hook | Implemented and verified | `claude plugin validate`; live load: 84 skills, 27 agents, 4 commands, hook |
| Project install | Copy into `.claude/` | `install.py` (+ profile, marker) | Implemented and verified | tests; doctor |
| Company memory | Cross-session memory | `memory.py`, notes, BM25, graph | Implemented and verified | tests; scenario 09; routing r17–r18 |
| Data intake | Safe data before analysis | `data_check.py`, manifest | Implemented, verified on synthetic/crafted files | tests; routing r19; not yet on a real export |
| Eval harness | Measure behaviour | `run_evals.py`, `setup_eval.py` | Implemented and verified | `evals/runs/` |
| Benchmark | Measure tokens and cost | `benchmark.py` | Implemented and verified | `evals/benchmarks/` |
| Doctor | Install health | `doctor.py` | Implemented and verified | tests |
| GitHub integration | Repo and CI | Used live | Verified (`tested-live`) | integration status |
| ERPNext integration | Read ERP data | Mock client + Bin JSON | Partially implemented (mock only) | status `tested-mock` |
| graphify integration | Memory graph | Optional CLI | Implemented and verified | status `tested` |
| Data-analytics integration | Local analysis | Bundled scripts | Implemented and verified | status `tested` |
| Other 11 integrations | Analytics, CRM, e-commerce, email, social, finance, Figma, Blender, browser, Search Console, Claude Code | Specs only | Documented, not connected | status `documented` |
| Real-company operation | Run a real business | Not started | Planned | PROGRESS Phase 2b open items |

## 8. Development progress
- **Done:** Phase 1 (foundation), 2a (expert standard), 2c (plugin, eval harness, portable paths, doctor),
  2d (memory, model tiers, data intake, new agents, Sonnet-ready skills), 2e (token optimisation). Merged in PR #6.
- **Open (18 unchecked items in PROGRESS.md):** real anonymised end-to-end run; confirm/replace example assumptions and
  create a private real config; ERPNext read-only on a demo site; `image-to-code` provenance and a LICENSE request to
  bwerneckm/startup-skills; repeat the benchmark with repeats; optional plugin lite variant; Phase 3 items (Blender
  skill, development plugins evaluation, HACCP/ISO 22000 skill with qualified review, mock adapters, more fixtures).
- **Decisions log:** see §11.

## 9. Testing and reliability
- `build_catalog.py`: regenerates catalog JSON; `--check` fails if stale.
- `build_department_guides.py`: regenerates 13 guides. `build_plugin.py`: regenerates plugin manifests; `--check`.
- `tests/validate.py`: skill structure and expert sections, duplicates, licences/provenance, import manifest,
  agents (tools, sections), workflows (graph, gates, sync), integrations (fields, approval, no secrets), company
  configs, secret scan, internal links, docs presence, runtime-guide references, catalog, evals and routing
  references, portable script paths, model policy.
- Unit/e2e: 92 tests (planner routing, analytics maths, ERPNext mock, installer/marker/profile, doctor, hook,
  plugin manifests, memory, data intake, eval-runner parsing and safety).
- Live evals and benchmark need a logged-in `claude` CLI and use Claude usage; they are not in CI.
- **Run on this checkout (2026-12-20):** catalog and guides regenerated with **no tracked-file changes**;
  `validate.py` **1 error, 5 warnings**; unittest **92 run, 1 failure** (`test_repository_validation_passes`, which
  runs the validator). Cause: an untracked, gitignored `.venv/` (created 2026-12-20 21:00, not part of this work) is
  read by the secret scan, which flags a `-----BEGIN …` pattern string inside the `cryptography` library. CI on a
  fresh clone passed for the same commit, and the development worktree passed with 0 errors.
- **Not tested:** vendored skill scripts; live integrations other than GitHub; real company data; multi-company
  concurrent use; scenario reliability at k=3 (stopped by the usage limit); hooks on Windows/Linux.

## 10. Dependencies
- Required: Claude Code; Python 3.9+ (stdlib); git. CI: GitHub Actions.
- Optional: graphify CLI (memory graph); Python packages for vendored document skills (installed by the user if those
  skills are used); per-integration external services (ERPNext, Shopify, GA4, CRM, email, social, accounting, Figma,
  Blender), each needing owner setup and credentials kept outside the repository.
- No package manifests (no requirements.txt / package.json), by design.

## 11. Architectural decisions (documented)
Stdlib-only scripts; JSON workflows; vendored folders unmodified with provenance; orchestrator in the main session
(subagents cannot spawn subagents); one agent per department + roles map; unclear-licence repositories referenced,
not vendored; approval gates for send/publish/spend/pay and ERP/CRM writes; company data separate and private by
default; plugin namespace `company-os`; skills call scripts via `${CLAUDE_SKILL_DIR}`; model tier per agent; evals
isolated from user settings (`--setting-sources project,local`, no MCP) and kept out of the temp folder (Claude Code
does not load a project CLAUDE.md there; measured).

## 12. Known limitations (verified)
- The secret scan includes gitignored folders (e.g. `.venv/`), producing false failures locally.
- Plugin installs cannot apply `os_profile` (all 84 skills load); only `install.py` filters.
- Workflow execution is model-driven; no engine enforces step order or gates at runtime (gates are instructions).
- Model grading of rubrics is noisy on borderline criteria (one scenario flipped on regrade with no new input).
- `catalog/skills.json` (60.6k chars) and the department guides (42.7k chars) duplicate description data.
- 5 validator warnings for broken links inside vendored files (cannot be fixed in place).
- Company isolation is by layout and convention, not enforced.

### Documentation discrepancies found (not corrected here)
- `PROGRESS.md` headings for Phases 2c and 2d still say "not yet committed" / "uncommitted"; both were merged in PR #6.
- `PROGRESS.md` Phase 2b still lists "Run the 8 evals … record scores" as open; the evals were run (10 scenarios now,
  results in `evals/RESULTS.md`).
- `README.md` says `tests/` holds "10 end-to-end scenarios"; there are now 92 unit/e2e tests plus 10 eval scenarios.

## 13. Unresolved questions (need the owner)
- Where will real company profiles, data and memory live (private repository, local folder, per-company project)?
- Which folder(s) should have the `company-os` plugin at project scope? (the user-scope install was removed on request)
- Is the `.venv/` in the main checkout intended? It currently fails local validation.
- Which integrations go live first, and in which environment (demo/staging)?

## 14. Current project maturity
A well-tested **pre-production library**: structure, scripts, installation paths and evaluated behaviour on
synthetic data are verified; real-company operation, live integrations (except GitHub) and repeated-reliability
measurements are not yet done. Suitable for a read-only pilot on anonymised exports; not yet for unattended use.

## 15. Next development priorities (from PROGRESS.md)
1. Read-only pilot on a real, anonymised export (data-steward, sales and inventory skills).
2. Private real company config; confirm the example assumptions.
3. ERPNext read-only on a demo site.
4. Repeat the benchmark and complete the k=3 scenario run.
5. Phase 3 depth items (Blender skill, development plugins, food-safety skill with qualified review, mock adapters).

## 16. Areas for a later improvement investigation (not investigated here)
Claude Code token efficiency · context management · progressive skill loading · agent orchestration ·
multi-agent communication · memory and retrieval · workflow execution efficiency · MCP and external integration
architecture · multi-company data isolation · security and permissions · testing and observability ·
performance and scalability · infrastructure and deployment · open-source adoption · development automation.
