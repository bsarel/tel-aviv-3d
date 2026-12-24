# buildings of the model as they are drawn now (fixes applied), with a grid for point and overlap questions, and register type by place
import sys; sys.path.insert(0,'ref/grounds')
from lib import *; import base
B=base.buildings(); FX=json.load(open('wt/grounds/fixes.json')); K=FX['kinds']; DROP=set(FX['drop'])
for b in B: b['k']='building'; b['p']=[(float(p[0]),float(p[1])) for p in b['p']]; b['c']=cen(b['p']); b['a']=area(b['p'])
for i,k,h,fl,*r in FX['fix']: 
    if i<len(B): B[i]['h']=h/10; B[i]['k']=K[k]; B[i]['floors']=fl
for i in DROP: 
    if i<len(B): B[i]['k']='drop'
GR=collections.defaultdict(list)
for b in B:
    xs=[p[0] for p in b['p']]; ys=[p[1] for p in b['p']]; b['bb']=(min(xs),min(ys),max(xs),max(ys))
    for i in range(int(b['bb'][0]//50),int(b['bb'][2]//50)+1):
        for j in range(int(b['bb'][1]//50),int(b['bb'][3]//50)+1): GR[i,j].append(b)
def at(x,y,drop=False): return [b for b in GR[int(x//50),int(y//50)] if (drop or b['k']!='drop') and b['bb'][0]<=x<=b['bb'][2] and b['bb'][1]<=y<=b['bb'][3] and inr(b['p'],x,y)]
def over(r,n=9): # buildings under a ring: {index: share of the ring}
    x0,y0,x1,y1=min(p[0] for p in r),min(p[1] for p in r),max(p[0] for p in r),max(p[1] for p in r); c=collections.Counter(); m=0
    for s in range(n):
        for t in range(n):
            x,y=x0+(x1-x0)*(s+.5)/n,y0+(y1-y0)*(t+.5)/n
            if inr(r,x,y):
                m+=1
                for b in at(x,y): c[b['i']]+=1
    return {i:v/max(1,m) for i,v in c.items()}
def rect(x,y,L,W,a): c,s=math.cos(math.radians(a)),math.sin(math.radians(a)); return [(x+c*u*L/2-s*v*W/2,y+s*u*L/2+c*v*W/2) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))]
def reg():
    F=json.load(open('gis/b513.json')); F=F['features'] if isinstance(F,dict) else F; o=[]
    for f in F:
        g=(f.get('geometry') or {}).get('rings')
        if g: q=[((p[0]-LON0)*KX,(p[1]-LAT0)*KY) for p in g[0]]; o.append((cen(q[:-1]),area(q),f['attributes'],q))
    return o
