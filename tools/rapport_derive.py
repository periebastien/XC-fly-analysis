"""Rapport en français à partir des seules tables agrégées de l’étude de Chelan."""
from pathlib import Path
import os,sys
import pandas as pd
import numpy as np
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'resultats/derive'
out=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'generated/derive-chelan.pdf'
out.parent.mkdir(exist_ok=True,parents=True)
font=Path(os.environ.get('LATO_DIR','/usr/share/fonts/truetype/artifacts/lato'))
for key,n in [('r','400Regular'),('b','700Bold')]:
    pdfmetrics.registerFont(TTFont(key,str(font/f'Lato_{n}.ttf')))
def read(f):return pd.read_csv(src/(f+'.csv'))
d=read('journees')
e=read('effets')
p=read('paires')
pred=read('prediction-2026')
cor=read('entre-jours')
dup=read('doublons').iloc[0]
def effect(period='2024-2026',spec='principal',var='parallel'):
    return e[(e.period==period)&(e.spec==spec)&(e.target==var)].iloc[0]
def fmt(x,n=0,sign=False):
    if pd.isna(x):return '—'
    return ('{:'+('+' if sign else '')+',.'+str(n)+'f}').format(x).replace(',',' ').replace('.',',').replace('-','−')
def fname(u):return u[8:10]+'/'+u[5:7]+'/'+u[:4]
main=effect()
weak=p.weak_horizontal100.mean()
strong=p.strong_horizontal100.mean()
fig=Canvas(str(out),pagesize=A4)
W,H=A4
ink='#102E44'
muted='#435F72'
green='#00776D'
light='#E5F4F0'
copper='#A84B25'
stripe='#F1F5F7'
white='#FFFFFF'
line='#CFDBDF'
fig.setTitle('Puissance et dérive en parapente à Chelan • 2024–2026')
fig.setAuthor('XC Fly Analysis')
def box(x,y,w,h,color):
    fig.setFillColor(HexColor(color))
    fig.rect(x,H-y-h,w,h,stroke=0,fill=1)
def txt(x,y,s,size=10,b=False,col=ink,right=False):
    fig.setFillColor(HexColor(col));fig.setFont('b' if b else 'r',size)
    (fig.drawRightString if right else fig.drawString)(x,H-y,str(s))
def par(x,y,s,w=514,size=11,lead=15,col=ink):
    row=''
    for word in s.split():
        trial=(row+' '+word).strip()
        if pdfmetrics.stringWidth(trial,'r',size)>w:
            txt(x,y,row,size,False,col);row=word;y+=lead
        else:row=trial
    txt(x,y,row,size,False,col)
    return y
def page(ix,label,title):
    box(0,0,W,7,green)
    txt(40,34,'XC FLY ANALYSIS     /     CHELAN, ÉTAT DE WASHINGTON',9,True,green)
    txt(555,34,label.upper(),9,True,muted,True)
    txt(40,78,title,23,True)
    box(40,799,515,.7,line)
    txt(40,819,'Juin 2024, 2025 et 2026     /     Étude rétrospective sur des vols de compétition',9,False,muted)
    txt(555,819,f'{ix}   /   3',9,True,green,True)
def title(y,s):txt(40,y,s,14,True)
def cap(y,s):txt(40,y,s,9,True,green)
def interval(r):return '['+fmt(r.low,3,True)+'  à  '+fmt(r.high,3,True)+']'
page(1,'Résultats','Les thermiques forts dérivent-ils moins ?')
print(par(40,107,"Quand ils montent plus vite, les pilotes se décalent moins pour gagner 100 m. À vent comparable, on ne décèle pas de ralentissement systématique de leurs spirales sous le vent."))
for x,value,name in [(40,d.files.sum(),'traces examinées'),(212,d.used.sum(),'séquences comparables'),(400,len(d),'journées étudiées')]:
    txt(x,174,fmt(value),23,True,green)
    txt(x,192,name,10,False,muted)
box(40,209,515,.6,line)
title(234,'Deux montées dans des conditions proches')
print(par(40,254,f"Pour former {fmt(p.pairs.sum())} paires, on a rapproché des groupes de spirales d’une même journée avec des vents, des altitudes et des horaires voisins. La montée diffère d’au moins 1 m/s. Chaque jour a le même poids. On moyenne les décalages calculés pour chaque séquence.",size=10.4,lead=14))
def bar(x,y,key,label,col,ext=1):
    m=max(p['weak_'+key].mean(),p['strong_'+key].mean())
    txt(x,y,label,10.5,True)
    for i,side in enumerate(['weak','strong']):
        val=p[side+'_'+key].mean()
        yy=y+22+i*23
        box(x,yy-9,152,10,stripe)
        box(x,yy-9,152*val/m,10,[muted,green][i])
        txt(x+227,yy,fmt(val,ext)+' '+col,10.5,True,[muted,green][i],True)
def legend(x,y,c,s):
    box(x,y-8,10,8,c);txt(x+16,y,s,10,True,c)
legend(40,312,muted,'Montée à '+fmt(p.weak_climb.mean(),2)+' m/s')
legend(304,312,green,'Montée à '+fmt(p.strong_climb.mean(),2)+' m/s')
bar(40,343,'parallel','Dérive par seconde','m/s',2)
bar(304,343,'horizontal100','Décalage pour 100 m gagnés','m',0)
print(par(40,422,f"Le vent moyen estimé est de {fmt(p.weak_wind.mean(),2)} m/s dans les deux groupes. Le décalage par 100 m diminue de {fmt(100*(1-strong/weak))} % dans le groupe qui monte le plus vite.",size=10.4,lead=14,col=muted))
box(40,459,515,120,light)
txt(54,481,'Après prise en compte du vent, de l’altitude, de l’heure et du secteur',11,True,green)
txt(54,512,fmt(main.effect,3,True)+' m/s',20,True)
txt(540,510,'Intervalle à 95 %   '+interval(main)+' m/s',10,True,muted,True)
interp="L’intervalle inclut zéro, donc les données ne permettent pas de conclure à un ralentissement systématique." if main.low<=0<=main.high else "Cette association moyenne reste observationnelle et ne permet pas de déduire le comportement du noyau thermique."
print(par(54,535,"C’est la variation estimée de la vitesse de dérive pour 1 m/s de montée supplémentaire. "+interp,485,10.5,14))
title(612,'Ce que le pilote peut en retenir')
print(par(40,635,"Si une spirale se décale de 3 m chaque seconde, gagner 100 m à +1 m/s la déplace de 300 m. À +3 m/s, le même gain prend trois fois moins de temps et le déplacement tombe à 100 m. Cet exemple illustre pourquoi les deux mesures doivent être séparées.",size=11))
title(712,'Limite de la mesure')
print(par(40,733,"Le GPS suit le pilote. Son recentrage, la trajectoire inclinée de la colonne et les mouvements de l’air peuvent tous déplacer le centre d’un tour. Le relief et la position réelle du déclencheur restent à étudier. Ces chiffres ne sont pas destinés à la navigation.",size=10.5,lead=14))
fig.showPage()
page(2,'Comparaison des journées','La montée varie d’une journée à l’autre')
lo=d.loc[d.climb_mean.idxmin()];hi=d.loc[d.climb_mean.idxmax()]
print(par(40,104,f"Sur les séquences comparables, la montée moyenne passe de {fmt(lo.climb_mean,2)} m/s le {fname(lo.day)} à {fmt(hi.climb_mean,2)} m/s le {fname(hi.day)}. Chaque groupe de spirales proches compte autant dans les moyennes du jour.",size=10.4,lead=14))
cols=[40,134,196,279,347,412,474,551]
box(37,137,521,34,ink)
for j,(x,a,b) in enumerate(zip(cols,['Date','Vols','Séq.','Montée','Vent','Dérive','Part','Décalage'],['juin','IGC','retenues','m/s','m/s','m/s','du vent','m / 100 m'])):
    txt(x,151,a,9.3,True,white,j>0);txt(x,164,b,8.5,False,white,j>0)
for i,r in enumerate(d.itertuples()):
    y=185+i*19
    if i%2==0:box(37,y-13,521,19,stripe)
    if i in (9,19):box(37,y-14,521,1,green)
    box(206,y-10,46*r.climb_mean/d.climb_mean.max(),11,'#B6E4D9')
    vals=[fname(r.day),fmt(r.files),fmt(r.used),fmt(r.climb_mean,2),fmt(r.wind_mean,2),fmt(r.parallel_mean,2),fmt(100*r.ratio_mean)+' %',fmt(r.distance100_median)]
    for j,(x,val) in enumerate(zip(cols,vals)):txt(x,y,val,9.6,j==3,green if j==3 else ink,j>0)
box(37,672,521,.7,line)
print(par(40,691,"La montée est le gain net du parapente. Le vent est estimé par au moins trois autres traces. La dérive mesure le déplacement moyen des centres dans le sens du vent. La part du vent est la moyenne des rapports calculés par séquence. La dernière colonne donne la médiane des décalages pour 100 m de gain.",size=10,lead=13.4,col=muted))
rho=cor[(cor.period=='2024-2026')&(cor.target=='ratio_mean')].rho.iloc[0]
print(par(40,757,f"Entre les 26 journées, la corrélation de rang entre montée moyenne et part du vent vaut {fmt(rho,2,True)}. Cette comparaison mélange les conditions météo et les parcours. Le test principal compare les montées au sein de chaque journée.",size=10,lead=13))
fig.showPage()
page(3,'Contrôles','La vérification sur les sept jours de 2026')
print(par(40,105,"Les coefficients des deux modèles sont estimés sur les 19 journées de 2024 et 2025. Les 7 journées de 2026 servent à mesurer leur erreur absolue moyenne sur la dérive en m/s.",size=10.8))
box(40,145,515,77,light)
for x,val,label in [(55,pred.base_mae.mean(),'Sans la vitesse de montée'),(309,pred.climb_mae.mean(),'Avec la vitesse de montée')]:
    txt(x,169,label,10.5,True,green);txt(x,200,fmt(val,3)+' m/s',20,True)
print(par(40,248,f"L’ajout du taux de montée et de son interaction avec la vitesse du vent modifie l’erreur moyenne de {fmt(-pred.gain_ms.mean(),4,True)} m/s. Le modèle enrichi fait mieux sur {sum(pred.gain_ms>0)} journées sur 7. Le vent provient des vols voisins de la journée étudiée.",size=10.5,lead=14))
title(318,'Variation de la dérive pour +1 m/s en montée')
for x,s in [(40,'Sélection'),(287,'Séquences'),(385,'Effet (m/s)'),(552,'Intervalle à 95 %')]:txt(x,342,s,9.5,True,muted,x!=40)
for i,(label,r) in enumerate([('2024 et 2025',effect('2024-2025')),('2026',effect('2026')),('Trois saisons',main),('Voisins à 250 m ou plus',effect(spec='hors_250m'))]):
    y=364+i*22
    if i%2==0:box(37,y-15,521,22,stripe)
    for x,s in [(40,label),(287,fmt(r.cases)),(385,fmt(r.effect,3,True)),(552,interval(r))]:txt(x,y,s,10.4,i==2,green if i==2 else ink,x!=40)
print(par(40,461,f"On observe un ralentissement sur {int(main.days-main.positive_days)} journées sur {int(main.days)}. Écarter les voisins les plus proches accentue ce signal, mais l’intervalle inclut encore zéro sur les trois saisons. Les intervalles reposent sur 2 000 rééchantillonnages des dates et des groupes de spirales.",size=10.3,lead=14,col=muted))
title(527,'Sélection des observations')
print(par(40,548,f"Les {fmt(d.files.sum())} fichiers sont lisibles. Après retrait de {fmt(d.duplicates.sum())} doublons stricts, il reste {fmt(d.fixes.sum())} positions valides. Le détecteur retient {fmt(d.eligible.sum())} montées d’au moins quatre tours. Pour {fmt(d.peer_missing.sum())} séquences, moins de trois autres traces donnent un vent de référence. Pour {fmt(d.weak_wind.sum())} autres, le vent estimé est inférieur à 2 m/s.",size=10.4,lead=14))
print(par(40,623,"Pour chaque séquence, la dérive est la pente médiane entre les centres des tours. Le vent est calculé dans un rayon de 1 km, à ±200 m d’altitude et ±120 secondes, en excluant la trace cible. Des pilotes dans le même thermique peuvent encore influencer cette estimation.",size=10.4,lead=14))
print(par(40,680,f"Un contrôle supplémentaire écarte {fmt(dup.additional_exclusions)} fichiers qui partagent au moins trois tours avec un autre vol enregistré. Après recalcul du vent et des groupes, l’effet reste proche de zéro à {fmt(dup.effect,3,True)} m/s pour 1 m/s de montée supplémentaire.",size=10.4,lead=14))
for y,name,url in [(751,'Données • Archive de compétition Outclimb, six compétitions à Chelan','https://github.com/BarlowR/igc-comp-analysis-web/blob/07b2319741488b37aec524799429277b432e2ebe/src/archive-manifest.json'),(772,'Méthode et résultats agrégés • periebastien / XC-fly-analysis','https://github.com/periebastien/XC-fly-analysis')]:
    txt(40,y,name,9.6,True,green);fig.linkURL(url,(40,H-y-4,525,H-y+11),relative=0)
fig.save()
