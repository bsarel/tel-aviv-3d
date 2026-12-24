# style corrections and facts that must be known before the walls are divided into cells
from lib import *
import pickle
def facts(B,G):
    F=collections.defaultdict(lambda:dict(f=0,s=255,y=0,n='')); C=collections.Counter()
    PL,PC,PB=pickle.load(open(D+'plots.pkl','rb')); PM=pickle.load(open(D+'permits.pkl','rb'))
    pt=lambda g:XY(g)
    for f in json.load(open(D+'682.json')):
        a=f['attributes']; r=f['geometry']['rings']
        ks=set()
        for q in r:
            p=np.array([((x-LON0)*KX,(y-LAT0)*KY) for x,y in q[:-1]]); lo,hi=p.min(0),p.max(0); ar=abs(area(p))
            for k in G.near(*((lo+hi)/2),float(max(hi-lo))/2+2):
                b=B[k]
                if b['h']<2.6 or b['flags']&8 or b['style'] in(8,9,10,11): continue
                ba=area(b['p'])
                if ba<30: continue
                c=b['c']; 
                if not (lo[0]<=c[0]<=hi[0] and lo[1]<=c[1]<=hi[1]) or not inside(p,*c): continue
                if ar<9000: ks.add(k)
        t=a['t_hatraa'] or ''
        for k in ks:
            d=F[k]; s=B[k]['style']
            if t not in('מרקם לשמירה','שימור מרקמי','מבנה חריג'): d['f']|=1
            if 'בינלאומי' in t and s in(0,1,3,4,5): d['s']=2
            if 'אקלקטי' in t and s in(0,2,3,4,5): d['s']=1
            if a['shem_mivne'] and a['shem_mivne'].strip() and len(ks)==1: d['n']=a['shem_mivne'].strip()
            C[t[:20]]+=1
    for k,pc in PB.items():
        q=PM.get(pc); b=B[k]
        if not q or area(b['p'])<60 or b['style'] in(8,9,10,11): continue
        big=max(PC[pc][1],key=lambda z:z[1])[0]==k
        if q['ren'] and big: F[k]['f']|=2; F[k]['y']=max(F[k]['y'],q['ren']-2000)
        if q['new'] and big and (b['year']>=2012 or not b['year']): F[k]['f']|=4; F[k]['y']=max(F[k]['y'],q['new']-2000)
        if q['ramp'] and big: F[k]['f']|=8
    def host(x,y,r):
        h=[k for k in G.near(x,y,r) if B[k]['h']>2.6 and B[k]['style'] not in(8,9,10,11)]; c=[k for k in h if inside(B[k]['p'],x,y)]
        if c: return c[0]
        d=[(segd(B[k]['p'],x,y)[0].min(),k) for k in h]; return min(d)[1] if d and min(d)[0]<r else None
    for f in json.load(open(D+'570.json')):
        k=host(*XY(f['geometry']),12)
        if k is not None: F[k]['f']|=16; C['yard racks']+=1
    for L in(461,460):
        for f in json.load(open(D+f'{L}.json')):
            if not f.get('geometry'): continue
            k=host(*XY(f['geometry']),10)
            if k is not None and (L==461 or B[k]['style']==7): F[k]['f']|=32; C['school']+=1
    # old Jaffa and Ajami: stone houses. The tell inland (Old Jaffa) is stone throughout; elsewhere only houses listed or built before 1949
    J=np.array([(32.0558,34.7500),(32.0558,34.7560),(32.0520,34.7560),(32.0500,34.7530),(32.0510,34.7490)]); J=np.c_[(J[:,1]-LON0)*KX,(J[:,0]-LAT0)*KY]
    A2=np.array([(32.0560,34.7490),(32.0565,34.7590),(32.0480,34.7600),(32.0380,34.7530),(32.0390,34.7440)]); A2=np.c_[(A2[:,1]-LON0)*KX,(A2[:,0]-LAT0)*KY]
    for b in B:
        if b['flags']&8 or b['h']>17 or b['h']<2.8 or b['style'] in(5,6,8,9,10,11) or area(b['p'])<35: continue
        x,y=b['c']
        if inside(J,x,y) or inside(A2,x,y) and (b['style'] in(1,2) or F[b['i']]['f']&1 if b['i'] in F else b['style'] in(1,2)): 
            F[b['i']]['f']|=64; F[b['i']]['s']=1 if b['style']!=7 else 255; C['jaffa stone']+=1
    for k,d in F.items():
        if d['s']!=255 and 'kst' not in B[k]: B[k]['style']=d['s']
    print('facts',len(F),C); return F
