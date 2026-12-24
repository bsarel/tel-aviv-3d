# no canopy polygons: the canopy points already in the base (one per about 45 m2 of canopy, single small crowns at their centre) stand in; crown area is estimated from the spacing
from geo import *; from sp import cls; import re
raw=rd('trees.b64.txt'); n=struct.unpack('<I',raw[:4])[0]; C=[(x*QU,y*QU) for x,y,k,s in (struct.unpack('<hhBB',raw[4+i*6:10+i*6]) for i in range(n)) if s==2]
S=[]
for f in json.load(open('628.json')):
    g=f['geometry']; a=f['attributes']
    if isinstance(g['x'],float): S.append(((g['x']-LON0)*KX,(g['y']-LAT0)*KY,cls(a['tree_name'],a['scientific_name']),1))
for e in json.load(open('osm.json'))['elements']:
    if e['type']=='node' and e['tags'].get('natural')=='tree':
        t=e['tags']; nm=' '.join(t.get(k,'') for k in('species','genus','taxon','species:he','species:en','name','name:he')).strip(); S.append(((e['lon']-LON0)*KX,(e['lat']-LAT0)*KY,cls(nm,'') if nm and cls(nm,'') else (-2 if t.get('leaf_type')=='palm' else -1),2))
for k in json.load(open('865.json')): g=k['geometry']; S.append(((g['x']-LON0)*KX,(g['y']-LAT0)*KY,cls(re.sub('[\u0591-\u05c7]','',k['attributes']['tree_name'] or ''),''),3))
S=[s for s in S if abs(s[0])<HALF[0] and abs(s[1])<HALF[1]]; S.sort(key=lambda s:-(s[2]>=0)*(1+(s[3]==3))); G=collections.defaultdict(list); K=[]
def close(G,x,y,r): return any(math.hypot(a-x,b-y)<r for u in(-1,0,1) for v in(-1,0,1) for a,b in G.get((int(x//8)+u,int(y//8)+v),()))
for s in S:
    if close(G,s[0],s[1],2.0 if s[3]==1 else 3): continue
    G[int(s[0]//8),int(s[1]//8)].append(s[:2]); K.append(s)
CG=collections.defaultdict(list)
for c in C: CG[int(c[0]//8),int(c[1]//8)].append(c)
T=[(*s,1.) for s in K]; ns=len(K)
for x,y in C:
    if not close(G,x,y,2.4): T.append((x,y,-1,4,1.))
T=np.array(T); XY=T[:,:2]; H=collections.defaultdict(list)
for i,(x,y) in enumerate(XY): H[int(x//10),int(y//10)].append(i)
A=np.zeros(len(T)); E=np.ones(len(T)); N=np.ones(len(T))
for i,(x,y) in enumerate(XY):
    j=np.array([k for u in(-1,0,1) for v in(-1,0,1) for k in H.get((int(x//10)+u,int(y//10)+v),())]); d=np.sort(np.hypot(XY[j,0]-x,XY[j,1]-y))[1:4]; d=d[d<10]; N[i]=1+len(d); A[i]=min(62,max(9,math.pi*(d.mean()*.62)**2)) if len(d) else 30.
O=np.column_stack((T[:,:4],A,XY,np.zeros(len(T))+.5,A*N,np.zeros(len(T))+.4,N)); np.savez_compressed('seeds.npz',T=O.astype(np.float32),SH=np.zeros((0,3),np.float32)); print('survey+osm',ns,'canopy',len(T)-ns)
