"""Wind from other tracklogs in the area. A diagnostic of local agreement only."""
from validation import *

def compare(data,b):
    b=b.copy()
    b['nearby']=np.nan
    b['n_peers']=0
    b['delta_wind']=np.nan
    for day,cs in b.groupby('day'):
        rows=[]
        for j,f in enumerate(data):
            if int(f['day'])!=day: continue
            for t in f['turns']:
                rows.append([j,t['ts'],t['lon'],t['lat'],t['altitude_m'],t['u'],t['v']])
        a=np.array(rows)
        scale=np.array([1/120,R*np.cos(np.radians(47.8))/1000,R/1000,1/200])
        tree=cKDTree(a[:,1:5]*scale)
        for i,m in cs.iterrows():
            hits=tree.query_ball_point(np.array([m.ts,m.x,m.y,m.alt])*scale,1.05,p=np.inf)
            bylog=defaultdict(list)
            for j,t,x,y,z,u,v in a[hits]:
                if data[int(j)]['id']==m.flight or abs(t-m.ts)>120 or abs(z-m.alt)>200: continue
                if R*np.hypot((x-m.x)*np.cos(np.radians(m.y)),y-m.y)>1000: continue
                bylog[j].append([u,v])
            b.loc[i,'n_peers']=len(bylog)
            if len(bylog)<3:continue
            v=np.median([np.median(w,axis=0) for w in bylog.values()],axis=0)
            b.loc[i,'nearby']=np.linalg.norm(np.array([m.dx,m.dy])-v*m.dz/(m.c+1.2))
            b.loc[i,'delta_wind']=np.linalg.norm(np.array([m.ax,m.ay])*(m.c+1.2)/m.dz-v)
    return b
def main():
    data=list(read_files())
    a,b=samples(data)
    if b.empty: raise SystemExit("Aucun épisode ne remplit les critères du test.")
    report(a,b)
    c=compare(data,b)
    c=c[c.n_peers>=3]
    print('matched',len(c),'n flights',c.flight.nunique())
    print(c.groupby('day').nearby.agg(['size','median']))
    print(c[['base','model','nearby','delta_wind','n_peers']].median())
    print('main model within 100m',sum(b.model<=100),len(b))
    print('days originally in archive',len(data))
    print('daily days win',b.groupby('day').model.median().lt(b.groupby('day').base.median()).sum())
    metrics={k:float(c[k].median()) for k in ['base','model','nearby','delta_wind','n_peers']}
    metrics={k:(v if np.isfinite(v) else None) for k,v in metrics.items()}
    metrics.update(n=len(c),n_flights=int(c.flight.nunique()),within=int((b.model<=100).sum()))
    (BASE/'voisins.json').write_text(json.dumps(metrics,indent=2))
if __name__=='__main__':main()
