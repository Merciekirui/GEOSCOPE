"""Small deterministic tests for the public code. No study data required."""
import sys
sys.path.insert(0,'src')
import unittest
import numpy as np
import network as n
class TestNetwork(unittest.TestCase):
    def test_independent(self):
        self.assertTrue(np.allclose(n.shares(np.eye(3)*.25,np.diag([1.,2.,3.]),8),np.eye(3)*100))
    def test_path(self):
        A=np.array([[0.,0.],[.5,0.]])
        self.assertTrue(np.allclose(n.shares(A,np.eye(2),1),np.eye(2)*100))
        self.assertTrue(np.allclose(n.shares(A,np.eye(2),4),[[100,0],[20,80]]))
    def test_reorder(self):
        x=np.random.default_rng(2026).normal(size=(104,5))
        a,s,*_=n.fit(x)
        b,t,*_=n.fit(x[:,::-1])
        self.assertTrue(np.allclose(n.shares(a,s,4),n.shares(b,t,4)[::-1,::-1]))
    def test_holm(self):
        self.assertTrue(np.allclose(n.holm([.01,.001,.5,.03]),[.03,.004,.5,.06]))
if __name__=='__main__':unittest.main()
