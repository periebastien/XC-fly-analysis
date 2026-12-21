"""Étude de dérive à Chelan. Les fichiers d'épisodes sont des intermédiaires privés."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix

HERE=Path(__file__).parent
M=111195.
# Table de tours dans le repère local de Chelan.
T,X,Y,Z,U,V,C,DT,ERR,EP,F=range(11)

def robust_slope(t,xy):
    i,j=np.triu_indices(len(t),1)
    return np.median((xy[j]-xy[i])/(t[j]-t[i])[:,None],axis=0)

def references(near, flight, centre, radius=0):
    # Une voix par autre trace, même si les diamètres de tour diffèrent.
    d=np.linalg.norm(near[:,X:Y+1]-centre[X:Y+1],axis=1)
    mask=(near[:,F]!=flight)&(d>=radius)&(d<=1000)&(np.abs(near[:,Z]-centre[Z])<=200)&(np.abs(near[:,T]-centre[T])<=120)
    subset=near[mask]
    if not len(subset):return 0,np.array([np.nan,np.nan])
    ids,idx=np.unique(subset[:,F],return_index=True)
    if len(ids)<3:return len(ids),np.array([np.nan,np.nan])
    values=subset[:,U:V+1]
    # Les observations ont été triées par identifiant de trace.
    per=np.array([np.median(part,axis=0) for part in np.split(values,idx[1:])])
    return len(ids),np.median(per,axis=0)

def clusters(d):
    # Les composantes spatio-temporelles sont des unités de pondération approximatives.
    a=d[['t','x','y','z']].to_numpy()
    ij=cKDTree(a/[120,350,350,250]).query_pairs(1,p=np.inf,output_type='ndarray')
    ij=ij[np.linalg.norm(a[ij[:,0],1:3]-a[ij[:,1],1:3],axis=1)<=350]
    g=coo_matrix((np.ones(len(ij)),ij.T),shape=(len(a),len(a)))
    return connected_components(g,directed=False)[1]

def one_day(paths,day):
    seen=set()
    flights=[]
    stats=dict(day=day,files=len(paths),invalid=0,duplicates=0,fixes=0,repeated_seconds=0,
               hours=0.,logs_with_turns=0,turns=0,segments=0,short=0,excluded=0)
    for j,path in enumerate(paths):
        rec=json.loads(path.read_text())
        if rec.get('error'):
            stats['invalid']+=1
            continue
        if rec['digest'] in seen:
            stats['duplicates']+=1
            continue
        seen.add(rec['digest'])
        stats['fixes']+=rec['fixes']
        stats['repeated_seconds']+=rec['fixes']-rec['unique_seconds']
        stats['hours']+=rec['seconds']/3600
        stats['segments']+=rec['episodes']
        if not rec['turns']:continue
        stats['logs_with_turns']+=1
        a=np.array(rec['turns'])
        stats['turns']+=len(a)
        a[:,X]=(a[:,X]+120)*M*np.cos(np.radians(47.8))
        a[:,Y]=(a[:,Y]-47.8)*M
        flights.append(np.column_stack((a,np.full(len(a),j))))
    if not flights:raise ValueError('Aucune mesure utilisable le '+day)
    ref=np.concatenate(flights)
    scale=np.array([120.,1000.,1000.,200.])
    tree=cKDTree(ref[:,:4]/scale)
    rows=[]
    for a in flights:
        asc=a[a[:,EP]>0]
        if not len(asc):continue
        for g in np.split(asc,np.flatnonzero(np.diff(asc[:,EP]))+1):
            if len(g)<4:
                stats['short']+=1
                continue
            tm=g[:,T]
            climb=np.average(g[:,C],weights=g[:,DT])
            if not (0.35<=climb<=10) or (np.diff(tm)<=0).any():
                stats['excluded']+=1
                continue
            drift=robust_slope(tm,g[:,X:Y+1])
            centre=np.median(g,axis=0)
            hits=sorted(tree.query_ball_point(centre[:4]/scale,1,p=np.inf))
            near=ref[hits]
            row=dict(day=day,flight=int(g[0,F]),t=centre[T],x=centre[X],y=centre[Y],z=centre[Z],
                     nturn=len(g),climb=climb,ux=drift[0],uy=drift[1],duration=tm[-1]-tm[0],
                     fit=np.median(g[:,ERR]))
            for label,radius in [('local',0),('outer',250)]:
                n,v=references(near,g[0,F],centre,radius)
                row[label+'_n']=n
                row[label+'_u'],row[label+'_v']=v
            rows.append(row)
    data=pd.DataFrame(rows)
    if data.empty:raise ValueError('Aucun épisode long le '+day)
    data['cluster']=clusters(data)
    return data,stats

def metrics(raw,method='local',cut=2.):
    d=raw.copy()
    d['wind']=np.hypot(d[method+'_u'],d[method+'_v'])
    d=d[d.wind>=cut].copy()
    d['parallel']=(d.ux*d[method+'_u']+d.uy*d[method+'_v'])/d.wind
    d['cross']=(d.uy*d[method+'_u']-d.ux*d[method+'_v'])/d.wind
    d['ratio']=d.parallel/d.wind
    d['horizontal100']=100*d.parallel/d.climb
    d['weight']=1/d.groupby(['day','cluster']).climb.transform('size')
    return d

def prepare(obs,dest,years,allow_partial=False):
    inventory=pd.read_csv(HERE/'inventaire-chelan.csv')
    dest.mkdir(exist_ok=True,parents=True)
    for row in inventory.sort_values('date').itertuples():
        if int(row.date[:4]) not in years:continue
        target=dest/(row.date+'.csv')
        meta=target.with_suffix('.json')
        paths=sorted(obs.glob(row.date+'_*.json'))
        if len(paths)!=row.fichiers and not allow_partial:
            print(row.date,len(paths),'sur',row.fichiers,'en attente')
            continue
        if meta.exists() and target.exists() and json.loads(meta.read_text())['files']==len(paths):continue
        if not paths:continue
        d,s=one_day(paths,row.date)
        d.to_csv(target,index=False)
        meta.write_text(json.dumps(s))
        print(row.date,len(paths),len(d),'épisodes longs',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('observations',type=Path)
    p.add_argument('--sortie',type=Path,default=Path('data/episodes'))
    p.add_argument('--annees',nargs='+',type=int,default=[2024,2025])
    p.add_argument('--partiel',action='store_true')
    args=p.parse_args()
    prepare(args.observations,args.sortie,args.annees,args.partiel)
