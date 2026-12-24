import sys; sys.path.insert(0,'ref/grounds')
from bld import *; import pickle
AR=json.load(open('wt/grounds/areas.json')); MP=[]
for a in AR:
    if a['k'] in('swimming_pool','water','pitch','track','sea','beach','playground'): r=a['r'][0]; r=[(r[i],r[i+1]) for i in range(0,len(r),2)]; MP.append((a['k'],r))
PT=pickle.load(open(G+'pitch.pkl','rb')); V=[]
for i in range(-4,4):
    for j in range(-5,4):
        s=sheet(i,j)
        if s is None: continue
        x0,y1=i*T,(j+1)*T; A=np.asarray(s).astype(np.int16); R_,G_,B_=A[...,0],A[...,1],A[...,2]
        m=(B_>112)&(B_-R_>38)&(G_-R_>22)&(B_-G_>-14)&(B_-G_<52)
        M=Image.fromarray((m*255).astype('uint8')); d=ImageDraw.Draw(M); P=lambda r:[((p[0]-x0)*2,(y1-p[1])*2) for p in r]
        for k,r in MP:
            if any(x0-5<p[0]<x0+T+5 and y1-T-5<p[1]<y1+5 for p in r[:1]): d.polygon(P(r),fill=0,outline=0,width=6)
        for q in PT:
            if x0-5<q['b'][0]<x0+T+5 and y1-T-5<q['b'][1]<y1+5: d.polygon(P(q['r']),fill=0,outline=0,width=8)
        for b in B:
            if b['k']!='drop' and b['bb'][2]>x0 and b['bb'][0]<x0+T and b['bb'][3]>y1-T and b['bb'][1]<y1: d.polygon(P(b['p']),fill=0,outline=0,width=2)
        m=np.asarray(M)>0; vis=np.zeros(m.shape,bool); ys,xs=np.nonzero(m)
        for y,x in zip(ys,xs):
            if vis[y,x]: continue
            st=[(y,x)]; vis[y,x]=True; c=[]
            while st:
                a,b=st.pop(); c.append((a,b))
                for u,v in((a+1,b),(a-1,b),(a,b+1),(a,b-1)):
                    if 0<=u<3072 and 0<=v<3072 and m[u,v] and not vis[u,v]: vis[u,v]=True; st.append((u,v))
            n=len(c)/4
            if not 12<n<220: continue
            C=np.array(c); X=x0+C[:,1]/2+.25; Y=y1-C[:,0]/2-.25; q=np.c_[X-X.mean(),Y-Y.mean()]; w,ve=np.linalg.eigh(q.T@q/len(q)); u=ve[:,1]; s_,t=q@u,q@np.array([-u[1],u[0]]); L,Wd=np.ptp(s_)+.5,np.ptp(t)+.5
            fill=n/(L*Wd); col=A[C[:,0],C[:,1]].mean(0)
            if fill<.58 or Wd<2.4 or L/Wd>4.2 or L>26: continue
            # smooth inside: a car or a tarpaulin is not
            V.append((float(X.mean()+u[0]*(s_.max()+s_.min())/2-u[1]*(t.max()+t.min())/2),float(Y.mean()+u[1]*(s_.max()+s_.min())/2+u[0]*(t.max()+t.min())/2),float(L),float(Wd),math.degrees(math.atan2(u[1],u[0])),float(fill),[int(v) for v in col]))
print(len(V)); pickle.dump(V,open(G+'vpool.pkl','wb'))
rng=np.random.default_rng(1); ix=sorted(rng.permutation(len(V))[:260])
montage([(f"{k} {V[k][2]:.0f}x{V[k][3]:.0f}",V[k][0],V[k][1],24,[rect(*V[k][:5])]) for k in ix],'vp.jpg',88,20)
