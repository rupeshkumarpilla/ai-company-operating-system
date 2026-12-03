# Example run: "Increase company sales" (synthetic HONEISH example)

All numbers below come from **synthetic** fixtures (`tests/fixtures/`, `integrations/erpnext/mock/`), produced
by running the commands shown. This illustrates the deterministic parts of a run; research, drafting and
review are performed by Claude Code agents and are not simulated here.

## 1. Resolve the plan
```
$ python3 scripts/orchestrate.py plan "Increase company sales" --company companies/honeish-example/company.json
Objective: Increase company sales
Workflow:  company-growth-program  valid=True
  wave 1: baseline         bi-analyst                     analysis
  wave 1: competitors      market-research-analyst        research
  wave 1: customers        market-research-analyst        research
  wave 2: positioning      marketing-strategist           draft
  wave 3: marketing        marketing-strategist           draft
  wave 3: sales            sales-strategist               draft
  wave 4: finance          finance-lead                   analysis
  wave 4: ops              operations-manager             analysis
  wave 5: synthesis        ai-ceo-strategist              review
  wave 6: qa               chief-of-staff                 review
```
Waves 1–4 can run partly in parallel; synthesis waits for finance and operations.

## 2. Baseline (bi-analyst → sales-performance-analysis)
```
Total revenue: 30,361.44 over 180 lines
Latest month MoM growth: 0.5%
Bridge 2026-09->2026-10: price +619.86 volume -1,231.52 mix +661.82 new +0.00 lost +0.00 = +50.16
Top SKUs: SKU-B, SKU-D, SKU-A, SKU-C, SKU-E
Top-5 customer share: 35.2%  HHI: 507
```

## 3. Margin check (finance-lead → product-profitability-analysis, floor 35 % from company.json, testing a 10 % price cut)
```
Blended margin 44.3% on revenue 28,774.69
SKU-B        star           margin   47.2% contribution     5,945.50  vol needed 26.9%
SKU-D        star           margin   48.3% contribution     5,139.64  vol needed 26.1%
SKU-A        review         margin   42.3% contribution     1,438.48  vol needed 30.9%
SKU-C        review         margin   10.8% contribution       230.27  vol needed 1322.9%  <-- below floor
Pareto (80% of contribution): SKU-B, SKU-D
Missing cost data: SKU-E
```

## 4. Supply capacity (operations-manager → inventory-risk-analysis on mock ERPNext bins)
```
SKU-A        A cover     6.7d  ROP   126.0  risks stockout           reorder 86
SKU-C        B cover    42.5d  ROP    68.0  risks expiry             reorder 0
SKU-B        A cover   450.0d  ROP    56.0  risks overstock          reorder 0
SKU-E        C cover      n/a  ROP     0.0  risks no_demand          reorder 0
SKU-D        A cover    40.0d  ROP   185.0  risks -                  reorder 0
Overstock/no-demand value tied up: 12,825.00
```

## 5. What the orchestrator would do with this
- **Conflict:** marketing may propose a discount on SKU-C to move expiring stock, but SKU-C is already below the
  35 % margin floor → resolution protocol: margin floor wins; propose a bundle with SKU-B (overstocked, 47 % margin).
- **Gap:** SKU-E has no cost data → finance must supply it before any SKU-E pricing action.
- **Risk:** SKU-A will stock out within lead time → reorder ~86 units *proposed*; creating the PO in ERPNext
  is an approval-gated external action.
- **Bridge:** Sep→Oct revenue was flat because volume fell (≈ −1,232) while price and mix rose (≈ +1,282) —
  the growth plan must recover volume, not push price further.
- **Price test:** a 10 % cut needs ≈ +26–31 % more volume on SKU-B, SKU-D and SKU-A to break even, and is impossible on SKU-C.
- Consolidated output: `templates/consolidated-plan.md`, with approvals listed and nothing executed.
