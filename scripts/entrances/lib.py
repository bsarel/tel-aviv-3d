import os
import sys; sys.path.insert(0,os.path.expanduser('~/Documents/GitHub/tel-aviv-3d/.audit/work'))
import base; base.W=os.path.expanduser('~/Documents/GitHub/tel-aviv-3d/.audit/work/wt/entrances/')
from base import *
import collections
D=os.path.expanduser('~/Documents/GitHub/tel-aviv-3d/.audit/work/ref/entrances/data/')
XY=lambda g:((g['x']-LON0)*KX,(g['y']-LAT0)*KY)
def area(p): x,y=p[:,0],p[:,1]; return ((x*np.roll(y,-1)-np.roll(x,-1)*y).sum())/2
def load():
    B=buildings()
    # the page corrects the list before the doors are read: fixes.json, then the kinds; the same here
    F=json.load(open(W+'fixes.json')); K=json.load(open(W+'kinds.json'))
    for r in F['fix']:
        b=B[r[0]]; b['h']=r[2]/10; b['floors']=r[3]
        if r[4]>=0: b['style']=r[4]
        o=r[5] if len(r)>5 else None
        if o and o.get('p') and len(o['p'])==2*len(b['p']): b['p']=np.array(o['p'],float).reshape(-1,2)
    for i in F['drop']: B[i]['h']=0.0; B[i]['style']=8
    for i,k,st in K['b']: B[i]['style']=st; B[i]['kst']=st
    for i in K.get('old',[]): B[i]['style']=1; B[i]['kst']=1
    for b in B:
        if area(b['p'])<0: b['p']=b['p'][::-1].copy()
        b['c']=b['p'].mean(0); b['lo']=b['p'].min(0); b['hi']=b['p'].max(0)
    return B
def roads():
    b=rd('roads.b64.txt'); n,np_=struct.unpack('<II',b[:8]); C=np.frombuffer(b,'<i2',np_*2,8+12*n).reshape(-1,2)*QU; L=[]; off=0
    for i in range(n):
        cls,w,lanes,layer,fl,nm,k=struct.unpack('<BBBbHHH',b[8+i*12:18+i*12]); L.append(dict(cls=M['roadClasses'][cls],w=w/4,lanes=lanes,layer=layer,flags=fl,name=M['streets'][nm-1] if nm else '',p=C[off:off+k])); off+=k
    return L
class Grid:
    def __init__(s,c=30): s.c=c; s.g=collections.defaultdict(list)
    def add(s,lo,hi,v):
        for i in range(int(lo[0]//s.c),int(hi[0]//s.c)+1):
            for j in range(int(lo[1]//s.c),int(hi[1]//s.c)+1): s.g[i,j].append(v)
    def near(s,x,y,r=0):
        o=set()
        for i in range(int((x-r)//s.c),int((x+r)//s.c)+1):
            for j in range(int((y-r)//s.c),int((y+r)//s.c)+1): o.update(s.g.get((i,j),()))
        return o
def inside(p,x,y):
    a=p; b=np.roll(p,-1,0); m=(a[:,1]>y)!=(b[:,1]>y)
    if not m.any(): return False
    a,b=a[m],b[m]; return bool(((x<(b[:,0]-a[:,0])*(y-a[:,1])/(b[:,1]-a[:,1])+a[:,0]).sum())&1)
def edges(p): # a, unit tangent, length, outward normal (ccw ring)
    q=np.roll(p,-1,0)-p; L=np.hypot(*q.T); t=q/np.maximum(L,1e-9)[:,None]; return p,t,L,np.c_[t[:,1],-t[:,0]]
def segd(p,x,y):
    a,t,L,n=edges(p); d=np.array([x,y])-a; u=np.clip((d*t).sum(1),0,L); return np.hypot(*(a+t*u[:,None]-[x,y]).T),u
