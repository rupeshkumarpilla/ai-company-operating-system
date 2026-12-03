---
name: web-interface-guidelines
description: Review UI code or a running page against the Vercel Web Interface Guidelines (accessibility, forms, focus, animation, typography, performance, navigation, content) and report concrete file:line issues. Use when asked to review UI, audit a page, check UX best practices or accessibility of web interface code.
license: MIT
metadata:
  origin: original wrapper (ai-company-operating-system); guideline text is third-party MIT (Vercel Labs), see references/PROVENANCE.md
  version: 1.0.0
---

# Web Interface Guidelines review

1. Read `references/guidelines.md` (the rules; third-party, MIT).
2. Read only the files in scope (use grep to locate components first).
3. For each violated rule, report `file:line — rule — fix` grouped by category; skip passing rules.
4. When a dev server is available, confirm keyboard/focus/reduced-motion findings in a real browser.

Upstream also ships this as a `web-design-guidelines` skill in `vercel-labs/agent-skills`; that repo declares MIT
in its README but has no LICENSE file, so it is referenced in `catalog/external-skills.json` instead of vendored.
