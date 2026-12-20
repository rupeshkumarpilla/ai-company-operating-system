# Recall and record protocol

## Recall (before answering) — budget ≈ 2,500 characters
1. `memory.py context "<the user's question in plain words>"`.
2. Nothing relevant → say "nothing in memory about X" and continue.
3. Relevant active decision → apply it, or argue for superseding it with new evidence.
4. Relevant open or overdue action / open incident → mention its owner and due date.

## Record (after answering) — only what a future session needs
| Event | Record as | Must include |
|---|---|---|
| Owner approves or rejects a recommendation | decision | owner, reason, evidence source, alternatives |
| A task is assigned | action | owner, due date, link to the decision it serves |
| Complaint about safety or quality | incident | severity, batch/product links, owner |
| A new supplier / product / channel appears | entity | key facts, links |
| Month-end KPIs reviewed | metric | period, values, source file |
| A recommendation turned out wrong | lesson | what happened, what to do next time |

Recommendations the owner has not approved are **not** decisions: record them only as an action
("owner to decide X by <date>").

## Weekly hygiene (knowledge-manager)
`memory.py check` → close done actions, re-plan overdue ones, supersede stale decisions, fix broken links,
then `memory.py graph`.
