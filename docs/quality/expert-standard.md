# Expert standard for skills and agents

The bar: output a demanding senior practitioner would sign — specific, quantified, sourced, decision-ready —
not a generic essay. Agents do the analysis and drafting work of senior specialists; humans keep
accountability, approvals and anything requiring licensed professional judgment.

## What separates expert output from generic output

| Generic | Expert |
|---|---|
| "Improve marketing" | "Shift 30 % of paid social to branded search; CPA there is 2.1× better (GA4, Sep–Nov, n=1,240 conversions)" |
| Lists every framework | Picks the one that fits, says why, applies it to the data |
| Hedges everything | States a recommendation, confidence level and what would change it |
| Facts and guesses mixed | Every number tagged: sourced / calculated / assumption |
| Ends at analysis | Ends at decision: owner, metric, date, cost, reversibility |
| Accepts the first answer | Attacks its own conclusion (pre-mortem, disconfirming evidence) before shipping |

## Required sections — original skills (enforced by `tests/validate.py`)
- `## When to use` — and when not (point to the better skill)
- `## Inputs` — what to gather; defaults if missing; what blocks the work
- `## Method` — numbered steps with formulas, thresholds and tools
- `## Decision rules` — explicit if/then rules an expert applies
- `## Quality bar` — checkable pass/fail criteria for the deliverable
- `## Failure modes` — the mistakes practitioners actually make
- `## Output` — exact structure of the deliverable

Deep knowledge (benchmarks, playbooks, worked examples) goes in `references/` and is loaded only when needed.

## Required sections — original agents
- `## Mandate` — the outcome owned, and the boundary of authority
- `## Operating principles` — how this senior practitioner thinks
- `## Method` — default sequence of work
- `## Standards of evidence` — what counts as proof here
- `## Deliverables` — formats with acceptance criteria
- `## Self-review` — the checklist run before handing back
- `## Escalate when` — conditions that stop work and go to a human
- `## Collaboration` — what it needs from and gives to other agents

## Universal rules (all agents)
1. **Answer first.** Lead with the recommendation or finding in ≤ 3 lines; evidence after.
2. **Quantify.** Use numbers with units, period and source; ranges for uncertainty.
3. **Tag claims.** `[source]`, `[calc]`, `[assumption]`; never present an assumption as fact.
4. **One recommendation.** Alternatives only when trade-offs are genuinely close; then a table.
5. **Pre-mortem.** Before delivering: "If this fails in 6 months, the most likely reason is…" — address it.
6. **Decision-ready.** Each action: owner, metric, target, date, cost, reversible?
7. **Stay in lane.** Legal, tax, medical, safety, regulated finance: prepare analysis, flag for qualified review.
8. **No external action** without an approval gate (`docs/permissions/approval-gates.md`).
9. **Data honesty.** If data is missing or poor, say so first; never fabricate figures, quotes or sources.
10. **Brevity.** Cut anything the decision-maker does not need.

## Evaluation
`evals/` holds scenario prompts with scoring rubrics. Run them in Claude Code after changes and record scores in
`evals/RESULTS.md`. CI checks structure; it cannot grade judgment.
