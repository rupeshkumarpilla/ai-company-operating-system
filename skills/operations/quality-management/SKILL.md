---
name: quality-management
description: Run practical quality management for a product business — specifications, inspection checklists, non-conformance reports (NCR), root-cause analysis, corrective and preventive actions (CAPA), supplier quality and complaint trending, aligned with ISO 9001 principles. Use for quality issues, product complaints, QC checklists, audits or setting up a simple QMS.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Quality Management

General-purpose (not medical-device). For regulated sectors (food safety, medical, automotive) the specific
standard (e.g. HACCP/ISO 22000, ISO 13485) applies and a qualified person must sign off.

## Core loop
1. **Define**: product specification and acceptance criteria per SKU/batch.
2. **Inspect**: incoming (supplier), in-process, final; sampling plan stated.
3. **Record NCR**: what, where, batch/lot, quantity, detection point, containment taken.
4. **Root cause**: 5-Why or fishbone; verify the cause with data, not opinion.
5. **CAPA**: corrective action, preventive action, owner, due date, effectiveness check (measurable).
6. **Trend**: complaints and NCRs by type/supplier/SKU monthly; feed into `monthly-business-review`.

## Outputs
NCR + CAPA record (`templates/product-requirements/ncr-capa.md`), QC checklist, monthly quality summary.
Product recalls, customer notifications and regulatory reports are external actions → human approval and
qualified review required.
