---
description: Set up or check the active company profile (company.json) that every skill reads.
argument-hint: "[company slug]"
---

Company: $ARGUMENTS

Load the `company-context` skill and follow it. If a slug is given, validate `companies/<slug>/company.json`;
otherwise look for the profile named by `COMPANY_OS_COMPANY`, and if there is none, run the skill's short owner
interview and draft a new profile from the template in `${CLAUDE_PLUGIN_ROOT}/companies/_template/`.
Never invent company facts: unknown values stay as labelled placeholders. Real company data belongs in the
user's private project, not in the plugin folder.
