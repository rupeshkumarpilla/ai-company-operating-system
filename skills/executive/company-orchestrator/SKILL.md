---
name: company-orchestrator
description: Coordinate the AI Company OS across departments for a business objective (e.g. "increase company sales", "launch product X", "prepare the monthly review"). Use when a request spans more than one department, names a business outcome rather than a single task, or asks for "the company", "the team" or a coordinated plan.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Company Orchestrator

Runs in the **main session**. Claude Code subagents cannot spawn other subagents, so the main session plans,
dispatches department agents, and consolidates. Keep each brief short; agents load their own skills.

## 0. Load context (once)
1. Read the active company config: `companies/<active>/company.json` (path from `COMPANY_OS_COMPANY` or ask).
   If missing, use `companies/_template/company.json` and say every answer is generic.
2. Read `catalog/routing.json` (objective keyword → workflows/departments). Do **not** read every skill.

## 1. Understand the objective
Restate it as: outcome, metric, horizon, constraints (from company config), and what is out of scope.
Ask at most 3 clarifying questions, only when the answer changes the plan.

## 2. Pick a workflow or compose one
- If a workflow in `workflows/**/*.workflow.json` matches, use it (`python3 scripts/orchestrate.py plan "<objective>"`
  prints the resolved plan, DAG order and approval gates).
- Otherwise compose steps using the same schema (`workflows/schema.md`) and the role map in `catalog/roles.json`.

## 3. Decompose and assign
For each step: one owning agent, the skills it should load (names only), inputs, expected output file under
`out/<run-id>/`, and `depends_on`. Steps with no dependency between them may run as parallel subagents.
Spawn a subagent only when the step needs isolated context or parallelism; do short steps inline.

## 4. Execute research before drafts
Order: evidence (research/analysis) → synthesis → drafts → review. Every claim in a deliverable cites a source,
a dataset, or is labelled **assumption**.

## 5. Review and resolve conflicts
Use `references/conflict-resolution.md`. Typical conflicts: marketing wants spend vs finance cash limits; sales wants
discounts vs margin floors. Resolve against company objectives and constraints; record the decision with
`decision-logger` when it matters.

## 6. Approval gates (never skip)
Stop and ask the human before any step whose `action` is `external_action` (sending, publishing, posting,
paying, writing to ERP/CRM/production). Present exactly what will happen. See `docs/permissions/approval-gates.md`.

## 7. Consolidate
Deliver one report: objective, summary, prioritized actions (owner, effort, impact, metric), evidence, risks,
open questions, approvals needed. Template: `templates/consolidated-plan.md`.

## Token rules
Reference skills by name; never paste skill bodies into briefs. Pass file paths, not file contents. Summarize
agent outputs to ≤ 15 lines before the next step.
