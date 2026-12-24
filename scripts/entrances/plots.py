exec(open('build_entrances.py').read().split('FA={}')[0]); 
import re,time,pickle
src=open('build_entrances.py').read(); exec('RD=roads'+src.split('RD=roads')[1].split('SH=collections')[0])
DO,EXTRA=pickle.load(open(D+'doors.pkl','rb'))
def simp(p,t): # drop points closer than t to the line of their neighbours
    p=[tuple(q) for q in p]; ch=True
    while ch and len(p)>3:
        ch=False
        for i in range(len(p)):
            a,b,c=np.array(p[i-1]),np.array(p[i]),np.array(p[(i+1)%len(p)]); d=c-a; L=math.hypot(*d)
            if (abs(d[0]*(b-a)[1]-d[1]*(b-a)[0])/L if L>.01 else 0)<t: p.pop(i); ch=True; break
    return np.array(p)
PC=[]; PG=Grid(40)
for f in json.load(open(D+'524.json')):
    for r in f['geometry'].get('rings',[])[:1]:
        p=np.array([((x-LON0)*KX,(y-LAT0)*KY) for x,y in r[:-1]]); 
        if len(p)<3: continue
        a=area(p); 
        if abs(a)<30: continue
        if a<0: p=p[::-1]
        PC.append(dict(p=p,a=abs(a),lo=p.min(0),hi=p.max(0),b=[])); PG.add(p.min(0),p.max(0),len(PC)-1)
print('parcels',len(PC),np.percentile([q['a'] for q in PC],[5,25,50,75,95,99]).round())
def parcel(x,y): return [k for k in PG.near(x,y) if (PC[k]['lo']<=[x,y]).all() and (PC[k]['hi']>=[x,y]).all() and inside(PC[k]['p'],x,y)]
for b in B:
    if b['flags']&8 or b['h']<2.6 or b['style'] in(8,9,10,11): continue
    ba=area(b['p']); 
    if ba<35: continue
    P,T,L,N=edges(b['p']); w=L.sum(); c=collections.Counter()
    pts=[b['c']]+[P[i]+T[i]*L[i]/2-N[i]*1.2 for i in range(len(L)) if L[i]>3]
    for q in pts:
        for k in parcel(*q): c[k]+=1
    if c:
        k,n=c.most_common(1)[0]; b['pc']=k; PC[k]['b'].append((b['i'],ba))
bl=[q for q in PC if q['b']]; print('built parcels',len(bl))
out=[]; C=collections.Counter()
for i,q in enumerate(PC):
    if not q['b'] or not any(k in DO for k,_ in q['b']): continue
    cov=sum(a for _,a in q['b'])/q['a']; C['tot']+=1
    if q['a']>9000: C['too big']+=1; continue
    if cov>.93: C['no yard']+=1; continue
    p=simp(q['p'],.25)
    if len(p)>40: C['many pts']+=1; continue
    P,T,L,N=edges(p); ty=[]
    for j in range(len(p)):
        m=P[j]+T[j]*L[j]/2+N[j]*2.2; nb=[k for k in parcel(*m) if k!=i and PC[k]['b'] and PC[k]['a']<9000]
        g=gap(*m); ty.append(0 if nb else 1 if g<9 else 2)
    out.append((i,p,ty,cov)); C['kept']+=1
    if 1 in ty: C['with street edge']+=1
print(C,'pts',sum(len(o[1]) for o in out)); pickle.dump((out,[(q['a'],q['b']) for q in PC],{b['i']:b['pc'] for b in B if 'pc' in b}),open(D+'plots.pkl','wb'))
# facts from the permits
PF=collections.Counter(); F={}
for f in json.load(open(D+'772.json')):
    a=f['attributes']; t=(a['tochen_bakasha'] or ''); s=a['sug_bakasha'] or ''; st=a['building_stage']; g=np.array([((x-LON0)*KX,(y-LAT0)*KY) for x,y in f['geometry']['rings'][0]]); c=g.mean(0)
    done=st in('קיימת לפחות תעודת גמר אחת','קיים אכלוס'); ks=parcel(*c)
    y=max([time.gmtime(a[k]/1000).tm_year for k in('permission_date','tr_hathalat_bniya') if isinstance(a[k],(int,float))]+[int(m) for k in('finished','occupation') for m in re.findall(r'(20\d\d)',str(a[k] or ''))]+[0])
    new='בניה חדשה בני' in s; add=a['sw_tama_38_tosefet']=='כן' or 'תוספת בניה לפי תמ' in s or 'תוספת בניה או קומות' in s; mk=re.search(r'כמות מקומות חניה: (\d+)',t); fe=re.search(r'גדר בגבולות מגרש בגובה \(מטר\): ([\d.]+)',t)
    park=int(mk[1]) if mk else 0; bas='מרתפים' in t
    for k in ks:
        d=F.setdefault(k,dict(new=0,ren=0,ramp=0,fence=0,site=0))
        if done and new: d['new']=max(d['new'],y); PF['new done']+=1
        if done and add and not new: d['ren']=max(d['ren'],y); PF['renewed done']+=1
        if done and bas and park>=6: d['ramp']=1; PF['ramp']+=1
        if done and fe: d['fence']=float(fe[1]); PF['fence']+=1
        if st=='בבניה' and new: d['site']=1; PF['under construction']+=1
print(PF); L6=json.load(open(D+'682.json')); nm=[f['attributes']['shem_mivne'].strip() for f in L6 if (f['attributes']['shem_mivne'] or '').strip()]; print('listed named',len(nm),nm[:400]); print(collections.Counter(f['attributes']['t_hatraa'] for f in L6)); pickle.dump(F,open(D+'permits.pkl','wb'))
