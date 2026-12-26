"""Check the period, reference forecast and units against the archived tables."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from geoscope import rows, weighted, gain


class Corrections(unittest.TestCase):
    def test_quarterly_exceptions_and_weighting(self):
        quarters = rows("kenya")
        self.assertEqual([r["quarter"] for r in quarters if r["full"] < r["median"]],
                         ["2024Q3", "2025Q1"])
        for year, vs_ridge, vs_median in [
            ("2024", -1.73, -22.01), ("2025", 37.17, -15.26), ("2026", 18.29, -12.73)
        ]:
            sample = [r for r in quarters if r["quarter"].startswith(year)]
            self.assertEqual(len(sample), 4)
            for key, expected in [("ridge", vs_ridge), ("median", vs_median)]:
                self.assertAlmostEqual(gain(weighted(sample, key), weighted(sample, "full")),
                                       expected, places=2)

    def test_relative_and_absolute_errors(self):
        r = rows("language", year=2026)[0]
        self.assertAlmostEqual(r["document"] - r["volume"], 0.00550, places=5)
        self.assertAlmostEqual(gain(r["volume"], r["document"]), -0.258, places=3)
        h = rows("geopolitical", year=2026, added="headline")[0]
        self.assertAlmostEqual(gain(h["baseline"], h["extended"]), 0.011, places=3)

    def test_timing(self):
        scores = rows("lags", market="USDKES")
        self.assertEqual({r["extra_weekdays"]: round(r["gain_pct"], 2) for r in scores},
                         {0: 1.81, 2: 1.65, 5: 1.78})
        base = rows("primary", market="USDKES", hypothesis="H2", block=5)[0]
        self.assertAlmostEqual(base["protocol"], 0.777, places=3)
        self.assertEqual(base["n"], 231)
