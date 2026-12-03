# Finance and accounting integration

**Status:** documented. A template here does **not** mean the integration is connected.

## Purpose
Read P&L, balance sheet, cash and AR/AP for analysis.

## Supported capabilities
- read reports
- month-end checklists
- variance analysis

## Required permissions
- Read: reports, trial balance
- Write: none by default — no journal posting, no payments — **every write requires human approval**

## Authentication
Read-only accountant/report role in ERPNext Accounts, Xero or QuickBooks. Secrets live in environment variables or a secret manager, never in this repository.

## API / MCP dependencies
| Name | Type | Licence | Source | URL | Note |
|---|---|---|---|---|---|
| ERPNext Accounts | api | GPL-3.0 | official | https://docs.frappe.io/erpnext |  |
| Xero API | api | proprietary | official | https://developer.xero.com |  |
| QuickBooks Online API | api | proprietary | official | https://developer.intuit.com |  |

## Setup
1. Grant report/read-only role
2. Prefer exported reports for first runs

## Security considerations
- No payment, posting or filing capability is provided by this repository
- Financial outputs need qualified review

## Paid requirements
accounting platform subscription

## Risk level
high — see `docs/permissions/permission-model.md`.
