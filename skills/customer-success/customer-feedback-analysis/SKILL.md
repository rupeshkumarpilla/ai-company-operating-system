---
name: customer-feedback-analysis
description: Turn customer feedback — reviews, support tickets, surveys, NPS comments, returns reasons — into themed, quantified insights with representative quotes and prioritised product, service and marketing actions. Use for review analysis, voice-of-customer, NPS/CSAT analysis, complaint trends or "what are customers saying".
license: MIT
metadata:
  origin: original (ai-company-operating-system)
  version: 1.0.0
---

# Customer Feedback Analysis

## Process
1. Collect and de-duplicate sources; record source, date and channel per item. Remove personal data
   (names, emails, phone numbers, addresses) before analysis.
2. Code each item: theme (product quality, packaging, delivery, price/value, service, taste/usage, other),
   sentiment, severity, product/SKU.
3. Quantify: theme frequency, sentiment by theme, trend vs previous period, by product/channel.
4. Quotes: 1–2 short, anonymised representative quotes per top theme.
5. Actions: route each theme to an owner (product, operations/quality, marketing, CX) with impact and effort.
6. Feed severe quality themes into `quality-management`; churn signals into `churn-prevention`.

## Output
Theme table, top insights, actions, method and sample size. Replying to reviews publicly is an external action
→ drafts only, human approves.
