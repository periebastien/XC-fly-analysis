"""Agrégation descriptive de départs simulés. Une cellule compte au plus une fois par jour et par créneau."""
import argparse
import json
from pathlib import Path
from collections import defaultdict
from math import floor,cos,radians
from statistics import median
from thermiques import M

def make_map(features, size=100, window=60, max_extra=50):
    rows=[f for f in features if f['properties']['couche']=='depart_modele'
          and f['properties']['extrapole_pct']<=max_extra]
    if not rows:
        return []
    ref=median(f['geometry']['coordinates'][1] for f in rows)
    dx,dy=size/(M*cos(radians(ref))),size/M
    data=defaultdict(list)
    for f in rows:
        p=f['properties']
        x,y=f['geometry']['coordinates']
        h,m=map(int,p['depart_solaire'].split(':'))
        angle=p['vient_de_deg']
        direction='calme' if angle is None else ['N','NE','E','SE','S','SO','O','NO'][int((angle+22.5)//45)%8]
        key=(floor(x/dx),floor(y/dy),p['depart_utc'][5:7],(60*h+m)//window*window,direction)
        data[key].append(p)
    out=[]
    for (i,j,month,slot,wind),group in sorted(data.items()):
        ring=[[(i+a)*dx,(j+b)*dy] for a,b in [(0,0),(1,0),(1,1),(0,1),(0,0)]]
        props=dict(mois=int(month),debut_solaire=f'{slot//60:02}:{slot%60:02}',
            minutes=window,secteur_vent_bas=wind,jours=len({p['depart_utc'][:10] for p in group}),
            observations=len(group),extrapolation_mediane_pct=median(p['extrapole_pct'] for p in group),
            modele_sol=group[0].get('modele_sol','non précisé'))
        out.append(dict(type='Feature',geometry=dict(type='Polygon',coordinates=[ring]),properties=props))
    return out

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('fichier',type=Path)
    a.add_argument('--maille',type=int,default=100)
    a.add_argument('--minutes',type=int,choices=[15,30,60,120],default=60)
    a.add_argument('--extrapolation-max',type=int,default=50)
    args=a.parse_args()
    if args.maille<1 or not 0<=args.extrapolation_max<=100:
        a.error('maille et pourcentage à vérifier')
    features=json.loads(args.fichier.read_text(encoding='utf-8'))['features']
    cells=make_map(features,args.maille,args.minutes,args.extrapolation_max)
    target=args.fichier.with_name('carte.geojson')
    target.write_text(json.dumps(dict(type='FeatureCollection',features=cells)),encoding='utf-8')
    print(len(cells),'cellules et créneaux retenus dans',target)
