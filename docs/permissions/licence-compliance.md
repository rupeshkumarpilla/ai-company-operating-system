# Third-party licence compliance

| Case | Handling |
|---|---|
| Licence file permits redistribution (MIT, Apache-2.0) | Vendor unmodified via `scripts/import_skills.py`; keep upstream LICENSE; add PROVENANCE.md; list in THIRD_PARTY_NOTICES.md |
| No redistribution permission | Reference only in `catalog/external-skills.json` with install instructions |
| Unclear (README claim, no LICENSE file, unknown author) | Reference only, status `licence-unclear`, until clarified |
| Copyleft (GPL) tools | Referenced as external dependencies, never vendored |
| Paid services | Documented in `paid_requirements`; free alternatives preferred |

Before adding a source: confirm a LICENSE file, record the commit SHA, review scripts for network calls,
secrets and non-stdlib dependencies, and run `tests/validate.py`.
Apache-2.0 skills keep their `LICENSE.txt`; if you modify one, add a notice of changes as the licence requires.
