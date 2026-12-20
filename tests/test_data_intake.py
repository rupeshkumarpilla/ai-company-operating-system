"""data-intake: mapping messy exports, parsing, blocking problems, privacy flags, clean output."""
import csv
import importlib.util
import tempfile
import unittest
import datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("data_check", ROOT / "skills/business-intelligence/data-intake/scripts/data_check.py")
dc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dc)
TODAY = dt.date(2026, 12, 18)


def write(text):
    f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8")
    f.write(text)
    f.close()
    return Path(f.name)


class TestDataCheck(unittest.TestCase):
    def test_fixture_is_usable_and_stamped(self):
        rep, rows = dc.check(ROOT / "tests/fixtures/sales.csv", "sales", today=TODAY)
        self.assertEqual(rep["blocking"], [])
        self.assertEqual(rep["info"]["revenue_total"], 30361.44)
        self.assertIn("2026-08-01–2026-10-26", rep["info"]["stamp"])
        self.assertTrue(any("53 days old" in w for w in rep["warnings"]))

    def test_shopify_style_export_with_european_numbers(self):
        p = write("Created at;Lineitem sku;Lineitem quantity;Total;Email\n"
                  "05.12.2026;SKU-A;2;1.234,50;a@x.com\n05.12.2026;SKU-A;2;1.234,50;a@x.com\n"
                  "06.12.2026;SKU-B;-1;-12,00;b@x.com\n")
        out = Path(tempfile.mkdtemp()) / "clean.csv"
        rep, rows = dc.check(p, "sales", today=TODAY, write_clean=out)
        self.assertEqual(rep["blocking"], [])
        self.assertEqual(rep["info"]["mapping"]["sku"], "Lineitem sku")
        self.assertTrue(any("personal-data" in w for w in rep["warnings"]))
        self.assertTrue(any("duplicate" in w for w in rep["warnings"]))
        self.assertTrue(any("return" in w for w in rep["warnings"]))
        clean = list(csv.DictReader(out.open()))
        self.assertEqual(len(clean), 2)
        self.assertEqual(clean[0]["revenue"], "1234.5")
        self.assertEqual(clean[0]["date"], "2026-12-05")
        self.assertNotIn("Email", clean[0])

    def test_missing_columns_and_mixed_currency_block(self):
        rep, _ = dc.check(write("when,what\n2026-12-01,x\n"), "sales", today=TODAY)
        self.assertTrue(rep["blocking"])
        rep, _ = dc.check(write("date,sku,qty,revenue,currency\n2026-12-01,A,1,10,EUR\n2026-12-01,B,1,10,GBP\n"),
                          "sales", today=TODAY)
        self.assertTrue(any("mixed currencies" in b for b in rep["blocking"]))

    def test_map_override_and_unparseable_values(self):
        p = write("day,code,n,amt\n2026-12-01,A,1,x\n2026-12-02,A,1,5\n")
        rep, _ = dc.check(p, "sales", {"date": "day", "sku": "code", "qty": "n", "revenue": "amt"}, today=TODAY)
        self.assertTrue(any("revenue" in b and "could not be parsed" in b for b in rep["blocking"]))

    def test_number_parsing(self):
        for raw, val in (("1,234.56", 1234.56), ("1.234,56", 1234.56), ("€12,50", 12.5), ("(5)", -5.0), ("", None)):
            self.assertEqual(dc.parse_number(raw), val, raw)


if __name__ == "__main__":
    unittest.main()
