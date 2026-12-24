# Entrances, plots and per-building facts from the municipal layers (527 addresses, 524 parcels, 513 record, 682 listed, 772 permits, 570 yard bike racks).
import os
from lib import *
W0=os.path.expanduser('~/Documents/GitHub/tel-aviv-3d/.audit/work/wt/entrances/')
import re,time
T0=time.time(); B=load(); G=Grid(); 
DUP=json.load(open(D+'dups.json')); DS={a for a,_ in DUP}
for b in B:
    if b['i'] not in DS: G.add(b['lo'],b['hi'],b['i'])
FA={}
if os.path.exists(D+'plots.pkl'):
    from facts import facts; FA=facts(B,G)
A=json.load(open(D+'527.json')); RD=roads(); NM=M['streets']
STOP={'רחוב','שדרות','שד','דרך','סמטת','הרב','דר','פרופ','אלוף','רבי','ככר','כיכר','סמ','השופט','אדמור','רב','האלוף'}
def tok(s): return {t.replace('י','').replace('ו','') for t in re.sub(r"[\"'״׳\-–.,()/]",' ',s or '').split() if t not in STOP and len(t)>1}
TK={i+1:tok(n) for i,n in enumerate(NM)}
ROAD=[]; RG=Grid(40)  # segments: ax ay bx by hw name drivable
DRV={'motorway','trunk','primary','secondary','tertiary','residential','unclassified','living_street','service','busway','motorway_link','trunk_link','primary_link','secondary_link','tertiary_link'}
nmi={n:i+1 for i,n in enumerate(NM)}
for r in RD:
    if r['flags']&4 or r['cls'] in('motorway','steps'): continue
    p=r['p']; ni=nmi.get(r['name'],0)
    for i in range(len(p)-1): ROAD.append((*p[i],*p[i+1],r['w']/2,ni,r['cls'] in DRV,r['cls'])); RG.add(np.minimum(p[i],p[i+1])-r['w']/2,np.maximum(p[i],p[i+1])+r['w']/2,len(ROAD)-1)
RA=np.array([q[:7] for q in ROAD],float)
def nearseg(x,y,r):
    ids=np.fromiter(RG.near(x,y,r),int)
    if not len(ids): return None
    S=RA[ids]; a=S[:,:2]; d=S[:,2:4]-a; L=np.maximum(np.hypot(*d.T),1e-6); t=d/L[:,None]; u=np.clip(((np.array([x,y])-a)*t).sum(1),0,L); q=a+t*u[:,None]; return ids,S,t,q,np.hypot(*(q-[x,y]).T)
def gap(x,y,r=12): # to the nearest drivable asphalt edge
    N=nearseg(x,y,r)
    if N is None: return 99
    ids,S,t,q,e=N; m=S[:,6]>0; return float((e-S[:,4])[m].min()) if m.any() else 99
def inb(x,y,skip=-1):
    for k in G.near(x,y):
        b=B[k]
        if k!=skip and b['h']>2 and b['lo'][0]<=x<=b['hi'][0] and b['lo'][1]<=y<=b['hi'][1] and inside(b['p'],x,y): return k
    return -1
CW={0:3.4,1:3.0,2:4.4,3:3.4,4:3.4,5:3.9,6:1.6,7:5.0}
def cells(L,b):
    c=CW.get(b['style'],3.4); return max(1,math.floor(L/3.2)) if b['style']==6 else max(1,math.floor(L/c+.35))
SH=collections.defaultdict(list)
for x,y,n,k,bi in json.load(open(W+'shops.json')): SH[bi].append((x,y))
def exposed(b):
    if 'ex' in b: return b['ex']
    P,T,L,N=edges(b['p']); m=P+T*L[:,None]/2; b['E']=(P,T,L,N,m)
    b['ex']=np.array([L[i]>1.6 and inb(*(m[i]+N[i]*.9),b['i'])<0 for i in range(len(L))]); return b['ex']
per=collections.defaultdict(list); C=collections.Counter()
for a in A:
    x,y=XY(a['geometry']); q=a['attributes']; n=q['ms_bayit']
    if not n or n>=2000: C['no number']+=1; continue
    h=[k for k in G.near(x,y,12) if B[k]['h']>2.4 and B[k]['style'] not in(8,9,10,11)]
    if not h: C['no building near']+=1; continue
    hit=[k for k in h if inside(B[k]['p'],x,y)]
    if hit: k=max(hit,key=lambda k:B[k]['h'])
    else:
        d={k:segd(B[k]['p'],x,y)[0].min() for k in h}; k=min(d,key=d.get)
        if d[k]>12: C['no building near']+=1; continue
    per[k].append((x,y,n,(q['knisa'] or '').strip(),q['t_rechov'],q['ms_zavit']))
print('addressed buildings',len(per),C,round(time.time()-T0)); DO={}; WHY=collections.Counter(); STR={}; EXTRA=[]
def street(x,y,name,zav):
    tk=tok(name); N=nearseg(x,y,60)
    if N is None: return None
    ids,S,t,q,e=N; g=e-S[:,4]; mt=np.array([len(tk&TK.get(int(k),set())) for k in S[:,5]]); par=np.ones(len(ids))
    if zav is not None: z=math.radians(zav); par=np.abs(t@[math.cos(z),math.sin(z)])
    svc=np.array([ROAD[i][7] in('service','footway','path','cycleway','track','pedestrian') for i in ids])
    if mt.max()>0:
        m=np.where(mt==mt.max())[0]; i=m[np.argmin(g[m]+6*(1-par[m]))]; return q[i],int(S[i,5]),'name'
    s=g+30*(1-par)+svc*6; i=int(s.argmin()); return (q[i],0,'angle') if s[i]<38 else None
for k,L_ in per.items():
    b=B[k]; ex=exposed(b); P,T,L,N,Mi=b['E']; used=set(); out=[]
    seen=set(); L2=[]
    for r in sorted(L_,key=lambda r:(r[2],r[3])):
        if (r[2],r[3],r[4]) not in seen: seen.add((r[2],r[3],r[4])); L2.append(r)
    sp=SH.get(k,[])
    for x,y,n,kn,st,z in L2[:8]:
        s=street(x,y,st,z); best=None
        for i in range(len(L)):
            if not ex[i] or L[i]<2.2: continue
            nc=cells(L[i],b); cu=L[i]/nc
            if s: 
                v=s[0]-Mi[i]; dv=math.hypot(*v); f=float(N[i]@v)/max(dv,.1)
                if f<.25 and dv>1: continue
                base=(1-f)*9+dv*.25
            else: base=0
            for c in range(nc):
                if (i,c) in used: continue
                w=P[i]+T[i]*(c+.5)*cu; sc=base+math.hypot(w[0]-x,w[1]-y)
                if sp: sc-=.5*min(6,min(math.hypot(w[0]-a,w[1]-c2) for a,c2 in sp)) 
                if best and sc>=best[0]: continue
                if inb(*(w+N[i]*1.1),k)>=0 or inb(*(w+N[i]*2.2),k)>=0: continue
                if gap(w[0]+N[i][0],w[1]+N[i][1])<.3: sc+=6
                if not best or sc<best[0]: best=(sc,i,c)
        if not best: WHY['no free wall']+=1; continue
        _,i,c=best; WHY[s[2] if s else 'nearest wall']+=1; used.add((i,c)); si=s[1] if s else 0
        if not si:
            if st not in STR: STR[st]=len(EXTRA); EXTRA.append(st)
            si=30000+STR[st]
        out.append((i,c,n,kn,si))
    if out: DO[k]=out
print('with address',len(DO)); nb=0
for b in B: # no address of its own: a door on the free wall nearest a street, without a number plate
    k=b['i']
    if k in DO or b['flags']&8 or b['style']>7 or b['h']<2.6 or abs(area(b['p']))<55: continue
    ex=exposed(b); P,T,L,N,Mi=b['E']; best=None
    for i in range(len(L)):
        if not ex[i] or L[i]<2.6: continue
        w=Mi[i]+N[i]*1.5; S=nearseg(*w,45); g=float((S[4]-S[1][:,4]).min()) if S is not None else 60
        if inb(*w,k)>=0 or g<.3: continue
        sc=g-min(6,L[i])*.4
        if not best or sc<best[0]: best=(sc,i)
    if best: DO[k]=[(best[1],cells(L[best[1]],b)//2,0,'',0)]; nb+=1
print('doors without address',nb); # mapped entrances (OpenStreetMap): the nearest door of that building moves to where the entrance really is
OS=json.load(open(D+'osm.json'))['elements']; SN=collections.Counter(); fixed=set()
for e in OS:
    if e['type']!='node' or e['tags'].get('entrance') not in('yes','main','staircase','entrance','home'): continue
    x,y=(e['lon']-LON0)*KX,(e['lat']-LAT0)*KY; c=[(segd(B[k]['p'],x,y)[0].min(),k) for k in G.near(x,y,3) if B[k]['h']>2.6 and not B[k]['flags']&8 and B[k]['style']<8]
    if not c or min(c)[0]>2.5: SN['not on a building of the record']+=1; continue
    k=min(c)[1]; b=B[k]; ex=exposed(b); P,T,L,N,Mi=b['E']; ds,u=segd(b['p'],x,y); o=[i for i in range(len(L)) if ex[i] and L[i]>=2.2 and ds[i]<2.5]
    if not o: SN['no free wall']+=1; continue
    i=min(o,key=lambda i:ds[i]); nc=cells(L[i],b); q=min(nc-1,int(u[i]/(L[i]/nc))); dl=DO.get(k,[])
    if any(d[0]==i and d[1]==q for d in dl): SN['already right']+=1; fixed.add((k,i,q)); continue
    hn=re.sub(r'\D','',e['tags'].get('addr:housenumber','')); w=lambda d:P[d[0]]+T[d[0]]*(d[1]+.5)*L[d[0]]/cells(L[d[0]],b)
    cand=[j for j,d in enumerate(dl) if (k,d[0],d[1]) not in fixed and (not hn or str(d[2])==hn)]
    if cand:
        j=min(cand,key=lambda j:math.hypot(*(w(dl[j])-[x,y]))); dl[j]=(i,q,*dl[j][2:]); SN['moved']+=1
    elif len(dl)<8: dl.append((i,q,0,'',0)); SN['added']+=1
    DO[k]=dl; fixed.add((k,i,q))
print('OSM entrances',dict(SN)); print('buildings with doors',len(DO),'doors',sum(map(len,DO.values())),WHY,round(time.time()-T0))
import pickle; pickle.dump((DO,EXTRA),open(D+'doors.pkl','wb'))

# ---- pack: facts, doors, plots, street names not on the road map, names of listed houses
import gzip
if not FA: sys.exit('first pass done: run plots.py, then this again')
PL,_,_=pickle.load(open(D+'plots.pkl','rb')); FA={k:d for k,d in FA.items() if d['f'] or d['s']!=255}
f1=b''.join(struct.pack('<IHBB',k,d['f'],d['s'],max(0,d['y'])) for k,d in sorted(FA.items()))
LET=' אבגדהוזחטיכלמנסעפצקרשת'; f2=b''; nd=0
for k in sorted(DO):
    for i,c,n,kn,si in DO[k]:
        if c>250: continue
        f2+=struct.pack('<IHBBHH',k,i,c,max(0,LET.find(kn[:1])) if kn else 0,n,si); nd+=1
f3=[]; npt=0
for _,p,ty,cov in PL:
    o=np.round(p[0]*4); q=np.round((p-o/4)*20)
    if abs(q).max()>32000: continue
    f3.append(struct.pack('<hhH',int(o[0]),int(o[1]),len(p))+b''.join(struct.pack('<hhh',int(a[0]),int(a[1]),t) for a,t in zip(q,ty))); npt+=len(p)
raw=struct.pack('<IIII',len(FA),nd,len(f3),npt)+f1+f2+b''.join(f3); O=D+'../../../wt/entrances/'
open(O+'entrances.bin','wb').write(gzip.compress(raw,9)); BR=[]
for e in OS:
    t=e['tags'].get('barrier')
    if e['type']=='way' and t in('fence','wall','hedge','retaining_wall','guard_rail'):
        try: hgt=float(re.sub('[^0-9.]','',e['tags'].get('height','')) or 0)
        except ValueError: hgt=0
        BR.append([{'fence':0,'wall':1,'hedge':2,'retaining_wall':3,'guard_rail':4}[t],hgt]+[round(v,1) for g in e['geometry'] for v in((g['lon']-LON0)*KX,(g['lat']-LAT0)*KY)])
RP=[[round((e['lon']-LON0)*KX,1),round((e['lat']-LAT0)*KY,1)] for e in OS if e['type']=='node' and e['tags'].get('amenity')=='parking_entrance']
print('barriers',len(BR),'garage entrances',len(RP)); json.dump(dict(dups=DUP,barriers=BR,ramps=RP,streets=EXTRA,names={k:d['n'] for k,d in FA.items() if d['n']}),open(O+'entrances.json','w'),ensure_ascii=False,separators=(',',':'))
print('raw',len(raw),'gz',os.path.getsize(O+'entrances.bin'),'plots',len(f3),npt)
