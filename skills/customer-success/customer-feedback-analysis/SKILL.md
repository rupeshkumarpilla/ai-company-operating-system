---
name: customer-feedback-analysis
description: Turn customer feedback — reviews, support tickets, surveys, NPS/CSAT comments, returns reasons — into a quantified voice-of-customer analysis with a stable coding frame, theme frequency and severity, trend, segment differences, revenue at risk, representative anonymised quotes and prioritised actions routed to owners. Use for review analysis, voice-of-customer, NPS/CSAT analysis, complaint trends or "what are customers saying".
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 2.0.0
---

# Customer Feedback Analysis

## When to use
Periodic VoC, after launches, complaint spikes, before roadmap or marketing decisions. Not for individual
customer replies — that is support work (drafts, approval to send).

## Inputs
Feedback exports with date, channel, product/SKU, rating/score, text; optional customer segment and order
value. Personal data must be removed before analysis (names, emails, phones, addresses, order IDs).

## Method
1. **Clean**: de-duplicate, remove personal data, record source/date/channel, note sampling bias (reviewers
   skew to extremes; survey responders skew to engaged customers).
2. **Coding frame**: start with `references/coding-frame.md`; read a 50-item sample, adjust to ≤ 12 themes
   with definitions; keep the frame stable across periods so trends are comparable.
3. **Code** each item: theme(s), sentiment (−1/0/+1), severity (1 minor – 3 critical: safety, wrong item,
   unusable), SKU, journey stage (discover, buy, deliver, use, support).
4. **Quantify**: share of mentions by theme, sentiment by theme, change vs prior period, differences by
   segment/channel/SKU. NPS = %promoters (9–10) − %detractors (0–6); report n and margin of error for
   small samples.
5. **Impact**: rank themes by frequency × severity × revenue affected (e.g. repeat-purchase rate of
   customers mentioning the theme vs others, where data allows).
6. **Quotes**: 1–2 short anonymised quotes per top theme that represent the typical case, not the extreme.
7. **Route actions**: product → `product-manager`; defects/packaging → `quality-management`; delivery →
   operations; expectations/messaging → marketing; service → CX. Each with metric and owner.

## Decision rules
- Any safety or health mention → escalate same day regardless of frequency and run `quality-incident-response`.
- n < 30 for a segment → directional only; don't compare percentages.
- A theme rising ≥ 50 % period-on-period with n ≥ 20 → investigate root cause this cycle.
- Praise themes are inputs to marketing copy (with permission rules) — not only complaints matter.

## Quality bar
- [ ] PII removed. [ ] Coding frame documented. [ ] Sample sizes and biases stated.
- [ ] Themes ranked by impact, not just count. [ ] Every top theme has an owner action.

## Failure modes
Word clouds instead of coding; changing the frame each month; treating loud reviews as representative;
quoting extreme comments; no link from insight to owner and metric.

## Output
Theme table (share, sentiment, severity, trend), segment differences, NPS/CSAT with n, quotes, routed
action list, method note. Public replies are drafts requiring approval.
