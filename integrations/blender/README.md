# Blender integration

**Status:** documented. A template here does **not** mean the integration is connected.

## Purpose
3D product models, renders and web-ready glTF assets.

## Supported capabilities
- inspect scene
- model/material/lighting via Python
- render
- export glTF/GLB

## Required permissions
- Read: local Blender scene
- Write: local .blend and exported files — **every write requires human approval**

## Authentication
local add-on; no account for core features. Secrets live in environment variables or a secret manager, never in this repository.

## API / MCP dependencies
| Name | Type | Licence | Source | URL | Note |
|---|---|---|---|---|---|
| Blender | app | GPL-2.0-or-later | official | https://www.blender.org |  |
| mcp-for-blender | mcp | GPL-3.0 | community | https://github.com/ahujasid/mcp-for-blender | community; copyleft licence — referenced, not vendored |

## Setup
1. Install Blender and the MCP add-on per upstream README
2. Connect the MCP server in Claude Code

## Security considerations
- execute_blender_code runs arbitrary Python in Blender — review scripts
- Optional generators may cost credits; require approval

## Paid requirements
optional third-party asset/AI generators are paid

## Risk level
high — see `docs/permissions/permission-model.md`.
