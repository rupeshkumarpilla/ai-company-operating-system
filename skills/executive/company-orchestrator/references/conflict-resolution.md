# Conflict resolution protocol

When two department outputs disagree:

1. **State both positions** in one line each, with their evidence.
2. **Check hard constraints** in the company config (`constraints`, `budget`, `compliance`). A recommendation that
   violates a hard constraint loses automatically.
3. **Score against objectives**: for each option, expected impact on the primary objective metric, cost, risk,
   reversibility. Prefer reversible, cheaper experiments when evidence is weak.
4. **Seek a synthesis** (e.g. "run discount only on slow-moving SKUs with margin > floor").
5. **Escalate to the human** when: options are close, the decision is irreversible, it moves money, or it touches
   brand/legal. Present the trade-off table; do not decide silently.
6. **Record** the decision (decision-logger skill) with rationale and the evidence used.

| Conflict | Default tie-breaker |
|---|---|
| Growth spend vs cash runway | Finance constraint wins; propose a staged test budget |
| Discounting vs margin | Margin floor wins; propose bundles/volume tiers instead |
| Speed vs quality/security | Security and compliance win; scope down instead |
| Brand vs conversion copy | Brand guidelines win; test variants within them |
