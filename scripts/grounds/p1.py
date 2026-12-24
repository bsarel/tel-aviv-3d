from lib import *
import pickle
O=osm(); L=[]
for e in O:
    g=e['g']; l=g.get('leisure')
    if l not in('pitch','track') or e['t']=='node' or not e['r'] or len(e['r'][0])<4: continue
    r=e['r'][0]
    if math.dist(r[0],r[-1])<.1: r=r[:-1]
    b=obb(r); c=crop(b[0]-2,b[1]-2,b[0]+2,b[1]+2)
    # median colour inside the rectangle, away from the edge
    x0,y0=min(p[0] for p in r),min(p[1] for p in r); x1,y1=max(p[0] for p in r),max(p[1] for p in r)
    A=np.asarray(crop(x0,y0,x1,y1)).reshape(-1,3) if (x1-x0)>1 else np.zeros((1,3)); S=[]
    im=np.asarray(crop(x0,y0,x1,y1)); 
    for s in np.linspace(-.85,.85,25):
        for t in np.linspace(-.85,.85,17):
            X=b[0]+b[2]*s*b[4]-b[3]*t*b[5]; Y=b[1]+b[3]*s*b[4]+b[2]*t*b[5]
            if inr(r,X,Y):
                q=im[min(im.shape[0]-1,max(0,int((y1-Y)*2))),min(im.shape[1]-1,max(0,int((X-x0)*2)))]; S.append(q)
    col=np.median(S,0) if S else np.zeros(3)
    L.append(dict(id=e['id'],t=e['t'],l=l,sport=g.get('sport'),surf=g.get('surface'),name=g.get('name'),r=r,b=b,col=[int(v) for v in col],g=g,inn=e['inn']))
L.sort(key=lambda q:(q['sport'] or '',-q['b'][4]*q['b'][5]))
pickle.dump(L,open(G+'pitch.pkl','wb'))
import sys
sel=[(i,q) for i,q in enumerate(L) if q['l']=='pitch' and not q['sport']]
print(len(L),len(sel), sum(1 for q in L if sum(q['col'])==0))
for k in range(0,len(sel),63): montage([(f"{i} {q['b'][4]*2:.0f}x{q['b'][5]*2:.0f} {q['col']}",q['b'][0],q['b'][1],max(30,q['b'][4]*2.6),[q['r']]) for i,q in sel[k:k+63] if sum(q['col'])],f'pu{k//63}.jpg',200,9)
