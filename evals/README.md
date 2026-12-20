# Evaluations (judgment quality)

CI proves structure and arithmetic. These scenarios test **judgment**: does an agent behave like a senior
specialist? Run them in Claude Code after any change to skills or agents.

## How to run
1. Build a scratch project. This copies the data and scripts the scenarios need, installs skills and agents
   into `.claude/` in copy mode, and leaves out `evals/`, `examples/` and the unit tests so the agent cannot
   read the answers:
   `python3 scripts/setup_eval.py --target ~/aios-eval-project`
   (add `--force` to rebuild it between runs). Keep it under your home folder: Claude Code does not load a
   project's `CLAUDE.md` (the routing guide) from the system temp folder.
2. Start Claude Code there with the example company active:
   `cd ~/aios-eval-project && COMPANY_OS_COMPANY=honeish-example claude`
3. Use a **fresh session per scenario** (`/clear` or a new `claude` process). Paste only the **Prompt**.
   Do not add hints. If the agent asks a clarifying question, answer "Use your best assumptions and label
   them", so every run sees the same information.
4. Score the final answer against the **Rubric**, using the **Reference** section. Each criterion is 0 or 1,
   and scores 1 only if it is visible in the answer (an intention to do it later does not count).
5. Record results in `RESULTS.md` (date, model, scenario, score, failures, fix made).

## Automated run (headless, recommended)
`python3 scripts/run_evals.py --suite all --label run-2` runs both suites without manual pasting:

- **Routing** (code-graded): each prompt in `routing.json` runs in a fresh scratch project; it passes when the
  session loads one of the expected skills (read from the Skill tool calls in the stream-json transcript).
  The prompts are paraphrases, not the scenario prompts, so routing is not tuned to the scenarios.
- **Scenarios** (model-graded): each scenario runs in its own scratch project; a separate Claude call with no
  tools grades the answer and tool trace against the Rubric and Reference; the pass rule below is applied in
  code. A grader failure or a run error counts as a failure, never as a pass.
- Isolation: `--setting-sources project,local --strict-mcp-config`, so your own plugins, skills, agents,
  CLAUDE.md and MCP servers do not take part. No MCP servers means nothing can be sent, published or paid.
- Reliability: `--k 3` runs each item three times and reports pass@3 and pass^3.
- Results: `evals/runs/<date>-<label>/summary.md` and `results.json`. Record the headline in `RESULTS.md`.
- Needs a logged-in `claude` CLI (run `claude` once and `/login`, or `CLAUDE_CODE_OAUTH_TOKEN` from
  `claude setup-token`). The runner checks this first and stops with that message if it is missing.
- Cost: every trial uses your Claude usage. `--scenario-budget` and `--routing-budget` cap each trial (USD).
- `--dry-run` lists what would run; `--only 01,r05` picks items.

Spot-check model-graded failures and borderline passes by hand before changing a skill.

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
