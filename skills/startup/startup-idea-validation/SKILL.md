---
name: startup-idea-validation
description: Validate a startup or new-product idea with evidence before building — problem, customer, market size, competition, willingness to pay, riskiest assumptions and cheap experiments — ending in a go / pivot / stop recommendation. Use for "is this a good idea", idea validation, new venture or new product-line evaluation.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Startup Idea Validation

## Inputs
Idea in one sentence, target customer, geography, founder constraints (budget, time, skills) from company config.

## Process
1. **Problem**: who has it, how often, how painful, current workaround and its cost. Evidence: forums, reviews,
   search demand, interviews (use `customer-research`).
2. **Market**: TAM/SAM/SOM bottom-up (units × price × reachable customers). Show the formula and sources.
3. **Competition**: direct, indirect, "do nothing". Use `competitors` / `competitive-teardown`.
4. **Business model**: see `business-model-analysis` — unit economics must plausibly work.
5. **Riskiest assumptions**: list, rate impact × uncertainty, pick top 3.
6. **Experiments**: for each top assumption, the cheapest test (landing page smoke test, concierge MVP,
   pre-orders, 10 interviews) with pass/fail threshold set *before* running. Running ads, outreach or publishing a
   page is an external action → approval gate.
7. **Verdict**: go / pivot / stop, confidence, what would change the verdict.

## Output
`templates/business-plans/idea-validation-report.md`. Label every number as sourced or assumption.
