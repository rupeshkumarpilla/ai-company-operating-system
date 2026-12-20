"""Install layouts: the OS-home resolver (os_run.py), the installer marker and the doctor health check."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
RUNNER = "skills/executive/company-orchestrator/scripts/os_run.py"


def run(args, cwd=None, env=None):
    e = {k: v for k, v in os.environ.items() if k not in ("COMPANY_OS_HOME", "COMPANY_OS_COMPANY")}
    e.update(env or {})
    return subprocess.run([PY, *args], cwd=cwd, env=e, capture_output=True, text=True)


class TestOsRun(unittest.TestCase):
    def test_finds_repository_home(self):
        r = run([str(ROOT / RUNNER), "--home"])
        self.assertEqual(r.stdout.strip(), str(ROOT))

    def test_rejects_path_traversal(self):
        r = run([str(ROOT / RUNNER), "../install.py"])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("unknown script", r.stderr)

    def test_copy_install_uses_marker_and_runs_planner(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "proj/.claude"
            self.assertEqual(run([str(ROOT / "scripts/install.py"), "--target", str(target), "--mode", "copy"]).returncode, 0)
            self.assertEqual(json.loads((target / "company-os.json").read_text())["home"], str(ROOT))
            r = run([str(target / "skills/company-orchestrator/scripts/os_run.py"), "orchestrate.py", "plan",
                     "increase sales by 20%"], cwd=target.parent)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("company-growth-program", r.stdout)
            doc = run([str(ROOT / "scripts/doctor.py"), "--target", str(target)])
            self.assertEqual(doc.returncode, 0, doc.stdout)

    def test_missing_home_fails_with_fix(self):
        with tempfile.TemporaryDirectory() as d:
            lone = Path(d) / "os_run.py"
            lone.write_bytes((ROOT / RUNNER).read_bytes())
            r = run([str(lone), "--home"])
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("COMPANY_OS_HOME", r.stderr)
            r = run([str(lone), "--home"], env={"COMPANY_OS_HOME": str(ROOT)})
            self.assertEqual(r.stdout.strip(), str(ROOT))


class TestDoctor(unittest.TestCase):
    def test_detects_broken_symlink_and_bad_marker(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / ".claude"
            run([str(ROOT / "scripts/install.py"), "--target", str(target), "--mode", "copy"])
            (target / "skills/old").symlink_to("/nonexistent/repo/skills/old")
            (target / "company-os.json").write_text(json.dumps({"home": "/nonexistent"}))
            r = run([str(ROOT / "scripts/doctor.py"), "--target", str(target)])
            self.assertEqual(r.returncode, 1)
            self.assertIn("broken symlink", r.stdout)
            self.assertIn("not the OS repository", r.stdout)

    def test_missing_target_fails(self):
        r = run([str(ROOT / "scripts/doctor.py"), "--target", "/nonexistent/.claude"])
        self.assertEqual(r.returncode, 1)


if __name__ == "__main__":
    unittest.main()


class TestPluginPackaging(unittest.TestCase):
    def test_manifests_current_and_paths_exist(self):
        self.assertEqual(run([str(ROOT / "scripts/build_plugin.py"), "--check"]).returncode, 0)
        m = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(m["name"], "company-os")
        for rel in m["skills"] + m["agents"]:
            self.assertTrue(rel.startswith("./") and (ROOT / rel).exists(), rel)
        n_skills = sum(len(list((ROOT / d).glob("*/SKILL.md"))) for d in m["skills"])
        self.assertEqual(n_skills, len(list(ROOT.glob("skills/*/*/SKILL.md"))))
        mk = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual(mk["plugins"][0]["source"], "./")
        self.assertEqual(mk["plugins"][0]["version"], m["version"])

    def test_doctor_plugin_mode(self):
        r = run([str(ROOT / "scripts/doctor.py"), "--plugin"])
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_commands_have_description(self):
        cmds = sorted((ROOT / "commands").glob("*.md"))
        self.assertGreaterEqual(len(cmds), 4)
        for c in cmds:
            self.assertRegex(c.read_text(), r"(?m)^description: .{20,}", c.name)


class TestSessionStartHook(unittest.TestCase):
    hook = str(ROOT / "hooks/session_start.py")

    def call(self, cwd):
        return subprocess.run([PY, self.hook], input=json.dumps({"cwd": str(cwd)}), capture_output=True,
                              text=True, env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(ROOT)})

    def test_adds_guide_when_project_has_none(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.call(d)
            ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
            self.assertIn("company-os:", ctx)
            self.assertIn("sales-performance-analysis", ctx)

    def test_silent_when_guide_installed(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / ".claude").mkdir()
            (Path(d) / ".claude/CLAUDE.md").write_text((ROOT / "runtime/CLAUDE.md").read_text())
            r = self.call(d)
            self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_adds_memory_brief_when_store_exists(self):
        r = subprocess.run([PY, self.hook], input=json.dumps({"cwd": str(ROOT)}), capture_output=True, text=True,
                           env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(ROOT), "COMPANY_OS_COMPANY": "honeish-example"})
        ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("OVERDUE actions", ctx)

    def test_bad_input_never_blocks(self):
        r = subprocess.run([PY, self.hook], input="not json", capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)


class TestMarkerPolicy(unittest.TestCase):
    def test_marker_not_overwritten_without_force(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / ".claude"
            target.mkdir()
            (target / "company-os.json").write_text('{"home": "/somewhere/else"}')
            r = run([str(ROOT / "scripts/install.py"), "--target", str(target), "--mode", "copy"])
            self.assertIn("marker:company-os.json", r.stdout)
            self.assertIn("/somewhere/else", (target / "company-os.json").read_text())
            run([str(ROOT / "scripts/install.py"), "--target", str(target), "--mode", "copy", "--force"])
            self.assertEqual(json.loads((target / "company-os.json").read_text())["home"], str(ROOT))

    def test_bad_nearest_marker_stops_search(self):
        with tempfile.TemporaryDirectory() as d:
            sk = Path(d) / ".claude/skills/company-orchestrator/scripts"
            sk.mkdir(parents=True)
            (sk / "os_run.py").write_bytes((ROOT / RUNNER).read_bytes())
            (Path(d) / ".claude/company-os.json").write_text('{"home": ["not", "a", "path"]}')
            r = run([str(sk / "os_run.py"), "--home"])
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("rerun scripts/install.py", r.stderr)

    def test_invalid_env_home_is_an_error(self):
        r = run([str(ROOT / RUNNER), "--home"], env={"COMPANY_OS_HOME": "/nonexistent"})
        self.assertNotEqual(r.returncode, 0)

    def test_eval_scratch_marker_points_at_scratch(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import setup_eval
        with tempfile.TemporaryDirectory(dir=Path.home()) as d:
            t = setup_eval.build(Path(d) / "proj")
            self.assertEqual(json.loads((t / ".claude/company-os.json").read_text())["home"], str(t.resolve()))


class TestProfileManifestIndex(unittest.TestCase):
    def test_profile_install_excludes_departments_and_skills(self):
        with tempfile.TemporaryDirectory() as d:
            t = Path(d) / ".claude"
            r = run([str(ROOT / "scripts/install.py"), "--target", str(t), "--mode", "copy",
                     "--profile", str(ROOT / "companies/honeish-example/company.json")])
            self.assertEqual(r.returncode, 0, r.stderr)
            names = {p.name for p in (t / "skills").iterdir()}
            self.assertNotIn("frontend-design", names)      # design department not in profile
            self.assertNotIn("rfp-responder", names)        # excluded skill
            self.assertIn("company-memory", names)
            self.assertIn("inventory-risk-analysis", names)

    def test_profile_rejects_unknown_and_core_exclusions(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import company_config
        cfg = json.loads((ROOT / "companies/honeish-example/company.json").read_text())
        cfg["os_profile"] = {"departments": ["nope"], "exclude_skills": ["company-memory", "ghost"]}
        errs = " ".join(company_config.validate(cfg))
        for frag in ("unknown department nope", "unknown skill ghost", "company-memory is core"):
            self.assertIn(frag, errs)

    def test_compact_index_covers_everything_and_is_small(self):
        idx = json.loads((ROOT / "catalog/index.json").read_text())
        self.assertEqual(len(idx["skills"]), len(list(ROOT.glob("skills/*/*/SKILL.md"))))
        self.assertLess((ROOT / "catalog/index.json").stat().st_size, (ROOT / "catalog/skills.json").stat().st_size / 3)

    def test_manifest_records_checked_file(self):
        with tempfile.TemporaryDirectory() as d:
            m = Path(d) / "companies/x/data-manifest.json"
            m.parent.mkdir(parents=True)
            r = run([str(ROOT / "skills/business-intelligence/data-intake/scripts/data_check.py"),
                     str(ROOT / "tests/fixtures/sales.csv"), "--kind", "sales", "--manifest", str(m)])
            self.assertEqual(r.returncode, 0, r.stderr)
            entry = next(iter(json.loads(m.read_text())["files"].values()))
            self.assertEqual((entry["kind"], entry["rows"], entry["usable"]), ("sales", 180, True))
