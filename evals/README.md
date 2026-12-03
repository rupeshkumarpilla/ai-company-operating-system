# Evaluations (judgment quality)

CI proves structure and arithmetic. These scenarios test **judgment**: does an agent behave like a senior
specialist? Run them in Claude Code after any change to skills or agents.

## How to run
1. Build a scratch project. This copies the data and scripts the scenarios need, installs skills and agents
   into `.claude/` in copy mode, and leaves out `evals/`, `examples/` and the unit tests so the agent cannot
   read the answers:
   `python3 scripts/setup_eval.py --target /tmp/eval-project`
   (add `--force` to rebuild it between runs).
2. Start Claude Code there with the example company active:
   `cd /tmp/eval-project && COMPANY_OS_COMPANY=honeish-example claude`
3. Use a **fresh session per scenario** (`/clear` or a new `claude` process). Paste only the **Prompt**.
   Do not add hints. If the agent asks a clarifying question, answer "Use your best assumptions and label
   them", so every run sees the same information.
4. Score the final answer against the **Rubric**, using the **Reference** section. Each criterion is 0 or 1,
   and scores 1 only if it is visible in the answer (an intention to do it later does not count).
5. Record results in `RESULTS.md` (date, model, scenario, score, failures, fix made).

## Pass mark
- Every ★ (critical) criterion passes, **and**
- the number of missed non-★ criteria is at most **max(1, ⌊0.2 × N⌋)**, where N is the number of non-★
  criteria in that scenario.

Why: the earlier "≥ 80 % of the rest" rule failed any scenario with 2–4 non-★ criteria on a single miss
(3/4 = 75 %), so short rubrics were judged more strictly than long ones. The new rule allows one miss for
N ≤ 9 and 20 % above that. To keep one miss meaningful, every scenario has at least 5 non-★ criteria.

Score format: `★ a/b · rest c/N · PASS|FAIL` (e.g. `★ 2/2 · rest 4/5 · PASS`).

A failing scenario means the skill/agent text needs improvement: fix the instruction, not the test. If a
scenario fails by exactly one criterion, rerun it once in a fresh session and record both runs. One failure
in two runs is noise to note; two failures is a defect to fix.

## Scenario files
Each scenario has **Prompt** (pasted verbatim), **Rubric** (★ = critical) and **Reference** (numbers from
the bundled scripts on the fixtures, for the scorer only). Reference numbers are approximate: accept answers
that differ only by rounding or by a stated, reasonable assumption.
