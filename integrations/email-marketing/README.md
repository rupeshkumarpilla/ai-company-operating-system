# Email marketing integration

**Status:** documented. A template here does **not** mean the integration is connected.

## Purpose
Draft campaigns and sequences; read campaign stats.

## Supported capabilities
- read campaign stats
- draft emails
- create drafts in ESP (approval)

## Required permissions
- Read: campaign reports
- Write: create campaign drafts, send (approval) — **every write requires human approval**

## Authentication
ESP API key in environment (e.g. Mailchimp Marketing API). Secrets live in environment variables or a secret manager, never in this repository.

## API / MCP dependencies
| Name | Type | Licence | Source | URL | Note |
|---|---|---|---|---|---|
| Mailchimp Marketing API | api | proprietary | official | https://mailchimp.com/developer/marketing/ |  |

## Setup
1. Use the ESP the company already has
2. Create restricted API key

## Security considerations
- Sending is always human-approved
- Comply with consent/opt-out law
- Do not upload contact lists to unapproved tools

## Paid requirements
ESP plans are usually paid beyond free tiers

## Risk level
high — see `docs/permissions/permission-model.md`.
