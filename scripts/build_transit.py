"""Build transit.json for Tel Aviv from the MOT GTFS feed.

Usage: build_transit.py <gtfs dir> <out dir>
Open Bus `line_ref` equals GTFS `route_id`, so the page can join live vehicles to these routes.
"""
import csv, json, math, sys, os, collections

SRC, OUT = sys.argv[1], sys.argv[2]
LON0, LAT0 = 34.7935, 32.0875
KX, KY = math.cos(math.radians(LAT0)) * 111320.0, 110950.0
S, W, N, E = 32.022, 34.728, 32.152, 34.860          # city box (same as the live bus query)
MS, MW, MN, ME = S - 0.012, W - 0.014, N + 0.012, E + 0.014  # margin kept on shapes


def xy(lon, lat):
    return ((lon - LON0) * KX, (lat - LAT0) * KY)


def rows(name):
    with open(os.path.join(SRC, name), encoding='utf-8-sig', newline='') as fh:
        yield from csv.DictReader(fh)


# translations: Hebrew text -> English
en = {}
for r in rows('translations.txt'):
    if r['lang'].upper() == 'EN':
        en[r['trans_id'].strip()] = r['translation'].strip()

agencies = {r['agency_id']: {'he': r['agency_name'], 'en': en.get(r['agency_name'], '')} for r in rows('agency.txt')}

stops, in_box = {}, set()
for r in rows('stops.txt'):
    if r.get('location_type') not in ('', '0', None):
        continue
    lat, lon = float(r['stop_lat']), float(r['stop_lon'])
    stops[r['stop_id']] = (lon, lat, r['stop_code'], r['stop_name'].strip())
    if S <= lat <= N and W <= lon <= E:
        in_box.add(r['stop_id'])
print('stops', len(stops), 'in box', len(in_box))

routes = {r['route_id']: r for r in rows('routes.txt')}
# one representative trip per route (the one whose shape is most used)
shape_use = collections.Counter()
route_trips = collections.defaultdict(list)
for r in rows('trips.txt'):
    route_trips[r['route_id']].append((r['trip_id'], r['shape_id'], r['trip_headsign'], r['direction_id']))
    shape_use[(r['route_id'], r['shape_id'])] += 1
rep = {}
for rid, trips in route_trips.items():
    best = max(trips, key=lambda t: (shape_use[(rid, t[1])], bool(t[1])))
    rep[best[0]] = (rid, best[1], best[2], best[3])
print('routes with trips', len(rep))

seq = collections.defaultdict(list)  # trip -> [(seq, stop_id, dist, arr)]
for r in rows('stop_times.txt'):
    t = r['trip_id']
    if t in rep:
        seq[t].append((int(r['stop_sequence']), r['stop_id'], float(r['shape_dist_traveled'] or 0), r['arrival_time']))
keep = {}
for t, lst in seq.items():
    if any(s in in_box for _, s, _, _ in lst):
        lst.sort()
        keep[t] = lst
print('routes through Tel Aviv', len(keep))

need_shapes = {rep[t][1] for t in keep if rep[t][1]}
shape_pts = collections.defaultdict(list)
for r in rows('shapes.txt'):
    if r['shape_id'] in need_shapes:
        shape_pts[r['shape_id']].append((int(r['shape_pt_sequence']), float(r['shape_pt_lon']), float(r['shape_pt_lat'])))


def simplify(pts, tol=1.5):
    if len(pts) < 3:
        return pts
    keep_i = [False] * len(pts); keep_i[0] = keep_i[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = pts[a]; bx, by = pts[b]; dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy) or 1e-9
        best, bi = -1, -1
        for i in range(a + 1, b):
            d = abs((pts[i][0] - ax) * dy - (pts[i][1] - ay) * dx) / L
            if d > best:
                best, bi = d, i
        if best > tol:
            keep_i[bi] = True; stack += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep_i) if k]


def project(px, py, pts, cum):
    best = (1e18, 0.0)
    for i in range(len(pts) - 1):
        (ax, ay), (bx, by) = pts[i], pts[i + 1]; dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy or 1e-9
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
        d = (px - ax - dx * t) ** 2 + (py - ay - dy * t) ** 2
        if d < best[0]:
            best = (d, cum[i] + math.sqrt(L2) * t)
    return best[1], math.sqrt(best[0])


shapes_out, shape_index = [], {}
stop_index, stops_out = {}, []
routes_out = {}
drop = collections.Counter()
for t, lst in keep.items():
    rid, sid, headsign, direction = rep[t]
    r = routes[rid]
    raw = sorted(shape_pts.get(sid, []))
    inside = [i for i, (_, lon, lat) in enumerate(raw) if MS <= lat <= MN and MW <= lon <= ME]
    if len(raw) >= 2 and inside:
        lo, hi = max(0, inside[0] - 1), min(len(raw) - 1, inside[-1] + 1)
        pts = simplify([xy(lon, lat) for _, lon, lat in raw[lo:hi + 1]])
        key = (sid, lo, hi)
        if key not in shape_index:
            shape_index[key] = len(shapes_out)
            shapes_out.append([v for p in pts for v in (round(p[0], 1), round(p[1], 1))])
        shp = shape_index[key]
    else:  # no shape in the feed: the stop sequence stands in for distances; the page routes these on the road graph
        drop['no shape (kept, road routing)'] += 1
        pts = [xy(stops[s][0], stops[s][1]) for _, s, _, _ in lst if s in in_box and s in stops]
        shp = -1
        if len(pts) < 2:
            continue
    cum = [0.0]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        cum.append(cum[-1] + math.hypot(bx - ax, by - ay))
    st_list, sd_list, times = [], [], []
    for _, s, _, arr in lst:
        if s not in in_box or s not in stops:
            continue
        lon, lat, code, name = stops[s]
        x, y = xy(lon, lat)
        d, off = project(x, y, pts, cum)
        if off > 60 and shp >= 0:
            continue
        if s not in stop_index:
            stop_index[s] = len(stops_out)
            stops_out.append([round(x, 1), round(y, 1), int(code) if code.isdigit() else code, name, en.get(name, ''), []])
        si = stop_index[s]
        stops_out[si][5].append(rid)
        st_list.append(si); sd_list.append(round(d)); times.append(arr[:5])
    dest = headsign or r['route_long_name'].split('<->')[-1].rsplit('-', 1)[0]
    routes_out[rid] = dict(s=r['route_short_name'], a=r['agency_id'], t=int(r['route_type'] or 3), d=dest, de=en.get(dest, ''),
                           o=r['route_long_name'].split('<->')[0].split('-')[0], sh=shp, st=st_list, sd=sd_list, dir=direction,
                           mkt=(r.get('route_desc') or '').split('-')[0])

json.dump(dict(agencies=agencies, routes=routes_out, shapes=shapes_out, stops=stops_out), open(os.path.join(OUT, 'transit.json'), 'w'),
          ensure_ascii=False, separators=(',', ':'))
types = collections.Counter(v['t'] for v in routes_out.values())
print('routes out', len(routes_out), 'types', dict(types), 'shapes', len(shapes_out), 'stops', len(stops_out),
      'stops with English', sum(1 for s in stops_out if s[4]), 'size', os.path.getsize(os.path.join(OUT, 'transit.json')))
print('dropped', dict(drop))
print('agencies with English', {k: v for k, v in agencies.items() if v['en']})
