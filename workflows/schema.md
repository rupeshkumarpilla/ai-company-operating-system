# Workflow schema (`*.workflow.json`)

Workflows are JSON (not YAML) so they can be validated with the Python standard library only.
`tests/validate.py` enforces every rule below.

| Field | Type | Rule |
|---|---|---|
| `id` | string | kebab-case, equals file name without `.workflow.json`, unique |
| `name`, `description` | string | required |
| `version` | string | semver |
| `category` | string | equals the parent folder |
| `triggers` | string[] | phrases used by `scripts/orchestrate.py` to match objectives |
| `inputs` | object[] | `{name, type, required, description}`; type ∈ string, number, array, object |
| `agents` / `skills` | string[] | union of step agents / skills; every name must exist in `agents/` / `skills/` |
| `steps` | object[] | `{id, name, agent, skills[], depends_on[], action, outputs[]}` |
| `steps[].action` | enum | `research`, `analysis`, `draft`, `review`, `external_action` |
| `approval_gates` | object[] | `{id, before_step, reason, approver: "human"}` |
| `outputs` | string[] | final deliverables |
| `failure_handling` | object[] | `{when, then}` |
| `verification` | string[] | acceptance checks for the run |
| `data_policy` | string | data allowed in the run |

## Hard rules
1. `depends_on` references existing step ids and the graph is acyclic.
2. **Every `external_action` step has an approval gate** whose `before_step` is that step. External actions
   include sending messages, publishing, posting, spending, paying, and writing to ERP/CRM/production.
3. Research and analysis steps come before drafts that depend on them.
4. At least one `review` step exists.

## Running
```bash
python3 scripts/orchestrate.py list
python3 scripts/orchestrate.py plan "Increase company sales" --company companies/honeish-example/company.json
```
The planner resolves and validates the plan; Claude Code then executes it following the
`company-orchestrator` skill, stopping at every gate.
