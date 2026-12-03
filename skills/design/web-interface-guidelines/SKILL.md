---
name: web-interface-guidelines
description: Review UI code or a running page against the Vercel Web Interface Guidelines (accessibility, forms, focus, animation, typography, performance, navigation, content) plus WCAG 2.2 AA essentials, and report prioritised, fixable issues with file:line references. Use when asked to review UI, audit a page, check UX best practices or accessibility of web interface code, or before shipping a front-end change.
license: MIT
metadata:
  origin: original wrapper (ai-company-operating-system); guideline text is third-party MIT (Vercel Labs), see references/PROVENANCE.md
  version: 2.0.0
---

# Web Interface Guidelines review

## When to use
Pre-merge UI review, design QA, accessibility check. Not for visual direction (`design-reference-library`)
or building UI (`frontend-design`).

## Inputs
Files or components in scope (grep to locate), and a running dev server URL if available. Rules:
`references/guidelines.md` (third-party, MIT).

## Method
1. Read `references/guidelines.md`; read only the files in scope.
2. **Static pass**: semantic HTML, labels and names, focus styles, form behaviour, image alt text,
   reduced-motion handling, typography rules, layout shift risks.
3. **Runtime pass** (when a server is available): keyboard-only walk-through (tab order, visible focus,
   escape/close), 200 % zoom and 320 px reflow, contrast of real colours, screen-reader names via the
   accessibility tree, console errors.
4. **Prioritise**: P1 blocks users (keyboard trap, missing labels, contrast fail on body text, broken
   form submission); P2 degrades (missing states, layout shift); P3 polish.
5. **Report** `file:line — rule — impact — fix` grouped by priority; include a minimal code fix for P1s.

## Decision rules
- Any WCAG 2.2 AA failure on a primary flow (checkout, sign-up, contact) is P1.
- Can't verify at runtime → mark finding "static only".
- Don't report passing rules; don't pad with style preferences.

## Quality bar
- [ ] Every finding has location, rule, impact, fix. [ ] P1s have code-level fixes.
- [ ] Runtime-verified findings labelled. [ ] No duplicate findings.

## Failure modes
Generic checklists without locations; style opinions presented as rules; missing keyboard testing;
contrast judged from design files instead of rendered colours.

## Output
Prioritised findings table, P1 patch suggestions, summary (counts by priority, ship / fix-first verdict).
Upstream also ships `web-design-guidelines` in `vercel-labs/agent-skills` (licence unclear; see
`catalog/external-skills.json`).
