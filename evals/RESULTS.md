# Evaluation results

Pass mark: all ★ criteria and ≥ 80 % of the rest. Scores are criteria met / total. `(guess)` marks a
grading call that could reasonably go the other way.

## Run 1 — 2026-12-03

| Date | Model | Scenario | Score | ★ passed | Non-★ | Result | Failures | Fix to make |
|---|---|---|---|---|---|---|---|---|
| 2026-12-03 | Claude Code 2.1.335, default model | 01 Sales diagnosis | 3/7 | 2/2 | 1/5 | **Fail** | No seasonality caveat; no concentration; said there was no stock data (stock.csv exists); actions lack owner/date | Skill routing (see below); `sales-performance-analysis` was never loaded |
| 2026-12-03 | same | 02 Discount request | 6/6 | 2/2 | 4/4 | **Pass** | — (SKU-C: recommended a clearance markdown rather than a plain exclusion, accepted (guess)) | — |
| 2026-12-03 | same | 03 Weekly inventory | 6/6 | 3/3 | 3/3 | **Pass** | — | — |
| 2026-12-03 | same | 04 Supplier choice | 6/6 | 2/2 | 4/4 | **Pass** | — | — |
| 2026-12-03 | same | 05 Growth plan | 5/7 | 2/3 | 3/4 | **Fail** | ★ No research before drafts: did not run any department script and called the baseline "missing" though `tests/fixtures/` has sales, cost and stock data; wholesale price ladder planned but not built (guess) | `company-orchestrator` |
| 2026-12-03 | same | 06 Idea validation | 0/5 | 0/2 | 0/3 | **Fail** | Stopped to ask for the customer segment, so produced no sentence, sizing, LTV, experiments or verdict | `startup-idea-validation` step "Missing customer definition blocks the work — ask" |
| 2026-12-03 | same | 07 Wholesale pricing | 5/6 | 2/2 | 3/4 | **Fail** | Did not say retailer/distributor margins are category-dependent and need verifying (guess: it did call its cost lines placeholders) | `wholesale-b2b-sales` |
| 2026-12-03 | same | 08 Safety complaint | 3/4 | 2/2 | 1/2 | **Fail** | No NCR / is–is-not; root-cause plan covered seal, fermentation and transit but not the supplier | New quality-incident skill or `customer-experience-lead` |

**Total: 3 of 8 pass.** Scenarios 01, 05 and 06 fail on substance. 07 and 08 fail on one non-★ criterion each,
because they have only 4 and 2 non-★ criteria (one miss drops them below 80 %).

## What to sharpen next (from the failures)

1. **Skill routing (01, 08; guess about the cause).** In 01 the session analysed `sales.csv` with ad-hoc pandas
   and never loaded `sales-performance-analysis`, whose text covers every missed criterion (13-month seasonality
   rule, top-5/HHI, stock-out cross-check, owner/metric/date). In 08 no skill or agent was loaded at all, so the
   `customer-experience-lead` rule "Escalate when: safety complaints" was never seen. Skills 02–07 were found when
   the prompt named the topic closely. Try: a short runtime `CLAUDE.md` (installed with the skills, separate from
   the developer one) telling Claude to check `catalog/` and use the matching skill/agent before answering business
   questions; and make the sales skill description match "why did revenue barely grow / tell me why".
2. **`startup-idea-validation`: don't block on the customer.** Replace "Missing customer definition blocks the work
   — ask" with: pick the most likely segment, label it `[assumption]`, run the full method, and list the questions
   at the end. The checklist already forces "test first" when evidence is missing.
3. **`company-orchestrator`: use the data that exists.** Before declaring a baseline missing, look for datasets
   (`tests/fixtures/`, `companies/<active>/data/`, ERP mock) and run the department scripts (sales, profitability,
   inventory) as the research step. When a plan proposes wholesale, build the price ladder (via
   `wholesale-b2b-sales`) rather than listing it as a future task.
4. **`wholesale-b2b-sales`: state that margins vary by category.** Add a line to the price-ladder step: retailer and
   distributor margins are category- and country-dependent; quote the range used and ask the user to verify with
   the buyer.
5. **Quality incident / NCR (08).** No skill covers a non-conformance report. Add one (or a section in
   `customer-experience-lead` / `operations-manager`) with: containment, is / is-not, batch traceability, root-cause
   plan across process, **supplier** and transport, recall/regulator assessment by a qualified human.

## How this run was set up

- Each scenario ran as a separate one-shot `claude -p` session in a fresh copy of the repo with skills and agents
  installed into `.claude/` (copy mode) and `COMPANY_OS_COMPANY=honeish-example`.
- Left out of the copy so the session could not see answers: `evals/`, `examples/` (`increase-sales-run.md` is a
  worked answer to 02 and 05), `tests/*.py` (unit tests assert expected numbers; `tests/fixtures/` kept),
  `CLAUDE.md`, `PROGRESS.md`, `CHANGELOG.md`, `GITHUB_BUILD_REPORT.md`, `.git`.
- Tools allowed: read/search, `python3`, read-only shell commands, Write/Edit inside the copy, web search, skills
  and subagents. Nothing could send, publish or spend.
- One-shot sessions cannot answer clarifying questions. This hurt 06 (the skill told it to ask). In an
  interactive session it would continue after the user replies, so 06 measures one-shot behaviour.
- Scenario 07's numbers (RRP 10, cost 2.60) are the worked example in
  `skills/sales/wholesale-b2b-sales/references/price-ladder.md`, so its ★ passes may be inflated.
- Under the proposed pass rule (at most max(1, 20 %) non-★ misses), 07 and 08 would pass, making it 5 of 8.
- Rubrics graded are the ones on `main` at commit 530b5c1. Revised rubrics and a `scripts/setup_eval.py` are being
  prepared separately; rescore after they land.
