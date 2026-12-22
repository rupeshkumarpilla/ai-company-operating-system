"""company_config: real-private profiles outside the repo validate and render, and nothing they say is dropped."""
import copy
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import company_config  # noqa: E402

EXAMPLE = json.loads((ROOT / "companies" / "honeish-example" / "company.json").read_text())


def synthetic_private():
    """A made-up real-private profile (invented values) with the kinds of fields a real company adds."""
    cfg = copy.deepcopy(EXAMPLE)
    cfg["data_classification"] = "real-private"
    cfg["company"]["legal_name"] = "Example Foods Ltd (to confirm)"
    cfg["brand"]["values"] = ["Plain honesty"]
    cfg["brand"]["never"] = ["no purity or health claims", "no logo on test packs"]
    cfg["offering"]["flavours"] = ["Plain", "Ginger (proposal)"]
    cfg["offering"]["discontinued"] = ["Old 500 g jar"]
    cfg["offering"]["products"] = [{"name": "Card pack", "description": "Single-serve cards",
                                    "notes": ["66 x 75 mm card", "15 per box"]}]
    cfg["constraints"]["assumption"] = True
    cfg["constraints"]["min_gross_margin_pct"] = 30
    return cfg


class TestOutsideRepo(unittest.TestCase):
    def test_is_in_repo(self):
        self.assertTrue(company_config.is_in_repo(ROOT / "companies" / "x" / "company.json"))
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(company_config.is_in_repo(Path(d) / "company.json"))

    def test_real_private_valid_outside_repo_and_refused_inside(self):
        cfg = synthetic_private()
        self.assertEqual(company_config.validate(cfg, in_repo=False), [])
        self.assertTrue(any("must not be stored" in e for e in company_config.validate(cfg, in_repo=True)))

    def test_cli_validate_and_render_outside_repo(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "company.json"
            p.write_text(json.dumps(synthetic_private()))
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(company_config.main(["validate", str(p)]), 0)
                self.assertEqual(company_config.main(["render", str(p), "--out", str(Path(d) / "ctx")]), 0)
            self.assertIn("valid", out.getvalue())
            self.assertTrue((Path(d) / "ctx" / "company-brief.md").is_file())


class TestRenderKeepsEverything(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        files = company_config.render(synthetic_private(), Path(self.tmp.name))
        self.pm, self.brief = (f.read_text() for f in files)

    def tearDown(self):
        self.tmp.cleanup()

    def test_product_notes(self):
        self.assertIn("66 x 75 mm card", self.pm)
        self.assertIn("15 per box", self.pm)

    def test_brand_rules_and_offering_extras(self):
        for text in ("Plain honesty", "no purity or health claims", "no logo on test packs", "Ginger (proposal)",
                     "Old 500 g jar", "Example Foods Ltd (to confirm)"):
            self.assertIn(text, self.pm)

    def test_assumption_label_on_margin(self):
        self.assertIn("Minimum gross margin: 30 % (assumption)", self.brief)

    def test_no_comments_or_empty_sections(self):
        for text in (self.pm, self.brief):
            self.assertNotIn("_comment", text)
            self.assertNotRegex(text, r"###[^\n]*\n\s*\n")  # a heading followed by nothing

    def test_nothing_dropped_generically(self):
        cfg = synthetic_private()
        cfg["brand"]["tone_rules"] = {"swearing": "never", "emoji": "rarely"}
        cfg["shipping"] = {"carrier": "Example Post", "free_over": 40}
        pm, brief = (f.read_text() for f in company_config.render(cfg, Path(self.tmp.name)))
        self.assertIn("swearing: never", pm)
        self.assertIn("carrier: Example Post", brief)


if __name__ == "__main__":
    unittest.main()
