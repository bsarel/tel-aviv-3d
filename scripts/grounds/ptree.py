# newtrees.npy -> wt/grounds/groundtrees.bin: kinds from the surveyed trees nearby, or by place
import sys; sys.path.insert(0,'ref/grounds')
from bld import *; import struct,base64
rng=np.random.default_rng(9); N=np.load(G+'newtrees.npy'); tb=base64.b64decode(open('wt/grounds/trees.b64.txt').read()); NT=struct.unpack('<I',tb[:4])[0]
D=np.frombuffer(tb,dtype=[('x','<i2'),('y','<i2'),('s','u1'),('q','u1'),('r','u1'),('h','u1')],count=NT,offset=4); m=np.isin(D['q'],(0,1))&~np.isin(D['s'],(0,1,2,15,21,17,24,25,26,16,4)); X,Y,S=D['x'][m]*base.QU,D['y'][m]*base.QU,D['s'][m]
g=collections.defaultdict(list)
for x,y,s in zip(X,Y,S): g[int(x//60),int(y//60)].append((x,y,int(s)))
R=[1.0]*28; H=dict(zip(range(28),[6.6,14,10,4.6,10,16,8.8,8.2,4.8,9.6,6.8,8.8,11,9.6,5.4,7.5,10,3.4,5.4,8.2,9,7.4,10,3.3,2.2,2.8,2.4,15])); RR=dict(zip(range(28),[2.8,1.9,3.9,2.3,1,4.4,4.6,3.8,2.7,4.2,4.6,5.6,3.4,5,2.4,3.2,3.4,1.6,2.8,2.2,3.1,3,4.4,1.6,1.4,1.6,1.3,2.6]))
ZONE=[(1000,4650,260,[5,5,5,8]),(950,3850,200,[5,5,12]),(350,4700,200,[5,5,12]),(1230,2300,220,[8,8,5,12]),(610,1000,190,[12,12,9]),(-170,2280,190,[5,12,6]),(-2165,-4463,95,[23,23,3])]
out=[]; c=collections.Counter()
for x,y,k,r,Yl,gi in N:
    if abs(x)>6700 or abs(y)>7500: continue
    k=int(k); s=None
    if k==15: s=23
    elif k==14: s=4 if rng.random()<.6 else 12
    elif k in(11,13): s=24 if rng.random()<.45 else 8 if rng.random()<.6 else 18
    for a,b,q,L in ZONE:
        if math.hypot(x-a,y-b)<q and k!=14: s=L[rng.integers(len(L))]
    if s is None: # clumps of 25 m keep to one or two kinds, taken from surveyed trees nearby
        hh=np.random.default_rng(abs(hash((int(x//25),int(y//25))))%2**32); pool=[t[2] for i in(-1,0,1) for j in(-1,0,1) for t in g[int(x//60)+i,int(y//60)+j]] or [12,5,6,9,18,19]; s=pool[hh.integers(len(pool))] if rng.random()<.75 else pool[rng.integers(len(pool))]
    if s==4: r=min(r,1.3)*rng.uniform(.8,1.1)
    elif s==24: r=min(r,2.0)
    elif s==23: r=min(r,2.1)
    h=H[s]*min(1.35,max(.65,(r/RR[s])**.6))*rng.uniform(.88,1.14); out.append(struct.pack('<hhBBBB',round(x/base.QU),round(y/base.QU),s,6,min(255,round(r*10)),min(255,round(h*10)))); c[s]+=1
open('wt/grounds/groundtrees.bin','wb').write(struct.pack('<I',len(out))+b''.join(out)); print(len(out),c)
