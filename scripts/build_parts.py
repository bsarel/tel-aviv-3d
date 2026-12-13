"""Build parts.json (OSM 3D building parts) and roofs.json (buildings with a pitched roof) for Tel Aviv.

Usage: build_parts.py <osm_tlv.json> <out dir>
Each part: [y0, y1, r, g, b, glass, roof, x0, y0, x1, y1, ...] in local metres (same origin as build_city.py).
r,g,b are 0 when the part has no building:colour. roof: 0 flat, 1 pyramidal, 2 dome/round.
"""
import json, math, sys, os

SRC, OUT = sys.argv[1], sys.argv[2]
LON0, LAT0 = 34.7935, 32.0875
KX, KY = math.cos(math.radians(LAT0)) * 111320.0, 110950.0
S, W, N, E = 32.022, 34.728, 32.152, 34.860
CSS = dict(white='ffffff', floralwhite='fffaf0', steelblue='4682b4', oldlace='fdf5e6', brown='a52a2a', peachpuff='ffdab9', linen='faf0e6',
           whitesmoke='f5f5f5', wheat='f5deb3', snow='fffafa', lightgrey='d3d3d3', lightgray='d3d3d3', ivory='fffff0', black='000000', beige='f5f5dc',
           tan='d2b48c', grey='808080', gray='808080', salmon='fa8072', gainsboro='dcdcdc', teal='008080', mediumseagreen='3cb371',
           lemonchiffon='fffacd', darkkhaki='bdb76b', seashell='fff5ee', dodgerblue='1e90ff', skyblue='87ceeb', antiquewhite='faebd7',
           ghostwhite='f8f8ff', saddlebrown='8b4513', darkgrey='a9a9a9', darkgray='a9a9a9', powderblue='b0e0e6', bronze='8c6a3f',
           silver='c0c0c0', lightblue='add8e6', red='c0392b', blue='2f5fa8', green='3d7a4a', yellow='e6c94a', orange='e08a3c', maroon='800000',
           navy='1f2f5f', khaki='f0e68c', sienna='a0522d', darkgreen='2d5a3a', lightyellow='ffffe0', cornsilk='fff8dc', bisque='ffe4c4')


def num(s):
    try:
        return float(str(s).split()[0].replace('m', '').replace(',', '.'))
    except Exception:
        return None


def colour(c):
    if not c:
        return (0, 0, 0)
    c = c.strip().lower()
    h = CSS.get(c) or (c[1:] if c.startswith('#') else None)
    if h and len(h) == 3:
        h = ''.join(ch * 2 for ch in h)
    try:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return (max(1, r), max(1, g), max(1, b))
    except Exception:
        return (0, 0, 0)


out, skipped = [], 0
for b in json.load(open(SRC))['osm_buildings']:
    t = b['tags']
    if 'building:part' not in t or t.get('building:part') == 'no':
        continue
    c = b['c']
    if c[0] == c[-1]:
        c = c[:-1]
    if len(c) < 3 or not (W <= c[0][0] <= E and S <= c[0][1] <= N):
        continue
    ml = num(t.get('building:min_level')) or 0
    y0 = num(t.get('min_height'))
    if y0 is None:
        y0 = ml * 3.2
    y1 = num(t.get('height'))
    if y1 is None:
        lv = num(t.get('building:levels'))
        if lv is None:
            skipped += 1
            continue
        y1 = (ml + lv) * 3.2 + (1.5 if y0 == 0 else 0)
    if y1 - y0 < 0.5:
        skipped += 1
        continue
    r, g, bl = colour(t.get('building:colour'))
    glass = 1 if t.get('building:material') == 'glass' else 0
    rs = t.get('roof:shape')
    roof = 1 if rs == 'pyramidal' else 2 if rs in ('dome', 'round', 'onion') else 0
    flat = []
    for lon, lat in c:
        flat += [round((lon - LON0) * KX, 1), round((lat - LAT0) * KY, 1)]
    out.append([round(y0, 1), round(y1, 1), r, g, bl, glass, roof] + flat)
json.dump(out, open(os.path.join(OUT, 'parts.json'), 'w'), separators=(',', ':'))
# pitched roofs: centre points of buildings tagged with a sloped roof shape (the page puts a tiled roof on the surveyed building there)
roofs = []
for b in json.load(open(SRC))['osm_buildings']:
    t = b['tags']
    if t.get('roof:shape') not in ('hipped', 'gabled', 'pyramidal', 'half-hipped', 'gabled_row') or 'building:part' in t and 'building' not in t:
        continue
    c = b['c']
    lon, lat = sum(p[0] for p in c) / len(c), sum(p[1] for p in c) / len(c)
    if W <= lon <= E and S <= lat <= N:
        roofs.append([round((lon - LON0) * KX, 1), round((lat - LAT0) * KY, 1), 1 if t.get('roof:shape') == 'pyramidal' else 0])
json.dump(roofs, open(os.path.join(OUT, 'roofs.json'), 'w'), separators=(',', ':'))
print('pitched roofs', len(roofs))
print('parts', len(out), 'skipped (no height)', skipped, 'coloured', sum(1 for p in out if p[2]), 'glass', sum(1 for p in out if p[5]),
      'size', os.path.getsize(os.path.join(OUT, 'parts.json')))
