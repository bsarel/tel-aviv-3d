# street trees from the aerial. Step 1: streetrows.py plan  -> judge4.csv (spots to be judged by the page). Step 2: streetrows.py write
import sys; sys.path[:0]=['ref/grounds']
from rows import *; import struct,base64,csv
BASE='base_grounds_m32/'; QU=1/json.load(open(BASE+'meta.json'))['q']; DT=[('x','<i2'),('y','<i2'),('s','u1'),('q','u1'),('r','u1'),('h','u1')]; mode=sys.argv[1]
KR=[2.8,1.9,3.9,2.3,1.0,4.4,4.6,3.8,2.7,4.2,4.6,5.6,3.4,5.0,2.4,3.2,3.4,1.6,2.8,2.2,3.1,3.0,4.4,1.6,1.4,1.6,1.3,2.6]; KH=[6.6,14,10,4.6,10,16,8.8,8.2,4.8,9.6,6.8,8.8,11,9.6,5.4,7.5,10,3.4,5.4,8.2,9.0,7.4,10,3.3,2.2,2.8,2.4,15]; UP={0,6,7,10,11,12,13,14,15,16,19,20,21,22}
rd=lambda z:np.frombuffer(z,dtype=DT,count=struct.unpack('<I',z[:4])[0],offset=4)
A=rd(base64.b64decode(open(BASE+'trees.b64.txt').read())); B=rd(open(BASE+'groundtrees.bin','rb').read()); FX=np.fromfile(BASE+'treefix.bin','<u4'); gone={int(e)>>1 for e in FX if not e&1}; young={int(e)>>1 for e in FX if e&1}
log=collections.Counter(); T0=load('ref/grounds/s/trees0.csv')
# ---- lax plant share within 3 m of a point, and strength of a candidate
def sample(X,Y,rad=None):
    V=np.full(len(X),np.nan,'f4'); S=np.zeros((len(X),2),'f4')
    for i in range(-4,4):
        for j in range(-5,4):
            im=sheet(i,j); x0,y1=i*T,(j+1)*T; m=np.nonzero((X>=x0)&(X<x0+T)&(Y>y1-T)&(Y<=y1))[0]
            if im is None or not len(m): continue
            a=np.asarray(im).astype('f4'); s=a.sum(2); L=s/3; gi=(2*a[...,1]-a[...,0]-a[...,2])/(s+1); g=np.clip(gi*3+.3,0,1); u=((X[m]-x0)*2).astype(int).clip(0,3071); v=((y1-Y[m])*2).astype(int).clip(0,3071)
            if rad is None: g2=box_(g*255,2)/255; Lb=box_(L,2); f=box_(((g2>np.where(Lb<52,.58,.51))&(Lb<130))*255.,6)/255; V[m]=np.where((s[v,u]>745)|(s[v,u]<20),np.nan,f[v,u])
            else:
                for rr in np.unique(rad[m]): k=rad[m]==rr; R=max(1,int(rr*1.4)); S[m[k],0]=(box_(g*255,R)/255)[v[k],u[k]]; S[m[k],1]=box_(L,R)[v[k],u[k]]
    return V if rad is None else S
# ---- streets: nearest named street of a point
SC=collections.defaultdict(list)
for g in SEG: SC[int((g[0][0]+g[1][0])/2//24),int((g[0][1]+g[1][1])/2//24)].append(g)
def street(x,y,extra=7.5):
    best=(1e9,0,0)
    for i in(-1,0,1):
        for j in(-1,0,1):
            for a,b,w,k in SC.get((int(x//24)+i,int(y//24)+j),()):
                dx,dy=b[0]-a[0],b[1]-a[1]; t=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy or 1))); d=math.hypot(x-a[0]-dx*t,y-a[1]-dy*t)-w/2
                if d<best[0]: best=(d,k,w)
    return best[1] if best[0]<extra else 0
if mode=='plan':
    C=np.array(json.load(open('ref/grounds/rows1_c.json')),'f8'); S=sample(C[:,0],C[:,1],C[:,2]); ok=np.where(C[:,2]>=2.5,(S[:,0]>=.62)&(S[:,1]>40)|(S[:,0]>=.8),(S[:,0]>=.72)&(S[:,1]>44)); log['candidates']=len(C); log['strong']=int(ok.sum()); C=C[ok]; C=C[np.argsort(-C[:,2])]
    FD=json.load(open('ref/grounds/s/fixed0.json')); G=lambda L,c:(lambda d:[d[int(p[0]//c),int(p[1]//c)].append(p) for p in L] and d or d)(collections.defaultdict(list))
    doors,shel,shops=G(FD['doors'],8),G(FD['shelters'],8),G([[s[0],s[1]] for s in json.load(open(BASE+'shops.json'))],8); trunks=G([[float(t[0]),float(t[1])] for t in T0],8)
    allR=RR.roads(); zeb=[]
    for id_,s10,a10,b10,l10 in json.load(open(BASE+'zebra.json')):
        p=allR[id_]['p']; s=s10/10
        for a,b in zip(p,p[1:]):
            L=math.dist(a,b)
            if s<=L or b==p[-1]: 
                if L: ux,uy=(b[0]-a[0])/L,(b[1]-a[1])/L; zeb+=[[a[0]+ux*s-uy*o,a[1]+uy*s+ux*o] for o in(a10/10-1.5,b10/10+1.5)]
                break
            s-=L
    zeb=G(zeb,8)
    def near(g,x,y): return min((math.hypot(p[0]-x,p[1]-y) for i in(-1,0,1) for j in(-1,0,1) for p in g.get((int(x//8)+i,int(y//8)+j),())),default=99)
    GT={}
    def cls(x,y):
        k=(int(x//1024),int(y//1024))
        if k not in GT: f=f'wt/grounds/gnd/{k[0]}_{k[1]}.webp'; GT[k]=np.round(np.asarray(Image.open(f).convert('RGB'))[:1024,:,0]/20).astype('u1') if os.path.exists(f) else None
        t=GT[k]; return 9 if t is None else int(t[min(1023,int((k[1]+1)*1024-y)),min(1023,int(x-k[0]*1024))])
    def wall(x,y): # metres to the nearest house wall, up to 4
        for d in(0.,1.,1.6,2.2,3.,4.):
            for q in range(12):
                if any(b['k'] not in('drop','canopy') for b in at(x+d*math.cos(q*.5236),y+d*math.sin(q*.5236))): return d
                if not d: break
        return 5.
    DR=collections.defaultdict(list) # carriageways of every drivable road
    for r_ in allR:
        if r_['fl']&4 or r_['c'] in('footway','path','steps','cycleway','pedestrian','track','bridleway','corridor'): continue
        for a,b in zip(r_['p'],r_['p'][1:]):
            n=max(1,int(math.dist(a,b)//16))
            for t in range(n): p,q=[(a[0]+(b[0]-a[0])*z/n,a[1]+(b[1]-a[1])*z/n) for z in(t,t+1)]; DR[int((p[0]+q[0])/2//16),int((p[1]+q[1])/2//16)].append((p,q,r_['w']/2))
    def gap(x,y):
        m=99
        for i in(-1,0,1):
            for j in(-1,0,1):
                for a,b,w in DR.get((int(x//16)+i,int(y//16)+j),()):
                    dx,dy=b[0]-a[0],b[1]-a[1]; t=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy or 1))); m=min(m,math.hypot(x-a[0]-dx*t,y-a[1]-dy*t)-w)
        return m
    out=[]; no=0
    for cx,cy,r,k in C:
        o=[]
        for d in(0,.75,1.5,2.25,3.,3.75,4.5,5.25):
            for q in range(1 if not d else 12):
                x=round((cx+d*math.cos(q*.5236))/QU)*QU; y=round((cy+d*math.sin(q*.5236))/QU)*QU
                if cls(x,y) in(0,1,10): continue
                if gap(x,y)<.95: continue
                w=wall(x,y)
                if w<1.6 or near(doors,x,y)<2.0 or near(shel,x,y)<3.4 or near(zeb,x,y)<2.6 or near(trunks,x,y)<2.4: continue
                sh=near(shops,x,y); o.append((d-.55*min(w,4)+(1.6 if sh<3. else 0),x,y,w,sh))
        if not o: no+=1; continue
        o.sort(); keep=[]
        for p in o:
            if all(math.hypot(p[1]-e[1],p[2]-e[2])>.7 for e in keep): keep.append(p)
            if len(keep)==14: break
        out.append((cx,cy,r,int(k),keep))
    log['no place for a trunk within 5.25 m']=no; json.dump(out,open(G_:='ref/grounds/plan4.json','w')); L=[f'{p[1]:.2f},{p[2]:.2f}' for c in out for p in c[4]]; open('wt/grounds/.audit/judge4.csv','w').write('\n'.join(L)); print(log,'spots',len(L))
if mode=='write':
    out=json.load(open('ref/grounds/plan4.json')); J=open('ref/grounds/s/judge4.txt').read(); assert len(J)==sum(len(c[4]) for c in out)
    # ---- the opposite fault first: guessed trees in streets with no plant in the aerial at their own place nor where the page draws them
    N=len(A); X=np.r_[A['x'],B['x']]*QU; Y=np.r_[A['y'],B['y']]*QU; SRC=np.r_[A['q'],B['q']]; KD=np.r_[A['s'],B['s']]; live=np.ones(len(X),bool); live[list(gone)]=False
    cell=collections.defaultdict(list); [cell[int(t[0]//6),int(t[1]//6)].append(t) for t in T0]
    ST=np.zeros(len(X),'i4'); 
    for i in np.nonzero(live&(X>-6100)&(Y>-7700)&(Y<6200))[0]: ST[i]=street(X[i],Y[i])
    g=np.nonzero(live&np.isin(SRC,(4,6))&(ST>0))[0]; V1=sample(X[g],Y[g]); dx=np.copy(X[g]); dy=np.copy(Y[g])
    for n,i in enumerate(g):
        b=(5.8,None)
        for a in(-1,0,1):
            for c in(-1,0,1):
                for t in cell.get((int(X[i]//6)+a,int(Y[i]//6)+c),()):
                    if int(t[2])==KD[i] and int(t[3])==SRC[i]: d=math.hypot(t[0]-X[i],t[1]-Y[i]); b=min(b,(d,(float(t[0]),float(t[1]))),key=lambda q:q[0])
        if b[1]: dx[n],dy[n]=b[1]
    V2=sample(dx,dy); bad=(V1<.14)&(V2<.14); log['guessed trees in streets']=len(g); log['of these bare in the aerial: dropped']=int(bad.sum()); live[g[bad]]=False; json.dump([[float(X[i]),float(Y[i]),int(ST[i])] for i in g[bad]],open('ref/grounds/bare4.json','w'))
    # ---- the usual kind of a street, from the city's register (source 1 and 2)
    REG=[i for i in np.nonzero(live&np.isin(SRC,(1,2))&(KD!=24)&(KD!=25)&(KD!=26))[0]]; BYS=collections.defaultdict(list); RC=collections.defaultdict(list)
    for i in REG:
        if ST[i]: BYS[ST[i]].append(i)
        RC[int(X[i]//120),int(Y[i]//120)].append(i)
    top=lambda I:collections.Counter(int(KD[i]) for i in I).most_common(1)[0]
    def kind(x,y,k,r):
        L=[i for i in BYS.get(k,()) if math.hypot(X[i]-x,Y[i]-y)<70 and int(KD[i]) in UP]
        if len(L)>=2: return top(L)[0],'register, same street within 70 m'
        L=[i for i in BYS.get(k,()) if int(KD[i]) in UP]
        if len(L)>=4: return top(L)[0],'register, same street'
        L=[i for a in(-1,0,1) for b in(-1,0,1) for i in RC.get((int(x//120)+a,int(y//120)+b),()) if ST[i] and int(KD[i]) in UP]
        if len(L)>=5: return top(L)[0],'register, neighbouring streets'
        return ([6,13] if r>=4 else [19,20,0])[int(abs(x*7+y*3))%(2 if r>=4 else 3)],'usual street kind, a guess'
    rng=np.random.default_rng(5); new=[]; tg=collections.defaultdict(list); n=0
    for t in T0: tg[int(t[0]//8),int(t[1]//8)].append((float(t[0]),float(t[1])))
    perS=collections.Counter()
    for cx,cy,r,k,sp in out:
        pick=None
        for p in sp:
            c=J[n]; n+=1
            if pick is None and c=='0' and all(math.hypot(a-p[1],b-p[2])>=2.6 for i in(-1,0,1) for j in(-1,0,1) for a,b in tg.get((int(p[1]//8)+i,int(p[2]//8)+j),())): pick=p
        if not pick: log['page refused every spot']+=1; continue
        kd,why=kind(cx,cy,k,r); R=min(r+.4,KR[kd]*1.25); R=max(R,1.8); h=min(max(KH[kd]*(R/KR[kd])**.7,5.2),KH[kd]*1.2)
        new.append((pick[1],pick[2],kd,R,h)); tg[int(pick[1]//8),int(pick[2]//8)].append((pick[1],pick[2])); log['kind: '+why]+=1; perS[k]+=1; log['nearer than 3 m to a shop sign']+=pick[4]<3.; log['wall within 2.2 m']+=pick[3]<2.2
    # N56: single plants of the dry gardens, each where the aerial shows a dark spot
    a_=np.asarray(crop(1865,1245,2055,1435)).astype('f4'); L=a_.mean(2); sc=np.clip((box_(L,7)-box_(L,1))*6,0,255); mm=np.asarray(Image.fromarray(sc.astype('uint8')).filter(ImageFilter.MaxFilter(5))); pk=np.argwhere((sc.astype('uint8')==mm)&(sc>55)); ng=lambda P:[(1865+u*.21111,1435-v*.21111) for u,v in P]; Q=[]
    for P in ([(548,268),(590,262),(612,290),(640,330),(668,350),(690,400),(705,455),(712,520),(690,548),(560,552),(545,520),(552,440),(545,370),(520,320)],[(415,690),(440,700),(500,790),(590,800),(560,890),(430,895),(370,860),(375,790),(400,760)]):
        for v_,u_ in pk[np.argsort(-sc[pk[:,0],pk[:,1]])]:
            x,y=1865+u_/2,1435-v_/2
            if inr(ng(P),x,y) and all(math.hypot(a-x,b-y)>1.9 for a,b in Q): Q.append((x,y)); s=int(rng.choice([24,26,24,17,26])); new.append((x,y,s,rng.uniform(.8,1.3),rng.uniform(1.0,2.2)))
    log['plants of the dry gardens']=len(Q)
    B=B.copy(); fat=(B['s']==4)&(B['r']>13); B['r'][fat]=13; log['cypresses slimmed']=int(fat.sum())
    nb=live[N:]; o=[B[nb].tobytes()]+[struct.pack('<hhBBBB',round(x/QU),round(y/QU),s,6,min(255,round(r*10)),min(255,round(h*10))) for x,y,s,r,h in new]; tot=int(nb.sum())+len(new)
    open('wt/grounds/groundtrees.bin','wb').write(struct.pack('<I',tot)+b''.join(o)); D=[i for i in range(N) if not live[i]]; E=sorted([i<<1 for i in D]+[i<<1|1 for i in young if live[i]]); np.array(E,'<u4').tofile('wt/grounds/treefix.bin')
    json.dump({names[k-1]:v for k,v in perS.items()},open('ref/grounds/added4.json','w'),ensure_ascii=False); print(log); print('new',len(new),'ground file',len(B),'->',tot,'edits',len(FX),'->',len(E))
