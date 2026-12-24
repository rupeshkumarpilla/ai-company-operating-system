# MCP server: use the AI Company OS from any MCP client

`scripts/mcp_server.py` serves the OS over the [Model Context Protocol](https://modelcontextprotocol.io), so
Claude Desktop, Cursor, VS Code, Claude Code and other MCP clients can use its skills, agent roles, workflows
and company memory. Like every script here it uses only the Python standard library: there is nothing to
`pip install`, and it makes no network calls.

**In Claude Code, prefer the plugin** (see the [README](../../README.md#install)): it loads skills and agents
natively, so they cost fewer tokens than tool calls. Use this server for other clients, or alongside the
plugin when you only want the memory tools.

## Install

You need Python 3.9 or newer and a clone of this repository:
```bash
git clone https://github.com/rupeshkumarpilla/ai-company-operating-system.git
cd ai-company-operating-system
python3 scripts/mcp_server.py --help
```
In every config below, replace `/ABSOLUTE/PATH/ai-company-operating-system` with where you cloned it. Use the
full path to Python (`which python3`, or `where python` on Windows) if your client can't find `python3`.
Update later with `git pull`; restart the client afterwards.

### Claude Code
```bash
claude mcp add company-os -- python3 /ABSOLUTE/PATH/ai-company-operating-system/scripts/mcp_server.py
```
Add `--scope user` to have it in every project, and `-e COMPANY_OS_MEMORY=/ABSOLUTE/PATH/memory` (before
`--`) to turn on the memory tools.

### Claude Desktop
Settings → Developer → Edit Config opens `claude_desktop_config.json`. Add:
```json
{
  "mcpServers": {
    "company-os": {
      "command": "python3",
      "args": ["/ABSOLUTE/PATH/ai-company-operating-system/scripts/mcp_server.py"],
      "env": { "COMPANY_OS_MEMORY": "/ABSOLUTE/PATH/my-company/memory" }
    }
  }
}
```
Restart Claude Desktop. Leave out `env` if you don't want the memory tools.

### Cursor
`~/.cursor/mcp.json` (all projects) or `.cursor/mcp.json` (one project) takes the same `mcpServers` block as
Claude Desktop.

### VS Code
`.vscode/mcp.json`:
```json
{
  "servers": {
    "company-os": {
      "type": "stdio",
      "command": "python3",
      "args": ["/ABSOLUTE/PATH/ai-company-operating-system/scripts/mcp_server.py"]
    }
  }
}
```

### Other clients
Any client that runs a local stdio server works: the command is `python3`, and the only argument is the path
to `scripts/mcp_server.py`.

## What it offers

| Tool | Does | Writes? |
|---|---|---|
| `find_skills` | Search the 84 skills by keywords and/or department | no |
| `get_skill` | Read a skill's instructions, or one of its reference files | no |
| `list_agents`, `get_agent` | List the specialist roles, or read one in full | no |
| `list_workflows` | List the multi-step business workflows | no |
| `plan_workflow` | Turn an objective into steps, agents, skills and human approval gates | no |
| `memory_search` | Search the company memory; `mode: "context"` adds linked notes and open items | no |
| `memory_add` | Save a decision, action, incident, lesson, metric, meeting or entity note | yes |

Every agent is also a **prompt** (in Claude Desktop: the `+` menu), with an optional `task` argument.

A typical session: ask your assistant to "plan a product launch with company-os", or "find the company-os skill
for a 13-week cash forecast and follow it".

## Memory

The memory tools need a store, which is a folder of Markdown notes. Set one of these in the server's `env`:
- `COMPANY_OS_MEMORY`: an absolute path, e.g. a private folder of yours. Recommended.
- `COMPANY_OS_COMPANY`: a company slug; the store is then `companies/<slug>/memory` inside the clone.

Without either, the memory tools return an error that says how to set one. The store format is described in
[company-memory](../../skills/shared/company-memory/SKILL.md).

## Safety

- Only `memory_add` writes, and only into the memory store. Set `COMPANY_OS_MCP_READONLY=1` to hide it.
- `get_skill` reads only text files inside the named skill's folder. Paths that leave it are refused.
- Notes that look like keys, tokens or passwords are refused.
- No network access, no shell commands, nothing outside the repository and the memory store.
- `plan_workflow` marks steps that need a human's OK (`requires_approval`). The server cannot enforce those
  gates in other clients: your assistant must ask you before acting on them.

## Check it

```bash
python3 -m unittest tests.test_mcp_server
```
To click through the tools yourself, the official MCP Inspector (a Node tool, downloaded by `npx`) runs it:
`npx @modelcontextprotocol/inspector python3 scripts/mcp_server.py`.
