# OpenStreetMap outlines that double municipal buildings (both would be drawn, one inside the other)
from lib import *
def dups(B):
    G=Grid(); mun=[b for b in B if not b['flags']&8 and b['h']>2 and b['style'] not in(9,10)]; [G.add(b['lo'],b['hi'],b['i']) for b in mun]; out=[]
    for b in B:
        if not b['flags']&8: continue
        lo,hi=b['lo'],b['hi']; ks=[k for k in G.near(*((lo+hi)/2),float(max(hi-lo))/2)]
        if not ks: continue
        s=max(1.,float(max(hi-lo))/18); n=c=0; hs=collections.Counter()
        for x in np.arange(lo[0]+s/2,hi[0],s):
            for y in np.arange(lo[1]+s/2,hi[1],s):
                if inside(b['p'],x,y):
                    n+=1
                    for k in ks:
                        if inside(B[k]['p'],x,y): c+=1; hs[k]+=1; break
        if not c: continue
        r=c/n; cov=max(hs[k]*s*s/max(1,abs(area(B[k]['p']))) for k in hs)
        if r>.5 or r>.25 and cov>.6: out.append((b['i'],hs.most_common(1)[0][0],round(r,2),round(cov,2)))
    return out
if __name__=='__main__':
    B=load(); d=dups(B); print(len(d),[x for x in d if x[0] in(48408,49840,46213)]); json.dump([x[:2] for x in d],open(D+'dups.json','w'))
