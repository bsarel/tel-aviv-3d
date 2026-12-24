#!/usr/bin/env python3
"""Roof heights from the municipal building record (layer 513), rewritten into buildings.b64.txt.

The record's gova_simplex_2019 is the highest thing over a footprint (trees that lean in, aerials, stair rooms), so it
overstates low buildings by about four metres and some by fifteen. The roof is taken from the mean surface height
(dsm_mean) when it agrees with the recorded storeys, else from the storeys. Towers keep the surveyed top, which agrees
with published heights. Usage: fix_heights.py b513.json buildings_in.b64.txt buildings_out.b64.txt
"""
import base64, collections, json, math, struct, sys
LON0, LAT0, KX, KY, Q = 34.7935, 32.0875, 94314.51572617308, 110950.0, 4
PUBLISHED = {(-156, -1455): 19.0, (-181, -1444): 187.0, (-160, -1512): 169.0, (-726, -1476): 155.2, (-726, -1520): 155.2}  # metres, where the survey caught a mast or an unfinished tower
def area(p): return abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))) / 2
def num(v):
    try: v = float(v); return v if v > 0 else None
    except (TypeError, ValueError): return None
def roof(a, A):
    F, S, X, M, yr = (num(a.get(k)) for k in ('ms_komot', 'gova_simplex_2019', 'dsm_max', 'dsm_mean', 'year'))
    top = S if S and S < 400 else X
    m = M * 1.07 if M and M < 300 else None
    if F and (F > 90 or (F >= 15 and top and top < F * 1.3 and yr and yr < 2015)): F = None  # a 1935 house with 44 storeys is a typing slip
    if M and top and X and M > top: top = X
    if top and top >= 40 and ((M and M > top * .55) or (F and F >= 10 and 2.4 <= top / F <= 7)): return top, F if F and 2.4 <= top / F <= 7 else None, 'survey top'  # high all over: a tower, whatever its storey field says
    if F:
        e = F * 3.2 + 1.0 if F < 12 else F * 3.45 + 3
        big = F <= 2 and A > 400
        lo, hi = F * 2.75, F * 4.1 + (22 if big and A > 800 and (not top or top < 45) else 7 if big else 1.4)  # halls and theatres are one tall storey
        if m and lo <= m <= hi and (yr is None or yr < 2019 or m >= F * 3): return m, F, 'mean'
        if top and top < lo and (yr or 0) < 2019 and F <= 2: return max(2.4, top), F, 'low top'
        return e, F, 'storeys'
    if m and m >= 2.2: return m, None, 'mean'
    if top: return max(2.4, top * .75), None, 'top'
    return None, None, 'none'
def main(rec, src, dst):
    b = bytearray(base64.b64decode(open(src).read())); n, npt = struct.unpack_from('<II', b, 0); base = 8 + 12 * n; off = 0; ours = []
    for i in range(n):
        h, y, k, f, s, fl, nm = struct.unpack_from('<HHHBBHH', b, 8 + i * 12); p = [tuple(v / Q for v in struct.unpack_from('<hh', b, base + (off + j) * 4)) for j in range(k)]; off += k; ours.append((h / 10, y, k, f, s, fl, nm, p))
    grid = collections.defaultdict(list)
    for r in json.load(open(rec)):
        for ring in (r.get('geometry') or {}).get('rings', []):
            p = [((x - LON0) * KX, (la - LAT0) * KY) for x, la in ring[:-1]]
            if len(p) < 3: continue
            xs, ys = [q[0] for q in p], [q[1] for q in p]; c = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2); grid[int(c[0] // 8), int(c[1] // 8)].append((c, area(p), r['attributes']))
    log = collections.Counter(); worst = []; split = {}; new = {}
    for i, (h, y, k, f, s, fl, nm, p) in enumerate(ours):
        if fl & 8 or fl & 32 or s in (8, 9, 10, 11) or len(p) < 3: continue  # OpenStreetMap context, manual entries, sheds, sites, masts, shelters
        xs, ys = [q[0] for q in p], [q[1] for q in p]; c = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2); A = area(p); gx, gy = int(c[0] // 8), int(c[1] // 8)
        cand = [(math.dist(c, g[0]) + abs(g[1] - A) / max(A, 1) * 4, g[2]) for dx in (-1, 0, 1) for dy in (-1, 0, 1) for g in grid.get((gx + dx, gy + dy), [])]
        d, a = min(cand, key=lambda t: t[0], default=(99, None))
        if d > 3: log['no record'] += 1; continue
        H, F, why = roof(a, A)
        for q, v in PUBLISHED.items():
            if math.dist((sum(xs) / len(xs), sum(ys) / len(ys)), q) < 10 and h > 100: H, why, F = v, 'published', None
        if H is None: log['none'] += 1; continue
        F = int(F) if F else max(1, round((H - 1) / (3.2 if H < 60 else 3.6))); log[why] += 1
        if s == 6 and H < 40 and F < 13: s = 2 if y and y < 1949 else 3 if y and y < 1972 else 4 if y and y < 2000 else 5
        elif s != 6 and H >= 48: s = 6
        S, X, M = (num(a.get(k)) for k in ('gova_simplex_2019', 'dsm_max', 'dsm_mean')); top = min(S or 0, X or 0)
        new[i] = (H, c, A)
        if top >= 42 and H < top * .5 and A > 500 and M: # a low footprint that holds a tower: its share follows from the mean height
            split[i] = (max(H, 5.0), S, max(0.0, (M - H) / (S - H)), c, A, xs, ys)
        worst.append((h - H, i, h, round(H, 1), F)); struct.pack_into('<HHHBBHH', b, 8 + i * 12, round(H * 10), y, k, min(255, F), s, fl & ~16, nm)
    open(dst, 'w').write(base64.b64encode(bytes(b)).decode()); worst.sort(); D = [w[0] for w in worst]
    out = {}
    for i, (low, top, share, c, A, xs, ys) in split.items():
        if share * A < 180 or share > .8: continue  # an aerial, a crane or the edge of the neighbour
        if any(j != i and v[0] > top * .55 and min(xs) - 12 < v[1][0] < max(xs) + 12 and min(ys) - 12 < v[1][1] < max(ys) + 12 for j, v in new.items()): continue  # the tower has its own footprint
        out[i] = [round(low, 1), round(top, 1), round(math.sqrt(share), 2)]; h0, y, k, f, s, fl, nm = struct.unpack_from('<HHHBBHH', b, 8 + i * 12); struct.pack_into('<HHHBBHH', b, 8 + i * 12, round(top * 10), y, k, round(top / 3.5), 6, fl, nm)
    json.dump(out, open(dst.replace('buildings.b64.txt', 'towers.json'), 'w'), separators=(',', ':')); open(dst, 'w').write(base64.b64encode(bytes(b)).decode()); print('towers on a low base', len(out), {i: v for i, v in list(out.items())[:12]})
    print(dict(log)); print('change m: median', round(D[len(D) // 2], 1), 'lowered >3 m', sum(v > 3 for v in D), 'lowered >8 m', sum(v > 8 for v in D), 'raised >3 m', sum(v < -3 for v in D)); print('raised most', worst[:6]); print('lowered most', worst[-6:])
main(*sys.argv[1:4])
