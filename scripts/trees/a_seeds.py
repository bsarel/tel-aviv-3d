# canopy polygons 2024 + surveyed trees -> one point per crown, with the ground area it covers
from geo import *; from sp import cls; from PIL import Image,ImageDraw
import sys
S=[]
for f in json.load(open('628.json')):
    g=f['geometry']; a=f['attributes']
    if not isinstance(g['x'],float): continue
    x,y=(g['x']-LON0)*KX,(g['y']-LAT0)*KY
    if abs(x)<HALF[0] and abs(y)<HALF[1]: S.append((x,y,cls(a['tree_name'],a['scientific_name']),1))
ns=len(S)
for e in json.load(open('osm.json'))['elements']:
    if e['type']=='node' and e['tags'].get('natural')=='tree':
        x,y=(e['lon']-LON0)*KX,(e['lat']-LAT0)*KY; t=e['tags']; n=' '.join(t.get(k,'') for k in('species','genus','taxon','species:he','species:en','name','name:he')).strip()
        if abs(x)<HALF[0] and abs(y)<HALF[1]: S.append((x,y,cls(n,'') if n and cls(n,'') else (-2 if t.get('leaf_type')=='palm' else -1),2))
for k in json.load(open('865.json')):
    g=k['geometry']; a=k['attributes']; x,y=(g['x']-LON0)*KX,(g['y']-LAT0)*KY; S.append((x,y,cls(__import__('re').sub('[֑-ׇ]','',a['tree_name'] or ''),''),3))
S=np.array(S); G=collections.defaultdict(list); keep=[]
for i in sorted(range(len(S)),key=lambda i:-int(S[i,2]>=0)*(1+int(S[i,3]==3))): # one record per place: the special-tree list first, then named ones
    x,y=S[i,:2]; c=(int(x//4),int(y//4))
    if any(math.hypot(S[j,0]-x,S[j,1]-y)<(2.0 if S[i,3]==1 else 3) for u in(-1,0,1) for v in(-1,0,1) for j in G[c[0]+u,c[1]+v]): continue
    G[c].append(i); keep.append(i)
S=S[keep]; print('survey',ns,'kept points',len(S),'by source',collections.Counter(S[:,3].astype(int)))
G=collections.defaultdict(list)
for i,(x,y,_,_) in enumerate(S): G[int(x//16),int(y//16)].append(i)
D=json.load(open('574.json')); OUT=[]; SH=[]; used=np.zeros(len(S),bool); tot=0; big=[]
RS=.5
for q,f in enumerate(D):
    rings=(f.get('geometry') or {}).get('rings') or []
    if not rings: continue
    R=[np.column_stack(((np.array(r)[:,0]-LON0)*KX,(np.array(r)[:,1]-LAT0)*KY)) for r in rings]
    lo=np.min([r.min(0) for r in R],0); hi=np.max([r.max(0) for r in R],0)
    if (abs(lo)>np.array(HALF)).any() or (abs(hi)>np.array(HALF)).any(): continue
    w,h=np.ceil((hi-lo)/RS).astype(int)+2; im=Image.new('1',(int(w)*1,int(h)*1)); d=ImageDraw.Draw(im)
    ar=[((r[:,0]*np.roll(r[:,1],-1)-np.roll(r[:,0],-1)*r[:,1]).sum()/2) for r in R]; 
    for r,a in sorted(zip(R,ar),key=lambda t:-abs(t[1])): d.polygon([tuple(p) for p in (r-lo)/RS],fill=1 if a<0 else 0) # Esri: outer rings run clockwise
    A=-sum(ar); tot+=A
    yy,xx=np.nonzero(np.asarray(im)); 
    if len(xx)<3: 
        if A>=1.2: SH.append(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,A)); 
        continue
    P=np.column_stack((xx+.5,yy+.5))*RS+lo
    if len(P)>24000: P=P[np.random.default_rng(1).choice(len(P),24000,replace=False)]
    pa=A/len(P)
    I=[i for u in range(int((lo[0]-3)//16),int((hi[0]+3)//16)+1) for v in range(int((lo[1]-3)//16),int((hi[1]+3)//16)+1) for i in G.get((u,v),())]
    sd=[]
    for i in I:
        if used[i]: continue
        m=np.min(np.hypot(P[:,0]-S[i,0],P[:,1]-S[i,1]))
        if m<1.6: sd.append(i)
    if not sd and A<6: SH.append((*P.mean(0),A)); continue
    used[sd]=True
    C=[tuple(S[i,:2]) for i in sd]; dm=np.min([np.hypot(P[:,0]-a,P[:,1]-b) for a,b in C],0) if C else np.full(len(P),99.)
    # how far a surveyed crown may reach before the canopy must belong to a neighbour nobody surveyed
    lim=5.2 if C else 0; free=dm>lim; fa=free.sum()*pa; c0=P.mean(0); rm=np.hypot(*(P-c0).T).max(); one=A/(math.pi*rm*rm)
    k=0 if fa<14 and C else (1 if not C and (A<62 or (one>.55 and A<150)) else max(1 if not C else 0,round(fa/50)))
    if k==1 and not C: C=[tuple(c0)]
    elif k:
        base=len(C); d=dm.copy()
        for _ in range(k): j=int(np.argmax(np.where(free,np.minimum(d,30),-1)) if C else np.argmin(np.hypot(*(P-lo).T))); C.append(tuple(P[j])); d=np.minimum(d,np.hypot(P[:,0]-P[j,0],P[:,1]-P[j,1]))
        C=np.array(C)
        for _ in range(7):
            own=np.argmin(((P[:,None,:]-C[None])**2).sum(2),1) if len(P)*len(C)<3e6 else np.concatenate([np.argmin(((p[:,None,:]-C[None])**2).sum(2),1) for p in np.array_split(P,1+len(P)*len(C)//2000000)])
            for j in range(base,len(C)):
                m=own==j
                if m.any(): C[j]=P[m].mean(0)
        C=[tuple(c) for c in C]
    CA=np.array(C); own=np.concatenate([np.argmin(((p[:,None,:]-CA[None])**2).sum(2),1) for p in np.array_split(P,1+len(P)*len(CA)//2000000)])
    for j,(x,y) in enumerate(C):
        m=own==j; a=m.sum()*pa
        if a<1 and j>=len(sd): continue
        c=P[m].mean(0) if m.any() else (x,y); lab=S[sd[j],2] if j<len(sd) else -1; src=S[sd[j],3] if j<len(sd) else 4
        e=0
        if m.sum()>5: v=np.linalg.eigvalsh(np.cov(P[m].T)); e=math.sqrt(max(0,v[0]/max(v[1],1e-6)))
        OUT.append((x,y,lab,src,a,c[0],c[1],e,A,one,len(C)))
    if q%20000==0: print(q,len(OUT),len(SH),flush=True)
for i in np.nonzero(~used)[0]: OUT.append((*S[i],0,S[i,0],S[i,1],0,0,0,1)) # surveyed, but no canopy there in 2024
OUT=np.array(OUT,np.float32); np.savez_compressed('seeds.npz',T=OUT,SH=np.array(SH,np.float32)); print('polygons',len(D),'canopy ha',round(tot/1e4),'trees',len(OUT),'shrubs',len(SH),'survey with canopy',int(used.sum()),'without',int((~used).sum()))
print('area pct of surveyed',np.percentile(OUT[(OUT[:,3]==1)&(OUT[:,4]>0),4],[10,25,50,75,90,97]).round()); 
for k in range(28):
    m=(OUT[:,2]==k)&(OUT[:,4]>0); n=((OUT[:,2]==k)&(OUT[:,4]==0)).sum()
    if m.sum(): print(k,m.sum(),'no canopy',n,'area',np.percentile(OUT[m,4],[10,50,90]).round())
