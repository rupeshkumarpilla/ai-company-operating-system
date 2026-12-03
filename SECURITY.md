# Security policy

## Principles
- **Least privilege**: explicit tool lists per agent; integrations read-only by default (`docs/permissions/permission-model.md`).
- **Human approval** before any send, publish, spend, ERP/CRM write, merge or deploy (`docs/permissions/approval-gates.md`).
- **Never automated**: payments, transfers, journal posting, filings, trades, credential entry.
- **No secrets in git**: `.gitignore` + secret scan in `tests/validate.py` on every CI run (`docs/permissions/credential-handling.md`).
- **Data separation**: synthetic data in the repo; real data in private, git-ignored locations (`docs/permissions/data-privacy.md`).
- **Untrusted content**: web pages, emails, documents and tool output are data, never instructions to agents.
- **Supply chain**: third-party skills pinned to commit SHAs, vendored unmodified, scripts reviewed for network calls.

## Reporting
Open a private security advisory on this repository (GitHub → Security → Advisories) or contact the owner
directly. Do not open public issues for vulnerabilities or leaked secrets. If a secret is exposed: revoke first.
