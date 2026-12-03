# Local data analytics integration

**Status:** tested (tests/e2e run the scripts on synthetic data). A template here does **not** mean the integration is connected.

## Purpose
Analyse exported CSV/JSON with the bundled stdlib scripts.

## Supported capabilities
- sales performance
- profitability
- inventory risk
- supplier scoring

## Required permissions
- Read: local export files
- Write: local output files — **every write requires human approval**

## Authentication
none. Secrets live in environment variables or a secret manager, never in this repository.

## API / MCP dependencies
| Name | Type | Licence | Source | URL | Note |
|---|---|---|---|---|---|
| Python 3 standard library | runtime | PSF | official | https://docs.python.org/3/ |  |

## Setup
1. Export data to CSV/JSON
2. Run the skill scripts; see tests/e2e for examples

## Security considerations
- Keep real exports in git-ignored folders
- Remove personal data before analysis

## Paid requirements
none

## Risk level
low — see `docs/permissions/permission-model.md`.
