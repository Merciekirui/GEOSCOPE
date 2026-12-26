import unittest,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import geoscope as g

class Public(unittest.TestCase):
    def test_integrity(self):
        for line in (g.ROOT/'data/checksums.txt').read_text().splitlines():
            sha,name=line.split('  ')
            self.assertEqual(hashlib.sha256((g.ROOT/'data'/name).read_bytes()).hexdigest(),sha)
    def test_models(self):
        for year,n in [(2024,248),(2025,247),(2026,243)]:
            x=g.rank(year)
            self.assertEqual(len({r['model'] for r in x}),23)
            self.assertEqual({r['n'] for r in x},{n})
        self.assertEqual(g.rank()[0]['model'],'ARCH')
        self.assertEqual(g.rank(metric='RMSE')[0]['model'],'GARCH')
    def test_network(self):
        for day in ['2026-02-27','2026-03-27','2026-06-26']:
            for h in (1,4,8):
                links=g.rows('links',end=day,horizon=h)
                for node in {r['receiver'] for r in links}:
                    self.assertAlmostEqual(sum(r['share'] for r in links if r['receiver']==node),100)
                r=g.rows('weekly',end=day,horizon=h,panel='Six')[0]
                self.assertAlmostEqual(g.flow(day,h),r['net'])
                self.assertAlmostEqual(r['outward']-r['inward'],r['net'])
    def test_family(self):
        for block in (5,10):
            r=g.rows('primary',block=block)
            self.assertEqual((len(r),sum(x['enough'] for x in r)),(11,10))
            adj=g.holm([x['p'] if x['enough'] else 1 for x in r])
            for x,p in zip(r,adj):
                if x['enough']: self.assertAlmostEqual(p,x['joint'])
                else: self.assertEqual((x['market'],x['low'],x['p']),('NASI',13,None))
    def test_language(self):
        y=g.summary()
        self.assertAlmostEqual(y['document_gain_pct'],-.257944,5)
        self.assertAlmostEqual(y['headline_gain_pct'],.058458,5)
        self.assertEqual(sum(x['readable'] for x in g.rows('coverage')),55)
        self.assertEqual(sum(x['verified'] for x in g.rows('coverage')),0)
    def test_matched(self):
        for m in g.rows('destinations'):
            self.assertAlmostEqual(g.gain(m['baseline'],m['extended']),m['gain_pct'])
            self.assertEqual(m['n'],g.rows('primary',market=m['market'],hypothesis='H2',block=5)[0]['n'])
        self.assertAlmostEqual(g.summary()['shilling_hybrid_gain_vs_median_pct'],-12.73133,4)
    def test_months(self):
        annual={r['model']:r['MAE'] for r in g.rank()}
        self.assertAlmostEqual(sum(x['total_gain'] for x in g.rows('months'))/243,annual['Median22']-annual['XGBoost'])
        self.assertEqual(sum(r['size'] for r in g.rows('brent')),243)
    def test_reject(self):
        with self.assertRaises(ValueError): g.flow('2026-10-30',4)
        with self.assertRaises(ValueError): g.gain(0,.5)
