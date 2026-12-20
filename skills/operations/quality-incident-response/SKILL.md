---
name: quality-incident-response
description: Respond to a product quality or safety incident — customer complaints about broken seals, damage, contamination, foreign objects, wrong product, spoilage, illness or injury. Triage severity, escalate, contain affected batches, trace lots, describe the problem with is / is-not, plan root cause across process, supplier and transport, open an NCR, assess recall and regulator notification with a qualified human, and draft (never send) customer replies. Use as soon as complaints suggest a defect or any health or safety risk.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Quality Incident Response

The first hours matter most. Protect customers, preserve evidence and keep humans in control of the decisions.
For the ongoing quality system (inspection plans, CAPA trending) use `quality-management` afterwards.

## When to use
Any complaint or internal finding suggesting a defect, contamination, packaging failure or health/safety effect,
even a single report that mentions illness or injury. Not for routine service complaints (late delivery, price).

## Inputs
Complaint details (date, channel, product, batch/lot and best-before code, photos, symptoms if any), sales and
shipment records by batch, production/packing records, supplier lots for components (e.g. lids, seals, jars),
storage and transport records. Missing batch codes → ask the customer (via an approved reply) and trace by
order date meanwhile.

## Method
0. **Recall first** (company memory, ≈ 2 KB): if `companies/<slug>/memory/` exists, run
   `python3 "${CLAUDE_SKILL_DIR}/../company-memory/scripts/memory.py" context "<the product, batch and supplier>"`
   (plugin install: `${CLAUDE_SKILL_DIR}/../../shared/company-memory/scripts/memory.py`). Apply active
   decisions, cite `[memory:<id>]`, and name open or overdue items it lists. Then use current data.
1. **Triage within the hour.** Severity: **S1** illness, injury, foreign body or possible contamination;
   **S2** broken seal or packaging integrity failure with no reported harm; **S3** cosmetic. Any S1 →
   same-day escalation to the owner and the person responsible for food/product safety. Record the time.
2. **Contain.** Quarantine suspect stock in all locations (warehouse, retail partners, in transit); pause
   shipments of affected batches; keep retained samples and returned units as evidence. Count units by batch:
   produced, in stock, shipped, sold.
3. **Describe with is / is-not**: which product/batch/date/channel/region/packaging line **is** affected, and
   which comparable ones **are not**. The contrast narrows the cause.
4. **Trace** (`references/traceability-worksheet.md`): batch → production date and line → component supplier
   lots (seal, lid, jar, raw material) → storage → carrier and route → customers who received it.
5. **Root-cause plan across all three areas**: **process** (filling temperature, capping torque, sealing
   equipment, operator steps); **supplier** (component lot defects, specification changes, supplier CoA/test
   data — request a supplier investigation); **transport and storage** (drops, heat, pressure, handling). For
   food: also product stability (moisture, fermentation) where relevant. Verify the cause with data or tests.
6. **NCR**: open a record with `templates/product-requirements/ncr-capa.md`, including containment
   quantities, the is/is-not table, the trace and the root-cause plan with owners and dates.
7. **Recall and regulator assessment**: prepare the facts (hazard, batches, distribution, units on the
   market) for a **qualified human decision** on withdrawal, recall, customer notice and regulator
   notification, under the rules of the market (for example, the local food-safety authority). Do not decide.
8. **Customer replies (drafts only)**: acknowledge, apologise, ask for batch code, purchase date and place,
   photos, and to keep the product; offer the standard remedy (refund or replacement), and for any illness
   advise them to seek medical advice from a professional. No admission of liability and no medical opinion.
   The owner approves before sending; for S1 (illness, injury, foreign object) the drafts also need review by
   a qualified food-safety person or legal adviser first — say so on every draft.
9. **Close the loop**: CAPA through `quality-management`; supplier corrective action request if a component is
   implicated; update the complaint trend.

## Decision rules
- Any S1 report, even one → escalate the same day and quarantine the batch while investigating.
- Two or more S2 reports on the same batch in a week → treat as a batch issue, not isolated.
- Cause not verified → keep containment in place; don't release stock on a hypothesis.
- Component-related evidence (several batches sharing a seal/lid lot) → the supplier investigation is mandatory.
- Recall, withdrawal, public notices and regulator contact are human decisions with qualified advice.

## Quality bar
- [ ] Severity and escalation time recorded. [ ] Containment quantities by batch.
- [ ] Is / is-not table. [ ] Trace covers process, supplier lots and transport.
- [ ] NCR opened with owners and dates. [ ] Recall/regulator facts prepared for a human decision.
- [ ] Customer replies drafted, not sent, no liability or medical claims; ask batch code, purchase date, photos.
- [ ] S1 drafts flagged for food-safety or legal review before the owner approves sending.

## Failure modes
Treating a health complaint as customer service; replying before containing; blaming transport without
evidence; ignoring the component supplier; destroying evidence; releasing stock before the cause is verified;
promising refunds or making statements that need legal review.

## Output
Incident brief (severity, escalation, containment status), is / is-not table, traceability table, root-cause
plan, NCR record, recall/regulator fact sheet for the human decision, and customer reply drafts.

**Answer must include** (check before replying):
- [ ] a check for other complaints or returns on the same batch before sizing the problem
- [ ] a timeline with owners: today, within 48 hours, within one week
- [ ] public statements and social posts listed as approval-gated
