"""Retrospective test of where a pilot circled at a lower altitude."""
from pathlib import Path
import numpy as np
from collections import defaultdict
import pandas as pd
import json
from scipy.spatial import cKDTree
R=111195
BASE=Path(__file__).parent
def read_files():
    seen=set()
    for f in sorted((BASE/'observations').glob('*.json')):
        data=json.loads(f.read_text())
        if data['digest'] in seen:continue
        seen.add(data['digest'])
        yield data
def samples(data):
    allrows=[];cases=[]
    for f in data:
        groups=defaultdict(list)
        for t in f['turns']:
            if t['thermique'] is not None:groups[t['thermique']].append(t)
        allrows.append(dict(flight=f['id'],day=int(f['day']),turns=len(f['turns']),hours=f['duration']/3600,fixes=f['nfix'],episodes=len(groups),step=f['step'],start=f['start']))
        for g in groups.values():
            # One task per continuous detected climb. Use a high turn and the next two.
            low=g[0]
            for i in range(1,len(g)-2):
                high=g[i];dz=high['altitude_m']-low['altitude_m']
                if dz<150:continue
                if dz>250:break
                head=g[i:i+3]
                v=np.median([[q['u'],q['v']] for q in head],axis=0)
                c=sum(q['montee_ms']*q['duree_s'] for q in head)/sum(q['duree_s'] for q in head)
                if c<=0:break
                diff=R*np.array([(high['lon']-low['lon'])*np.cos(np.radians(high['lat'])),high['lat']-low['lat']])
                air=v*dz/(c+1.2)
                dt=high['ts']-low['ts']
                cases.append(dict(flight=f['id'],day=int(f['day']),dz=dz,dt=dt,c=c,wind=np.linalg.norm(v),
                                  base=np.linalg.norm(diff),model=np.linalg.norm(diff-air),
                                  timed=np.linalg.norm(diff-v*dt),dx=diff[0],dy=diff[1],ax=air[0],ay=air[1],
                                  alt=high['altitude_m'],x=high['lon'],y=high['lat'],ts=high['ts']))
                break
    return pd.DataFrame(allrows),pd.DataFrame(cases)
def report(files,cases):
    print(files[['turns','fixes','hours','step','episodes','start']].describe())
    print('flight stats by day')
    a=files.groupby('day').agg(flights=('flight','size'),fixes=('fixes','sum'),hours=('hours','sum'),turns=('turns','sum'),episodes=('episodes','sum'))
    def stats(x):
        return dict(n=len(x),flights_with_tests=x.flight.nunique(),median_dz=x.dz.median(),baseline=x.base.median(),wind_model=x.model.median(),p90=x.model.quantile(.9),baseline100=(x.base<=100).mean()*100,model100=(x.model<=100).mean()*100,improved=(x.model<x.base).mean()*100)
    for d,cs in cases.groupby('day'):
        for k,v in stats(cs).items():a.loc[d,k]=v
    a.loc['total']=a.sum()
    for k,v in stats(cases).items():a.loc['total',k]=v
    print(a.T.round(2).to_string())
    a.to_csv(BASE/'synthese.csv',float_format='%.3f')
    print('zero turns / zero events',sum(files.turns==0),sum(files.episodes==0))
    print('By day (descriptive)')
    print(cases.groupby('day')[['base','model','timed','c','wind']].median())
    print('Largest recording gaps proxy',files[['flight','hours','step','fixes']].sort_values('hours').tail(5))
if __name__=='__main__':
    data=list(read_files())
    a,b=samples(data)
    report(a,b)
