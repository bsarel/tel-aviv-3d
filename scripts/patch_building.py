#!/usr/bin/env python3
"""Corrects single building records in buildings.b64.txt (height, floors, and the corners when their number is unchanged).

Usage: patch_building.py buildings.b64.txt   (edits the file in place; running it again changes nothing)
"""
import base64, struct, sys
Q = 4
# record index -> new values, with the source of each
PATCH = {
    # Landmark TLV tower A: 161.7 m and 42 floors (skyscrapercenter.com/building/landmark-tlv-tower-a/38933); outline from OpenStreetMap way 501035895
    38488: dict(h=161.7, floors=42, pts=[(-770.5, -1776.0), (-772.0, -1863.25), (-807.25, -1862.5), (-806.0, -1775.5)]),
    # Landmark TLV tower B: "two towers rising to 160 m" (nadlancenter.co.il/article/12403); 42 floors in the municipal record
    42494: dict(h=160.0, floors=42),
    # BSR Sarona: 38 floors (project-tlv.info/places/sarona/rashut); 140 m is the municipal surface height (layer 513, dsm_mean)
    40366: dict(h=140.0, floors=38), 40011: dict(h=140.0, floors=38), 41678: dict(h=140.0, floors=38),
    # Azrieli Center: circular tower 187 m and 49 floors, triangular 169 m and 46 floors, square 154 m and 42 floors (Wikipedia, skyscrapercenter.com)
    12744: dict(h=187.0, floors=49), 12742: dict(h=169.0, floors=46), 12409: dict(h=154.0, floors=42),
    # Azrieli Sarona 238.5 m, 61 floors (project-tlv.info/places/sarona/azrieli)
    37836: dict(h=238.5, floors=61),
    # Sarona residential towers: 31 floors, 110 m (OpenStreetMap ways 370307520-22)
    37484: dict(h=110.0, floors=31), 37485: dict(h=110.0, floors=31), 38411: dict(h=110.0, floors=31),
    # HaArba'a Towers: 160.45 m and 41 levels (south), 150.5 m and 38 levels (north), outlines (OpenStreetMap ways 400781725, 400781728)
    35449: dict(h=160.4, floors=41, pts=[(-653.0, -1977.0), (-639.25, -1977.0), (-625.25, -1977.0), (-611.5, -1977.0), (-611.5, -1968.0), (-611.5, -1959.0), (-611.5, -1950.0), (-625.25, -1950.0), (-639.25, -1950.0), (-653.0, -1950.0), (-653.0, -1959.0), (-653.0, -1968.0)]),
    44567: dict(h=150.5, floors=38, pts=[(-682.0, -1940.5), (-667.75, -1940.5), (-653.25, -1940.5), (-639.0, -1940.5), (-639.0, -1931.5), (-639.0, -1922.5), (-639.0, -1913.5), (-653.25, -1913.5), (-667.75, -1913.5), (-682.0, -1913.5), (-682.0, -1922.5), (-682.0, -1931.5)]),
    # HaTichon tower 89 m, 23 levels (OpenStreetMap way 505946513); its podium is three storeys high in the photographs of January 2022
    4869: dict(h=89.0, floors=23), 5095: dict(h=13.5, floors=3),
    # south side of HaArba'a Street: four and five storeys (OpenStreetMap ways 149521637, 149521659, 149521663, 149521648; photographs of November 2024)
    35126: dict(h=13.8, floors=4), 44515: dict(h=13.8, floors=4), 37919: dict(h=13.8, floors=4), 44516: dict(h=13.8, floors=4), 36837: dict(h=13.8, floors=4), 37987: dict(h=16.8, floors=5),
}
f = sys.argv[1]; b = bytearray(base64.b64decode(open(f).read())); n, _ = struct.unpack_from('<II', b, 0); off = 0
for i in range(n):
    h, y, k, fl, s, g, nm = struct.unpack_from('<HHHBBHH', b, 8 + i * 12); p = PATCH.get(i)
    if p:
        struct.pack_into('<HHHBBHH', b, 8 + i * 12, round(p['h'] * 10), y, k, p['floors'], s, g, nm); print(i, h / 10, '->', p['h'], fl, '->', p['floors'])
        if 'pts' in p:
            assert len(p['pts']) == k
            for j, (x, yy) in enumerate(p['pts']): struct.pack_into('<hh', b, 8 + 12 * n + (off + j) * 4, round(x * Q), round(yy * Q))
    off += k
open(f, 'w').write(base64.b64encode(bytes(b)).decode())
