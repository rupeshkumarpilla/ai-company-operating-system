# GitHub integration

**Status:** tested-live (repository creation, push and CI in this build). A template here does **not** mean the integration is connected.

## Purpose
Source control, issues, PRs and this repository itself.

## Supported capabilities
- read repos/issues/PRs
- create branches and PRs (approval)
- CI status

## Required permissions
- Read: repo contents, issues, pull requests, actions status
- Write: push branch, open PR, comment — **every write requires human approval**

## Authentication
gh CLI login or fine-grained PAT scoped to the needed repos (env GITHUB_TOKEN, never committed). Secrets live in environment variables or a secret manager, never in this repository.

## API / MCP dependencies
| Name | Type | Licence | Source | URL | Note |
|---|---|---|---|---|---|
| gh CLI | cli | MIT | official | https://cli.github.com |  |
| github-mcp-server | mcp | MIT | official | https://github.com/github/github-mcp-server |  |

## Setup
1. Install gh and run `gh auth login`, or configure github-mcp-server with a fine-grained PAT
2. Grant only the repositories the company uses

## Security considerations
- Use fine-grained tokens with minimum repos and scopes
- Never push to default branch without review
- Never commit secrets; CI secret scan in tests/validate.py

## Paid requirements
none

## Risk level
medium — see `docs/permissions/permission-model.md`.
