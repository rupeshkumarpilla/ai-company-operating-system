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
Top SKUs: SKU-B, SKU-D, SKU-A, SKU-C, SKU-E
Top-5 customer share: 35.2%
```

## 3. Margin check (finance-lead → product-profitability-analysis, floor 35 % from company.json)
```
Blended margin 44.3% on revenue 28,774.69
SKU-B        margin   47.2% contribution     5,945.50
SKU-D        margin   48.3% contribution     5,139.64
SKU-A        margin   42.3% contribution     1,438.48
SKU-C        margin   10.8% contribution       230.27  <-- below floor
Missing cost data: SKU-E
```

## 4. Supply capacity (operations-manager → inventory-risk-analysis on mock ERPNext bins)
```
SKU-A        cover     6.7d  risks stockout               reorder 86
SKU-C        cover    42.5d  risks expiry                 reorder 0
SKU-B        cover   450.0d  risks overstock              reorder 0
SKU-E        cover      n/a  risks no_demand              reorder 0
SKU-D        cover    40.0d  risks -                      reorder 0
```

## 5. What the orchestrator would do with this
- **Conflict:** marketing may propose a discount on SKU-C to move expiring stock, but SKU-C is already below the
  35 % margin floor → resolution protocol: margin floor wins; propose a bundle with SKU-B (overstocked, 47 % margin).
- **Gap:** SKU-E has no cost data → finance must supply it before any SKU-E pricing action.
- **Risk:** SKU-A will stock out within lead time → reorder ~86 units *proposed*; creating the PO in ERPNext
  is an approval-gated external action.
- Consolidated output: `templates/consolidated-plan.md`, with approvals listed and nothing executed.
