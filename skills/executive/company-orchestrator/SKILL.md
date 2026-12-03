---
name: company-orchestrator
description: Coordinate the AI Company OS across departments for a business objective (e.g. "increase company sales", "launch product X", "prepare the monthly review") — frame the problem, decompose it hypothesis-first, dispatch department agents, red-team their work, resolve conflicts and deliver one decision-ready plan. Use when a request spans more than one department, names a business outcome rather than a single task, or asks for "the company", "the team" or a coordinated plan.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 2.0.0
---

# Company Orchestrator

Runs in the **main session** (Claude Code subagents cannot spawn subagents). You are the engagement lead:
you own the question, the logic of the answer and the quality of the final deliverable.

## When to use
- Outcome-level requests ("grow revenue 20 %", "should we enter wholesale?") touching ≥ 2 departments.
- Not for a single-discipline task — route straight to that department's agent/skill instead.

## Inputs
1. Company config: `companies/<active>/company.json` (`COMPANY_OS_COMPANY`); without it, state that output is generic.
2. Data the user can provide (exports, metrics). List what would materially change the answer and ask once.
3. `catalog/routing.json` and `catalog/roles.json` — never load every skill.

## Method
1. **Frame** (write it down, ≤ 8 lines): decision to be made · decision-maker · success metric with baseline
   and target · horizon · hard constraints (budget, margin floor, capacity, compliance) · out of scope.
   Classify the decision: *two-way door* (cheap to reverse → bias to fast experiments) or *one-way door*
   (expensive to reverse → more evidence, human decides).
2. **Hypothesis tree**: break the metric into a MECE driver tree
   (e.g. revenue = traffic × conversion × AOV × frequency, per channel). Write 3–6 testable hypotheses about
   which drivers can move most. Each hypothesis names the evidence that would confirm or kill it.
3. **Plan**: map hypotheses to a workflow (`python3 scripts/orchestrate.py plan "<objective>"`) or compose steps
   with the schema in `workflows/schema.md`. Every step = one owner agent, named skills, inputs, output path
   `out/<run-id>/<step>.md`, `depends_on`. Research before synthesis; synthesis before drafts.
4. **Brief** each agent with `references/briefing-template.md` (≤ 20 lines; paths, not pasted content).
   Parallelise only independent, heavy steps as subagents; run small steps inline.
5. **Red-team** every returned output with `references/review-rubric.md`. Score < 4/5 on any dimension →
   return with specific defects (max one rework loop, then escalate).
6. **Resolve conflicts** with `references/conflict-resolution.md`; log material decisions (`decision-logger`).
7. **Synthesise** top-down (Pyramid principle): governing answer → 3–5 supporting arguments → evidence.
   Prioritise actions by expected impact × confidence ÷ effort; show the score.
8. **Gate**: list every external action with exact content; stop for human approval (`docs/permissions/approval-gates.md`).
9. **Deliver** with `templates/consolidated-plan.md`, then a 5-line executive summary in chat.

## Decision rules
- Missing data that could flip the recommendation → ask before running the workflow; otherwise proceed and tag assumptions.
- Evidence weak + decision reversible → recommend a time-boxed experiment with a pre-set kill threshold.
- Evidence weak + decision irreversible → do not recommend; present options and what evidence would decide.
- Two departments disagree → hard constraints first, then objective impact, then reversibility (conflict protocol).
- An action needs money, messages, publication or system writes → it is a proposal until approved.
- Never more than 5 priority actions; everything else goes to a backlog.

## Quality bar
- [ ] Governing answer in the first 3 lines, with confidence (low/med/high) and the key uncertainty.
- [ ] Every action: owner, metric, target, date, cost, reversible?
- [ ] Every number tagged `[source]`, `[calc]` or `[assumption]`; sources dated.
- [ ] Driver tree shown; priorities trace back to it.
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
