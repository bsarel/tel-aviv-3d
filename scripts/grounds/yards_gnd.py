#!/usr/bin/env python
# Ground tiles in the yards of houses, on building plots and open land outside the green areas: gardens, lawns, bare earth and
# asphalt lots as the municipal aerial of 2022 shows them, instead of one pale paving.
#   python yards_gnd.py <gnd folder>        Runs AFTER ground.py and tiles.py (streets) and AFTER parks_gnd.py. Safe to run twice.
# It may change only: 9 (yard) more than 2.5 m from a carriageway; 2, 3, 4, 5 (paving) more than 6 m from one and off every mapped
# path, square, playground, court and car park; 1 (asphalt) only where no road or car park is mapped within 3.5 m and the aerial shows earth
# or plants. It writes only 6, 7, 8 (also where the aerial does not reach, for the pale default slabs more than 40 m from any house) and, for lots of 300 m2 and more, 1. On open land of 900 m2 and more, over 40 m from any house, it may also turn 6 into 7 or 8 and 7, 8 into each other. Never touched: 0 (houses), 10 and green areas.
import os
import sys,os,json,math; GND=os.path.abspath(sys.argv[1])
import numpy as np; from PIL import Image,ImageDraw,ImageFilter
W=os.path.expanduser('~/Documents/GitHub/tel-aviv-3d/.audit/work/'); os.chdir(W); sys.path.insert(0,W+'ref/grounds')
from lib import crop,xy
SITE=os.path.dirname(GND) if os.path.exists(os.path.join(os.path.dirname(GND),'areas.json')) else W+'wt/grounds'
AR=json.load(open(SITE+'/areas.json')); T=1024; M=48; pj=SITE+'/places.json'; PL=json.load(open(pj)) if os.path.exists(pj) else {}
GREEN={'park','garden','garden_tlv','grass','village_green','meadow','grassland','scrub','wood','forest','cemetery','recreation_ground','wetland'}
STAY={'plaza','playground','parking','pitch','track','swimming_pool','water','pier','stadium','dog_park','sea','beach','sand','railway'}
WD={'motorway':16,'trunk':15,'primary':14,'secondary':13,'tertiary':11,'residential':10,'unclassified':9,'living_street':8,'service':5.5,'busway':8,'motorway_link':9,'trunk_link':9,'primary_link':9,'secondary_link':9,'tertiary_link':8,'construction':9}
HW=[]
for e in json.load(open('ref/streets/osm_hw.json'))['elements']:
    h=(e.get('tags') or {}).get('highway')
    if h and e.get('geometry'): P=[xy(p) for p in e['geometry'] if p]; A=np.array(P); HW.append((h,P,A.min(0),A.max(0)))
ROOT=json.load(open(SITE+'/meta.json')) if os.path.exists(SITE+'/meta.json') else {'rails':[]}
RAIL=[[(r['p'][i],r['p'][i+1]) for i in range(0,len(r['p']),2)] for r in ROOT['rails'] if not r.get('tunnel')]
blur=lambda a,r:np.asarray(Image.fromarray(np.clip(a*255,0,255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype('f4')/255
def comps(m):
    h,w=m.shape; par=[]; lab=np.zeros(m.shape,'i4'); prev=[]
    def find(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    for y in range(h):
        d=np.diff(np.r_[0,m[y].astype('i1'),0]); s=np.nonzero(d==1)[0]; e=np.nonzero(d==-1)[0]; cur=[]
        for a,b in zip(s,e):
            i=len(par); par.append(i)
            for c,q,j in prev:
                if c<b and q>a: ra,rb=find(i),find(j); par[max(ra,rb)]=min(ra,rb)
            lab[y,a:b]=i+1; cur.append((a,b,i))
        prev=cur
    if not par: return lab,np.zeros(1,'i8')
    root=np.array([0]+[find(i)+1 for i in range(len(par))]); lab=root[lab]; return lab,np.bincount(lab.ravel())
def big(m,least): lab,n=comps(m); return (lab>0)&(n[lab]>=least)
BX=[(a['k'],[[(q[i],q[i+1]) for i in range(0,len(q),2)] for q in a['r']]) for a in AR if a['k'] in GREEN|STAY]; BX=[(k,r,np.array(r[0]).min(0),np.array(r[0]).max(0)) for k,r in BX]
ESHKOL=[[(q[k],q[k+1]) for k in range(0,len(q),2)] for a in AR if a['k']=='construction' for q in a['r'][:1] if min(q[::2])<-900<max(q[::2]) and min(q[1::2])<1950<max(q[1::2]) and len(q)>8 and max(q[::2])-min(q[::2])>500]
SITE5012=[(-576.0,-3108.1),(-572.6,-3109.9),(-504.8,-3114.4),(-500.4,-3054.3),(-518.3,-3052.9),(-523.2,-3054.0),(-573.5,-3051.8)]
SITES=[[(q[k],q[k+1]) for k in range(0,len(q),2)] for a in AR if a['k']=='construction' for q in a['r'][:1]]
S={k:0 for k in('yard m2 seen','green in the aerial','green before','green after','to lawn','to planting','to earth','to asphalt','false asphalt gone','pale default slabs on open land to earth','open land calmed')}; forbidden=0
for f in sorted(os.listdir(GND)):
    if not f.endswith('.webp'): continue
    I,J=map(int,f[:-5].split('_')); im=np.asarray(Image.open(os.path.join(GND,f)).convert('RGB'))[...,0].copy(); old=np.round(im[:T]/20).astype('uint8'); n=T+2*M; x0,y0=I*T-M,J*T-M; mi=slice(M,M+T)
    mk=lambda:Image.new('L',(n,n),0); L_=lambda P:[(p[0]-x0,y0+n-p[1]) for p in P]
    near=mk(); far=mk(); rd=mk(); dn,df,dr=map(ImageDraw.Draw,(near,far,rd)); stay=mk(); ds=ImageDraw.Draw(stay); grn=mk(); dg=ImageDraw.Draw(grn); lot=mk(); dl=ImageDraw.Draw(lot)
    for k,r,a,b in BX:
        if a[0]>x0+n or b[0]<x0 or a[1]>y0+n or b[1]<y0: continue
        (dg if k in GREEN else ds).polygon(L_(r[0]),fill=1)
        if k=='parking': dl.polygon(L_(r[0]),fill=1); dl.line(L_(r[0]+r[0][:1]),fill=1,width=6)
    for r in SITES: dg.polygon(L_(r),fill=0) # building sites inside a green area are nobody's in parks_gnd.py: they belong to this step
    for r in ESHKOL: dg.polygon(L_(r),fill=1) # the building sites of Eshkol: kinds.js stands on these tiles, nothing is changed there
    for h,P,a,b in HW:
        if a[0]>x0+n+20 or b[0]<x0-20 or a[1]>y0+n+20 or b[1]<y0-20: continue
        if h in WD: q=L_(P); dn.line(q,fill=1,width=round(WD[h]+5)); df.line(q,fill=1,width=round(WD[h]+12)); dr.line(q,fill=1,width=round(WD[h]+7))
        elif h in('footway','path','cycleway','pedestrian','track','steps','bridleway'): ds.line(L_(P),fill=1,width=3 if h!='pedestrian' else 8)
    for P in RAIL: dn.line(L_(P),fill=1,width=9); df.line(L_(P),fill=1,width=9)
    for b in PL.get('boul') or []: q=L_([(b['p'][i],b['p'][i+1]) for i in range(0,len(b['p']),2)]); df.line(q,fill=1,width=44); dn.line(q,fill=1,width=44)
    dn.ellipse([-362-131-x0,y0+n+75-131,-362+131-x0,y0+n+75+131],fill=1); df.ellipse([-362-131-x0,y0+n+75-131,-362+131-x0,y0+n+75+131],fill=1)
    near,far,rd,stay,grn,lot=[np.asarray(q)[mi,mi]>0 for q in(near,far,rd,stay,grn,lot)]
    a=np.asarray(crop(x0,y0,x0+n,y0+n).resize((n,n),Image.BOX)).astype('f4'); s=a.sum(2); seen=((s>20)&(s<745))[mi,mi]; seen&=np.asarray(Image.fromarray(((s<=20)|(s>=745)).astype('uint8')*255).filter(ImageFilter.MaxFilter(9)))[mi,mi]==0
    L=s/3; gi=(2*a[...,1]-a[...,0]-a[...,2])/(s+1); rb=(a[...,0]-a[...,2])/(s+1); tx=blur((np.abs(L-blur(L/255,1.5)*255)>4).astype('f4'),3)
    G=blur(np.clip(gi*3+.3,0,1),2.2); R=blur(np.clip(rb*3+.3,0,1),3); Lb=blur(L/255,2.2)*255
    veg=(G>np.where(Lb<52,.62,.50))&(Lb<128) # the aerial has a green cast: asphalt itself measures .42, and shadows more
    shade=(Lb<52)&~veg; bed=veg&((tx>.26)|(Lb<56)); lawn=veg&~bed; earth=~veg&~shade&(R>.35)&(Lb>62)&(Lb<150); tar=~veg&~shade&~earth&(R<.27)&(G<.47)&(Lb>62)&(Lb<118)&(tx<.7)
    bed,lawn,earth,tar=[(blur(q.astype('f4'),1.6)>.5)[mi,mi] for q in(bed,lawn,earth,tar)]
    far|=near
    may=((old==9)&~near|np.isin(old,(2,3,4,5))&~far&~stay)&~grn&~stay&seen
    fal=(old==1)&~rd&~lot&~stay&~grn&seen&(bed|lawn|earth); fal=big(fal,60); may|=fal
    new=old.copy(); v7=big(bed&may|((old==7)&bed),12)&may; v6=big(lawn&may|((old==6)&lawn),20)&may; v8=big(earth&may|((old==8)&earth),40)&may; v1=big(tar&may&~far|(tar&(old==1)),300)&may&(old!=1)&~far
    slab=(old==3)&~far&~stay&~grn; house=np.asarray(Image.fromarray(((old==0)*255).astype('uint8')).resize((T//4,T//4),Image.BOX).filter(ImageFilter.MaxFilter(21)).resize((T,T)))>0
    plain=big(slab&~house&~(v6|v7|v1),200); v8|=plain; S['pale default slabs on open land to earth']+=int(plain.sum()) # the default of the outer tiles: no pavement lies there
    # open land, more than 40 m from any house: one calm picture out of three grounds, whatever patches lay there
    far_=~house&~far&~stay&~grn&seen&(old!=0)&(old!=1)&(old!=10); cls_=np.where(bed|lawn,7,8); sm=np.stack([blur(((cls_==k)&far_).astype('f4'),5) for k in(7,8)]); calm=np.where(sm[0]>sm[1],7,8); 
    for k in(7,8): p_=(calm==k)&far_; calm=np.where(p_&~big(p_,220),15-k,calm)
    op=big(far_,900); S['open land calmed']+=int((op&(old!=calm)).sum()); v6&=~op; v7&=~op; v8&=~op; v1&=~op
    new[v8]=8; new[v1]=1; new[v6]=6; new[v7]=7; new[op]=calm[op]
    yard=(np.isin(old,(1,2,3,4,5,6,7,8,9))&~near&~grn&~stay&seen)&~((old==1)&(rd|lot)); vv=(bed|lawn); S['yard m2 seen']+=int(yard.sum()); S['green in the aerial']+=int((yard&vv).sum()); S['green before']+=int((yard&vv&np.isin(old,(6,7))).sum()); S['green after']+=int((yard&vv&np.isin(new,(6,7))).sum())
    if I==-1 and J in(-3,-4): # the cleared site by Yad Eliyahu (OSM construction 5012): the gardens between the two blocks of 2022 are gone with them
        q=Image.new('L',(T,T),0); ImageDraw.Draw(q).polygon([(p[0]-I*T,J*T+T-p[1]) for p in SITE5012],fill=1); q=(np.asarray(q)>0)&~rd; new[q&(old!=0)]=8; S['cleared site']=S.get('cleared site',0)+int((q&(new!=old)).sum()); spec=q
    else: spec=np.zeros((T,T),bool)
    df_=(new!=old)&~spec; S['to lawn']+=int((df_&(new==6)).sum()); S['to planting']+=int((df_&(new==7)).sum()); S['to earth']+=int((df_&(new==8)).sum()); S['to asphalt']+=int((df_&(new==1)).sum()); S['false asphalt gone']+=int((df_&(old==1)).sum())
    forbidden+=int((df_&(grn|np.isin(old,(0,10))|np.isin(old,(6,7,8))&~op|near&(old!=1))).sum())
    if (new!=old).any(): im[:T]=new*20; Image.fromarray(im).convert('RGB').save(os.path.join(GND,f),'WEBP',lossless=True,quality=100,method=5)
print(S); print('yards_gnd: changed',S['to lawn']+S['to planting']+S['to earth']+S['to asphalt'],'pixels in yards and plots,',forbidden,'where it may not')
