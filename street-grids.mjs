// Parking needs route proximity, traffic needs direction, and cyclists
// need the exact samples along shared footpaths. These only depend on the
// survey, so they can be built while the worker balances the street lights.
export const routeCell = 16;
const key = (x, y, size) => Math.floor(x / size) * 100003 + Math.floor(y / size);

export async function streetGrids(shapes, roads, roadClass, low, tick) {
  const busCells = new Set(), lanes = new Map(), foot = new Map();
  let index = 0;
  for (const { pts } of shapes) {
    if (++index % 35 === 0) await tick();
    for (let i = 1; i < pts.length; i++) {
      const [x, y] = pts[i - 1], dx = pts[i][0] - x, dy = pts[i][1] - y;
      const length = Math.hypot(dx, dy);
      for (let s = 0; s <= length; s += 8) {
        busCells.add(key(x + dx * s / (length || 1), y + dy * s / (length || 1), routeCell));
      }
      if (length < 1) continue;
      const heading = 1 << (Math.round(Math.atan2(dy, dx) / Math.PI * 4 + 8) % 8);
      for (let s = 0; s < length; s += 5) {
        const k = key(x + dx * s / length, y + dy * s / length, 8);
        lanes.set(k, lanes.get(k) | heading);
      }
    }
  }
  if (!low) for (const road of roads) {
    if (++index % 5000 === 0) await tick();
    if (!road.pts || !['footway', 'pedestrian'].includes(roadClass(road))) continue;
    for (let i = 1; i < road.pts.length; i++) {
      const [x, y] = road.pts[i - 1], dx = road.pts[i][0] - x, dy = road.pts[i][1] - y;
      const length = Math.hypot(dx, dy);
      if (length < .5) continue;
      const angle = Math.atan2(dy, dx);
      for (let s = 0; s < length; s += 2) {
        const a = x + dx * s / length, b = y + dy * s / length;
        const k = key(a, b, 2);
        if (!foot.has(k)) foot.set(k, []);
        foot.get(k).push([a, b, angle]);
      }
    }
  }
  return { busCells, lanes, foot };
}
