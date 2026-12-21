"""Tests reproductibles sur des cas contrôlés, sans téléchargement."""
import tempfile
import unittest
from pathlib import Path
import numpy as np
from thermiques import M, Hgt, analyze, igc, fragments, Field, trace, iso

def make(path, step=1, climb=1.8, straight=False, sign=1):
    rows=[]
    for t in range(0,193,step):
        theta=sign*2*np.pi*t/24
        x,y=(10*t,0) if straight else (3*(200+t)+38*np.cos(theta),38*np.sin(theta))
        lon,lat=6.5+x/(M*np.cos(np.radians(46.5))),46.5+y/M
        rows.append(f'<trkpt lat="{lat}" lon="{lon}"><ele>{1000+t*climb}</ele><time>{iso(1719835200+t)}</time></trkpt>')
    path.write_text('<gpx xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>'+''.join(rows)+'</trkseg></trk></gpx>')

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder=Path(self.temp.name)
        self.path=self.folder/'sim.gpx'
    def test_wind(self):
        for step in (1,2,3):
            for sign in (-1,1):
                make(self.path,step,sign=sign)
                turns,features=analyze([self.path])
                self.assertGreaterEqual(len(turns),5)
                self.assertAlmostEqual(np.median([q['u'] for q in turns]),3,delta=.1)
                self.assertAlmostEqual(np.median([q['v'] for q in turns]),0,delta=.1)
                self.assertEqual(len(features),2)
                self.assertEqual(features[0]['properties']['vient_de_deg'],270)
    def test_descent(self):
        make(self.path,climb=-1)
        turns,features=analyze([self.path])
        self.assertTrue(turns)
        self.assertFalse(features)
    def test_straight_climb(self):
        make(self.path,straight=True)
        self.assertEqual(analyze([self.path]),([],[]))
    def test_hgt(self):
        make(self.path)
        np.full((1201,1201),400,dtype='>i2').tofile(self.folder/'N46E006.hgt')
        terrain=Hgt(self.folder)
        self.assertIsNone(terrain(7.5,46.5))
        turns,features=analyze([self.path,self.path],terrain)
        self.assertEqual(len(features),4)
        self.assertEqual(features[-1]['properties']['scenarios'],15)
        x,y=features[2]['geometry']['coordinates']
        self.assertLess(M*np.hypot((x-6.5)*np.cos(np.radians(46.5)),y-46.5),35)
        self.assertGreater(features[2]['properties']['extrapole_pct'],0)
    def test_map(self):
        from carte import make_map
        make(self.path)
        _,f=analyze([self.path],lambda x,y:400)
        cells=make_map(f+f,max_extra=100)
        self.assertEqual(len(cells),1)
        self.assertEqual(cells[0]['properties']['jours'],1)
        self.assertEqual(cells[0]['properties']['secteur_vent_bas'],'O')
        self.assertEqual(make_map(f,max_extra=0),[])
    def test_slope(self):
        p=dict(lon=6.,lat=46.,ts=1700000000.,altitude_m=1000.,u=3.,v=0.,residu_ms=.2)
        scale=M*np.cos(np.radians(46))
        terrain=lambda x,y: 400+(6-x)*scale*.5
        xy,t,frac=trace(p,Field([p]),terrain,3.,np.zeros(2))
        self.assertAlmostEqual((6-xy[0])*scale,400,places=3)
        self.assertAlmostEqual(p['ts']-t,400/3,places=3)
    def test_igc(self):
        p=self.folder/'test.igc'
        p.write_text('HFDTEDATE:311223,01\nB2359594530000S00630000WA0000000800\nB0000004530000S00630000WV0000000801\nB0000014530000S00630000WA0000000802\n')
        rows=next(igc(p))
        self.assertEqual(iso(rows[-1,0]),'2024-01-01T00:00:01Z')
        self.assertEqual(rows.shape,(2,4))
        np.testing.assert_allclose(rows[0,1:],[-6.5,-45.5,800])
    def test_gap(self):
        make(self.path)
        from thermiques import gpx
        a=next(gpx(self.path))
        self.assertEqual(len(list(fragments(np.vstack((a[:80],a[100:]))))),2)

if __name__=='__main__':
    unittest.main()
