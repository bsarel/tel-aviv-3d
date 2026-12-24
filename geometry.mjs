import { homeRoofs } from './roof-layout.mjs?v=1';
// Geometry kernels shared by module workers and the no-worker fallback.
// No DOM, renderer or scene objects cross the worker boundary.
export const signedArea = (p) => { let s = 0; for (let i = 0; i < p.length; i++) { const a = p[i], c = p[(i + 1) % p.length]; s += a[0] * c[1] - c[0] * a[1]; } return s / 2; };
export const frontAttr = (b, e, w) => { const o = b.fr && b.fr[e]; return o === undefined || !b.fr ? w : [o & 255, (o >> 8) & 255, o >> 16, w[3] + 8]; }; // the wall's place in the texture instead of its door cells
export function wallDoors(b, i, curved, up) { const r = [0, 0, 0, curved ? 2 : 0]; let n = 0; if (b.doors) for (const d of b.doors) if ((up ? d.e0 : d.e) === i) { if (n < 3) r[n++] = (up ? d.c0 : d.c) + 1; r[3] = curved ? 2 : 1; } if (b.listed && b.listed.plain && b.listed.plain.includes(i)) r[3] = b.listed.noshop ? 4 : 3; return r; }
export function curvedEdges(P) { // edges that approximate a round corner: at least three short ones in a row, turning the same way a little each time
  const n = P.length, L = [], A = []; for (let i = 0; i < n; i++) { const a = P[i], c = P[(i + 1) % n]; L.push(Math.hypot(c[0] - a[0], c[1] - a[1])); A.push(Math.atan2(c[1] - a[1], c[0] - a[0])); }
  const turn = (i) => { let d = A[(i + 1) % n] - A[i]; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return d; }, out = new Set();
  for (let i = 0; i < n; i++) { const j = (i + 1) % n, k = (i + 2) % n; if (L[i] > 3.4 || L[j] > 3.4 || L[k] > 3.4 || L[j] < 0.25) continue; const t1 = turn(i), t2 = turn(j); if (t1 > 0.06 && t2 > 0.06 && t1 < 0.75 && t2 < 0.75) { out.add(i); out.add(j); out.add(k); } }
  return out; }

export function buildTile(buildings, THREE) {
  let nv = 0, ni = 0;
  const all = [], metadata = [], spots = [];
  for (const { volumes: vols } of buildings) {
    const vs = vols.map((vol) => { let f; try { f = THREE.ShapeUtils.triangulateShape(vol.pts.map((q) => new THREE.Vector2(q[0], q[1])), []); } catch { f = []; } nv += vol.pts.length * (vol.open ? 6 : 5); ni += vol.pts.length * 6 + f.length * (vol.open ? 6 : 3); return { vol, f }; });
    all.push(vs);
  }
  const pos = new Float32Array(nv * 3), wall = new Float32Array(nv * 3), info = new Uint8Array(nv * 4), tint = new Uint8Array(nv * 4), nrm = new Int8Array(nv * 4), door = new Uint8Array(nv * 4), year = new Float32Array(nv), idx = nv > 65535 ? new Uint32Array(ni) : new Uint16Array(ni);
  const starts = new Int32Array(buildings.length + 1);
  let v = 0, ii = 0;
  buildings.forEach((b, bi) => {
    starts[bi] = v;
    const { seed, multi, roof } = b, rk = roof[3];
    let roofY, curved;
    for (const { vol, f } of b.hidden ? [] : all[bi]) {
      const p = vol.pts, n = p.length, ccw = signedArea(p) < 0 ? -1 : 1, y0 = vol.y0, h = vol.y1, tn = vol.tint || [0, 0, 0], tv = vol.variant || 0, pt = vol.p1 || p;
      const fl = multi ? Math.max(1, Math.min(255, Math.round(h / 3.6))) : b.floors;
      const setInfo = (k) => { info[k * 4] = b.style; info[k * 4 + 1] = seed; info[k * 4 + 2] = fl; info[k * 4 + 3] = (b.flags & (b.fr || b.arc ? 62 : 63) & 127) | (b.nohome ? 128 : 0); year[k] = b.year + (b.wear === 1 ? .5 : b.wear === 2 ? .75 : 0); tint[k * 4] = tn[0]; tint[k * 4 + 1] = tn[1]; tint[k * 4 + 2] = tn[2]; tint[k * 4 + 3] = tv; };
      let per = 0; if (vol.wrap) for (let i = 0; i < n; i++) { const a = p[i], c = p[(i + 1) % n]; per += Math.hypot(c[0] - a[0], c[1] - a[1]); }
      let run = 0; const ring = b.arc && p === b.arc.ring, wd = (p === b.pts || ring) && !vol.wrap && (b.style <= 7), cv = wd && b.style === 2 ? (curved = curvedEdges(p)) : null;
      for (let i = 0; i < n; i++) {
        const a = p[i], c = p[(i + 1) % n], len = Math.hypot(c[0] - a[0], c[1] - a[1]), dw = b.volumes[b.front] === vol ? frontAttr(b, i, [0, 0, 0, 0]) : wd ? ring || !b.arc ? frontAttr(b, i, wallDoors(b, i, cv && cv.has(i))) : wallDoors(b, i, cv && cv.has(i), true) : null;
        const u0 = vol.wrap ? run : 0, L = vol.wrap ? per : len; run += len;
        const hw = b.br && p === b.pts && b.br.has(i) ? y0 : h, corners = [[a, y0, u0], [c, y0, u0 + len], [pt[(i + 1) % n], hw, u0 + len], [pt[i], hw, u0]], v0 = v; // the seam to a courtyard is no wall
        for (const [q, y, u] of corners) { pos.set([q[0], y, -q[1]], v * 3); wall.set([u, L, vol.H || h], v * 3); if (len) nrm.set([(c[1] - a[1]) / len * 127 * ccw, 0, (c[0] - a[0]) / len * 127 * ccw, 127 * ccw], v * 4); if (dw) door.set(dw, v * 4); setInfo(v); v++; }
        if (vol.skE) for (let k = v0; k < v; k++) { tint[k * 4] = vol.skE[i] & 255; tint[k * 4 + 1] = vol.skE[i] >> 8; }
        const o = v - 4; idx.set([o, o + 1, o + 2, o, o + 2, o + 3], ii); ii += 6;
      }
      const r0 = v, ry = !multi && !vol.crown && b.style >= 0 && b.style <= 7 && h > 5 ? h - 0.75 : vol.ry ?? h; // the roof lies behind a parapet
      if (!vol.crown) roofY = ry;
      for (let i = 0; i < n; i++) { pos.set([pt[i][0], ry, -pt[i][1]], v * 3); wall.set([0, -1, h], v * 3); nrm.set([0, 127, 0, 127], v * 4); setInfo(v); if (rk !== 255) { tint[v * 4] = Math.max(1, roof[0]); tint[v * 4 + 1] = roof[1]; tint[v * 4 + 2] = roof[2]; info[v * 4 + 3] |= rk === 1 ? 64 : 0; } else { tint[v * 4] = tint[v * 4 + 1] = tint[v * 4 + 2] = 0; } v++; } // the roof's own colour, measured from the aerial photograph
      for (const tr of f) { idx.set([r0 + tr[0], r0 + tr[1], r0 + tr[2]], ii); ii += 3; }
      if (vol.open) { const s0 = v; for (let i = 0; i < n; i++) { pos.set([p[i][0], y0, -p[i][1]], v * 3); wall.set([0, -2, h], v * 3); nrm.set([0, -127, 0, 127], v * 4); setInfo(v); tint[v * 4] = tn[0]; tint[v * 4 + 1] = tn[1]; tint[v * 4 + 2] = tn[2]; tint[v * 4 + 3] = tv; v++; } for (const tr of f) { idx.set([s0 + tr[0], s0 + tr[2], s0 + tr[1]], ii); ii += 3; } } // the ceiling over the pillars
    }
    if (b.residential) spots.push({ b, h: roofY ?? b.h, A: b.area });
    metadata.push({ roofY, curved });
  });
  starts[buildings.length] = v;
  const { heaters, rooms } = homeRoofs(spots);
  buildings.forEach((b, i) => {
    if (b.residential) Object.assign(metadata[i], { box: b.box, hot: b.hot });
  });
  return { pos, wall, info, nrm, door, tint, year, idx, starts, metadata, heaters, rooms };
}

// A survey building can occupy several cells. Pack the actual collision grid
// once without cloning the buildings and their associated scene references.
export function packFootprints(grid, cell) {
  const offsets = new Map(), cells = new Map();
  let size = 0;
  for (const [key, list] of grid) {
    cells.set(key, list.map(b => {
      if (!offsets.has(b)) {
        offsets.set(b, size);
        size += 5 + 2 * b.pts.length;
      }
      return offsets.get(b);
    }));
  }
  const data = new Float64Array(size);
  for (const [b, offset] of offsets) {
    data.set(b.bb, offset);
    data[offset + 4] = b.pts.length;
    let i = offset + 5;
    for (const p of b.pts) {
      data[i++] = p[0];
      data[i++] = p[1];
    }
  }
  return { cell, cells, data };
}

function inside({ cell, cells, data }, x, y) {
  const offsets = cells.get(Math.floor(x / cell) * 100003 + Math.floor(y / cell));
  if (!offsets) return false;
  for (const offset of offsets) {
    if (x < data[offset] || x > data[offset+2] || y < data[offset+1] || y > data[offset+3]) continue;
    const start = offset + 5, end = start + 2 * data[offset+4];
    let hit = false;
    for (let i = start, j = end - 2; i < end; j = i, i += 2) {
      const xi = data[i], yi = data[i+1], xj = data[j], yj = data[j+1];
      if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) hit = !hit;
    }
    if (hit) return true;
  }
  return false;
}

const directions = Array.from({ length: 8 }, (_, a) => [Math.cos(a * .785), Math.sin(a * .785)]);
function fit(grid, x, y, radius) {
  scale: for (const k of [1, .8, .62, .46, .33]) {
    const r = radius * k;
    for (const [dx, dy] of directions) {
      for (const f of [1, .95, .85, .75, .6, .45, .3]) {
        if (inside(grid, x + dx * r * f, y + dy * r * f)) continue scale;
      }
    }
    return k;
  }
  return 0;
}

export async function fitCrowns({ grid, trees }, yieldBatch) {
  const scales = new Float64Array(trees.length / 3);
  for (let i = 0; i < scales.length; ++i) {
    if (yieldBatch && i % 1000 === 0) await yieldBatch();
    scales[i] = fit(grid, trees[3*i], trees[3*i+1], trees[3*i+2]);
  }
  return { scales };
}
