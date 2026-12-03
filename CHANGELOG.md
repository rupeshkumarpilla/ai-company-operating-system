# Changelog

## [Unreleased] — eval harness
- `scripts/setup_eval.py` builds the scratch eval project: copies fixtures, ERPNext mock, workflows, catalog,
  scripts and company config; installs skills/agents in copy mode; leaves out `evals/`, `examples/` and unit tests.
- Pass rule: all ★ and at most max(1, ⌊0.2·N⌋) missed non-★ criteria (was ≥ 80 %, which failed short rubrics on one miss).
- Scenarios tightened: each has ≥ 5 non-★ criteria (enforced by the validator) and a Reference section with script
  numbers; scenario 05 names the company-orchestrator skill; 02, 04, 07 prompts specify their data; 07 uses new
  numbers so it no longer matches the price-ladder worksheet example.

## [0.2.0] — 2026-12-03 — Phase 2 depth
- Expert standard (`docs/quality/expert-standard.md`) enforced by `tests/validate.py` for all original skills and agents.
- All 16 original skills rewritten (v2.0.0) with methods, formulas, decision rules, quality bars, failure modes; 9 new reference files.
- All 17 original agents rewritten as senior operators (mandate, principles, evidence standards, self-review, escalation).
- Scripts upgraded: price-volume-mix bridge, new vs returning customers, HHI; portfolio classes, Pareto and price-change
  break-even; statistical safety stock, reorder point, ABC, EOQ; landed cost and weight-sensitivity for suppliers.
- 6 new method tests (23 total); 8 evaluation scenarios with rubrics in `evals/`.

## [0.1.0] — 2026-12-03 — Phase 1 foundation
- Repository structure, governance docs, CI.
- 63 vendored skills (marketingskills, claude-skills, anthropics/skills) with provenance; 16 original skills.
- 17 original agents + 4 reused (awesome-claude-code-subagents); 70-role organisation map.
- Company orchestrator skill + deterministic planner (`scripts/orchestrate.py`).
- 17 workflows with approval gates; 14 integration specs; ERPNext mock.
- Company config template, schema, synthetic HONEISH example, context renderer.
- Validator + 10 end-to-end scenarios on synthetic data.
