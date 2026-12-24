"""Packs furniture.bin: python furniture_pack.py <src dir> <site dir>

Lamp poles, the wires between electric company poles, point items and playgrounds. <src dir> is what
furniture_download.py wrote; <site dir> holds meta.json and buildings.b64.txt and receives furniture.bin.
Coordinates are metres from the map's origin in steps of 20 cm.
"""
import base64, gzip, json, math, os, re, struct, sys
from collections import Counter, defaultdict

import numpy as np

SRC, SITE = sys.argv[1], sys.argv[2]
KX,KY=94314.51572617308,110950.0
def P(n):
    r=[]
    for x in json.load(open(os.path.join(SRC, f'{n}.json'))):
        g=x.get('geometry') or {}
        try: a,b=float(g['x']),float(g['y'])
        except Exception: continue
        if a!=a or b!=b: continue
        r.append(((a-34.7935)*KX,(b-32.0875)*KY,x['attributes']))
    return r
Q=5 # 20 cm steps
def q(v): return max(-32768,min(32767,round(v*Q)))
inb=lambda x,y: abs(x)<6500 and abs(y)<6500
# ---------------------------------------------------------------- poles
KT={'מרובע':0,'דקורטיבי':1,'קוני':2,'בתוך קיר':3,'חח"י ברזל':4,'חח"י עץ':5,'עץ':6,'מתומן':7,'חח"י בטון':8,'חח"י טרפז':8,'גבוה':9,'בטון':10}
poles=[]; seen=set()
for x,y,t in P(543):
    k=KT.get(t['t_sug']); 
    if k is None or not inb(x,y): continue   # 'control board', unknown, no type: not a pole we can draw
    n=t['ms_panasim']; n=1 if n is None else n
    if n>=15 and k==3: n=15 # a site record, not one pole with 500 lamps: drawn as one light
    key=(q(x),q(y),k)
    if key in seen: continue
    seen.add(key); poles.append([x,y,k,min(15,n)])
print('poles',len(poles))
poles.sort(key=lambda p:(math.floor(p[0]/64),math.floor(p[1]/64)))
# ---------------------------------------------------------------- electric company wires, pole to pole (a rule, not a record)
def buildings():
    b = open(os.path.join(SITE, 'buildings.b64.txt'), 'rb').read()
    b = base64.b64decode(b)
    b = gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b
    n, m = struct.unpack('<II', b[:8]); step = 1 / json.load(open(os.path.join(SITE, 'meta.json')))['q']
    c = np.frombuffer(b, '<i2', m * 2, 8 + 12 * n).reshape(-1, 2) * step; out = []; o = 0
    for i in range(n):
        h, _, k = struct.unpack('<HHH', b[8 + i * 12:14 + i * 12]); out.append(dict(h=h / 10, p=c[o:o + k])); o += k
    return out
B=buildings()
G=defaultdict(list)
for b in B:
    if b['h']<6: continue
    p=b['p']; 
    for i in range(len(p)):
        a,c=p[i],p[(i+1)%len(p)]
        for gx in range(int(min(a[0],c[0])//40),int(max(a[0],c[0])//40)+1):
            for gy in range(int(min(a[1],c[1])//40),int(max(a[1],c[1])//40)+1): G[gx,gy].append((a[0],a[1],c[0],c[1]))
def cross(ax,ay,bx,by):
    o=lambda px,py,qx,qy,rx,ry:(qx-px)*(ry-py)-(qy-py)*(rx-px)
    for gx in range(int(min(ax,bx)//40),int(max(ax,bx)//40)+1):
        for gy in range(int(min(ay,by)//40),int(max(ay,by)//40)+1):
            for x1,y1,x2,y2 in G[gx,gy]:
                if o(ax,ay,bx,by,x1,y1)*o(ax,ay,bx,by,x2,y2)<0 and o(x1,y1,x2,y2,ax,ay)*o(x1,y1,x2,y2,bx,by)<0: return True
    return False
I=[i for i,p in enumerate(poles) if p[2] in (4,5,8)]; H=defaultdict(list)
for i in I: H[int(poles[i][0]//50),int(poles[i][1]//50)].append(i)
C=[]
for i in I:
    x,y=poles[i][:2]
    for gx in range(int(x//50)-1,int(x//50)+2):
        for gy in range(int(y//50)-1,int(y//50)+2):
            for j in H[gx,gy]:
                if j>i:
                    d=math.hypot(poles[j][0]-x,poles[j][1]-y)
                    if 12<d<46: C.append((d,i,j))
C.sort(); E=defaultdict(list); wires=[]
for d,i,j in C:
    ok=True
    for a,b in ((i,j),(j,i)):
        u=math.atan2(poles[b][1]-poles[a][1],poles[b][0]-poles[a][0])
        if len(E[a])>=2 or any(abs((u-v+math.pi)%(2*math.pi)-math.pi)<1.75 for v in E[a]): ok=False
    if not ok or cross(*poles[i][:2],*poles[j][:2]): continue
    E[i].append(math.atan2(poles[j][1]-poles[i][1],poles[j][0]-poles[i][0])); E[j].append(math.atan2(poles[i][1]-poles[j][1],poles[i][0]-poles[j][0])); wires.append((i,j))
print('IEC poles',len(I),'spans',len(wires))
# ---------------------------------------------------------------- point items: kind, x, y, parameter
KIND=dict(hydrant=0,hydrantT=1,hydrantUnder=2,board=3,glass=4,pack=5,textile=6,solar=7,elec=8,carton=9,blue=10,orange=11,battery=12,sunken=13,fountain=14,moto=15,scooter=16,bikeshare=17,taxi=18,junction=19,loading=20,camera=21,wc=22,repair=23,tennis=24,compost=25,cats=26,charge=27,volley=28,gym=29,play=30,bench=31,bin=32,rack=33,post=34,ticket=35,stop=36,yield_=37,picnic=38,flag=39,dogbin=40,bookcase=41,bollard=42,vending=43,dogpark=44,garden=45,pitchT=46,pitchB=47,pitchF=48,toilet=49,column=50,cage=51,kiosk=52)
it=[]; add=lambda k,x,y,v=0: inb(x,y) and it.append((KIND[k],x,y,int(v)))
for x,y,t in P(673): add({'עילי':'hydrant','אמריקאי':'hydrant','עילי T':'hydrantT'}.get(t['t_sug'],'hydrantUnder'),x,y)
for x,y,t in P(841): add('board',x,y,1 if (t['mikum'] or '')=='רחוב' else 0)
R={'מתקן זכוכית (מונף)':'glass','מתקן אריזות (מונף)':'pack','מתקן טקסטיל':'textile','מתקן אריזות (סולארי)':'solar','מתקן אשפה (סולארי)':'solar','מתקן אלקטרוניקה':'elec','מתקן אלקטרוניקה (חבית+סוללות)':'elec','מתקן אלקטרוניקה (מתקן רחוב)':'elec','קרטוניה':'carton','מיכלון / מיכל כחול (מרכז מחזור)':'blue','מיכל לאיסוף נייר':'blue','מיכלון / מיכל כתום (מרכז מחזור)':'orange','מיכל לאיסוף אריזות':'orange','מיכל לאיסוף סוללות':'battery'}
for x,y,t in P(787): add(R[t['t_sug']],x,y,min(3,t['ms_mechalim'] or 1))
for x,y,t in P(665): add('sunken',x,y,t['nefach_kob'] or 5)
def near(L,x,y,d): return any(abs(a-x)<d and abs(b-y)<d and math.hypot(a-x,b-y)<d for a,b in L)
F=[(x,y) for x,y,t in P(994)]
for x,y,t in P(994): add('fountain',x,y,1 if 'חדש' in (t['TYPE'] or '') else 0)
for x,y,t in P(951): add('moto',x,y,min(255,t['ms_mekomot'] or 8))
for x,y,t in P(860):
    n=[float(v) for v in re.findall(r'\d+(?:\.\d+)?',t['cell_size'] or '')]; a,b=(n+[2.5,1.5])[:2] if len(n)>=2 else (2.5,1.5); add('scooter',x,y,(1 if t['location']=='מסעה' else 0)+2*min(15,round(max(a,b)*2))+32*min(7,round(min(a,b)*2)))
sb=[]
for x,y,t in P(835):
    if near(sb,x,y,6): continue
    sb.append((x,y)); add('bikeshare',x,y)
for x,y,t in P(691): add('taxi',x,y,int(re.sub(r'\D','',str(t['hanayot'] or '')) or 2)%256)
for x,y,t in P(547): t['sw_pail']==1 and add('junction',x,y)
for x,y,t in P(449): add('loading',x,y)
for n in (476,949):
    for x,y,t in P(n): add('camera',x,y,1 if 'רמזור' in (t['sug'] or '') else 0)
for x,y,t in P(662): (t['gorem_metapel'] or '')=='JCD' and add('toilet',x,y)   # the street toilets; the others are rooms inside buildings
for x,y,t in P(446): add('repair',x,y)
for x,y,t in P(466): add('tennis',x,y,t['Kamut'] or 1)
for x,y,t in P(966): add('compost',x,y)
for x,y,t in P(800): add('cats',x,y)
for x,y,t in P(420): 'כדורעף' in t['facility_sport'] and add('volley',x,y)
for x,y,t in P(834): add('gym',x,y)
for x,y,t in P(943):
    f=t['facility_sport'] or ''; k='pitchT' if 'טניס' in f else 'pitchF' if f=='מגרש כדורגל' else 'pitchB' if 'כדורסל' in f else None
    if k: add(k,x,y)
for x,y,t in P(586): add('dogpark',x,y)
for x,y,t in P(961): add('garden',x,y)
PL=[('מתקן משולב מברזל',0),('מתקן משולב מעץ',1),('נדנדת קן',2),('נדנדת קפיצים|גלשן רוח',3),('עלה ורד|נדנדת קורה',4),('סלים|נדנדת לוח|סל קטן',5),('קרוסל',6),('פירמידה|רשת טיפוס|איקס מיקס',7),('סולם|מקבילים|הליכת ידיים|חבל טיפוס',8),('שווי משקל|שיווי|מסלול טיפוס|בולי עץ|מדרכי',9),('בית בובות|אוהל|פלסטיק',10),('מכונית|קטר|טלפון|הגאים|מחפרון',11),('אומגה',12),('חול|משפך|קסילופון|תופים|מוזיקאל|מנהרת',13)]
pl=[]
for x,y,t in P(696):
    m=0
    for r,b in PL:
        if re.search(r,t['misc'] or ''): m|=1<<b
    if inb(x,y): pl.append((x,y,m))
O=json.load(open(os.path.join(SRC, 'osm.json')))['elements']
def pt(e):
    if 'lat' in e: return (e['lon']-34.7935)*KX,(e['lat']-32.0875)*KY
    g=[(p['lon'],p['lat']) for p in e.get('geometry') or [] if p]; 
    if not g:
        for m in e.get('members',[]): g+=[(p['lon'],p['lat']) for p in m.get('geometry') or [] if p]
    if not g: return None
    return (sum(a for a,b in g)/len(g)-34.7935)*KX,(sum(b for a,b in g)/len(g)-32.0875)*KY
seenf=list(F)
for e in O:
    t=e['tags']; p=pt(e)
    if not p: continue
    x,y=p; a=t.get('amenity'); cap=int(re.sub(r'\D','',t.get('capacity','')) or 0)%200
    if a=='bench': add('bench',x,y,1 if t.get('backrest')=='no' else 0)
    elif a=='waste_basket': add('dogbin' if 'dog' in t.get('waste','') else 'bin',x,y)
    elif a=='bicycle_parking' and t.get('covered')!='yes' and 'node'==e['type']: add('rack',x,y,min(24,cap or 6))
    elif a=='drinking_water' and not near(seenf,x,y,15): seenf.append((x,y)); add('fountain',x,y,1)
    elif a=='post_box': add('post',x,y)
    elif a=='vending_machine': add({'parking_tickets':'ticket','excrement_bags':'dogbin'}.get(t.get('vending'),'vending'),x,y) if t.get('vending') in ('parking_tickets','excrement_bags','drinks') else None
    elif a=='public_bookcase': add('bookcase',x,y)
    elif t.get('leisure')=='picnic_table': add('picnic',x,y)
    elif t.get('man_made')=='flagpole': add('flag',x,y)
    elif t.get('barrier')=='bollard' and e['type']=='node': add('bollard',x,y)
    elif t.get('highway')=='stop': add('stop',x,y)
    elif t.get('highway')=='give_way': add('yield_',x,y)
for x,y,t in P(493): add('bench',x,y,2)
RC=[(x,y) for x,y,t in P(787)]
for e in O:
    t=e['tags']; p=pt(e)
    if not p: continue
    if t.get('advertising')=='column': add('column',*p)
    if t.get('amenity')=='recycling' and t.get('recycling:plastic_bottles')=='yes' and t.get('recycling:glass_bottles')!='yes' and not near(RC,p[0],p[1],8): add('cage',*p)
for e in json.load(open(os.path.join(SRC, 'osm2.json')))['elements']:
    if e['tags'].get('shop')=='kiosk' and 'lat' in e: add('kiosk',*pt(e))
c=Counter(k for k,*_ in it); print({n:c[i] for n,i in KIND.items() if c[i]},'total',len(it),'playgrounds',len(pl))
b=struct.pack('<4sIIII',b'FUR1',len(poles),len(wires),len(it),len(pl))
pa=np.array([[q(p[0]),q(p[1])] for p in poles],'<i2'); b+=pa.tobytes()+bytes(p[2]|p[3]<<4 for p in poles); b+=b'\0'*(-len(b)%4)
b+=np.array(wires,'<u2').tobytes()
it.sort(key=lambda p:p[0]); b+=np.array([[q(p[1]),q(p[2])] for p in it],'<i2').tobytes()+bytes(p[0] for p in it)+bytes(min(255,p[3]) for p in it); b+=b'\0'*(-len(b)%4)
b+=np.array([[q(p[0]),q(p[1])] for p in pl],'<i2').tobytes()+np.array([p[2] for p in pl],'<u2').tobytes()
open(os.path.join(SITE, 'furniture.bin'), 'wb').write(b); print(len(b))
