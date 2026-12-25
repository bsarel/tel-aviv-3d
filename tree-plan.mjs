// A placement is either rejected (0), unchanged (1), or one of the 11
// rings × 16 directions used by the pavement search. Keep the original
// double-precision arithmetic, including the survey's angle increment.
export function offsetTree(x, y, step) {
  if (step === 1) return [x, y];
  const n = step - 2, angle = (n % 16) * .3927, radius = (1 + Math.floor(n / 16)) * .5;
  return [x + Math.cos(angle) * radius, y + Math.sin(angle) * radius];
}

// Header words, followed by byte streams for survey moves, crown scales,
// eligible road edges and lamp candidates. The five counters precede the
// streams so the audit counts include rejected trees as on the slow path.
// Bump the format when placement rules or iteration order change.
const version = 3, header = 11;
const validCrown = new Set([0, 33, 46, 62, 80, 100]);
export function surveyId(data, release = '') {
  // Detect local edits even before the next city data release.
  let id = 2166136261;
  for (let i = 0; i < release.length; i++) id = Math.imul(id ^ release.charCodeAt(i), 16777619);
  for (const buffer of [data.trees, data.roads, data.buildings, data.kerbs, data.graph, data.furn, data.points, data.kgap]) {
    const bytes = new Uint8Array(buffer);
    for (let i = 0; i < bytes.length; i++) id = Math.imul(id ^ bytes[i], 16777619);
  }
  return id >>> 0;
}

export function encodePlan(id, steps, tiles, counts, edges = [], lamps = []) {
  const crowns = [];
  for (const tile of tiles.values()) for (const tr of tile.trees) {
    const code = Math.round(tr[15] * 100);
    if (!validCrown.has(code) || code / 100 !== tr[15]) throw Error('Crown scale cannot be packed losslessly');
    crowns.push(code);
  }
  const bytes = new Uint8Array(header * 4 + steps.length + crowns.length + edges.length + lamps.length);
  new Uint32Array(bytes.buffer, 0, header).set([version, id, steps.length, crowns.length, edges.length, lamps.length, ...counts]);
  bytes.set(steps, header * 4);
  bytes.set(crowns, header * 4 + steps.length);
  const at = header * 4 + steps.length + crowns.length;
  bytes.set(edges, at);
  bytes.set(lamps, at + edges.length);
  return bytes;
}

export function decodePlan(buffer, id, count) {
  if (!buffer || buffer.byteLength < header * 4) return null;
  const [v, source, n, size, ne, nl, ...counts] = new Uint32Array(buffer, 0, header);
  if (v !== version || source !== id || n !== count || buffer.byteLength !== header * 4 + n + size + ne + nl) return null;
  const steps = new Uint8Array(buffer, header * 4, n);
  const crowns = new Uint8Array(buffer, header * 4 + n, size);
  const edges = new Uint8Array(buffer, header * 4 + n + size, ne);
  const lamps = new Uint8Array(buffer, header * 4 + n + size + ne, nl);
  if (lamps.some(v => v > 1)) return null;
  if (edges.some(v => v > 1)) return null;
  if (steps.some(s => s > 177) || crowns.some(c => !validCrown.has(c))) return null;
  return { steps, crowns, counts, edges, lamps };
}

export async function loadPlan(release) {
  try {
    // Don't hold up the live calculation if the optional asset stalls.
    const r = await fetch('tree-plan.bin?d=' + release, { signal: AbortSignal.timeout(6000) });
    if (!r.ok) return null;
    return await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  } catch {
    // Optional acceleration. A missing or corrupt file uses the survey.
    return null;
  }
}
