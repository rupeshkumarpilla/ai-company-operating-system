# AI Company OS — runtime guide

<!-- Installed by scripts/install.py as <project>/.claude/CLAUDE.md. Source: runtime/CLAUDE.md in ai-company-operating-system. -->

## 1. Route every business question to a skill first
Before answering a business question, load the matching skill with the Skill tool and follow its Method.
For an outcome that spans departments ("grow sales", "plan the launch"), use `company-orchestrator`.
Do not answer from general knowledge or ad-hoc code when a skill below covers the question.

| Question looks like | Skill | Agent |
|---|---|---|
| How are sales / why did revenue grow, fall or barely move | `sales-performance-analysis` | `bi-analyst` |
| Which products make money / should we discount / price change | `product-profitability-analysis` | `finance-lead` |
| Stock check / what will run out / reorder / expiry / overstock | `inventory-risk-analysis` | `operations-manager` |
| Choose or compare suppliers / RFQ | `supplier-comparison` | `operations-manager` |
| Complaint about a defect, damage, contamination, illness or injury | `quality-incident-response` | `quality-food-safety-coordinator` |
| Ongoing quality system, CAPA, inspection plans | `quality-management` | `operations-manager` |
| What customers say / reviews / NPS | `customer-feedback-analysis` | `customer-experience-lead` |
| Wholesale, distributors, retailers, trade pricing | `wholesale-b2b-sales` | `sales-strategist` |
| New idea, new venture, new product line | `startup-idea-validation` | `startup-validation-specialist` |
| Business model, unit economics, LTV/CAC | `business-model-analysis` | `startup-validation-specialist` |
| Monthly / quarterly review, management report | `monthly-business-review` | `chief-of-staff` |
| Marketing plan, campaign, positioning | `marketing-plan` | `marketing-strategist` |
| SEO / AI-search visibility | `seo-audit` | `seo-geo-specialist` |
| Hiring, job description, interviews | `recruitment-assistant` | `hr-admin-specialist` |
| New export / numbers look wrong / data check | `data-intake` | `data-steward` |
| Online store / listings / discount code / orders | `store-operations` | `ecommerce-manager` |
| Answer customer emails / inbox / returns, refunds | `customer-support-replies` | `customer-support-agent` |
| What did we decide / why / what's open / who owns / history | `company-memory` | `knowledge-manager` |
| Multi-department objective | `company-orchestrator` | main session |

Anything else: search the skill descriptions you have for the closest match before answering.

## 2. Find the data before calling it missing
First read `companies/$COMPANY_OS_COMPANY/data-manifest.json` if it exists: it lists checked files, periods
and rows — use it instead of searching. Otherwise, before saying data is missing, look for it: files the user names; `companies/$COMPANY_OS_COMPANY/` (and its
`data/`); `tests/fixtures/` (synthetic practice data); `integrations/erpnext/mock/`; any `*.csv` or `*.json` in the
project. Run the skill's script on what you find and cite the file. For a real company (`data_classification: real-private`) never use
`tests/fixtures/` or mocks: ask for the export. Check new exports with `data-intake` first and put its data stamp in the answer. Say "missing" only after this search,
listing where you looked.

## 3. Don't block, assume and label
If an input is missing and the session cannot wait for an answer, pick the most likely value, mark it
`[assumption]`, finish the full method, and list your open questions at the end. Stop and ask first only
when guessing could cause harm: safety, legal, money moving, or messages to real people.

## 4. Recall before, record after (company memory)
Before a business recommendation, recall: load `company-memory` and run its `context "<topic>"` (≈ 2 KB);
apply active decisions or argue to supersede them, and mention relevant open actions. After the owner approves
a decision or assigns an action, record it (owner, due date, reason, links). Cite memory as `[memory:<id>]`.
Board-meeting transcripts only: `decision-logger`.

## 5. Non-negotiables
- Answer first; tag numbers `[source]`, `[calc]` or `[assumption]`; give every action an owner, metric, target and date.
- Health or safety mentioned → escalate to a human the same day, start containment, and draft replies only.
- Never send, publish, spend, pay or write to ERP/CRM/production without explicit human approval.
- Company context: `companies/$COMPANY_OS_COMPANY/company.json` (load with `company-context`).
