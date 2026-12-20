---
name: data-intake
description: Check and normalise a business data export (sales, costs, stock, suppliers from Shopify, ERPNext or spreadsheets) before any analysis — map columns, parse dates and numbers, flag duplicates, returns, mixed currencies, stale data and personal-data columns, and stamp the data period on every answer. Use whenever a new or real export is analysed, a number looks wrong, or data comes from a source the analysis scripts have not seen.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Data Intake

Wrong inputs give confident wrong answers. Check the file before the analysis, not after.

## When to use
- Before the first analysis of any real export, and whenever the source, format or period changes.
- Not needed for the bundled practice files in `tests/fixtures/` (already canonical).

## Inputs
- The export file; its kind (`sales`, `costs`, `stock`, `suppliers`); optional `map.json` naming columns.
- Canonical columns: `references/canonical-columns.md`.

## Method
1. `python3 "${CLAUDE_SKILL_DIR}/scripts/data_check.py" <file> --kind <kind> --json`.
2. **BLOCK** items: fix first (name columns with `--map`, split currencies, repair the export). Never analyse a
   file the check calls NOT USABLE.
3. **WARN** items: decide and state each (returns netted, duplicates removed, ambiguous date order confirmed).
4. Write the clean file: `--write-clean <name>.clean.csv`; run the analysis scripts on it. Record the check with
   `--manifest companies/<slug>/data-manifest.json` so later sessions find the data with one read.
5. Put the stamp (`[data: file, first–last date, rows, checked date]`) at the top of the answer.

## Decision rules
- Data older than 35 days → say results describe the past; ask for a fresh export before decisions.
- < 13 months of sales → no seasonality conclusions.
- Personal-data columns (email, phone, address, names) → drop from working copies; use customer ids.
- Real company (`data_classification: real-private`) → never fall back to `tests/fixtures/`; ask for the export.

## Quality bar
- [ ] Check ran; no BLOCK items left. [ ] Every WARN item has a stated decision.
- [ ] Analysis used the clean file. [ ] Data stamp shown in the answer.

## Failure modes
Analysing before checking; silently netting returns; summing mixed currencies; trusting day/month order;
copying personal data into reports or memory; using practice data for a real company.

## Output
Intake note: mapping used, BLOCK/WARN decisions, clean file path, data stamp.
