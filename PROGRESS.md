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
