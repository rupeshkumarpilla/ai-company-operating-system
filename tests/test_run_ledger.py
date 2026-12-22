"""run_ledger: step order and approval gates are enforced and recorded."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_ledger  # noqa: E402

WF = "inventory-monitoring"


def call(store, *args):
    out = io.StringIO()
    with redirect_stdout(out):
        run_ledger.main(["--runs", str(store), *args])
    return out.getvalue().strip()


class TestRunLedger(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name)
        self.out = self.store / "out"
        self.run = call(self.store, "start", WF, "Weekly stock check", "--out-dir", str(self.out))

    def tearDown(self):
        self.tmp.cleanup()

    def done(self, step):
        """Write the step's declared deliverables, then mark it done."""
        for name in self.load()["steps"][step]["outputs"]:
            (self.out / name).parent.mkdir(parents=True, exist_ok=True)
            (self.out / name).write_text(f"{step} output\n")
        return call(self.store, "done", self.run, step)

    def load(self):
        return json.loads((self.store / f"{self.run}.json").read_text())

    def test_dependencies_enforced(self):
        with self.assertRaises(SystemExit) as e:
            call(self.store, "done", self.run, "proposal")
        self.assertIn("waits for", str(e.exception))

    def test_gate_blocks_until_human_approval(self):
        for step in ("analyse", "suppliers", "clearance", "proposal", "review"):
            self.done(step)
        self.assertIn("needs approval: gate-create-po", call(self.store, "status", self.run))
        with self.assertRaises(SystemExit) as e:
            self.done("create-po")
        self.assertIn("gate-create-po", str(e.exception))
        with self.assertRaises(SystemExit):
            call(self.store, "approve", self.run, "gate-create-po", "--by", "Claude", "--quote", "ok")
        with self.assertRaises(SystemExit):
            call(self.store, "approve", self.run, "gate-create-po", "--by", "Owner", "--quote", " ")
        call(self.store, "approve", self.run, "gate-create-po", "--by", "Owner", "--quote", "yes, order 40 jars")
        self.done("create-po")
        run = self.load()
        self.assertEqual(run["gates"]["gate-create-po"]["approval"]["quote"], "yes, order 40 jars")
        self.assertTrue(run_ledger.summary(run)["complete"])

    def test_skip_needs_reason_and_unblocks(self):
        self.done("analyse")
        with self.assertRaises(SystemExit):
            call(self.store, "skip", self.run, "suppliers")
        call(self.store, "skip", self.run, "suppliers", "--note", "no supplier change this week")
        self.done("clearance")
        self.done("proposal")
        self.assertEqual(self.load()["steps"]["suppliers"]["status"], "skipped")

    def test_done_needs_deliverable_and_records_hash(self):
        with self.assertRaises(SystemExit) as e:
            call(self.store, "done", self.run, "analyse")
        self.assertIn("inventory-risk.json", str(e.exception))
        self.out.mkdir(parents=True, exist_ok=True)
        (self.out / "inventory-risk.json").write_text("")
        with self.assertRaises(SystemExit):
            call(self.store, "done", self.run, "analyse")  # empty file is not a deliverable
        self.done("analyse")
        ev = self.load()["steps"]["analyse"]["evidence"]["inventory-risk.json"]
        self.assertEqual(len(ev["sha256"]), 64)
        self.assertGreater(ev["bytes"], 0)

    def test_old_runs_without_out_dir_still_work(self):
        run = self.load()
        del run["out_dir"]
        (self.store / f"{self.run}.json").write_text(json.dumps(run))
        call(self.store, "done", self.run, "analyse")
        self.assertEqual(self.load()["steps"]["analyse"]["status"], "done")

    def test_rejects_bad_ids(self):
        with self.assertRaises(SystemExit):
            call(self.store, "status", "../etc")
        with self.assertRaises(SystemExit):
            call(self.store, "start", "no-such-workflow", "x")


if __name__ == "__main__":
    unittest.main()
