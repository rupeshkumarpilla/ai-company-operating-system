# ERPNext / Frappe integration

**Status:** tested-mock (inventory and sales analysis against synthetic ERPNext-shaped JSON in integrations/erpnext/mock; no live connection tested). A template here does **not** mean the integration is connected.

## Purpose
Read inventory, sales, purchasing and accounting data; propose (never auto-post) ERP writes.

## Supported capabilities
- read Items, Bins, Sales Invoices, Purchase Orders, Suppliers, GL
- inventory risk from Bin data (tested with mock)
- draft documents for approval

## Required permissions
- Read: Item, Bin, Sales Invoice, Purchase Order, Supplier, Stock Ledger Entry, GL Entry (finance role only)
- Write: Purchase Order draft, Stock Entry draft (approval) — **every write requires human approval**

## Authentication
Frappe API key/secret of a dedicated read-only API user (env ERPNEXT_API_KEY / ERPNEXT_API_SECRET, never committed). Secrets live in environment variables or a secret manager, never in this repository.

## API / MCP dependencies
| Name | Type | Licence | Source | URL | Note |
|---|---|---|---|---|---|
| Frappe REST API | api | MIT (frappe) | official | https://docs.frappe.io/framework/user/en/api/rest |  |
| frappe/mcp | mcp | MIT | official | https://github.com/frappe/mcp | repository is archived — do not rely on it for new setups |
| erpnext-mcp-server | mcp | MIT | community | https://github.com/rakeshgangwar/erpnext-mcp-server | community; review code before use |

## Setup
1. Create a dedicated ERPNext user with a read-only role profile
2. Generate API key/secret for that user; store in the shell environment or a secret manager
3. Point a reviewed MCP server or a small REST client at the site URL
4. Test against a demo/staging site first

## Security considerations
- Read-only role by default; separate approval for any write
- Never connect to production first
- Log every write with the approving human
- No customer personal data in prompts beyond what the task needs

## Paid requirements
none

## Risk level
high — see `docs/permissions/permission-model.md`.
