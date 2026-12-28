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

    def test_readme_matches_the_table(self):
        """Check the two shilling comparisons separately, with forecast counts as weights."""
        text = (ROOT / 'README.md').read_text(encoding='utf-8')
        q = [r for r in rows('kenya') if r['quarter'].startswith('2026')]
        hybrid = weighted(q, 'full')
        cut = gain(weighted(q, 'ridge'), hybrid)
        penalty = -gain(weighted(q, 'median'), hybrid)
        self.assertIn(f'**{cut:.2f}%** compared with ridge alone', text)
        self.assertIn(f"same {sum(r['n'] for r in q)} forecasts", text)
        self.assertIn(f'**{penalty:.2f}% more error** than the median', text)
        self.assertEqual(sum(r['median'] < r['full'] for r in q), 4)
        self.assertIn('all four quarters of 2026', text)
        self.assertIn('last 22 valid moves', text)
        for doc in ('brief', 'paper'):
            html = (ROOT / 'docs' / (doc + '.html')).read_text(encoding='utf-8')
            for number in (cut, penalty):
                self.assertIn(f'{number:.2f}%', html)

    def test_prices_and_news_in_prose(self):
        """Compare quoted returns, paired errors, sample sizes and timing claims to source rows."""
        from geoscope import summary
        t = (ROOT / 'README.md').read_text(encoding='utf-8')
        s = summary()
        n = rows('language', year=2026)[0]
        k = rows('destinations', market='NASI')[0]
        days = rows('coverage')
        self.assertEqual(sum(r['verified'] for r in days), 0)
        self.assertIn(f"{sum(r['readable'] for r in days)} full days", t)
        self.assertIn(f"**{n['n']} forecasts**", t)
        self.assertIn(f"**{n['volume']:.5f} to {n['document']:.5f}**", t)
        self.assertIn(f"{-s['document_gain_pct']:.3f}% more error", t)
        self.assertIn(f"raised MAE by {-k['gain_pct']:.2f}%", t)
        self.assertIn(f"{k['n']} matched forecasts through June", t)
        self.assertEqual(k['last'], '2026-06-30')
        for doc in (t, *(p.read_text(encoding='utf-8') for p in (ROOT/'docs').glob('*.html'))):
            for value in (s['before_March'], s['March']):
                self.assertIn(f'{value:.2f}%', doc)

    def test_ranks_in_prose(self):
        """Recompute ARCH rankings and the two other winners from annual scores."""
        from geoscope import rank
        t = (ROOT / 'README.md').read_text(encoding='utf-8')
        for year, suffix in [(2024,'rd'),(2025,'nd'),(2026,'st')]:
            models = [r['model'] for r in rank(year)]
            place = models.index('ARCH') + 1
            total = f' of {len(models)}' if year == 2024 else ''
            self.assertIn(f'**{place}{suffix}{total} in {year}**', t)
        self.assertIn(rank(2026,'RMSE')[0]['model']+' had the lowest root mean squared error', t)
        self.assertIn(rank(2026,'QLIKE')[0]['model']+' led on QLIKE', t)

    def test_fridays_and_caps(self):
        """Verify every Friday, the overlap, both averages and all capped table cells."""
        from datetime import date
        from statistics import mean
        series = rows('weekly', panel='Six', horizon=4)
        dates = [date.fromisoformat(r['end']) for r in series]
        self.assertEqual(len(dates), 26)
        self.assertTrue(all(d.weekday() == 4 for d in dates))
        self.assertTrue(all((b-a).days == 7 for a,b in zip(dates,dates[1:])))
        net = {r['end']: r['net'] for r in series}
        self.assertEqual(max(net,key=net.get), '2026-03-27')
        self.assertEqual(min(net,key=net.get), '2026-03-13')
        t = (ROOT/'README.md').read_text(encoding='utf-8')
        self.assertIn(f'all {len(series)} Fridays', t)
        self.assertIn('103 of their 104 weeks', t)
        a = mean(v for d,v in net.items() if d < '2026-03')
        b = mean(v for d,v in net.items() if d.startswith('2026-03'))
        self.assertIn(f'**{a:.2f} points** in January and February and **{b:.2f}** in March',t)
        for day in (6,13,27):
            value = net[f'2026-03-{day:02d}']
            self.assertIn(f'{value:.2f} on {day} March', t)
        paper = (ROOT/'docs/paper.html').read_text(encoding='utf-8')
        for html in (paper, (ROOT/'docs/brief.html').read_text(encoding='utf-8')):
            for value in (a,b,net['2026-03-27'],net['2026-03-13']):
                self.assertIn(f'{value:.2f}',html)
        self.assertIn('figures/weekly.png',paper)
        caps = rows('caps')
        self.assertEqual(len(caps),6)
        self.assertTrue(all(r['panel']=='Six' and r['status']=='ok' for r in caps))
        for r in caps:
            self.assertAlmostEqual(r['outward'] - r['inward'],r['net'],places=7)
        for end in ('2026-02-27','2026-03-27','2026-06-26'):
            pair = {r['quantile']:r['net'] for r in caps if r['end']==end}
            values = [f'{v:.2f}'.replace('-', '−') for v in (net[end],pair[.95],pair[.99])]
            self.assertIn(''.join(f'<td>{v}</td>' for v in values),paper)
            if end.endswith('03-27'):
                self.assertIn(f'fell to **{values[1]}**',t)
            if end.endswith('06-26'):
                self.assertIn(f'**{values[0]} to {values[1]}**',t)

    def test_research_sources(self):
        """Keep one implementation per helper and document every research function."""
        import ast
        base = ROOT / 'research'
        for name in ('offline.py','sample.py','cues.py'):
            self.assertEqual(list(base.rglob(name)), [base/'shared'/name])
        seen = {}
        for file in base.rglob('*.py'):
            code = file.read_text(encoding='utf-8')
            self.assertNotIn(code, seen, f'{file} repeats {seen.get(code)}')
            seen[code] = file
            for item in ast.walk(ast.parse(code)):
                if isinstance(item,(ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)):
                    self.assertTrue(ast.get_docstring(item),f'{file} {item.name}')
