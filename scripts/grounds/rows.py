# crowns in streets: the 2022 aerial against the trees the page draws. Usage: rows.py <dump.csv> <out prefix> [cand]
import sys; sys.path[:0]=['ref/grounds','ref/bridges']
from bld import *; import roads as RR; from PIL import ImageFilter
RR.P=W+'wt/grounds/'; RR.M=json.load(open(RR.P+'meta.json'))
box_=lambda a,r:np.asarray(Image.fromarray(np.clip(a,0,255).astype('uint8')).filter(ImageFilter.BoxBlur(r))).astype('f4')
CL={'residential','living_street','tertiary','secondary','primary','unclassified','pedestrian','trunk'}
ROAD=[r for r in RR.roads() if r['c'] in CL and r['name'] and r['layer']==0 and not r['fl']&4]
AR=json.load(open('wt/grounds/areas.json')); GREEN={'park','garden','village_green','meadow','grassland','scrub','wood','forest','cemetery','recreation_ground','wetland','grass'}
HB=collections.defaultdict(list)
for b in {b['i']:b for v in GR.values() for b in v}.values():
    if b['k'] not in('drop','canopy') and b['a']>60: HB[int(b['c'][0]//30),int(b['c'][1]//30)].append(b['c'])
def houses(x,y): return any(math.dist(c,(x,y))<34 for i in(-1,0,1) for j in(-1,0,1) for c in HB.get((int(x//30)+i,int(y//30)+j),()))
SEG=[]; names=sorted({r['name'] for r in ROAD}); NI={n:i+1 for i,n in enumerate(names)}
for r in ROAD:
    for a,b in zip(r['p'],r['p'][1:]):
        n=max(1,int(math.dist(a,b)//20)); P=[(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n) for k in range(n+1)]
        for p,q in zip(P,P[1:]):
            if houses((p[0]+q[0])/2,(p[1]+q[1])/2): SEG.append((p,q,r['w'],NI[r['name']]))
def load(f): return np.array([[float(v) for v in l.split(',')] for l in open(f)],'f4')
def crownmask(im):
    a=np.asarray(im).astype('f4'); s=a.sum(2); L=s/3; gi=(2*a[...,1]-a[...,0]-a[...,2])/(s+1); g=box_(np.clip(gi*3+.3,0,1)*255,2)/255; Lb=box_(L,2); tx=box_((np.abs(L-box_(L,2))>3.4)*255.,4)/255
    m=(g>np.where(Lb<50,.72,.585))&(Lb<112)&((tx>.36)|(Lb<60)); m=box_(m*255.,2)>140; return m,(s>20)&(s<745)
def run(dump,want=False):
    T0=load(dump); st=collections.defaultdict(lambda:np.zeros(6)); C=[]
    for i in range(-4,4):
        for j in range(-5,4):
            im=sheet(i,j)
            if im is None: continue
            x0,y1=i*T,(j+1)*T; n=T*2; q=lambda p:((p[0]-x0)*2,(y1-p[1])*2)
            near=[g for g in SEG if x0-20<g[0][0]<x0+T+20 and y1-T-20<g[0][1]<y1+20]
            if not near: continue
            m,seen=crownmask(im); band=Image.new('I',(n,n),0); d=ImageDraw.Draw(band)
            for a,b,w,k in near: d.line([q(a),q(b)],fill=k,width=int((w+12)*2))
            band=np.asarray(band); ex=Image.new('L',(n,n),0); de=ImageDraw.Draw(ex)
            for a in AR:
                if a['k'] in GREEN: r=a['r'][0]; de.polygon([q((r[k],r[k+1])) for k in range(0,len(r),2)],fill=1)
            for b in {b['i']:b for gi_ in range(int(x0//50)-1,int((x0+T)//50)+2) for gj in range(int((y1-T)//50)-1,int(y1//50)+2) for b in GR.get((gi_,gj),())}.values():
                if b['k'] not in('drop','canopy'): de.polygon([q(p) for p in b['p']],fill=1)
            ex=np.asarray(ex)>0; dr=Image.new('L',(n,n),0); dd=ImageDraw.Draw(dr); wide=Image.new('L',(n,n),0); dw=ImageDraw.Draw(wide)
            for x,y,k,s,r,h in T0[(T0[:,0]>x0-8)&(T0[:,0]<x0+T+8)&(T0[:,1]>y1-T-8)&(T0[:,1]<y1+8)&(T0[:,4]>.9)]:
                u,v=q((x,y)); dd.ellipse([u-2*r,v-2*r,u+2*r,v+2*r],fill=1); R=2*(r+1.2); dw.ellipse([u-R,v-R,u+R,v+R],fill=1)
            dr=np.asarray(dr)>0; wide=np.asarray(wide)>0; B=np.where(seen&~ex,band,0); f=B.ravel(); K=len(names)+1
            for c,v in enumerate((B>0,m,m&dr,m&~wide,dr&~m)): 
                for k,z in enumerate(np.bincount(f,weights=(v&(B>0)).ravel()*.25,minlength=K)):
                    if z and k: st[k][c]+=z
            if want:
                g=m&~wide&(B>0); 
                for r in(10,9,8,7,6,5,4): # half metres to pixels: radius r*0.5 m, largest first
                    fr=box_(g*255.,max(1,int(r*.8)))/255; ok=fr>.80; fr8=(fr*200).astype('uint8'); pk=np.argwhere(ok&(fr8==np.asarray(Image.fromarray(fr8).filter(ImageFilter.MaxFilter(5))))); pk=pk[np.argsort(-fr[pk[:,0],pk[:,1]])]
                    g=g.copy(); yy,xx=np.ogrid[-r:r+1,-r:r+1]; D=(yy*yy+xx*xx<=r*r)
                    for v,u in pk:
                        if not g[v,u] or v<r or u<r or v>=n-r or u>=n-r: continue
                        w=g[v-r:v+r+1,u-r:u+r+1]
                        if (w&D).sum()<.78*D.sum(): continue
                        C.append((x0+u/2+.25,y1-v/2-.25,r/2,int(band[v,u]))); R=int(r*1.25); y_,x_=np.ogrid[-R:R+1,-R:R+1]; v0,u0=max(0,v-R),max(0,u-R); sub=g[v0:v+R+1,u0:u+R+1]; sub[(y_*y_+x_*x_<=R*R)[v0-(v-R):v0-(v-R)+sub.shape[0],u0-(u-R):u0-(u-R)+sub.shape[1]]]=False
    return st,C
if __name__=='__main__':
    st,C=run(sys.argv[1],len(sys.argv)>3); ln=collections.Counter()
    for a,b,w,k in SEG: ln[k]+=math.dist(a,b)
    R=[(names[k-1],round(ln[k]),*[round(v) for v in s[:5]]) for k,s in st.items()]; R.sort(key=lambda r:-r[5])
    t=np.array([r[1:] for r in R]).sum(0); print('streets',len(R),'km',t[0]/1000,'band m2',t[1],'crown in aerial',t[2],'of it under our trees',t[3],'gap',t[4],'ours without crown',t[5])
    import csv; w=csv.writer(open('ref/grounds/'+sys.argv[2]+'.csv','w')); w.writerow(['street','length m','band m2','crown m2 in the aerial','covered by our trees m2','gap m2','our crowns without one in the aerial m2']); w.writerows(R)
    for r in R[:12]: print(r[0][::-1],r[1:])
    if C: json.dump(C,open('ref/grounds/'+sys.argv[2]+'_c.json','w')); print('candidates',len(C),collections.Counter(c[2] for c in C))
