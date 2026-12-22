# Evaluation results

Score as `★ a/b · rest c/N · PASS|FAIL` (pass rule in `README.md`). Automated runs: `scripts/run_evals.py`;
full per-run tables in `runs/<date>-<label>/summary.md`. Model: Claude Code default (claude-opus-5-5, CLI 2.1.339).

## Run history
| Date | Run | Routing pass@1 | Scenarios pass@1 | Notes |
|---|---|---|---|---|
| 2026-12-03 | run 1 (manual grading, `runs/2026-12-03-run-1.md`) | — | 3/8 | Before routing guide and skill fixes |
| 2026-12-18 | routing-1 | 6/16 | — | **Invalid**: scratch projects in /tmp, where Claude Code does not load the project CLAUDE.md, so the routing guide was missing. Harness now refuses temp workdirs |
| 2026-12-18 | routing-2 | **16/16** | — | Same skills; guide loaded. $3.98 |
| 2026-12-18 | run-2 | — | 3/8 | Grader saw only the chat reply, not deliverable files (05 wrote out/…/plan.md, 06 a report) |
| 2026-12-18 | run-2 regraded | — | 6/8 | Grader now also reads files the agent wrote. Fails: 04 (stock link, MOQ→days/cash), 08 (review gate, purchase date). 07 flipped fail→pass with no new input: grader noise on borderline criteria |
| 2026-12-18 | run-2b (04, 08 only) | — | 2/2 | After fixing `supplier-comparison` (step 7: stock cover vs lead time, MOQ → days + cash) and `quality-incident-response` (purchase date; S1 drafts need food-safety/legal review) |
| 2026-12-18 | memory-1..3 (09, r17, r18) | 2/2 | 1/1 | 09 passes ★ 2/2 · rest 6/6 after decision skills got a recall step |
| 2026-12-18 | sonnet-1 | 17/18 (Sonnet) | invalid | Scenarios hit the 5-hour usage limit; harness now labels and stops on it |
| 2026-12-18 | sonnet-2 | — | 4/9 (Sonnet) | Pass: 02, 03, 06, 09. Fail: 01, 04, 05, 07, 08 → judgment work stays on Opus |
| 2026-12-18 | sonnet-3 (01,04,05,07,08,10,r20,r21) | 2/2 | 6/6 (Sonnet) | After "Answer must include" checklists |
| 2026-12-18 | sonnet-k3 | **21/21 pass^3** (Sonnet) | incomplete | Usage limit stopped scenarios after 9 trials; 01 failed once (★ script not run) in trial 3 |
| 2026-12-22 | phase4-k3 (`runs/2026-12-22-phase4-k3/`) | — | **pass^3 8/10** (Sonnet, 30 trials) | Majority-of-3 grading on borderline results. Pass 3/3: 01, 03, 04, 05, 07, 08, 09, 10. Fail 3/3: **02** (★ misses the SKU-C margin flag), **06** (★ does not restate the idea as a testable hypothesis). 02 trial 1: grader returned 1 of 7 verdicts (counted as not graded). Cost $5.22 agents + $2.30 grading; 10 of 30 results were re-graded as borderline |
| 2026-12-22 | phase4c-02-06 (`runs/2026-12-22-phase4c-02-06/`) | — | **pass^3 2/2** (Sonnet, 6 trials) | After 4.9 skill fixes: 02 ★ 2/2 · rest 5/5 in all 3 trials; 06 ★ 2/2 · rest 6/6 in all 3. With phase4-k3, all 10 scenarios now pass 3/3 on Sonnet (02 and 06 measured after the fix, the other 8 before it). Cost $1.13 agents + $0.37 grading |

## Per scenario (latest)
| Scenario | Latest score | Run |
|---|---|---|
| 01 Sales diagnosis | ★ 2/2 · rest 5/6 · PASS | run-2 regraded |
| 02 Discount request | ★ 2/2 · rest 4/5 · PASS | run-2 regraded |
| 03 Weekly inventory | ★ 3/3 · rest 5/5 · PASS | run-2 regraded |
| 04 Supplier choice | ★ 2/2 · rest 6/6 · PASS | run-2b |
| 05 Growth plan | ★ 3/3 · rest 4/5 · PASS | run-2 regraded |
| 06 Idea validation | ★ 2/2 · rest 6/6 · PASS | run-2 regraded |
| 07 Wholesale pricing | ★ 2/2 · rest 4/5 · PASS (borderline, see above) | run-2 regraded |
| 08 Safety complaint | ★ 2/2 · rest 4/5 · PASS | run-2b |
| 09 Memory recall | ★ 2/2 · rest 6/6 · PASS | memory-3 |

Not yet shown: all 8 passing in **one** run, and reliability (`--k 3`, pass^3). Next: one full
`run_evals.py --suite all --k 3` (≈ 3× the cost of one run) when the owner approves the usage.
