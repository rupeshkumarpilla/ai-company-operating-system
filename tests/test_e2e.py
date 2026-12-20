"""End-to-end scenario tests (stdlib unittest, synthetic data, mock integrations only).

What these prove: objectives route to the right workflow; plans reference only existing agents and
skills; dependencies and approval gates are correct; the bundled analysis scripts produce correct
numbers on synthetic data; the ERPNext mock is read-only; company context renders.
What they do NOT prove: the quality of LLM research, drafting or judgement inside Claude Code.
"""
import csv
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"
sys.path.insert(0, str(ROOT / "scripts"))
import orchestrate  # noqa: E402
import company_config  # noqa: E402

HONEISH = ROOT / "companies/honeish-example/company.json"


def load(rel):
    spec = importlib.util.spec_from_file_location(Path(rel).stem, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sales_perf = load("skills/business-intelligence/sales-performance-analysis/scripts/sales_performance.py")
profit = load("skills/finance/product-profitability-analysis/scripts/profitability.py")
inventory = load("skills/operations/inventory-risk-analysis/scripts/inventory_risk.py")
supplier = load("skills/operations/supplier-comparison/scripts/supplier_score.py")
mock_erp = load("integrations/erpnext/mock/mock_client.py")


def read_csv(name):
    with open(FIX / name, newline="") as f:
        return list(csv.DictReader(f))


class PlanMixin:
    def plan(self, objective, expect):
        p = orchestrate.build_plan(objective, company=str(HONEISH))
        self.assertEqual(p["workflow"], expect, f"'{objective}' routed to {p['workflow']}")
        self.assertTrue(p["valid"], p)
        self.assertEqual(p["company"], "HONEISH")
        return p

    def wave_of(self, p, step):
        return next(i for i, w in enumerate(p["waves"]) if step in w)

    def assertGatedLast(self, p, step, before):
        self.assertTrue(p["steps"][step]["requires_approval"])
        for b in before:
            self.assertLess(self.wave_of(p, b), self.wave_of(p, step))


class Scenarios(PlanMixin, unittest.TestCase):
    def test_01_research_startup_idea(self):
        p = self.plan("Validate this startup idea: subscription honey boxes", "startup-idea-validation")
        self.assertEqual(set(p["waves"][0]), {"market", "competition"})
        self.assertGatedLast(p, "run-experiments", ["experiments"])

    def test_02_business_plan(self):
        p = self.plan("Write a business plan for investors", "business-plan-generation")
        for dep in ("model", "gtm", "sales", "ops"):
            self.assertLess(self.wave_of(p, dep), self.wave_of(p, "financials"))
        self.assertEqual(p["waves"][-1], ["assemble"])

    def test_03_design_and_build_website(self):
        p = self.plan("Build a website landing page for the brand", "website-creation")
        self.assertGatedLast(p, "deploy", ["build", "qa"])
        self.assertEqual(p["steps"]["qa"]["agent"], "qa-security-reviewer")

    def test_04_marketing_strategy(self):
        p = self.plan("Create a marketing campaign plan for spring", "marketing-campaign-planning")
        self.assertGatedLast(p, "launch", ["assets", "measurement", "budget-check"])
        with tempfile.TemporaryDirectory() as d:
            files = company_config.render(json.loads(HONEISH.read_text()), Path(d))
            text = files[0].read_text()
            self.assertIn("HONEISH", text)
            self.assertIn("assumption", text)
            self.assertTrue((Path(d) / "product-marketing.md").exists())

    def test_05_identify_b2b_leads(self):
        p = self.plan("Find b2b prospects for lead generation", "lead-generation")
        self.assertGatedLast(p, "send", ["outreach", "compliance-review"])
        externals = [s for s, v in p["steps"].items() if v["action"] == "external_action"]
        self.assertEqual(externals, ["send"])

    def test_06_analyse_sales_performance(self):
        self.plan("How are sales? sales performance", "sales-performance-analysis")
        rows = sales_perf.load(FIX / "sales.csv")
        res = sales_perf.analyse(rows)
        raw_total = round(sum(float(r["revenue"]) for r in read_csv("sales.csv")), 2)
        self.assertAlmostEqual(res["total_revenue"], raw_total, places=2)
        self.assertEqual(list(res["by_month"]), ["2026-08", "2026-09", "2026-10"])
        m = res["by_month"]
        self.assertAlmostEqual(res["latest_month_mom_growth_pct"], round((m["2026-10"] / m["2026-09"] - 1) * 100, 1))
        self.assertAlmostEqual(sum(res["by_channel"].values()), raw_total, places=1)

    def test_07_analyse_product_profitability(self):
        self.plan("Which products make money", "product-profitability-analysis")
        res = profit.analyse(read_csv("sales.csv"), read_csv("costs.csv"), floor_pct=35)
        by = {r["sku"]: r for r in res["skus"]}
        self.assertEqual(res["missing_cost_skus"], ["SKU-E"])
        self.assertTrue(by["SKU-C"]["below_floor"])
        self.assertFalse(by["SKU-B"]["below_floor"])
        exp = by["SKU-A"]["revenue"] - by["SKU-A"]["qty"] * (6.0 + 1.0 + 0.4)
        self.assertAlmostEqual(by["SKU-A"]["contribution"], round(exp, 2), places=2)

    def test_08_management_report(self):
        p = self.plan("Prepare the monthly review management report", "monthly-business-review")
        self.assertEqual(set(p["waves"][0]), {"sales", "finance", "marketing", "ops", "customers"})
        self.assertEqual(p["waves"][-1], ["exec-review"])
        kpis = {"revenue": sales_perf.analyse(sales_perf.load(FIX / "sales.csv"))["total_revenue"],
                "margin_pct": profit.analyse(read_csv("sales.csv"), read_csv("costs.csv"))["blended_margin_pct"],
                "skus_at_risk": len(inventory.analyse(read_csv("stock.csv"), today=date(2026, 12, 1))["at_risk"])}
        self.assertGreater(kpis["revenue"], 0)
        self.assertTrue(0 < kpis["margin_pct"] < 100)
        self.assertEqual(kpis["skus_at_risk"], 4)

    def test_09_inventory_risks_via_mock_erpnext(self):
        self.plan("Check inventory risks: what will run out", "inventory-monitoring")
        client = mock_erp.MockERPNext()
        bins = client.get_list("Bin")["data"]
        items = [{"sku": b["item_code"], "on_hand": b["actual_qty"], "on_order": b["ordered_qty"],
                  "lead_time_days": b["lead_time_days"], "avg_daily_demand": b["avg_daily_demand"],
                  "unit_cost": b["valuation_rate"], "expiry_date": b.get("expiry_date", "")} for b in bins]
        res = {r["sku"]: r for r in inventory.analyse(items, today=date(2026, 12, 1))["items"]}
        self.assertEqual(res["SKU-A"]["risks"], ["stockout"])
        self.assertEqual(res["SKU-A"]["suggested_reorder_qty"], 6 * (14 + 7) - 40)
        self.assertIn("expiry", res["SKU-C"]["risks"])
        self.assertEqual(res["SKU-B"]["risks"], ["overstock"])
        self.assertEqual(res["SKU-E"]["risks"], ["no_demand"])
        self.assertEqual(res["SKU-D"]["risks"], [])
        with self.assertRaises(PermissionError):
            client.insert("Purchase Order", {})

    def test_10_multi_department_growth(self):
        p = self.plan("Increase company sales", "company-growth-program")
        agents = {v["agent"] for v in p["steps"].values()}
        self.assertGreaterEqual(len(agents), 7)
        self.assertGreaterEqual(len(p["waves"][0]), 3, "independent research should run in parallel")
        for dep in ("finance", "ops"):
            self.assertLess(self.wave_of(p, dep), self.wave_of(p, "synthesis"))
        self.assertIn("integrations_available", p)


class DeepMethods(unittest.TestCase):
    """Phase 2: deeper analytical methods, checked against hand-computed values."""

    def test_pvm_bridge_reconciles(self):
        res = sales_perf.analyse(sales_perf.load(FIX / "sales.csv"))
        b = res["pvm_bridge_last_two_months"]
        parts = b["price"] + b["volume"] + b["mix"] + b["new_skus"] + b["lost_skus"]
        self.assertAlmostEqual(parts, b["total_change"], places=1)
        m = res["by_month"]
        self.assertAlmostEqual(b["total_change"], m["2026-10"] - m["2026-09"], places=1)

    def test_customer_split_and_hhi(self):
        res = sales_perf.analyse(sales_perf.load(FIX / "sales.csv"))
        latest = res["by_month"]["2026-10"]
        split = res["latest_month_new_customer_revenue"] + res["latest_month_returning_customer_revenue"]
        self.assertAlmostEqual(split, latest, places=1)
        self.assertTrue(0 < res["customer_hhi"] <= 10000)

    def test_price_change_breakeven_formula(self):
        self.assertAlmostEqual(profit.breakeven_volume_change(0.40, -0.10), 33.3)
        self.assertAlmostEqual(profit.breakeven_volume_change(0.40, 0.10), -20.0)
        self.assertIsNone(profit.breakeven_volume_change(0.05, -0.10))

    def test_portfolio_classes_and_pareto(self):
        res = profit.analyse(read_csv("sales.csv"), read_csv("costs.csv"), floor_pct=35)
        cls = {r["sku"]: r["class"] for r in res["skus"]}
        self.assertEqual(cls["SKU-B"], "star")
        self.assertEqual(cls["SKU-C"], "review")
        self.assertEqual(res["pareto_80pct_contribution_skus"], ["SKU-B", "SKU-D"])

    def test_statistical_safety_stock_abc_eoq(self):
        item = {"sku": "X", "on_hand": 100, "on_order": 0, "lead_time_days": 16, "avg_daily_demand": 10,
                "unit_cost": 2.0, "demand_std": 5, "order_cost": 50, "holding_rate": 0.25}
        r = inventory.analyse([item], service_level=0.95, today=date(2026, 12, 1))["items"][0]
        self.assertAlmostEqual(r["safety_stock"], round(1.6449 * 5 * 4, 1), places=0)  # z·σ·√LT = 32.9
        self.assertAlmostEqual(r["reorder_point"], 160 + 32.9, places=0)
        self.assertEqual(r["risks"], ["stockout"])
        self.assertEqual(r["eoq"], round((2 * 3650 * 50 / (2.0 * 0.25)) ** 0.5))  # 854
        abc_map = {x["sku"]: x["abc"] for x in inventory.analyse(read_csv("stock.csv"), today=date(2026, 12, 1))["items"]}
        self.assertEqual(abc_map["SKU-D"], "A")
        self.assertEqual(abc_map["SKU-E"], "C")

    def test_supplier_landed_cost_and_sensitivity(self):
        rows = read_csv("suppliers.csv")
        rows[1]["freight_per_unit"], rows[1]["duty_pct"] = "1.0", "0.10"
        ranked = {r["supplier"]: r for r in supplier.score(rows)}
        self.assertAlmostEqual(ranked["Supplier Beta (synthetic)"]["landed_cost"], 5.2 * 1.1 + 1.0)
        sens = supplier.sensitivity(read_csv("suppliers.csv"))
        self.assertFalse(sens["robust"])  # Alpha vs Gamma is a near tie in the fixture


class Units(unittest.TestCase):
    def test_supplier_ranking_and_weights(self):
        res = supplier.score(read_csv("suppliers.csv"))
        self.assertEqual(res[-1]["supplier"], "Supplier Beta (synthetic)")
        with self.assertRaises(SystemExit):
            supplier.score(read_csv("suppliers.csv"), {"unit_price": 0.5})

    def test_unknown_objective_does_not_crash(self):
        p = orchestrate.build_plan("zzzz qqqq")
        self.assertIsNone(p["workflow"])

    def test_company_config_rejects_unsafe(self):
        cfg = json.loads(HONEISH.read_text())
        cfg["data_classification"] = "real-private"
        cfg["approvals"]["always_require_approval_for"] = ["send"]
        errs = company_config.validate(cfg)
        self.assertTrue(any("real-private" in e for e in errs))
        self.assertTrue(any("approvals must include" in e for e in errs))
        self.assertEqual(company_config.validate(json.loads(HONEISH.read_text())), [])

    def test_installer_into_temp_dir(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, "-I", str(ROOT / "scripts/install.py"), "--target", d,
                                "--departments", "finance", "--mode", "copy"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((Path(d) / "skills/product-profitability-analysis/SKILL.md").exists())
            self.assertTrue((Path(d) / "skills/company-orchestrator/SKILL.md").exists())  # executive always
            self.assertTrue((Path(d) / "agents/finance-lead.md").exists())
            self.assertFalse((Path(d) / "skills/seo-audit").exists())
            r2 = subprocess.run([sys.executable, "-I", str(ROOT / "scripts/install.py"), "--target", d,
                                 "--departments", "finance", "--mode", "copy"], capture_output=True, text=True)
            self.assertIn("skipped-exists", r2.stdout)

    def test_eval_project_has_data_but_no_answer_keys(self):
        with tempfile.TemporaryDirectory() as d:
            t = Path(d) / "eval"
            r = subprocess.run([sys.executable, "-I", str(ROOT / "scripts/setup_eval.py"), "--target", str(t)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            for need in ["tests/fixtures/sales.csv", "integrations/erpnext/mock/bins.json",
                         "workflows/sales-growth/company-growth-program.workflow.json", "catalog/routing.json",
                         "scripts/orchestrate.py", "companies/honeish-example/company.json",
                         ".claude/skills/company-orchestrator/SKILL.md", ".claude/agents/operations-manager.md"]:
                self.assertTrue((t / need).exists(), need)
            for leak in ["evals", "examples", "tests/test_e2e.py", "CLAUDE.md", "GITHUB_BUILD_REPORT.md", ".git"]:
                self.assertFalse((t / leak).exists(), leak)
            self.assertFalse((t / ".claude/skills/company-orchestrator").is_symlink())  # copy, not symlink
            p = subprocess.run([sys.executable, "-I", str(t / "scripts/orchestrate.py"), "plan",
                                "Increase company sales by 20 % in six months"], capture_output=True, text=True)
            self.assertIn("company-growth-program", p.stdout)
            self.assertIn("valid=True", p.stdout)

    def test_secret_scanner_detects_tokens(self):
        import validate
        fake = {"github-token": "ghp_" + "a1B2" * 9, "aws-access-key": "AKIA" + "ABCDEFGHIJKLMNOP",
                "private-key": "-----BEGIN " + "RSA PRIVATE KEY-----"}
        pats = dict(validate.SECRET_PATTERNS)
        for label, value in fake.items():
            self.assertTrue(pats[label].search(f"x = {value}"), label)
        self.assertFalse(pats["generic-assignment"].search("api_key = os.environ['API_KEY']"))

    def test_validator_rejects_ungated_external_action(self):
        import validate
        wf = json.loads((ROOT / "workflows/sales-growth/lead-generation.workflow.json").read_text())
        wf["approval_gates"] = []
        with tempfile.TemporaryDirectory() as d:
            sub = Path(d) / "workflows" / "sales-growth"
            sub.mkdir(parents=True)
            (sub / "lead-generation.workflow.json").write_text(json.dumps(wf))
            old_root, validate.ROOT, validate.ERRORS[:] = validate.ROOT, Path(d), []
            try:
                validate.check_workflows(orchestrate.skill_names(), orchestrate.agent_names())
            finally:
                validate.ROOT = old_root
            self.assertTrue(any("without human approval gate" in e for e in validate.ERRORS), validate.ERRORS)
            validate.ERRORS[:] = []

    def test_repository_validation_passes(self):
        r = subprocess.run([sys.executable, "-I", str(ROOT / "tests/validate.py")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout[-3000:])



class RuntimeGuide(unittest.TestCase):
    """Eval run 1 fixes: routing guide installed with the skills."""

    def run_install(self, d, *extra):
        return subprocess.run([sys.executable, "-I", str(ROOT / "scripts/install.py"), "--target", d,
                               "--departments", "operations", "--mode", "copy", *extra], capture_output=True, text=True)

    def test_installer_adds_guide_and_keeps_existing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.run_install(d).returncode, 0)
            guide = Path(d) / "CLAUDE.md"
            self.assertIn("Route every business question", guide.read_text())
            self.assertTrue((Path(d) / "skills/quality-incident-response/SKILL.md").exists())
            guide.write_text("my own instructions")
            self.run_install(d)
            self.assertEqual(guide.read_text(), "my own instructions")  # never overwritten without --force

    def test_installer_can_skip_guide(self):
        with tempfile.TemporaryDirectory() as d:
            self.run_install(d, "--no-runtime-guide")
            self.assertFalse((Path(d) / "CLAUDE.md").exists())

    def test_guide_routes_failed_eval_topics(self):
        text = (ROOT / "runtime/CLAUDE.md").read_text()
        for skill in ("sales-performance-analysis", "quality-incident-response", "startup-idea-validation",
                      "company-orchestrator", "wholesale-b2b-sales"):
            self.assertIn(f"`{skill}`", text)
        self.assertIn("tests/fixtures/", text)  # data-discovery rule

    def test_skill_fixes_present(self):
        read = lambda p: (ROOT / p).read_text()
        self.assertNotIn("blocks the work", read("skills/startup/startup-idea-validation/SKILL.md"))
        self.assertIn("category- and country-dependent", read("skills/sales/wholesale-b2b-sales/SKILL.md"))
        orch = read("skills/executive/company-orchestrator/SKILL.md")
        self.assertIn("Never call a\n   baseline \"missing\"", orch)
        self.assertLess(orch.index("Baseline research"), orch.index("**Frame**"))
        self.assertIn("barely moved", read("skills/business-intelligence/sales-performance-analysis/SKILL.md"))
        qir = read("skills/operations/quality-incident-response/SKILL.md")
        for must in ("is / is-not", "**supplier**", "NCR", "qualified human"):
            self.assertIn(must, qir)

if __name__ == "__main__":
    unittest.main()
