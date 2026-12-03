# Companies

Reusable capabilities live in `skills/`, `agents/`, `workflows/`. **Company-specific information lives only here.**

| Folder | Purpose |
|---|---|
| `_template/` | Copy to start a new company |
| `honeish-example/` | Synthetic demonstration (placeholders + labelled assumptions) |

Rules:
- Real company configs belong in a private fork or outside this repo. `companies/*/private/` and
  `companies/*/data/` are git-ignored for local working files.
- No credentials, personal data, bank details or confidential financials in `company.json`.
- `data_classification` must be `template`, `synthetic-example` or `real-private`; validation fails on
  `real-private` inside this repository.

```bash
cp -r companies/_template companies/acme
python3 scripts/company_config.py validate companies/acme/company.json
python3 scripts/company_config.py render companies/acme/company.json --out /path/to/project/.agents
```
Schema: `companies/company.schema.md`.
