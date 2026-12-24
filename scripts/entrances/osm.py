import urllib.request as u,urllib.parse as q,json,time
Q='''[out:json][timeout:170][bbox:32.02,34.73,32.15,34.86];
(node["entrance"];node["barrier"~"gate|lift_gate|swing_gate|entrance"];way["barrier"~"fence|wall|hedge|retaining_wall|guard_rail|railing"];way["service"~"driveway|parking_aisle"];way["amenity"="parking_entrance"];node["amenity"="parking_entrance"];way["highway"="steps"];node["amenity"~"bicycle_parking|recycling|waste_disposal"];way["amenity"="parking"];way["leisure"="garden"];);
out geom tags;'''
for h in ['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass.private.coffee/api/interpreter']*2:
    try:
        d=u.urlopen(u.Request(h,data=q.urlencode({'data':Q}).encode(),headers={'User-Agent':'tlv-3d-map/1.0'}),timeout=200).read(); j=json.loads(d); open('ref/entrances/data/osm.json','wb').write(d)
        import collections; c=collections.Counter()
        for e in j['elements']:
            t=e['tags']; c[(e['type'],)+tuple((k,t[k]) for k in('entrance','barrier','service','amenity','highway','leisure') if k in t)[:1]]+=1
        print(h,len(j['elements']),c.most_common(50)); break
    except Exception as e: print(h,e); time.sleep(15)
