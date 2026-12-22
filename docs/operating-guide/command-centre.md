# Command centre

See what your agents do, stop them, limit them, check their work and learn from their mistakes. All of it is
files in `companies/<slug>/ops/` (git-ignored), written by a plugin hook and the `command_centre.py` CLI.
Standard library only; no server, no network.

## Turn it on
```bash
export COMPANY_OS_COMPANY=<your-company>
python3 scripts/command_centre.py init          # creates companies/<your-company>/ops
```
From then on the plugin hook records activity and enforces the gate in every Claude Code session started with
that variable (or `COMPANY_OS_OPS=<folder>`). Without it the hook does nothing. The folder is found from the
project root (`CLAUDE_PROJECT_DIR`) or by walking up, so a `cd` inside a session cannot switch the gate off.

## What it does

| Idea | How | Command |
|---|---|---|
| One event stream | Every tool call, agent start/stop, token use, gate decision, approval, verification and incident is one line in `events.jsonl` | — |
| Department status | Green, amber or red per department, with the reasons | `status`, `status --html` |
| Task trace | Steps, agents, verification and a timeline for one workflow run | `status --html --run <run-id>` |
| SLOs | Verified pass rate, gate denials and tokens per task against targets; a breach opens an incident | `slo` |
| Shadow test | Candidate model or changed skills run next to the current setup on the same eval scenarios | `scripts/shadow.py` |
| Independent verifiers | A step's result is checked by someone other than the agent that did it; a fail sends it back | `run_ledger.py verify` |
| Canary | A share of sessions uses a changed skill; compare, then promote or roll back | `canary start/status/promote/rollback` |
| Budgets | Daily token limits per agent and department (and optionally per session); over the limit, tools are refused | config `budgets` |
| Authority ladder | A0–A4 per agent; each tool needs a level; promotion needs verified work and a person | `promote` |
| Kill switch | Pause an agent, a department or everything; shows open steps and approvals affected | `pause`, `resume` |
| Tamper-evident audit | Every event carries the hash of the one before; editing or deleting a line breaks the chain. Anchors outside the project also catch rewrites and a cut-off end | `audit verify`, `audit anchor`, `audit pack YYYY-MM` |
| Post-mortems | Incidents with severity, root cause, fix and a new eval case before closing | `incident open/classify/close` |
| Handover pack | What a replacement needs: role, open work, what worked, mistakes and fixes, knowledge | `handover <agent>` |
| Skills-gap radar | Business requests that loaded no skill and went to no agent, by department | `gaps` |
| Outcome scoreboard | Business results, counted only for verified work with evidence | `outcome add/list` |
| Weekly brief | What happened, results, what went wrong, what needs your decision | `brief` |

In Claude Code, `/company-os:ops` shows the read-only views.

## Rules that keep it honest
- **Nobody marks their own homework.** An agent cannot verify, report, classify or close its own work or
  incidents. Approvals, promotions, resumes and canary decisions need a person's name and their words.
- **Agents can't touch the controls.** The gate refuses any subagent tool call that writes the ops folder or the
  anchors file, runs `command_centre.py`, or records an approval. A subagent may run `run_ledger.py verify` only
  under its own name, so it can never vouch as someone else. Each step counts once, with its latest verdict.
- **Consequences only tighten.** A later classification never lifts a quarantine, a retirement or a pause;
  only `incident review` by a person does. Resume restores the status from before the pause (probation stays).
- **Only the agent's own fault has consequences.** Root causes `instructions`, `model`, `tool`, `data`,
  `workflow` and `infrastructure` change nothing about the agent. Root cause `agent`:
  severity 1 → improvement plan, two more chances, a third in 30 days triggers review; severity 2 → probation
  at A1; severity 3 → quarantine at A0 until a person reviews it.
- **Scores never raise authority by themselves.** Promotion is one level at a time, needs verified passes
  (default 10), no open incidents, and a person.
- **Real data only.** Every view reads the event log; empty sections say so. Costs are shown only if you set
  `price_per_mtok` in `ops/config.json`; otherwise budgets are in tokens.
- **Privacy.** Prompt text is not stored (only its likely department). Tool events keep the tool name and a
  short target: a file name, skill, agent, web domain or the first word of a shell command, never contents or
  arguments.

## Authority levels
| Level | Tools (defaults in `catalog/ops-defaults.json`) |
|---|---|
| A0 observe | Read, Glob, Grep, Skill |
| A1 recommend | WebSearch, WebFetch, delegating to an agent |
| A2 reversible change | Write, Edit |
| A3 bounded execution | Bash |
| A4 sensitive or external | every MCP tool (`mcp__*`) and any unknown tool |

Each agent starts at the highest level its declared tools need, capped at A3. New agents not in the catalog
start at A1. Your own session (`main`) is not limited by level; the kill switch for everything still applies.

## Limits
- The hook sees what Claude Code reports. Token use is counted when an agent or turn ends, so a long-running
  agent can go past its budget before the next check.
- The ledger and verifications record names and words; they cannot prove who typed them. Your own session
  (`main`) is trusted: the gate protects against subagents, not against the person at the keyboard.
- The chain uses plain SHA-256, not a secret key. Run `audit anchor` regularly (e.g. daily from a scheduled
  task); without anchors, a full rewrite of the log or cutting off its end cannot be detected.
- The log reads in full for reports; at very large sizes (hundreds of thousands of events) archive old months
  with `audit pack` and start a new log.
- The department guess for the gap radar is a word-overlap heuristic, not a router.
- A canary only steers sessions through the session-start instruction; compare arms on verified results.
