---
name: design-reference-library
description: Use real-world design-system analyses (VoltAgent/awesome-design-md DESIGN.md collection, MIT) to choose and justify a visual direction — matching references to the product's problem, extracting transferable principles (type scale, spacing, colour roles, component rules, density) and writing a project DESIGN.md. Use when exploring a visual direction, comparing how strong products solve layout, typography, colour or component problems, or writing a project's own DESIGN.md. Not for copying a brand.
license: MIT
metadata:
  origin: original wrapper (ai-company-operating-system); referenced library is third-party
  version: 2.0.0
---

# Design Reference Library ("Awesome Design")

## When to use
Before visual design of a new site/app/brand refresh, or when a design feels generic. Not for implementing
code (use `frontend-design`) or auditing (use `web-interface-guidelines`).

## Inputs
Product type, audience, brand attributes (from company.json), content density, platforms; the library:
```bash
git clone --depth 1 https://github.com/VoltAgent/awesome-design-md ~/.cache/awesome-design-md
```
(MIT, VoltAgent — keep its LICENSE with any excerpt.)

## Method
1. **Define the design problem** in one line (e.g. "premium D2C food shop: trust, appetite appeal, fast
   checkout on mobile").
2. **Select 2–4 references by problem fit**, not by brand fame: similar density, audience and primary task.
3. **Extract principles** into a comparison table: type scale and pairing logic, spacing system, colour
   roles (not hex copying), imagery style, component patterns, motion restraint, accessibility choices.
4. **Synthesise a direction**: 5–7 principles in your own words, each with why it fits our users.
5. **Write DESIGN.md** for the project: tokens (type, spacing, colour roles), components, do/don't, with
   "inspired by" notes; hand to `design-lead` / `frontend-design`.

## Decision rules
- Reference chosen because "it looks cool" but serves a different task/density → drop it.
- Never reuse logos, proprietary illustrations, exact palettes or copy from a reference brand.
- Brand attributes in company.json override reference aesthetics.

## Quality bar
- [ ] Design problem stated. [ ] References justified by fit. [ ] Principles, not pixels, extracted.
- [ ] DESIGN.md produced with tokens and rules. [ ] Contrast targets meet WCAG 2.2 AA.

## Failure modes
Mood-board collage with no rationale; copying a famous brand's look; choosing references from another
product category's density; ignoring accessibility in colour choices.

## Output
Reference comparison table, direction principles, project DESIGN.md.
