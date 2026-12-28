"""Small deterministic tests for the public code. No study data required."""
from pathlib import Path as _Path
import sys as _sys
_sys.path.append(str(_Path(__file__).resolve().parents[1] / "09_transmission/src"))
import sys
sys.path.insert(0,'src')
import unittest
import numpy as np
import network as n
class TestNetwork(unittest.TestCase):
    """Check directional variance shares and the stability of the network calculations."""
    def test_independent(self):
        """Check that independent innovations produce no cross-market shares."""
        self.assertTrue(np.allclose(n.shares(np.eye(3)*.25,np.diag([1.,2.,3.]),8),np.eye(3)*100))
    def test_path(self):
        """Verify the direction and horizon of a known two-market transmission path."""
        A=np.array([[0.,0.],[.5,0.]])
        self.assertTrue(np.allclose(n.shares(A,np.eye(2),1),np.eye(2)*100))
        self.assertTrue(np.allclose(n.shares(A,np.eye(2),4),[[100,0],[20,80]]))
    def test_reorder(self):
        """Check that reordering the markets only reorders the variance shares."""
        x=np.random.default_rng(2026).normal(size=(104,5))
        a,s,*_=n.fit(x)
        b,t,*_=n.fit(x[:,::-1])
        self.assertTrue(np.allclose(n.shares(a,s,4),n.shares(b,t,4)[::-1,::-1]))
    def test_holm(self):
        """Compare the adjusted probabilities with known Holm values."""
        self.assertTrue(np.allclose(n.holm([.01,.001,.5,.03]),[.03,.004,.5,.06]))

    def test_clock(self):
        """Check that pair selection cannot create a weekly lag across a gap."""
        import pandas as pd
        from weekly import paired
        idx=pd.date_range('2022-01-07',periods=5,freq='W-FRI')
        w=pd.DataFrame({'a':[1,2,np.nan,4,5]},index=idx)
        x,y=paired(w,['a'],'2022')
        self.assertEqual(list(x.a),[1,4])
        self.assertEqual(list(y.a),[2,5])
    def test_conditional_gate(self):
        """Check that the conditional model rejects insufficient support."""
        from weekly import conditional
        with self.assertRaisesRegex(ValueError,'support'):
            conditional(np.zeros((39,2)),np.zeros((39,2)))
    def test_bootstrap(self):
        """Check the block resampling calculation on a controlled input."""
        from daily import bootstrap
        t=np.arange(60)%2==0
        x=bootstrap(np.ones(60),t,~t,5)
        self.assertTrue(np.allclose(x[:,0],1) and np.allclose(x[:,1],0))
if __name__=='__main__':unittest.main()
