"""Diagnostic checks using generated examples. No data downloads or reader responses."""
import sys
import unittest
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
sys.path.insert(0,'src')
from prices import ridge
from cross import resample
from metrics import holm
from dates import full_times

class Audit(unittest.TestCase):
    """Check calendar alignment, regression estimates and inference on synthetic inputs."""
    def test_calendar(self):
        """Verify the date rules on a small example with gaps."""
        stamps=full_times()
        self.assertEqual(len(set(stamps)),576)
        self.assertEqual((stamps[0],stamps[-1]),('20220306000000','20220311234500'))
        self.assertTrue((pd.to_datetime(stamps).to_series().diff().dropna()==pd.Timedelta(minutes=15)).all())

    def test_holm_order(self):
        """Check that Holm adjustment returns results in the original test order."""
        np.testing.assert_allclose(holm([.04,.01,.02,1]),[.08,.04,.06,1])

    def test_solve(self):
        """Compare the direct regression solution with the reference calculation."""
        training=pd.DataFrame(dict(x=[0,1,4,8],flat=[2]*4,y=[0,2,4,9]))
        query=pd.DataFrame(dict(x=[-10,5,9],flat=[2]*3))
        cols=['x','flat']
        sc=StandardScaler().fit(training[cols])
        fit=Ridge().fit(sc.transform(training[cols]),training.y)
        ref=np.maximum(0,fit.predict(sc.transform(query)))
        np.testing.assert_allclose(ridge(training,query,cols),ref)

    def test_resampling(self):
        """Verify the resampled estimates on known paired errors."""
        tail=np.arange(60)%2==0
        v=np.where(tail,3.,1.)
        for block in (5,10):
            base,contrast=resample(v,tail,~tail,block)
            self.assertEqual(base[0],2.)
            self.assertEqual(contrast[:3],(2.,2.,2.))
            self.assertLessEqual(base[1],base[0])
            self.assertGreaterEqual(base[2],base[0])

if __name__=='__main__':
    unittest.main()
