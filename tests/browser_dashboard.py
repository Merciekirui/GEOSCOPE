"""Optional Playwright regression tests. Keep the default unit suite dependency-free."""
import os
from pathlib import Path
import unittest

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class Filters(unittest.TestCase):
    def test_filters(self):
        with sync_playwright() as play:
            browser = play.chromium.launch(executable_path=os.getenv("CHROME") or None)
            for width in (390, 1366):
                with self.subTest(width=width):
                    page = browser.new_page(viewport={"width": width, "height": 900})
                    errors = []
                    page.on("pageerror", lambda exc: errors.append(str(exc)))
                    page.goto((ROOT / "dashboard/index.html").as_uri())
                    panel = page.locator("#insight")
                    for i in range(6):
                        page.locator(f'button[data-i="{i}"]').click()
                        self.assertTrue(page.locator("#viz").inner_text().strip())
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                    # Reference inputs come from the CSV rather than the rendered chart.
                    page.locator('button[data-i="3"]').click()
                    for horizon in ('4', '1', '8', '4'):
                        page.locator('select[data-name=Weeks]').select_option(horizon)
                        dots = page.locator('#weekly circle')
                        self.assertEqual(dots.count(), 26)
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                        self.assertEqual(page.locator('#caps').is_visible(), horizon == '4')
                    dots.nth(10).focus()
                    self.assertIn('13 Mar 2026 · 4.70', page.locator('#reading').inner_text())
                    self.assertIn('9.24 points', page.locator('#weekly').inner_text())
                    self.assertIn('12.30', page.locator('#weekly').inner_text())
                    self.assertIn('−0.06', page.locator('#caps').inner_text())
                    self.assertIn('19.83', page.locator('#caps').inner_text())
                    self.assertEqual(page.locator('#talk,#mode').count(), 0)
                    page.locator('button[data-i="5"]').click()
                    self.assertFalse(page.locator('#weekly').is_visible())
                    import csv
                    with (ROOT / "data/kenya.csv").open(encoding="utf-8") as stream:
                        quarters = list(csv.DictReader(stream))
                    for year in ("2024", "2025", "2026"):
                        page.get_by_label("Year").select_option(year)
                        subset = [r for r in quarters if r["quarter"].startswith(year)]
                        for name, key in [("Median", "median"), ("Ridge", "ridge"), ("Own history", "own")]:
                            page.get_by_label("Compare with").select_option(name)
                            def total(field):
                                return sum(int(r["n"]) * float(r[field]) for r in subset)
                            pct = 100 * (1 - total("full") / total(key))
                            wins = sum(float(r["full"]) < float(r[key]) for r in subset)
                            text = panel.inner_text().replace("−", "-")
                            self.assertIn(f"{pct:+.2f}%", text)
                            self.assertIn(f"In {year},", text)
                            self.assertIn(f"in {wins} of 4 quarters", text)
                    page.locator('button[data-i="4"]').click()
                    for delay, value in [("0", "1.81"), ("2", "1.65"), ("5", "1.78"), ("0", "1.81")]:
                        page.get_by_label("Extra weekdays").select_option(delay)
                        text = panel.inner_text()
                        self.assertIn(f"+{value}%", text)
                        self.assertEqual("0.777" in text, delay == "0")
                        self.assertEqual("Descriptive estimate only" in text, delay != "0")
                    self.assertFalse(errors)
                    page.close()
            browser.close()


if __name__ == "__main__":
    unittest.main()
