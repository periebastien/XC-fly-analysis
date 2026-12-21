"""Exploration après le vol. Méthode expérimentale, sans aptitude à la navigation."""
import argparse
import hashlib
import csv
import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from math import floor, cos, radians, atan2, degrees
import numpy as np
from scipy.ndimage import gaussian_filter1d, uniform_filter1d, binary_closing
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

M = 111195.
UTC = timezone.utc

def iso(t):
    return datetime.fromtimestamp(float(t), UTC).isoformat(timespec='seconds').replace('+00:00','Z')

def solar(t, lon):
    # Heure solaire moyenne, sans l'équation du temps.
    return iso(t + lon*240)[11:16]

def igc(path):
    lines = path.read_text(encoding='latin1').splitlines()
    date = next((m[1] for l in lines if (m:=re.match(r'H.DTE(?:DATE)?\s*:?\s*(\d{6})',l))),None)
    if not date:
        raise ValueError('date IGC absente')
    day = datetime.strptime(date,'%d%m%y').replace(tzinfo=UTC).timestamp()
    last, rows = -1, []
    for l in lines:
        if len(l)<35 or l[0]!='B' or l[24]!='A' or l[14] not in 'NS' or l[23] not in 'EW':
            continue
        try:
            t = int(l[1:3])*3600 + int(l[3:5])*60 + int(l[5:7])
            lat = (int(l[7:9])+int(l[9:14])/60000)*(-1 if l[14]=='S' else 1)
            lon = (int(l[15:18])+int(l[18:23])/60000)*(-1 if l[23]=='W' else 1)
            gps = int(l[30:35])
            baro = int(l[25:30].strip() or 0)
        except ValueError:
            continue
        if t < last-43200:
            day += 86400
        last = t
        rows.append((day+t,lon,lat,gps,baro))
    if not rows:
        raise ValueError('aucun fix B valide')
    a = np.array(rows,float)
    if not a[:,3].any():
        raise ValueError("altitude GPS absente, baromètre non calé")
    if np.ptp(a[:,4])>10 and np.mean(a[:,4]==0)<.1:
        # Conserver les variations barométriques, calées sur le GPS du vol.
        offset = np.median(a[:,3]-a[:,4])
        ok = abs(a[:,3]-a[:,4]-offset)<60
        if ok.mean()>.95:
            a[ok,3] = a[ok,4]+offset
    yield a[:,:4]

def gpx(path):
    for seg in ET.parse(path).iterfind('.//{*}trkseg'):
        rows=[]
        for p in seg.findall('{*}trkpt'):
            try:
                dt=datetime.fromisoformat(p.findtext('{*}time') or '')
                if dt.tzinfo is None:
                    continue
                rows.append([dt.timestamp(),float(p.get('lon')),float(p.get('lat')),
                             float(p.findtext('{*}ele'))])
            except (TypeError,ValueError):
                continue
        if rows:
            yield np.array(rows,float)

def fragments(a):
    a=a[np.isfinite(a).all(axis=1) & (abs(a[:,2])<85) & (abs(a[:,1])<=180)]
    if len(a)<20:
        return
    dt,dx,dy,dz=np.diff(a,axis=0).T
    dist=M*np.hypot(dx*np.cos(np.radians(a[:-1,2])),dy)
    cuts=(dt<=0)|(dt>5)|(dist>35*dt+10)|(abs(dz)>16*dt+12)
    for part in np.split(a,np.flatnonzero(cuts)+1):
        if len(part)>=15 and part[-1,0]-part[0,0]>=32:
            yield part

def fitwind(v):
    # Les vitesses horizontales forment un cercle si la norme de la vitesse air varie peu.
    centre=np.median(v,axis=0)
    def residual(p):
        return np.linalg.norm(v-p[:2],axis=1)-p[2]
    p=least_squares(residual,[*centre,9],loss='soft_l1',f_scale=.6).x
    err=float(np.sqrt(np.mean(residual(p)**2)))
    angles=np.arctan2(*(v-p[:2]).T[::-1])
    cover=np.histogram(angles,12,range=(-np.pi,np.pi))[0].astype(bool).sum()
    if not 4<p[2]<17 or np.linalg.norm(p[:2])>18 or err>2.2 or cover<9:
        return None
    return p[:2],err

def detect(a,flight,offset=0):
    t0,lon,lat,_=a[0]
    scale=np.array([M*cos(radians(lat)),M])
    t=np.arange(t0,a[-1,0]+.001)
    xyz=np.column_stack([np.interp(t,a[:,0],c) for c in a[:,1:].T])
    xyz[:,:2]=(xyz[:,:2]-[lon,lat])*scale
    xyz[:,2]+=offset
    v=gaussian_filter1d(xyz[:,:2],1.05,order=1,axis=0,mode='nearest')
    z=gaussian_filter1d(xyz[:,2],2)
    course=np.unwrap(np.arctan2(v[:,1],v[:,0]))
    rate=np.gradient(course)
    spin=uniform_filter1d(rate,15,mode='nearest')
    total=uniform_filter1d(abs(rate),15,mode='nearest')
    def coords(xy):
        return (xy/scale+[lon,lat]).tolist()
    for sign in (-1,1):
        active=(spin*sign>.112)&(spin*sign>.68*total)
        mask=binary_closing(active,structure=np.ones(6,bool),border_value=0)
        for start,end in np.flatnonzero(np.diff(np.r_[0,mask,0])).reshape(-1,2):
            # Tours définis par rotation cumulée, même si la trajectoire dérive.
            i=start
            group=[]
            while i<end-9:
                stop=min(end,i+55)
                phase=sign*(course[i:stop]-course[i])
                options=np.flatnonzero(phase>=2*np.pi-.18)
                if len(options):
                    j=i+int(options[0])
                elif phase[-1]>1.65*np.pi:
                    j=stop-1
                else:
                    i+=1
                    continue
                fit=fitwind(v[i:j]) if j-i>=10 else None
                if fit is not None:
                    wind,err=fit
                    mid=(i+j)//2
                    # Centre au milieu du tour dans le repère transporté par le vent.
                    xy=xyz[i:j,:2]-np.outer(t[i:j]-t[mid],wind)
                    centre=np.mean(xy,axis=0)
                    loc=coords(centre)
                    group.append(dict(vol=flight,utc=iso(t[mid]),ts=float(t[mid]),
                        solaire=solar(t[mid],loc[0]),lon=loc[0],lat=loc[1],
                        altitude_m=float(z[mid]),u=float(wind[0]),v=float(wind[1]),
                        vent_kmh=float(np.linalg.norm(wind)*3.6),
                        vient_de_deg=round(degrees(atan2(-wind[0],-wind[1])))%360
                            if np.linalg.norm(wind)>.6 else None,
                        residu_ms=err,montee_ms=float((z[j]-z[i])/(j-i)),
                        duree_s=int(j-i),sens='gauche' if sign==1 else 'droite',
                        debut=float(t[i]),fin=float(t[j]),thermique=None))
                i=j if fit is not None else i+3
            if group:
                yield group

def episodes(group):
    # Une courte baisse entre deux tours positifs est tolérée.
    ok=np.array([p['montee_ms']>.15 for p in group])
    ok[1:-1] |= ok[:-2]&ok[2:]
    run=[]
    for p,good in zip(group+[None],[*ok,False]):
        if run and (not good or p['debut']-run[-1]['fin']>8):
            gain=sum(q['montee_ms']*q['duree_s'] for q in run)
            if len(run)>=2 and gain>=15 and gain/(run[-1]['fin']-run[0]['debut'])>=.35:
                yield run
            run=[]
        if good:
            run.append(p)

class Field:
    """Interpolation locale de composantes, entre vols contemporains du même secteur."""
    def __init__(self,turns):
        self.rows=turns
        self.vec=np.array([[p['u'],p['v']] for p in turns])
        self.error=np.array([p['residu_ms'] for p in turns])
        self.idx=cKDTree([self.key(p['lon'],p['lat'],p['altitude_m'],p['ts']) for p in turns])

    @staticmethod
    def key(lon,lat,z,t):
        x,y=np.radians([lon,lat])
        return np.array([cos(y)*cos(x),cos(y)*np.sin(x),np.sin(y),z/6371000*5,t/6371000*2.5])*6371

    def wind(self,lon,lat,z,t):
        d,ids=self.idx.query(self.key(lon,lat,z,t),k=30,distance_upper_bound=1.6)
        valid=np.isfinite(d)
        if not valid.any():
            return None
        ids=ids[valid]
        w=np.exp(-2*d[valid]**2)/(.36+self.error[ids]**2)
        return np.average(self.vec[ids],axis=0,weights=w)

class Hgt:
    def __init__(self,folder):
        self.files={p.name.upper():p for p in Path(folder).iterdir() if p.suffix.lower()=='.hgt'}
        if not self.files:
            raise ValueError('aucune dalle HGT décompressée')
    @lru_cache(maxsize=12)
    def tile(self,name):
        f=self.files.get(name)
        if f is None:
            return None
        n=round((f.stat().st_size/2)**.5)
        if n not in (1201,3601) or f.stat().st_size!=2*n*n:
            raise ValueError('taille HGT incorrecte '+name)
        return np.memmap(f,dtype='>i2',mode='r',shape=(n,n))
    def __call__(self,lon,lat):
        x,y=floor(lon),floor(lat)
        name=f"{'N' if y>=0 else 'S'}{abs(y):02}{'E' if x>=0 else 'W'}{abs(x):03}.HGT"
        a=self.tile(name)
        if a is None:
            return None
        n=len(a)-1
        i,j=(1-(lat-y))*n,(lon-x)*n
        r,c=min(n-1,int(i)),min(n-1,int(j))
        b=a[r:r+2,c:c+2]
        if b.min()<=-32768:
            return None
        return float(np.array([1-(i-r),i-r])@b@[1-(j-c),j-c])

def trace(p,field,terrain,w,bias):
    xy=np.array([p['lon'],p['lat']])
    z,t=p['altitude_m'],p['ts']
    scale=np.array([M*cos(radians(xy[1])),M])
    last=np.array([p['u'],p['v']])
    extrap=0.
    ground=terrain(*xy)
    if ground is None or z<=ground:
        return None
    for _ in range(500):
        wind=field.wind(*xy,z,t)
        if wind is None:
            extrap+=10
        else:
            last=wind
        dt=10/w
        delta=-(last+bias)*dt/scale
        new=terrain(*(xy+delta))
        if new is None:
            return None
        if z-10<=new:
            f=(z-ground)/(10+new-ground)
            pt=xy+delta*f
            return pt.tolist(),t-dt*f,min(1,extrap/(p['altitude_m']-z+10*f))
        xy+=delta
        z-=10
        t-=dt
        ground=new
    return None

def analyze(files,terrain=None,sink=1.2,offset=0):
    turns,events=[],[]
    seen=set()
    for index,path in enumerate(files,1):
        reader=igc if path.suffix.lower()=='.igc' else gpx
        count=0
        for a in reader(path):
            for part in fragments(a):
                signature=hashlib.sha256(part.tobytes()).digest()
                if signature in seen:
                    continue
                seen.add(signature)
                count+=1
                for group in detect(part,index,offset):
                    turns.extend(group)
                    for run in episodes(group):
                        events.append(run)

        if not count:
            print(f'Vol {index} ignoré (doublon ou données insuffisantes)',file=sys.stderr)
    features=[]
    if not turns:
        return [],[]
    field=Field(turns)
    events.sort(key=lambda run:run[0]['debut'])
    for k,run in enumerate(events,1):
        for q in run:
            q['thermique']=k
        p=min(run,key=lambda q:q['altitude_m'])
        duration=sum(q['duree_s'] for q in run)
        gain=sum(q['montee_ms']*q['duree_s'] for q in run)
        w=gain/duration+sink
        dt=run[-1]['ts']-run[0]['ts']
        drift=np.array([M*cos(radians(p['lat'])),M])*np.array([
            run[-1]['lon']-run[0]['lon'],run[-1]['lat']-run[0]['lat']])/dt
        avg=np.median([[q['u'],q['v']] for q in run],axis=0)
        meta=dict(id=k,derive_centres_kmh=round(float(np.linalg.norm(drift))*3.6,1),
                  vent_median_kmh=round(float(np.linalg.norm(avg))*3.6,1),
                  ecart_vecteurs_ms=round(float(np.linalg.norm(drift-avg)),2),vol=p['vol'],tours=len(run),debut_utc=iso(run[0]['debut']),
                  obs_utc=p['utc'],obs_solaire=p['solaire'],alt_obs_m=round(p['altitude_m']),
                  gain_m=round(gain),pilote_ms=round(gain/duration,2),air_modele_ms=round(w,2),
                  vent_bas_kmh=round(p['vent_kmh'],1),vient_de_deg=p['vient_de_deg'])
        def add(kind,geom,coords,**extra):
            features.append(dict(type='Feature',geometry=dict(type=geom,coordinates=coords),
                                 properties=dict(meta,couche=kind,**extra)))
        add('centre_bas','Point',[p['lon'],p['lat']])
        add('centres','LineString',[[q['lon'],q['lat']] for q in run])
        if terrain is None:
            continue
        points=[]
        # Scénarios de sensibilité, ni probabilités ni intervalles de confiance.
        for factor in (1.,.75,1.25):
            for bias in ((0,0),(1,0),(-1,0),(0,1),(0,-1)):
                res=trace(p,field,terrain,w*factor,np.array(bias))
                if not res:
                    continue
                xy,t,frac=res
                points.append(xy)
                if factor==1 and bias==(0,0):
                    add('depart_modele','Point',xy,depart_utc=iso(t),depart_solaire=solar(t,xy[0]),
                        extrapole_pct=round(100*frac),decalage_s=round(p['ts']-t))
        if points:
            add('sensibilite','MultiPoint',points,scenarios=len(points))
    return sorted(turns,key=lambda q:q['ts']),features

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('entrees',nargs='+',type=Path,help='IGC, GPX ou dossiers de vols')
    parser.add_argument('--hgt',type=Path,help='dossier de dalles HGT, un même secteur par analyse')
    parser.add_argument('--sol-plat',type=float,help='altitude fictive du sol en mètres, essais uniquement')
    parser.add_argument('--chute',type=float,default=1.2,help='taux de chute propre en virage, valeur positive en m/s')
    parser.add_argument('--calage',type=float,default=0,help='correction verticale en mètres à ajouter')
    parser.add_argument('--sortie',type=Path,default=Path('analyse'))
    a=parser.parse_args()
    if a.chute<=0 or (a.hgt and a.sol_plat is not None):
        parser.error('chute positive requise et un seul modèle de terrain possible')
    terrain=Hgt(a.hgt) if a.hgt else (lambda x,y:a.sol_plat) if a.sol_plat is not None else None
    files=[f for item in a.entrees for f in (sorted(item.iterdir()) if item.is_dir() else [item])
           if f.suffix.lower() in ('.igc','.gpx')]
    if not files:
        parser.error('aucune trace IGC ou GPX')
    turns,features=analyze(files,terrain,a.chute,a.calage)
    a.sortie.mkdir(exist_ok=True,parents=True)
    with (a.sortie/'vent.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(turns[0]) if turns else ['vol','utc','u','v'])
        writer.writeheader()
        writer.writerows(turns)
    model='HGT' if a.hgt else 'sans relief' if terrain is None else f'sol fictif {a.sol_plat} m'
    for f in features:
        f['properties']['modele_sol']=model
    (a.sortie/'thermiques.geojson').write_text(json.dumps(dict(type='FeatureCollection',
        features=features),ensure_ascii=False,allow_nan=False),encoding='utf-8')
    kinds=[f['properties']['couche'] for f in features]
    print(f"{model} | {len(turns)} tours | {kinds.count('centre_bas')} ascensions candidates | {kinds.count('depart_modele')} départs simulés")

if __name__=='__main__':
    main()
