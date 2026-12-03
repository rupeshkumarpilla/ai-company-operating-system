# Running workflows

1. **Pick or describe the objective.** `python3 scripts/orchestrate.py list` shows the 17 workflows.
2. **Resolve the plan.** `python3 scripts/orchestrate.py plan "<objective>" --company companies/<slug>/company.json`
   prints steps in waves (same wave = may run in parallel) and every `[HUMAN APPROVAL REQUIRED]` step.
   A non-zero exit means the plan references a missing agent/skill or an ungated external action.
3. **Execute in Claude Code** with the `company-orchestrator` skill. The main session:
   - creates `out/<run-id>/`,
   - briefs each agent with role, skills (names only), inputs and output path,
   - runs parallel waves as subagents only when steps are heavy,
   - summarises each output in ≤ 15 lines.
4. **Review.** `chief-of-staff` checks completeness; conflicts follow
   `skills/executive/company-orchestrator/references/conflict-resolution.md`.
5. **Approve.** At each gate, the session shows exactly what will be sent/published/written and waits.
   Record approvals in `out/<run-id>/approvals.md` (who, what, when).
6. **Deliver.** One consolidated report (`templates/consolidated-plan.md`).

## Failure handling (all workflows)
- Missing data → stop and ask; never fabricate.
- Failed verification → one retry with reviewer notes, then escalate.
- Conflicts → resolution protocol; irreversible or money-moving choices go to the human.

## Data rules
Use synthetic data to practise (`tests/fixtures/`). Real exports go in git-ignored folders and are
stripped of personal data before analysis.
