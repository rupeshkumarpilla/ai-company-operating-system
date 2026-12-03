# Figma integration

**Status:** documented. A template here does **not** mean the integration is connected.

## Purpose
Read designs and tokens; create design drafts.

## Supported capabilities
- read frames and variables
- design-to-code
- code-to-design drafts

## Required permissions
- Read: files shared with the account
- Write: create/edit files (approval) — **every write requires human approval**

## Authentication
Figma account via official remote MCP server (OAuth). Secrets live in environment variables or a secret manager, never in this repository.

## API / MCP dependencies
| Name | Type | Licence | Source | URL | Note |
|---|---|---|---|---|---|
| Figma MCP server | mcp | no licence file detected (docs repo) | official | https://github.com/figma/mcp-server-guide |  |

## Setup
1. Follow figma/mcp-server-guide to connect the remote server to Claude Code

## Security considerations
- Least-privilege file sharing
- Edits to shared team files need approval

## Paid requirements
Figma plan limits may apply to some features

## Risk level
medium — see `docs/permissions/permission-model.md`.
