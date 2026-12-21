from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import json, csv, os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
Path('generated').mkdir(exist_ok=True)
fonts=Path(os.environ.get('LATO_DIR','/usr/share/fonts/truetype/artifacts/lato'))
r=list(csv.DictReader(open('resultats/synthese.csv')))
a=r[-1];peers=json.load(open('resultats/voisins.json'))
for n,k in [('L','400Regular'),('B','700Bold')]:
 pdfmetrics.registerFont(TTFont(n,str(fonts/f'Lato_{k}.ttf')))
W,H=A4
c=canvas.Canvas('generated/Chelan-thermal-drift.pdf',pagesize=A4)
c.setTitle('Reconstructing lower paraglider turns | Chelan 2025')
c.setAuthor('Bastien Périé')
ink='#113148';blue='#52697A';teal='#006F67';shade='#E9F5F2';rule='#D6E2E6';white='#FFFFFF'
def box(x,y,w,h,cl):
 c.setFillColor(HexColor(cl));c.rect(x,H-y-h,w,h,stroke=0,fill=1)
def t(x,y,s,size=10,f='L',color=ink,end=False):
 c.setFillColor(HexColor(color));c.setFont(f,size)
 if end:c.drawRightString(x,H-y,str(s))
 else:c.drawString(x,H-y,str(s))
def par(x,y,s,w=510,size=10.6,lead=14.1):
 line=''
 for z in s.split():
  n=(line+' '+z).strip()
  if pdfmetrics.stringWidth(n,'L',size)>w:
   t(x,y,line,size);y+=lead;line=z
  else:line=n
 t(x,y,line,size)
 return y
def v(k):return float(a[k])
def fmt(k):return f'{v(k):,.0f}'
box(0,0,W,126,ink);box(0,0,9,126,'#29BBA3')
t(40,31,'PARAGLIDING   /   FIELD STUDY                                           CHELAN, WASHINGTON   •   JUNE 2025',9,'B','#9CE6DB')
t(40,68,'Can wind help locate a lower turn?',26,'B',white)
t(40,95,'A retrospective test on six competition days at the 2025 US Open of Paragliding',12,'L',white)
for x,val,label in [(40,fmt('flights'),'tracklogs processed'),(210,fmt('n'),'climbs tested'),(381,fmt('wind_model')+' m','median horizontal error')]:
 t(x,164,val,23,'B',teal);t(x,181,label,10,'L',blue)
t(40,215,'Reconstructing a known position in the air',15,'B')
print('top',par(40,235,f"Within each detected climb, we kept the first turn centre as a reference and moved up 150–250 m (median {fmt('median_dz')} m). Using the higher turn and the next two, we estimated horizontal wind from GPS velocity circles. We then projected the higher centre upwind by the known height gap divided by the pilot’s climb rate plus an assumed 1.2 m/s sink rate."))
t(40,309,'MEDIAN DISTANCE TO THE LOWER CENTRE',9,'B',blue)
for y,key,label,col in [(332,'baseline','Directly below',blue),(358,'wind_model','Wind correction',teal)]:
 t(40,y,label,11,'B',col);width=312*v(key)/max(v('baseline'),v('wind_model'));box(154,y-11,width,12,col);t(551,y,fmt(key)+' m',12,'B',col,True)
t(40,386,f"Within 100 m of the reference  •  {v('baseline100'):.1f}% directly below   /   {v('model100'):.1f}% with wind correction",10.5,'B',ink)
box(40,403,514,1,rule)
for x,s in [(40,'June 2025'),(175,'Tracklogs'),(265,'Tests'),(403,'Directly below'),(550,'Wind correction')]:t(x,424,s,9,'B',blue,x!=40)
for j,row in enumerate(r[:-1]):
 y=444+j*18
 if j%2==0:box(37,y-12,520,17,'#F1F6F7')
 t(40,y,['22 Jun','23 Jun','24 Jun','25 Jun','26 Jun','28 Jun'][j],10,'B')
 for x,key in [(175,'flights'),(265,'n'),(403,'baseline'),(550,'wind_model')]:
  t(x,y,f"{float(row[key]):.0f}"+(' m' if x>265 else ''),10,'B' if x==550 else 'L',teal if x==550 else ink,True)
t(40,568,'Can nearby flights supply the wind estimate?',14,'B')
print('peer',par(40,587,f"In {peers['n']} tests, at least three other tracklogs had turns within 1 km, ±200 m vertically and ±2 minutes. Using only their wind estimates gave a median error of {peers['nearby']:.0f} m, versus {peers['model']:.0f} m with the target flight’s own wind and {peers['base']:.0f} m with no correction on this same subset.",size=10.4))
box(38,634,518,85,shade)
t(49,653,'What the test can establish',11,'B',teal)
print('lim',par(49,670,f"The target is a pilot’s earlier turn centre in the air. Ground triggers and ambient wind remain unverified. Only {fmt('flights_with_tests')} tracklogs met the climb criteria. Pilots shared lift and {float(r[0]['n'])/v('n'):.0%} of tests came from one day. The lower segment was used to select climbs and set the target altitude. This was an exploratory test on a single event.",493,10,13))
t(40,743,'Proposed replication with XContest',13,'B')
print('last',par(40,761,"Test a limited extract of Alpine cross-country flights across separate weather days. Retain time, position and altitude without names, and report only aggregate errors by terrain, wind and height band.",size=10.3,lead=13))
box(40,792,514,1,rule)
t(40,808,'Bastien Périé    /    Research proposal',9,'B',ink)
t(40,823,'Source: Outclimb competition archive on GitHub   •   Systematic sample by day   •   No raw tracks included',8.5,'L',teal)
c.linkURL('https://github.com/BarlowR/igc-comp-analysis-web/blob/07b2319741488b37aec524799429277b432e2ebe/src/archive-manifest.json',(40,12,250,29),relative=0)
c.save()
