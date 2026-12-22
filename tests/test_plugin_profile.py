"""build_plugin --profile: trimmed, self-contained plugin built outside the repository."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_plugin  # noqa: E402

PROFILE = ROOT / "companies" / "honeish-example" / "company.json"


class TestProfilePlugin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "plugin"
        with redirect_stdout(io.StringIO()):
            build_plugin.build_profile(PROFILE, cls.out)
        cls.manifest = json.loads((cls.out / ".claude-plugin" / "plugin.json").read_text())
        cls.prof = json.loads(PROFILE.read_text())["os_profile"]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_only_selected_skills(self):
        names = {p.parent.name for p in self.out.glob("skills/*/*/SKILL.md")}
        self.assertTrue(names)
        self.assertFalse(names & set(self.prof["exclude_skills"]))
        depts = {p.parent.parent.name for p in self.out.glob("skills/*/*/SKILL.md")}
        self.assertLessEqual(depts, set(self.prof["departments"]))

    def test_manifest_paths_exist(self):
        for rel in self.manifest["skills"] + self.manifest["agents"]:
            self.assertTrue((self.out / rel).exists(), rel)

    def test_no_company_data_evals_or_tests(self):
        for d in ("companies", "evals", "tests", "examples", ".git"):
            self.assertFalse((self.out / d).exists(), d)

    def test_workflows_reference_only_present_parts(self):
        skills = {p.parent.name for p in self.out.glob("skills/*/*/SKILL.md")}
        agents = {p.stem for p in self.out.glob("agents/*/*.md")}
        wfs = list(self.out.glob("workflows/*/*.workflow.json"))
        self.assertTrue(wfs)
        for wf in wfs:
            for s in json.loads(wf.read_text())["steps"]:
                self.assertIn(s["agent"], agents)
                self.assertLessEqual(set(s["skills"]), skills)

    def test_runtime_scripts_present(self):
        self.assertTrue((self.out / "scripts" / "orchestrate.py").is_file())
        self.assertTrue((self.out / "hooks" / "hooks.json").is_file())

    def test_refuses_unsafe_out(self):
        with self.assertRaises(SystemExit):
            build_plugin.build_profile(PROFILE, ROOT / "out" / "x")
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "keep.txt").write_text("user file")
            with self.assertRaises(SystemExit):
                build_plugin.build_profile(PROFILE, Path(d), force=True)
            self.assertTrue((Path(d) / "keep.txt").exists())


if __name__ == "__main__":
    unittest.main()
