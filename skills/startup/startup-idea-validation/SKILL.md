---
name: startup-idea-validation
description: Validate a startup or new-product idea with evidence before building — problem severity, customer and buying trigger, bottom-up market size, competition and substitutes, willingness to pay, riskiest assumptions and cheap falsifiable experiments — ending in a go / pivot / stop recommendation with confidence. Use for "is this a good idea", idea validation, new venture or new product-line evaluation.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 2.1.0
---

# Startup Idea Validation

Goal: kill bad ideas cheaply and give good ones a sharp first test. Default stance: sceptical.

## When to use
New venture, new product line, new market, or "should we build X". Not for optimising an existing product
with traction — use `product-discovery` / `experiment-designer`.

## Inputs
Idea in one sentence; target customer; geography; founder constraints (budget, time, skills, cash runway);
any existing evidence (interviews, waitlist, sales). If the customer or geography is missing, do not stop:
pick the most likely segment from company context and the idea, label it `[assumption]`, run the full method,
and list the questions that would change the verdict at the end. With no evidence yet, the verdict is "test first".

## Method
0. **Recall first** (company memory, ≈ 2 KB): if `companies/<slug>/memory/` exists, run
   `python3 "${CLAUDE_SKILL_DIR}/../company-memory/scripts/memory.py" context "<the idea and related past ideas>"`
   (plugin install: `${CLAUDE_SKILL_DIR}/../../shared/company-memory/scripts/memory.py`). Apply active
   decisions, cite `[memory:<id>]`, and name open or overdue items it lists. Then use current data.
1. **Sharpen the idea** (with assumed brackets labelled when the user didn't give them) into: *For [specific customer] who [trigger/job], [product] [outcome] unlike
   [current alternative] because [unfair advantage]*. Then list the five brackets on separate lines
   (customer, trigger, outcome, alternative, advantage); the trigger is the event that makes them buy now.
   If any bracket is vague, the idea is not yet testable.
2. **Problem evidence** (`references/evidence-ladder.md`): score the problem on frequency, pain (time/money
   lost), urgency, and current spend on workarounds. Search reviews, forums, search-volume trends,
   job posts, competitor complaints. Distinguish *stated* interest from *revealed* behaviour (money, time).
3. **Market size bottom-up**: SOM = reachable customers in 3 yrs × adoption % × annual revenue per customer.
   Show each factor's source; triangulate with one top-down figure; report a range. Reject top-down-only TAM.
4. **Competition and substitutes**: direct, indirect, "do nothing", DIY. For each: price, positioning,
   weakness customers mention. A market with no alternatives usually means no problem or no budget.
5. **Economics sanity check** with `business-model-analysis`: contribution margin per unit/customer, rough
   CAC by likely channel, payback. If LTV:CAC < 1 under optimistic assumptions → stop or redesign the model.
   LTV over a fixed horizon (12 months unless the user gives one): contribution per order × expected orders
   in the horizon (sum of monthly retention), never contribution ÷ churn. Payback = months until cumulative
   contribution per customer covers CAC; state it. For repeat-purchase products, check the replenishment
   cycle (how fast a household uses one unit) against the proposed order frequency.
6. **Riskiest assumptions**: list desirability, viability, feasibility, and distribution assumptions; score
   impact × uncertainty (1–5 each); take the top 3.
7. **Experiments** (`references/experiment-menu.md`): cheapest test per assumption with hypothesis, metric,
   **pass/fail threshold set before running**, sample size, cost, duration. Each of the top-3 assumptions
   gets its own test, and the test's metric must measure that assumption (a conversion test does not test CAC). Running ads, outreach or public
   pages is an external action → approval gate.
8. **Verdict**: go / pivot / stop with confidence and the evidence that would change it.

## Decision rules
- No evidence of current spending (money or significant time) on the problem → not validated, whatever people say.
- Bottom-up SOM too small to reach the founder's revenue goal within the horizon → stop or widen the segment.
- Contribution margin negative at target price → stop unless a credible cost path exists.
- ≥ 2 of the top-3 assumptions untested → verdict is "test first", never "go".
- Pre-orders/deposits beat sign-ups; sign-ups beat survey intent; survey intent is weak evidence.

## Quality bar
- [ ] One-sentence idea passes the bracket test.
- [ ] Market size bottom-up with sources and range.
- [ ] Competitor table with ≥ 3 alternatives including "do nothing".
- [ ] Top-3 assumptions scored; each has a test with a pre-set threshold.
- [ ] Verdict + confidence + "what would change my mind".

## Answer must include
- [ ] The one-sentence idea plus its five brackets listed, trigger included.
- [ ] Bottom-up market range with the formula and labelled assumptions.
- [ ] Contribution per order, LTV over a fixed horizon, CAC range and payback in months.
- [ ] Top-3 assumptions, each with its own experiment and pre-set pass/fail threshold on that assumption's metric.
- [ ] Verdict with confidence and what would change it.

## Failure modes
Confirmation bias (only collecting supportive evidence); leading interview questions ("Would you buy…?");
top-down TAM theatre ("1 % of a $10B market"); ignoring distribution — great product, no cheap channel;
testing everything at once; moving the pass threshold after seeing results.

## Output
`templates/business-plans/idea-validation-report.md`, every number tagged `[source]/[calc]/[assumption]`.
