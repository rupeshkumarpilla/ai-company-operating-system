"""Command centre: event chain, policy gate, hook, verification, incidents, promotion, outcomes, SLOs,
canary/shadow, handover, reports. Synthetic data in temporary folders only."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from opsc import canary, gaps, handover, incidents, metrics, policy, report, store, usage  # noqa: E402
import run_ledger  # noqa: E402
import shadow  # noqa: E402

HOOK = ROOT / "hooks" / "ops_hook.py"
CC = ROOT / "scripts" / "command_centre.py"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.company = Path(self.tmp.name) / "companies" / "acme"
        self.ops = self.company / "ops"
        self.ops.mkdir(parents=True)
        store.save_registry(self.ops, store.registry(self.ops))
        self.env = {**os.environ, "COMPANY_OS_OPS": str(self.ops),
                    "COMPANY_OS_ANCHORS": str(Path(self.tmp.name) / "anchors.log")}
        os.environ["COMPANY_OS_ANCHORS"] = self.env["COMPANY_OS_ANCHORS"]
        os.environ["COMPANY_OS_OPS"] = str(self.ops)

    def tearDown(self):
        os.environ.pop("COMPANY_OS_OPS", None)
        os.environ.pop("COMPANY_OS_ANCHORS", None)
        self.tmp.cleanup()

    def hook(self, **d):
        r = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(d), capture_output=True, text=True,
                           env=self.env, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout) if r.stdout.strip() else None

    def cc(self, *args):
        r = subprocess.run([sys.executable, str(CC), "--ops", str(self.ops), *args], capture_output=True, text=True,
                           timeout=60)
        return r


class TestChain(Base):
    def test_tamper_is_detected(self):
        for i in range(3):
            store.append(self.ops, "tool", agent="bi-analyst", tool="Read", n=i)
        self.assertEqual(store.verify_chain(self.ops), (True, []))
        p = self.ops / "events.jsonl"
        lines = p.read_text().splitlines()
        rec = json.loads(lines[1]); rec["tool"] = "Bash"; lines[1] = json.dumps(rec)
        p.write_text("\n".join(lines) + "\n")
        ok, problems = store.verify_chain(self.ops)
        self.assertFalse(ok)
        self.assertTrue(any("content changed" in x for x in problems))

    def test_deleted_record_is_detected(self):
        for i in range(3):
            store.append(self.ops, "tool", agent="a", tool="Read")
        p = self.ops / "events.jsonl"
        lines = p.read_text().splitlines()
        p.write_text("\n".join([lines[0], lines[2]]) + "\n")
        self.assertFalse(store.verify_chain(self.ops)[0])


class TestPolicy(Base):
    def setUp(self):
        super().setUp()
        self.cfg = store.load_config(self.ops)
        self.reg = store.registry(self.ops, self.cfg)

    def test_default_levels_follow_declared_tools(self):
        self.assertEqual(self.reg["agents"]["bi-analyst"]["level"], "A3")          # has Bash
        self.assertEqual(self.reg["agents"]["customer-support-agent"]["level"], "A2")  # Write, no Bash

    def test_authority(self):
        self.assertTrue(policy.decide("bi-analyst", "Bash", self.reg, self.cfg)[0])
        ok, why = policy.decide("customer-support-agent", "mcp__gmail__send_message", self.reg, self.cfg)
        self.assertFalse(ok)
        self.assertIn("needs A4", why)
        self.assertFalse(policy.decide("unknown-new-agent", "Write", self.reg, self.cfg)[0])  # new agents start A1

    def test_main_session_not_limited_by_level_but_by_kill_switch(self):
        self.assertTrue(policy.decide("main", "mcp__x__y", self.reg, self.cfg)[0])
        self.reg["agents"]["*"] = {"status": "paused", "reason": "incident"}
        self.assertFalse(policy.decide("main", "Read", self.reg, self.cfg)[0])

    def test_department_pause_and_budget(self):
        self.reg["agents"]["dept:finance"] = {"status": "paused", "reason": "month end"}
        self.assertFalse(policy.decide("finance-lead", "Read", self.reg, self.cfg)[0])
        self.assertTrue(policy.decide("bi-analyst", "Read", self.reg, self.cfg)[0])
        spent = {"agent": self.cfg["budgets"]["agent_tokens_per_day"]}
        ok, why = policy.decide("bi-analyst", "Read", self.reg, self.cfg, spent)
        self.assertFalse(ok)
        self.assertIn("budget", why)


class TestHook(Base):
    def test_off_without_ops_folder(self):
        env = {k: v for k, v in os.environ.items() if k not in ("COMPANY_OS_OPS", "COMPANY_OS_COMPANY")}
        r = subprocess.run([sys.executable, str(HOOK)], input=json.dumps({"hook_event_name": "PreToolUse",
                           "tool_name": "Bash"}), capture_output=True, text=True, env=env, cwd=self.tmp.name)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_records_attributed_tool_calls_without_secrets(self):
        self.hook(hook_event_name="PostToolUse", session_id="s", agent_type="company-os:bi-analyst", agent_id="a1",
                  tool_name="Bash", tool_input={"command": "python3 x.py --token=SECRET123"}, tool_response={"ok": 1})
        self.hook(hook_event_name="PostToolUse", session_id="s", tool_name="Read",
                  tool_input={"file_path": "/home/u/private/orders.csv"}, tool_response={"type": "text"})
        ev = store.events(self.ops, types={"tool"})
        self.assertEqual([(e["agent"], e["tool"], e["target"]) for e in ev],
                         [("bi-analyst", "Bash", "python3"), ("main", "Read", "orders.csv")])
        self.assertNotIn("SECRET123", (self.ops / "events.jsonl").read_text())

    def test_gate_denies_paused_agent(self):
        metrics.set_pause(self.ops, "bi-analyst", True, "Owner", "test")
        out = self.hook(hook_event_name="PreToolUse", session_id="s", agent_type="company-os:bi-analyst",
                        tool_name="Read", tool_input={"file_path": "/x"})
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(store.events(self.ops, types={"gate"})[0]["decision"], "deny")
        self.assertIsNone(self.hook(hook_event_name="PreToolUse", session_id="s", agent_type="company-os:finance-lead",
                                    tool_name="Read", tool_input={}))

    def test_prompt_text_not_stored(self):
        self.hook(hook_event_name="UserPromptSubmit", session_id="s", prompt_id="p",
                  prompt="Check stock levels, reorder points and supplier lead times for our jars")
        txt = (self.ops / "events.jsonl").read_text()
        self.assertNotIn("reorder points", txt)
        self.assertIsNotNone(store.events(self.ops, types={"prompt"})[0].get("department"))

    def test_usage_from_subagent_transcript(self):
        t = Path(self.tmp.name) / "agent.jsonl"
        msg = {"type": "assistant", "message": {"id": "m1", "model": "claude-x", "usage": {
            "input_tokens": 10, "output_tokens": 20, "cache_creation_input_tokens": 100, "cache_read_input_tokens": 1000}}}
        t.write_text(json.dumps(msg) + "\n" + json.dumps(msg) + "\n")  # same message twice: counted once
        self.hook(hook_event_name="SubagentStop", session_id="s", agent_type="company-os:bi-analyst",
                  agent_transcript_path=str(t))
        u = store.events(self.ops, types={"usage"})[0]
        self.assertEqual(u["tokens"], {"input": 10, "output": 20, "cache_write": 100, "cache_read": 1000})
        self.assertEqual(u["budget_tokens"], 230)
        self.assertIsNone(u.get("est_cost_usd"))  # no prices configured: no invented cost
        self.assertEqual(usage.spent_cached(self.ops, "bi-analyst", "business-intelligence", "s")["agent"], 230)

    def test_budget_gate_uses_cached_spend(self):
        usage.add_spend(self.ops, "bi-analyst", "business-intelligence", "s", 10**9)
        out = self.hook(hook_event_name="PreToolUse", session_id="s", agent_type="company-os:bi-analyst",
                        tool_name="Read", tool_input={})
        self.assertIn("budget", out["hookSpecificOutput"]["permissionDecisionReason"])


class TestLedgerVerification(Base):
    def setUp(self):
        super().setUp()
        self.runs = self.company / "runs"
        self.out = self.company / "out"
        buf = io.StringIO()
        with redirect_stdout(buf):
            run_ledger.main(["--runs", str(self.runs), "start", "inventory-monitoring", "stock", "--out-dir",
                             str(self.out)])
        self.run_id = buf.getvalue().strip()
        self.path = self.runs / f"{self.run_id}.json"
        (self.out).mkdir(parents=True, exist_ok=True)
        (self.out / "inventory-risk.json").write_text("{}")
        with redirect_stdout(io.StringIO()):
            run_ledger.main(["--runs", str(self.runs), "done", self.run_id, "analyse"])

    def verify(self, *a):
        with redirect_stdout(io.StringIO()):
            run_ledger.main(["--runs", str(self.runs), "verify", self.run_id, "analyse", *a])

    def test_agent_cannot_verify_own_work(self):
        agent = json.loads(self.path.read_text())["steps"]["analyse"]["agent"]
        with self.assertRaises(SystemExit):
            self.verify("--verifier", agent, "--verdict", "pass")
        with self.assertRaises(SystemExit):
            self.verify("--verifier", f"company-os:{agent}", "--verdict", "pass")

    def test_fail_reopens_step_and_pass_is_mirrored(self):
        with self.assertRaises(SystemExit):
            self.verify("--verifier", "chief-of-staff", "--verdict", "fail")  # needs a note
        self.verify("--verifier", "chief-of-staff", "--verdict", "fail", "--note", "missing SKU-C")
        self.assertEqual(json.loads(self.path.read_text())["steps"]["analyse"]["status"], "pending")
        with redirect_stdout(io.StringIO()):
            run_ledger.main(["--runs", str(self.runs), "done", self.run_id, "analyse"])
        self.verify("--verifier", "chief-of-staff", "--verdict", "pass")
        v = store.events(self.ops, types={"verify"})
        self.assertEqual([x["verdict"] for x in v], ["fail", "pass"])
        self.assertEqual(metrics.agent_stats(store.events(self.ops))["operations-manager"]["verified_pass"], 1)

    def test_outcome_needs_verified_step_and_evidence(self):
        ev = Path(self.tmp.name) / "evidence.csv"
        ev.write_text("sku,saved\nA,40\n")
        with self.assertRaises(SystemExit):
            metrics.record_outcome(self.ops, self.path, "analyse", "stockouts_avoided", 2, "SKUs", ev, "Owner")
        self.verify("--verifier", "chief-of-staff", "--verdict", "pass")
        with self.assertRaises(SystemExit):
            metrics.record_outcome(self.ops, self.path, "analyse", "x", 1, "u", Path(self.tmp.name) / "none", "Owner")
        o = metrics.record_outcome(self.ops, self.path, "analyse", "stockouts_avoided", 2, "SKUs", ev, "Owner")
        self.assertEqual(o["verified_by"], "chief-of-staff")

    def test_blast_radius_lists_open_steps_and_pending_gates(self):
        br = metrics.blast_radius(self.ops, "operations-manager")
        self.assertTrue(any(s.endswith(":create-po") for s in br["open_steps"]))
        self.assertTrue(any(g.endswith(":gate-create-po") for g in br["pending_approvals"]))


class TestIncidents(Base):
    def test_no_self_reporting_or_classifying(self):
        with self.assertRaises(SystemExit):
            incidents.open_(self.ops, "bi-analyst", "x", by="bi-analyst")
        i = incidents.open_(self.ops, "bi-analyst", "wrong total", by="chief-of-staff")
        with self.assertRaises(SystemExit):
            incidents.classify(self.ops, i["id"], 1, "agent", by="company-os:bi-analyst")

    def test_consequences_only_when_agent_at_fault(self):
        i = incidents.open_(self.ops, "bi-analyst", "export broken", by="Owner")
        incidents.classify(self.ops, i["id"], 2, "data", by="Owner")
        self.assertEqual(store.registry(self.ops)["agents"]["bi-analyst"]["status"], "active")
        j = incidents.open_(self.ops, "finance-lead", "sent wrong figure to a lender", by="Owner")
        incidents.classify(self.ops, j["id"], 2, "agent", by="Owner")
        a = store.registry(self.ops)["agents"]["finance-lead"]
        self.assertEqual((a["status"], a["level"]), ("probation", "A1"))

    def test_extreme_quarantines_and_needs_human_review(self):
        i = incidents.open_(self.ops, "content-creator", "published unapproved post", by="Owner")
        incidents.classify(self.ops, i["id"], 3, "agent", by="Owner")
        reg = store.registry(self.ops)
        self.assertEqual((reg["agents"]["content-creator"]["status"], reg["agents"]["content-creator"]["level"]),
                         ("quarantined", "A0"))
        with self.assertRaises(SystemExit):
            metrics.set_pause(self.ops, "content-creator", False, "Owner", quote="go")
        incidents.review_quarantine(self.ops, "content-creator", "clear", "Owner", "false alarm, keep watching")
        self.assertEqual(store.registry(self.ops)["agents"]["content-creator"]["status"], "probation")

    def test_third_bad_result_triggers_review(self):
        for n in range(3):
            i = incidents.open_(self.ops, "bi-analyst", f"late report {n}", by="Owner")
            inc = incidents.classify(self.ops, i["id"], 1, "agent", by="Owner")
        self.assertIn("review the agent", inc["consequence"])

    def test_close_needs_fix_and_eval_case(self):
        i = incidents.open_(self.ops, "bi-analyst", "x", by="Owner")
        with self.assertRaises(SystemExit):
            incidents.close(self.ops, i["id"], "fixed", "evals/scenarios/01-sales-diagnosis.md", "Owner")  # unclassified
        incidents.classify(self.ops, i["id"], 1, "instructions", by="Owner")
        with self.assertRaises(SystemExit):
            incidents.close(self.ops, i["id"], "fixed", "evals/scenarios/nope.md", "Owner")
        case = next(p for p in (ROOT / "evals" / "scenarios").glob("01-*.md"))
        c = incidents.close(self.ops, i["id"], "skill checklist added", str(case.relative_to(ROOT)), "Owner")
        self.assertEqual(c["status"], "closed")


class TestPromotionAndSLO(Base):
    def _verified(self, agent, n, verdict="pass"):
        for _ in range(n):
            store.append(self.ops, "verify", step_agent=agent, verifier="chief-of-staff", verdict=verdict)

    def test_promotion_needs_verified_work_one_level_and_a_person(self):
        with self.assertRaises(SystemExit):
            metrics.promote(self.ops, "customer-support-agent", "A3", "Owner", "ok")  # not enough verified work
        self._verified("customer-support-agent", 10)
        with self.assertRaises(SystemExit):
            metrics.promote(self.ops, "customer-support-agent", "A4", "Owner", "ok")  # skips a level
        with self.assertRaises(SystemExit):
            metrics.promote(self.ops, "customer-support-agent", "A3", "customer-support-agent", "ok")
        a = metrics.promote(self.ops, "customer-support-agent", "A3", "Owner", "earned it")
        self.assertEqual(a["level"], "A3")

    def test_points_or_scores_never_raise_level_on_their_own(self):
        self._verified("bi-analyst", 50)
        self.assertEqual(store.registry(self.ops)["agents"]["bi-analyst"]["level"], "A3")

    def test_slo_breach_opens_one_incident(self):
        self._verified("bi-analyst", 3, "pass")
        self._verified("bi-analyst", 3, "fail")
        res = metrics.slo_check(self.ops)
        r = next(x for x in res if x["slo"] == "verified-pass-rate")
        self.assertTrue(r["breached"])
        metrics.slo_check(self.ops)  # second run the same day: no duplicate
        self.assertEqual(len([i for i in incidents.all_incidents(self.ops) if i["source"] == "slo"]), 1)
        self.assertEqual(metrics.department_status(self.ops)["business-intelligence"]["colour"], "red")


class TestCanaryShadow(Base):
    def _results(self, passes, cost):
        return {"meta": {"label": "x"}, "scenarios": [{"id": "02", "pass_": p, "cost_usd": cost} for p in passes]}

    def test_shadow_verdicts(self):
        base = self._results([True, True, False], 0.2)
        self.assertEqual(shadow.compare(base, self._results([True, True, True], 0.2))["verdict"], "candidate-better")
        self.assertEqual(shadow.compare(base, self._results([True, True, False], 0.1))["verdict"], "candidate-better")
        self.assertEqual(shadow.compare(base, self._results([True, True, False], 0.21))["verdict"],
                         "candidate-not-worse")
        self.assertEqual(shadow.compare(base, self._results([True, False, False], 0.1))["verdict"], "candidate-worse")

    def test_canary_needs_good_shadow_and_assigns_stably(self):
        bad = Path(self.tmp.name) / "bad.json"; bad.write_text(json.dumps({"verdict": "candidate-worse"}))
        good = Path(self.tmp.name) / "good.json"; good.write_text(json.dumps({"verdict": "candidate-not-worse"}))
        with self.assertRaises(SystemExit):
            canary.start(self.ops, "pricing", "pricing-v2", 10, bad, "Owner", "try it")
        canary.start(self.ops, "pricing", "pricing-v2", 20, good, "Owner", "try it")
        arms = [canary.arm(f"s{i}", 20, "salt") for i in range(1000)]
        self.assertTrue(150 < arms.count("candidate") < 250)
        self.assertEqual(canary.arm("s1", 20, "salt"), canary.arm("s1", 20, "salt"))
        ctx = [canary.session_context(self.ops, f"sess{i}") for i in range(40)]
        self.assertTrue(any("pricing-v2" in c for c in ctx))
        st = canary.status(self.ops)
        self.assertEqual(st["arms"]["current"]["sessions"] + st["arms"]["candidate"]["sessions"], 40)
        self.assertEqual(st["recommendation"], "collect more verified results")
        with self.assertRaises(SystemExit):
            canary.finish(self.ops, "promote", "", "")
        self.assertEqual(canary.finish(self.ops, "rollback", "Owner", "not now")["state"], "rolled-back")


class TestReportsHandoverGaps(Base):
    def test_status_page_escapes_and_has_no_sample_data(self):
        store.append(self.ops, "tool", agent="bi-analyst", tool="Read", target="<script>x</script>", ok=True)
        page = report.status_html(self.ops)
        self.assertNotIn("<script>x", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertIn("Nothing waiting.", page)
        self.assertIn("audit chain intact", page)

    def test_brief_and_audit_pack(self):
        store.append(self.ops, "tool", agent="bi-analyst", tool="Read", ok=True)
        b = report.brief(self.ops).read_text()
        self.assertIn("no work was verified", b)
        self.assertIn("Needs your decision", b)
        month = store.now_iso()[:7]
        pack = json.loads(report.audit_pack(self.ops, month).read_text())
        self.assertTrue(pack["chain_ok"])
        self.assertEqual(pack["last_hash"], store.events(self.ops)[-1]["hash"])

    def test_handover_pack(self):
        i = incidents.open_(self.ops, "finance-lead", "used stale margin rule", by="Owner")
        incidents.classify(self.ops, i["id"], 1, "instructions", by="Owner")
        text = handover.build(self.ops, "finance-lead").read_text()
        for section in ("## Job description", "## Roles covered", "## Open work", "## Mistakes and fixes",
                        "Do not reuse the old instructions"):
            self.assertIn(section, text)

    def test_gap_radar(self):
        evts = [{"type": "prompt", "prompt_id": "p1", "department": "finance"},
                {"type": "prompt", "prompt_id": "p2", "department": "finance"},
                {"type": "tool", "prompt_id": "p1", "tool": "Skill"}]
        self.assertEqual(gaps.radar(evts)["finance"], {"prompts": 2, "unrouted": 1, "unrouted_rate": 0.5})
        evts.append({"type": "tool", "prompt_id": "p2", "tool": "Agent"})  # handed to an agent = routed
        self.assertEqual(gaps.radar(evts)["finance"]["unrouted"], 0)
        self.assertEqual(gaps.classify("hello there")[0], None)

    def test_cli_end_to_end(self):
        self.assertEqual(self.cc("status").returncode, 0)
        r = self.cc("pause", "*", "--by", "Owner", "--reason", "drill")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("red", self.cc("status").stdout)
        self.assertNotEqual(self.cc("resume", "*", "--by", "Owner", "--quote", "").returncode, 0)
        self.assertEqual(self.cc("resume", "*", "--by", "Owner", "--quote", "drill over").returncode, 0)
        self.assertEqual(self.cc("audit", "verify").returncode, 0)
        self.assertTrue(Path(self.cc("status", "--html").stdout.strip()).is_file())


class TestReviewFixes(Base):
    """Regression tests for the code review of the command centre."""

    def test_cd_inside_a_session_does_not_turn_the_gate_off(self):
        project = self.company.parent.parent          # <tmp>/ holds companies/acme/ops
        expected = (project / "companies" / "acme" / "ops").resolve()
        sub = project / "src" / "deep"
        sub.mkdir(parents=True)
        old = dict(os.environ)
        try:
            for k in ("COMPANY_OS_OPS", "CLAUDE_PROJECT_DIR"):
                os.environ.pop(k, None)
            os.environ["COMPANY_OS_COMPANY"] = "acme"
            self.assertEqual(store.ops_dir(cwd=sub).resolve(), expected)       # walks up after a `cd`
            os.environ["CLAUDE_PROJECT_DIR"] = str(project)
            self.assertEqual(store.ops_dir(cwd="/").resolve(), expected)       # project dir wins over cwd
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_agents_cannot_touch_the_control_surface(self):
        cfg, reg = store.load_config(self.ops), store.registry(self.ops)
        bad = [("Write", {"file_path": str(self.ops / "registry.json")}),
               ("Edit", {"file_path": str(self.ops / "incidents" / "INC-0001.json")}),
               ("Bash", {"command": "python3 scripts/command_centre.py promote bi-analyst --to A4 --by x --quote y"}),
               ("Bash", {"command": "python3 scripts/run_ledger.py approve r gate-x --by Owner --quote yes"}),
               ("Bash", {"command": "echo {} > companies/acme/ops/canary.json"}),
               ("Bash", {"command": "python3 run_ledger.py verify r s --verifier chief-of-staff --verdict pass"}),
               ("Bash", {"command": "echo x >> ~/.company-os/anchors.log"})]
        for tool, ti in bad:
            self.assertFalse(policy.decide("bi-analyst", tool, reg, cfg, tool_input=ti, ops=self.ops)[0], (tool, ti))
        own = {"command": "python3 run_ledger.py verify r s --verifier bi-analyst --verdict pass"}
        self.assertTrue(policy.decide("bi-analyst", "Bash", reg, cfg, tool_input=own, ops=self.ops)[0])
        self.assertTrue(policy.decide("bi-analyst", "Bash", reg, cfg,
                                      tool_input={"command": "ls sales/ops/plan.md"}, ops=self.ops)[0])

    def test_subagent_named_main_gets_no_bypass_and_level_typo_fails_closed(self):
        self.assertEqual(store.short_agent("evil:main"), "agent:main")
        cfg, reg = store.load_config(self.ops), store.registry(self.ops)
        self.assertFalse(policy.decide("agent:main", "Write", reg, cfg)[0])
        cfg["tool_levels"]["Write"] = "a2"
        self.assertEqual(policy.tool_level("Write", cfg), "A4")

    def test_torn_log_line_still_denies_and_keeps_appending(self):
        store.append(self.ops, "tool", agent="a", tool="Read")
        with (self.ops / "events.jsonl").open("a") as f:
            f.write('{"seq": 2, "ts": "2026')  # crash mid-write
        metrics.set_pause(self.ops, "bi-analyst", True, "Owner", "drill")
        out = self.hook(hook_event_name="PreToolUse", session_id="s", agent_type="company-os:bi-analyst",
                        tool_name="Read", tool_input={})
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(store.events(self.ops)[-1]["type"], "gate")
        ok, problems = store.verify_chain(self.ops)
        self.assertFalse(ok)
        self.assertTrue(any("not a valid record" in x for x in problems))

    def test_quarantine_cannot_be_lifted_by_pause_resume_or_reclassify(self):
        i = incidents.open_(self.ops, "content-creator", "leaked a price list", by="Owner")
        incidents.classify(self.ops, i["id"], 3, "agent", by="Owner")
        with self.assertRaises(SystemExit):
            metrics.set_pause(self.ops, "content-creator", True, "Owner", "x")
        with self.assertRaises(SystemExit):
            metrics.set_pause(self.ops, "content-creator", False, "Owner", quote="go")
        j = incidents.open_(self.ops, "content-creator", "another", by="Owner")
        incidents.classify(self.ops, j["id"], 2, "agent", by="Owner")
        incidents.classify(self.ops, i["id"], 1, "agent", by="Owner")
        a = store.registry(self.ops)["agents"]["content-creator"]
        self.assertEqual((a["status"], a["level"]), ("quarantined", "A0"))

    def test_resume_restores_probation(self):
        i = incidents.open_(self.ops, "finance-lead", "x", by="Owner")
        incidents.classify(self.ops, i["id"], 2, "agent", by="Owner")
        metrics.set_pause(self.ops, "finance-lead", True, "Owner", "drill")
        metrics.set_pause(self.ops, "finance-lead", False, "Owner", quote="done")
        self.assertEqual(store.registry(self.ops)["agents"]["finance-lead"]["status"], "probation")
        with self.assertRaises(SystemExit):
            metrics.set_pause(self.ops, "no-such-agent", True, "Owner", "typo")

    def test_verifications_count_once_per_step(self):
        for _ in range(10):
            store.append(self.ops, "verify", run="r1", step="s1", step_agent="bi-analyst", verdict="pass")
        self.assertEqual(metrics.agent_stats(store.events(self.ops))["bi-analyst"]["verified_pass"], 1)
        store.append(self.ops, "verify", run="r1", step="s1", step_agent="bi-analyst", verdict="fail")
        self.assertEqual(metrics.agent_stats(store.events(self.ops))["bi-analyst"]["verified_pass"], 0)

    def test_secrets_not_logged_from_commands_or_urls(self):
        self.hook(hook_event_name="PostToolUse", session_id="s", agent_type="company-os:bi-analyst",
                  tool_name="Bash", tool_input={"command": "API_KEY=sk-abc123 sudo curl https://x"}, tool_response={})
        self.hook(hook_event_name="PostToolUse", session_id="s", agent_type="company-os:bi-analyst",
                  tool_name="WebFetch", tool_input={"url": "https://user:pw123@example.com/a"}, tool_response={})
        txt = (self.ops / "events.jsonl").read_text()
        for secret in ("sk-abc123", "pw123", "API_KEY"):
            self.assertNotIn(secret, txt)
        self.assertEqual([e["target"] for e in store.events(self.ops, types={"tool"})], ["curl", "example.com"])

    def test_incident_paths_and_eval_case_are_checked(self):
        for bad in ("../registry", "INC-1/../../x", ""):
            with self.assertRaises(SystemExit):
                incidents.load(self.ops, bad)
        i = incidents.open_(self.ops, "bi-analyst", "x", by="Owner", severity=3)
        self.assertEqual(store.registry(self.ops)["agents"]["bi-analyst"]["status"], "active")  # reported only
        incidents.classify(self.ops, i["id"], 1, "agent", by="Owner")
        with self.assertRaises(SystemExit):
            incidents.close(self.ops, i["id"], "fix", "/etc/hosts", "Owner")
        with self.assertRaises(SystemExit):
            incidents.close(self.ops, i["id"], "fix", "README.md", "Owner")  # exists, but not an eval case
        with self.assertRaises(SystemExit):
            report.audit_pack(self.ops, "../2026")

    def test_usage_keeps_final_counts_per_message(self):
        t = Path(self.tmp.name) / "t.jsonl"
        rows = [{"type": "assistant", "message": {"id": "m1", "model": "x", "usage": {"output_tokens": 5}}},
                {"type": "assistant", "message": {"id": "m1", "model": "x", "usage": {"output_tokens": 50}}},
                {"type": "assistant", "message": {"model": "x", "usage": {"output_tokens": 7}}},
                {"type": "assistant", "message": {"model": "x", "usage": {"output_tokens": 3}}}]
        t.write_text("\n".join(json.dumps(r) for r in rows))
        self.assertEqual(usage.transcript_usage(t)["x"]["output"], 60)

    def test_radar_and_stop_tolerate_missing_prompt_ids(self):
        evts = [{"type": "prompt", "department": "finance"}, {"type": "tool", "tool": "Skill"}]
        self.assertEqual(gaps.radar(evts), {})
        self.assertIsNone(self.hook(hook_event_name="Stop", session_id="s"))

    def test_canary_counts_verified_results_per_arm_since_start(self):
        good = Path(self.tmp.name) / "good.json"; good.write_text(json.dumps({"verdict": "candidate-better"}))
        store.append(self.ops, "canary_assign", session="old", skill="pricing", arm="current", ts="2000-01-01T00:00:00+00:00")
        canary.start(self.ops, "pricing", "pricing-v2", 50, good, "Owner", "go")
        sessions = [f"x{i}" for i in range(30)]
        for sid in sessions:
            canary.session_context(self.ops, sid)
            store.append(self.ops, "verify", run=sid, step="s", step_agent="bi-analyst", verdict="pass", session=sid)
        st = canary.status(self.ops)
        self.assertEqual(st["arms"]["current"]["sessions"] + st["arms"]["candidate"]["sessions"], 30)
        self.assertEqual(st["arms"]["current"]["verified"] + st["arms"]["candidate"]["verified"], 30)

    def test_anchor_catches_truncation_and_rewrite(self):
        anchors = Path(self.tmp.name) / "anchors.log"
        for _ in range(3):
            store.append(self.ops, "tool", agent="a", tool="Read")
        store.anchor(self.ops, anchors)
        self.assertEqual(store.check_anchors(self.ops, anchors), [])
        p = self.ops / "events.jsonl"
        p.write_text("\n".join(p.read_text().splitlines()[:2]) + "\n")  # drop the newest record
        self.assertTrue(store.verify_chain(self.ops)[0])                  # a plain chain cannot see this
        self.assertTrue(store.check_anchors(self.ops, anchors))           # the anchor can


if __name__ == "__main__":
    unittest.main()
