# Claude Code integration

**Status:** documented (install script tested against a temp directory; not tested inside Claude Code in CI). A template here does **not** mean the integration is connected.

## Purpose
Host runtime that loads skills, agents and runs the orchestrator.

## Supported capabilities
- load skills and agents
- run workflows
- subagent dispatch (main session only)

## Required permissions
- Read: project files
- Write: project files in the working repo — **every write requires human approval**

## Authentication
Anthropic account login in Claude Code. Secrets live in environment variables or a secret manager, never in this repository.

## API / MCP dependencies
| Name | Type | Licence | Source | URL | Note |
|---|---|---|---|---|---|
| Claude Code | cli | proprietary | official | https://docs.claude.com/en/docs/claude-code |  |

## Setup
1. Clone repo
2. Run `python3 scripts/install.py --target <project>/.claude --departments ...`
3. Open the project in Claude Code

## Security considerations
- Use project-level install, not global, until reviewed
- Keep permission mode at default/ask for external tools
- Review .claude/settings.json allow-lists

## Paid requirements
none

## Risk level
medium — see `docs/permissions/permission-model.md`.
