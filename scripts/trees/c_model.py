# which kind each unnamed crown most likely is: aerial and shape of the crown, named neighbours, what the survey records on the street
import sys; sys.path.insert(0,'.'); from geo import *; from sp import cls,NAMES; import re,time
T=np.load('seeds.npz')['T']; Z=np.load('feat.npz'); A=Z['A']; G=Z['G']; st=Z['st']; sd=Z['sd']; names=list(Z['names']); K=28; n=len(T); lab=T[:,2].astype(int); XY=T[:,:2]
rng=np.random.default_rng(5); known=np.nonzero(lab>=0)[0]; print('named',len(known),'of',n)
norm=lambda s:re.sub(r"[\"'`״׳\-\.]",'',s or '').replace('שדרות ','שד ').replace("קינג גורג החמישי",'המלך גורג').strip(); nid={k:i for i,k in enumerate(names)}
pri=np.bincount(lab[known],minlength=K)+1.; pri/=pri.sum()
# street table: located trees by nearest street, plus the 8,002 survey records that carry a street but no point
SC=np.zeros((len(names)+1,K)); np.add.at(SC,(st[known],lab[known]),1.); SC[-1]=0; un=0
for f in json.load(open('628.json')):
    if isinstance(f['geometry']['x'],float): continue
    a=f['attributes']; 
    if (a['location_type'] or '').strip() not in('רחוב','גינון','מדרחוב','','שביל מעבר'): continue
    k=nid.get(norm((a['street_name'] or '').split('&')[0])); c=cls(a['tree_name'],a['scientific_name'])
    if k is not None: SC[k,c]+=1; un+=1
print('unlocated records given to a street',un)
B=collections.defaultdict(list)
for i in known: B[int(XY[i,0]//60),int(XY[i,1]//60)].append(i)
B={k:np.array(v) for k,v in B.items()}
def neigh(idx,mask): # mask: distance inside which named neighbours are hidden (to train as if this spot had not been surveyed)
    P=np.zeros((len(idx),K),np.float32); D=np.full(len(idx),150.,np.float32); Q=np.zeros((len(idx),K),np.float32)
    for t,i in enumerate(idx):
        x,y=XY[i]; c=[B[k] for u in range(-2,3) for v in range(-2,3) if (k:=(int(x//60)+u,int(y//60)+v)) in B]
        if c:
            c=np.concatenate(c); d=np.hypot(XY[c,0]-x,XY[c,1]-y); m=(d<130)&(c!=i)&(d>=mask[t]); c,d=c[m],d[m]
            if len(c): w=np.exp(-d/22)*np.where((st[c]==st[i])&(st[i]>=0),2.5,1.); np.add.at(P[t],lab[c],w); D[t]=d.min(); 
        s=st[i]
        if s>=0:
            q=SC[s].copy()
            if lab[i]>=0: q[lab[i]]-=1
            if mask[t]>0 and c is not None and len(c)==0: q*=.3
            Q[t]=q
    lp=np.log((P+.25*pri*K*.12)/(P.sum(1)+.25*K*.12)[:,None]/pri*1.); lq=np.log((np.maximum(Q,0)+3*pri)/(np.maximum(Q,0).sum(1)+3)[:,None]/pri)
    return np.column_stack((lp,lq,np.log(P.sum(1)+.01),np.log(np.maximum(Q,0).sum(1)+1),np.log(D+1))).astype(np.float32)
AG=np.column_stack((A,G,np.minimum(sd,30),st>=0)).astype(np.float32); AG=np.nan_to_num(AG); mu,sg=AG[known].mean(0),AG[known].std(0)+1e-6; AG=((AG-mu)/sg).clip(-5,5)
class Net:
    def __init__(s,d,h=(128,64)):
        z=(d,)+h+(K,); s.W=[rng.normal(0,math.sqrt(2/a),(a,b)).astype(np.float32) for a,b in zip(z,z[1:])]; s.b=[np.zeros(b,np.float32) for b in z[1:]]; s.m=[np.zeros_like(p) for p in s.W+s.b]; s.v=[np.zeros_like(p) for p in s.W+s.b]; s.t=0
    def fwd(s,x,drop=0):
        s.a=[x]; s.d=[]
        for i,(W,b) in enumerate(zip(s.W,s.b)):
            x=x@W+b
            if i<len(s.W)-1:
                x=np.maximum(x,0)
                if drop: q=(rng.random(x.shape)>drop)/(1-drop); x=x*q.astype(np.float32)
            s.a.append(x)
        x=x-x.max(1,keepdims=True); p=np.exp(x); return p/p.sum(1,keepdims=True)
    def step(s,x,y,lr):
        p=s.fwd(x,.25); g=p.copy(); g[np.arange(len(y)),y]-=1; g/=len(y); gW,gb=[],[]
        for i in range(len(s.W)-1,-1,-1): gW.append(s.a[i].T@g+2e-5*s.W[i]); gb.append(g.sum(0)); g=(g@s.W[i].T)*(s.a[i]!=0) if i else None
        s.t+=1
        for p,g,m,v in zip(s.W+s.b,gW[::-1]+gb[::-1],s.m,s.v): m*=.9; m+=.1*g; v*=.999; v+=.001*g*g; p-=lr*(m/(1-.9**s.t))/(np.sqrt(v/(1-.999**s.t))+1e-8)
def fit(Xf,y,ep=26):
    N=Net(Xf[0].shape[1]); 
    for e in range(ep):
        X=Xf[e%len(Xf)]; o=rng.permutation(len(y)); lr=1.5e-3*(.5+.5*math.cos(math.pi*e/ep))+2e-5
        for q in range(0,len(o),256): N.step(X[o[q:q+256]],y[o[q:q+256]],lr)
    return N
t0=time.time(); y=lab[known]; masks=[rng.choice([0,0,12,30,60,130],len(known)) for _ in range(4)]; NX=[neigh(known,m) for m in masks]; print('neighbours',round(time.time()-t0),'s',flush=True)
# spatial cross-validation: whole 400 m blocks are held out
blk=(np.floor(XY[known,0]/400).astype(int)*7919+np.floor(XY[known,1]/400).astype(int)); u=np.unique(blk); fold=rng.integers(0,5,len(u))[np.searchsorted(u,blk)]

rep={}
for mode in ('aerial and shape','neighbours and street','all'):
    def mk(m): a=AG[known]; b=NX[m]; return {'aerial and shape':a,'neighbours and street':b,'all':np.column_stack((a,b))}[mode]
    F=[mk(m) for m in range(4)]; pr=np.zeros((len(known),K),np.float32); mm=masks[0]
    for q in range(5): tr=fold!=q; N=fit([f[tr] for f in F],y[tr],18); pr[~tr]=N.fwd(F[0][~tr])
    hit=pr.argmax(1)==y; top3=(np.argsort(-pr,1)[:,:3]==y[:,None]).any(1); c=pr.max(1); print(f'{mode}: right {hit.mean():.2f}, among first three {top3.mean():.2f};','by hidden radius',{int(r):round(float(hit[mm==r].mean()),2) for r in sorted(set(mm))},'by confidence',[(l,round(float((c>=l).mean()),2),round(float(hit[c>=l].mean()),2)) for l in(.3,.5,.7,.9)],flush=True)
np.save('cv.npy',np.column_stack((y,pr.argmax(1),c)))
for k in range(K):
    m=y==k; q=pr.argmax(1)==k
    if m.sum(): print(NAMES[k],'n',m.sum(),'recall',round(float(hit[m].mean()),2),'precision',round(float(hit[q].mean()),2) if q.any() else '-')
N=fit([np.column_stack((AG[known],b)) for b in NX],y,26); rest=np.nonzero(lab<0)[0]; PR=np.zeros((n,K),np.float32)
for p in np.array_split(rest,60): PR[p]=N.fwd(np.column_stack((AG[p],neigh(p,np.zeros(len(p))))))
PR[known,lab[known]]=1; np.savez_compressed('post.npz',P=PR.astype(np.float16)); print('all done',round(time.time()-t0),'s; mean confidence of the rest',PR[rest].max(1).mean().round(2),{NAMES[k]:int(c) for k,c in enumerate(np.bincount(PR[rest].argmax(1),minlength=K))})
