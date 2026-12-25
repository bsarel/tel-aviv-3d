import { shadowRegion } from './shadow-region.mjs?v=1';
import * as THREE from 'three';

// Compact only rigid, world-space batches with matrix and colour inputs,
// plus trees with a conservative wind margin. Restore every attribute and
// index before picking, distance-based model swaps or simulation updates.
export function closeVisibility(world, camera, sun, layers = []) {
  const batches = [];
  function register(mesh) {
    batches.push({ mesh, near: mesh.userData.kind === 'tree-near' });
  }
  world.traverse(m => {
    if (m.isInstancedMesh && (m.userData.compact || ['tree', 'tree-near', 'furniture', 'grounds', 'entrance'].includes(m.userData.kind))
        && !Object.values(m.geometry.attributes).some(a => a.isInstancedBufferAttribute)) register(m);
  });
  const view = new THREE.Frustum(), vp = new THREE.Matrix4(), last = new THREE.Matrix4();
  const lastShadow = new THREE.Matrix4(), transform = new THREE.Matrix4(), ball = new THREE.Sphere();
  const changed = [], saved = new THREE.Vector4();
  let region;
  function prepare() {
    camera.updateMatrixWorld();
    sun.updateMatrixWorld();
    sun.target.updateMatrixWorld();
    sun.shadow.updateMatrices(sun);

    vp.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    view.setFromProjectionMatrix(vp);
    const moved = !last.equals(vp) || !lastShadow.equals(sun.shadow.matrix);
    if (moved) region = shadowRegion(camera, sun.shadow);
    const shadow = region ?? sun.shadow.getFrustum();
    for (const layer of layers) {
      if (moved) layer.prepare(view, shadow);
      layer.apply();
    }
    last.copy(vp);
    lastShadow.copy(sun.shadow.matrix);
    for (const batch of batches) {
      const m = batch.mesh;
      // Far tiles already have a world-space bound. Let Three reject a
      // whole tile when neither pass needs it, without visiting each tree.
      const tile = m.frustumCulled && m.boundingSphere;
      if (!m.visible || m.count < 8 || !m.instanceColor ||
          (tile && !view.intersectsSphere(tile) && !shadow.intersectsSphere(tile))) {
        batch.geometry = null;
        continue;
      }
      const { geometry, count, instanceMatrix, instanceColor } = m;
      if (moved || batch.geometry !== geometry || batch.count !== count ||
          batch.mv !== instanceMatrix.version || batch.cv !== instanceColor.version) {
        batch.geometry = geometry;
        batch.count = count;
        batch.mv = instanceMatrix.version;
        batch.cv = instanceColor.version;
        if (!geometry.boundingSphere) geometry.computeBoundingSphere();
        const sphere = geometry.boundingSphere;
        // The near shader moves leaves by at most .012 and .010 times
        // height on the two horizontal axes, before instance scaling.
        const pad = batch.near ? .016 * Math.max(0, sphere.center.y + sphere.radius) +
          Math.hypot(sphere.center.x, sphere.center.z) : 0;
        let n = 0;
        for (let i = 0; i < count; ++i) {
          transform.fromArray(instanceMatrix.array, 16 * i);
          ball.copy(sphere);
          ball.radius += pad;
          ball.applyMatrix4(transform);
          ball.radius += .05;
          if (!view.intersectsSphere(ball) && (!m.castShadow || !shadow.intersectsSphere(ball))) continue;
          if (!batch.matrices) {
            batch.matrices = instanceMatrix.clone();
            batch.colours = instanceColor.clone();
          }
          batch.matrices.copyAt(n, instanceMatrix, i);
          batch.colours.copyAt(n, instanceColor, i);
          ++n;
        }
        batch.drawCount = n;
        if (n && n < count) {
          for (const a of [batch.matrices, batch.colours]) {
            a.clearUpdateRanges();
            a.addUpdateRange(0, n * a.itemSize);
            a.needsUpdate = true;
          }
        }
      }
      if (batch.drawCount === count) continue;
      changed.push(batch);
      batch.originalMatrix = instanceMatrix;
      batch.originalColor = instanceColor;
      m.count = batch.drawCount;
      if (!m.count) m.visible = false;
      else {
        m.instanceMatrix = batch.matrices;
        m.instanceColor = batch.colours;
      }
    }
  }
  function render(draw) {
    const map = sun.shadow.map, test = map?.scissorTest;
    if (map) saved.copy(map.scissor);
    try {
      prepare();
      if (map && region) {
        map.scissor.copy(region.rect);
        map.scissorTest = true;
      }
      draw();
    } finally {
      if (map) {
        map.scissor.copy(saved);
        map.scissorTest = test;
      }
      for (const layer of layers) layer.restore();
      for (const b of changed) {
        b.mesh.visible = true;
        b.mesh.count = b.count;
        b.mesh.instanceMatrix = b.originalMatrix;
        b.mesh.instanceColor = b.originalColor;
      }
      changed.length = 0;
    }
  }
  render.register = register;
  return render;
}
