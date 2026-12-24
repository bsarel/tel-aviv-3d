"""What the small structures of the city are, and where rows of benches go: python furniture_places.py <work dir>

Writes huts.pkl (record number -> kiosk, sub, guard, toilet, lean or hut, with the reason) and seats.json, both read by
furniture_sculptures.py. Expects in <work dir>: site/ (the published data files), base.py (reads them), ref/kinds/
(business register layer 925 joined to buildings, OpenStreetMap uses), ref/strays/osm_all.pkl (OpenStreetMap
buildings), ref/survey_centre/ and ref/furniture/ (OpenStreetMap extracts, layer 662).
"""
import sys,os,json,pickle,collections,re; ROOT=os.path.abspath(sys.argv[1]); os.chdir(ROOT); sys.path.insert(0,ROOT)
import base; base.W=ROOT+'/site/'
from base import *
def ar(p): return abs(np.dot(p[:,0],np.roll(p[:,1],1))-np.dot(p[:,1],np.roll(p[:,0],1)))/2
FIXF='site/fixes.json'
def load():
    B=buildings(); F=json.load(open(FIXF))
    for b in B: b['drop']=False; b['fk']=None
    for i in F['drop']: B[i]['drop']=True
    for r in F['fix']:
        i,k,h,fl,st=r[:5]; o=r[5] if len(r)>5 else None; b=B[i]; b['h']=h/10; b['floors']=fl; b['fk']=F['kinds'][k]
        if st>=0: b['style']=st
        if o and o.get('p') and len(o['p'])==2*len(b['p']): b['p']=np.array(o['p'],float).reshape(-1,2)
    for b in B:
        p=b['p']; b['lo'],b['hi']=(p.min(0),p.max(0)) if len(p) else (np.zeros(2),np.zeros(2)); b['c']=p.mean(0) if len(p) else np.zeros(2); b['A']=ar(p) if len(p)>2 else 0
    return B
CELL=40
class Grid:
    def __init__(s,B):
        s.B=B; s.G={}
        for b in B:
            if b['drop'] or not b['A']: continue
            for gx in range(int(b['lo'][0]//CELL),int(b['hi'][0]//CELL)+1):
                for gy in range(int(b['lo'][1]//CELL),int(b['hi'][1]//CELL)+1): s.G.setdefault((gx,gy),[]).append(b['i'])
    def near(s,x,y,r):
        o=set()
        for gx in range(int((x-r)//CELL),int((x+r)//CELL)+1):
            for gy in range(int((y-r)//CELL),int((y+r)//CELL)+1): o.update(s.G.get((gx,gy),[]))
        return o
    def at(s,x,y,r=0): # containing building, or the nearest wall within r
        best=(r+1e-9,None)
        for i in s.near(x,y,r):
            p=s.B[i]['p']
            if inside(p,x,y): return i,0.0
            d=wdist(p,x,y)
            if d<best[0]: best=(d,i)
        return best[1],best[0]
def inside(p,x,y):
    a=p; b=np.roll(p,1,0); m=(a[:,1]>y)!=(b[:,1]>y)
    if not m.any(): return False
    a,b=a[m],b[m]; return bool(np.sum(x<(b[:,0]-a[:,0])*(y-a[:,1])/(b[:,1]-a[:,1])+a[:,0])%2)
def wdist(p,x,y):
    a=p; d=np.roll(p,-1,0)-a; q=np.array([x,y])-a; t=np.clip((q*d).sum(1)/np.maximum((d*d).sum(1),1e-9),0,1); return float(np.hypot(*(q-d*t[:,None]).T).min())
def ll(x,y): return (float(x)-34.7935)*94314.5157,(float(y)-32.0875)*110950
def feats(f):
    d=json.load(open(f)); return d['features'] if isinstance(d,dict) else d
B=load(); G=Grid(B)
from collections import Counter
import pickle
J=pickle.load(open('ref/kinds/j925.pkl','rb'))
def els(f): 
    d=json.load(open(f)); return d['elements'] if isinstance(d,dict) else d
KX,KY=94314.51572617308,110950.0; P={}
for f in ('ref/kinds/osm_use.json','ref/survey_centre/osm.json','ref/survey_centre/osm2.json','ref/furniture/osm2.json','ref/furniture/osm.json'):
    for e in els(f):
        t=e.get('tags') or {}; g=e.get('center') or e
        if 'lat' not in g or not any(k in t for k in('shop','amenity','power','tourism','leisure')): continue
        P[(e['type'],e['id'])]=((g['lon']-34.7935)*KX,(g['lat']-32.0875)*KY,t)
FOOD=[(x,y,t) for x,y,t in P.values() if t.get('shop')=='kiosk' or t.get('amenity') in('cafe','fast_food','bar','ice_cream','restaurant','juice_bar') or t.get('shop') in('coffee','newsagent','lottery','flowers')]
PW=[(x,y,t) for x,y,t in P.values() if t.get('power') in('substation','transformer')]
# roads with names; boulevards (שדרות), distance to the drawn asphalt
import struct,base64,gzip
from collections import defaultdict
W='site/'; r=base64.b64decode(open(W+'roads.b64.txt','rb').read()); r=gzip.decompress(r) if r[:2]==b'\x1f\x8b' else r
M=json.load(open(W+'meta.json')); n,m=struct.unpack('<II',r[:8]); C=np.frombuffer(r,'<i2',m*2,8+12*n).reshape(-1,2)/M['q']; RD=[]; o=0
for i in range(n):
    c,w,l,ly,fl,nm,k=struct.unpack('<BBBbHHH',r[8+i*12:18+i*12]); RD.append((c,w/4,ly,fl,M['streets'][nm-1] if nm else '',C[o:o+k])); o+=k
SG=defaultdict(list)
for c,w,ly,fl,nm,p in RD:
    for a,b in zip(p[:-1],p[1:]):
        for gx in range(int((min(a[0],b[0])-30)//40),int((max(a[0],b[0])+30)//40)+1):
            for gy in range(int((min(a[1],b[1])-30)//40),int((max(a[1],b[1])+30)//40)+1): SG[gx,gy].append((c,w,nm,a,b))
def segd(x,y,a,b):
    d=b-a; L=d@d; t=0 if L==0 else max(0,min(1,((x-a[0])*d[0]+(y-a[1])*d[1])/L)); q=a+d*t; return math.hypot(x-q[0],y-q[1]),q-np.array([x,y]),d
RC=M['roadClasses']
def median(x,y): # between the two carriageways of one boulevard
    best=defaultdict(list)
    for c,w,nm,a,b in SG.get((int(x//40),int(y//40)),[]):
        if not nm.startswith('שד') or RC[c] in('footway','cycleway','path','pedestrian','steps','service'): continue
        d,v,u=segd(x,y,a,b)
        if d<28: best[nm].append(v)
    for nm,V in best.items():
        for i in range(len(V)):
            for j in range(i):
                if V[i]@V[j]<-.8*np.linalg.norm(V[i])*np.linalg.norm(V[j]): return nm
    return ''
def drive(x,y): return min([segd(x,y,a,b)[0]-w/2 for c,w,nm,a,b in SG.get((int(x//40),int(y//40)),[]) if RC[c] not in('footway','cycleway','path','pedestrian','steps')] or [99])
AK=[(a['k'],a.get('n') or '',np.array(a['r'][0]).reshape(-1,2)) for a in json.load(open(W+'areas.json')) if a['k'] in('park','garden_tlv','plaza','garden','parking','playground','village_green','pitch','dog_park')]
AB=[(p.min(0),p.max(0)) for k,nm,p in AK]
def areas(x,y): return [(AK[i][0],AK[i][1]) for i,(l,h) in enumerate(AB) if l[0]<=x<=h[0] and l[1]<=y<=h[1] and inside(AK[i][2],x,y)]
O=pickle.load(open('ref/strays/osm_all.pkl','rb')); FX=json.load(open('site/fixes.json')); KJ=json.load(open('site/kinds.json'))
F=[(x,y,t) for x,y,t in FOOD]; FA=np.array([[f[0],f[1]] for f in F])
SC=[(x,y,t) for x,y,t in P.values() if t.get('amenity') in('school','kindergarten','hospital','parking','police','embassy','university') ]; SA=np.array([[f[0],f[1]] for f in SC])
OT={}
for oid,cc,A,tg,ts,p in O:
    if A<=90 and tg.get('building'):
        i,d=G.at(cc[0],cc[1],1.5)
        if i is not None and i not in OT: OT[i]=tg
TL=np.array([[(f['geometry']['x']-34.7935)*KX,(f['geometry']['y']-32.0875)*KY] for f in json.load(open('ref/furniture/gis/662.json')) if f.get('geometry') and (f['attributes'].get('gorem_metapel') or '')=='JCD'])
def dpoly(p,x,y): return 0 if inside(p,x,y) else wdist(p,x,y)
def touch(b): # stands against a bigger house
    for i in G.near(*b['c'],14):
        q=B[i]
        if i!=b['i'] and q['A']>45 and min(dpoly(q['p'],*v) for v in b['p'])<.6: return True
    return False
out={}; why={}
C0=Counter()
for b in B:
    if b['drop'] or not 2<b['A']<90 or b['h']>7: continue
    i=b['i']; x,y=b['c']; reg=' '.join(J.get(i,{})); st=b['style']; t=None; w=None; osm=OT.get(i,{}); md=median(x,y)
    d=np.hypot(FA[:,0]-x,FA[:,1]-y) if len(FA) else [99]; nf=[k for k in np.where(np.hypot(FA[:,0]-x,FA[:,1]-y)<16)[0] if dpoly(b['p'],F[k][0],F[k][1])<2.5]
    att=touch(b)
    if re.search('קיוסק|הפיס|מזנונ|מיצים',reg) and not att: t,w='kiosk','register'
    elif osm.get('building')=='kiosk' or osm.get('shop')=='kiosk': t,w='kiosk','osm'
    elif nf and not att and (md or any(a[0] in('park','garden','garden_tlv','plaza') for a in areas(x,y)) or F[nf[0]][2].get('shop')=='kiosk'): t,w='kiosk','osm node'
    elif md and (re.search('קפה',reg) or not att and b['A']>=8 and np.hypot(FA[:,0]-x,FA[:,1]-y).min()<9): t,w='kiosk','register' if 'קפה' in reg else 'osm node beside it'
    elif len(TL) and np.hypot(TL[:,0]-x,TL[:,1]-y).min()<3.5 and b['A']<20 and not att: t,w='toilet','city layer 662'
    elif osm.get('amenity')=='toilets': t,w='toilet','osm'
    elif not att and re.search('חדר טרנס',reg) and b['A']<90 and len(J[i])==1: t,w='sub','register'
    elif osm.get('building')=='guardhouse': t,w='guard','osm'
    elif re.search('מגרש חניה בתשלום',reg) and b['A']<20: t,w='guard','register'
    elif st==8 and b['A']<45:
        if att: t,w='lean','stands against a house'
        else:
            dr=drive(x,y); ns=len(SA) and np.hypot(SA[:,0]-x,SA[:,1]-y).min()
            if b['A']<=10 and dr<9 and (ns<60 or 'parking' in [a[0] for a in areas(x,y)]): t,w='guard','rule: under 10 m2, near a road, by a school, hospital or car park'
            else: t,w='hut','not known'
    if t and i in {f[0] for f in FX['fix'] if False}: pass
    if t: out[i]=t; why[i]=w; C0[t,w]+=1
print(C0.most_common()); print(len(out))
K=[(i,why[i]) for i in out if out[i]=='kiosk']; print(len(K))
for i,w in sorted(K,key=lambda q:(B[q[0]]['c'][0])):
    b=B[i]; x,y=b['c']; nf=[F[k][2].get('name') for k in np.where(np.hypot(FA[:,0]-x,FA[:,1]-y)<16)[0] if dpoly(b['p'],F[k][0],F[k][1])<2.5]; print(i,round(x),round(y),'st',b['style'],'A',round(b['A']),'h',b['h'],'n',len(b['p']),w,median(x,y),nf[:2],[a[1] or a[0] for a in areas(x,y)][:2])
pickle.dump((out,why),open('ref/furniture/huts.pkl','wb'))

from collections import defaultdict
print('toilets',[(i,why[i],[round(float(v)) for v in B[i]['c']],round(B[i]['A']),len(B[i]['p'])) for i in out if out[i]=='toilet']); print(TL.round().tolist())
print('drums',Counter(out[i] for i in out if len(B[i]['p'])>=8))

# ---------------- benches
BL=['רוטשילד','דוד בן גוריון','ח"ן','נורדאו','בן ציון']
OB=np.array([[(e['lon']-34.7935)*KX,(e['lat']-32.0875)*KY] for e in json.load(open('ref/furniture/osm.json'))['elements'] if e['tags'].get('amenity')=='bench' and 'lat' in e])
out=[]; st=Counter(); SQ=[]
def near(x,y,cl,r,skip=None):
    m=99
    for c,w,nm,a,b in SG.get((int(x//40),int(y//40)),[]):
        if RC[c] in cl:
            d=segd(x,y,a,b)[0]
            if d<m: m=d
    return m
for c,w,ly,fl,nm,p in RD:
    if RC[c] not in('footway','pedestrian','path','living_street') or ly: continue
    s0=0; k=0
    for a,b in zip(p[:-1],p[1:]):
        L=math.hypot(*(b-a)); 
        if L<.5: continue
        t=(b-a)/L; s=s0
        while s<L:
            q=a+t*s; md=median(*q); md=md if any(n in md for n in BL) else ''
            if md and abs(t@[1,0])>=0:
                # along the boulevard only, not the crossings
                rd=[segd(q[0],q[1],e,f)[2] for cc,ww,n2,e,f in SG.get((int(q[0]//40),int(q[1]//40)),[]) if n2==md and RC[cc] not in('footway','cycleway','path','pedestrian','steps')]
                if rd and max(abs(t@(v/np.hypot(*v))) for v in rd if np.hypot(*v)>0)>.94:
                    sd=1 if k%2 else -1; n=np.array([-t[1],t[0]])*sd; o=q+n*(max(w,2.4)/2+.55)
                    if drive(*o)>1.6 and near(*o,('cycleway',),9)>1.5 and near(*o,('footway','path','pedestrian'),9)>1.3 and (not len(out) or min(math.hypot(o[0]-z[0],o[1]-z[1]) for z in out)>4.5) and np.hypot(OB[:,0]-o[0],OB[:,1]-o[1]).min()>2.5:
                        out.append((float(o[0]),float(o[1]),math.degrees(math.atan2(-n[0],n[1])),0)); st[md]+=1
                    k+=1
            s+=7
        s0=s-L
# a boulevard whose walk is not mapped: along the line half way between its carriageways
for c,w,ly,fl,nm,p in RD:
    if 'נורדאו' not in nm or not nm.startswith('שד') or RC[c] in('footway','cycleway','path','pedestrian','steps','service'): continue
    s0=0
    for a,b in zip(p[:-1],p[1:]):
        L=math.hypot(*(b-a)); 
        if L<1: continue
        t=(b-a)/L; s=s0
        while s<L:
            q=a+t*s; best=None
            for cc,ww,n2,e,f in SG.get((int(q[0]//40),int(q[1]//40)),[]):
                if n2!=nm: continue
                d,v,u=segd(q[0],q[1],e,f)
                if 9<d<30 and abs(v@t)<.3*d and (t[0]*v[1]-t[1]*v[0])>0 and (best is None or d<best[0]): best=(d,v)
            if best:
                m=q+best[1]/2; kk=int(s/8)%2*2-1; n=np.array([-t[1],t[0]])*kk; o=m+n*2.3
                if drive(*o)>1.6 and near(*o,('cycleway',),9)>1.5 and near(*o,('footway','path','pedestrian'),9)>1.3 and (not len(out) or min(math.hypot(o[0]-z[0],o[1]-z[1]) for z in out)>5): out.append((float(o[0]),float(o[1]),math.degrees(math.atan2(-n[0],n[1])),0)); st[nm]+=1
            s+=8
        s0=s-L
nb=len(out)
for k,nm,p in AK:
    if k!='plaza' or not nm: continue   # named squares only
    A=ar(p); 
    if A<250 or A>30000 or not(-3400<p[:,0].mean()<3600 and -5800<p[:,1].mean()<5000): continue
    P=p if (p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1)).sum()>0 else p[::-1]; got=0
    for a,b in zip(P,np.roll(P,-1,0)):
        L=math.hypot(*(b-a)); 
        if L<8: continue
        t=(b-a)/L; n=np.array([-t[1],t[0]])
        for s in np.arange(4,L-3,11):
            if got>=8: break
            o=a+t*s+n*1.7
            if not inside(p,*o) or drive(*o)<1.8 or near(*o,('cycleway',),9)<1.6 or np.hypot(OB[:,0]-o[0],OB[:,1]-o[1]).min()<9: continue
            if G.at(o[0],o[1],1.2)[0] is not None or (out and min(math.hypot(o[0]-z[0],o[1]-z[1]) for z in out)<6): continue
            out.append((float(o[0]),float(o[1]),math.degrees(math.atan2(n[0],-n[1])),1)); got+=1
    if got: SQ.append((nm,got))
nq=len(out)
PK=[(l,h,p) for (k,nm,p),(l,h) in zip(AK,AB) if k in('park','garden') and ar(p)>600]
def inpark(x,y): return any(l[0]<=x<=h[0] and l[1]<=y<=h[1] and inside(p,x,y) for l,h,p in PK)
GO=defaultdict(list)
for q in out: GO[int(q[0]//10),int(q[1]//10)].append(q)
def close(o,r): return any(math.hypot(o[0]-q[0],o[1]-q[1])<r for i in range(-1,2) for j in range(-1,2) for q in GO.get((int(o[0]//10)+i,int(o[1]//10)+j),[]))
for c,w,ly,fl,nm,p in RD:
    if RC[c] not in('footway','path','pedestrian') or ly or not(-4800<p[0][0]<5000 and -6000<p[0][1]<6000): continue
    s0=14; k=0
    for a,b in zip(p[:-1],p[1:]):
        L=math.hypot(*(b-a))
        if L<.5: continue
        t=(b-a)/L; s=s0
        while s<L:
            q=a+t*s; sd=1 if k%2 else -1; n=np.array([-t[1],t[0]])*sd; o=q+n*(max(w,1.8)/2+.6); k+=1
            if inpark(*o) and drive(*o)>3 and near(*o,('cycleway',),9)>1.6 and near(*o,('footway','path','pedestrian'),9)>1.3 and not close(o,9.5) and np.hypot(OB[:,0]-o[0],OB[:,1]-o[1]).min()>12 and G.at(o[0],o[1],1.2)[0] is None:
                z=(float(o[0]),float(o[1]),math.degrees(math.atan2(-n[0],n[1])),2); out.append(z); GO[int(z[0]//10),int(z[1]//10)].append(z)
            s+=45
        s0=s-L
print('parks',len(out)-nq); print(nb,dict(st)); print(nq-nb,len(SQ),SQ[:20])
json.dump([round(v*10) if j<2 else round(v)%360 for q in out for j,v in enumerate(q[:3])],open('ref/furniture/seats.json','w'))
