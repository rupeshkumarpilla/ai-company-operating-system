"""Command centre core (stdlib only): event store, policy gate, usage, verification, incidents, reports.

Everything is file based and lives in the company's ops folder (companies/<slug>/ops/, git-ignored):
  events.jsonl   append-only, hash-chained activity log (the single source for every view)
  registry.json  agent status, authority level and department
  config.json    the company's overrides of catalog/ops-defaults.json
  incidents/     one JSON per incident
  outcomes.jsonl verified business outcomes
  canary.json    live rollout state
The ops folder resolves from --ops, $COMPANY_OS_OPS, or companies/$COMPANY_OS_COMPANY/ops.
"""
