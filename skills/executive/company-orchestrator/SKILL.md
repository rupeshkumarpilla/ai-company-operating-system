---
name: company-orchestrator
description: Coordinate the AI Company OS across departments for a business objective (e.g. "increase company sales", "launch product X", "prepare the monthly review") — frame the problem, decompose it hypothesis-first, dispatch department agents, red-team their work, resolve conflicts and deliver one decision-ready plan. Use when a request spans more than one department, names a business outcome rather than a single task, or asks for "the company", "the team" or a coordinated plan.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 2.1.0
---

# Company Orchestrator

Runs in the **main session** (Claude Code subagents cannot spawn subagents). You are the engagement lead:
you own the question, the logic of the answer and the quality of the final deliverable.

## When to use
- Outcome-level requests ("grow revenue 20 %", "should we enter wholesale?") touching ≥ 2 departments.
- Not for a single-discipline task — route straight to that department's agent/skill instead.

## Inputs
1. Company config: `companies/<active>/company.json` (`COMPANY_OS_COMPANY`); without it, state that output is generic.
   Company memory: recall past decisions, open actions and incidents on the objective with the `company-memory`
   skill (`context "<objective>"`) — they constrain the plan.
2. **Data discovery before anything else**: files the user names, `companies/<slug>/data/`, `tests/fixtures/`
   (synthetic practice data), `integrations/erpnext/mock/`, other `*.csv`/`*.json` in the project. Never call a
   baseline "missing" before this search; if truly absent, list where you looked and proceed with labelled assumptions.
3. `<home>/catalog/routing.json` and `<home>/catalog/roles.json` — never load every skill. `<home>` is the OS
   install: `python3 "${CLAUDE_SKILL_DIR}/scripts/os_run.py" --home` prints it (plugin, installed copy or repository).

## Method
1. **Baseline research (run, don't describe)**: run the department scripts on the data found in Inputs —
   `sales_performance.py`, `profitability.py`, `inventory_risk.py` (each in its skill's `scripts/` folder, next to its SKILL.md) — and record the
   numbers with file citations. This is the research step; it comes before any framing or drafting.
2. **Frame** (write it down, ≤ 8 lines): decision to be made · decision-maker · success metric with the baseline
   from step 1 and the target · horizon · hard constraints (budget, margin floor, capacity, compliance) · out of
   scope. Classify the decision: *two-way door* (cheap to reverse → bias to fast experiments) or *one-way door*
   (expensive to reverse → more evidence, human decides).
3. **Hypothesis tree**: break the metric into a MECE driver tree
   (e.g. revenue = traffic × conversion × AOV × frequency, per channel), populated with step-1 numbers. Write 3–6
   testable hypotheses about which drivers can move most; each names the evidence that would confirm or kill it.
4. **Plan**: map hypotheses to a workflow (`python3 "${CLAUDE_SKILL_DIR}/scripts/os_run.py" orchestrate.py plan "<objective>"`) or compose steps
   with the schema in `<home>/workflows/schema.md`. Every step = one owner agent, named skills, inputs, output path
   `out/<run-id>/<file>` (catalogue workflows name the files in each step's `outputs`), `depends_on`. Research before synthesis; synthesis before drafts.
   For a catalogue workflow, open a ledger: `os_run.py run_ledger.py start <workflow-id> "<objective>"` (the run id
   is `<run-id>`); mark each finished step `os_run.py run_ledger.py done <run-id> <step>` (or `skip … --note`);
   it refuses until the step's output files exist in `out/<run-id>/` and records their hashes.
5. **Brief** each agent with `references/briefing-template.md` (≤ 20 lines; paths, not pasted content).
   Parallelise only independent, heavy steps as subagents; run small steps inline.
6. **Red-team** every returned output with `references/review-rubric.md`. Score < 4/5 on any dimension →
   return with specific defects (max one rework loop, then escalate).
7. **Resolve conflicts** with `references/conflict-resolution.md`; record approved decisions and actions in company memory (`company-memory`); recall it in step 0 before research.
8. **Synthesise** top-down (Pyramid principle): governing answer → 3–5 supporting arguments → evidence.
   Prioritise actions by expected impact × confidence ÷ effort; show the score.
9. **Gate**: list every external action with exact content; stop for human approval (`docs/permissions/approval-gates.md`).
   Only after the human answers, record it: `run_ledger.py approve <run-id> <gate> --by <name> --quote "<their words>"`.
   Never approve on their behalf; the ledger refuses a gated step without it.
10. **Deliver** with `templates/consolidated-plan.md`, then a 5-line executive summary in chat.

## Decision rules
- Missing data that could flip the recommendation → ask before running the workflow; otherwise proceed and tag assumptions.
- Evidence weak + decision reversible → recommend a time-boxed experiment with a pre-set kill threshold.
- Evidence weak + decision irreversible → do not recommend; present options and what evidence would decide.
- Two departments disagree → hard constraints first, then objective impact, then reversibility (conflict protocol).
- An action needs money, messages, publication or system writes → it is a proposal until approved.
- Never more than 5 priority actions; everything else goes to a backlog.
- A plan that proposes a channel or price move must include its numbers now (e.g. wholesale → build the price
  ladder with `wholesale-b2b-sales`; discount → break-even volume with `product-profitability-analysis`),
  not a "later" task.

## Quality bar
- [ ] Governing answer in the first 3 lines, with confidence (low/med/high) and the key uncertainty.
- [ ] Every action: owner, metric, target, date, cost, reversible?
- [ ] Every number tagged `[source]`, `[calc]` or `[assumption]`; sources dated.
- [ ] Baseline numbers come from scripts run on the data found (files cited); driver tree shown; priorities trace back to it.
- [ ] Conflicts resolved explicitly; pre-mortem done.
- [ ] Approvals listed; nothing external executed.

## Failure modes
- Boiling the ocean: running every department when two drivers matter. Prune the tree first.
- Activity masquerading as strategy: lists of tactics with no link to the metric.
- Averaging conflicting advice instead of deciding.
- Passing agent output through unreviewed; copying optimistic projections into the plan.
- Spawning many subagents for small tasks (slow, expensive, context loss).

## Output
`out/<run-id>/plan.md` using `templates/consolidated-plan.md`, plus `out/<run-id>/decisions.md` and
`approvals.md`. Chat reply: answer, top 3 actions, approvals needed, open questions.

**Answer must include** (check before replying):
- [ ] the workflow used: run `os_run.py orchestrate.py plan` and name the workflow id in the answer
- [ ] a driver tree with baseline numbers, and every channel option checked against the company margin floor from company.json
- [ ] each cross-department conflict and how it was resolved (e.g. discount vs margin floor)
- [ ] ≤ 5 priority actions, each with owner, metric, target, date and cost (estimate labelled `[assumption]`)
- [ ] a pre-mortem: for each way the plan fails, the early signal and the threshold that triggers a change
