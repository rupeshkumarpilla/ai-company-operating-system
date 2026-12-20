# CLAUDE.md — working on this repository

- This repo is the AI Company OS source of truth. Keep reusable capabilities (skills/agents/workflows/integrations)
  separate from company data (`companies/`). Never commit secrets or real business/personal data.
- Third-party folders with `PROVENANCE.md` are vendored unmodified — change them only by re-importing.
- After changing skills/agents/workflows/integrations run:
  `python3 scripts/build_catalog.py && python3 scripts/build_department_guides.py && python3 scripts/build_plugin.py && python3 tests/validate.py && python3 -m unittest discover -s tests`
- Plugin check (needs the `claude` CLI): `claude plugin validate .` — expected warnings only: root CLAUDE.md, agents/THIRD_PARTY_AGENTS.md.
- Skills call their own scripts as `"${CLAUDE_SKILL_DIR}/scripts/x.py"`; repository scripts via `scripts/os_run.py` (validator enforces).
- Live evals (use Claude usage, need a logged-in CLI): `python3 scripts/run_evals.py --suite all --label <run>`.
- Scripts must stay Python-stdlib-only. Workflows stay JSON.
- Token economy: read `catalog/*.json` and `docs/department-guides/` before opening individual skills.
- Progress and next phases: `PROGRESS.md`.
