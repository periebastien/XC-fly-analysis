import unittest
import numpy as np
from derive_v2 import profile,direction,episode_profile,SCALE
from scipy.spatial import cKDTree
from derive import T,X,Y,Z,U,V,F

class TestProfile(unittest.TestCase):
    def reference(self):
        a=np.zeros((7,11))
        a[:,F]=[0,1,2,3,1,2,3]
        a[:,Z]=[1000,950,950,950,1050,1050,1050]
        a[:,U]=[100,2,2,2,6,6,6]
        return a
    def test_interpolation_and_exclusion(self):
        a=self.reference()
        p=profile(a,a[0])
        np.testing.assert_allclose(p[:2],[4,0])
        self.assertEqual(p[2:5],(60,3,1.))
    def test_adaptive(self):
        a=self.reference();a[1:,T]=150
        self.assertEqual(profile(a,a[0])[2],180)
    def test_missing(self):
        a=self.reference()
        self.assertIsNone(profile(a[:3],a[0]))
    def test_vector_wrap(self):
        a=self.reference()
        a[1:4,U]=.1;a[4:,U]=-.1;a[1:,V]=-4
        p=profile(a,a[0])
        self.assertAlmostEqual(direction(*p[:2]),0)
    def test_episode(self):
        a=self.reference()
        g=np.repeat(a[:1],4,axis=0);g[:,T]=[0,10,20,30]
        out=episode_profile(g,a,cKDTree(a[:,:4]/SCALE))
        self.assertEqual(out['coverage'],1)
        self.assertAlmostEqual(out['u'],4)
if __name__=='__main__':unittest.main()
