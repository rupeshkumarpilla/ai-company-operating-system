# GitHub build report — Phase 1

| Item | Value |
|---|---|
| Repository | https://github.com/rupeshkumarpilla/ai-company-operating-system |
| Visibility | **Private** (not published publicly) |
| Default branch | `main` (initial commit only) |
| Build branch | `build/phase-1-foundation` → PR [#1](https://github.com/rupeshkumarpilla/ai-company-operating-system/pull/1), not merged; your approval needed |
| Build date | 2026-12-03 |
| CI | GitHub Actions `validate` on Python 3.12: **passed** |

## 1. Repository architecture
```
README.md  LICENSE  CONTRIBUTING.md  SECURITY.md  CHANGELOG.md  THIRD_PARTY_NOTICES.md  CLAUDE.md  PROGRESS.md
.github/workflows/validate.yml   CI: catalog freshness, validator, tests
docs/        architecture · installation · operating-guide · permissions (model, gates, credentials, privacy, licences)
             · integrations · department-guides (13, generated)
skills/      13 departments: executive startup product design development marketing sales finance
             operations customer-success business-intelligence hr shared
agents/      12 department folders, 21 agents + THIRD_PARTY_AGENTS.md
workflows/   9 categories, 17 *.workflow.json + schema.md
integrations/ 14 folders: integration.json + README.md (+ erpnext/mock)
companies/   _template · honeish-example (synthetic) · schema · README
catalog/     repositories · skills · agents · integrations · licences · roles · routing · external-skills · import-manifest
templates/   consolidated plan, business plans, marketing, sales, financial reports, product requirements
examples/    increase-sales-run.md (real script output on synthetic data)
tests/       validate.py · test_e2e.py · fixtures/
scripts/     orchestrate · install · import_skills · build_catalog · build_department_guides · company_config
```
Changes from the suggested structure: added `skills/shared` (document and context skills), `companies/` (company
data kept apart from capabilities), `catalog/roles.json`, `routing.json`, `external-skills.json` and
`import-manifest.json`. Workflows and configs use JSON instead of YAML so they can be validated with the Python
standard library only (nothing was installed on your Mac).

## 2. Repositories researched (26; details in `catalog/repositories.json`)
| Repository | Licence | Decision |
|---|---|---|
| VoltAgent/awesome-agent-skills | MIT | referenced (index only, no skills) |
| alirezarezvani/claude-skills | MIT | **imported** 33 skills |
| coreyhaines31/marketingskills | MIT | **imported** 23 skills |
| bwerneckm/startup-skills | unclear: README says MIT, no LICENSE file | referenced only |
| astDeniss/business-skills | unclear: README says MIT, no LICENSE file or copyright holder | referenced only |
| anthropics/skills | Apache-2.0 per skill | **imported** 7 skills |
| vercel-labs/agent-skills | unclear at repo level | referenced; guideline text taken from the MIT repo below |
| vercel-labs/web-interface-guidelines | MIT | **imported** guideline document |
| Leonxlnx/taste-skill | MIT | referenced (39 MB of assets) |
| VoltAgent/awesome-design-md | MIT | referenced via a wrapper skill |
| VoltAgent/awesome-claude-code-subagents | MIT | **imported** 4 agents |
| wshobson/agents, obra/superpowers, garrytan/gstack | MIT | referenced for later phases |
| travisvn / ComposioHQ awesome-claude-skills | none detected | rejected (lists only) |
| 11 MCP/integration repositories (GitHub, Playwright, Chrome DevTools, Figma, Blender, frappe/mcp (archived), ERPNext community, GA4, Search Console, HubSpot) | various | referenced in integrations |

Every repository URL was verified with the GitHub API (`tests/validate.py --online`: 26/26 reachable).
`Shopify/dev-mcp` and `mailchimp/mailchimp-mcp` do not exist, so those integrations point to the official APIs instead.
Topic searches for supply-chain, finance, HR and legal skill repositories returned no quality results; those
gaps are filled with original skills.

## 3. Skills imported (63, vendored unmodified with licence + PROVENANCE.md, pinned SHAs)
- **marketingskills (MIT, 23):** marketing-plan, seo-audit, ai-seo, content-strategy, copywriting, copy-editing,
  social, emails, cro, analytics, ads, ad-creative, competitor-profiling, conversion-tracking, product-marketing,
  customer-research, competitors, pricing, launch, prospecting, cold-email, sales-enablement, churn-prevention
- **claude-skills (MIT, 33):** ceo-advisor, chief-of-staff, competitive-intel, strategic-alignment,
  scenario-war-room, decision-logger, product-manager-toolkit, product-discovery, product-strategist,
  roadmap-communicator, experiment-designer, competitive-teardown, ux-researcher-designer, ui-design-system,
  financial-analyst, month-end-close, cfo-advisor, commercial-forecaster, channel-economics, deal-desk,
  rfp-responder, revenue-operations, customer-success-manager, procurement-optimizer, vendor-management,
  capacity-planner, process-mapper, coo-advisor, product-analytics, campaign-analytics, chro-advisor, knowledge-ops
- **anthropics/skills (Apache-2.0, 7):** frontend-design, webapp-testing, mcp-builder, xlsx, docx, pdf, pptx, skill-creator

Security review: all vendored Python scripts use only the standard library and make no network calls.
Paid or external mentions: optional Ahrefs (marketing-plan), optional ElevenLabs and similar (ad-creative),
client-side tracking snippets that need a consent review (conversion-tracking).

**Original skills (16):** company-orchestrator, company-context, token-economy, startup-idea-validation,
business-model-analysis, wholesale-b2b-sales, sales-performance-analysis*, product-profitability-analysis*,
inventory-risk-analysis*, supplier-comparison*, quality-management, monthly-business-review,
customer-feedback-analysis, recruitment-assistant, web-interface-guidelines (wrapper around vendored MIT text),
design-reference-library. (*ships a tested stdlib script)

| Department | Third-party | Original |
|---|---|---|
| business-intelligence | 2 | 1 |
| customer-success | 2 | 1 |
| design | 3 | 2 |
| development | 2 | 0 |
| executive | 6 | 2 |
| finance | 4 | 1 |
| hr | 2 | 1 |
| marketing | 19 | 0 |
| operations | 5 | 3 |
| product | 6 | 0 |
| sales | 7 | 1 |
| shared | 5 | 2 |
| startup | 0 | 2 |

## 4. Skills referenced externally (8, `catalog/external-skills.json`)
taste-skill (size), web-design-guidelines upstream (licence unclear), awesome-design-md (size),
**image-to-code (no verifiable source or licence; your local copy is not redistributed)**, bwerneckm/startup-skills
(licence unclear), astDeniss/business-skills (licence unclear), superpowers (install as a plugin), the remaining
claude-skills (install as plugins).
All four preserved design skills (Taste, Web Design Guidelines, Awesome Design, Image to Code) are covered, by
manifest or by a wrapper.

## 5. Agents
- **Original (17):** ai-ceo-strategist, market-research-analyst, chief-of-staff, startup-validation-specialist,
  product-manager, design-lead, full-stack-developer, qa-security-reviewer, marketing-strategist,
  seo-geo-specialist, marketing-analytics-specialist, sales-strategist, finance-lead, operations-manager,
  customer-experience-lead, bi-analyst, hr-admin-specialist
- **Reused (4, MIT):** business-analyst, legal-advisor, technical-writer, agent-organizer
- All 70 org-chart roles are mapped to an agent and its skills in `catalog/roles.json`. There are no empty
  per-role agent files.

## 6. Departments
All 10 requested departments are covered (plus `shared`). One known gap: the **3D Technical Artist** role has
no vetted redistributable skill yet. It uses the Blender integration docs and your local Blender tooling, and is
planned for Phase 3.

## 7. Orchestration
`company-orchestrator` skill (runs in the main session, because Claude Code subagents cannot spawn subagents)
plus `scripts/orchestrate.py`, which matches the objective to a workflow, checks that every agent and skill
exists, orders steps into parallel waves and lists approval gates. The conflict-resolution protocol and
consolidated-plan template are included. Example: "Increase company sales" resolves to 10 steps, 7 agents and
6 waves (`examples/increase-sales-run.md`).

## 8. Workflows implemented (17)
startup-idea-validation, product-launch, business-plan-generation, competitor-research, website-creation,
marketing-campaign-planning, social-media-content-planning, lead-generation, wholesale-sales,
sales-performance-analysis, company-growth-program, product-profitability-analysis, financial-reporting,
inventory-monitoring, supplier-comparison, customer-feedback-analysis, monthly-business-review.
Each one has inputs, agents, skills, steps with dependencies, outputs, approval gates, failure handling and
verification. Every external action (11 across 9 workflows) has a human approval gate.

## 9. Integrations (14)
| Status | Integrations |
|---|---|
| tested-live | GitHub (repo creation, push, PR, CI in this build) |
| tested | data-analytics (local scripts on synthetic data) |
| tested-mock | ERPNext (synthetic Bin data plus a read-only mock client; **no live site connected**) |
| documented only | Claude Code (installer tested in a temp folder, not inside Claude Code), browser, Figma, Blender, GA4 analytics, Search Console, CRM, social media, email marketing, ecommerce, finance/accounting |

## 10. Licences and restrictions
Original content is MIT. Vendored content is MIT or Apache-2.0, with each licence file kept in place. GPL tools
(Blender MCP, ERPNext, WooCommerce) are referenced only, never vendored. Unclear licences are not redistributed.
See `THIRD_PARTY_NOTICES.md` and `catalog/licences.json`.

## 11. Test results (actual)
| Check | Local (Python 3.15.2) | CI (Python 3.12) |
|---|---|---|
| `scripts/build_catalog.py --check` | up to date | up to date |
| `tests/validate.py` | 0 errors, 5 warnings | 0 errors, 5 warnings |
| `unittest discover -s tests` | 17/17 OK | 17/17 OK |
| `tests/validate.py --online` | 26/26 repository URLs reachable | not run in CI |

The 5 warnings are links inside vendored upstream files: example URL paths (`/alternatives/...`), a placeholder
(`path`) and one link to an upstream reference file that is not part of the skill folder.

The validator caught real defects during the build that were then fixed: three workflows had no review step,
and upstream skills linked to sibling skills that had not been imported.

The 10 end-to-end scenarios test routing, plan validity, dependency order and approval gates for each scenario.
They also check analysis outputs against hand-computed values (for example, SKU-A reorder of 86 units and
SKU-C below the margin floor), that the ERPNext mock refuses writes, and that company context renders correctly.
**They do not test the quality of LLM research or drafting inside Claude Code; that has not been tested yet.**
Negative tests confirm the secret scanner catches tokens and the validator rejects an ungated external action.

## 12. Outstanding work (see `PROGRESS.md`)
1. Review and merge PR #1.
2. Run one workflow end to end inside Claude Code on your Mac (still untested).
3. Confirm or replace the HONEISH example assumptions; keep the real config private.
4. Connect ERPNext read-only to the demo site.
5. Resolve where image-to-code comes from; ask the startup-skills author for a LICENSE file.
6. Add a 3D Technical Artist skill; evaluate development plugins; add a food-safety QMS skill if needed; add more mocks.
7. Commit history note: commit `ba53115` ("Add 16 original skills…") also contains the 63 vendored skills. A
   separate vendor commit was attempted, but rewriting the pushed branch was blocked. Provenance is per folder.

## 13. Exact steps to clone and configure Claude Code later
```bash
git clone https://github.com/rupeshkumarpilla/ai-company-operating-system.git ~/ai-company-operating-system
cd ~/ai-company-operating-system
python3 tests/validate.py && python3 -m unittest discover -s tests
python3 scripts/install.py --target /path/to/project/.claude --departments all --dry-run
python3 scripts/install.py --target /path/to/project/.claude --departments all
cp -r companies/_template /path/to/private/companies/<company>   # real data stays out of the repo
python3 scripts/company_config.py validate /path/to/private/companies/<company>/company.json
python3 scripts/company_config.py render /path/to/private/companies/<company>/company.json --out /path/to/project/.agents
```
Then install any external skills you want (`catalog/external-skills.json`), connect integrations read-only by
following `integrations/<id>/README.md`, open the project in Claude Code and ask:
"Use the company-orchestrator skill to increase company sales." Full guide: `docs/installation/claude-code.md`.
Your existing `~/.claude` setup is not touched unless you choose `--target ~/.claude`.
