# CRM integration

**Status:** tested-mock (HubSpot-shaped deals -> pipeline rows and summary via integrations/crm/adapter.py, against synthetic data in integrations/crm/mock; no live CRM tested). A template here does **not** mean the integration is connected.

## Purpose
Accounts, contacts, deals and pipeline analysis.

## Supported capabilities
- read pipeline
- lead scoring
- draft records (approval)

## Required permissions
- Read: companies, deals, pipeline stages
- Write: create/update records (approval) — **every write requires human approval**

## Authentication
Private app token with minimal scopes (env), or ERPNext CRM via the erpnext integration. Secrets live in environment variables or a secret manager, never in this repository.

## API / MCP dependencies
| Name | Type | Licence | Source | URL | Note |
|---|---|---|---|---|---|
| HubSpot MCP plugins | mcp | Apache-2.0 | official | https://github.com/HubSpot/hubspot-mcp-plugins | low adoption at research time; evaluate |
| ERPNext CRM | api | GPL-3.0 | official | https://docs.frappe.io/erpnext |  |

## Setup
1. Pick the CRM actually used
2. Create least-privilege token
3. Start read-only

## Security considerations
- Contact data is personal data — minimise
- Writes and bulk updates require approval

## Paid requirements
HubSpot tiers may be paid

## Risk level
high — see `docs/permissions/permission-model.md`.

## Adapter (read-only)
`python3 integrations/crm/adapter.py deals.json --stages stages.json --target 50000`

HubSpot CRM v3 deals with amount, dealstage, pipeline, closedate, createdate. Gives open, won and lost deals, open pipeline, win rate and coverage against a target. Pass your pipeline's won and lost stage ids with `--stages`. Deal names, contacts and owners are not copied.
Tests: `tests/test_adapters.py` (synthetic mock in `mock/`).
