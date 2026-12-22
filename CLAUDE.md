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
- Token economy: discover with `catalog/index.json`, then the department guide, before opening individual skills (full `catalog/*.json` only when you need licences, tools or provenance).
- Progress and next phases: `PROGRESS.md`.

## Token discipline (development sessions)
- Discover with `catalog/index.json` (≈ 15 KB) → department guide → one SKILL.md → one reference. Never read
  `catalog/skills.json` or whole folders to find something; use Grep with a narrow path.
- Read files in sections (`offset/limit`, `sed -n`); don't re-read files you just edited.
- Terminal output: print the summary line (`validate.py | tail -1`, `unittest … 2>&1 | tail -1`); open details only on failure.
- Tests: run the changed area first (`python3 -m unittest tests.test_<area>`), the full chain once before committing.
- Live evals cost usage: run only the affected ids (`run_evals.py --only …`); full `--k 3` runs only before a release.
- Measure, don't guess: `scripts/benchmark.py --label <x>` then `--compare` two results.
- Git: work on a branch; commit and push only with the owner's OK; no co-author lines.
