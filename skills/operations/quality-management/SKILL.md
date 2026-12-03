---
name: quality-management
description: Run practical quality management for a product business — specifications and acceptance criteria, sampling and inspection plans, non-conformance reports (NCR), containment, root-cause analysis (5-Why, fishbone, is/is-not), corrective and preventive actions (CAPA) with effectiveness checks, supplier quality and complaint trending, aligned with ISO 9001 principles. Use for quality issues, product complaints, QC checklists, audits, supplier defects or setting up a simple QMS.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 2.0.0
---

# Quality Management

General-purpose. Regulated sectors (food safety HACCP/ISO 22000, medical ISO 13485, automotive) add
mandatory requirements; a qualified person must sign off there.

## When to use
Complaint trends, supplier quality issues, audit preparation, setting up QC, CAPA follow-up. A live incident
(new defect or safety complaint) starts with `quality-incident-response`; recall or regulatory notification
decisions → escalate immediately (human + qualified advice).

## Inputs
Specification and acceptance criteria; defect/complaint records with batch/lot; process and supplier
information; production and inspection records.

## Method
1. **Contain first** (hours, not days): quarantine suspect batches, stop shipment if safety is possible,
   assess what has reached customers. Record actions and quantities.
2. **Describe precisely** (is / is-not): what, where, when, how many, which batches — and where it does
   *not* occur. The contrast points to the cause.
3. **Root cause**: 5-Why on the occurrence **and** on why detection failed; fishbone across materials,
   method, machine, people, measurement, environment. Verify the cause by reproducing it or with data;
   "human error" is never a root cause — ask why the process allowed it.
4. **CAPA**: corrective action removing the verified cause; preventive action for similar products/
   processes; owner, due date; effectiveness check with metric and period (e.g. zero recurrence in next
   10 batches; defect rate < x %).
5. **Inspection plan**: risk-based — critical characteristics 100 % or tight sampling; record sampling plan
   and acceptance number (use a recognised sampling standard where required).
6. **Trend monthly**: complaints per 1,000 units, NCRs by cause/supplier/SKU, cost of poor quality (scrap,
   rework, returns, refunds). Feed `monthly-business-review`.
7. **Supplier quality**: incoming inspection results drive `vendor-management` scorecards and
   `supplier-comparison` weights.

## Decision rules
- Any potential safety/health impact → stop shipment and escalate the same day.
- Root cause not verified → CAPA stays open; no "closed – monitored" without data.
- Recurrence after CAPA → the cause was wrong or the fix not systemic; reopen with a deeper analysis.
- Same supplier causes ≥ 2 NCRs in a quarter → formal supplier corrective action request.

## Quality bar
- [ ] Containment recorded with quantities. [ ] Is/is-not description. [ ] Verified root cause.
- [ ] CAPA with owner, date and measurable effectiveness check. [ ] Trend updated.

## Failure modes
Jumping to a fix before containment; blaming operators; closing CAPAs on implementation instead of
effectiveness; inspecting quality in rather than fixing the process; no batch traceability.

## Output
NCR + CAPA record (`templates/product-requirements/ncr-capa.md`), inspection plan, monthly quality summary.
Recalls, customer notifications and regulatory reports are external actions requiring approval and qualified review.
