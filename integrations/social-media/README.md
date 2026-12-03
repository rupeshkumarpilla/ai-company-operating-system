# Social media integration

**Status:** documented. A template here does **not** mean the integration is connected.

## Purpose
Plan and draft posts; read engagement metrics.

## Supported capabilities
- read post metrics
- draft content
- schedule (approval)

## Required permissions
- Read: account insights
- Write: publish/schedule posts (approval) — **every write requires human approval**

## Authentication
Platform business APIs (Meta Graph API, LinkedIn, etc.) via OAuth apps owned by the company. Secrets live in environment variables or a secret manager, never in this repository.

## API / MCP dependencies
| Name | Type | Licence | Source | URL | Note |
|---|---|---|---|---|---|
| Meta Graph API | api | proprietary | official | https://developers.facebook.com/docs/graph-api |  |

## Setup
1. Register business app per platform
2. Use a scheduling tool the company already licenses

## Security considerations
- Publishing is always human-approved
- No automated DMs or follow/unfollow automation

## Paid requirements
some schedulers and APIs are paid

## Risk level
high — see `docs/permissions/permission-model.md`.
