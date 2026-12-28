"""Synthetic dates only. These checks test the design, not the financial hypotheses."""
import numpy as np
import pandas as pd
import unittest
from compare import TARGETS, forecast, summarise, validate, interval

def fixture():
    """Generate a reproducible synthetic market panel for the timing tests."""
    rng=np.random.default_rng(42)
    dates=pd.bdate_range('2021-01-01','2024-12-31',tz='UTC')
    n=len(dates)
    def time(hours):
        """Format synthetic dates with the requested hour offset."""
        return (dates+pd.Timedelta(hours=hours)).astype(str)
    rows=[]
    for market in TARGETS:
        count=rng.integers(0,10,n)
        tone=np.where(count>0,rng.normal(size=n),np.nan)
        rows.append(pd.DataFrame(dict(market=market,cutoff=time(-10),start=time(-9),end=time(10),
            last_input_at=time(-11),label_at=time(15),audited=1,y=rng.random(n),own1=rng.random(n),
            own5=rng.random(n),own22=rng.random(n),count=count,tone=tone,common=rng.random(n),oil1=rng.random(n))))
    return pd.concat(rows,ignore_index=True)
class Checks(unittest.TestCase):
    """Exercise paired forecasts, timing rules and adjustments on artificial data."""
    @classmethod
    def setUpClass(cls):
        """Prepare the shared synthetic observations once for this test class."""
        cls.d=fixture()
        cls.p=forecast(cls.d)
    def test_pairs(self):
        """Check that the forecasts use the expected matched observations."""
        self.assertEqual(len(self.p),262*6)
        self.assertTrue((self.p.latest_label<self.p.cutoff).all())
        self.assertFalse(self.p.loc[self.p.quiet==1,'negative'].any())
        self.assertTrue(np.allclose(self.p.gain,(self.p.y-self.p.base).abs()-(self.p.y-self.p.extended).abs()))
    def test_future(self):
        """Check that modifying later observations leaves earlier forecasts unchanged."""
        x=self.d[self.d.market=='BRENT'].copy()
        x.loc[x.index[-80:],'y']=999
        a=forecast(x)
        b=self.p[self.p.market=='BRENT']
        np.testing.assert_allclose(a.extended.iloc[:-80],b.extended.iloc[:-80])
    def test_block_late(self):
        """Reject invalid values and inputs that miss the forecast cut-off."""
        for key,val in [('audited',0),('tone',np.inf),('last_input_at',self.d.cutoff.iloc[0]),('label_at',self.d.start.iloc[0]),('cutoff','2021-01-01')]:
            x=self.d.copy()
            x.loc[0,key]=val
            with self.assertRaises(ValueError):validate(x)
    def test_groups(self):
        """Check how coverage and group sizes restrict conditional comparisons."""
        g=self.p[self.p.market=='NASI'].copy()
        g['negative']=False
        self.assertTrue(summarise(g).query("hypothesis=='H3'").effect.isna().all())
        g['negative']=np.arange(len(g))%2==0
        g['gain']=g.negative*2.-1.
        self.assertAlmostEqual(interval(g,True)[0],2.)
    def test_multiplicity(self):
        """Check the adjustment across the planned hypothesis family."""
        s=summarise(self.p)
        self.assertEqual(len(s),11)
        self.assertTrue((s.dropna(subset=['p']).eval('adjusted >= p')).all())
        one=summarise(self.p[self.p.market=='USDKES']).query("hypothesis=='H2'").iloc[0]
        self.assertAlmostEqual(one.adjusted,min(1,5*one.p))
if __name__=='__main__':unittest.main()
