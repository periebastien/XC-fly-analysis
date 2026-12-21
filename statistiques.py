"""Analyses groupées. Les seuls exports sont des agrégats par date et période."""
from pathlib import Path
import argparse, json
import numpy as np
import pandas as pd
from derive import metrics, HERE

BOOT=2000
SEED=22062025
TARGETS=['parallel','ratio','horizontal100']
def mean(g,key):
    return np.average(g[key],weights=g.weight)
def quantile(g,key,p=.5):
    q=g.sort_values(key)
    w=q.weight.to_numpy()
    return np.interp(p,(w.cumsum()-.5*w)/w.sum(),q[key])

def design(g):
    speed=g.wind.to_numpy()
    return np.column_stack([np.ones(len(g)),(speed-4)/2,((speed-4)/2)**2,
                            (g.z-1800)/800,(g.t-g.t.mean())/7200,
                            g.x/30000,g.y/30000,g.ref_u/speed,g.ref_v/speed,
                            g.climb.to_numpy()-2])
def enough(g):
    return len(g)>=30 and g.cluster.nunique()>=15

def slope(g, reps=0, rng=None):
    """Régression pondérée avec constante. Rééchantillonnage de groupes entiers."""
    x=design(g)
    y=g[TARGETS].to_numpy()
    w=g.weight.to_numpy()
    z=np.column_stack([x,y])
    mats=(x[:,:,None]*z[:,None,:])*w[:,None,None]
    idx,code=np.unique(g.cluster,return_inverse=True)
    stats=np.zeros((len(idx),x.shape[1],z.shape[1]))
    np.add.at(stats,code,mats)
    def solve(s):
        p=x.shape[1]
        return np.linalg.solve(s[:,:,:p]+1e-7*np.eye(p),s[:,:,p:])[:,-1,:]
    est=solve(stats.sum(axis=0)[None])[0]
    if not reps:return est
    b=[]
    for i in range(0,reps,100):
        sample=rng.integers(0,len(idx),size=(min(reps-i,100),len(idx)))
        b.append(solve(stats[sample].sum(axis=1)))
    return est,np.vstack(b)

def by_day(raw,d,meta):
    rows=[]
    for day,a in raw.groupby('day'):
        g=d[d.day==day]
        item=dict(meta[day])
        item.update(eligible=len(a),climb_all_mean=a.climb.mean(),climb_all_median=a.climb.median(),
                    peer_missing=(a.local_n<3).sum(),weak_wind=(a.local_n>=3).sum()-len(g),
                    used=len(g),clusters=g.cluster.nunique(),flights_used=g.flight.nunique())
        if len(g):
            item.update(climb_mean=mean(g,'climb'),climb_median=quantile(g,'climb'),
                  climb_sd=np.sqrt(np.average((g.climb-mean(g,'climb'))**2,weights=g.weight)),
                  wind_mean=mean(g,'wind'),parallel_mean=mean(g,'parallel'),
                  ratio_mean=mean(g,'ratio'),distance100_median=quantile(g,'horizontal100'))
        if enough(g):
            item.update(zip(['slope_'+k for k in TARGETS],slope(g)))
        rows.append(item)
    return pd.DataFrame(rows)

def effects(d,label,variant,bootstrap=True):
    rng=np.random.default_rng(SEED)
    fits=[]; draw=[]; n=0; groups=0
    for _,g in d.groupby('day'):
        if not enough(g):continue
        n+=len(g)
        groups+=g.cluster.nunique()
        if bootstrap:
            fit,sim=slope(g,BOOT,rng)
            draw.append(sim)
        else:fit=slope(g)
        fits.append(fit)
    if not fits:return []
    fits=np.array(fits)
    if bootstrap:
        sims=np.stack(draw,axis=1)
        dates=rng.integers(0,len(fits),size=(BOOT,len(fits)))
        within=rng.integers(0,BOOT,size=dates.shape)
        draws=sims[within,dates].mean(axis=1)
        ci=np.quantile(draws,[.025,.975],axis=0)
    else: ci=np.full((2,len(TARGETS)),np.nan)
    return [dict(period=label,spec=variant,target=key,days=len(fits),cases=n,clusters=groups,
                 positive_days=int(np.sum(fits[:,j]>0)),effect=fits[:,j].mean(),
                 low=ci[0,j],high=ci[1,j]) for j,key in enumerate(TARGETS)]

def periods(d):
    yield '2024-2025',d[d.day<'2026']
    if (d.day>='2026').any():
        yield '2026',d[d.day>='2026']
        yield '2024-2026',d

def predictions(d):
    # Modèles linéaires emboîtés. Aucune information de 2026 pour les coefficients.
    def features(g):
        h=(g.t.to_numpy()%86400)/3600
        hour=((h+5)%24-3)/3
        vel=(g.wind.to_numpy()-4)/2
        x=np.column_stack([np.ones(len(g)),vel,vel**2,(g.z-1800)/800,hour,
                           g.x/30000,g.y/30000,g.ref_u/g.wind,g.ref_v/g.wind])
        c=g.climb.to_numpy()-2
        return x,np.column_stack([x,c,c*vel])
    train=d[d.day<'2026']
    w=train.weight/train.groupby('day').weight.transform('sum')
    params=[]
    for x in features(train):
        params.append(np.linalg.lstsq(x*np.sqrt(w.to_numpy())[:,None],
                          train.parallel.to_numpy()*np.sqrt(w.to_numpy()),rcond=None)[0])
    rows=[]
    for day,g in d[d.day>='2026'].groupby('day'):
        err=[np.average(np.abs(g.parallel-x@p),weights=g.weight) for x,p in zip(features(g),params)]
        rows.append(dict(day=day,n=len(g),base_mae=err[0],climb_mae=err[1],gain_ms=err[0]-err[1]))
    return pd.DataFrame(rows)

def choose(raw,ref='local',cut=2.):
    d=metrics(raw,ref,cut)
    d['ref_u']=d[ref+'_u']
    d['ref_v']=d[ref+'_v']
    return d

def paired_groups(d):
    # Contrast two separate groups, never reusing one in the same day.
    rows=[]
    for day,g in d.groupby('day'):
        a=g.groupby('cluster')[['x','y','t','z','wind','ref_u','ref_v','climb',
                                'parallel','horizontal100']].mean()
        xy=a[['x','y']].to_numpy()
        if len(a)<2:continue
        i,j=np.triu_indices(len(a),1)
        def delta(name):
            val=a[name].to_numpy()
            return val[j]-val[i]
        angles=np.arctan2(a.ref_v.to_numpy(),a.ref_u.to_numpy())
        criteria=np.column_stack([np.linalg.norm(xy[i]-xy[j],axis=1)/10000,
            abs(delta('t'))/5400,abs(delta('z'))/250,abs(delta('wind'))/.5,
            np.arccos(np.clip(np.cos(angles[i]-angles[j]),-1,1))/np.radians(30)])
        ok=(criteria.max(axis=1)<=1)&(abs(delta('climb'))>=1)
        candidates=np.flatnonzero(ok)
        order=candidates[np.argsort(np.linalg.norm(criteria[ok],axis=1))]
        used=set()
        records=[]
        for k in order:
            l,r=int(i[k]),int(j[k])
            if l in used or r in used:continue
            used.update([l,r])
            if a.climb.iloc[l]>a.climb.iloc[r]:l,r=r,l
            records.append(np.r_[a.iloc[l].to_numpy()[[4,7,8,9]],a.iloc[r].to_numpy()[[4,7,8,9]]])
        if records:
            names=[side+q for side in ['weak_','strong_'] for q in ['wind','climb','parallel','horizontal100']]
            rows.append(dict(day=day,pairs=len(records),**dict(zip(names,np.mean(records,axis=0)))))
    return pd.DataFrame(rows)

def between_days(daily):
    """Descriptive correlations across dates, not across individual flights."""
    from scipy.stats import spearmanr
    out=[]
    for label,a in periods(daily):
        for y in ['wind_mean','parallel_mean','ratio_mean','distance100_median']:
            g=a[['climb_mean',y]].dropna()
            if len(g)<3:continue
            rho=spearmanr(g.climb_mean,g[y]).statistic
            out.append(dict(period=label,days=len(g),target=y,rho=rho))
    return pd.DataFrame(out)

def summarize(src,dest,final=False,partial=False):
    inventory=pd.read_csv(HERE/'inventaire-chelan.csv')
    expected={r.date:int(r.fichiers) for r in inventory.itertuples() if final or r.date<'2026'}
    meta={p.stem:json.loads(p.read_text()) for p in src.glob('????-??-??.json') if p.stem in expected}
    if not partial and {day:obj['files'] for day,obj in meta.items()}!=expected:
        raise ValueError('Inventaire incomplet')
    raw=pd.concat([pd.read_csv(src/(date+'.csv')) for date in sorted(meta)],ignore_index=True)
    d=choose(raw)
    daily=by_day(raw,d,meta)
    records=[]
    for variant,df in [('principal',d),('hors_250m',choose(raw,'outer')),
                        ('vent_1',choose(raw,cut=1)),('vent_3',choose(raw,cut=3)),
                        ('6_tours',choose(raw[raw.nturn>=6]))]:
        for label,group in periods(df):
            records.extend(effects(group,label,variant,not partial and variant in ['principal','hors_250m']))
    results=pd.DataFrame(records)
    dest.mkdir(exist_ok=True,parents=True)
    def save(df,name):
        df.to_csv(dest/name,index=False,float_format='%.6f')
    save(daily,'journees.csv')
    save(between_days(daily),'entre-jours.csv')
    pairs=paired_groups(d)
    if len(pairs):save(pairs,'paires.csv')
    save(results,'effets.csv')
    cats=[]
    for period,group in periods(d):
        for lo,hi in [(0,1.5),(1.5,2.5),(2.5,3.5),(3.5,10.01)]:
            a=group[(group.climb>=lo)&(group.climb<hi)].copy()
            if a.empty:continue
            a['weight']=a.weight/a.groupby('day').weight.transform('sum')
            cats.append(dict(period=period,low=lo,high=hi,cases=len(a),days=a.day.nunique(),
                          wind=mean(a,'wind'),climb=mean(a,'climb'),ratio=mean(a,'ratio'),
                          parallel=mean(a,'parallel'),distance100=quantile(a,'horizontal100')))
    save(pd.DataFrame(cats),'classes.csv')
    if final:
        pred=predictions(d)
        save(pred,'prediction-2026.csv')
        print(pred.round(4).to_string(index=False))
    print(daily[['day','files','invalid','duplicates','eligible','used','clusters','climb_mean','wind_mean','ratio_mean','slope_parallel']].round(3).to_string(index=False))
    print(results.round(4).to_string(index=False))
    print(daily[['files','invalid','duplicates','fixes','turns','segments','eligible','used','clusters','flights_used']].sum())
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('--sortie',type=Path,default=Path('data/bilan'))
    p.add_argument('--validation',action='store_true')
    p.add_argument('--partiel',action='store_true')
    a=p.parse_args()
    summarize(a.source,a.sortie,a.validation,a.partiel)
