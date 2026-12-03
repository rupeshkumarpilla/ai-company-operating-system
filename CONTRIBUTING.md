# Contributing

## Adding a third-party skill
1. Confirm a LICENSE **file** permits redistribution (MIT/Apache-2.0/BSD). README claims alone are not enough.
2. Inspect SKILL.md, scripts (network calls, secrets, non-stdlib deps), and paid API requirements.
3. Add the source (full commit SHA) and entry to `catalog/import-manifest.json`; run
   `python3 scripts/import_skills.py --clones <dir-with-clones>`.
4. Otherwise add it to `catalog/external-skills.json` with status and install instructions.
5. Update `catalog/repositories.json` with the research decision.

## Adding an original skill or agent
- Skill: `skills/<dept>/<kebab-name>/SKILL.md` with `name`, `description` (what + when), `license: MIT`,
  `metadata.origin: original`. Keep SKILL.md short; put detail in `references/`; scripts stdlib-only.
- Agent: only for a real capability gap. Explicit least-privilege `tools:`. Prefer mapping a new role in
  `catalog/roles.json` to an existing agent.

## Adding a workflow
Follow `workflows/schema.md`. Every `external_action` step needs a human approval gate.

## Before opening a PR
```bash
python3 scripts/build_catalog.py && python3 scripts/build_department_guides.py
python3 tests/validate.py && python3 -m unittest discover -s tests -v
```
Use a branch, keep commits focused, never commit secrets or real business/personal data.
