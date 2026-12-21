"""Aggregate V1/V2 on their shared observations, and V2 wind-profile diagnostics."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from statistiques import choose, effects, periods, paired_groups, predictions

KEYS=['day','flight','t','x','y','z','nturn']
def load(path):
    return pd.concat([pd.read_csv(p) for p in sorted(path.glob('????-??-??.csv'))],ignore_index=True)
def compare(v1,v2,dest):
    old,new=load(v1),load(v2)
    if len(old)!=len(new):raise ValueError('Different inventories')
    if not np.allclose(old[KEYS[1:]],new[KEYS[1:]]) or not old.day.equals(new.day):
        raise ValueError('Different sequences or order')
    dest.mkdir(exist_ok=True,parents=True)
    records=[]; pairs=[]; preds=[]
    def record(data,label):
        for period,g in periods(data):
            records.extend(effects(g,period,label))
        pa=paired_groups(data)
        pa['spec']=label
        pairs.append(pa)
        pr=predictions(data)
        pr['spec']=label
        preds.append(pr)
    for method in ['local','outer']:
        a,b=choose(old,method),choose(new,method)
        shared=a.index.intersection(b.index)
        for label,d in [('v1_shared',a.loc[shared].copy()),('v2_shared',b.loc[shared].copy())]:
            d['weight']=1/d.groupby(['day','cluster']).climb.transform('size')
            record(d,label+'_'+method)
        if method=='local':
            record(choose(new[new.local_coverage>=.999999]),'v2_complete')
            record(choose(new[new.local_confidence>=.5]),'v2_high_confidence')
    diag=[]
    for day,g in new.groupby('day'):
        valid=g[g.local_u.notna()]
        strong=valid[np.hypot(valid.local_u,valid.local_v)>=2]
        diag.append(dict(day=day,eligible=len(g),total_turns=int(g.nturn.sum()),turns_with_wind=int(g.local_turns_ref.sum()),
                         coverage_episodes=len(valid),complete_episodes=int((g.local_coverage>=.999999).sum()),
                         used=len(strong),mean_window_s=valid.local_window.mean(),
                         mean_interpolated=valid.local_interpolated.mean(),
                         mean_confidence=valid.local_confidence.mean(),jump_fraction=valid.local_jump.mean(),
                         jump_known_turns=int(valid.local_jump_known.sum()),
                         median_abs_speed_change=valid.local_speed_change.abs().median(),
                         median_direction_change_deg=valid.local_direction_change_deg.median(),
                         pct_direction_change_30deg=100*(valid.local_direction_change_deg>=30).mean()))
    for name,df in [('comparaison-effets',pd.DataFrame(records)),('comparaison-paires',pd.concat(pairs)),
                    ('comparaison-prediction',pd.concat(preds)),('profil-vent',pd.DataFrame(diag))]:
        df.to_csv(dest/(name+'.csv'),index=False,float_format='%.6f')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('v1',type=Path);p.add_argument('v2',type=Path);p.add_argument('dest',type=Path)
    a=p.parse_args();compare(a.v1,a.v2,a.dest)
