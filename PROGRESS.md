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
- [ ] Run the 8 evals in Claude Code and record scores in `evals/RESULTS.md`; fix instructions that fail
- [x] Owner approved; PR #1 merged into main 2026-12-03 (merge commit b758590)
- [ ] Clone on Mac; `scripts/install.py` into a **project** `.claude/`; run one workflow end to end in Claude Code
      (suggested: `sales-performance-analysis` on a real, anonymised export)
- [ ] Confirm or replace every assumption in `companies/honeish-example/company.json`; create the real HONEISH
      config in a private location
- [ ] Connect ERPNext read-only against the demo site; record result in `integrations/erpnext/integration.json` status
- [ ] Decide on `image-to-code` provenance; ask bwerneckm/startup-skills author for a LICENSE file

## Phase 2c — ECC parity (2026-12-18, branch `improve/ecc-parity`, not yet committed)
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

## Phase 2d — Memory, cost, data (2026-12-18, uncommitted)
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

## Phase 3 — Depth
- [ ] 3D Technical Artist: vet a redistributable Blender skill or write one (gap noted in roles.json)
- [ ] Development department: evaluate wshobson/agents and obra/superpowers as installed plugins
- [ ] Regulated-sector quality (food safety HACCP / ISO 22000) skill if HONEISH needs it — qualified review required
- [ ] Mock adapters for analytics/CRM/ecommerce exports; more e2e fixtures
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
