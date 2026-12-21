"""Extraction locale pour l'étude de dérive. N'enregistre aucune donnée dans Git."""
import argparse
from multiprocessing import Pool
from pathlib import Path
import hashlib
import json
import numpy as np
from thermiques import igc, fragments, detect, episodes

def extract(item):
    path,dst=item
    try:
        raw=next(igc(path))
        clean=raw[np.r_[True,np.diff(raw[:,0])!=0]]
        unique=hashlib.sha256(np.round(clean[:,:3],7).tobytes()).hexdigest()
        turns=[]
        ne=0
        for frag in fragments(clean):
            for group in detect(frag,0):
                for run in episodes(group):
                    ne+=1
                    for t in run:t['thermique']=ne
                for t in group:
                    turns.append([t[k] for k in ('ts','lon','lat','altitude_m','u','v','montee_ms','duree_s','residu_ms')]+[t['thermique'] or 0])
        entry=dict(fixes=len(raw),unique_seconds=len(clean),digest=unique,turns=turns,episodes=ne,
                   seconds=float(np.clip(np.diff(clean[:,0]),0,5).sum()),
                   start=float(clean[0,0]%86400))
    except (ValueError,IndexError,ArithmeticError) as e:
        entry=dict(error=type(e).__name__)
    tmp=dst.with_suffix('.tmp')
    tmp.write_text(json.dumps(entry,separators=(',',':'),allow_nan=False))
    tmp.rename(dst)
    return entry.get('episodes',0)

def pending(raw,dest):
    dest.mkdir(exist_ok=True,parents=True)
    for path in sorted(raw.glob('????-??-??_*.igc')):
        dst=dest/(path.stem+'.json')
        if not dst.exists():yield path,dst

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dossier',type=Path)
    parser.add_argument('--sortie',type=Path,default=Path('observations'))
    parser.add_argument('--processus',type=int,default=4)
    args=parser.parse_args()
    with Pool(args.processus) as pool:
        out=list(pool.imap_unordered(extract,pending(args.dossier,args.sortie)))
    print(len(out),'fichiers traités,',sum(out),'segments candidats')
