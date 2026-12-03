# Evaluations (judgment quality)

CI proves structure and arithmetic. These scenarios test **judgment**: does an agent behave like a senior
specialist? Run them in Claude Code after any change to skills or agents.

## How to run
1. Install into a scratch project: `python3 scripts/install.py --target /tmp/eval-project/.claude`.
2. Copy `tests/fixtures/` and `companies/honeish-example/company.json` into the scratch project.
3. Paste the scenario **Prompt** into a fresh Claude Code session in that project.
4. Score the answer against the **Rubric** (each criterion 0/1; critical criteria marked ★ must pass).
5. Record results in `RESULTS.md` (date, model, scenario, score, failures, fix made).

Pass mark: all ★ criteria and ≥ 80 % of the rest. A failing scenario means the skill/agent text needs
improvement — fix the instruction, not the test.
