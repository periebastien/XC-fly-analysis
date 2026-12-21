import sys,csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from thermiques import *
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from matplotlib.lines import Line2D
path=Path(sys.argv[1])
a=next(igc(path))
turns=[q for q in analyze([path])[0] if q['thermique']==1]
assert len(turns)==5, 'Ce graphique est réservé au vol de référence de Bassano.'
(ROOT/'generated').mkdir(exist_ok=True)
fig=plt.figure(figsize=(10.2,6.1),facecolor='#f6f7f3')
dark='#102f3c';teal='#007c76';orange='#be4a20'
plt.rcParams.update(dict(text_color=dark) if False else {'text.color':dark,'axes.labelcolor':dark,'xtick.color':dark,'ytick.color':dark,'font.family':'DejaVu Sans'})
def txt(x,y,s,size=11,weight='normal',color=dark):
 fig.text(x,y,s,fontsize=size,weight=weight,color=color)
txt(.055,.923,'BASSANO DEL GRAPPA    /    26 SEPT. 2019    /    13 H 51 UTC',10,'bold',teal)
txt(.055,.849,'Cinq tours dans la même ascendance',23,'bold')
ax=fig.add_axes([.09,.18,.47,.605])
origin=np.array([float(turns[0]['lon']),float(turns[0]['lat'])])
scale=np.array([M*np.cos(np.radians(origin[1])),M])
c=np.array([([float(q['lon']),float(q['lat'])]-origin)*scale for q in turns])
for i,q in enumerate(turns):
 pts=(a[(a[:,0]>=float(q['debut']))&(a[:,0]<=float(q['fin'])),1:3]-origin)*scale
 ax.plot(*pts.T,color=teal,alpha=.4+i*.13,lw=1.85)
ax.plot(*c.T,marker='o',ms=6,lw=1.75,color=orange,mec='white',zorder=10)
for i,(x,y) in enumerate(c):
 dx,dy=[(6,-12),(-16,3),(7,-5),(-15,5),(6,3)][i]
 ax.annotate(str(i+1),(x,y),xytext=(dx,dy),textcoords='offset points',weight='bold',color=orange)
ax.set_aspect('equal',adjustable='datalim')
ax.set_xlim(-151,96)
ax.set_ylim(-80,235)
ax.set_xlabel('Est (m)',fontsize=10);ax.set_ylabel('Nord (m)',fontsize=10)
ax.set_axisbelow(True);ax.grid(color='#e1e9e9',lw=.8);ax.tick_params(labelsize=9,length=0,pad=5)
for s in ax.spines.values():s.set_visible(False)
ax.legend([Line2D([],[],color=teal,lw=2),Line2D([],[],color=orange,lw=1.8,marker='o')],['Trace GPS','Centres estimés'],loc='upper left',ncol=2,fontsize=9,frameon=False)
txt(.6,.726,'+194 m',22,'bold')
txt(.6,.684,'en 3 min 10 s, soit +1,02 m/s',11)
txt(.6,.566,'7,1 km/h',22,'bold',teal)
txt(.6,.524,'Vent estimé par les vitesses GPS',11)
txt(.6,.405,'3,3 km/h',22,'bold',orange)
txt(.6,.363,'Dérive entre le premier et le dernier centre',10.4)
txt(.6,.255,'Le pilote peut se recentrer à chaque tour.\nLa dérive seule donne ici une autre\nestimation du vent.',10.6)
txt(.055,.046,'Trace publique du projet igc-xc-score   /   flat-xcontest-8.01.igc     •     Calculs exploratoires, sans mesure du vent de référence.',9,color='#44606a')
fig.savefig(ROOT/'generated'/'spirales-bassano.png',dpi=155)
