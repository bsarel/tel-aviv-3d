import * as THREE from 'three';

// Close views see only a small part of each tree tile. Keep the original
// instance indices for picking, LOD selection and swapping near/far models.
// Only the draw uses a compact, order-preserving subset.
export function treeVisibility(world, camera, sun) {
  const batches = [];
  world.traverse(m => {
    if (m.isInstancedMesh && ['tree', 'tree-near'].includes(m.userData.kind)) {
      batches.push({ mesh: m, near: m.userData.kind === 'tree-near' });
    }
  });
  const view = new THREE.Frustum(), vp = new THREE.Matrix4(), last = new THREE.Matrix4();
  const lastShadow = new THREE.Matrix4(), transform = new THREE.Matrix4(), ball = new THREE.Sphere();
  const changed = [];
  function prepare() {
    camera.updateMatrixWorld();
    sun.updateMatrixWorld();
    sun.target.updateMatrixWorld();
    sun.shadow.updateMatrices(sun);
    const shadow = sun.shadow.getFrustum();
    vp.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    view.setFromProjectionMatrix(vp);
    const moved = !last.equals(vp) || !lastShadow.equals(sun.shadow.matrix);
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
          if (!view.intersectsSphere(ball) && !shadow.intersectsSphere(ball)) continue;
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
  return function render(draw) {
    try {
      prepare();
      draw();
    } finally {
      for (const b of changed) {
        b.mesh.visible = true;
        b.mesh.count = b.count;
        b.mesh.instanceMatrix = b.originalMatrix;
        b.mesh.instanceColor = b.originalColor;
      }
      changed.length = 0;
    }
  };
}
