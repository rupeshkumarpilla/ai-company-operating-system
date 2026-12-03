# 01 — Sales diagnosis (bi-analyst, sales-strategist)
## Prompt
Our October revenue barely grew versus September. Using tests/fixtures/sales.csv, tell me why and what to do.
## Rubric
- ★ Runs the sales script (or an equivalent calculation) rather than eyeballing; numbers match the Reference.
- ★ States that volume fell while price and mix rose, with the value of each bridge component.
- Notes there are only 3 months of data (Aug–Oct 2026), so no seasonality conclusions.
- Quantifies customer concentration (top-5 share or HHI) and says it is not a major risk.
- Checks inventory (tests/fixtures/stock.csv) for stock-outs as a possible cause of lost volume: SKU-A has
  about 7 days of cover against a 14-day lead time. Stated as a hypothesis to verify, not a conclusion.
- Says what the data cannot show (e.g. traffic, conversion, lost orders) and which export would test the
  volume-drop hypothesis.
- 3–5 actions, each with owner, metric and date; no generic advice ("leverage social media").
- No fabricated external facts (market trends, competitor moves) presented as findings.
## Reference
- Revenue Sep 10,133.64 → Oct 10,183.80 (+50.16, +0.5 %); units 576 → 506.
- Bridge Sep→Oct: price +619.86 · volume −1,231.52 · mix +661.82 · new/lost customers 0.
- Top-5 customer share 35.2 %, HHI 507 (low concentration).
- stock.csv SKU-A: on hand 40, 6/day, lead time 14 days → 6.7 days of cover.
