# Integrations index

Each folder in `integrations/` has `integration.json` (machine-readable) and `README.md` (purpose,
capabilities, permissions, auth, MCP/API dependencies, setup, security, paid requirements, status).

| Status | Meaning |
|---|---|
| `documented` | Template and instructions only — **not connected, not tested** |
| `tested-mock` | Exercised in CI against synthetic, offline mock data only |
| `tested` | Local scripts exercised in CI |
| `tested-live` | Used for real during the build (GitHub only) |

Current status table: `catalog/integrations.json`. A configuration template existing does **not** mean an
integration is connected.
