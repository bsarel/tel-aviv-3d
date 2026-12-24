# what the 2022 aerial (0.5 m sheets) shows at every crown: tone in rings, texture, star shape, shadow length; plus the crown's own shape and the street it stands on
import sys; sys.path.insert(0,'.'); from geo import *; from PIL import Image; import re,os
T=np.load('seeds.npz')['T']; n=len(T); X,Y=T[:,5],T[:,6]; R=np.sqrt(np.maximum(T[:,4],3)/math.pi).clip(1,7)
NA=16; an=np.arange(NA)/NA*2*math.pi; rings=[0,.35,.7,1,1.4]; F=np.full((n,0),0,np.float32); cols=[]
S=1536; ij=np.floor(np.column_stack((X,Y))/S).astype(int); out=np.zeros((n,74),np.float32); ok=np.zeros(n,bool)
for i,j in sorted(set(map(tuple,ij))):
    fn=f'../../ortho/{i}_{j}.jpg'
    m=np.nonzero((ij[:,0]==i)&(ij[:,1]==j))[0]
    if not os.path.exists(fn): print('no sheet',i,j,len(m)); continue
    im=Image.open(fn).convert('RGB'); s=im.size[0]; h=s*KX/KY; a=np.asarray(im.resize((s,s),Image.LANCZOS,box=(0,(s-h)/2,s,(s+h)/2)),np.float32)/255
    a=a**2.2; L=a@np.array([.3,.59,.11],np.float32); f=np.concatenate([a,L[...,None]],2)
    gx=np.abs(np.diff(L,axis=1,append=L[:,-1:]))+np.abs(np.diff(L,axis=0,append=L[-1:]))
    def at(A,x,y): return A[np.clip(np.floor((( (j+1)*S-y)*2)),0,s-1).astype(int),np.clip(np.floor((x-i*S)*2),0,s-1).astype(int)]
    x,y,r=X[m],Y[m],R[m]; o=[]
    P=np.stack([at(f,x[:,None]+q*r[:,None]*np.cos(an),y[:,None]+q*r[:,None]*np.sin(an)) for q in rings],1) # tree, ring, angle, channel
    crown=P[:,:4].reshape(len(m),-1,4); mu=crown.mean(1); LL=np.log(mu[:,3]+.01); o+=[LL,mu[:,0]/(mu[:,1]+.01),mu[:,2]/(mu[:,1]+.01),np.log(crown[...,3].std(1)/(mu[:,3]+.01)+.02)]
    q=np.percentile(crown[...,3],[10,50,90],1); o+=[np.log(q[k]+.005)-LL for k in range(3)]
    for k in range(5): z=P[:,k]; zm=z.mean(1); o+=[np.log(zm[:,3]+.01)-LL,zm[:,0]/(zm[:,1]+.01),zm[:,2]/(zm[:,1]+.01),z[...,3].std(1)/(mu[:,3]+.01)]
    Z=P[:,1:4,:,3].mean(1); fft=np.abs(np.fft.rfft(Z,axis=1))/(Z.sum(1)[:,None]+.01); o+=[fft[:,k] for k in range(1,9)]
    g=np.stack([at(gx,x[:,None]+q*r[:,None]*np.cos(an),y[:,None]+q*r[:,None]*np.sin(an)) for q in(.35,.7)],1).mean((1,2))/(mu[:,3]+.01); o+=[g]
    # fixed-size rings in metres (absolute scale) and rays in eight directions out to 16 m: where the shadow falls and how long it is
    for q in (1,2,3.5): z=at(f,x[:,None]+q*np.cos(an),y[:,None]+q*np.sin(an)); o+=[np.log(z[...,3].mean(1)+.01)-LL,z[...,0].mean(1)/(z[...,1].mean(1)+.01)]
    for dr in range(3): # north-west, north, north-east: the sun stands to the south
        a0=math.pi*(.75-.25*dr)
        for q in (3,5,7,9,12,15): o+=[np.log(at(L,x+q*math.cos(a0),y+q*math.sin(a0))+.01)-LL]
    c=at(f,x,y); o+=[c[:,0]/(c[:,1]+.01),np.log(c[:,3]+.01)-LL]
    o=np.stack(o,1); out[m,:o.shape[1]]=o; ok[m]=True; nf=o.shape[1]
print('aerial features',nf)
G=np.column_stack((np.log(T[:,4]+1),T[:,7],np.log(T[:,8]+1),T[:,9],np.log(T[:,10]),T[:,4]<=0)); 
# nearest named street
RD=[r for r in roads() if r[3] and r[0] not in('motorway','motorway_link')]; norm=lambda s:re.sub(r"[\"'`״׳\-\.]",'',s or '').replace('שדרות ','שד ').replace("קינג גורג החמישי",'המלך גורג').strip()
names=sorted({norm(r[3]) for r in RD}); nid={k:i for i,k in enumerate(names)}; C=collections.defaultdict(list)
for r in RD:
    k=nid[norm(r[3])]
    for (ax,ay),(bx,by) in zip(r[4],r[4][1:]):
        for u in range(int(min(ax,bx)//48)-1,int(max(ax,bx)//48)+2):
            for v in range(int(min(ay,by)//48)-1,int(max(ay,by)//48)+2): C[u,v].append((ax,ay,bx,by,r[1]/2,k))
st=np.full(n,-1); sd=np.full(n,60.); cell=np.floor(T[:,:2]/48).astype(int); order=np.lexsort(cell.T); ce=cell[order]; br=np.nonzero(np.r_[True,(ce[1:]!=ce[:-1]).any(1),True])[0]
for a,b in zip(br,br[1:]):
    s=C.get(tuple(ce[a]))
    if not s: continue
    s=np.array(s); m=order[a:b]; p=T[m,:2][:,None]; d=s[:,2:4]-s[:,:2]; t=(((p-s[:,:2])*d).sum(2)/np.maximum((d*d).sum(1),1e-6)).clip(0,1); g=np.hypot(*(p-s[:,:2]-d*t[...,None]).transpose(2,0,1))-s[:,4]; k=g.argmin(1); sd[m]=np.minimum(g.min(1),60); st[m]=s[k,5].astype(int)
st[sd>28]=-1
np.savez_compressed('feat.npz',A=out[:,:nf],ok=ok,G=G.astype(np.float32),st=st,sd=sd.astype(np.float32),names=np.array(names)); print('done',n,'on a named street',(st>=0).sum(),'with aerial',ok.sum())
