---
name: customer-support-replies
description: Triage customer messages (email, chat, marketplace, social DMs) and draft replies — order status, delivery problems, returns and refunds, product questions, complaints — in the company's voice, with the right remedy and escalation. Use for "answer these customer emails", inbox triage, reply templates (macros) or a support backlog. Drafts only; a human sends. Safety, illness or injury always goes to quality-incident-response.
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Customer Support Replies

Fast, kind, correct — and never a promise the company has not approved.

## When to use
- Daily inbox triage; a specific customer message; building reply templates; clearing a backlog.
- Not for safety or health complaints (→ `quality-incident-response`) or churn programmes (`churn-prevention`).

## Inputs
- The messages (personal data stays in the source system; work with order or ticket ids).
- Policies from company.json (refund/return window, remedies, approvals) and memory (open incidents, decisions).

## Method
0. Recall open incidents and recent decisions from company memory (a known batch issue changes the reply).
1. **Triage** each message: S1 safety/illness/injury/foreign object → stop, hand to `quality-incident-response`
   the same day; S2 order failure (lost, damaged, wrong item, charged twice); S3 question; S4 feedback.
2. **Facts first**: order id, what happened, what the customer asks for; missing facts → ask in the draft.
3. **Remedy** from policy (`references/remedy-matrix.md`); outside policy → mark "needs approval".
4. **Draft** (`references/reply-structure.md`): thanks/acknowledge → answer or remedy → next step and time →
   sign-off. Plain words, no blame, no legal or medical statements.
5. **Log** patterns: ≥ 3 similar issues in a week → note for operations; record incidents in memory.

## Decision rules
- Health, safety, illness, injury, foreign object → S1, never handled as routine.
- Refund/replacement within policy → draft as offered; above policy or goodwill gestures → approval.
- Never admit liability, diagnose, threaten, or promise dates the company cannot keep.
- Reply target: S2 within 24 h, S3 within 48 h (drafts ready for the human sender).

## Quality bar
- [ ] Every message triaged with a severity. [ ] Remedies match policy or are flagged for approval.
- [ ] No personal data copied into notes or memory. [ ] Drafts only, nothing sent.

## Failure modes
Routine reply to a safety complaint; promising refunds outside policy; copy-paste replies that ignore the
question; storing customer emails or addresses in memory; blaming the courier without facts.

## Output
Triage table (ticket id, severity, ask, remedy, approval needed) and one draft per message.
