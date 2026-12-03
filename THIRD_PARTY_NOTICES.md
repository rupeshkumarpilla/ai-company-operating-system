# Third-party notices

This repository vendors third-party skills and agents **unmodified** (plus a `PROVENANCE.md` per skill).
They are not original work of this repository. Each folder keeps its upstream licence file.

## Sources

| Source | Repository | Pinned commit | Licence | Copyright |
|---|---|---|---|---|
| marketingskills | https://github.com/coreyhaines31/marketingskills | `68882ca594fc` | MIT | Copyright (c) 2025 Corey Haines |
| claude-skills | https://github.com/alirezarezvani/claude-skills | `40b19f35dbeb` | MIT | Copyright (c) 2025 Alireza Rezvani |
| anthropic-skills | https://github.com/anthropics/skills | `6e83444fface` | Apache-2.0 | Copyright Anthropic, PBC |
| awesome-claude-code-subagents | https://github.com/VoltAgent/awesome-claude-code-subagents | `ed74d115b7fb` | MIT | Copyright (c) VoltAgent contributors (see upstream LICENSE) |
| web-interface-guidelines | https://github.com/vercel-labs/web-interface-guidelines | `434b7f913646` | MIT | Copyright (c) 2025 Vercel Labs |

## Vendored skills

| Skill | Department | Source | Upstream path |
|---|---|---|---|
| marketing-plan | marketing | marketingskills | `skills/marketing-plan` |
| seo-audit | marketing | marketingskills | `skills/seo-audit` |
| ai-seo | marketing | marketingskills | `skills/ai-seo` |
| content-strategy | marketing | marketingskills | `skills/content-strategy` |
| copywriting | marketing | marketingskills | `skills/copywriting` |
| copy-editing | marketing | marketingskills | `skills/copy-editing` |
| social | marketing | marketingskills | `skills/social` |
| emails | marketing | marketingskills | `skills/emails` |
| cro | marketing | marketingskills | `skills/cro` |
| analytics | marketing | marketingskills | `skills/analytics` |
| ads | marketing | marketingskills | `skills/ads` |
| product-marketing | marketing | marketingskills | `skills/product-marketing` |
| customer-research | marketing | marketingskills | `skills/customer-research` |
| competitors | marketing | marketingskills | `skills/competitors` |
| pricing | marketing | marketingskills | `skills/pricing` |
| launch | marketing | marketingskills | `skills/launch` |
| conversion-tracking | marketing | marketingskills | `skills/conversion-tracking` |
| competitor-profiling | marketing | marketingskills | `skills/competitor-profiling` |
| ad-creative | marketing | marketingskills | `skills/ad-creative` |
| prospecting | sales | marketingskills | `skills/prospecting` |
| cold-email | sales | marketingskills | `skills/cold-email` |
| sales-enablement | sales | marketingskills | `skills/sales-enablement` |
| churn-prevention | customer-success | marketingskills | `skills/churn-prevention` |
| ceo-advisor | executive | claude-skills | `c-level-advisor/skills/ceo-advisor` |
| chief-of-staff | executive | claude-skills | `c-level-advisor/skills/chief-of-staff` |
| competitive-intel | executive | claude-skills | `c-level-advisor/skills/competitive-intel` |
| strategic-alignment | executive | claude-skills | `c-level-advisor/skills/strategic-alignment` |
| scenario-war-room | executive | claude-skills | `c-level-advisor/skills/scenario-war-room` |
| decision-logger | executive | claude-skills | `c-level-advisor/skills/decision-logger` |
| product-manager-toolkit | product | claude-skills | `product-team/skills/product-manager-toolkit` |
| product-discovery | product | claude-skills | `product-team/skills/product-discovery` |
| product-strategist | product | claude-skills | `product-team/skills/product-strategist` |
| roadmap-communicator | product | claude-skills | `product-team/skills/roadmap-communicator` |
| experiment-designer | product | claude-skills | `product-team/skills/experiment-designer` |
| competitive-teardown | product | claude-skills | `product-team/skills/competitive-teardown` |
| ux-researcher-designer | design | claude-skills | `product-team/skills/ux-researcher-designer` |
| ui-design-system | design | claude-skills | `product-team/skills/ui-design-system` |
| financial-analyst | finance | claude-skills | `finance/skills/financial-analyst` |
| month-end-close | finance | claude-skills | `finance/skills/month-end-close` |
| cfo-advisor | finance | claude-skills | `c-level-advisor/skills/cfo-advisor` |
| commercial-forecaster | finance | claude-skills | `commercial/skills/commercial-forecaster` |
| channel-economics | sales | claude-skills | `commercial/skills/channel-economics` |
| deal-desk | sales | claude-skills | `commercial/skills/deal-desk` |
| rfp-responder | sales | claude-skills | `commercial/skills/rfp-responder` |
| revenue-operations | sales | claude-skills | `business-growth/skills/revenue-operations` |
| customer-success-manager | customer-success | claude-skills | `business-growth/skills/customer-success-manager` |
| procurement-optimizer | operations | claude-skills | `business-operations/skills/procurement-optimizer` |
| vendor-management | operations | claude-skills | `business-operations/skills/vendor-management` |
| capacity-planner | operations | claude-skills | `business-operations/skills/capacity-planner` |
| process-mapper | operations | claude-skills | `business-operations/skills/process-mapper` |
| coo-advisor | operations | claude-skills | `c-level-advisor/skills/coo-advisor` |
| product-analytics | business-intelligence | claude-skills | `product-team/skills/product-analytics` |
| campaign-analytics | business-intelligence | claude-skills | `marketing-skill/skills/campaign-analytics` |
| chro-advisor | hr | claude-skills | `c-level-advisor/skills/chro-advisor` |
| knowledge-ops | hr | claude-skills | `business-operations/skills/knowledge-ops` |
| frontend-design | design | anthropic-skills | `skills/frontend-design` |
| webapp-testing | development | anthropic-skills | `skills/webapp-testing` |
| mcp-builder | development | anthropic-skills | `skills/mcp-builder` |
| xlsx | shared | anthropic-skills | `skills/xlsx` |
| docx | shared | anthropic-skills | `skills/docx` |
| pdf | shared | anthropic-skills | `skills/pdf` |
| pptx | shared | anthropic-skills | `skills/pptx` |
| skill-creator | shared | anthropic-skills | `skills/skill-creator` |
| guidelines.md (inside web-interface-guidelines) | design | web-interface-guidelines | `command.md` |

## Vendored agents

See `agents/THIRD_PARTY_AGENTS.md`.

## Paid or external-service mentions inside vendored skills

- `marketing-plan` references an optional Ahrefs API key (paid).
- `ad-creative` references optional paid generative tools (e.g. ElevenLabs API).
- `conversion-tracking` ships client-side JavaScript tracking snippets for third-party form tools; review for consent/privacy before adding them to a website.
- Anthropic `docx`, `pptx`, `xlsx`, `pdf` scripts may require local tools (e.g. LibreOffice, Python packages) described in their SKILL.md; nothing is installed by this repository.

## Not vendored

See `catalog/external-skills.json` (licence unclear, size, provenance unverified, or better installed upstream).
