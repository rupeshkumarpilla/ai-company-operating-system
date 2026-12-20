# Cost and models

Most cost comes from the **main session's model**, because skills run in the main session. Subagents run on
the tier set in their frontmatter (`catalog/model-policy.json`, enforced by the validator).

| Work | Main-session model | Evidence (evals 2026-12-18) |
|---|---|---|
| Daily work: all 10 eval scenarios (sales, pricing, stock, suppliers, growth plan, wholesale, safety, support, memory) | **Sonnet** (`/model sonnet`) | All 10 pass on Sonnet after the skills got "Answer must include" checklists; reliability run (k=3) in `evals/RESULTS.md`. About half the cost of Opus |
| Final sign-off on big money or safety decisions | Opus | Higher-judgment second look; agents `ai-ceo-strategist`, `chief-of-staff`, `finance-lead`, `quality-food-safety-coordinator` run on Opus |
| Record keeping, data checks, formatting | Haiku (`knowledge-manager`, `data-steward`, `technical-writer`, `hr-admin-specialist`) | Script-driven work |

Agent tiers: see `catalog/model-policy.json` (validator-enforced).

Token savers built in:
- Recall from company memory (`memory.py context`, ≈ 2 KB) instead of re-reading reports or re-deriving.
- Deterministic scripts for numbers (no tokens spent on arithmetic, reproducible).
- Routing table and catalogs: load one skill, never all of them.
- The session hook adds about 1.2k tokens (guide + memory brief), only in plugin installs.

Check a model change with the evals before relying on it:
`python3 scripts/run_evals.py --suite all --model sonnet --label sonnet-check`.
