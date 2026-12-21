"""Wind profile per turn, leave-one-recording-out. Only aggregated outputs are public."""
import argparse
import json
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from derive import HERE, T,X,Y,Z,U,V,C,DT,ERR,EP,F,M, robust_slope, clusters

WINDOWS=(60,120,180,240,300)
SCALE=np.array([300.,1000.,1000.,150.])

def direction(u,v):
    """Meteorological direction FROM, degrees clockwise from north."""
    return np.degrees(np.arctan2(-u,-v))%360

def layer_mean(a,weight,mask):
    b=a[mask]
    if len(b)<3:return None
    ids=b[:,F].astype(int)
    # Normalize within recordings then give each recording one vote.
    n=int(ids.max())+1
    w=weight[mask]
    den=np.bincount(ids,w,minlength=n)
    used=den>0
    if used.sum()<3:return None
    uv=np.column_stack([np.bincount(ids,w*b[:,i],minlength=n)[used]/den[used] for i in (U,V)])
    return np.median(uv,axis=0),int(used.sum())

def profile(near,turn,radius=0):
    d=np.hypot(near[:,X]-turn[X],near[:,Y]-turn[Y])
    a=near[(near[:,F]!=turn[F])&(d>=radius)&(d<=1000)]
    if not len(a):return None
    dt=a[:,T]-turn[T]
    d=np.hypot(a[:,X]-turn[X],a[:,Y]-turn[Y])
    lo=np.floor((turn[Z]-50)/100)*100
    layer0=(a[:,Z]>=lo)&(a[:,Z]<lo+100)
    layer1=(a[:,Z]>=lo+100)&(a[:,Z]<lo+200)
    f=(turn[Z]-(lo+50))/100
    single=None
    for win in WINDOWS:
        weight=np.exp(-0.5*(dt/max(30,win/2))**2-0.5*(d/500)**2)
        within=np.abs(dt)<=win
        l=layer_mean(a,weight,within&layer0)
        h=layer_mean(a,weight,within&layer1)
        if l is not None and h is not None:
            v=(1-f)*l[0]+f*h[0]
            n=min(l[1],h[1])
            both=True
        elif (l is not None and f<=.5) or (h is not None and f>=.5):
            v,n=l if f<=.5 else h
            both=False
        else:continue
        # Temporal discontinuity indicator: independent pre/post estimates in same layers.
        before=layer_mean(a,weight,within&(dt<0)&(layer0|layer1))
        after=layer_mean(a,weight,within&(dt>=0)&(layer0|layer1))
        jump=np.nan if before is None or after is None else np.linalg.norm(before[0]-after[0])
        rec=(v[0],v[1],win,n,float(both),jump)
        if both:return rec
        if single is None:single=rec
    return single

def episode_profile(g, ref, tree, radius=0):
    hits=tree.query_ball_point(g[:,:4]/SCALE,1,p=np.inf)
    out=np.full((len(g),6),np.nan)
    for i,inds in enumerate(hits):
        p=profile(ref[inds],g[i],radius)
        if p is not None:out[i]=p
    # Trapezoidal integration over turn centres; no extrapolation of missing turns.
    t=g[:,T]
    dt=np.diff(t)
    good=np.isfinite(out[:,0])
    weights=np.r_[dt[0]/2,(dt[:-1]+dt[1:])/2,dt[-1]/2]
    cover=weights[good].sum()/weights.sum()
    result=dict(coverage=cover,turns_ref=int(good.sum()),n=0,u=np.nan,v=np.nan,
                window=np.nan,interpolated=np.nan,jump=np.nan,jump_known=0, confidence=np.nan,
                speed_change=np.nan,direction_change_deg=np.nan)
    if not good.any():return result
    q=out[good]; w=weights[good]
    v=np.average(q[:,:2],axis=0,weights=w)
    known=np.isfinite(q[:,5])
    result.update(n=int(q[:,3].min()),window=np.average(q[:,2],weights=w),
                  interpolated=np.average(q[:,4],weights=w),
                  jump=np.average(q[known,5]>2,weights=w[known]) if known.any() else np.nan,
                  jump_known=int(known.sum()),
                  confidence=np.average((q[:,2]<=120)&(q[:,3]>=5)&(q[:,4]==1)&known&(q[:,5]<=2),weights=w),
                  speed_change=np.linalg.norm(q[-1,:2])-np.linalg.norm(q[0,:2]),
                  direction_change_deg=abs((direction(*q[-1,:2])-direction(*q[0,:2])+180)%360-180))
    if cover>=.8:
        result.update(u=v[0],v=v[1])
    else:result['n']=0
    return result

def one_day(job):
    day,paths,dest=job
    target=dest/(day+'.csv')
    if target.exists() and target.with_suffix('.json').exists():return day
    seen=set(); flights=[]
    stats=dict(day=day,files=len(paths),invalid=0,duplicates=0,fixes=0,repeated_seconds=0,
               hours=0.,logs_with_turns=0,turns=0,segments=0,short=0,excluded=0)
    for j,path in enumerate(paths):
        rec=json.loads(path.read_text())
        if rec.get('error'):
            stats['invalid']+=1; continue
        if rec['digest'] in seen:
            stats['duplicates']+=1; continue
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
    ref=np.concatenate(flights)
    tree=cKDTree(ref[:,:4]/SCALE)
    rows=[]
    for a in flights:
        asc=a[a[:,EP]>0]
        if not len(asc):continue
        for g in np.split(asc,np.flatnonzero(np.diff(asc[:,EP]))+1):
            if len(g)<4:
                stats['short']+=1; continue
            tm=g[:,T]
            climb=np.average(g[:,C],weights=g[:,DT])
            if not (0.35<=climb<=10) or (np.diff(tm)<=0).any():
                stats['excluded']+=1; continue
            drift=robust_slope(tm,g[:,X:Y+1])
            centre=np.median(g,axis=0)
            row=dict(day=day,flight=int(g[0,F]),t=centre[T],x=centre[X],y=centre[Y],z=centre[Z],
                     nturn=len(g),climb=climb,ux=drift[0],uy=drift[1],duration=tm[-1]-tm[0],
                     fit=np.median(g[:,ERR]))
            for label,radius in [('local',0),('outer',250)]:
                p=episode_profile(g,ref,tree,radius)
                row.update({label+'_'+k:v for k,v in p.items()})
            if np.isfinite(row['local_u']):
                row['direction_deg']=direction(row['local_u'],row['local_v'])
            rows.append(row)
    data=pd.DataFrame(rows)
    data['cluster']=clusters(data)
    data.to_csv(target,index=False)
    target.with_suffix('.json').write_text(json.dumps(stats))
    return day,len(data),int(data.local_u.notna().sum())

def prepare(obs,dest,workers):
    inventory=pd.read_csv(HERE/'inventaire-chelan.csv')
    dest.mkdir(exist_ok=True,parents=True)
    jobs=[]
    for row in inventory.sort_values('date').itertuples():
        paths=sorted(obs.glob(row.date+'_*.json'))
        if len(paths)!=row.fichiers:raise ValueError(f'Inventaire incomplet: {row.date}')
        jobs.append((row.date,paths,dest))
    with Pool(workers) as pool:
        for result in pool.imap_unordered(one_day,jobs):print(result,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('observations',type=Path)
    p.add_argument('--sortie',type=Path,default=Path('data/episodes-v2'))
    p.add_argument('--processus',type=int,default=6)
    args=p.parse_args()
    prepare(args.observations,args.sortie,args.processus)
