# company.json schema (v1.0)

Required top-level keys: `schema_version`, `data_classification`, `company`, `offering`, `customers`,
`business_model`, `brand`, `objectives`, `markets`, `integrations`, `constraints`, `approvals`.

| Key | Required fields |
|---|---|
| `company` | `name`, `slug`, `industry`, `description`, `stage` |
| `offering` | `products` (array) and/or `services` (array) |
| `customers` | `segments` (array of `{name, description, type}`) |
| `business_model` | `type`, `revenue_streams`, `channels` |
| `brand` | `positioning`, `voice` |
| `objectives[]` | `id`, `statement`, `metric`, `target`, `deadline` |
| `markets` | `primary`, `currency` |
| `integrations` | `available` — ids that must exist under `integrations/` |
| `constraints` | `min_gross_margin_pct` (number) |
| `approvals` | `approvers`, `always_require_approval_for` — must include send, publish, spend, pay |

Any object may carry `"assumption": true`; deliverables must label those values as assumptions.
Validated by `scripts/company_config.py validate` and `tests/validate.py` (including a secret scan).
