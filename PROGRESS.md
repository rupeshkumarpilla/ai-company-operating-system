# Progress record

Use this file to continue work without repeating research. Research evidence: `catalog/repositories.json`,
`catalog/external-skills.json`, `catalog/import-manifest.json` (pinned SHAs).

## Phase 1 — Foundation (2026-12-03) ✅
- [x] Private repo, structure, governance, CI
- [x] Research of 5 requested + 21 additional repositories; licence decisions recorded
- [x] 63 vendored skills with provenance; 16 original gap-filling skills
- [x] 17 original agents + 4 reused; 70 roles mapped
- [x] Orchestrator skill + deterministic planner; 17 workflows with gates
- [x] 14 integration specs (1 tested live: GitHub; ERPNext mock; local data scripts tested)
- [x] Company config system; synthetic HONEISH example
- [x] Validator + 10 e2e scenarios; build report

## Phase 2a — Depth (2026-12-03) ✅
- [x] Expert standard + validator enforcement
- [x] 16 original skills and 17 agents rewritten to the standard
- [x] Deeper analytics in all four scripts, with tests
- [x] 8 judgment evals with rubrics (not yet run — needs Claude Code)

## Phase 2b — Connect and prove in Claude Code (next)
- [x] Eval harness fixed: `scripts/setup_eval.py` builds the scratch project (data, scripts, workflows; no answer
      keys); pass rule = all ★ + at most max(1, ⌊0.2·N⌋) misses; every scenario has ≥ 5 non-★ criteria and a Reference
- [x] Run the evals in Claude Code and record scores in `evals/RESULTS.md` (10 scenarios, 21 routing prompts; merged in PR #6)
- [x] Owner approved; PR #1 merged into main 2026-12-03 (merge commit b758590)
- [ ] Clone on Mac; `scripts/install.py` into a **project** `.claude/`; run one workflow end to end in Claude Code
      (suggested: `sales-performance-analysis` on a real, anonymised export)
- [ ] Confirm or replace every assumption in `companies/honeish-example/company.json`; create the real HONEISH
      config in a private location
- [ ] Connect ERPNext read-only against the demo site; record result in `integrations/erpnext/integration.json` status
- [ ] Decide on `image-to-code` provenance; ask bwerneckm/startup-skills author for a LICENSE file

## Phase 2c — ECC parity (2026-12-18, branch `improve/ecc-parity`, merged in PR #6)
- [x] Plugin packaging + marketplace, 4 commands, SessionStart routing hook; `claude plugin validate .` passes
- [x] Headless eval runner `scripts/run_evals.py` + 16 routing prompts; deliverable files graded; `--regrade`
- [x] Portable script paths (`${CLAUDE_SKILL_DIR}`, `os_run.py`, install marker) — tested from copy and symlink installs
- [x] `scripts/doctor.py` health check
- [x] Live evals: routing 16/16; scenarios 8/8 across run-2 (regraded) + run-2b — see `evals/RESULTS.md`
- [x] Plugin verified live with `claude --plugin-dir .`: 80 skills, 21 agents, 4 commands, hook adds the guide,
      `${CLAUDE_SKILL_DIR}` resolves (sales script ran by absolute path)
- [ ] One full run with `--k 3` (pass^3) — needs owner OK for the usage
- [ ] `/plugin marketplace add` + `/plugin install` from GitHub not yet tried (changes user settings: owner step)
- [ ] Optional: port evals to native `claude plugin eval` format (baseline arm = with/without plugin)

## Phase 2d — Memory, cost, data (2026-12-18, merged in PR #6)
- [x] Company memory + RAG + graphify; knowledge-manager; scenario 09 passes; routing r17–r18 pass
- [x] Model tiers enforced; Sonnet evaluated (routing 17/18, scenarios 4/9) → routine on Sonnet, judgment on Opus
- [x] data-intake + data-steward; routing r19 passes
- [x] Judgment skills pass on Sonnet (01, 04, 05, 07, 08 fixed with answer checklists)
- [x] New agents: ecommerce-manager, customer-support-agent, content-creator, quality-food-safety-coordinator
- [ ] Owner: install from GitHub (`/plugin marketplace add …`, `/plugin install company-os@company-os`)
- [ ] Owner: read-only pilot on a real, anonymised Shopify export with data-steward

## Phase 2e — Token optimisation (2026-12-20)
- [x] Benchmark harness + baseline/after (measured): session start −29 % tokens, benchmark cost −13 %
- [x] Install profile, data manifest, compact index, dev token discipline
- [ ] Repeat the benchmark with `--k`-style repeats before quoting smaller differences (single runs vary ±10 %)
- [ ] Optional: plugin "lite" variant (plugins cannot filter per company today); dedupe department guides vs catalog
- [ ] Rejected after research: vector DBs (chroma, lancedb), bm25s, repomix, langfuse — see the 2026-12-20 report

## Phase 4 — Improvement (started 2026-12-22; baseline `docs/PROJECT_UNDERSTANDING.md`)
- [x] 4.1 Validator scans only committable files (tracked + untracked-not-ignored); `.venv/` no longer fails locally
- [x] 4.2 Corrected stale status lines in PROGRESS.md / README.md
- [x] 4.3 Company isolation: validator fails if a shared skill, agent, hook, workflow or integration hard-codes a company folder;
      scripts resolve company paths only via `COMPANY_OS_COMPANY` / the install marker
- [x] 4.4 Runtime gates: `scripts/run_ledger.py` records each workflow step and approval in `companies/<slug>/runs/`; refuses a gated step
      without a recorded approval (still model-driven, but checkable afterwards)
- [x] 4.5 Plugin profiles: `build_plugin.py --profile <company.json> --out DIR` builds a trimmed plugin outside the repo (example after profile fix: 71 skills, 24 agents, 16 of 17 workflows; loading verified at 67)
- [x] 4.6 Grader stability: a borderline scenario result is graded 3× with a per-criterion majority (ties fail); `--grader-votes 1` turns it off
- [x] 4.7 Guide de-duplication: guides no longer repeat descriptions or licences (in `catalog/index.json` / `skills.json`); 42.7k → 27.0k chars
- [x] 4.8 Repeat runs (2026-12-22, Sonnet): benchmark k=3 medians $0.699 vs $0.659 single-run (+6 %, within run-to-run spread;
      `evals/benchmarks/2026-12-22-phase4-k3.md`); scenarios pass^3 8/10, 02 and 06 fail every trial (`evals/RESULTS.md`)
- [x] 4.9 Fix 02 (discount: flag SKUs whose margin falls below the floor) and 06 (idea: restate as a testable hypothesis)
      on Sonnet, then re-run those two at k=3 → both pass 3/3 (`evals/RESULTS.md`)
- [x] 4.10 Grader: retry once when it returns fewer verdicts than criteria (02 trial 1)
- [x] 4.11 Ledger checks deliverables: `done` needs each declared output file in `out/<run-id>/` (non-empty) and records sha256
- [x] 4.12 Department count corrected: 12 departments plus `shared` skills (README, PROJECT_UNDERSTANDING)

## Phase 5 — Command centre (2026-12-22)
- [x] Event stream: plugin hook (`hooks/ops_hook.py`) records tool calls per agent, agent start/stop, token use from
      transcripts, gate decisions; hash-chained `companies/<slug>/ops/events.jsonl` (git-ignored); prompt text not stored
- [x] Policy gate on every tool call: kill switch (agent, department, all), authority A0–A4 per tool, daily token budgets
- [x] Independent verification in `run_ledger.py verify` (no self-verification; a fail reopens the step)
- [x] Incidents with severity 1–3, root cause, consequences only for agent fault, close needs fix + eval case
- [x] SLOs (breach opens an incident), promotion ladder (verified work + a person), outcomes (verified + evidence)
- [x] Status page and task trace (static HTML), weekly brief, audit pack, handover pack, skills-gap radar
- [x] Shadow tests (`scripts/shadow.py`, eval skills overlay) and canary rollout gated on a shadow result
- [x] Verified live in Claude Code (Haiku): events attributed to the subagent with token use; a paused agent's
      tool call was refused by the hook and the department showed red; audit chain intact. 44 unit tests (13 from a code review)
- [ ] Owner decisions D1–D11 (assessment session): whether and how the HONEISH backend imports this event log

## Phase 3 — Depth
- [ ] 3D Technical Artist: vet a redistributable Blender skill or write one (gap noted in roles.json)
- [ ] Development department: evaluate wshobson/agents and obra/superpowers as installed plugins
- [ ] Regulated-sector quality (food safety HACCP / ISO 22000) skill if HONEISH needs it — qualified review required
- [x] Mock adapters for analytics/CRM/ecommerce (2026-12-22): read-only `integrations/<id>/adapter.py` (Shopify orders →
      sales rows, GA4 runReport → channel rows, HubSpot deals → pipeline summary) + synthetic mocks; `tests/test_adapters.py`
      runs mock → adapter → data-intake → analysis. Status `tested-mock`; no live connection tested
- [ ] Skill trigger evaluation in Claude Code (do the descriptions load on plain-language prompts?)

## Decisions log
| Date | Decision | Why |
|---|---|---|
| 2026-12-03 | JSON (not YAML) for workflows/configs | No PyYAML available; stdlib-only validation; nothing installed on the owner's Mac |
| 2026-12-03 | Orchestrator = main-session skill | Claude Code subagents cannot spawn subagents |
| 2026-12-03 | One agent per department + roles map | Avoid empty agent files; token economy |
| 2026-12-03 | Unclear-licence repos referenced, not vendored | README "MIT" without LICENSE file is not treated as clear permission |
| 2026-12-03 | taste-skill referenced (not vendored) | 39 MB of assets |
| 2026-12-03 | Work on branch + PR; merge left to owner | "validate before merging"; owner approval for main |
