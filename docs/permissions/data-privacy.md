# Data privacy and data separation

| Class | Where it may live | Example |
|---|---|---|
| Synthetic | anywhere in this repo | `tests/fixtures/`, `companies/honeish-example/` |
| Template | this repo | `companies/_template/` |
| Real business (non-personal) | private fork or outside repo; git-ignored folders | real company.json, exports |
| Personal data (customers, staff, candidates) | source systems only; minimal extracts, deleted after use | CRM contacts, CVs |

Rules: minimise and pseudonymise before analysis; aggregate in reports; respect data-protection law of each
market (e.g. GDPR/UK GDPR, local equivalents); no customer data in prompts to tools that are not approved by the company.
