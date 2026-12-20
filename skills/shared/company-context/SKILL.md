---
name: company-context
description: Load, validate, create or improve the active company's business context (company.json) and render the context files other skills read, such as .agents/product-marketing.md. Use at the start of any business task, when switching companies, when onboarding a new company, or when outputs look generic because context is thin.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 2.0.0
---

# Company Context

Generic context produces generic advice. This skill makes every other skill company-specific.

## When to use
- First business task in a session; switching company; a skill asks for product/marketing context.
- Not for storing secrets, raw customer data or financial records — those never go in company.json.

## Inputs
- `companies/<slug>/company.json` (schema `companies/company.schema.md`) or an interview with the owner.
- Optional evidence: website, product catalogue, past reports — to fill fields with facts, not guesses.

## Method
1. Locate config (`COMPANY_OS_COMPANY` or ask). Validate:
   `python3 "${CLAUDE_SKILL_DIR}/scripts/os_run.py" company_config.py validate companies/<slug>/company.json`.
2. **Score context quality** (0–2 each): offering specificity (SKUs, prices), customer segments (who, size,
   need), positioning vs named competitors, quantified objectives (baseline + target + date), constraints
   (margin floor, budget, capacity), markets/currency, integrations. Total < 9/14 → flag "thin context".
3. For thin fields, run the **onboarding interview** (`references/onboarding-interview.md`): ask only questions
   whose answers change decisions; max 8 per round. Unknowns stay `"TBD"`; inferred values get `"assumption": true`.
4. Render for downstream skills:
   `python3 "${CLAUDE_SKILL_DIR}/scripts/os_run.py" company_config.py render companies/<slug>/company.json --out <project>/.agents`.
5. Summarise the context for the orchestrator in ≤ 10 lines (what we sell, to whom, why we win, the
   one metric that matters now, binding constraints).

## Decision rules
- Objective without baseline or deadline → ask; an unmeasurable objective cannot be planned against.
- Positioning claims without a named competitor comparison → mark as assumption.
- `data_classification: real-private` → never commit inside this repository; keep in a private location.
- Conflict between company.json and newer user statements → user statement wins; propose a config update.

## Quality bar
- [ ] Validation passes; context score reported; every assumption flagged.
- [ ] Objectives have metric, baseline (or TBD), target, deadline.
- [ ] No secrets, personal data or confidential financial records in the file.

## Failure modes
- Filling gaps with plausible-sounding invented facts (brand values, market size) — label or leave TBD.
- Treating aspirational positioning as proven differentiation.
- Long questionnaires that exhaust the owner; ask the decision-relevant 20 %.

## Output
Validated company.json, rendered `.agents/product-marketing.md` and `company-brief.md`, and a context summary
with the quality score and the top 3 gaps.
