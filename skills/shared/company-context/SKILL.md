---
name: company-context
description: Load, validate or create the active company's business context (company.json) and render the context files other skills read, such as .agents/product-marketing.md. Use at the start of any business task, when switching companies, or when asked to set up or update company information.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Company Context

All business skills are generic; the company config makes them specific.

## Where it lives
- Template: `companies/_template/company.json` (schema: `companies/company.schema.md`)
- Real companies: `companies/<slug>/company.json` — keep real companies in a **private** fork or outside the repo;
  `companies/*/private/` and `companies/*/data/` are git-ignored.
- Example (synthetic): `companies/honeish-example/`

## Steps
1. Find the active company: env `COMPANY_OS_COMPANY` → `companies/<slug>/company.json`; else ask.
2. Validate: `python3 scripts/company_config.py validate companies/<slug>/company.json`.
3. Render context for third-party skills that expect it:
   `python3 scripts/company_config.py render companies/<slug>/company.json --out <project>/.agents`
   writes `product-marketing.md` (read by the marketing skills) and `company-brief.md`.
4. When creating a new company, interview the user for the required fields only; mark unknowns as `"TBD"`.

## Rules
- Never store credentials, customer personal data, bank details or confidential financials in company.json.
  Integrations are referenced by name; secrets live in the user's environment or secret manager.
- Fields marked `"assumption": true` must be shown as assumptions in deliverables.
