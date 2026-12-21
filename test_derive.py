import unittest
import numpy as np
import pandas as pd
from derive import robust_slope,references,metrics,clusters
from statistiques import paired_groups,slope

class TestDrift(unittest.TestCase):
    def test_partial_duplicates(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from controle_doublons import select
        with TemporaryDirectory() as root:
            a,b,c,d = [Path(root)/k for k in 'abcd']
            for path,key,n in [(a,'long',6),(b,'short',4),(c,'short',4),(d,'other',2)]:
                path.write_text(json.dumps(dict(digest=key, turns=[[i,1,1] for i in range(n)])))
            skip,unique = select([c,a,b,d])
            self.assertEqual(skip,{b})
            self.assertEqual(set(unique)-skip,{a,d})

    def test_slope(self):
        time=np.array([0,20,45,65,90,120])
        xy=time[:,None]*np.array([3,-1])+[100,200]
        xy[1]+=600
        np.testing.assert_allclose(robust_slope(time,xy),[3,-1])

    def test_no_self_reference(self):
        # Cible 0 et trois voisins, dont un avec cinq points dans le même tour.
        a=np.zeros((8,11))
        a[:,10]=[0,1,1,1,1,1,2,3]
        a[:,4]=[18,1,1,1,1,1,3,5]
        a[:,1]=[0,100,100,100,100,100,300,400]
        n,v=references(a,0,np.zeros(11))
        self.assertEqual(n,3)
        np.testing.assert_allclose(v,[3,0])
        self.assertTrue(np.isnan(references(a,0,np.zeros(11),250)[1]).all())

    def test_projection(self):
        raw=pd.DataFrame(dict(day=['a']*3,cluster=[1,1,2],local_u=[4,4,0],
                         local_v=[0,0,1],ux=[3,-1,2],uy=[1,3,2],climb=[2,1,2]))
        g=metrics(raw)
        np.testing.assert_allclose(g.weight,[.5,.5])
        np.testing.assert_allclose(g.ratio,[.75,-.25])
        np.testing.assert_allclose(g.horizontal100,[150,-100])

    def test_groups_and_pairs(self):
        a=pd.DataFrame(dict(t=[0,5,50,80],x=[0,100,500,700],y=[0]*4,z=[2000]*4,
                       day=['d']*4,wind=[3]*4,ref_u=[3]*4,ref_v=[0]*4,
                       climb=[1,1,3,3],parallel=[3]*4,horizontal100=[300,300,100,100]))
        a['cluster']=clusters(a)
        self.assertEqual(a.cluster.nunique(),2)
        b=paired_groups(a)
        self.assertEqual(b.pairs.iloc[0],1)
        self.assertEqual(b.strong_horizontal100.iloc[0],100)

    def test_constant_horizontal_drift(self):
        rng=np.random.default_rng(42)
        n=200
        w=rng.uniform(2,7,n)
        c=rng.uniform(1,4,n)
        ang=rng.uniform(-2,2,n)
        g=pd.DataFrame(dict(climb=c,wind=w,ref_u=w*np.cos(ang),ref_v=w*np.sin(ang),
           parallel=w,ratio=np.ones(n),horizontal100=100*w/c,
           z=rng.uniform(600,2800,n),t=rng.uniform(0,15000,n),
           x=rng.uniform(0,60000,n),y=rng.uniform(0,60000,n),weight=np.ones(n),cluster=np.arange(n)))
        effect=slope(g)
        np.testing.assert_allclose(effect[:2],[0,0],atol=1e-6)
        self.assertLess(effect[2],0)
if __name__=='__main__':unittest.main()
