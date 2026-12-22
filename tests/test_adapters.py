"""Integration adapters against their mocks: API-shaped data -> analysis rows -> data check -> analysis."""
import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(rel):
    spec = importlib.util.spec_from_file_location(Path(rel).stem + "_" + rel.split("/")[1], ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


shop_adapter = load("integrations/ecommerce/adapter.py")
shop_mock = load("integrations/ecommerce/mock/mock_client.py")
ga_adapter = load("integrations/analytics/adapter.py")
ga_mock = load("integrations/analytics/mock/mock_client.py")
crm_adapter = load("integrations/crm/adapter.py")
crm_mock = load("integrations/crm/mock/mock_client.py")
data_check = load("skills/business-intelligence/data-intake/scripts/data_check.py")
sales_perf = load("skills/business-intelligence/sales-performance-analysis/scripts/sales_performance.py")


class TestEcommerceAdapter(unittest.TestCase):
    def setUp(self):
        self.rows, self.rep = shop_adapter.orders_to_sales_rows(shop_mock.MockShop().get_orders())

    def test_skips_test_and_cancelled_orders(self):
        self.assertEqual((self.rep["skipped_test"], self.rep["skipped_cancelled"]), (1, 1))
        self.assertEqual(len(self.rows), 5)

    def test_revenue_net_of_discounts_and_refunds(self):
        # 1001: A 2x12=24, B 18-3=15; 1002: A 3x12-12 refund=24 (qty 2), C fully refunded; 1005: B 36, engraving 5
        self.assertAlmostEqual(sum(r["revenue"] for r in self.rows), 104.0)
        a_1002 = [r for r in self.rows if r["date"] == "2026-10-31" and r["sku"] == "SKU-A"][0]
        self.assertEqual((a_1002["qty"], a_1002["revenue"]), (2, 24.0))
        self.assertFalse(any(r["sku"] == "SKU-C" for r in self.rows))

    def test_local_date_and_missing_sku(self):
        self.assertIn("2026-10-31", {r["date"] for r in self.rows})  # 23:30 +02:00 stays in October
        self.assertEqual(self.rep["missing_sku"], 1)
        self.assertTrue(any(r["sku"].startswith("NO-SKU:") for r in self.rows))

    def test_no_customer_fields(self):
        self.assertEqual(set(self.rows[0]), set(shop_adapter.FIELDS))

    def test_end_to_end_through_data_check_and_sales_analysis(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "sales.csv"
            shop_adapter.write_csv(self.rows, p)
            rep, _ = data_check.check(p, "sales", today=date(2026, 11, 30))
            self.assertEqual(rep["blocking"], [])
            res = sales_perf.analyse(sales_perf.load(p))
        self.assertAlmostEqual(res["total_revenue"], 104.0)
        self.assertEqual(res["by_month"], {"2026-10": 63.0, "2026-11": 41.0})
        self.assertAlmostEqual(res["by_channel"]["web"], 80.0)

    def test_date_filter_and_writes_refused(self):
        shop = shop_mock.MockShop()
        self.assertEqual([o["id"] for o in shop.get_orders("2026-11-01", "2026-11-30")["orders"]], [1003, 1004, 1005])
        with self.assertRaises(PermissionError):
            shop.update_product(1, price="1.00")


class TestAnalyticsAdapter(unittest.TestCase):
    def test_rows(self):
        rows, warnings = ga_adapter.report_to_rows(ga_mock.MockGA4().run_report("properties/0"))
        self.assertEqual(warnings, [])
        self.assertEqual(rows[0], {"date": "2026-10-03", "channel": "Organic Search", "sessions": 420,
                                   "conversions": 9.0, "revenue": 216.5})
        self.assertEqual(sum(r["sessions"] for r in rows), 1270)

    def test_warns_on_other_row_paging_and_sampling(self):
        rep = copy.deepcopy(ga_mock.MockGA4().run_report())
        rep["rows"][1]["dimensionValues"][1]["value"] = "(other)"
        rep["rowCount"] = 10
        rep["metadata"]["samplingMetadatas"] = [{"samplesReadCount": "1", "samplingSpaceSize": "10"}]
        _, warnings = ga_adapter.report_to_rows(rep)
        self.assertEqual(len(warnings), 3)

    def test_rejects_report_without_channel(self):
        rep = copy.deepcopy(ga_mock.MockGA4().run_report())
        rep["dimensionHeaders"] = [{"name": "date"}, {"name": "country"}]
        with self.assertRaises(ValueError):
            ga_adapter.report_to_rows(rep)


class TestCRMAdapter(unittest.TestCase):
    def setUp(self):
        self.crm = crm_mock.MockCRM()

    def test_summary(self):
        s = crm_adapter.summary(crm_adapter.deals_to_rows(self.crm.get_deals()), target=20000)
        self.assertEqual((s["open"], s["won"], s["lost"]), (3, 1, 1))
        self.assertEqual((s["open_amount"], s["won_amount"], s["win_rate_pct"]), (32000.0, 8000.0, 50.0))
        self.assertEqual((s["missing_amount"], s["coverage_x"]), (1, 1.6))

    def test_custom_stages_and_no_names(self):
        rows = crm_adapter.deals_to_rows(self.crm.get_deals(), {"won": ["closedwon", "contractsent"], "lost": []})
        self.assertEqual(sum(1 for r in rows if r["status"] == "won"), 2)
        self.assertNotIn("dealname", rows[0])
        self.assertEqual(set(rows[0]), set(crm_adapter.FIELDS))

    def test_writes_refused(self):
        with self.assertRaises(PermissionError):
            self.crm.update_deal("9001", amount="1")


if __name__ == "__main__":
    unittest.main()
