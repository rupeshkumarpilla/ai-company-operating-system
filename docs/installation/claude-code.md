# Installing into Claude Code (later, on your Mac)

Nothing in this repository installs itself. These steps are for when you decide to connect it.

## 1. Clone (private repo — requires your GitHub login)
```bash
git clone https://github.com/rupeshkumarpilla/ai-company-operating-system.git ~/ai-company-operating-system
cd ~/ai-company-operating-system
python3 tests/validate.py && python3 -m unittest discover -s tests -v
```

## 2a. Install as a Claude Code plugin (recommended)
The repository is a plugin (`.claude-plugin/plugin.json`) and its own marketplace (`.claude-plugin/marketplace.json`).
Skills, agents and commands are namespaced `company-os:` so they cannot clash with your other plugins (e.g. ECC).

Try it for one session without installing anything:
```bash
claude --plugin-dir ~/ai-company-operating-system
```
Install it (from a local clone, or from GitHub — the repository is private, so your git login must reach it):
```
/plugin marketplace add ~/ai-company-operating-system        # or: rupeshkumarpilla/ai-company-operating-system
/plugin install company-os@company-os
```
What you get:
- 84 skills (`/company-os:<skill>` or loaded automatically), 27 agents (`company-os:<agent>`).
- Commands: `/company-os:plan <objective>`, `/company-os:company [slug]`, `/company-os:doctor`, `/company-os:evals`.
- A SessionStart hook that adds the routing guide (`runtime/CLAUDE.md`) to each session, because plugins cannot
  ship a CLAUDE.md. It is skipped when the project already has the guide. It reads one file and makes no network calls.
Check it: `/company-os:doctor` or `python3 scripts/doctor.py --plugin`.

## 2b. Or copy into one project's `.claude/` folder
```bash
python3 scripts/install.py --target /path/to/your-project/.claude --departments all --dry-run
python3 scripts/install.py --target /path/to/your-project/.claude --departments all
```
- `--mode symlink` (default) keeps the install updated by `git pull`; `--mode copy` freezes it.
- Existing skills/agents with the same name are **kept** unless you pass `--force`.
- It also installs the runtime routing guide (`runtime/CLAUDE.md` → `<project>/.claude/CLAUDE.md`), which tells
  Claude to route business questions to the matching skill, find data before calling it missing, and assume
  rather than block. An existing `.claude/CLAUDE.md` is kept; skip the guide with `--no-runtime-guide`. Your existing
  Product Design Department and design skills in `~/.claude` are not touched.
- Install only what you need: `--departments marketing,sales,finance` (executive + shared are always included).
  Agents may reference skills of other departments; install those departments too or the agent will skip them.
- It writes `<project>/.claude/company-os.json` (the repository path) so the orchestrator and company-context
  skills can find the repository scripts, workflows and catalog. Moving the repository breaks this: rerun the installer.
- Check the install: `python3 scripts/doctor.py --target /path/to/your-project/.claude`.
- Global install (`--target ~/.claude`) only after review.

## 3. Install preserved external skills you want (see `catalog/external-skills.json`)
`taste-skill`, `web-design-guidelines` (upstream), `awesome-design-md` library, `image-to-code` (keep your local copy).

## 4. Configure the company
```bash
cp -r companies/_template companies/<your-company>     # or keep it outside the repo
python3 scripts/company_config.py validate companies/<your-company>/company.json
python3 scripts/company_config.py render companies/<your-company>/company.json --out /path/to/your-project/.agents
export COMPANY_OS_COMPANY=<your-company>
```
Keep real company configs in a private location; never commit credentials.

## 5. Connect integrations one by one
Follow `integrations/<id>/README.md`. Start read-only, against demo/staging (e.g. a demo ERPNext site), never
production first. Add MCP servers through Claude Code's own MCP configuration; this repo does not edit settings.

## 6. Use it
In Claude Code inside the project:
> Use the company-orchestrator skill: increase company sales over the next 6 months.

or run a single workflow: `python3 ~/ai-company-operating-system/scripts/orchestrate.py plan "monthly review"`.

## Uninstall
Plugin: `/plugin uninstall company-os@company-os`. Project install: delete the installed `skills/<name>` and `agents/<name>.md` entries from the target `.claude` folder
(symlinks point back into the clone).
