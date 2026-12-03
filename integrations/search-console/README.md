# Google Search Console integration

**Status:** documented. A template here does **not** mean the integration is connected.

## Purpose
Search queries, pages, indexing for SEO/GEO.

## Supported capabilities
- query performance
- page indexing status

## Required permissions
- Read: Search Console property (restricted user)
- Write: none — **every write requires human approval**

## Authentication
OAuth or service account added as restricted user. Secrets live in environment variables or a secret manager, never in this repository.

## API / MCP dependencies
| Name | Type | Licence | Source | URL | Note |
|---|---|---|---|---|---|
| google-search-console-mcp | mcp | MIT | community | https://github.com/surendranb/google-search-console-mcp | community; review before use |

## Setup
1. Add a restricted user
2. Configure credentials via environment

## Security considerations
- Restricted (read) permission
- Review community server code before installing

## Paid requirements
none

## Risk level
medium — see `docs/permissions/permission-model.md`.
