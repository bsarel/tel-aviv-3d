# shared helpers: OSM shapes in map metres, aerial crops, polygon tests, city masks
import os
import json,math,os,sys,collections,numpy as np
W=os.path.expanduser('~/Documents/GitHub/tel-aviv-3d/.audit/work/'); G=W+'ref/grounds/'; os.chdir(W); sys.path.insert(0,W)
from PIL import Image,ImageDraw
LON0,LAT0,KX,KY=34.7935,32.0875,94314.5157,110950
xy=lambda p:((p['lon']-LON0)*KX,(p['lat']-LAT0)*KY)
def osm():
    out={}
    for f in ('ref/streets/osm_areas.json','ref/streets/osm_rels.json','ref/streets/osm_nodes.json','ref/grounds/osm_x.json'):
        for e in json.load(open(f))['elements']:
            k=(e['type'],e['id']); 
            if k in out or not e.get('tags'): continue
            r=[]; inn=[]
            if e['type']=='node': r=[[xy(e)]]
            elif e['type']=='way': r=[[xy(p) for p in e.get('geometry',[]) if p]]
            else:
                seg=[[xy(p) for p in m['geometry'] if p] for m in e.get('members',[]) if m.get('geometry') and m.get('role')!='inner']; inn=[[xy(p) for p in m['geometry'] if p] for m in e.get('members',[]) if m.get('geometry') and m.get('role')=='inner']
                while seg:
                    c=seg.pop(0); go=True
                    while go and math.dist(c[0],c[-1])>.05:
                        go=False
                        for i,s in enumerate(seg):
                            if math.dist(c[-1],s[0])<.05: c+=s[1:]; seg.pop(i); go=True; break
                            if math.dist(c[-1],s[-1])<.05: c+=s[::-1][1:]; seg.pop(i); go=True; break
                    r.append(c)
            out[k]=dict(t=e['type'],id=e['id'],g=e['tags'],r=r,inn=inn)
    return list(out.values())
def area(r): return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(r,r[1:]+r[:1])))/2
def cen(r): return (sum(p[0] for p in r)/len(r),sum(p[1] for p in r)/len(r))
_S={}
def sheet(i,j):
    if (i,j) not in _S:
        if len(_S)>8: _S.pop(next(iter(_S)))
        f=f'ortho/{i}_{j}.jpg'
        if not os.path.exists(f): _S[i,j]=None
        else:
            im=Image.open(f).convert('RGB'); s=im.size[0]; h=s*KX/KY; _S[i,j]=im.resize((3072,3072),Image.LANCZOS,box=(0,(s-h)/2,s,(s+h)/2))
    return _S[i,j]
T=1536
def crop(x0,y0,x1,y1): # 0.5 m per pixel, north up
    w,h=round((x1-x0)*2),round((y1-y0)*2); o=Image.new('RGB',(w,h))
    for i in range(math.floor(x0/T),math.floor(x1/T)+1):
        for j in range(math.floor(y0/T),math.floor(y1/T)+1):
            s=sheet(i,j)
            if s: o.paste(s,(round((i*T-x0)*2),round((y1-(j+1)*T)*2)))
    return o
def aer(x,y,w,px=500):
    return crop(x-w/2,y-w/2,x+w/2,y+w/2).resize((px,px),Image.LANCZOS)
def obb(r): # smallest rectangle: cx,cy,ux,uy,half length,half width (long axis first)
    P=np.array(r); best=None
    for a,b in zip(r,r[1:]+r[:1]):
        L=math.dist(a,b)
        if L<.02: continue
        u=np.array([(b[0]-a[0])/L,(b[1]-a[1])/L]); v=np.array([-u[1],u[0]]); s,t=P@u,P@v; A=np.ptp(s)*np.ptp(t)
        if best is None or A<best[0]: best=(A,u,v,s.min(),s.max(),t.min(),t.max())
    A,u,v,s0,s1,t0,t1=best; c=u*(s0+s1)/2+v*(t0+t1)/2; hl,hw=(s1-s0)/2,(t1-t0)/2
    if hw>hl: u,hl,hw=v,hw,hl
    return c[0],c[1],u[0],u[1],hl,hw
def inr(r,x,y):
    c=False; j=len(r)-1
    for i in range(len(r)):
        if (r[i][1]>y)!=(r[j][1]>y) and x<(r[j][0]-r[i][0])*(y-r[i][1])/(r[j][1]-r[i][1])+r[i][0]: c=not c
        j=i
    return c
def montage(items,out,px=300,cols=6,draw=None):
    o=Image.new('RGB',(cols*px,-(-len(items)//cols)*(px+14)),'white'); d=ImageDraw.Draw(o)
    for k,(n,x,y,w,rs) in enumerate(items):
        a=aer(x,y,w,px); q=ImageDraw.Draw(a); s=px/w
        for r in rs: q.line([((p[0]-x+w/2)*s,(w/2-(p[1]-y))*s) for p in r+r[:1]],fill='red')
        X,Y=k%cols*px,k//cols*(px+14); o.paste(a,(X,Y+14)); d.text((X+2,Y+1),n,fill='black')
    o.save(G+out,quality=88)
