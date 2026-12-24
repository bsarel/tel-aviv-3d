# survey points that miss the canopy: the survey's points are off by up to about ten metres on some streets, so each names the nearest crown without a name
from geo import *; from sp import NAMES
Z=np.load('seeds.npz'); T=Z['T']; n=len(T); lost=np.nonzero(T[:,10]==1)[0]; lost=[i for i in lost if T[i,4]==0 and T[i,3]!=4]; free=(T[:,3]==4); G=collections.defaultdict(list)
for i in np.nonzero(free)[0]: G[int(T[i,0]//10),int(T[i,1]//10)].append(i)
c=[]
for i in lost:
    x,y=T[i,:2]
    for u in(-1,0,1):
        for v in(-1,0,1):
            for j in G.get((int(x//10)+u,int(y//10)+v),()):
                d=math.hypot(T[j,5]-x,T[j,6]-y)
                if d<10: c.append((d,i,j))
c.sort(); a=set(); b=set(); drop=np.zeros(n,bool)
for d,i,j in c:
    if i in a or j in b: continue
    a.add(i); b.add(j); T[j,2]=T[i,2]; T[j,3]=5; drop[i]=True
print('survey points without canopy',len(lost),'gave their name to a crown nearby',len(a)); 
# of the rest: a second record of the same kind beside a named one is a duplicate
N=collections.defaultdict(list)
for i in np.nonzero(~drop&(T[:,4]>0))[0]: N[int(T[i,0]//10),int(T[i,1]//10)].append(i)
dup=0
for i in lost:
    if drop[i]: continue
    x,y,k=T[i,:3]; m=[(math.hypot(T[j,0]-x,T[j,1]-y),T[j,2]) for u in(-1,0,1) for v in(-1,0,1) for j in N.get((int(x//10)+u,int(y//10)+v),())]
    if any(d<4 or (d<10 and q==k) for d,q in m): drop[i]=True; dup+=1
print('duplicates',dup,'left as young or felled',int((~drop&(T[:,4]==0)).sum())); T=T[~drop]; np.savez_compressed('seeds.npz',T=T,SH=Z['SH']); print(len(T),collections.Counter(T[:,3].astype(int)))
