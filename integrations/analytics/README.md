# Website analytics (GA4) integration

**Status:** tested-mock (GA4 runReport response -> daily channel rows via integrations/analytics/adapter.py, against synthetic data in integrations/analytics/mock; no live property tested). A template here does **not** mean the integration is connected.

## Purpose
Traffic, conversion and campaign performance.

## Supported capabilities
- run reports
- funnel and channel analysis

## Required permissions
- Read: GA4 property (Viewer)
- Write: none — **every write requires human approval**

## Authentication
Google Cloud service account or OAuth with Viewer role on the property. Secrets live in environment variables or a secret manager, never in this repository.

## API / MCP dependencies
| Name | Type | Licence | Source | URL | Note |
|---|---|---|---|---|---|
| google-analytics-mcp | mcp | Apache-2.0 | official | https://github.com/googleanalytics/google-analytics-mcp |  |

## Setup
1. Enable Analytics Data API
2. Grant Viewer only
3. Configure the MCP server credentials via environment

## Security considerations
- Viewer role only
- Aggregate data; no user-level exports

## Paid requirements
none

## Risk level
medium — see `docs/permissions/permission-model.md`.

## Adapter (read-only)
`python3 integrations/analytics/adapter.py report.json --csv traffic.csv`

A GA4 `runReport` response with dimensions date + sessionDefaultChannelGroup and metrics sessions, keyEvents, purchaseRevenue. Warns when the report has an `(other)` row, is paged, or is sampled or thresholded.
Tests: `tests/test_adapters.py` (synthetic mock in `mock/`).
