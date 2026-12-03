# Permission model (least privilege)

| Tier | Examples | Default | Who can do it |
|---|---|---|---|
| T0 Read local | read repo, fixtures, exports provided by the user | allowed | all agents |
| T1 Read external public | web research | allowed, sources cited | research/marketing/sales agents |
| T2 Read connected systems | ERPNext, analytics, CRM, accounting (read-only roles) | allowed once the integration is configured read-only | role-matched agents |
| T3 Write local drafts | files in `out/<run-id>/`, code on a branch | allowed | all agents (developers on branches only) |
| T4 External write | send email/DM, publish/post, ad spend, ERP/CRM writes, PR merge, deploy | **human approval every time** | proposed by agents, executed only after approval |
| T5 Prohibited | payments, money transfers, journal posting, trades, credential entry, disabling security controls | **never automated** | humans only, outside this system |

## Agent tool allow-lists
Each agent's `tools:` frontmatter is explicit. Only `full-stack-developer` has `Edit`; only developer,
QA, BI, finance, operations and marketing-analytics agents have `Bash` (to run stdlib analysis scripts or tests).
No agent is granted MCP write tools by this repository.

## Integration credentials
Dedicated service users with read-only roles; tokens in environment variables or a secret manager; rotated;
never in prompts, files or commits. See `credential-handling.md`.

## Auditability
- Every run writes its steps, sources and approvals to `out/<run-id>/`.
- Decisions with trade-offs are logged via `decision-logger`.
- Git history records all changes to skills, agents and workflows; CI validates every change.
