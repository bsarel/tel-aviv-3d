import urllib.request as u,urllib.parse as q,time,json
bb='32.0190,34.7250,32.1560,34.8660'
s=f'[out:json][timeout:170];(nwr[power]({bb});nwr[amenity~"^(fuel|bus_station|grave_yard|car_wash|school|kindergarten|recycling|crematorium)$"]({bb});nwr[landuse~"cemetery|industrial|depot|greenhouse_horticulture|plant_nursery|farmyard"]({bb});nwr[cemetery]({bb});nwr[man_made~"mast|tower|water_tower|storage_tank|antenna|communications_tower|silo|gasometer"]({bb});nwr["tower:type"]({bb});nwr[barrier~"wall|noise_barrier|fence|hedge"]({bb});nwr[junction=roundabout]({bb});nwr[wall=noise_barrier]({bb});nwr[building~"grandstand|stadium|service|air_dome|tent|roof|greenhouse"]({bb});nwr[leisure~"track|pitch|bleachers|stadium"]({bb}););out tags geom;'
M=['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass.private.coffee/api/interpreter']
for t in range(9):
    try:
        b=u.urlopen(u.Request(M[t%3],data=q.urlencode({'data':s}).encode(),headers={'User-Agent':'tlv-3d-map/1.0'}),timeout=200).read(); j=json.loads(b); assert len(j['elements'])>5; open('osm_x.json','wb').write(b); print(len(j['elements']),len(b)); break
    except Exception as e: print(M[t%3],str(e)[:100]); time.sleep(10)
