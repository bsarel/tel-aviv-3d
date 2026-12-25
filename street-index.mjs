import * as THREE from 'three';

// Pickable roads can overlap. Reordering triangles by cell would change the
// top surface, so store runs of consecutive triangles and merge in source
// order. A crossing triangle expands the bounds of the cell that owns it.
export async function indexLayer(mesh, tick) {
  const g = mesh.geometry, p = g.attributes.position, source = g.index?.array;
  const length = source ? source.length : p.count;
  const cells = new Map(), vertex = new THREE.Vector3();
  let previous;
  const starts = [], ends = [];
  for (let i = 0; i < length; i += 3) {
    if (i % 180000 === 0) await tick();
    const a = source ? source[i] : i;
    const key = Math.floor(p.getX(a) / 200) * 100003 + Math.floor(p.getZ(a) / 200);
    let cell = cells.get(key);
    if (!cell) cells.set(key, cell = { box: new THREE.Box3(), runs: [] });
    if (cell !== previous) {
      cell.runs.push(starts.length);
      starts.push(i);
      previous = cell;
    }
    ends[starts.length - 1] = i + 3;
    for (let j = i; j < i + 3; j++) cell.box.expandByPoint(vertex.fromBufferAttribute(p, source ? source[j] : j));
  }
  for (const cell of cells.values()) cell.box.expandByScalar(.1);
  const selected = [], original = g.index, count = g.drawRange.count;
  let index, used;
  return {
    prepare(view, shadow) {
      // Most small pans stay in the same cells. Avoid sorting or
      // uploading a new index until the selected set actually changes.
      let changed = false;
      for (const cell of cells.values()) {
        const visible = view.intersectsBox(cell.box) || (mesh.castShadow && shadow.intersectsBox(cell.box));
        if (cell.visible !== visible) changed = true;
        cell.visible = visible;
      }
      if (!changed) return;
      selected.length = 0;
      for (const cell of cells.values()) {
        if (cell.visible) for (const run of cell.runs) selected.push(run);
      }
      // Allocate only for close views and keep the buffer capacity stable.
      index ??= new THREE.BufferAttribute(source ? new source.constructor(length) : new Uint32Array(length), 1);
      selected.sort((a, b) => a - b);
      used = 0;
      for (const run of selected) {
        for (let i = starts[run]; i < ends[run]; i++) index.array[used++] = source ? source[i] : i;
      }
      index.clearUpdateRanges();
      if (used) index.addUpdateRange(0, used);
      index.needsUpdate = true;
    },
    apply() {
      g.setIndex(index);
      g.drawRange.count = used;
    },
    restore() {
      g.setIndex(original);
      g.drawRange.count = count;
    },
  };
}
