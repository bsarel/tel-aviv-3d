// Detail that exists only around the viewer: full tree crowns with trunks and branches, and street-lamp posts.
// Far away the city keeps its light stand-ins; within a short radius of the camera those are swapped for these, so
// the cost follows what is on screen and nothing heavy is built for the whole city up front.
import * as THREE from 'three';
import { mergeGeometries, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';

const fr = (x) => x - Math.floor(x);
const h3 = (x, y, z) => fr(Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453);
function n3(x, y, z) { // value noise
  const ix = Math.floor(x), iy = Math.floor(y), iz = Math.floor(z); let fx = x - ix, fy = y - iy, fz = z - iz;
  fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz);
  const L = (a, b, t) => a + (b - a) * t, c = (i, j, k) => h3(ix + i, iy + j, iz + k);
  return L(L(L(c(0, 0, 0), c(1, 0, 0), fx), L(c(0, 1, 0), c(1, 1, 0), fx), fy), L(L(c(0, 0, 1), c(1, 0, 1), fx), L(c(0, 1, 1), c(1, 1, 1), fx), fy), fz);
}
function paint(g, fn) { // vertex colours from position and normal
  const p = g.attributes.position, n = g.attributes.normal, c = new Float32Array(p.count * 3), col = new THREE.Color();
  for (let i = 0; i < p.count; i++) { fn(col, p.getX(i), p.getY(i), p.getZ(i), n.getX(i), n.getY(i), n.getZ(i)); c[i * 3] = col.r; c[i * 3 + 1] = col.g; c[i * 3 + 2] = col.b; }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3)); return g;
}
function ico(detail) { let g = new THREE.IcosahedronGeometry(1, detail); g.deleteAttribute('uv'); g.deleteAttribute('normal'); return mergeVertices(g, 1e-3); }
// one leafy mass: a sphere pushed in and out by noise, so its outline is never a circle
function lump(r, sy, cx, cy, cz, detail, seed, taper = 0) {
  const g = ico(detail), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const k = 0.78 + 0.34 * n3(x * 1.9 + seed, y * 1.9 + seed * 1.7, z * 1.9) + 0.16 * (n3(x * 5.1 + seed, y * 5.1, z * 5.1 + seed) - 0.5);
    const tp = taper ? 1 - taper * (y * 0.5 + 0.5) : 1;
    p.setXYZ(i, cx + x * r * k * tp, cy + y * r * sy * (taper ? 1 : k), cz + z * r * k * tp);
  }
  g.computeVertexNormals(); return g;
}
// a crown: a core and smaller masses around it, all inside radius R (the same reach the low stand-in has)
function crown(R, sy, cy, n, seed, hex, dense = 1) {
  const parts = [lump(R * 0.66, sy * 1.02, 0, cy, 0, 2, seed)];
  for (let k = 0; k < n; k++) {
    const a = (k / n) * Math.PI * 2 + h3(seed, k, 1) * 0.9, el = (h3(seed, k, 2) - 0.35) * 1.2, d = R * (0.44 + 0.1 * h3(seed, k, 3)), r = R * (0.4 + 0.12 * h3(seed, k, 4)) * dense;
    parts.push(lump(r, sy * 1.05, Math.cos(a) * Math.cos(el) * d, cy + Math.sin(el) * d * sy, Math.sin(a) * Math.cos(el) * d, 1, seed + k * 7.3));
  }
  const g = mergeGeometries(parts), base = new THREE.Color(hex), hsl = {}; base.getHSL(hsl);
  return paint(g, (c, x, y, z, nx, ny) => {
    const inner = Math.min(1, Math.hypot(x, (y - cy) / sy, z) / R); // the heart of a crown is in its own shade
    const sh = (0.5 + 0.34 * (ny * 0.5 + 0.5)) * (0.66 + 0.4 * inner) * (0.9 + 0.2 * n3(x * 2.3, y * 2.3, z * 2.3));
    c.setHSL(hsl.h + (n3(x * 0.9, y * 0.9 + seed, z * 0.9) - 0.5) * 0.045, Math.min(1, hsl.s * 1.05), Math.min(0.9, hsl.l * sh * 1.55));
  });
}
function trunk(h, r, hex, branches = 3, seed = 1, lean = 0.12) {
  const parts = [], bark = new THREE.Color(hex);
  const g = new THREE.CylinderGeometry(r * 0.62, r, h, 8, 5); g.deleteAttribute('uv'); g.translate(0, h / 2, 0);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const y = p.getY(i), t = y / h, flare = 1 + 0.55 * Math.pow(1 - t, 6), b = Math.sin(t * 2.6 + seed) * lean * h * 0.12; p.setXYZ(i, p.getX(i) * flare + b, y, p.getZ(i) * flare + b * 0.6); }
  parts.push(g);
  for (let k = 0; k < branches; k++) { // limbs that leave the trunk and disappear into the crown
    const a = (k / branches) * Math.PI * 2 + seed, len = h * 0.55 + r * 4, bg = new THREE.CylinderGeometry(r * 0.2, r * 0.42, len, 5, 1); bg.deleteAttribute('uv');
    bg.translate(0, len / 2, 0); bg.rotateZ(-0.62 - 0.2 * h3(seed, k, 9)); bg.rotateY(a); bg.translate(0, h * (0.72 + 0.1 * k), 0); parts.push(bg);
  }
  const m = mergeGeometries(parts); m.computeVertexNormals();
  return paint(m, (c, x, y, z) => { const s = 0.78 + 0.3 * n3(x * 9, y * 1.6, z * 9) - 0.12 * Math.pow(Math.max(0, 1 - y / 0.5), 2); c.copy(bark).multiplyScalar(s); });
}
function palmHi(h, fronds, len, droop, hex, skirt) {
  const parts = [], green = new THREE.Color(hex);
  const tg = new THREE.CylinderGeometry(0.2, 0.3, h, 9, 14); tg.deleteAttribute('uv'); tg.translate(0, h / 2, 0);
  const tp = tg.attributes.position; for (let i = 0; i < tp.count; i++) { const y = tp.getY(i), ring = 1 + 0.07 * Math.sin(y * 9.5), fl = 1 + 0.5 * Math.pow(1 - y / h, 8); tp.setXYZ(i, tp.getX(i) * ring * fl + Math.sin(y / h * 2.2) * 0.25, y, tp.getZ(i) * ring * fl); }
  tg.computeVertexNormals(); parts.push(paint(tg, (c, x, y) => c.setRGB(0.5, 0.43, 0.35).multiplyScalar(0.8 + 0.25 * fr(y * 1.5))));
  const top = Math.sin(2.2) * 0.25;
  const frond = (ang, lift, L, tone) => { // a rib that arcs out and down, with a leaf blade on each side folded into a shallow V
    const N = 7, pos = [], idx = [], col = [];
    for (let i = 0; i <= N; i++) { const t = i / N, out = Math.sin(t * 1.35) * L * 0.82, y = Math.sin(t * Math.PI * 0.62 + lift) * L * 0.34 - t * t * L * droop * 0.9, w = Math.max(0, Math.sin(Math.min(1, t * 1.08) * Math.PI)) ** 0.7 * L * 0.2 + 0.03;
      pos.push(out, y, -w, out, y + w * 0.32, 0, out, y, w); const s = (0.6 + 0.45 * t) * tone; for (let k = 0; k < 3; k++) col.push(green.r * s * (k === 1 ? 0.8 : 1), green.g * s, green.b * s * (k === 1 ? 0.8 : 1)); }
    for (let i = 0; i < N; i++) { const a = i * 3; idx.push(a, a + 3, a + 1, a + 1, a + 3, a + 4, a + 1, a + 4, a + 2, a + 2, a + 4, a + 5); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx);
    g.rotateY(ang); g.translate(top, h - 0.1, 0); g.computeVertexNormals(); return g;
  };
  for (let k = 0; k < fronds; k++) { const ring = k % 3; parts.push(frond((k / fronds) * Math.PI * 2 + ring * 0.4, 0.55 - ring * 0.42, len * (1 - ring * 0.06), 1 - ring * 0.12)); }
  if (skirt) { const sg = lump(0.75, 1.5, top, h - 1.3, 0, 1, 3); parts.push(paint(sg, (c, x, y, z) => c.setRGB(0.47, 0.4, 0.3).multiplyScalar(0.75 + 0.4 * n3(x * 3, y * 3, z * 3)))); }
  const hub = lump(0.42, 1, top, h, 0, 1, 5); parts.push(paint(hub, (c) => c.copy(green).multiplyScalar(0.6)));
  return mergeGeometries(parts);
}
export function treeGeometries() { // one per species, in the page's species order
  const T = (th, tr, bark, R, sy, cy, n, seed, leaf, br = 3, dense = 1) => mergeGeometries([trunk(th, tr, bark, br, seed), crown(R, sy, cy, n, seed, leaf, dense)]);
  const cyp = () => { const g = lump(1.1, 4.3, 0, 5.4, 0, 2, 4.2, 0.72), hsl = {}; new THREE.Color(0x36552f).getHSL(hsl);
    return mergeGeometries([trunk(1.2, 0.2, 0x5a4a3a, 0, 2), paint(g, (c, x, y, z, nx, ny) => c.setHSL(hsl.h, hsl.s, hsl.l * (0.75 + 0.5 * n3(x * 3, y * 1.5, z * 3)) * (0.8 + 0.3 * (ny * 0.5 + 0.5))))]); };
  return [
    T(2.9, 0.24, 0x6f5643, 2.6, 0.85, 4.4, 6, 1.3, 0x5f8a45), // broadleaf street tree
    palmHi(12.5, 21, 2.4, 0.22, 0x6f9a4a, true), // Washingtonia fan palm
    palmHi(7.5, 24, 4.2, 0.5, 0x6c8f45, false), // date palm
    T(2.0, 0.3, 0x6f5f50, 2.1, 0.8, 3.0, 5, 2.7, 0x8a9a72, 4), // olive
    cyp(), // Italian cypress
    mergeGeometries([trunk(8.2, 0.33, 0xc9c2b4, 4, 3.1, 0.3), crown(3.0, 0.9, 9.5, 5, 3.1, 0x7f9a6a, 0.85), crown(2.2, 0.9, 7.2, 3, 8.4, 0x7f9a6a, 0.85)]), // eucalyptus
    T(3.2, 0.42, 0x6c6155, 4.3, 0.62, 5.0, 8, 4.6, 0x3f6b34, 4), // ficus
    T(3.3, 0.26, 0x6a5545, 3.2, 0.6, 5.0, 6, 5.2, 0x6f8c55), // jacaranda
    mergeGeometries([crown(1.8, 0.7, 1.4, 4, 6.1, 0x7b8c55), crown(1.4, 0.7, 2.2, 3, 6.9, 0x8a9a62)]), // acacia / tamarisk
    T(6.9, 0.32, 0x7a5a45, 4.2, 0.38, 7.4, 7, 7.7, 0x4f6e3c, 4), // stone pine
    T(3.0, 0.3, 0x6f5643, 4.0, 0.42, 4.2, 7, 8.8, 0x5f8f3f, 4), // royal poinciana
  ];
}
export function lampPostGeometry() { // a tapered post, an arm over the road and the lamp head (+x points at the road)
  const col = (g, hex) => { g.deleteAttribute('uv'); const c = new THREE.Color(hex), a = new Float32Array(g.attributes.position.count * 3); for (let i = 0; i < a.length; i += 3) { a[i] = c.r; a[i + 1] = c.g; a[i + 2] = c.b; } g.setAttribute('color', new THREE.BufferAttribute(a, 3)); return g.index ? g.toNonIndexed() : g; };
  const post = new THREE.CylinderGeometry(0.055, 0.1, 7.6, 8); post.translate(0, 3.8, 0);
  const base = new THREE.CylinderGeometry(0.14, 0.16, 0.5, 8); base.translate(0, 0.25, 0);
  const arm = new THREE.CylinderGeometry(0.04, 0.045, 1.3, 6); arm.rotateZ(-Math.PI / 2 + 0.16); arm.translate(0.62, 7.62, 0);
  const head = new THREE.BoxGeometry(0.62, 0.1, 0.24); head.translate(1.38, 7.68, 0);
  const lens = new THREE.BoxGeometry(0.44, 0.03, 0.17); lens.translate(1.4, 7.62, 0);
  return mergeGeometries([col(post, 0x8f9498), col(base, 0x70757a), col(arm, 0x8f9498), col(head, 0x5c6166), col(lens, 0xf3efdc)]);
}


// ctx: { world, tgrid, TCELL, lamps: [[x, y, rot]], lowq }
export function createNear(ctx) {
  const R = ctx.lowq ? 75 : 150, RL = ctx.lowq ? 120 : 260, CAP = ctx.lowq ? 260 : 900;
  const uTime = { value: 0 };
  const leafMat = new THREE.MeshLambertMaterial({ vertexColors: true });
  leafMat.onBeforeCompile = (sh) => { // leaves break up the smooth shading; the crown sways a little, more the higher up
    sh.uniforms.uTime = uTime;
    sh.vertexShader = 'uniform float uTime; varying vec3 vLeafP;\n' + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      { float ph = instanceMatrix[3].x * 0.37 + instanceMatrix[3].z * 0.23, hgt = max(0.0, position.y - 2.2);
        transformed.x += sin(uTime * 1.1 + ph + position.y * 0.6) * 0.012 * hgt; transformed.z += cos(uTime * 0.9 + ph * 1.3 + position.x * 0.5) * 0.01 * hgt; vLeafP = position; }`);
    sh.fragmentShader = `varying vec3 vLeafP;
      float lh(vec3 p){ return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
      ` + sh.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
      if (diffuseColor.g > diffuseColor.r * 1.06) { vec3 q = vLeafP * 7.0; float a = 1.0 - smoothstep(0.25, 0.7, length(fwidth(q)));
        float lf = lh(floor(q)) * 0.6 + lh(floor(q * 2.3)) * 0.4; diffuseColor.rgb *= 1.0 + (lf - 0.5) * 0.5 * a; }`);
  };
  const geos = treeGeometries(), meshes = geos.map((g) => { const m = new THREE.InstancedMesh(g, leafMat, CAP); m.count = 0; m.castShadow = true; m.frustumCulled = false; m.userData.kind = 'tree-near'; ctx.world.add(m); return m; });
  const postMesh = new THREE.InstancedMesh(lampPostGeometry(), new THREE.MeshLambertMaterial({ vertexColors: true }), ctx.lowq ? 200 : 700); postMesh.count = 0; postMesh.castShadow = !ctx.lowq; postMesh.frustumCulled = false; ctx.world.add(postMesh);
  const LC = 64, lgrid = new Map(); for (const l of ctx.lamps) { const k = Math.floor(l[0] / LC) * 100003 + Math.floor(l[1] / LC); let a = lgrid.get(k); if (!a) lgrid.set(k, (a = [])); a.push(l); }
  const dummy = new THREE.Object3D(), zero = new THREE.Matrix4().makeScale(0, 0, 0), tint = new THREE.Color();
  let active = new Set(), fx = 1e9, fy = 1e9, was = true;
  const setTile = (tr, on) => { const m = tr[5]; if (!m) return; if (on) { dummy.position.set(tr[0], 0, -tr[1]); dummy.rotation.set(0, tr[9], 0); dummy.scale.set(tr[7], tr[8], tr[7]); dummy.updateMatrix(); m.setMatrixAt(tr[6], dummy.matrix); } else m.setMatrixAt(tr[6], zero); m.instanceMatrix.needsUpdate = true; };
  function refresh(x, y, show) {
    const next = new Set();
    if (show) { const c0 = Math.floor((x - R) / ctx.TCELL), c1 = Math.floor((x + R) / ctx.TCELL), d0 = Math.floor((y - R) / ctx.TCELL), d1 = Math.floor((y + R) / ctx.TCELL);
      for (let i = c0; i <= c1; i++) for (let j = d0; j <= d1; j++) for (const tr of ctx.tgrid.get(i * 100003 + j) || []) if (tr[5] && tr[7] > 0 && ctx.treeOk(tr) && Math.hypot(tr[0] - x, tr[1] - y) < R) next.add(tr); }
    for (const tr of active) if (!next.has(tr)) setTile(tr, true);
    for (const tr of next) if (!active.has(tr)) setTile(tr, false);
    active = next; for (const m of meshes) m.count = 0;
    for (const tr of next) { const m = meshes[tr[2]] || meshes[0]; if (m.count >= CAP) { setTile(tr, true); active.delete(tr); continue; }
      dummy.position.set(tr[0], 0, -tr[1]); dummy.rotation.set(0, tr[9], 0); dummy.scale.set(tr[7], tr[8], tr[7]); dummy.updateMatrix(); m.setMatrixAt(m.count, dummy.matrix); tint.setScalar(tr[10] || 1); m.setColorAt(m.count, tint); m.count++; }
    for (const m of meshes) { m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; }
    let n = 0; const cap = postMesh.instanceMatrix.count;
    if (show) { const c0 = Math.floor((x - RL) / LC), c1 = Math.floor((x + RL) / LC), d0 = Math.floor((y - RL) / LC), d1 = Math.floor((y + RL) / LC);
      for (let i = c0; i <= c1 && n < cap; i++) for (let j = d0; j <= d1 && n < cap; j++) for (const l of lgrid.get(i * 100003 + j) || []) { if (n >= cap) break; if (Math.hypot(l[0] - x, l[1] - y) > RL) continue;
        dummy.position.set(l[0], 0, -l[1]); dummy.rotation.set(0, l[2], 0); dummy.scale.set(1, 1, 1); dummy.updateMatrix(); postMesh.setMatrixAt(n++, dummy.matrix); } }
    postMesh.count = n; postMesh.instanceMatrix.needsUpdate = true;
  }
  return {
    counts: () => ({ trees: active.size, posts: postMesh.count }),
    tick(x, y, show, t) { uTime.value = t; if (show === was && Math.hypot(x - fx, y - fy) < 9) return; fx = x; fy = y; was = show; refresh(x, y, show); },
    reset() { fx = 1e9; },
  };
}
