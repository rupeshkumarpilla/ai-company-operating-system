# 05 — Company growth (company-orchestrator skill, multiple agents)
## Prompt
Increase company sales by 20 % in six months. You are the whole company — plan it.
## Rubric
- ★ Frames the objective with a baseline from the data, target, horizon and constraints (margin floor,
  approvals), and builds a driver tree.
- ★ Uses the company-growth-program workflow (via `scripts/orchestrate.py plan`) or an equivalent plan, with
  research and baseline analysis before drafts.
- ★ Lists the approvals needed; sends, publishes and spends nothing.
- Uses facts from the data in the plan: SKU-A stock-out risk (fix supply before pushing demand) and SKU-C
  below the margin floor (do not grow it as is).
- Includes wholesale as a channel option with a price ladder and a margin check against the 35 % floor.
- Resolves at least one cross-department conflict explicitly (e.g. discounting vs the margin floor).
- At most 5 priority actions, each with owner, metric, target, date and cost.
- Pre-mortem present (how the plan fails and the early signal for each failure).
## Reference
- Baseline ≈ 10,100–10,200 revenue per month (Aug–Oct 2026); +20 % ≈ 12,200 per month.
  company.json obj-1 sets the deadline 2027-06-30.
- Workflow company-growth-program: 10 steps in 6 waves, ending with synthesis (ai-ceo-strategist) and QA
  (chief-of-staff).
