import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import generate_portfolio as generator


class PortfolioRulesTests(unittest.TestCase):
    def test_classification_excludes_equity_from_debt(self):
        self.assertEqual(generator.classify_scheme("Equity & Debt Fund - Growth"), "Equity Fund")
        self.assertEqual(generator.classify_scheme("Short Term Bond Fund"), "Debt Fund")
        self.assertEqual(generator.classify_scheme("Nifty 50 Index Fund"), "Index Fund")

    def test_amc_override(self):
        self.assertEqual(generator.AMC_OVERRIDES["HSBC"], "HSBC MF")
        self.assertEqual(generator.AMC_OVERRIDES["BARODA BNP PARIBAS"], "Baroda BNP Paribas MF")

    def test_html_fields_exclude_isin(self):
        self.assertNotIn("ISIN", generator.HTML_FIELDS)
        self.assertEqual(generator.HTML_FIELDS[4], "Classification")


if __name__ == "__main__":
    unittest.main()
