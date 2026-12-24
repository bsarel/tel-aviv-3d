"""Build compact render data for all of Tel Aviv-Yafo.

Inputs (in tlv/): b513/*.json (municipal buildings), l551 (gardens), l968 (beaches), l628b (trees), osm_tlv.json.
Outputs (in out dir): meta.json, buildings.bin, roads.bin, graph.bin, trees.bin, areas.json, rails.json, points.bin
"""
import json, glob, math, struct, sys, os, random, collections, re

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
LON0, LAT0 = 34.7935, 32.0875
KX, KY = math.cos(math.radians(LAT0)) * 111320.0, 110950.0
Q = 4  # coordinate quantum: 1/4 m
HALF_X, HALF_Y = 6800, 7600  # metres, clip box around origin
rnd = random.Random(7)


def xy(lon, lat):
    return ((lon - LON0) * KX, (lat - LAT0) * KY)


def q(v):
    return max(-32767, min(32767, int(round(v * Q))))


def inbox(x, y, m=0):
    return abs(x) < HALF_X + m and abs(y) < HALF_Y + m


def area(p):
    s = 0.0
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        s += a[0] * b[1] - b[0] * a[1]
    return s / 2


def clean_ring(r):
    r = [tuple(c) for c in r]
    if len(r) > 1 and r[0] == r[-1]:
        r = r[:-1]
    out = []
    for c in r:
        if not out or abs(c[0] - out[-1][0]) > 0.05 or abs(c[1] - out[-1][1]) > 0.05:
            out.append(c)
    return out


def simplify(pts, tol=0.35):
    """Douglas-Peucker on a closed ring (keeps shape, drops near-collinear vertices)."""
    if len(pts) < 5:
        return pts
    def dp(seg):
        if len(seg) < 3:
            return seg
        a, b = seg[0], seg[-1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1e-9
        best, bi = -1, 0
        for i in range(1, len(seg) - 1):
            d = abs((seg[i][0] - a[0]) * dy - (seg[i][1] - a[1]) * dx) / L
            if d > best:
                best, bi = d, i
        if best > tol:
            return dp(seg[:bi + 1])[:-1] + dp(seg[bi:])
        return [a, b]
    # split ring at farthest point from first vertex
    far = max(range(len(pts)), key=lambda i: (pts[i][0] - pts[0][0]) ** 2 + (pts[i][1] - pts[0][1]) ** 2)
    r = dp(pts[:far + 1])[:-1] + dp(pts[far:] + [pts[0]])[:-1]
    return r if len(r) >= 3 else pts


class Grid:
    def __init__(self, cell=40):
        self.c, self.g = cell, collections.defaultdict(list)

    def add_poly(self, p, val):
        xs, ys = [c[0] for c in p], [c[1] for c in p]
        for gx in range(int(min(xs) // self.c), int(max(xs) // self.c) + 1):
            for gy in range(int(min(ys) // self.c), int(max(ys) // self.c) + 1):
                self.g[(gx, gy)].append(val)

    def add_pt(self, x, y, val):
        self.g[(int(x // self.c), int(y // self.c))].append(val)

    def near(self, x, y, r=1):
        gx, gy = int(x // self.c), int(y // self.c)
        for i in range(gx - r, gx + r + 1):
            for j in range(gy - r, gy + r + 1):
                yield from self.g.get((i, j), ())

    def at(self, x, y):
        return self.g.get((int(x // self.c), int(y // self.c)), ())


def inpoly(x, y, p):
    c = False
    j = len(p) - 1
    for i in range(len(p)):
        xi, yi = p[i]
        xj, yj = p[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
            c = not c
        j = i
    return c


def centroid(p):
    return (sum(c[0] for c in p) / len(p), sum(c[1] for c in p) / len(p))


# ------------------------------------------------------------------ buildings
STYLE = dict(context=0, old=1, bauhaus=2, state=3, late=4, modern=5, tower=6, public=7, shed=8, building_site=9, shelter=10, utility=11)
buildings = []  # dict(poly, h, floors, year, style, flags, name)
# corrections where the 2019 survey predates the building: municipal oid -> fields (sources in README)
OVERRIDES = {38685: dict(h=161.7, floors=42, year=2024, name='לנדמרק TLV · מגדל A', typ='מבנה רגיל', sign='Optibus', manual=True)}
signs = []
mun_grid = Grid(40)
for f in sorted(glob.glob(f'{SRC}/b513/*.json')):
    for ft in json.load(open(f))['features']:
        a, g = ft['attributes'], ft.get('geometry') or {}
        rings = [clean_ring([xy(*c) for c in r]) for r in g.get('rings', [])]
        rings = [r for r in rings if len(r) >= 3 and abs(area(r)) > 1.5]
        if not rings:
            continue
        typ = (a.get('t_sug_mivne') or '').strip()
        ov = OVERRIDES.get(a.get('oid_mivne'))
        if ov:
            a = dict(a, gova_simplex_2019=ov['h'], ms_komot=ov['floors'], year=ov['year'], shem_mivne=ov['name'])
            typ = ov['typ']
        h = None
        for k in ('gova_simplex_2019', 'gova_mpi_2009', 'dsm_max'):
            v = a.get(k)
            if v and 1.5 < v < 400:
                h = float(v)
                break
        floors = a.get('ms_komot') or 0
        est = False
        if h is None:
            h = floors * 3.2 + 1.5 if floors else 8.0
            est = not floors
        if not floors or (not est and h / floors > 6.5):  # floor count missing or contradicts the measured height
            floors = max(1, int(round((h - 1.5) / 3.2)))
        year = a.get('year') or 0
        pil = (a.get('t_amudim') or '') in ('כן', 'קיימת קומה מפולשת')
        if typ == 'מבנה ארעי':
            style = STYLE['shed']
        elif typ == 'תחנת אוטובוס':
            style, h = STYLE['shelter'], 2.7
        elif typ in ('אנטנה', 'מיכל', 'מגדל מים'):
            style = STYLE['utility']
        elif typ == 'מבנה בבנייה':
            style = STYLE['building_site']
        elif h >= 48 or (floors >= 15 and (year == 0 or year >= 1985)):
            style = STYLE['tower']
        elif typ == 'מבנה ציבור':
            style = STYLE['public']
        elif year and year < 1931:
            style = STYLE['old']
        elif year and year < 1949:
            style = STYLE['bauhaus']
        elif year and year < 1972:
            style = STYLE['state']
        elif year and year < 2000:
            style = STYLE['late']
        elif year:
            style = STYLE['modern']
        else:
            style = STYLE['state'] if floors <= 4 else STYLE['late'] if floors <= 9 else STYLE['modern']
        flags = (1 if pil else 0) | (2 if typ == 'מבנה ציבור' else 0) | (16 if est else 0) | (32 if ov and ov.get('manual') else 0)
        # keep outer rings only (holes are courtyards; walls of holes are rarely visible from above)
        outers = [r for r in rings if area(r) < 0] or rings  # esri outer rings are clockwise (negative area)
        for r in outers:
            r = simplify(r)
            if abs(area(r)) < 1.5:
                continue
            b = dict(poly=r, h=h, floors=min(255, floors), year=year, style=style, flags=flags, name=(a.get('shem_mivne') or '').strip(), src='tlv')
            buildings.append(b)
            mun_grid.add_poly(r, len(buildings) - 1)
            if ov and ov.get('sign'):
                signs.append(dict(b=len(buildings) - 1, text=ov['sign']))
n_mun = len(buildings)

osm = json.load(open(f'{SRC}/osm_tlv.json'))


def num(s):
    try:
        return float(str(s).split()[0].replace('m', '').replace(',', '.'))
    except Exception:
        return None


n_ctx = 0
for b in osm['osm_buildings']:
    t = b['tags']
    if 'building:part' in t and 'building' not in t:
        continue
    r = clean_ring([xy(*c) for c in b['c']])
    if len(r) < 3 or abs(area(r)) < 6:
        continue
    cx, cy = centroid(r)
    if not inbox(cx, cy):
        continue
    if any(inpoly(cx, cy, buildings[i]['poly']) for i in mun_grid.at(cx, cy)):
        continue
    # skip if a municipal building centroid lies inside this OSM footprint (shape mismatch duplicate)
    if any(inpoly(*centroid(buildings[i]['poly']), r) for i in mun_grid.at(cx, cy)):
        continue
    h = num(t.get('height'))
    lv = num(t.get('building:levels'))
    est = False
    if not h:
        if lv:
            h = lv * 3.2 + 1.5
        else:
            A = abs(area(r))
            h = 7 + rnd.random() * 8 if A > 120 else 4 + rnd.random() * 4
            est = True
    floors = int(lv) if lv else max(1, int(round((h - 1.5) / 3.2)))
    style = STYLE['tower'] if h >= 48 else STYLE['context']
    buildings.append(dict(poly=simplify(r), h=h, floors=min(255, floors), year=0, style=style, flags=8 | (16 if est else 0),
                          name=t.get('name:he') or t.get('name') or '', src='osm'))
    n_ctx += 1

names = []
with open(f'{OUT}/buildings.bin', 'wb') as fh:
    npts = sum(len(b['poly']) for b in buildings)
    fh.write(struct.pack('<II', len(buildings), npts))
    for b in buildings:
        ni = 0
        if b['name']:
            names.append(b['name'])
            ni = len(names)
        fh.write(struct.pack('<HHHBBHH', min(65535, int(round(b['h'] * 10))), b['year'], len(b['poly']), b['floors'], b['style'], b['flags'], ni))
    for b in buildings:
        for x, y in b['poly']:
            fh.write(struct.pack('<hh', q(x), q(y)))
print('buildings', len(buildings), 'municipal', n_mun, 'osm context', n_ctx)

# addresses: municipal address points (layer 928) assigned to the building that contains them, else the nearest within 12 m
addr_pts = []
for f in sorted(glob.glob(f'{SRC}/l928/*.json')):
    for ft in json.load(open(f))['features']:
        g, a = ft.get('geometry') or {}, ft['attributes']
        try:
            x, y = xy(float(g['x']), float(g['y']))
        except (KeyError, TypeError, ValueError):
            continue
        if a.get('ktovet'):
            addr_pts.append((x, y, a['ktovet'].strip()))
addresses, addr_of = [], [0] * len(buildings)
bld_grid = Grid(30)
for i, b in enumerate(buildings):
    bld_grid.add_poly(b['poly'], i)
per_bld = collections.defaultdict(list)
for x, y, s in addr_pts:
    hit = next((i for i in bld_grid.at(x, y) if inpoly(x, y, buildings[i]['poly'])), None)
    if hit is None:
        best, bd = None, 12.0
        for i in set(bld_grid.near(x, y, 1)):
            cx, cy = centroid(buildings[i]['poly'])
            d = min(math.dist((x, y), c) for c in buildings[i]['poly'] + [(cx, cy)])
            if d < bd:
                best, bd = i, d
        hit = best
    if hit is not None:
        per_bld[hit].append(s)
for i, lst in per_bld.items():
    lst = sorted(set(lst), key=lambda s: (s.rsplit(' ', 1)[0], int(''.join(ch for ch in s.rsplit(' ', 1)[-1] if ch.isdigit()) or 0)))
    label = lst[0] if len(lst) == 1 else lst[0] + (', ' + lst[-1].rsplit(' ', 1)[-1] if lst[0].rsplit(' ', 1)[0] == lst[-1].rsplit(' ', 1)[0] else ', ' + lst[-1])
    addresses.append(label)
    addr_of[i] = len(addresses)
with open(f'{OUT}/addr.bin', 'wb') as fh:
    fh.write(struct.pack(f'<{len(addr_of)}H', *addr_of))
print('addresses', len(addr_pts), 'buildings with address', len(per_bld))
# every address point, compact, for search: [x, y, street index, house number]
addr_streets, addr_si, addr_out = [], {}, []
for x, y, lab in addr_pts:
    m = re.match(r'^(.*\S)\s+(\d+\S*)$', lab)
    if not m:
        continue
    st, hn = m.group(1), m.group(2)
    if st not in addr_si:
        addr_si[st] = len(addr_streets); addr_streets.append(st)
    addr_out.append([round(x), round(y), addr_si[st], hn])

# bus stops: municipal stops layer (956) with name and code, plus OSM stops that the city layer does not cover
stops = []
for f in sorted(glob.glob(f'{SRC}/l956/*.json')):
    for ft in json.load(open(f))['features']:
        a, g = ft['attributes'], ft.get('geometry') or {}
        try:
            x, y = xy(float(g['x']), float(g['y']))
        except (KeyError, TypeError, ValueError):
            continue
        if a.get('location_type') not in ('0', 0, None, ''):
            continue
        stops.append([round(x, 1), round(y, 1), (a.get('stop_name') or '').strip(), a.get('makat_mot') or 0, (a.get('stop_address') or '').strip()])
n_city_stops = len(stops)
stop_grid = Grid(50)
for s in stops:
    stop_grid.add_pt(s[0], s[1], s)
for p in osm['points']:
    if p['k'] != 'bus_stop':
        continue
    x, y = xy(p['lon'], p['lat'])
    if not inbox(x, y) or any(math.dist((x, y), (s[0], s[1])) < 35 for s in stop_grid.near(x, y, 1)):
        continue
    stops.append([round(x, 1), round(y, 1), p.get('name:he') or p.get('name') or '', 0, ''])
print('stops city', n_city_stops, 'total', len(stops))

# ------------------------------------------------------------------ roads
RCLS = ['motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street', 'service', 'pedestrian',
        'footway', 'path', 'cycleway', 'steps', 'track', 'busway', 'motorway_link', 'trunk_link', 'primary_link', 'secondary_link',
        'tertiary_link', 'construction', 'corridor', 'road', 'bus_guideway']
DEFW = dict(motorway=7.0, trunk=7.0, primary=7.0, secondary=6.5, tertiary=6.0, unclassified=5.5, residential=5.5, living_street=4.5,
            service=3.5, pedestrian=6.0, footway=2.0, path=1.6, cycleway=2.0, steps=2.0, track=3.0, busway=3.5, motorway_link=4.0,
            trunk_link=4.0, primary_link=4.0, secondary_link=4.0, tertiary_link=4.0, construction=5.0, corridor=1.5, road=5.0, bus_guideway=3.5)
LANEW = 3.3
DRIVE = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street', 'service', 'busway',
         'motorway_link', 'trunk_link', 'primary_link', 'secondary_link', 'tertiary_link', 'road', 'bus_guideway'}
street_names = []
sn_idx = {}
osm_en = {}
roads_out = []
for r in osm['roads']:
    t = r['tags']
    hw = t['highway']
    if hw not in RCLS or t.get('area') == 'yes':
        continue
    if t.get('tunnel') in ('yes', 'building_passage') and hw not in ('motorway', 'trunk'):
        continue
    pts = [xy(*c) for c in r['c']]
    if not any(inbox(x, y, 300) for x, y in pts):
        continue
    lanes = num(t.get('lanes'))
    oneway = t.get('oneway') in ('yes', '1', 'true') or t.get('junction') == 'roundabout' or hw in ('motorway',)
    w = num(t.get('width'))
    if not w:
        if lanes and hw in DRIVE:
            w = lanes * LANEW
        else:
            w = DEFW[hw] * (1 if oneway or hw not in DRIVE or hw in ('service', 'living_street') else 2) if hw in DRIVE else DEFW[hw]
            if hw in ('residential', 'unclassified') and not oneway:
                w = 6.5
            if hw in ('residential', 'unclassified') and oneway:
                w = 4.5
    if not lanes and hw in DRIVE:
        lanes = max(1, round(w / LANEW))
    name = t.get('name:he') or t.get('name') or ''
    if name and t.get('name:en'):
        osm_en.setdefault(name, t['name:en'])
    if name and name not in sn_idx:
        street_names.append(name)
        sn_idx[name] = len(street_names)
    flags = (1 if oneway else 0) | (2 if t.get('bridge') else 0) | (4 if t.get('tunnel') else 0) | (8 if hw == 'busway' or t.get('bus') == 'designated' else 0) \
        | (16 if t.get('oneway:bus') == 'no' or t.get('busway') in ('opposite_lane', 'opposite_track') else 0) \
        | (32 if t.get('sidewalk') in ('both', 'left', 'right', 'separate', None) and hw in ('primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'living_street') else 0)
    roads_out.append(dict(cls=RCLS.index(hw), w=w, lanes=int(lanes or 0), flags=flags, name=sn_idx.get(name, 0), pts=pts, nodes=r['n'],
                          layer=int(num(t.get('layer')) or 0), oneway=oneway, hw=hw, osm=r['id'],
                          bus_ok=t.get('bus') not in ('no',) and t.get('access') not in ('no', 'private') or t.get('bus') in ('yes', 'designated') or t.get('psv') in ('yes', 'designated')))
with open(f'{OUT}/roads.bin', 'wb') as fh:
    fh.write(struct.pack('<II', len(roads_out), sum(len(r['pts']) for r in roads_out)))
    for r in roads_out:
        fh.write(struct.pack('<BBBbHH', r['cls'], min(255, int(round(r['w'] * 4))), max(0, min(12, r['lanes'])), max(-5, min(5, r['layer'])), r['flags'], r['name']) + struct.pack('<H', len(r['pts'])) + b'\0\0')
    for r in roads_out:
        for x, y in r['pts']:
            fh.write(struct.pack('<hh', q(x), q(y)))
print('roads', len(roads_out))

# ------------------------------------------------------------------ drivable graph for bus map-matching
node_xy, node_id = {}, {}
edges = []
for r in roads_out:
    if r['hw'] not in DRIVE or not r['bus_ok']:
        continue
    if r['hw'] == 'service' and r['w'] < 3:
        continue
    ids = r['nodes']
    for nid, p in zip(ids, r['pts']):
        if nid not in node_id:
            node_id[nid] = len(node_xy)
            node_xy[node_id[nid]] = p
    for a, b in zip(ids, ids[1:]):
        # direction: 0 both, 1 forward only (bus may still go both ways when contraflow allowed)
        d = 1 if r['oneway'] and not (r['flags'] & 16) else 0
        edges.append((node_id[a], node_id[b], d, r['cls'], max(1, min(12, r['lanes'] or 1)), min(255, int(round(r['w'] * 4)))))
with open(f'{OUT}/graph.bin', 'wb') as fh:
    fh.write(struct.pack('<II', len(node_xy), len(edges)))
    for i in range(len(node_xy)):
        x, y = node_xy[i]
        fh.write(struct.pack('<hh', q(x), q(y)))
    for a, b, d, c, ln, w4 in edges:
        fh.write(struct.pack('<IIBBBB', a, b, d, c, ln, w4))
print('graph nodes', len(node_xy), 'edges', len(edges))

# ------------------------------------------------------------------ rails
rails = []
for r in osm['rails']:
    t = r['tags']
    rw = t['railway']
    if rw not in ('rail', 'light_rail', 'construction', 'narrow_gauge', 'subway', 'tram'):
        continue
    pts = [xy(*c) for c in r['c']]
    if not any(inbox(x, y, 300) for x, y in pts):
        continue
    rails.append(dict(t=rw, tunnel=1 if t.get('tunnel') else 0, bridge=1 if t.get('bridge') else 0, name=t.get('name', ''),
                      p=[v for c in pts for v in (round(c[0], 1), round(c[1], 1))]))

# ------------------------------------------------------------------ areas (parks, water, beach, plazas, parking) + sea
areas = []
def add_area(kind, rings, name=''):
    rr = []
    for r in rings:
        r = clean_ring(r)
        if len(r) >= 3:
            rr.append([v for c in r for v in (round(c[0], 1), round(c[1], 1))])
    if rr and any(inbox(rr[0][i], rr[0][i + 1], 200) for i in range(0, len(rr[0]), 2)):
        areas.append(dict(k=kind, n=name, r=rr))

for a in osm['areas']:
    for poly in a['p']:
        add_area(a['k'], [[xy(*c) for c in ring] for ring in poly], a['name'])
for f in sorted(glob.glob(f'{SRC}/l551/*.json')):
    for ft in json.load(open(f))['features']:
        g = ft.get('geometry') or {}
        rings = [[xy(*c) for c in r] for r in g.get('rings', [])]
        if rings:
            add_area('garden_tlv', rings, (ft['attributes'].get('shem_gan') or '').strip())
for f in sorted(glob.glob(f'{SRC}/l968/*.json')):
    for ft in json.load(open(f))['features']:
        g = ft.get('geometry') or {}
        rings = [[xy(*c) for c in r] for r in g.get('rings', [])]
        if rings:
            add_area('beach', rings, (ft['attributes'].get('shem_hof') or '').strip())

# coastline: chain ways (land on the left), then close the chain against the western edge
segs = [[xy(*c) for c in w['c']] for w in osm['coast']]
chains = []
while segs:
    ch = segs.pop(0)
    grown = True
    while grown:
        grown = False
        for s in list(segs):
            if math.dist(s[0], ch[-1]) < 1:
                ch += s[1:]; segs.remove(s); grown = True
            elif math.dist(s[-1], ch[0]) < 1:
                ch = s[:-1] + ch; segs.remove(s); grown = True
    chains.append(ch)
main = max(chains, key=len)
WX = -HALF_X - 2000
clip = [p for p in main if abs(p[1]) < HALF_Y + 1500]
if clip[0][1] < clip[-1][1]:
    clip = clip[::-1]
sea = clip + [(WX, clip[-1][1]), (WX, clip[0][1])]
areas.insert(0, dict(k='sea', n='הים התיכון', r=[[v for c in sea for v in (round(c[0], 1), round(c[1], 1))]]))
print('areas', len(areas), 'coast chains', [len(c) for c in chains])

# ------------------------------------------------------------------ points
PK = ['crossing', 'traffic_signals', 'bus_stop', 'street_lamp', 'bench', 'bicycle_rental', 'cafe', 'restaurant', 'bar', 'fast_food',
      'rail_station', 'rail_subway_entrance', 'pt_station', 'fuel', 'stop']
# crossing orientation from the road that holds the node
node_dir = {}
for r in roads_out:
    if r['hw'] in DRIVE:
        ids, pts = r['nodes'], r['pts']
        for i, nid in enumerate(ids):
            a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
            node_dir.setdefault(nid, (math.atan2(b[1] - a[1], b[0] - a[0]), r['w']))
pts_out, poi_names = [], []
for p in osm['points']:
    if p['k'] not in PK:
        continue
    x, y = xy(p['lon'], p['lat'])
    if not inbox(x, y):
        continue
    ang, w = node_dir.get(p['id'], (0.0, 0.0))
    nm = p.get('name:he') or p.get('name') or ''
    ni = 0
    if nm:
        poi_names.append(nm)
        ni = len(poi_names)
    pts_out.append((PK.index(p['k']), q(x), q(y), int(round((ang % math.pi) / math.pi * 255)), min(255, int(w * 4)), ni))
with open(f'{OUT}/points.bin', 'wb') as fh:
    fh.write(struct.pack('<I', len(pts_out)))
    for k, x, y, a, w, ni in pts_out:
        fh.write(struct.pack('<BhhBBxH', k, x, y, a, w, ni))
print('points', collections.Counter(PK[p[0]] for p in pts_out))

# ------------------------------------------------------------------ trees (municipal survey + OSM + generated street trees)
SPECIES = ['broad', 'palm_fan', 'palm_date', 'olive', 'cypress', 'eucalyptus', 'ficus', 'jacaranda', 'acacia', 'pine', 'poinciana']
def sp_class(name):
    n = (name or '').lower()
    if 'washingtonia' in n or 'livistona' in n: return 1
    if 'phoenix' in n or 'syagrus' in n or 'archontophoenix' in n or 'palm' in n: return 2
    if 'olea' in n: return 3
    if 'cupressus' in n or 'thuja' in n: return 4
    if 'eucalyptus' in n: return 5
    if 'ficus' in n: return 6
    if 'jacaranda' in n: return 7
    if 'acacia' in n or 'tamarix' in n: return 8
    if 'pinus' in n: return 9
    if 'delonix' in n or 'erythrina' in n or 'bauhinia' in n or 'tabebuia' in n: return 10
    return 0
trees = []
tree_grid = Grid(10)
tree_species = collections.Counter()
for d in ('l628b', 'l628'):
    fs = sorted(glob.glob(f'{SRC}/{d}/*.json'))
    if not fs:
        continue
    for f in fs:
        for ft in json.load(open(f))['features']:
            g = ft.get('geometry') or {}
            try:
                lon, lat = float(g['x']), float(g['y'])
            except (KeyError, TypeError, ValueError):
                continue
            if not (34.6 < lon < 35.0 and 31.9 < lat < 32.3):
                continue
            x, y = xy(lon, lat)
            c = sp_class(ft['attributes'].get('scientific_name'))
            tree_species[(ft['attributes'].get('tree_name') or '').strip()] += 1
            trees.append((x, y, c, 1))
            tree_grid.add_pt(x, y, 1)
    break
n_survey = len(trees)
for p in osm['points']:
    if p['k'] == 'tree':
        x, y = xy(p['lon'], p['lat'])
        if not any(math.dist((x, y), (t[0], t[1])) < 3 for t in []):
            trees.append((x, y, sp_class(p.get('genus', '') + ' ' + p.get('species', '')), 2))
            tree_grid.add_pt(x, y, 1)
n_osm_trees = len(trees) - n_survey
# generated: along streets where nothing is mapped within 12 m, and in parks
bgrid = Grid(30)
for i, b in enumerate(buildings):
    bgrid.add_poly(b['poly'], i)
def blocked(x, y):
    if not inbox(x, y):
        return True
    for i in bgrid.at(x, y):
        if inpoly(x, y, buildings[i]['poly']):
            return True
    return False
def has_tree_near(x, y, r):
    gx, gy = int(x // 10), int(y // 10)
    k = int(math.ceil(r / 10))
    return any(tree_grid.g.get((i, j)) for i in range(gx - k, gx + k + 1) for j in range(gy - k, gy + k + 1)
               if math.hypot((i + 0.5) * 10 - x, (j + 0.5) * 10 - y) < r + 7)
gen = 0
for r in roads_out:
    hw = r['hw']
    if hw not in ('residential', 'tertiary', 'secondary', 'primary', 'living_street', 'unclassified', 'pedestrian'):
        continue
    boulevard = (street_names[r['name'] - 1] if r['name'] else '').startswith('שד')
    spacing = 8 if boulevard else 10
    off = r['w'] / 2 + 1.8
    pts = r['pts']
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 4:
            continue
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L
        s = spacing / 2
        while s < L:
            for side in (-1, 1):
                if rnd.random() < (0.85 if boulevard else 0.55):
                    x, y = x0 + (x1 - x0) * s / L + nx * off * side, y0 + (y1 - y0) * s / L + ny * off * side
                    if not has_tree_near(x, y, 6) and not blocked(x, y):
                        c = rnd.choices([0, 6, 7, 1, 2, 10, 3], [40, 22, 8, 10, 6, 6, 8])[0]
                        trees.append((x, y, c, 0)); tree_grid.add_pt(x, y, 1); gen += 1
            s += spacing
for a in areas:
    if a['k'] not in ('park', 'garden', 'garden_tlv', 'village_green', 'wood', 'forest', 'recreation_ground', 'cemetery'):
        continue
    flat = a['r'][0]
    ring = [(flat[i], flat[i + 1]) for i in range(0, len(flat), 2)]
    A = abs(area(ring))
    if A < 60:
        continue
    dens = 1 / 90 if a['k'] in ('wood', 'forest') else 1 / 160
    n = int(A * dens)
    xs, ys = [c[0] for c in ring], [c[1] for c in ring]
    tries = 0
    while n > 0 and tries < n * 6 + 20:
        tries += 1
        x, y = rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys))
        if inpoly(x, y, ring) and not has_tree_near(x, y, 4) and not blocked(x, y):
            c = rnd.choices([0, 6, 9, 1, 3, 5, 7, 10], [35, 18, 8, 10, 10, 6, 7, 6])[0]
            trees.append((x, y, c, 0)); tree_grid.add_pt(x, y, 1); gen += 1; n -= 1
# drop every tree that would stand on a drawn road (asphalt or bike path), whatever its source
seg_grid = Grid(30)
for r in roads_out:
    if (r['flags'] & 4) or r['hw'] not in DRIVE | {'cycleway', 'busway'}:
        continue
    for (ax, ay), (bx, by) in zip(r['pts'], r['pts'][1:]):
        for gx in range(int(min(ax, bx) // 30), int(max(ax, bx) // 30) + 1):
            for gy in range(int(min(ay, by) // 30), int(max(ay, by) // 30) + 1):
                seg_grid.g[(gx, gy)].append((ax, ay, bx, by, r['w']))
def on_road(x, y):
    for ax, ay, bx, by, w in seg_grid.at(x, y):
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy or 1e-9
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
        if math.hypot(x - ax - dx * t, y - ay - dy * t) < w / 2 + 0.8:
            return True
    return False
before = len(trees)
dropped = collections.Counter(t[3] for t in trees if on_road(t[0], t[1]))
trees = [t for t in trees if not on_road(t[0], t[1])]
print('trees removed from roads', before - len(trees), dict(dropped))
gen -= dropped.get(0, 0); n_survey -= dropped.get(1, 0); n_osm_trees -= dropped.get(2, 0)
with open(f'{OUT}/trees.bin', 'wb') as fh:
    fh.write(struct.pack('<I', len(trees)))
    for x, y, c, s in trees:
        fh.write(struct.pack('<hhBB', q(x), q(y), c, s))
print('trees survey', n_survey, 'osm', n_osm_trees, 'generated', gen)

# ------------------------------------------------------------------ meta
def P(lon, lat):
    x, y = xy(lon, lat)
    return [round(x), round(y)]
# English street names (municipal streets layer 940) and neighbourhood labels (OSM place nodes)
st_en = {}
for f in sorted(glob.glob(f'{SRC}/l940/*.json')):
    for ft in json.load(open(f))['features']:
        a = ft['attributes']
        if a.get('t_rechov') and a.get('shem_angli'):
            st_en.setdefault(a['t_rechov'].strip(), ' '.join(w.capitalize() for w in a['shem_angli'].strip().lower().split()))
streets_en = [st_en.get(n) or osm_en.get(n, '') for n in street_names]
hoods = []
for p in osm['points']:
    if p['k'].startswith('place_'):
        x, y = xy(p['lon'], p['lat'])
        if inbox(x, y):
            hoods.append([round(x), round(y), p.get('name:he') or p.get('name') or '', p.get('name:en') or '', p['k'][6:]])
print('streets with English', sum(1 for e in streets_en if e), 'of', len(streets_en), 'neighbourhoods', len(hoods))
meta = dict(origin=[LON0, LAT0], k=[KX, KY], q=Q, half=[HALF_X, HALF_Y], names=names, streets=street_names, poiNames=poi_names, addresses=addresses, addrStreets=addr_streets, addrPts=addr_out, stops=stops, signs=signs, streetsEn=streets_en, streetEnByHe=st_en, hoods=hoods,
            pointKinds=PK, roadClasses=RCLS, species=SPECIES, rails=rails,
            counts=dict(buildings=len(buildings), municipal=n_mun, context=n_ctx,
                        measured=sum(1 for b in buildings if not b['flags'] & 16), measuredMunicipal=sum(1 for b in buildings[:n_mun] if not b['flags'] & 16),
                        withYear=sum(1 for b in buildings if b['year']), pilotis=sum(1 for b in buildings if b['flags'] & 1),
                        roads=len(roads_out), treesSurvey=n_survey, treesOsm=n_osm_trees, treesGenerated=gen,
                        busStops=len(stops), crossings=sum(1 for p in pts_out if PK[p[0]] == 'crossing')),
            places=[dict(n='Rothschild', p=P(34.7745, 32.0650)), dict(n='Azrieli', p=P(34.7915, 32.0745)), dict(n='Old Jaffa', p=P(34.7525, 32.0540)),
                    dict(n='Florentin', p=P(34.7690, 32.0565)), dict(n='Dizengoff Sq.', p=P(34.7740, 32.0778)), dict(n='Old Port', p=P(34.7740, 32.0975)),
                    dict(n='Yarkon Park', p=P(34.8050, 32.0985)), dict(n='Ramat Aviv', p=P(34.8020, 32.1130)), dict(n='Savidor station', p=P(34.7980, 32.0838))])
json.dump(meta, open(f'{OUT}/meta.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(areas, open(f'{OUT}/areas.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('top tree species', tree_species.most_common(8))
for fn in sorted(os.listdir(OUT)):
    print(fn, os.path.getsize(f'{OUT}/{fn}'))
