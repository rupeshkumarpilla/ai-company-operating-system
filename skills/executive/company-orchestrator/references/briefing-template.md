# Agent briefing template (≤ 20 lines)

```
ROLE: <role from catalog/roles.json> (agent: <agent>)
OBJECTIVE: <company objective + metric + target + horizon>
YOUR QUESTION: <the one question this step must answer>
HYPOTHESES TO TEST: <1–3, from the driver tree>
LOAD SKILLS: <names only>
INPUTS: <file paths / data available; what is NOT available>
CONSTRAINTS: <margin floor, budget, capacity, compliance, brand>
OUTPUT: out/<run-id>/<step>.md — answer first (≤3 lines), then evidence table, then actions
          each action: owner · metric · target · date · cost · reversible?
EVIDENCE RULES: tag [source]/[calc]/[assumption]; cite URL+date or file; no fabricated numbers
DONE WHEN: <acceptance criteria, e.g. "ranks top 3 drivers with sized impact">
DO NOT: send, publish, spend or write to external systems; exceed <N> words
RETURN: ≤ 15-line summary to orchestrator + path of full output
```
