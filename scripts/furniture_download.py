"""Downloads what the street furniture is built from: python furniture_download.py <src dir>

Municipal layers of the open GIS service, one page at a time with a pause (the server refuses clients that ask too
much), and three OpenStreetMap extracts through Overpass. Files that are already there are kept.
"""
import gzip, json, os, sys, time, urllib.parse as q, urllib.request as u

SRC = sys.argv[1]
GIS = 'https://gisn.tel-aviv.gov.il/arcgis/rest/services/IView2/MapServer/'
LAYERS = [420, 446, 449, 466, 476, 493, 543, 547, 586, 606, 662, 665, 673, 691, 696, 787, 790, 800, 834, 835, 841, 860, 943, 949, 951, 961, 966, 994]
HEAD = {'User-Agent': 'tlv-3d-map/1.0', 'Accept-Encoding': 'gzip'}
BOX = '32.028,34.735,32.150,34.855'
OSM = {
    'osm.json': '''[out:json][timeout:170];(
nwr["amenity"~"^(bench|waste_basket|recycling|bicycle_parking|bicycle_rental|post_box|vending_machine|drinking_water|telephone|clock|fountain|parcel_locker|public_bookcase)$"](BOX);
nwr["barrier"~"^(bollard|block)$"](BOX);nwr["tourism"~"^(artwork|information)$"](BOX);nwr["historic"~"^(memorial|monument)$"](BOX);
nwr["playground"](BOX);nwr["leisure"~"^(playground|fitness_station|picnic_table)$"](BOX);
nwr["man_made"~"^(flagpole|street_cabinet|advertising|mast|planter)$"](BOX);nwr["advertising"](BOX);
nwr["highway"~"^(traffic_sign|stop|give_way|speed_camera|crossing)$"](BOX););out tags geom;''',
    'osmst.json': '[out:json][timeout:170];way["highway"]["name"](BOX);out tags;',
    'osm2.json': '[out:json][timeout:120];(nwr["shop"="kiosk"](BOX);nwr["building"="kiosk"](BOX);nwr["amenity"="toilets"](BOX);nwr["generator:source"="solar"](BOX);nwr["amenity"="parcel_locker"](BOX);nwr["highway"="bus_stop"](BOX););out tags geom;',
}


def get(url, data=None, tries=6):
    for k in range(tries):
        try:
            b = u.urlopen(u.Request(url, data=data, headers=HEAD), timeout=180).read()
            d = json.loads(gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)
            if 'error' in d:
                raise OSError(d['error'])
            return d
        except Exception as e:
            print('  again:', e)
            time.sleep(20 * (k + 1))
    raise SystemExit('gave up: ' + url)


def layer(n):
    f = os.path.join(SRC, f'{n}.json')
    if os.path.exists(f):
        return
    m = get(f'{GIS}{n}?f=json')
    oid = next((x['name'] for x in m.get('fields', []) if x['type'] == 'esriFieldTypeOID'), 'OBJECTID')
    page, rows = min(1000, m.get('maxRecordCount', 1000)), []
    while True:
        a = q.urlencode({'where': '1=1', 'outFields': '*', 'returnGeometry': 'true', 'outSR': 4326, 'geometryPrecision': 7, 'resultOffset': len(rows), 'resultRecordCount': page, 'orderByFields': oid, 'f': 'json'})
        r = get(f'{GIS}{n}/query?{a}').get('features', [])
        rows += r
        time.sleep(1.5)
        if len(r) < page:
            break
    json.dump(rows, open(f, 'w'), ensure_ascii=False)
    print(n, m.get('name'), len(rows))


os.makedirs(SRC, exist_ok=True)
for n in LAYERS:
    layer(n)
for name, text in OSM.items():
    f = os.path.join(SRC, name)
    if not os.path.exists(f):
        json.dump(get('https://overpass-api.de/api/interpreter', q.urlencode({'data': text.replace('BOX', BOX)}).encode()), open(f, 'w'), ensure_ascii=False)
        print(name)
        time.sleep(10)
