#!/usr/bin/env python
# Ground tiles inside parks, gardens, lawns, scrub and cemeteries: calm lawns, beds and paths instead of islands.
#   python parks_gnd.py <gnd folder>
# Runs after ground.py and tiles.py of the streets work. Safe to run twice: new classes come from the aerial and the map only, and paving
# is either kept (KEEP below) or turned into planting, so a second run finds nothing left to change.
# KEEP: paving under a mapped path, mapped plazas, playgrounds, courts and car parks, paved squares seen in the aerial, the middles of the
# boulevards (places.json), Rothschild's promenade and Kikar HaMedina, all of which streets stamps by hand.
import os
import sys,os,json,math; GND=os.path.abspath(sys.argv[1])
import numpy as np; from PIL import Image,ImageDraw,ImageFilter
W=os.path.expanduser('~/Documents/GitHub/tel-aviv-3d/.audit/work/'); os.chdir(W); sys.path.insert(0,W+'ref/grounds')
from lib import crop,xy
SITE=os.path.dirname(GND) if os.path.exists(os.path.join(os.path.dirname(GND),'areas.json')) else W+'wt/grounds'
AR=json.load(open(SITE+'/areas.json')); GREEN={'park','garden','garden_tlv','grass','village_green','meadow','grassland','scrub','wood','forest','cemetery','recreation_ground','wetland'}
WILD={'scrub','meadow','grassland','wetland'}; STAY={'plaza','playground','parking','pitch','track','swimming_pool','water','pier','stadium','dog_park','construction','sea','beach','sand','railway'}
HW=json.load(open('ref/streets/osm_hw.json'))['elements']; T=1024; M=48
# three places outside the green areas that were drawn as tarmac (agreed with the coordinator): outline, class for bare and for overgrown ground
NAMED={'dune -4790,-6090':([(-4868,-6165),(-4848,-6040),(-4800,-5968),(-4728,-5985),(-4692,-6050),(-4734,-6108),(-4794,-6158)],8,7,(1,)),'field -4480,-5850':([(-4478,-5796),(-4392,-5848),(-4446,-5912),(-4470,-5916),(-4523,-5862)],8,7,(1,)),'depot -700,-4660':([(-783,-4668),(-760,-4596),(-694,-4590),(-655,-4640),(-655,-4668),(-668,-4694),(-752,-4700)],1,1,(2,3,4,5,6,7,8,9))}
def rast(rings,x0,y0,n,fill=1,im=None):
    im=im or Image.new('L',(n,n),0); d=ImageDraw.Draw(im)
    for r in rings: d.polygon([(p[0]-x0,y0+n-p[1]) for p in r],fill=fill)
    return im
blur=lambda a,r:np.asarray(Image.fromarray(np.clip(a*255,0,255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype('f4')/255
def comps(m): # connected pieces of a mask, by union of runs
    h,w=m.shape; par=[]; lab=np.zeros(m.shape,'i4'); prev=[]
    def find(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    for y in range(h):
        d=np.diff(np.r_[0,m[y].astype('i1'),0]); s=np.nonzero(d==1)[0]; e=np.nonzero(d==-1)[0]; cur=[]; k=0
        for a,b in zip(s,e):
            i=len(par); par.append(i)
            for c,q,j in prev:
                if c<b and q>a: ra,rb=find(i),find(j); par[max(ra,rb)]=min(ra,rb)
            lab[y,a:b]=i+1; cur.append((a,b,i))
        prev=cur
    if not par: return lab,np.zeros(1,'i8')
    root=np.array([0]+[find(i)+1 for i in range(len(par))]); lab=root[lab]; return lab,np.bincount(lab.ravel())
def despeck(c,ok,least): # pieces smaller than `least` metres join what surrounds them
    for _ in range(2):
        for k in (6,7,8):
            lab,n=comps((c==k)&ok); sm=(lab>0)&(n[lab]<least)
            if not sm.any(): continue
            o=[q for q in(6,7,8) if q!=k]; v=np.stack([blur(((c==q)&ok).astype('f4'),4) for q in o]); c=np.where(sm,np.array(o,'uint8')[v.argmax(0)],c)
    return c
boxes=[]; pj=SITE+'/places.json'; BOUL=[]
for b in (json.load(open(pj)).get('boul') or []) if os.path.exists(pj) else []: BOUL.append(([(b['p'][i],b['p'][i+1]) for i in range(0,len(b['p']),2)],max(b['f'])))
for e in HW:
    if (e.get('tags') or {}).get('name')=='שדרות רוטשילד' and e.get('geometry'): BOUL.append(([xy(p) for p in e['geometry'] if p],19))
for a in AR:
    if a['k'] in GREEN or a['k'] in STAY: r=[[(q[i],q[i+1]) for i in range(0,len(q),2)] for q in a['r']]; o=np.array(r[0]); boxes.append((a['k'],r,o.min(0),o.max(0)))
inside=outside=0; named={k:0 for k in NAMED}
for f in sorted(os.listdir(GND)):
    if not f.endswith('.webp'): continue
    I,J=map(int,f[:-5].split('_')); im=np.asarray(Image.open(os.path.join(GND,f)).convert('RGB'))[...,0].copy(); old=np.round(im[:T]/20).astype('uint8')
    n=T+2*M; x0,y0=I*T-M,J*T-M; hit=[b for b in boxes if b[2][0]<x0+n and b[3][0]>x0 and b[2][1]<y0+n and b[3][1]>y0]; nm=[k for k,v in NAMED.items() if any(x0+M<=p[0]<x0+M+T and y0+M<=p[1]<y0+M+T for p in v[0])]
    if not any(b[0] in GREEN for b in hit) and not nm: continue
    g=Image.new('L',(n,n),0); d=ImageDraw.Draw(g)
    for k,r,_,_ in hit:
        if k in GREEN:
            rast(r[:1],x0,y0,n,1,g)
            if len(r)>1: rast(r[1:],x0,y0,n,0,g)
    for k,r,_,_ in hit:
        if k in STAY: rast(r[:1],x0,y0,n,0,g)
    dg=ImageDraw.Draw(g); L_=lambda P:[(p[0]-x0,y0+n-p[1]) for p in P]
    for b in BOUL: dg.line(L_(b[0]),fill=0,width=round(2*b[1]+4))
    dg.ellipse([-362-131-x0,y0+n+75-131,-362+131-x0,y0+n+75+131],fill=0)
    st=Image.new('L',(n,n),0); ds=ImageDraw.Draw(st); pt=Image.new('L',(n,n),0); dp=ImageDraw.Draw(pt)
    WD={'motorway':16,'trunk':15,'primary':14,'secondary':13,'tertiary':11,'residential':10,'unclassified':9,'living_street':8,'service':5.5,'busway':8,'motorway_link':9,'trunk_link':9,'primary_link':9,'secondary_link':9,'tertiary_link':8,'construction':9}
    for e in HW:
        h=(e.get('tags') or {}).get('highway'); q=e.get('geometry')
        if not h or not q: continue
        b=e.get('_b')
        if b is None: P=[xy(p) for p in q if p]; A=np.array(P); b=e['_b']=(P,A.min(0),A.max(0))
        if b[1][0]>x0+n+20 or b[2][0]<x0-20 or b[1][1]>y0+n+20 or b[2][1]<y0-20: continue
        L=[(p[0]-x0,y0+n-p[1]) for p in b[0]]
        if h in WD: ds.line(L,fill=1,width=round(WD[h]+7))
        elif h in('footway','path','cycleway','pedestrian','track','steps','bridleway'): dp.line(L,fill=1,width=4 if h!='pedestrian' else 6)
    g=(np.asarray(g)>0)&~(np.asarray(st)>0); path=np.asarray(pt)>0
    a=np.asarray(crop(x0,y0,x0+n,y0+n).resize((n,n),Image.BOX)).astype('f4'); s=a.sum(2); seen=(s>20)&(s<745); L=s/3; gi=(2*a[...,1]-a[...,0]-a[...,2])/(s+1); rb=(a[...,0]-a[...,2])/(s+1)
    tx=blur((np.abs(L-blur(L/255,1.5)*255)>4).astype('f4'),4); G=blur(np.clip(gi*3+.3,0,1),5); R=blur(np.clip(rb*3+.3,0,1),5); dark=blur((L<62).astype('f4'),4)
    bed=(tx>.42)&(dark>.35)&(G>.45); dry=(G<.47)&(R>.31)&~bed
    c=np.where(bed,7,np.where(dry,8,6)).astype('uint8'); v=np.stack([blur((c==k).astype('f4'),3.5) for k in(6,7,8)]); c=np.array([6,7,8],'uint8')[v.argmax(0)]; c=despeck(c,g,160)
    w_=Image.new('L',(n,n),0) # open land that nobody waters: olive scrub and bare earth, no lawn green (August aerial, and December is no greener before the rains)
    for k,r,_,_ in hit:
        if k in WILD: rast(r[:1],x0,y0,n,1,w_)
    for k,r,_,_ in hit:
        if k in GREEN-WILD: rast(r[:1],x0,y0,n,0,w_)
    w_=np.asarray(w_)>0; lush=blur((gi>.10).astype('f4'),6)>.6; bare_=despeck(np.where((G<.42)&(R>.36)|(blur((L>112).astype('f4'),3)>.5),8,7).astype('uint8'),w_,60); c=np.where(w_&~lush,bare_,c)
    c[~seen&~w_]=6; new=old.copy(); mi=slice(M,M+T); gg=g[mi,mi]; cc=c[mi,mi]; pp=path[mi,mi]
    # KEEP: paving under a mapped path or on a mapped place, the ground of houses (0), stamped surfaces the parks module draws over
    hard=np.isin(old,(1,2,3,4,5,9,10)); pav=(blur(((L>98)&(np.abs(gi)<.05)&(rb<.12)).astype('f4'),3)>.6)&g&~w_; lab,nn=comps(pav); pp=pp|((nn[lab]>=260)&(lab>0))[mi,mi]
    ch=gg&(old!=0)&~(hard&pp); new[ch]=cc[ch]


    for k in nm:
        P,bare,wild,only=NAMED[k]; m=np.asarray(rast([P],I*T,J*T,T))>0; m&=np.isin(old,only)&~gg&((np.asarray(st)[mi,mi]==0)|(bare==1)); q=np.where(cc==7,wild,bare) if bare!=1 else np.full(cc.shape,1); new[m]=q[m]; named[k]+=int((new!=old)[m].sum()); D=m
    df=new!=old; ins=int((df&gg).sum()); inside+=ins; no=df&~gg
    for k in nm: no&=~(np.asarray(rast([NAMED[k][0]],I*T,J*T,T))>0)
    outside+=int(no.sum())
    if df.any(): im[:T]=new*20; Image.fromarray(im).convert('RGB').save(os.path.join(GND,f),'WEBP',lossless=True,quality=100,method=5)
print('named places:',named); print(f'parks_gnd: changed {inside} pixels inside green areas, {outside} outside (the three named places apart: {sum(named.values())})')
