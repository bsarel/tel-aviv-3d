# hedges, shrubberies and flower beds as mapped in OpenStreetMap -> planting.json
from geo import *; from PIL import Image,ImageDraw
import zlib
H=[];Bd=[];OR=[]
for e in json.load(open('osm.json'))['elements']:
    if e['type']!='way': continue
    t=e['tags']; P=[((g['lon']-LON0)*KX,(g['lat']-LAT0)*KY) for g in e['geometry']]
    if any(abs(x)>HALF[0] or abs(y)>HALF[1] for x,y in P): continue
    if t.get('barrier')=='hedge':
        h=float(str(t.get('height','1.1')).split()[0])
        for (ax,ay),(bx,by) in zip(P,P[1:]):
            L=math.hypot(bx-ax,by-ay); n=max(1,round(L))
            if L<.3: continue
            for i in range(n): u=(i+.5)/n; H.append([round(ax+(bx-ax)*u,1),round(ay+(by-ay)*u,1),round(math.atan2(by-ay,bx-ax),2),round(L/n,2),h])
    elif t.get('landuse')=='flowerbed' or t.get('natural')=='shrubbery':
        Bd.append([0 if t.get('landuse')=='flowerbed' else 1,e['id']%4,[round(float(v),1) for q in P[:-1] for v in q]])
    elif t.get('landuse')=='orchard': OR.append(t)
json.dump({'hedges':H,'beds':Bd},open('../../wt/trees/planting.json','w'),separators=(',',':')); print('hedge metres',len(H),'beds',len(Bd),OR)
