"""Analyse des fichiers IGC locaux, classés par journée de vol. Aucun appel réseau."""
from pathlib import Path
from multiprocessing import Pool
import argparse, hashlib, json, re
import numpy as np
import thermiques as th

BASE=Path(__file__).parent

def run(item):
    path,day,idx=item
    key=f't{day}_{idx:04d}'
    a=next(th.igc(path))
    digest=hashlib.sha256(np.round(a[:,:3],7).tobytes()).hexdigest()
    turns,_=th.analyze([path])
    obj=dict(id=key,day=str(day),turns=turns,nfix=len(a),digest=digest,start=float(a[0,0]%86400),
             duration=a[-1,0]-a[0,0],step=float(np.median(np.diff(a[:,0]))))
    (BASE/'observations'/(key+'.json')).write_text(json.dumps(obj,allow_nan=False))
    return len(turns)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dossier',type=Path)
    parser.add_argument('--processus',type=int,default=4)
    args=parser.parse_args()
    jobs=[]
    for d,folder in enumerate(sorted(p for p in args.dossier.iterdir() if p.is_dir()),1):
        for i,p in enumerate(sorted(p for p in folder.iterdir() if p.suffix.lower()=='.igc')):
            jobs.append((p,d,i))
    if not jobs:parser.error('Prévoir un sous-dossier par journée, contenant les IGC')
    dst=BASE/'observations'
    if dst.exists() and any(dst.iterdir()):parser.error('Déplacer le dossier observations existant avant une nouvelle analyse.')
    dst.mkdir(exist_ok=True)
    with Pool(args.processus) as pool:
        counts=pool.map(run,jobs,chunksize=1)
    print(len(jobs),'fichiers et',sum(counts),'tours')
