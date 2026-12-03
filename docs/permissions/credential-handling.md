# Credential handling

- No secrets in this repository: `.gitignore` blocks `.env*`, keys and `secrets/`; `tests/validate.py` scans for
  common token formats on every CI run.
- Store tokens in the OS keychain, a secret manager, or shell environment variables loaded outside git.
- Use dedicated integration users with read-only roles; separate users for any approved write workflow.
- Prefer OAuth/fine-grained tokens with minimal scopes and expiry. Rotate on staff changes and after incidents.
- Never paste credentials into chat or prompts; agents must refuse to handle raw passwords.
- If a secret is committed: revoke it first, then remove it from history, then document the incident.
