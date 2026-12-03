# CRM integration

**Status:** documented. A template here does **not** mean the integration is connected.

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
