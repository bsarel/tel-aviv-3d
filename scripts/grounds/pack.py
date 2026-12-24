import sys; sys.path.insert(0,'ref/grounds')
from bld import *; from judge import *; import pickle,struct,base64,colorsys
O=osm(); AR=json.load(open('wt/grounds/areas.json')); J={}; drop=set(); log=collections.Counter()
ring=lambda a:[(a['r'][0][i],a['r'][0][i+1]) for i in range(0,len(a['r'][0]),2)]
R1=lambda v:round(float(v),1)
def lift(c,s=1.45,v=1.45): # the aerial is dull and dark: colour as the eye sees it (kept inside what court paint looks like)
    h,S,V=colorsys.rgb_to_hsv(*[min(1,k*g/255) for k,g in zip(c,(1.16,1.0,.90))]); S=min(.68,S*s if S>.10 else S*.8); V=max(.22,min(.72,V*v)); return int(''.join('%02x'%round(k*255) for k in colorsys.hsv_to_rgb(h,S,V)),16)
def pts(b,us,vs,off=0): return [(b[0]+b[2]*u*(b[4]+off)-b[3]*v*(b[5]+off),b[1]+b[3]*u*(b[4]+off)+b[2]*v*(b[5]+off)) for u in us for v in vs]
def col(P):
    s=[]
    for x,y in P:
        q=np.asarray(crop(x-.6,y-.6,x+.6,y+.6)).reshape(-1,3).mean(0)
        if 20<q.sum()<740: s.append(q)
    return np.median(s,0) if len(s)>len(P)*.4 else None
DEF={'tennis':((62,112,150),(66,120,92)),'basket':((66,116,106),(130,72,66)),'turf':((44,86,50),(44,86,50)),'sand':((206,184,140),(206,184,140))}
# ---- courts. type 1 football 2 basketball 3 tennis 4 handball/multi 5 track 7 plain 8 sand + net 9 skate
P=pickle.load(open(G+'pitch.pkl','rb')); F=[]; can=[]; seen_polys=[]
def court(t,cx,cy,ux,uy,hl,hw,ci,co): F.append([t,R1(cx),R1(cy),round(math.degrees(math.atan2(uy,ux)),1),R1(hl),R1(hw),ci,co])
def slab(q,c): F.append([0]+[[R1(v) for p in q for v in p],c])
Tr=[q for i,q in enumerate(P) if q['l']=='track' and i in(0,345)]
for q in Tr:
    b=q['b']; F.append([5,R1(b[0]),R1(b[1]),round(math.degrees(math.atan2(b[3],b[2])),1),42.2,36.5,0xffffff,6 if q['b'][1]>2500 else 8]); log['track']+=1; print('track',b[:2],b[4]*2,b[5]*2)
bloom=(-3011,-3964)
for i,q in enumerate(P):
    if q['t']!='way' or i in NONE or q['l']=='track' or math.dist(q['b'][:2],bloom)<30: continue
    if i in(634,635): continue # tennis courts mapped across the goal line of the university pitch: the aerial shows turf
    b=q['b']; L,Wd=b[4]*2,b[5]*2; s=q['sport'] or ''; outside=sum(q['col'])>740 or sum(q['col'])<6
    ov=[j for j,v in over(q['r']).items() if v>.4 and B[j]['a']>300]
    if ov and i not in CANOPY: log['court under a building']+=1; continue
    if any(math.dist(b[:2],z[:2])<6 and abs(z[2]*z[3]-L*Wd)<.4*L*Wd for z in seen_polys): log['double']+=1; continue
    seen_polys.append((b[0],b[1],L,Wd))
    if i in SKATE or 'skat' in s or s in('cycling',): slab(q['r'],0xa9a69e if i not in(343,344,360) else lift(q['col'])); log['skate']+=1; continue
    if s in('bowls','baseball','equestrian','free_flying','boules','athletics','chess','table_tennis'): log['left '+s]+=1; continue
    if i in SAND or 'beach' in s: court(8,b[0],b[1],b[2],b[3],b[4],b[5],0xd9c49a,0xd9c49a); log['sand']+=1; continue
    turf=i in TURF or ('soccer' in s and i not in HARD and (Wd>42 or outside and s=='soccer')) or (outside and not s and Wd>42)
    ci=col(pts(b,(-.6,-.35,.35,.6),(-.5,-.2,.2,.5))); 
    if turf:
        v=max(.8,min(1.2,sum(ci)/190)) if ci is not None else 1; c=sum(int(k*v)<<q for k,q in((68,16),(108,8),(52,0)))
        if len(q['r'])>5 and i==336: slab(q['r'],c)
        court(1,b[0],b[1],b[2],b[3],b[4],b[5],c,c); log['turf']+=1; continue
    ten=s in('tennis','paddle_tennis') or i in TENNIS
    if ten:
        # how many courts lie side by side, each about 17 m wide and 33 m long
        if Wd>=29: n,ax=max(1,round(L/17.5)),0 # courts across the long side
        elif L>52: n,ax=max(1,round(L/17.5)),0
        else: n,ax=1,1
        if i==470: n,ax=6,0
        ci=col(pts(b,(-.25,.25),(-.3,.3))) if n==1 else ci
        if n==1:
            hl,hw=max(b[4],17.0),max(b[5],8.0); co=col(pts((b[0],b[1],b[2],b[3],14.6,7.2),(-1,1),(-1,-.5,0,.5,1))+pts((b[0],b[1],b[2],b[3],12,7.1),(-.6,-.2,.2,.6),(-1,1)))
            court(3,b[0],b[1],b[2],b[3],hl,hw,lift(ci) if ci is not None else 0x3f78a8,lift(co) if co is not None else 0x3f8060)
        else:
            co=col(pts(b,(-.93,.93),(-.9,-.4,0,.4,.9))); w=L/n
            for k in range(n):
                o=-b[4]+w*(k+.5); x,y=b[0]+b[2]*o,b[1]+b[3]*o; c=col(pts((x,y,-b[3],b[2],9,4),(-.7,.7),(-.6,.6)))
                court(3,x,y,-b[3],b[2],b[5],w/2,lift(c) if c is not None else 0x3f78a8,lift(co) if co is not None else 0x3f8060)
        log['tennis']+=n; tone=None
    else:
        two=L>=34 and Wd>=26 and i!=398; co=col(pts(b,(-.95,.95),(-.7,-.2,.2,.7)))
        A=lift(ci) if ci is not None else [0x4d8f7a,0x4a7fae,0xa55a50,0x8a8d8c][i%4]; Bc=lift(co) if co is not None else [0xa8584d,0x4d8f7a,0x4a7fae,0x9a9c9a][i%4]
        t=4 if ('soccer' in s or 'handball' in s or i in HARD) and not two else 2
        if i in ART: A,Bc={251:(0xe3b06a,0xe6e2da),339:(0xd9913d,0x4b86c4),291:(0xc8564e,0xd9c46a),142:(0xd98a45,0x4f6fb5),58:(0xb06e4b,0x9ba09c)}[i]
        if two:
            for k in(-1,1): court(t,b[0]+b[2]*b[4]/2*k,b[1]+b[3]*b[4]/2*k,-b[3],b[2],b[5],b[4]/2,A,Bc)
            log['basketball']+=2
        else: court(t,b[0],b[1],b[2],b[3],b[4],b[5],A,Bc); log['basketball' if t==2 else 'multi']+=1
    if i in CANOPY and not [1 for j,v in over(q['r']).items() if v>.4]: can.append([R1(b[0]),R1(b[1]),round(math.degrees(math.atan2(b[3],b[2])),1),R1(b[4]+.6),R1(b[5]+.6),['white','blue','solar','rainbow'].index(CANOPY[i])]); log['canopy']+=1
for i in(107,94,163,91): # drawn as houses until now
    for j,v in over(P[i]['r']).items():
        if v>.4: drop.add(j); b=P[i]['b']; can.append([R1(b[0]),R1(b[1]),round(math.degrees(math.atan2(b[3],b[2])),1),R1(b[4]+.6),R1(b[5]+.6),1 if CANOPY[i]=='blue' else 0]); log['canopy']+=1; break
N=pickle.load(open(G+'newc.pkl','rb'))
for k in NEWC:
    x,y,l,w,a,_,c=N[k]; u,v=math.cos(math.radians(a)),math.sin(math.radians(a)); l,w=l+1,w+1; A=lift(c); Bc=0x8f8a86 if k%3 else 0x9a625a
    if any(z<8 for z in (math.dist((x,y),q[:2]) for q in seen_polys)) or max(list(over(rect(x,y,l,w,a)).values())+[0])>.25: continue
    if k==34:
        for e in(-1,1): court(2,x+u*l/4*e,y+v*l/4*e,-v,u,w/2,l/4,A,Bc)
    else: court(2 if l/w>1.15 or l<26 else 4,x,y,u,v,l/2,w/2,A,Bc)
    log['courts not in OSM']+=1
for k,t in NEWR.items():
    x,y,l,w,a=N[k][:5]
    if max(list(over(rect(x,y,l,w,a)).values())+[0])<.25: can.append([R1(x),R1(y),round(a,1),R1(l/2),R1(w/2),t]); log['canopy']+=1
slab(rect(1156.7,-3110,52,36,-88),0xd8d2c2) # pale square, Edith Wolfson park
J['flat']=F; J['canopy']=can
# ---- cemeteries
C=pickle.load(open(G+'cem.pkl','rb')); J['cem']=[]
ROW={(2686,4638):(2.37,177.9,0),(3146,4712):(2.66,177.2,1),(709,-1795):(2.33,33.1,0),(-2220,-1324):(2.0,160,0),(1049,-1698):(2.45,4.4,0),(-3987,-4060):(2.18,162,0),(-4539,-5665):(2.8,165,2),(-4614,-5783):(3.93,42.5,3),(-4542,-5922):(3.4,42,3),(-4534,-5808):(2.81,52.1,2),(-4559,-5859):(3.2,52,3),(-4643,-5831):(2.9,62,2),(-1294,-4371):(3.14,11.3,2),(-2102,-5521):(2.99,169.2,2)}
SKIP=[(-2165,-4463),(-2224,34),(451,412),(-3674,-3932),(-4572,-6121),(4901,4446)]
for c in C:
    k=min(ROW,key=lambda q:math.dist(q,c['c'])); kc=tuple(c['c'])
    if any(math.dist(kc,z)<5 for z in SKIP): continue
    sp,an,st=ROW[k] if math.dist(k,kc)<8 else (2.4,round(math.degrees(math.atan2(obb(c['r'])[3],obb(c['r'])[2])),1),0)
    m=c['m']; 
    J['cem'].append(dict(r=[R1(v) for p in c['r'] for v in p],s=sp,a=an,t=st,x=c['x0'],y=c['y1'],w=m.shape[1],h=m.shape[0],m='' if c['share']<.05 else base64.b64encode(np.packbits(m).tobytes()).decode())); log['cemetery']+=1
# ---- petrol stations
fs=pickle.load(open(G+'fuel.pkl','rb')); RF=[e['r'][0][:-1] for e in O if e['g'].get('building')=='roof' and e['r'] and len(e['r'][0])>3]; J['fuel']=[]
FN=[(cen(e['r'][0]),e['g'].get('name','')) for e in O if e['g'].get('amenity')=='fuel' and e['r'] and e['r'][0]]
def brand(x,y): n=min(FN,key=lambda q:math.dist(q[0],(x,y)))[1]; return 1 if 'פז' in n else 2 if 'דלק' in n else 0 # canopy edge: yellow at Paz, red at Delek, as the aerial shows
def addf(x,y,L,W,a,seen):
    J['fuel'].append([R1(x),R1(y),R1(L),R1(W),round(a),seen,brand(x,y)]); r=rect(x,y,L,W,a)
    for j,v in over(r,13).items():
        inside=v*L*W/max(1,B[j]['a']) # share of the record that lies under the canopy
        if inside>.45 and B[j]['a']<760: drop.add(j); log['station record dropped']+=1
for i,(x,y,n) in enumerate(fs):
    f=FUEL.get(i)
    if not f: continue
    if f=='osm':
        rs=[r for r in RF if math.dist(cen(r),(x,y))<30 and 40<area(r)<700]
        for r in rs[:2]: b=obb(r); addf(b[0],b[1],b[4]*2,b[5]*2,math.degrees(math.atan2(b[3],b[2])),2)
    else: addf(x+(f[0]-125)*.256,y+(125-f[1])*.256,*f[2:],1)
J['fuel']=[f for f in J['fuel'] if not (abs(f[0]-94)<12 and abs(f[1]+1782)<12)] # under a tall block: left to the building
known=[(x,y) for x,y,_ in fs]
for e in O:
    if e['g'].get('amenity')=='fuel' and e['r'] and e['r'][0]:
        x,y=cen(e['r'][0])
        if any(math.dist((x,y),k)<25 for k in known) or abs(x)>6500: continue
        known.append((x,y)); rs=[r for r in RF if math.dist(cen(r),(x,y))<30 and 60<area(r)<700]
        if rs: b=obb(rs[0]); addf(b[0],b[1],b[4]*2,b[5]*2,math.degrees(math.atan2(b[3],b[2])),2)
        elif not at(x,y): J['fuel'].append([R1(x),R1(y),16,9,-1,0,brand(x,y)]) # typical, turned to the street at run time
log['stations']=len(J['fuel'])
# ---- buses parked
J['bus']=[]
for ox,oy,s,z,rows in BUS:
    if z=='deck': continue # the roof of the central bus station is south.js
    for a,b,c,d,n,h in rows:
        for k in range(n):
            t=k/max(1,n-1); J['bus'].append([R1(ox+(a+(c-a)*t)*s),R1(oy-(b+(d-b)*t)*s),h,1 if z else 0])
log['buses']=len(J['bus'])
# ---- masts, water towers, dead records
RG=reg()
for c,a,t,q in RG:
    if t['t_sug_mivne']=='אנטנה':
        n=[b for b in at(*c) if b['i'] not in NOTMAST]
        if n and n[0]['a']<90:
            b=n[0]; drop.add(b['i'])
            if b['i'] in MAST: J.setdefault('mast',[]).append([R1(c[0]),R1(c[1]),MAST[b['i']]])
            else: log['antenna with nothing there']+=1
for e in O:
    if e['g'].get('tower:type')=='communication' and e['t']=='node':
        x,y=e['r'][0][0]
        if not any(math.dist((x,y),m[:2])<25 for m in J['mast']) and not at(x,y): J['mast'].append([R1(x),R1(y),30])
J['wt']=[]
for x,y,d,h,j,seen in WT:
    J['wt'].append([x,y,d,h]); 
    if j: drop.add(j)
drop|={14278,27177}; log['masts']=len(J['mast']); log['water towers']=len(J['wt'])
# ---- power: towers, their lines
nid={}; pw=json.load(open(G+'osm_x.json'))['elements']; TWR=[]; 
for e in pw:
    if e['type']=='node' and (e.get('tags') or {}).get('power') in('tower','portal'): x,y=xy(e); nid[round(x,1),round(y,1)]=len(TWR); TWR.append([R1(x),R1(y),0,0,0])
LN=[]; vec=collections.defaultdict(lambda:[0,0])
for e in pw:
    g=e.get('tags') or {}
    if g.get('power')!='line' or not e.get('geometry'): continue
    q=[xy(p) for p in e['geometry'] if p]; v=max([int(z) for z in str(g.get('voltage','161000')).split(';') if z.isdigit()] or [161000]); cur=[]
    for a,p in enumerate(q):
        k=nid.get((round(p[0],1),round(p[1],1)))
        if k is None: k=len(TWR); nid[round(p[0],1),round(p[1],1)]=k; TWR.append([R1(p[0]),R1(p[1]),0,0,9])
        cur.append(k); TWR[k][3]=max(TWR[k][3],v//1000)
        for n in(a-1,a+1):
            if 0<=n<len(q): dx,dy=q[n][0]-p[0],q[n][1]-p[1]; l=math.hypot(dx,dy) or 1; s=1 if n>a else -1; vec[k][0]+=s*dx/l; vec[k][1]+=s*dy/l
    LN.append([v//1000,int(g.get('cables') or 6) if str(g.get('cables') or 6).isdigit() else 6]+cur)
for k,(a,b) in vec.items(): TWR[k][2]=round(math.degrees(math.atan2(b,a)))
keep=[k for k,t in enumerate(TWR) if abs(t[0])<7500 and abs(t[1])<8000]; rm={k:i for i,k in enumerate(keep)}; J['pyl']=[TWR[k] for k in keep]; LL=[]
for l in LN:
    cur=[]
    for k in l[2:]+[None]:
        if k in rm: cur.append(rm[k])
        else:
            if len(cur)>1: LL.append(l[:2]+cur)
            cur=[]
J['line']=LL; log['pylons']=len(J['pyl']); log['lines']=len(LL); print('voltages',collections.Counter(l[0] for l in LL))
# ---- roundabouts
def fit(q): A=np.array([[2*x,2*y,1] for x,y in q]); b=np.array([x*x+y*y for x,y in q]); s=np.linalg.lstsq(A,b,rcond=None)[0]; r=math.sqrt(max(0,s[2]+s[0]**2+s[1]**2)); return s[0],s[1],r
rb=[]
for e in O:
    if e['g'].get('junction')=='roundabout' and e['r'] and len(e['r'][0])>4:
        x,y,r=fit(e['r'][0]); 
        if 4<r<45 and max(abs(math.hypot(p[0]-x,p[1]-y)-r) for p in e['r'][0])<1.6+.06*r and not any(math.dist((x,y),z[:2])<4 for z in rb): rb.append((x,y,r))
J['rb']=[]
def green(x,y,w): a=np.asarray(aer(x,y,w,12)).astype(float).reshape(-1,3); a=a[(a.sum(1)>20)&(a.sum(1)<740)]; return -1 if len(a)<30 else float(((2*a[:,1]-a[:,0]-a[:,2])/(a.sum(1)+1)).mean()) if len(a) else -1
for x,y,r in rb: J['rb'].append([R1(x),R1(y),R1(r),1 if green(x,y,r*.7)>.035 else 0])
log['roundabouts']=len(rb)
# ---- planted medians: the middle between two one-way carriageways of one street
hw=[(e['tags'],[xy(p) for p in e['geometry']]) for e in osmw if e['tags'].get('oneway')=='yes' and e['tags'].get('name') and e['tags']['highway'] in('primary','secondary','tertiary','residential','unclassified','trunk')] if (osmw:=[e for e in json.load(open('ref/streets/osm_hw.json'))['elements'] if e.get('geometry') and (e.get('tags') or {}).get('highway')]) else []
by=collections.defaultdict(list)
for g,q in hw:
    for a,b in zip(q,q[1:]):
        l=math.dist(a,b)
        if l>.5: by[g['name']].append((a,b,(b[0]-a[0])/l,(b[1]-a[1])/l,l))
M=[]; tot=0
for n,S in by.items():
    for a,b,dx,dy,l in S:
        run=[]
        for k in range(int(l//8)+1):
            x,y=a[0]+dx*min(l,k*8),a[1]+dy*min(l,k*8); best=None
            for a2,b2,ex,ey,l2 in S:
                if dx*ex+dy*ey>-.93: continue
                t=(x-a2[0])*ex+(y-a2[1])*ey
                if not 0<=t<=l2: continue
                d=(x-a2[0]-ex*t)*(-dy)+(y-a2[1]-ey*t)*dx # the other carriageway lies on the left when we drive on the right
                if -27<d<-8.5 and (best is None or d>best): best=d
            if best is not None:
                mx,my=x+(-dy)*(-best)/2,y+dx*(-best)/2; gg=green(mx,my,3); run.append([R1(mx),R1(my),1 if gg>.03 else 0]) if gg>-1 else 0
            else:
                if len(run)>1: M.append(run)
                run=[]
        if len(run)>1: M.append(run)
# each stretch once: the pair is found from both sides
used=set(); MM=[]
for r in M:
    c=[]
    for x,y,g in r:
        k=(round(x/4),round(y/4))
        if any((k[0]+i,k[1]+j) in used for i in(-2,-1,0,1,2) for j in(-2,-1,0,1,2)):
            if len(c)>1: MM.append([v for p in c for v in p]); tot+=8*(len(c)-1)
            c=[]; continue
        c.append([x,y,g])
    for x,y,g in r: used.add((round(x/4),round(y/4)))
    if len(c)>1: MM.append([v for p in c for v in p]); tot+=8*(len(c)-1)
J['med']=[] # the ground tiles of streets cover the whole city now and draw the medians
log['medians m']=tot; print('green share',np.mean([m[2::3].count(1)/len(m[2::3]) for m in MM]))
# ---- walls and fences mapped in OSM
J['wall']=[]
for e in O:
    g=e['g']; t=g.get('barrier'); 
    if e['t']!='way' or not e['r'] or not(t in('wall','fence','hedge') or g.get('wall')=='noise_barrier'): continue
    q=e['r'][0]; L=sum(math.dist(a,b) for a,b in zip(q,q[1:])); noise=g.get('wall')=='noise_barrier'
    if L<4 or abs(q[0][0])>6500 or abs(q[0][1])>7600: continue
    h=0
    try: h=float(str(g.get('height','0')).split()[0])
    except ValueError: pass
    J['wall'].append([3 if noise else {'wall':0,'fence':1,'hedge':2}[t],h or (4.5 if noise else 2 if t=='wall' else 1.8 if t=='fence' else 1.2)]+[R1(v) for p in q for v in p]); log[t if not noise else 'noise wall']+=1
for e in O: # school grounds: a mapped fence is rare, a fence round a school is the rule here (typical)
    if e['g'].get('amenity')=='school' and e['t']=='way' and e['r'] and len(e['r'][0])>4 and 800<area(e['r'][0])<60000 and abs(e['r'][0][0][0])<6000 and -7000<e['r'][0][0][1]<6300: J['wall'].append([4,2.4]+[R1(v) for p in e['r'][0] for v in p]); log['school fences']+=1
# ---- ponds, pools, courts that are something else: new kinds of mapped areas
K={}; W={}
for i in POND_GRASS: K[i]='grass'
for i in POOL_SAND: K[i]='playground'
for i in POND_DRY: W[i]='dry'
for i in POND_BED: W[i]='bed'
for i in POND_FOUNT: W[i]='fountain'
for x,y,i in DOME: K[i]='plaza'
for i,a in enumerate(AR):
    if a['k'] in('pitch',):
        c=cen(ring(a)); 
        for j in NONE:
            if math.dist(c,cen(P[j]['r']))<1.5 and abs(area(ring(a))-area(P[j]['r']))<5: K[i]='parking' if j==27 else 'plaza'
    if a['k'] in('cemetery',) and math.dist(cen(ring(a)),(-2165,-4463))<12: K[i]='meadow'
    if a['k']=='track': K[i]='drawn' # grounds.js draws it
    if a['k']=='parking':
        c=ring(a); n=sum(1 for b in J['bus'] if not b[3] and inr(c,b[0],b[1]))
        if n>5: K[i]='depot'; F.insert(0,[7]+[[R1(v) for p in c for v in p],0x4b4c50]); print('depot',cen(c),n,a.get('n'))
J['kind']=K; J['water']=W; J['dome']=[[1377,4117,obb(P[0]['r'])[0]*0+0]]
r=ring(AR[514]); b=obb(r); J['dome']=[[R1(b[0]),R1(b[1]),round(math.degrees(math.atan2(b[3],b[2])),1),R1(b[4]+2),R1(b[5]+2.4),12.5]]; print('dome over',over(r))
# ---- container yards read off c1.jpg
c1=lambda p:[R1(v) for q in p for v in(290+q[0]*.311,5200-q[1]*.311)]
J['yard']=[[0,-27,c1([(480,30),(585,45),(500,170),(620,190),(545,355),(445,330)])],[1,60,c1([(620,190),(690,190),(630,310),(590,290)])],[2,-20,c1([(240,440),(410,470),(390,550),(250,480)])],[2,-20,c1([(225,535),(325,560),(305,650),(205,625)])],[3,62,c1([(750,810),(850,800),(830,890),(740,890)])],[2,65,c1([(420,440),(545,470),(490,610),(420,580)])],[0,-15,c1([(280,10),(470,20),(440,120),(280,95)])],[0,-27,c1([(430,350),(545,372),(515,470),(425,455)])],[2,65,c1([(530,350),(650,330),(600,430),(500,540),(480,470)])],[2,-20,c1([(230,290),(345,315),(335,362),(240,345)])],[4,-15,c1([(352,250),(430,262),(440,322),(360,310)])],[1,60,c1([(612,310),(690,250),(662,350),(592,400)])],[0,-27,c1([(430,372),(502,382),(490,442),(425,432)])],[2,65,c1([(592,690),(660,660),(650,760),(592,742)])],[4,-20,c1([(482,702),(545,732),(530,790),(490,762)])],[4,-20,c1([(320,582),(440,602),(430,722),(340,702)])],[4,-15,c1([(170,650),(290,680),(230,830),(150,810)])],[4,-20,c1([(590,570),(680,580),(660,700),(590,690)])]]
cab=lambda a,L,W: a
J['yard']+=[[1,2,[R1(v) for p in rect(-588,4094,66,5,0) for v in p]],[1,0,[R1(v) for p in rect(-596,4079,56,5,0) for v in p]],[1,90,[R1(v) for p in rect(-641,4076,5,34,0) for v in p]]]
drop|={45060}
# ---- switchyards: outline of the wall, apparatus zones
s3=lambda p:[R1(v) for q in p for v in(2640+q[0]*.1857,1575-q[1]*.1857)]
J['sub']=[dict(w=s3([(440,25),(640,15),(520,420),(518,635),(230,692),(15,470),(20,410)]),a=40,z=s3([(90,400),(330,470),(450,560),(495,625),(230,672),(70,480)]),tr=s3([(250,320),(400,470),(440,530)]))]
J['hall']=[[4873,2597,94,20,3,13],[4776,2577,56,17,3,9],[2735.6,1532,27,19,63,7],[2724.5,1503.5,22,14,-48,6]]
q=obb(B[77761]['p']); J['stand']=[] # Hadar Yosef: civic.js
for h in J['hall']:
    for j,v in over(rect(*h[:5]),13).items(): print('hall',h[:2],j,round(v,2),B[j]['a'],B[j]['h'],B[j]['k']); 
drop|={38727}
for j,v in over(r).items(): print('DOME',j,B[j]['a'],b[4]*b[5]*4,B[j]['c']); drop.add(j) if B[j]['a']<1.3*b[4]*b[5]*4 else 0
J['net']=[]
for q in B:
    if q['k']=='greenhouse' and math.dist(q['c'],(4560,2360))<110: J['net'].append([R1(v) for p in q['p'] for v in p]); drop.add(q['i'])
print('nets',len(J['net']))
# shade nets at 4560,2360: kinds in the model
for x,y in((4560,2360),(4530,2330),(4600,2390),(4610,2350)): print('net?',[(b['i'],b['k'],b['h'],round(b['a'])) for b in at(x,y)])
V=pickle.load(open(G+'vpool.pkl','rb')); J['pool']=[]; J['sail']=[]
for k in VPOOL:
    v=V[k]; q=rect(v[0],v[1],max(3.4,v[2]*.96),max(2.4,v[3]*.92),v[4]); J['pool'].append([R1(x) for p in q for x in p])
g0=lambda P:[R1(v) for a,b in P for v in(-3890+a*.25,-5515-b*.25)]
J['pool'].append(g0([(170,207),(285,200),(270,257),(222,275),(212,312),(168,312)])); J['pool'].append(g0([(112,352),(236,352),(236,384),(150,384)]))
for k in SAIL:
    v=V[k]
    if over(rect(*v[:5])) and max(over(rect(*v[:5])).values())>.3: continue
    J['sail'].append([R1(v[0]),R1(v[1]),R1(max(5,v[2]*1.02)),R1(max(4.5,v[3]*1.02)),round(v[4]),lift(v[6],1.25,1.15)])
for k in NEWS:
    x,y,l,w,a,_,c=N[k]; q=rect(x,y,l,w,a)
    if max(list(over(q).values())+[0])>.3 or any(math.dist((x,y),z[:2])<9 for z in J['sail']): continue
    J['sail'].append([R1(x),R1(y),R1(l),R1(w),round(a),lift(c,1.25,1.15)])
J['canopy'].append([-3846.5,-5597.5,0,16,5.5,1])
log['villa and club pools']=len(J['pool']); log['shade sails']=len(J['sail'])
J['lot']=[[R1(v) for a,b in P for v in(ox+a/3,oy-b/3)] for ox,oy,P in((-1670,-2910,[(80,320),(130,280),(260,262),(380,330),(500,400),(480,500),(380,540),(250,490),(110,380)]),(-1100,-3770,[(260,415),(340,415),(350,600),(260,600)]))]
J['ski']=[[640+.955*a,-4940-.955*b,h,L] for a,b,h,L in((55,252,20,20),(183,258,10,7),(240,304,8,18),(112,318,20,24),(178,287,0,6))]
um=[(200,145,275,175),(60,290,100,385),(250,285,310,345),(58,118,92,160)]; J['umb']=[[R1(-3890+(a+c)/2*.25),R1(-5515-(b+d)/2*.25),R1((c-a)*.125),R1((d-b)*.125),1] for a,b,c,d in um]+[[-585,-4335,22,14,0],[-1790,-4668,26,14,0],[-1748,-4615,10,16,0]]
# ---- repair round: sites read off gridded aerials (h*.jpg, i2.jpg); g(ox,oy,m) turns picture points into metres
def g(ox,oy,m): return lambda P:[R1(v) for a,b in P for v in(ox+a*m,oy-b*m)]
def pave(P,c,t=10): F.append([t,P,c])
# HaBarzel: the car park HaNehoshet is a street with bays on both sides
K[1121]='drawn'; K[2190]='drawn'; F.append([7,[R1(v) for v in AR[2190]['r'][0]],0x55565a,1]); a0,b0,L0=(3966,2210),(4250,2427),math.dist((3966,2210),(4250,2427)); ux,uy=(b0[0]-a0[0])/L0,(b0[1]-a0[1])/L0
for e in(-1,1): J['lot'].append([R1(v) for t,o in((6,2.9),(L0-14,2.9),(L0-14,8.7),(6,8.7)) for v in(a0[0]+ux*t-uy*o*e,a0[1]+uy*t+ux*o*e)])
# Terminal 2000: one asphalt yard with its three roofs
t2=g(152,-395,.2444); pave(t2([(213,285),(435,325),(452,375),(405,625),(275,650),(170,585),(205,360)]),0x4a4b4f,7); pave(t2([(0,228),(168,300),(160,350),(134,585),(0,530)]),0x4a4b4f,7)
J['roof']=[[R1(152+322*.2444),R1(-395-282*.2444),-10.5,28,4.6,4.6,0xcfc6b0],[R1(152+182*.2444),R1(-395-455*.2444),83,23,4.4,4.6,0xcfc6b0],[R1(152+222*.2444),R1(-395-655*.2444),-14,11.5,3,4.2,0xe4e2da]]
J['mark']=[[R1(152+305*.2444),R1(-395-(420+k*18)*.2444),0,11,.12] for k in range(11)]
# Begin Park, north edge: bridge square, two walks, the pergola terrace, the shaded play yard, the stream with its reeds
h1=g(200,-4890,.2667)
for P,c in(([(485,320),(583,320),(520,415),(455,415)],0xb8ae9c),([(450,430),(500,410),(525,460),(470,482)],0xd3cec2),([(470,480),(495,472),(345,805),(312,795)],0xbdb09a),([(500,475),(517,470),(385,835),(368,820)],0x55565a),([(525,455),(585,480),(648,540),(870,540),(900,575),(900,600),(862,557),(642,557),(575,497),(522,472)],0xcbbfa8),([(255,685),(395,640),(385,690),(345,790),(300,780)],0xc9c4b8),([(225,800),(345,795),(375,825),(365,862),(290,850)],0xb8ae9c)): pave(h1(P),c)
pave(h1([(480,322),(395,335),(330,350),(275,390),(215,460),(175,540),(140,600),(135,680),(160,760),(170,840),(215,900),(235,900),(200,820),(185,740),(165,680),(170,610),(205,555),(240,480),(295,415),(350,375),(410,355),(478,345)]),0x35492a,11)
J['reed']=h1([(440,335),(330,362),(255,425),(195,515),(155,600),(150,690),(178,780),(205,870)])
for a,b,l,w,h,c in((655,498,17,15,20,0xdfe2e2),(703,498,9,18,0,0x5f86a8),(740,518,9,11,-10,0xdfe2e2),(782,520,9,10,0,0x5f86a8),(818,520,9,10,0,0xdfe2e2),(852,522,9,10,0,0xdfe2e2),(884,530,9,11,0,0x5f86a8),(343,678,13,12,20,0x2f5f8f),(333,728,13,12,20,0x2f5f8f),(300,700,12,15,20,0xdadcda),(312,770,10,7,20,0xdadcda),(450,195,20,18,-25,0x8fb09a)): J['sail'].append([R1(200+a*.2667),R1(-4890-b*.2667),l,w,h,c])
# the water-ski lake: club, jetty, shade roofs, bathing strand, the two masts of each cable
h2=g(820,-5025,.2125)
pave(h2([(330,170),(500,168),(800,190),(800,262),(560,235),(380,215)]),0xc9a878,8 if False else 10); pave(h2([(300,430),(450,430),(445,350),(530,370),(640,430),(560,500),(460,440),(300,440)]),0xa89f8e)
J['deck2']=[h2([(300,362),(350,362),(350,428),(305,422)]),h2([(362,398),(445,400),(445,440),(362,436)])]
J['roof']+=[[R1(820+390*.2125),R1(-5025-358*.2125),2,6.6,8,4.2,0xe2e3df],[R1(820+560*.2125),R1(-5025-318*.2125),-28,9.2,6.2,4.4,0xe6e7e3],[R1(820+528*.2125),R1(-5025-415*.2125),-28,5.4,5,3.6,0xcfc9ba],[R1(820+635*.2125),R1(-5025-492*.2125),-35,9.8,8.2,4.4,0xe6e7e3],[R1(820+660*.2125),R1(-5025-565*.2125),-30,6,4.6,3.6,0xcfc9ba]]
J['cable']=[[905,-5128,690,-5215],[912,-5150,700,-5240]]
# the water park: the slow river is a ring round planted islands, brown paving, big green tents, coloured sails, slides
K[3846]='grass'; h5=g(2415,1615,.2556); C1=[(150,560),(172,535),(205,530),(232,555),(265,580),(290,590)]; C2=[(140,640),(165,672),(195,655),(225,634),(262,655),(300,655),(340,690),(400,702),(445,690),(460,650),(455,610),(422,578),(410,532),(385,504),(350,498),(336,520)]
def ribbon(P,w):
    A,B_=[],[]
    for k,p in enumerate(P):
        q0,q1=P[max(0,k-1)],P[min(len(P)-1,k+1)]; l=math.dist(q0,q1); nx,ny=-(q1[1]-q0[1])/l,(q1[0]-q0[0])/l; A.append((p[0]+nx*w,p[1]+ny*w)); B_.append((p[0]-nx*w,p[1]-ny*w))
    return A+B_[::-1]
J['pool']+=[h5(ribbon(C1,9)),h5(ribbon(C2,9.5))]
pave(h5([(420,0),(500,0),(470,60),(400,120),(420,200),(440,250),(500,370),(560,400),(520,440),(545,520),(600,600),(625,690),(530,700),(470,560),(440,450),(395,300),(345,215),(250,190),(240,150),(300,130),(385,90)]),0x8f7763)
for a,b,l,w,h,c in((590,95,32,34,-20,0x7f927a),(530,235,33,34,-20,0x7f927a),(82,580,26,30,-15,0x7f927a),(330,185,16,9,0,0x2f62b0),(325,222,15,9,0,0xd9b845),(480,45,18,11,-20,0x2f62b0),(500,75,14,7,-20,0xd9b845),(455,105,17,9,-20,0x3f5fa8),(455,130,15,8,-20,0x7a9a4a),(490,140,14,7,-15,0xd9b845),(515,155,13,12,-20,0x4fa0a4),(460,185,14,8,-20,0x2f62b0),(465,565,13,12,-15,0xd8cfba),(505,640,14,12,-30,0xd8cfba),(485,600,12,8,-15,0x3f78b0),(585,625,9,16,-20,0xd9cf9a),(400,245,7,9,0,0x2f62b0),(468,395,7,9,-20,0x2f62b0)): J['sail'].append([R1(2415+a*.2556),R1(1615-b*.2556),l,w,h,c])
J['slide']=[[2548,1650,-90,34,11,4,0],[2573,1672,-62,36,9,2,1],[2517,1686,200,28,10,2,2]]
# Green Line works by Rokach: fenced sites as OpenStreetMap maps them, dressed by rule
J['works']=[]
for e in O:
    if e['g'].get('landuse')=='construction' and 'ירוק' in e['g'].get('name','') and e['r'] and len(e['r'][0])>4: r_=e['r'][0]; J['works'].append([R1(v) for p in r_ for v in p])
log['light rail works']=len(J['works'])
# Bat Yam sea front (no city aerial): palms and a green strip between promenade and road, typical
for e in json.load(open('ref/streets/osm_hw.json'))['elements']:
    if (e.get('tags') or {}).get('name')=='טיילת בת ים' and e.get('geometry'): J.setdefault('prom',[]).append([R1(v) for p in e['geometry'] for v in xy(p)])
# ================ round 3 (l*.jpg, m*.jpg: gridded aerials)
J['box']=[]; J['tube']=[]; J['tent']=[]; J['pit']=[]; J['clear']=[]; J['block']=[]; J['train']=[]
def flat(P,c,t=10): F.append([t,P,c])
def bx(q,u,v,a,l,w,z,h,c): x,y=q([(u,v)]); J['box'].append([x,y,a,l,w,z,h,c])
K[401]='scrub'; K[4518]=K[4519]='drawn' # two tennis courts mapped over the goal line of the university pitch
# Country club of Bnei Brak: OSM tags the outline of the BUILDING as a pool; opened 2023, half round, frosted glass, the pool is indoors (ynet, 18 Feb 2024); height typical
K[4562]='drawn'; J['block'].append([[R1(v) for v in AR[4562]['r'][0]],9.0,0xb9cdd0,0xc9c7c0])
# scaffolding and container yard, 450,5060
yq=g(270,5240,.36); J['yard']=[y for y in J['yard'] if not(300<y[2][0]<620 and 4850<y[2][1]<5260)]
flat(yq([(350,40),(480,8),(620,95),(735,140),(660,330),(600,540),(520,800),(490,1000),(130,1000),(150,880),(250,560),(235,420),(255,250)]),0x86755f)
for k,a,P in((0,-25,[(365,50),(470,60),(470,90),(440,150),(300,190),(300,150)]),(0,65,[(480,130),(555,150),(520,220),(480,215)]),(1,60,[(560,170),(630,185),(600,250),(545,215)]),(0,-25,[(480,235),(570,220),(560,330),(520,420),(440,380)]),(1,60,[(590,280),(640,260),(660,290),(600,380),(560,400)]),(0,60,[(530,400),(590,400),(560,470),(520,500),(500,480)]),(2,-20,[(420,420),(480,430),(470,560),(420,540)]),(0,65,[(480,510),(530,505),(520,570),(480,580)]),(2,-15,[(270,450),(410,470),(405,590),(360,590),(270,520)]),(2,-15,[(245,575),(330,590),(330,670),(230,655)]),(4,-15,[(225,675),(305,700),(290,770),(200,770),(190,740)]),(4,-15,[(160,825),(265,840),(240,905),(150,890)]),(2,65,[(340,620),(430,660),(410,735),(335,710)]),(2,60,[(590,600),(640,610),(620,650),(575,640)]),(3,60,[(560,710),(605,715),(590,765),(550,755)]),(4,-15,[(370,330),(440,345),(440,385),(375,375)]),(4,-15,[(475,725),(530,735),(520,790),(490,785)]),(2,-15,[(235,370),(420,385),(410,430),(240,410)]),(3,66,[(610,800),(640,810),(510,1000),(480,985)]),(3,-15,[(700,810),(760,810),(740,890),(690,890)]),(1,-15,[(750,940),(850,970),(840,1000),(750,1000)])): J['yard'].append([k,a,yq(P)])
J['lot'].append(yq([(652,200),(712,215),(680,330),(640,320)])); J['lot'].append(yq([(262,220),(350,190),(420,230),(400,320),(270,310)]))
# lot between Kibbutz Galuyot and the Ayalon road, -1000,-3920
J['lot'].append(g(-1060,-3825,.25)([(186,312),(316,312),(322,600),(186,600)]))
# pools: Tel Baruch club; villas of Tzahala
J['pool'].append(g(3595,4275,.24)([(250,206),(316,206),(318,262),(324,335),(240,338),(224,284),(246,262)]))
for u,v,l,w,a in((62,352,10,5,32),(101,418,13,4.6,-25),(268,536,11,4.4,-32),(641,641,7,4.6,-30),(373,291,8,3.4,-35)): x,y=3680+u*.275,4000-v*.275; J['pool'].append([R1(q) for p in rect(x,y,l,w,a) for q in p])
# skate park Galit, -400,-2920: a concrete slab with two sunken bowls and ledges
sk=g(-455,-2855,.15714); flat(sk([(245,290),(480,290),(530,300),(530,375),(480,430),(462,470),(460,550),(435,575),(250,570),(205,540),(165,490),(170,450),(210,430),(205,350)]),0xaaa294,8); J['clear'].append(sk([(245,290),(530,290),(530,375),(462,470),(460,575),(205,570),(165,470)]))
B1=[(325,315),(340,303),(365,303),(380,318),(400,325),(410,345),(400,366),(378,368),(358,350),(330,338)]; B2=[(412,296),(435,290),(462,292),(474,310),(474,350),(466,395),(448,402),(436,385),(440,345),(432,312),(415,308)]
def shr(P,k): cx,cy=np.mean(P,0); return [(cx+(a-cx)*k,cy+(b-cy)*k) for a,b in P]
for B_ in(B1,B2): flat(sk(shr(B_,1.09)),0xd8d3c6); flat(sk(B_),0x6f6a60); flat(sk(shr(B_,.72)),0x8b857a); flat(sk(shr(B_,.45)),0x9a9488)
for u,v,a,l,w,h in((345,376,-3,29,1,.45),(256,440,90,18,1,.7),(406,452,90,17,.8,.6),(330,425,0,9,2.6,.35),(325,480,0,10,4.4,.8),(270,522,0,9,3.6,.55),(345,552,0,31,1,.45),(300,400,0,5,1.6,.9)): bx(sk,u,v,a,l,w,0,h,0xbdb6a8)
bx(sk,370,440,0,6,.08,.45,.08,0x8d9296); bx(sk,370,500,0,6,.08,.45,.08,0x8d9296)
# school pitch at Wolfson street, -3245,-4977, with the blue and sand sails over the yard beside it
F.append([1,-3244.8,-4977.4,72,23,13.7,0x2f5b3c,0x2f5b3c]); J['clear'].append([R1(q) for p in rect(-3244.8,-4977.4,48,29,72) for q in p])
for i in range(4):
    for j in range(3): a=math.radians(72); u,v=(i-1.5)*10.6,(j-1)*8.6; J['sail'].append([R1(-3271.5+u*math.cos(a)-v*math.sin(a)),R1(-4968.5+u*math.sin(a)+v*math.cos(a)),10.2,8.2,72,(0x2f86b8,0xd8cfb4)[(i+j)%2]])
# Luna Park: paving, rides and tents from the aerial; heights of the rides are typical
lu=g(1649,2241,.25556); flat(lu([(205,335),(300,345),(345,362),(500,500),(590,455),(690,430),(705,515),(775,545),(772,590),(600,690),(480,790),(430,720),(350,780),(290,700),(205,605),(290,560),(270,470),(180,455)]),0x93806f); flat(lu([(60,150),(110,150),(115,300),(170,320),(120,320),(45,300)]),0x93806f)
for u,v,r,h,c in((427,552,4,4.6,0xe6dcc0),(408,592,5,5,0xe0d6bc),(368,636,3,3.6,0x4f7fa8),(475,602,2.4,3.4,0xd9b23a),(528,620,2.4,3.6,0xe9e4da),(645,495,3.6,4.2,0xdfe3e2),(640,530,3.4,4.2,0xe8e6df),(530,495,6.5,5.4,0x2f62a8),(480,540,2.6,3.6,0xd98a7a),(250,518,3.2,4,0xe9e7e2),(602,610,3,3.6,0xece9e0)): x,y=lu([(u,v)]); J['tent'].append([x,y,r,h,c])
for u,v in((180,310),(178,335),(170,350),(198,348),(150,368),(183,370),(168,385),(135,352),(92,702),(120,676),(75,790),(100,810),(46,790),(68,855),(98,850),(300,815),(302,845)): x,y=lu([(u,v)]); J['tent'].append([x,y,1.7,2.7,0xe9e9e4])
for c,w,P in((0xb5493a,1.3,[(634,205,26),(655,245,17),(678,288,7),(700,325,2.5),(716,352,2)]),(0xb5493a,1.3,[(645,210,25),(690,270,14),(740,322,4),(790,366,2),(835,392,4),(870,425,9),(860,440,10),(822,408,6),(785,432,3),(796,480,4),(815,520,6)]),(0xc9cdce,1.2,[(500,778,2.5),(545,742,5),(592,706,8),(650,612,3),(700,595,6),(762,585,8),(778,565,7),(770,548,6),(735,590,3),(690,560,5),(660,560,4),(618,585,5),(625,606,6),(700,598,3),(655,640,5),(620,630,6),(596,655,5),(610,690,4),(650,690,5),(655,655,6),(600,715,4),(540,765,4),(505,790,3),(500,778,2.5)]),(0x3a4a44,1.1,[(345,672,2),(372,640,4),(410,626,5),(455,632,5),(490,655,4),(505,678,3),(560,676,4),(610,668,4)])): J['tube'].append([c,w,1,[R1(v) for u,v_,h in P for v in(1649+u*.25556,2241-v_*.25556,h)]])
# Green Line by Rokach: the two station boxes as pits with their struts (2022; the line is due in 2028, so the works are most likely still open)
gl=g(3060,2305,.33)
W1=[(80,530),(322,478),(332,508),(90,560)]; E1=[(615,460),(848,490),(843,553),(612,528)]; J['pit']+=[gl(W1),gl(E1)]
for t in(.2,.5,.8): u0,v0,u1,v1=80+10*t,530+30*t,322+10*t,478+30*t; J['tube'].append([0x9ea5a9,1.0,0,[R1(v) for u,v_ in((u0,v0),(u1,v1)) for v in(3060+u*.33,2305-v_*.33,.55)]])
for k in range(9): t=(k+.5)/9; J['tube'].append([0x6f7679,.5,0,[R1(v) for u,v_ in((615+233*t,460+30*t),(612+231*t,528+25*t)) for v in(3060+u*.33,2305-v_*.33,.5)]])
for u,v,l,w in((697,501,8,22),(775,511,8,22)): bx(gl,u,v,-7,l,w,.1,.9,0xb9b3a5)
flat(gl([(548,458),(615,460),(612,528),(548,515)]),0xb5b0a4); flat(gl([(848,488),(1000,508),(1000,562),(843,553)]),0xa39d91)
# the site by Yad Eliyahu: OSM has it as one building site; the two blocks of 2022 are gone from the register
J['works'].append([R1(v) for v in AR[5012]['r'][0]])
# sidings south of the depot canopy: standing coaches where the aerial shows them (four tracks)
M_=json.load(open('wt/grounds/meta.json'))['rails']
for i in(39,41,40,173):
    p=M_[i]['p']; J['train'].append([i,-4792 if i==41 else -4757,-4925])
# SS27: school courts, read off m6.jpg (aerial 2022)
cq=g(-2710,-4815,.1375)
for u,v,a,hl,hw,t,c,c2 in((622,325,81.5,18.6,7.9,2,0x4f8068,0x4f8068),(268,419,82,6.2,4.8,2,0xa8474a,0xa8474a),(341,430,82,6.2,3.9,1,0x3d6b48,0x3d6b48),(728,520,66,12.6,6.0,2,0x4f7f78,0x9a5f5c)): x,y=cq([(u,v)]); F.append([t,x,y,a,hl,hw,c,c2]); J['clear'].append([R1(q) for p in rect(x,y,2*hl,2*hw,a) for q in p])
for u,v,l,w,a,c in((180,352,12,6.4,80,0x3f78a8),(536,500,11,9.6,-20,0xe6e6e0)): x,y=cq([(u,v)]); J['sail'].append([x,y,l,w,a,c])
# canopies of these stations stand in kinds.js now
J['fuel']=[f for f in J['fuel'] if not any(math.dist(f[:2],p)<25 for p in((-3236,-3352),(222,4892),(94,-1782)))]
# N56: the dry gardens by the ring lawn of Yarkon Park: bare beds (their plants are in groundtrees.bin) and the rocks the aerial shows
ng=g(1865,1435,.21111); J['rock']=[]
for P in ([(548,268),(590,262),(612,290),(640,330),(668,350),(690,400),(705,455),(712,520),(690,548),(560,552),(545,520),(552,440),(545,370),(520,320)],[(415,690),(440,700),(500,790),(590,800),(560,890),(430,895),(370,860),(375,790),(400,760)],[(520,75),(580,80),(630,100),(600,150),(560,175),(520,150)]): F.append([10,ng(P),0x7a6248,2]) # 2: a bed, its plants stay
for u,v,r in ((392,326,.8),(402,332,.6),(412,340,.9),(424,336,.7),(433,344,.6),(443,352,.9),(455,360,.7),(462,370,1.0),(468,380,.6),(372,294,.6),(384,292,.7),(398,294,.5),(410,293,.7),(42,402,1.1),(38,428,1.3),(52,430,1.2),(75,440,1.0),(66,462,.9),(190,845,1.1),(200,838,1.3),(212,850,1.2),(205,864,1.0)): J['rock'].append([*ng([(u,v)]),r])
log['yards']=len(J['yard'])
J['drop']=sorted(int(i) for i in drop if B[i]['k']!='drop')
print(log); s=json.dumps(J,separators=(',',':'),ensure_ascii=False); open('wt/grounds/grounds.json','w').write(s); print(len(s),{k:len(json.dumps(v)) for k,v in J.items()})
