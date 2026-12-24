# canopy of the aerial that no drawn crown covers, inside open land: new trees, 8-byte records as in trees.b64.txt (source 6 = seen from the air, kind by place)
import sys; sys.path.insert(0,'ref/grounds')
from bld import *; import struct,base64
rng=np.random.default_rng(5); QU=base.QU
tb=base.rd('trees.b64.txt') if False else base64.b64decode(open('wt/grounds/trees.b64.txt').read()); NT=struct.unpack('<I',tb[:4])[0]; print('trees',NT,len(tb))
D=np.frombuffer(tb,dtype=[('x','<i2'),('y','<i2'),('s','u1'),('q','u1'),('r','u1'),('h','u1')],count=NT,offset=4); TX,TY,TR=D['x']*QU,D['y']*QU,D['r']/10
print('sources',collections.Counter(D['q'].tolist())); print('kinds',collections.Counter(D['s'].tolist()).most_common(12))
AR=json.load(open('wt/grounds/areas.json')); OPEN={'wood':0,'forest':0,'scrub':1,'park':2,'garden':2,'garden_tlv':2,'grass':2,'meadow':3,'grassland':3,'village_green':2,'recreation_ground':2,'cemetery':4,'wetland':1,'brownfield':3,'dog_park':2}
NOT={'pitch','track','playground','parking','plaza','water','swimming_pool','sea','beach','sand','construction'}
def rd_roads():
    b=base64.b64decode(open('wt/grounds/roads.b64.txt').read()) if not open('wt/grounds/roads.b64.txt','rb').read(2)==b'\x1f\x8b' else None
    return b
exec(open('ref/bridges/roads.py').read().split('#CUT')[0]) if False else None
osmw=json.load(open('ref/streets/osm_hw.json'))['elements']; WD={'motorway':13,'trunk':13,'primary':12,'secondary':11,'tertiary':9,'residential':7.5,'unclassified':7,'service':5,'living_street':6,'motorway_link':7,'trunk_link':7,'primary_link':7,'secondary_link':7,'footway':2,'path':1.5,'cycleway':2.4,'pedestrian':4,'track':3}
W2=[(WD[e['tags']['highway']],[xy(p) for p in e['geometry']]) for e in osmw if e.get('tags',{}).get('highway') in WD and e.get('geometry')]
O=osm(); orch=[r for e in O if e['g'].get('landuse') in('orchard','farmland') for r in e['r'] if len(r)>3]
SP=[(4800,3280,130),(4860,2480,120),(300,-3490,90),(-234,-3539,70),(-293,-4756,80),(-948,-4245,60),(590,-2620,70),(-2057,-4361,60),(430,-3425,190),(1000,4650,170),(1230,2300,150),(170,2380,120),(950,3850,120),(350,4700,150),(-170,2280,140),(220,5350,150),(1700,1550,200),(560,2740,130),(330,3090,100),(610,1000,150),(4640,2720,130),(-2165,-4463,80)]
out=[]; stat=collections.Counter(); from PIL import ImageFilter
def ringsof(a): return [[(r[i],r[i+1]) for i in range(0,len(r),2)] for r in a['r']]
BB=[]
for a in AR:
    if a['k'] in OPEN or a['k'] in NOT: r=ringsof(a); xs=[p[0] for p in r[0]]; ys=[p[1] for p in r[0]]; BB.append((a['k'],r,min(xs),min(ys),max(xs),max(ys)))
for i in range(-4,4):
    for j in range(-5,4):
        s=sheet(i,j)
        if s is None: continue
        x0,y1=i*T,(j+1)*T; im=np.asarray(s.resize((T,T),Image.BOX)).astype(np.float32); 
        P=lambda r:[(p[0]-x0,y1-p[1]) for p in r]
        kind=Image.new('L',(T,T),0); dk=ImageDraw.Draw(kind)
        for pas in (0,1):
            for k,r,a,b,c,d in BB:
                if c<x0 or a>x0+T or d<y1-T or b>y1: continue
                if pas==0 and k in OPEN: dk.polygon(P(r[0]),fill=10+OPEN[k])
                if pas==1 and k in NOT: dk.polygon(P(r[0]),fill=0)
        for r in orch: dk.polygon(P(r),fill=15)
        for x,y,q in SP:
            if x+q<x0 or x-q>x0+T or y+q<y1-T or y-q>y1: continue
            t=Image.new('L',(T,T),0); ImageDraw.Draw(t).ellipse([x-q-x0,y1-y-q,x+q-x0,y1-y+q],fill=15 if (x,y) in((4800,3280),(4860,2480)) else 16); kn=np.asarray(kind); kind=Image.fromarray(np.where(((kn==0)|((x,y) in((4800,3280),(4860,2480))))&(np.asarray(t)>0),15 if (x,y) in((4800,3280),(4860,2480)) else 16,kn).astype('uint8')); dk=ImageDraw.Draw(kind)
        for w,g in W2: 
            q=P(g)
            if all(p[0]<-20 or p[0]>T+20 for p in q) or all(p[1]<-20 or p[1]>T+20 for p in q): continue
            dk.line(q,fill=0,width=max(1,round(w+1.4)))
        for b in B:
            if b['k']=='drop' or b['bb'][2]<x0 or b['bb'][0]>x0+T or b['bb'][3]<y1-T or b['bb'][1]>y1: continue
            dk.polygon(P(b['p']),fill=0); dk.line(P(b['p']+b['p'][:1]),fill=0,width=3)
        K=np.asarray(kind)
        cov=Image.new('L',(T,T),0); dc=ImageDraw.Draw(cov); m=(TX>x0-9)&(TX<x0+T+9)&(TY>y1-T-9)&(TY<y1+9)
        for x,y,r in zip(TX[m],TY[m],TR[m]): dc.ellipse([x-r-x0,y1-y-r,x+r-x0,y1-y+r],fill=1)
        cov=np.asarray(cov)>0
        R_,G_,B_=im[...,0],im[...,1],im[...,2]; Y=im.mean(2); big=np.asarray(Image.fromarray(Y.astype('uint8')).filter(ImageFilter.BoxBlur(3))).astype(np.float32); var=np.asarray(Image.fromarray(np.minimum(255,abs(Y-big)*6).astype('uint8')).filter(ImageFilter.BoxBlur(3))).astype(np.float32)/6
        veg=(G_>R_*1.03)&(G_>=B_*.97)&(Y<82)&(Y>14)&(var>3.2)
        gi=(2*G_-R_-B_)/(R_+G_+B_+1); gi=np.asarray(Image.fromarray(np.clip(gi*400+40,0,255).astype('uint8')).filter(ImageFilter.BoxBlur(2))).astype(np.float32)/400-.1; GI=gi; veg&=(gi>np.where(np.isin(K,(11,13,14)),.088,.05))
        veg=np.asarray(Image.fromarray((veg*255).astype('uint8')).filter(ImageFilter.BoxBlur(2)))>135
        # nothing where the aerial is blurred on purpose
        want=veg&(K>0); stat['open m2']+=int((K>0).sum()); stat['canopy']+=int(want.sum()); stat['covered']+=int((want&cov).sum())
        free=want&~cov; ys,xs=np.nonzero(free); 
        if len(ys)==0: continue
        o=rng.permutation(len(ys)); occ=cov.copy(); n=0
        for a in o:
            y,x=ys[a],xs[a]
            if occ[y,x]: continue
            k=K[y,x]; r=1.7 if k==15 else 2.4 if k in(11,13,14) else 4.4
            r*=rng.uniform(.85,1.35); q=int(math.ceil(r)); a0,a1,b0,b1=max(0,y-q),min(T,y+q+1),max(0,x-q),min(T,x+q+1)
            f=want[a0:a1,b0:b1].mean(); 
            if f<.5: continue
            occ[a0:a1,b0:b1]=True; X,Yy=x0+x+rng.uniform(0,1),y1-y-rng.uniform(0,1); out.append((X,Yy,int(k),r*1.15,float(Y[y,x]),float(GI[y,x]))); n+=1
        print(i,j,n,end=' ',flush=True)
print('\n',len(out),stat); np.save(G+'newtrees.npy',np.array(out)); print(collections.Counter(int(o[2]) for o in out))
