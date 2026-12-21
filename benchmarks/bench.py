import os,sys,time,resource,statistics
from pathlib import Path
from multiprocessing import Pool
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import thermiques as th
import numpy as np
from math import floor
files=sorted(Path(sys.argv[1]).glob('*.igc'))
if not files: raise SystemExit('Dossier sans IGC')
folder=Path('artificial')
folder.mkdir(exist_ok=True)
for path in files:
 a=next(th.igc(path))
 print(path,len(a), round((a[-1,0]-a[0,0])/3600,3),a[:,3].min(),a[:,3].max())
 for y in range(floor(a[:,2].min())-1,floor(a[:,2].max())+2):
  for x in range(floor(a[:,1].min())-1,floor(a[:,1].max())+2):
   name=f"{'N' if y>=0 else 'S'}{abs(y):02}{'E' if x>=0 else 'W'}{abs(x):03}.HGT"
   target=folder/name
   if not target.exists():
    np.full((1201,1201),400 if y>0 else 0,dtype='>i2').tofile(target)
hgt=th.Hgt(folder)
def run(t):
 mode,path=t
 start=time.perf_counter()
 turns,features=th.analyze([path],terrain=hgt if mode==1 else None)
 return round(time.perf_counter()-start,4),len(turns),len([f for f in features if f["properties"]["couche"]=="centre_bas"]),len([f for f in features if f["properties"]["couche"]=="depart_modele"]),sum(len(f["geometry"]["coordinates"]) for f in features if f["properties"]["couche"]=="sensibilite"),resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
if __name__=="__main__":
 for mode in (0,1):
  inputs=[(mode,path) for path in files]
  print(mode,list(map(run,inputs)),flush=True)
  for n,times in [(1,5),(8,16)]:
   with Pool(n) as pool:
    pool.map(run,inputs*n,chunksize=1)
    start=time.perf_counter()
    res=pool.map(run,inputs*times,chunksize=1)
    elapsed=time.perf_counter()-start
    print("mode",mode,"n",n,"runs",len(res),"elapsed",elapsed,"s/flight",elapsed/len(res),"h/100k",elapsed/len(res)*100000/3600,"peakMiB wk",max(x[-1] for x in res)/1024,flush=True)
