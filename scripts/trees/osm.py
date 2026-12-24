import json,urllib.request as u,urllib.parse as q,time
Q='''[out:json][timeout:120];(way["barrier"="hedge"](32.02,34.72,32.16,34.87);way["landuse"~"flowerbed|orchard"](32.02,34.72,32.16,34.87);way["natural"~"scrub|shrubbery|tree_row|shrub"](32.02,34.72,32.16,34.87);node["natural"~"shrub|tree"](32.02,34.72,32.16,34.87);way["landuse"="grass"](32.02,34.72,32.16,34.87);way["leisure"="garden"](32.02,34.72,32.16,34.87););out tags geom;'''
for h in ['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass.private.coffee/api/interpreter']*2:
    try:
        d=json.load(u.urlopen(u.Request(h,data=q.urlencode({'data':Q}).encode(),headers={'User-Agent':'tlv-3d-map/1.0'}),timeout=150)); json.dump(d,open('osm.json','w'),ensure_ascii=False); break
    except Exception as e: print(h,e); time.sleep(8)
import collections as C
c=C.Counter()
for e in d['elements']:
    t=e['tags']; c[(e['type'],t.get('barrier') or t.get('natural') or t.get('landuse') or t.get('leisure'))]+=1
print(c); T=[e['tags'] for e in d['elements'] if e['tags'].get('natural')=='tree']; k=C.Counter(k for t in T for k in t); print(k.most_common(30)); print(C.Counter(t.get('species') or t.get('genus') or t.get('taxon') for t in T).most_common(30))
