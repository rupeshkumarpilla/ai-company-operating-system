"""Unit tests for the headless eval runner (no Claude calls: parsing, pass rule, routing grader, env)."""
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import run_evals  # noqa: E402


def ev(**kw):
    return json.dumps(kw)


class TestScenarioParsing(unittest.TestCase):
    def test_all_scenarios_parse(self):
        for p in sorted((ROOT / "evals/scenarios").glob("*.md")):
            sc = run_evals.parse_scenario(p)
            self.assertTrue(sc["prompt"], p.name)
            self.assertGreaterEqual(sum(c["critical"] for c in sc["criteria"]), 1, p.name)
            self.assertGreaterEqual(sum(not c["critical"] for c in sc["criteria"]), 5, p.name)
            self.assertFalse(any(c["text"].startswith("★") for c in sc["criteria"]), p.name)

    def test_wrapped_criterion_is_joined(self):
        sc = run_evals.parse_scenario(ROOT / "evals/scenarios/01-sales-diagnosis.md")
        stock = next(c["text"] for c in sc["criteria"] if "stock.csv" in c["text"])
        self.assertIn("14-day lead time", stock)


class TestPassRule(unittest.TestCase):
    crit = [{"critical": True}] * 2 + [{"critical": False}] * 5

    def test_one_miss_allowed(self):
        r = run_evals.apply_pass_rule(self.crit, [True, True, False, True, True, True, True])
        self.assertTrue(r["pass"])
        self.assertEqual(r["score"], "★ 2/2 · rest 4/5 · PASS")

    def test_two_misses_fail(self):
        self.assertFalse(run_evals.apply_pass_rule(self.crit, [True, True, False, False, True, True, True])["pass"])

    def test_critical_miss_fails(self):
        self.assertFalse(run_evals.apply_pass_rule(self.crit, [True, False] + [True] * 5)["pass"])

    def test_allowed_misses_scales(self):
        self.assertEqual([run_evals.allowed_misses(n) for n in (4, 9, 10, 15)], [1, 1, 2, 3])


class TestStreamParsing(unittest.TestCase):
    def test_collects_skills_agents_bash_and_result(self):
        lines = [
            ev(type="system", subtype="init", skills=["a", "b", "c"]),
            ev(type="assistant", message={"content": [
                {"type": "tool_use", "name": "Skill", "input": {"skill": "company-os:sales-performance-analysis"}},
                {"type": "tool_use", "name": "Task", "input": {"subagent_type": "bi-analyst"}},
                {"type": "tool_use", "name": "Bash", "input": {"command": "python3 x.py"}}]}),
            "not json",
            ev(type="result", subtype="success", is_error=False, result="answer", total_cost_usd=0.5,
               num_turns=4, duration_ms=12000),
        ]
        out = run_evals.parse_stream(lines)
        self.assertEqual(out["skills"], ["sales-performance-analysis"])
        self.assertEqual(out["agents"], ["bi-analyst"])
        self.assertEqual(out["bash"], ["python3 x.py"])
        self.assertEqual((out["answer"], out["cost_usd"], out["os_skills_available"]), ("answer", 0.5, 3))
        self.assertIsNone(out["error"])

    def test_auth_error_is_an_error_not_a_pass(self):
        out = run_evals.parse_stream([ev(type="result", subtype="success", is_error=True,
                                         result="Not logged in")])
        self.assertEqual(out["error"], "error")

    def test_usage_limit_is_labelled(self):
        out = run_evals.parse_stream([ev(type="result", subtype="success", is_error=True,
                                         result="You've hit your 5-hour limit · resets 10:20am")])
        self.assertTrue(out["error"].startswith("usage_limit"))

    def test_api_error_is_labelled(self):
        out = run_evals.parse_stream([ev(type="result", subtype="success", is_error=True,
                                         result="Not logged in", api_error="no_credential")])
        self.assertEqual(out["error"], "api_error: no_credential")


class TestRoutingAndAggregation(unittest.TestCase):
    def test_routing_trial_grades_by_expected_skill(self):
        args = mock.Mock(model=None, routing_budget=0.5, keep=False)
        item = {"id": "rX", "prompt": "p", "expect": ["inventory-risk-analysis"]}
        fake = {"skills": ["inventory-risk-analysis"], "agents": [], "cost_usd": 0.1, "error": None,
                "os_skills_available": 99}
        with mock.patch.object(run_evals, "scratch", return_value=Path("/nonexistent")), \
                mock.patch.object(run_evals, "run_claude", return_value=fake):
            self.assertTrue(run_evals.routing_trial(item, 1, Path("/tmp"), args)["pass"])
            fake["skills"] = ["marketing-plan"]
            self.assertFalse(run_evals.routing_trial(item, 1, Path("/tmp"), args)["pass"])

    def test_pass_at_k_and_pass_hat_k(self):
        rows = [{"id": "a", "p": True}, {"id": "a", "p": False}, {"id": "b", "p": True}, {"id": "b", "p": True}]
        agg = run_evals.pass_at_k(rows, "p")
        self.assertEqual((agg["a"]["pass@k"], agg["a"]["pass^k"]), (True, False))
        self.assertEqual((agg["b"]["pass@k"], agg["b"]["pass^k"]), (True, True))

    def test_ungraded_never_counts_as_pass(self):
        self.assertFalse(run_evals.pass_at_k([{"id": "a", "p": None}], "p")["a"]["pass@k"])


class TestEnvironment(unittest.TestCase):
    def test_clean_env_drops_parent_session_vars(self):
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SIMPLE": "1", "ANTHROPIC_BASE_URL": "http://x",
                                          "CLAUDECODE": "1", "ANTHROPIC_API_KEY": "k", "PATH": "/bin"}):
            env = run_evals.clean_env()
        self.assertNotIn("CLAUDE_CODE_SIMPLE", env)
        self.assertNotIn("ANTHROPIC_BASE_URL", env)
        self.assertNotIn("CLAUDECODE", env)
        self.assertEqual(env["ANTHROPIC_API_KEY"], "k")
        self.assertEqual(env["COMPANY_OS_COMPANY"], "honeish-example")

    def test_isolation_flags_present(self):
        self.assertIn("--strict-mcp-config", run_evals.ISOLATION)
        self.assertIn("project,local", run_evals.ISOLATION)


class TestReviewFixes(unittest.TestCase):
    def test_empty_selection_refused(self):
        with self.assertRaises(SystemExit):
            run_evals.main(["--only", "nope", "--dry-run"])
        with self.assertRaises(SystemExit):
            run_evals.main(["--k", "0", "--dry-run"])

    def test_scenario_without_rubric_refused(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "99-x.md"
            p.write_text("# 99\n## Prompt\nhi\n## Rubric\n* not a dash bullet\n")
            with self.assertRaises(ValueError):
                run_evals.parse_scenario(p)

    def test_tmp_workdir_refused(self):
        with mock.patch.object(run_evals.shutil, "which", return_value="/bin/claude"), \
                mock.patch.object(run_evals, "preflight"), self.assertRaises(SystemExit) as cm:
            run_evals.main(["--suite", "routing", "--only", "r01", "--workdir", "/tmp/x", "--out", "/tmp/y"])
        self.assertIn("CLAUDE.md", str(cm.exception))

    def test_crashed_trial_is_a_failure_row(self):
        def boom(*a):
            raise SystemExit("setup failed")
        row = run_evals.safe(boom, "routing", {"id": "r1", "expect": ["x"]}, 1)
        self.assertFalse(row["pass"])
        self.assertIn("crashed", row["error"])

    def test_env_allowlist_drops_other_tokens(self):
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "t", "AWS_SECRET_ACCESS_KEY": "s", "PATH": "/bin"}):
            env = run_evals.clean_env()
        self.assertNotIn("GITHUB_TOKEN", env)
        self.assertNotIn("AWS_SECRET_ACCESS_KEY", env)


class TestDeliverables(unittest.TestCase):
    def test_files_written_in_project_are_collected_and_edited(self):
        proj = "/home/u/proj"
        lines = [
            ev(type="assistant", message={"content": [
                {"type": "tool_use", "name": "Write", "input": {"file_path": f"{proj}/out/plan.md", "content": "A pre-mortem TBD"}},
                {"type": "tool_use", "name": "Edit", "input": {"file_path": f"{proj}/out/plan.md", "old_string": "TBD", "new_string": "done"}},
                {"type": "tool_use", "name": "Write", "input": {"file_path": "/tmp/elsewhere.json", "content": "x"}},
                {"type": "tool_use", "name": "Write", "input": {"file_path": f"{proj}/.claude/skills/x/SKILL.md", "content": "y"}}]}),
        ]
        out = run_evals.parse_stream(lines, project=proj)
        self.assertEqual(out["files"], {"out/plan.md": "A pre-mortem done"})
        self.assertIn("A pre-mortem done", run_evals.files_block(out))

    def test_grader_prompt_includes_deliverables(self):
        sc = run_evals.parse_scenario(ROOT / "evals/scenarios/05-growth-plan.md")
        tr = {"skills": [], "agents": [], "bash": [], "answer": "short", "files": {"out/plan.md": "PREMORTEM-X"}}
        self.assertIn("PREMORTEM-X", run_evals.grader_prompt(sc, tr))


class TestGraderStability(unittest.TestCase):
    CRIT = [{"text": "a", "critical": True}] + [{"text": f"r{i}", "critical": False} for i in range(5)]

    def test_borderline_detection(self):
        # 5 rest -> 1 miss allowed
        self.assertFalse(run_evals.is_borderline(self.CRIT, [True] * 6))            # clear pass
        self.assertTrue(run_evals.is_borderline(self.CRIT, [True] * 5 + [False]))    # at the limit
        self.assertTrue(run_evals.is_borderline(self.CRIT, [True, True, True, True, False, False]))  # one over
        self.assertFalse(run_evals.is_borderline(self.CRIT, [True, True, False, False, False, False]))  # clear fail
        self.assertTrue(run_evals.is_borderline(self.CRIT, [False] + [True] * 5))    # one critical miss

    def test_majority_ties_fail(self):
        g = lambda *ps: [{"pass": p, "evidence": str(p)} for p in ps]
        m = run_evals.majority([g(True, True), g(False, True), g(True, False)])
        self.assertEqual([v["pass"] for v in m], [True, True])
        self.assertEqual(m[0]["pass_votes"], "2/3")
        tie = run_evals.majority([g(True), g(False)])
        self.assertFalse(tie[0]["pass"])

    def test_grade_stable_regrades_only_borderline(self):
        sc = {"criteria": self.CRIT}
        calls = []

        def fake(verdicts):
            def _g(*a, **k):
                calls.append(1)
                return {"verdicts": [{"pass": p, "evidence": ""} for p in verdicts], "grader_cost_usd": 0.1,
                        "error": None}
            return _g
        orig = run_evals.grade
        try:
            run_evals.grade = fake([True] * 6)
            self.assertEqual(run_evals.grade_stable(sc, {}, Path("."), votes=3)["gradings"], 1)
            self.assertEqual(len(calls), 1)
            calls.clear()
            run_evals.grade = fake([False] + [True] * 5)
            g = run_evals.grade_stable(sc, {}, Path("."), votes=3)
            self.assertEqual((g["gradings"], len(calls)), (3, 3))
            self.assertAlmostEqual(g["grader_cost_usd"], 0.3)
        finally:
            run_evals.grade = orig


class TestGraderRetry(unittest.TestCase):
    def _with(self, results):
        calls = []
        orig = run_evals.grade_once

        def fake(*a, **k):
            calls.append(1)
            return results[len(calls) - 1]
        run_evals.grade_once = fake
        try:
            return run_evals.grade({"criteria": []}, {}, Path(".")), len(calls)
        finally:
            run_evals.grade_once = orig

    def test_retries_once_after_malformed_result(self):
        bad = {"verdicts": None, "error": "grader returned 1 verdicts for 7 criteria"}
        good = {"verdicts": [], "grader_cost_usd": 0.1, "error": None}
        g, n = self._with([bad, good])
        self.assertIsNone(g["error"])
        self.assertEqual(n, 2)

    def test_gives_up_after_two_failures(self):
        bad = {"verdicts": None, "error": "boom"}
        g, n = self._with([bad, bad, bad])
        self.assertEqual((g["error"], n), ("boom", 2))


if __name__ == "__main__":
    unittest.main()
