# both tree files cleaned against the aerial: writes wt/grounds/treesfix.bin (u32 n, then u32 index<<4|code..) and a new groundtrees.bin
import sys; sys.path.insert(0,'ref/grounds')
from lawn import *
A,B=load(); D=np.concatenate([A,B]); X,Y=D['x']*QU,D['y']*QU; F=np.load(G+'treef.npy'); nA=len(A)
AR=json.load(open('wt/grounds/areas.json')); GREEN={'park','garden','garden_tlv','grass','village_green','meadow','grassland','scrub','wood','forest','cemetery','recreation_ground','wetland'}
TX=.55; S=2; W0,H0=-6200,-7700; g=Image.new('L',(12400//S,14000//S),0); d=ImageDraw.Draw(g)
for a in AR:
    if a['k'] in GREEN: r=a['r'][0]; d.polygon([((r[i]-W0)/S,(6300-r[i+1])/S) for i in range(0,len(r),2)],fill=1)
g=np.asarray(g); u=np.clip(((X-W0)/S).astype(int),0,g.shape[1]-1); v=np.clip(((6300-Y)/S).astype(int),0,g.shape[0]-1); on=g[v,u]>0
seen=~np.isnan(F[:,0])&(F[:,5]<.5); ev=((F[:,6]>=np.where(np.isin(D['q'],(4,6)),TX,.44))&(F[:,2]>=np.where(np.isin(D['q'],(4,6)),4.4,3.6)))|((F[:,4]>=.6)&(F[:,0]<61)&(F[:,0]-F[:,1]<=-10)); blurred=(F[:,2]<1.3)&(F[:,1]>0)
q=D['q']; lawn=seen&on&~ev&~blurred
print('on green',on.sum(),'seen',(on&seen).sum()); 
for s in(0,1,2,4,6): print('source',s,'total',(q==s).sum(),'green',(on&(q==s)).sum(),'no crown',(lawn&(q==s)).sum())

rng=np.random.default_rng(3); drop=np.zeros(len(D),bool); shrub=np.zeros(len(D),bool); log=collections.Counter()
drop|=lawn&np.isin(q,(4,6)); log['guess or canopy tree on open lawn']=int(drop.sum())
# lawns looked at one by one: no wood stands there
def ring(x,y,w): return (abs(X-x)<w)&(abs(Y-y)<w)
clore=(Y<-2290)&(Y>-3260)&(X>-3480)&(X<np.interp(Y,[-3260,-2900,-2600,-2290],[-3255,-3085,-2965,-2885]))
for n,m in(('Clore and Etzel',clore&on),('Ajami plot 1',ring(-4440,-5381,40)&(X>-4452)&(X<-4405)&(Y>-5405)),('Ajami plot 2',(X>-4452)&(X<-4408)&(Y<-5420)&(Y>-5495)),('playground park',ring(-4430,-5080,55)&on)):
    k=m&(q==6)|m&(q==4)&~ev; log[n+' dropped']=int((k&~drop).sum()); drop|=k; sh=m&(q<2)&(D['s']==8); shrub|=sh; log[n+' shrubs']=int(sh.sum())
palm=np.isin(D['s'],(1,2)); shrub|=lawn&np.isin(q,(0,1,2))&~palm; log['surveyed plants without a crown: shrub size']=int((shrub&~drop).sum())
# two trees in one square metre
grid={}
for i in np.lexsort((-D['r'].astype(int),np.where(q==0,0,np.where(q==1,1,np.where(q==2,2,np.where(q==4,3,4)))))):
    if drop[i]: continue
    k=(int(X[i]//1),int(Y[i]//1)); hit=False
    for a in(-1,0,1):
        for b in(-1,0,1):
            j=grid.get((k[0]+a,k[1]+b))
            if j is not None and math.hypot(X[j]-X[i],Y[j]-Y[i])<1.0: hit=True
    if hit: drop[i]=True; log['doubles within a metre']+=1
    else: grid[k]=i
# the Ayalon channel: a tree stays only where the aerial shows a crown, clear of the rails
sys.path.insert(0,'ref/bridges')
RL=json.load(open('wt/grounds/meta.json'))['rails']; ay=[]
osmw=[e for e in json.load(open('ref/streets/osm_hw.json'))['elements'] if (e.get('tags') or {}).get('highway')=='motorway' and e.get('geometry')]
P=[]
for e in osmw:
    g=[xy(p) for p in e['geometry']]
    for a,b in zip(g,g[1:]):
        n=max(1,int(math.dist(a,b)//12)); P+=[(a[0]+(b[0]-a[0])*t/n,a[1]+(b[1]-a[1])*t/n) for t in range(n)]
def near(P,R): # distance to a cloud of points, by cells
    c=collections.defaultdict(list); [c[int(x//R),int(y//R)].append((x,y)) for x,y in P]; o=np.full(len(X),99.)
    for i in range(len(X)):
        k=(int(X[i]//R),int(Y[i]//R))
        for a in(-1,0,1):
            for b in(-1,0,1):
                for x,y in c.get((k[0]+a,k[1]+b),()): 
                    d=math.hypot(X[i]-x,Y[i]-y); o[i]=min(o[i],d)
    return o
mw=near(P,30); Q=[]
for r in RL:
    if r.get('tunnel') or r.get('t') in('construction','light_rail','tram'): continue
    g=[(r['p'][i],r['p'][i+1]) for i in range(0,len(r['p']),2)]
    for a,b in zip(g,g[1:]): n=max(1,int(math.dist(a,b)//4)); Q+=[(a[0]+(b[0]-a[0])*t/n,a[1]+(b[1]-a[1])*t/n) for t in range(n)]
ra=near(Q,16); strong=(F[:,6]>=.5)&(F[:,3]>.045)&(F[:,2]>=4)
bal=(mw<30)&((ra<5.5)|~strong)|(ra<4.2); bal&=~drop; log['channel, ballast and rails']=int(bal.sum()); drop|=bal
# the coast module plants these places itself: Jaffa port square, the olive grove and garden strips by the Peres Center, and under its sails
def inring(P,pad=0.):
    P=np.array(P); m=np.zeros(len(X),bool); c=np.nonzero((X>P[:,0].min()-3)&(X<P[:,0].max()+3)&(Y>P[:,1].min()-3)&(Y<P[:,1].max()+3))[0]
    for i in c:
        x,y=X[i],Y[i]; ins=inr([tuple(q) for q in P],x,y)
        if not ins and pad:
            for a,b in zip(P,np.roll(P,-1,0)):
                dx,dy=b-a; t=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy or 1)))
                if math.hypot(x-a[0]-dx*t,y-a[1]-dy*t)<pad: ins=True; break
        m[i]=ins
    return m
pc=lambda L:[(-4570+u*.275,-5440-v*.275) for u,v in L]
zones={'port square':[[(-4192,-4110),(-4140,-4110),(-4140,-4035),(-4192,-4035)]],'Peres olives':[pc([(555,425),(800,482),(800,630),(515,580)])],'Peres garden':[pc([(135,275),(268,320),(205,517),(72,480)])],'sails':json.load(open('ref/grounds/coastsails.json'))}
for k,Z in zones.items():
    m=np.zeros(len(X),bool)
    for z in Z: m|=inring(z,1.2 if k=='sails' else 0.)
    m&=~drop; log['left to the coast module: '+k]=int(m.sum()); drop|=m
# round 3. Guessed trees outside the green areas: gone where the aerial shows no plant at all within 3 m
VG=G+'vegf.npy'
if os.path.exists(VG) and len(np.load(VG))==len(D): V=np.load(VG)
else:
    V=np.full(len(D),np.nan,'f4')
    for i in range(-4,4):
        for j in range(-5,4):
            sh_=sheet(i,j); x0,y1=i*T,(j+1)*T; m=np.nonzero((X>=x0)&(X<x0+T)&(Y>y1-T)&(Y<=y1))[0]
            if sh_ is None or not len(m): continue
            im=np.asarray(sh_).astype('f4'); su=im.sum(2); L=su/3; gi=(2*im[...,1]-im[...,0]-im[...,2])/(su+1); g_=blur(np.clip(gi*3+.3,0,1)*255,2)/255; Lb=blur(L,2); veg=((g_>np.where(Lb<52,.56,.49))&(Lb<130)).astype('f4'); fr=blur(veg*255,6)/255
            u_=np.clip(((X[m]-x0)*2).astype(int),0,3071); v_=np.clip(((y1-Y[m])*2).astype(int),0,3071); white=(su>750)|(su<12); V[m]=np.where(white[v_,u_],np.nan,fr[v_,u_])
    np.save(VG,V)
bare=~on&(V<.10)&np.isin(q,(4,6))&~drop; log['guessed trees in yards and streets, all']=int((~on&np.isin(q,(4,6))&~np.isnan(V)).sum()); log['of these without any plant in the aerial']=int(bare.sum()); drop|=bare
# trees of the city's register where the aerial of 2022 shows bare ground: planted since, so young; palms are planted grown
fresh=~on&(V<.05)&(q==1)&~drop&~palm; log['register trees planted since the aerial: young']=int(fresh.sum()); shrub|=fresh
# guessed palms inside a wood become what stands round them
cell=collections.defaultdict(list)
for i in np.nonzero(~drop)[0]: cell[int(X[i]//12),int(Y[i]//12)].append(i)
SP=D['s'].copy(); turned=0
for i in np.nonzero(~drop&np.isin(q,(4,6))&np.isin(D['s'],(1,2)))[0]:
    if 1640<X[i]<1860 and 1430<Y[i]<1580: continue # the tropical garden keeps its palms
    n=[j for a in(-1,0,1) for b in(-1,0,1) for j in cell[int(X[i]//12)+a,int(Y[i]//12)+b] if j!=i and math.hypot(X[j]-X[i],Y[j]-Y[i])<13]; o=[j for j in n if D['s'][j] not in(1,2,24,26)]
    if len(o)>=8 and len(o)>2*(len(n)-len(o)): SP[i]=D['s'][min(o,key=lambda j:math.hypot(X[j]-X[i],Y[j]-Y[i]))]; turned+=1
log['guessed palms in woods turned']=turned
# new rows on the three streets, where the aerial shows crowns: beside the lanes, 7.5 m apart
from roads import roads
RD=[r for r in roads() if r['c'] in {'primary','secondary','tertiary','residential','living_street','unclassified','service','trunk','motorway','motorway_link','trunk_link','busway','primary_link','secondary_link','tertiary_link'} and not r['fl']&4]
def raster(x0,y0,x1,y1): # free ground at 0.5 m: 0 on a lane or a house
    im=Image.new('L',(int((x1-x0)*2),int((y1-y0)*2)),1); d=ImageDraw.Draw(im); f=lambda p:((p[0]-x0)*2,(y1-p[1])*2)
    for r in RD:
        if any(x0-60<p[0]<x1+60 and y0-60<p[1]<y1+60 for p in r['p']): d.line([f(p) for p in r['p']],fill=0,width=int((r['w']+2.0)*2)); 
    return im,d,f
from bld import GR as BG
new=[]
keep=~drop; G2=collections.defaultdict(list)
for i in np.nonzero(keep)[0]: G2[int(X[i]//10),int(Y[i]//10)].append((X[i],Y[i],D['r'][i]/10))
def clear(x,y,d): return all(math.hypot(a-x,b-y)>d for i in(-1,0,1) for j in(-1,0,1) for a,b,_ in G2[int(x//10)+i,int(y//10)+j])
for name,kinds,box_ in(('שדרות ירושלים',[6],(-3500,-5400,-3050,-3350)),('שדרות וושינגטון',[6],(-2420,-3700,-2100,-3380)),('הרצל',[6,6,0],(-2250,-3900,-1600,-2700)),('העלייה',[6,6,0],(-2250,-3900,-1600,-2700)),('שדרות רוטשילד',[6],(-2150,-2800,-1300,-1650)),('שדרות ח"ן',[6],(-1340,-1540,-1220,-860)),('שדרות דוד בן גוריון',[6],(-2220,-700,-1120,-180)),('שדרות נורדאו',[6,6,0],(-1950,200,-950,620)),('שדרות יהודית',[6,0],(-440,-2200,-200,-1890)),('שדרות מסריק',[6,0],(-1480,-1080,-1300,-860)),('שדרות ההשכלה',[6,0],(220,-2550,420,-1750)),('שדרות בן ציון',[6],(-1750,-1950,-1350,-1550))):
    x0,y0,x1,y1=box_; im,d,f=raster(x0,y0,x1,y1); 
    for b in {b['i']:b for i in range(int(x0//50),int(x1//50)+1) for j in range(int(y0//50),int(y1//50)+1) for b in BG[i,j]}.values():
        if b['k']!='drop': d.polygon([f(p) for p in b['p']],fill=0); d.line([f(p) for p in b['p']+b['p'][:1]],fill=0,width=5)
    fr=np.asarray(im)>0; a=np.asarray(crop(x0,y0,x1,y1)).astype('f4'); L=a.mean(2); tx=blur((np.abs(L-blur(L,2))>3.4)*255.,4)/255; gi=(2*a[...,1]-a[...,0]-a[...,2])/(a.sum(2)+1); g3=blur(gi*400+40,4)/400-.1; crown=(tx>.5)&(g3>.09)&(blur(L,3)<88)&(blur(a[...,1]-a[...,2]+60,4)>62)
    cor=Image.new('L',(fr.shape[1],fr.shape[0]),0); dc=ImageDraw.Draw(cor)
    for e in json.load(open('ref/streets/osm_hw.json'))['elements']:
        if (e.get('tags') or {}).get('name')==name and e.get('geometry'): dc.line([f(xy(p)) for p in e['geometry']],fill=1,width=30)
    ok=crown&(np.asarray(cor)>0); ys,xs=np.nonzero(ok); n=0
    for k in rng.permutation(len(ys)):
        x,y=x0+xs[k]/2,y1-ys[k]/2
        if not clear(x,y,6.2): continue
        if not fr[ys[k],xs[k]]: # step to the nearest free ground
            v0,u0=max(0,ys[k]-11),max(0,xs[k]-11); w=fr[v0:ys[k]+12,u0:xs[k]+12]; q_=np.argwhere(w)
            if not len(q_): continue
            z=q_[np.hypot(q_[:,0]+v0-ys[k],q_[:,1]+u0-xs[k]).argmin()]; x,y=x0+(z[1]+u0)/2+.25,y1-(z[0]+v0)/2-.25
            if not clear(x,y,6.2): continue
        new.append((x,y,kinds[rng.integers(len(kinds))],rng.uniform(4.3,5.2),rng.uniform(8.5,10.5))); G2[int(x//10),int(y//10)].append((x,y,5)); n+=1
    log['row '+name[::-1]]=n
# the tropical garden of Yarkon Park: palms, figs and an undergrowth between the crowns
jr=[(1655,1530),(1690,1562),(1735,1568),(1790,1545),(1822,1500),(1828,1470),(1790,1455),(1740,1455),(1668,1462),(1650,1500)]
def inr2(x,y): return inr(jr,x,y)
jw=json.load(open('wt/grounds/areas.json')); water=[[(a['r'][0][i],a['r'][0][i+1]) for i in range(0,len(a['r'][0]),2)] for a in jw if a['k'] in('water','swimming_pool') and 1500<a['r'][0][0]<2000 and 1300<a['r'][0][1]<1700]
paths=[[xy(p) for p in e['geometry']] for e in json.load(open('ref/streets/osm_hw.json'))['elements'] if e.get('geometry') and (e.get('tags') or {}).get('highway') and any(1640<xy(p)[0]<1860 and 1430<xy(p)[1]<1580 for p in e['geometry'])]
ja=np.asarray(crop(1640,1430,1860,1580)).astype('f4'); jl=ja.mean(2); jt=blur((np.abs(jl-blur(jl,2))>3.4)*255.,4)/255
def wood(x,y): return jt[min(299,int((1580-y)*2)),min(439,int((x-1640)*2))]>.55
def offp(x,y,far=1.9):
    for p in paths:
        for a,b in zip(p,p[1:]):
            dx,dy=b[0]-a[0],b[1]-a[1]; t=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy or 1))); 
            if math.hypot(x-a[0]-dx*t,y-a[1]-dy*t)<far: return False
    return True
tall=0; under=0
for k in range(9000):
    x,y=rng.uniform(1650,1850),rng.uniform(1440,1568); t=k<2500
    if not inr2(x,y) or any(inr(w,x,y) for w in water) or not offp(x,y) or not wood(x,y) or not clear(x,y,3.6 if t else 1.7): continue
    s=int(rng.choice([1,1,22,11,6,2,22] if t else [26,26,24,26,2])); r={1:1.9,22:4.2,11:4.8,6:4.5,2:3.4,26:1.5,24:1.5}[s]*rng.uniform(.8,1.15); h={1:rng.uniform(9,17),22:10,11:9,6:9,2:7 if t else 3.2,26:2.3,24:2.2}[s]
    if not offp(x,y,{1:1.3,22:3.6,11:3.8,6:3.4,2:2.4}[s] if t else r+1.1): continue # leaves stay out of the paths
    new.append((x,y,s,r if t or s!=2 else 1.9,h)); G2[int(x//10),int(y//10)].append((x,y,r)); tall+=t; under+=not t
log['jungle tall']=tall; log['jungle undergrowth']=under
import struct
for i in np.nonzero(~drop&(SP!=D['s']))[0]: new.append((X[i],Y[i],int(SP[i]),max(2.4,D['r'][i]/10),min(11,max(6,D['h'][i]/10)))); drop[i]=True
# the orchards east of Neve Sharett: a tree on every crown the aerial shows, kept 4.4 m apart (the real rows are a little closer)
oq=lambda P:[(4450+u*1.1,3810-v*1.1) for u,v in P]
OR=[oq(P) for P in([(322,218),(520,227),(530,255),(665,285),(682,360),(650,445),(600,464),(330,456)],[(335,474),(680,464),(800,456),(803,395),(830,390),(890,430),(850,496),(720,640),(690,625),(560,690),(480,745),(378,780),(372,660)],[(312,905),(655,702),(692,1000),(420,985),(310,962)],[(682,680),(865,627),(832,812),(702,822)],[(702,828),(830,818),(815,935),(716,990)])]
x0,y0,x1,y1=4780,2710,5450,3580; a_=np.asarray(crop(x0,y0,x1,y1)).astype('f4'); L=a_.mean(2); gi=(2*a_[...,1]-a_[...,0]-a_[...,2])/(a_.sum(2)+1); sc=blur(np.clip((gi*900+(100-L)*1.4),0,255),2); mm=np.asarray(Image.fromarray(sc.astype('uint8')).filter(ImageFilter.MaxFilter(7))); pk=np.argwhere((sc.astype('uint8')==mm)&(sc>70)&(gi>.045)); pk=pk[np.argsort(-sc[pk[:,0],pk[:,1]])]; oc=0
for v_,u_ in pk:
    x,y=x0+u_/2,y1-v_/2
    if any(inr(P,x,y) for P in OR) and clear(x,y,4.4): new.append((x,y,23,rng.uniform(1.6,2.1),rng.uniform(2.8,3.6))); G2[int(x//10),int(y//10)].append((x,y,2)); oc+=1
log['orchard trees']=oc
B=B.copy(); lifted=0 # over the garden's paths the crowns stand high: the kind is a guess anyway, the place and the crown are from the aerial
for i in range(len(B)):
    x,y=X[nA+i],Y[nA+i]
    if B['s'][i] in(6,11,22) and 1640<x<1860 and 1430<y<1580 and not offp(x,y,B['r'][i]/10): B['s'][i]=5; B['h'][i]=165; lifted+=1
log['crowns lifted over garden paths']=lifted
nB=~drop[nA:]; out=[B[nB].tobytes()]
for x,y,s,r,h in new: out.append(struct.pack('<hhBBBB',round(x/QU),round(y/QU),int(s),6,min(255,round(r*10)),min(255,round(h*10))))
n=int(nB.sum())+len(new); open('wt/grounds/groundtrees.bin','wb').write(struct.pack('<I',n)+b''.join(out))
E=np.concatenate([np.nonzero(drop[:nA])[0].astype('u4')<<1,(np.nonzero(shrub[:nA]&~drop[:nA])[0].astype('u4')<<1)|1]); open('wt/grounds/treefix.bin','wb').write(np.sort(E).astype('<u4').tobytes())
print(log); print('groundtrees',n,'edits to the survey file',len(E))
