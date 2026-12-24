"""mcp_server: MCP handshake, tools, prompts, path safety, memory and the real stdio process."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import mcp_server as m  # noqa: E402


def rpc(method, params=None, mid=1):
    msg = {"jsonrpc": "2.0", "id": mid, "method": method}
    if params is not None:
        msg["params"] = params
    return m.handle(msg)


def call(tool, **args):
    r = rpc("tools/call", {"name": tool, "arguments": args})["result"]
    return r["isError"], r["content"][0]["text"]


class TestProtocol(unittest.TestCase):
    def test_initialize_echoes_supported_version(self):
        r = rpc("initialize", {"protocolVersion": "2025-03-26"})["result"]
        self.assertEqual(r["protocolVersion"], "2025-03-26")
        self.assertIn("tools", r["capabilities"])
        self.assertEqual(r["serverInfo"]["name"], "company-os")

    def test_initialize_unknown_version_gets_latest(self):
        r = rpc("initialize", {"protocolVersion": "1999-01-01"})["result"]
        self.assertEqual(r["protocolVersion"], m.PROTOCOLS[0])

    def test_notifications_get_no_reply(self):
        self.assertIsNone(m.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        self.assertIsNone(m.handle({"jsonrpc": "2.0", "method": "notifications/unknown"}))

    def test_errors(self):
        self.assertEqual(rpc("nope")["error"]["code"], -32601)
        self.assertEqual(m.handle({"id": 1, "method": "ping"})["error"]["code"], -32600)
        self.assertEqual(rpc("tools/call", {"name": "missing"})["error"]["code"], -32602)
        self.assertEqual(rpc("tools/call", {"name": "find_skills", "arguments": []})["error"]["code"], -32602)
        self.assertIsNone(m.handle({"jsonrpc": "2.0", "id": 3, "result": {}}))

    def test_tool_list_has_schemas(self):
        tools = rpc("tools/list")["result"]["tools"]
        names = {t["name"] for t in tools}
        self.assertTrue({"find_skills", "get_skill", "plan_workflow", "memory_add"} <= names)
        for t in tools:
            self.assertEqual(t["inputSchema"]["type"], "object")
            self.assertIn("readOnlyHint", t["annotations"])

    def test_readonly_env_hides_writes(self):
        with mock.patch.dict(os.environ, {"COMPANY_OS_MCP_READONLY": "1"}):
            names = {t["name"] for t in rpc("tools/list")["result"]["tools"]}
            self.assertNotIn("memory_add", names)
            self.assertEqual(rpc("tools/call", {"name": "memory_add", "arguments": {}})["error"]["code"], -32602)


class TestTools(unittest.TestCase):
    def test_find_skills_ranks_by_name(self):
        err, text = call("find_skills", query="month end close", limit=3)
        self.assertFalse(err)
        self.assertEqual(json.loads(text)["skills"][0]["name"], "month-end-close")

    def test_find_skills_department_filter_and_bad_limit(self):
        err, text = call("find_skills", department="finance", limit=50)
        self.assertTrue(all(s["department"] == "finance" for s in json.loads(text)["skills"]))
        self.assertTrue(call("find_skills", limit="ten")[0])

    def test_get_skill_and_reference_file(self):
        err, text = call("get_skill", name="cfo-advisor")
        self.assertFalse(err)
        self.assertIn("More files in this skill", text)
        ref = text.rsplit(": ", 1)[1].split(", ")[0]
        self.assertFalse(call("get_skill", name="cfo-advisor", file=ref)[0])

    def test_get_skill_blocks_path_escape(self):
        for bad in ("../../../CLAUDE.md", "/etc/passwd", "../financial-analyst/SKILL.md"):
            self.assertTrue(call("get_skill", name="cfo-advisor", file=bad)[0], bad)
        self.assertTrue(call("get_skill", name="../secrets")[0])
        self.assertTrue(call("get_skill", name="no-such-skill")[0])

    def test_agents(self):
        names = [a["name"] for a in json.loads(call("list_agents", department="finance")[1])["agents"]]
        self.assertIn("finance-lead", names)
        err, text = call("get_agent", name="finance-lead")
        self.assertFalse(err)
        self.assertNotIn("\nmodel:", text)  # frontmatter stripped

    def test_plan_workflow(self):
        err, text = call("plan_workflow", objective="launch a new product")
        self.assertFalse(err)
        plan = json.loads(text)
        self.assertEqual(plan["workflow"], "product-launch")
        self.assertTrue(plan["valid"])
        self.assertTrue(call("plan_workflow", objective="  ")[0])
        self.assertTrue(call("plan_workflow", objective="x", workflow_id="nope")[0])

    def test_prompts(self):
        prompts = rpc("prompts/list")["result"]["prompts"]
        self.assertIn("finance-lead", {p["name"] for p in prompts})
        r = rpc("prompts/get", {"name": "finance-lead", "arguments": {"task": "review margins"}})["result"]
        self.assertTrue(r["messages"][0]["content"]["text"].endswith("Task: review margins"))
        self.assertEqual(rpc("prompts/get", {"name": "nope"})["error"]["code"], -32602)


class TestMemory(unittest.TestCase):
    def test_no_store_is_a_tool_error(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            err, text = call("memory_search", query="x")
            self.assertTrue(err)
            self.assertIn("COMPANY_OS_MEMORY", text)

    def test_add_then_search(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"COMPANY_OS_MEMORY": d}):
            err, text = call("memory_add", type="decision", title="Use courier X for Hyderabad",
                             body="Cheaper per parcel.", owner="ops")
            self.assertFalse(err, text)
            err, text = call("memory_search", query="courier Hyderabad")
            self.assertFalse(err)
            self.assertIn("Use courier X for Hyderabad", text)
            self.assertFalse(call("memory_search", query="courier", mode="context")[0])

    def test_add_validation(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"COMPANY_OS_MEMORY": d}):
            self.assertTrue(call("memory_add", type="action", title="Call supplier")[0])  # needs owner + due
            self.assertTrue(call("memory_add", type="lesson", title="t", body="password = hunter2hunter2")[0])
            self.assertTrue(call("memory_add", type="nope", title="t")[0])
            self.assertEqual(list(Path(d).rglob("*.md")), [])


class TestStdio(unittest.TestCase):
    def test_real_process(self):
        lines = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
             "params": {"name": "find_skills", "arguments": {"query": "pricing", "limit": 1}}},
        ]
        stdin = "\n".join(json.dumps(x) for x in lines) + "\nnot json\n"
        p = subprocess.run([sys.executable, str(ROOT / "scripts/mcp_server.py")], input=stdin, text=True,
                           capture_output=True, timeout=30, cwd=tempfile.gettempdir())
        out = [json.loads(line) for line in p.stdout.splitlines()]
        self.assertEqual([o.get("id") for o in out], [1, 2, None])
        self.assertEqual(out[2]["error"]["code"], -32700)
        self.assertIn("ready", p.stderr)


if __name__ == "__main__":
    unittest.main()
