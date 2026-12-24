import sys; sys.path.insert(0,'ref/grounds')
from bld import *; import pickle; from PIL import ImageFilter
PT=pickle.load(open(G+'pitch.pkl','rb')); AR=json.load(open('wt/grounds/areas.json')); C=[]
sys.setrecursionlimit(10**6)
for i in range(-4,4):
    for j in range(-5,4):
        s=sheet(i,j)
        if s is None: continue
        x0,y1=i*T,(j+1)*T; im=s.resize((T,T),Image.BOX).filter(ImageFilter.BoxBlur(1)); A=np.asarray(im).astype(np.int16); r,g,b=A[...,0],A[...,1],A[...,2]
        for tag,m in (('blue',(b-r>22)&(b>=g-6)&(b>70)&(b<215)&(g-r>4)),('green',(g-r>13)&(b-r>3)&(g>=b-2)&(g>88)),('red',(r-g>7)&(b-g>0)&(r>84)&(r<165))):
            M=Image.fromarray((m*255).astype('uint8')); d=ImageDraw.Draw(M); P=lambda R:[(p[0]-x0,y1-p[1]) for p in R]
            for q in PT:
                if x0-40<q['b'][0]<x0+T+40 and y1-T-40<q['b'][1]<y1+40: d.polygon(P(q['r']),fill=0,outline=0,width=9)
            for q in AR:
                if q['k'] in('swimming_pool','water','sea') and x0-300<q['r'][0][0]<x0+T+300: d.polygon(P([(q['r'][0][k],q['r'][0][k+1]) for k in range(0,len(q['r'][0]),2)]),fill=0)
            for q in B:
                if q['k']!='drop' and q['bb'][2]>x0 and q['bb'][0]<x0+T and q['bb'][3]>y1-T and q['bb'][1]<y1: d.polygon(P(q['p']),fill=0)
            m=np.asarray(M)>0; vis=np.zeros(m.shape,bool)
            for y,x in zip(*np.nonzero(m)):
                if vis[y,x]: continue
                st=[(y,x)]; vis[y,x]=1; c=[]
                while st:
                    a,e=st.pop(); c.append((a,e))
                    for u,v in((a+1,e),(a-1,e),(a,e+1),(a,e-1)):
                        if 0<=u<T and 0<=v<T and m[u,v] and not vis[u,v]: vis[u,v]=1; st.append((u,v))
                if not 170<len(c)<1300: continue
                K=np.array(c); X=np.c_[x0+K[:,1]+.5,y1-K[:,0]-.5]; hull=X[np.unique(np.r_[[ (X@np.array([math.cos(t),math.sin(t)])).argmax() for t in np.linspace(0,6.283,40)]])]; best=None
                for t in np.linspace(0,math.pi/2,46)[:-1]:
                    u=np.array([math.cos(t),math.sin(t)]); v=np.array([-u[1],u[0]]); s1,s2=hull@u,hull@v; a=np.ptp(s1)*np.ptp(s2)
                    if best is None or a<best[0]: best=(a,t,s1.min(),s1.max(),s2.min(),s2.max())
                a,t,p0,p1,q0,q1=best; L,W_=p1-p0+1,q1-q0+1; u=np.array([math.cos(t),math.sin(t)]); v=np.array([-u[1],u[0]]); ce=u*(p0+p1)/2+v*(q0+q1)/2
                if W_>L: L,W_,t=W_,L,t+math.pi/2
                if len(c)/(L*W_)<.72 or L>48 or W_<9 or L/W_>2.6: continue
                C.append((float(ce[0]),float(ce[1]),float(L),float(W_),math.degrees(t),tag,[int(z) for z in A[K[:,0],K[:,1]].mean(0)]))
print(len(C),collections.Counter(c[5] for c in C)); pickle.dump(C,open(G+'newc.pkl','wb'))
montage([(f"{k} {c[5]} {c[2]:.0f}x{c[3]:.0f}",c[0],c[1],52,[rect(*c[:5])]) for k,c in enumerate(C)][:340],'nc.jpg',95,20)
