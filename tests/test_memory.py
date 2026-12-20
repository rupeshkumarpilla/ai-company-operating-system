"""Company memory: notes, links, retrieval (BM25 + linked context), brief, hygiene checks, graph, safety."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEM = ROOT / "skills/shared/company-memory/scripts/memory.py"
EXAMPLE = ROOT / "companies/honeish-example/memory"


def mem(store, *args, env=None):
    e = {k: v for k, v in os.environ.items() if k not in ("COMPANY_OS_MEMORY", "COMPANY_OS_COMPANY")}
    e.update(env or {})
    return subprocess.run([sys.executable, str(MEM), "--store", str(store), *args], capture_output=True,
                          text=True, env=e)


class MemoryCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / "memory"
        self.assertEqual(mem(self.store, "init").returncode, 0)

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, *args):
        r = mem(self.store, "add", *args)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()


class TestWriting(MemoryCase):
    def test_links_are_canonical_and_visible_to_graph_tools(self):
        self.add("--type", "entity", "--title", "SKU-A", "--body", "jar")
        d = self.add("--type", "decision", "--title", "Keep price", "--owner", "finance-lead",
                     "--links", "SKU-A", "--body", "see [[sku a]]", "--date", "2026-12-01")
        text = (self.store / "decisions" / f"{d}.md").read_text()
        self.assertIn("links: sku-a", text)
        self.assertIn("Links: [[sku-a]]", text)
        self.assertIn("see [[sku-a]]", text)

    def test_required_fields_and_bad_dates_refused(self):
        self.assertNotEqual(mem(self.store, "add", "--type", "action", "--title", "x", "--owner", "a").returncode, 0)
        self.assertNotEqual(mem(self.store, "add", "--type", "action", "--title", "x", "--owner", "a",
                                "--due", "next week").returncode, 0)
        self.assertNotEqual(mem(self.store, "add", "--type", "rumour", "--title", "x").returncode, 0)

    def test_secrets_refused(self):
        r = mem(self.store, "add", "--type", "lesson", "--title", "x", "--body", "api_key = abcdef123456")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("secret", r.stderr)
        self.assertFalse(any(self.store.rglob("*.md")))

    def test_duplicate_titles_get_unique_ids(self):
        a = self.add("--type", "lesson", "--title", "Same", "--date", "2026-12-01")
        b = self.add("--type", "lesson", "--title", "Same", "--date", "2026-12-01")
        self.assertNotEqual(a, b)

    def test_update_close_and_supersede_keep_history(self):
        old = self.add("--type", "decision", "--title", "Price 10", "--owner", "o", "--date", "2026-11-01")
        new = self.add("--type", "decision", "--title", "Price 12", "--owner", "o", "--date", "2026-12-01")
        self.assertEqual(mem(self.store, "update", old, "--superseded-by", new).returncode, 0)
        text = (self.store / "decisions" / f"{old}.md").read_text()
        self.assertIn("status: superseded", text)
        self.assertIn(f"superseded_by: {new}", text)
        self.assertIn("status → superseded", text)


class TestRetrieval(unittest.TestCase):
    """Runs on the synthetic example store."""

    def test_search_finds_the_relevant_decision_first(self):
        r = mem(EXAMPLE, "--json", "search", "discount for December")
        self.assertEqual(json.loads(r.stdout)[0]["id"], "2026-12-01-no-blanket-december-discount")

    def test_context_adds_linked_notes_within_budget(self):
        r = mem(EXAMPLE, "--json", "context", "should we discount SKU-A", "--max-chars", "1500")
        c = json.loads(r.stdout)
        self.assertIn("margin-floor", c["included"])
        self.assertLessEqual(len(c["text"]), 1600)

    def test_context_surfaces_open_actions_two_links_away(self):
        c = json.loads(mem(EXAMPLE, "--json", "context", "15 % discount on everything").stdout)
        self.assertIn("2026-12-02-reorder-sku-a-from-gamma", c["open_items"])
        self.assertIn("OVERDUE", c["text"])

    def test_context_for_unknown_topic_says_so(self):
        r = mem(EXAMPLE, "context", "quantum blockchain")
        self.assertIn("nothing in memory", r.stdout)

    def test_brief_lists_overdue_and_decisions(self):
        b = json.loads(mem(EXAMPLE, "--json", "brief").stdout)
        self.assertIn("2026-12-02-reorder-sku-a-from-gamma", b["overdue"])
        self.assertIn("2026-12-01-no-blanket-december-discount", b["recent_decisions"])

    def test_example_store_is_clean_and_marked_synthetic(self):
        self.assertEqual(mem(EXAMPLE, "check").returncode, 0)
        for p in EXAMPLE.rglob("*.md"):
            if "graphify-out" not in p.parts:
                self.assertIn("SYNTHETIC EXAMPLE", p.read_text(), p.name)


class TestHygieneAndGraph(MemoryCase):
    def test_check_reports_broken_links_and_missing_owner(self):
        self.add("--type", "lesson", "--title", "L", "--body", "see [[nowhere]]")
        (self.store / "decisions" / "2026-01-01-bad.md").write_text("---\nid: 2026-01-01-bad\ntype: decision\n"
                                                                    "title: Bad\n---\nno owner\n")
        r = mem(self.store, "check")
        self.assertEqual(r.returncode, 1)
        self.assertIn("decision needs owner", r.stdout)
        self.assertIn("[[nowhere]]", r.stdout)

    def test_graph_writes_index_with_backlinks(self):
        self.add("--type", "entity", "--title", "Supplier X", "--body", "s")
        self.add("--type", "lesson", "--title", "L", "--links", "supplier-x", "--body", "b", "--date", "2026-12-01")
        r = mem(self.store, "graph")
        self.assertEqual(r.returncode, 0, r.stderr)
        idx = json.loads((self.store / "index.json").read_text())
        self.assertEqual(idx["notes"]["supplier-x"]["backlinks"], ["2026-12-01-l"])

    @unittest.skipUnless(shutil.which("graphify"), "graphify CLI not installed (optional)")
    def test_graphify_graph_has_note_edges(self):
        self.add("--type", "entity", "--title", "Supplier X", "--body", "s")
        self.add("--type", "lesson", "--title", "L", "--links", "supplier-x", "--body", "b")
        out = json.loads(mem(self.store, "graph").stdout)
        g = json.loads(Path(out["graphify"]).read_text())
        self.assertTrue(any(e.get("relation") == "references" for e in g["links"]))


class TestStoreResolution(unittest.TestCase):
    def test_no_store_configured_fails_with_fix(self):
        e = {k: v for k, v in os.environ.items() if k not in ("COMPANY_OS_MEMORY", "COMPANY_OS_COMPANY")}
        r = subprocess.run([sys.executable, str(MEM), "brief"], capture_output=True, text=True, env=e,
                           cwd=tempfile.gettempdir())
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("COMPANY_OS_MEMORY", r.stderr)

    def test_brief_on_missing_store_is_silent(self):
        r = mem(Path(tempfile.gettempdir()) / "no-such-store-xyz", "brief")
        self.assertEqual((r.returncode, r.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()
