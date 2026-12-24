import re
s=open('base_grounds/app.js').read()
def r(a,b,n=1):
    global s; assert s.count(a)==n,(s.count(a),a[:80]); s=s.replace(a,b)
r("import { createStreets3d } from './streets3d.js?v=1';","import { createStreets3d } from './streets3d.js?v=1';\nimport { prepareGrounds, createGrounds } from './grounds.js?v=1';")
r("zebra: 'zebra.json', places: 'places.json' }","zebra: 'zebra.json', places: 'places.json', grounds: 'grounds.json', groundTrees: 'groundtrees.bin' }")
r("const M = D.meta, QU = 1 / M.q;","prepareGrounds(D); // courts, ponds, lots, dropped records, trees seen from the air: put right before anything reads them\nconst M = D.meta, QU = 1 / M.q;")
r("const planting = createPlanting({","const grounds = createGrounds({ world, Lit, grain, stone: LAYER.concrete, surface, flatLayer, lowq: LOWQ, J: D.grounds, planting: D.planting, tiles: D.gnd, areas: D.areas, paths: R.list.filter((r) => !DRIVE.has(rcls(r)) && r.pts), roadGap, railGap, inFootprint, treeNear, water: (x, y) => groundKind(x, y) === 'water',\n  deck: (x, y) => { let h = 0; for (const b of fgrid.get(Math.floor(x / BCELL) * 100003 + Math.floor(y / BCELL)) || []) { let c = false; for (let i = 0, j = b.pts.length - 1; i < b.pts.length; j = i++) { const [a, e] = b.pts[i], [f, g] = b.pts[j]; if ((e > y) !== (g > y) && x < (f - a) * (y - e) / (g - e) + a) c = !c; } if (c) h = Math.max(h, b.h); } return h; },\n  furn: (x, y, r, k) => { const c = furniture.cell; for (let i = Math.floor((x - r) / c); i <= Math.floor((x + r) / c); i++) for (let j = Math.floor((y - r) / c); j <= Math.floor((y + r) / c); j++) for (const it of furniture.build(i, j).it) if (it[0] === k && Math.hypot(it[1] - x, it[2] - y) < r) return true; return false; } }); // sports grounds, cemeteries, stations, depots, yards, power lines\nconst planting = createPlanting({")
r("waters.tick(now / 1000);","waters.tick(now / 1000); if (frame % 6 === 0) { const f = cockpitOn ? camera.position : controls.target; grounds.tick(f.x, -f.z, camDist, !PH.on); grounds.night(nightF); }")
r("blocked: (x, y, t) => inFootprint(x, y) || kirya.solid(x, y)","blocked: (x, y, t) => inFootprint(x, y) || grounds.solid(x, y) || kirya.solid(x, y)")
m=re.search(r"window\.__city = \{",s); assert m; s=s[:m.end()]+" grounds,"+s[m.end():]
for a,b in (('near.js?v=8','near.js?v=9'),('trees.js?v=1','trees.js?v=2'),('furniture.js?v=5','furniture.js?v=6')): r(a,b)
open('wt/grounds/app.js','w').write(s)
