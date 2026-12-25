import * as THREE from 'three';

// Borrow leaf references without changing parents or the live draw order.
// A zero-length draw still binds index, vertex and instance buffers in r160.
function upload(renderer, stage, camera, target, meshes, depth = false) {
  const previous = renderer.getRenderTarget(), ranges = new Map(), culled = [];
  const lights = stage.children.length;
  const shadows = renderer.shadowMap.autoUpdate;
  try {
    renderer.shadowMap.autoUpdate = depth;
    renderer.setRenderTarget(target);
    for (const m of meshes) {
      if (m.frustumCulled) culled.push(m);
      m.frustumCulled = false;
      const g = m.geometry;
      if (!ranges.has(g)) ranges.set(g, g.drawRange.count);
      g.drawRange.count = 0;
      stage.children.push(m);
    }
    renderer.render(stage, camera);
  } finally {
    stage.children.length = lights;
    for (const [g, count] of ranges) g.drawRange.count = count;
    for (const m of culled) m.frustumCulled = true;
    renderer.shadowMap.autoUpdate = shadows;
    renderer.setRenderTarget(previous);
  }
}

export async function warmGPU(renderer, scene, camera, sun, post, tick, uniforms) {
  scene.updateMatrixWorld();
  camera.updateMatrixWorld();
  sun.shadow.updateMatrices(sun);
  const shadow = sun.shadow.getFrustum();
  const view = new THREE.Frustum().setFromProjectionMatrix(
    new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
  const meshes = [], variants = new Set(), programs = [], textures = new Set();
  const stage = new THREE.Scene();
  stage.matrixWorldAutoUpdate = false;
  stage.environment = scene.environment;
  stage.fog = scene.fog;
  const collect = value => {
    if (value?.isTexture && value.image && !value.isRenderTargetTexture) textures.add(value);
  };
  for (const u of uniforms) for (const v of Object.values(u)) collect(v.value);
  scene.traverseVisible(m => {
    if (m.isLight) stage.children.push(m);
    if (!m.geometry || !m.material || (m.count === 0 && m.frustumCulled)) return;
    if (m.frustumCulled && !view.intersectsObject(m) && !(m.castShadow && shadow.intersectsObject(m))) return;
    // Roads can own a lower beach mesh. Stage that child separately so
    // neither its geometry nor its draw range escapes the batch budget.
    if (m.children.length) {
      if (!m.isMesh || m.isInstancedMesh) return;
      const leaf = new THREE.Mesh(m.geometry, m.material);
      leaf.matrixWorld.copy(m.matrixWorld);
      leaf.castShadow = m.castShadow;
      leaf.receiveShadow = m.receiveShadow;
      leaf.customDepthMaterial = m.customDepthMaterial;
      m = leaf;
    }
    meshes.push(m);
    let compile = false;
    for (const mat of [].concat(m.material)) {
      const key = [mat.id, m.isInstancedMesh, !!m.instanceColor, !!m.geometry.attributes.color].join('/');
      if (variants.has(key)) continue;
      variants.add(key);
      compile = true;
      for (const v of Object.values(mat)) collect(v);
      for (const v of Object.values(mat.uniforms || {})) collect(v.value);
    }
    if (compile) programs.push(m);
  });

  await tick();
  const target = new THREE.WebGLRenderTarget(1, 1);
  // The phone path shades directly to the canvas. Compile its real sRGB
  // programs there, then bind buffers offscreen with one cheap material.
  if (!post) stage.overrideMaterial = new THREE.MeshBasicMaterial();
  const pending = [], group = new THREE.Group();
  try {
    for (let i = 0; i < programs.length; i += 8) {
      group.children = programs.slice(i, i + 8);
      const previous = renderer.getRenderTarget();
      try {
        renderer.setRenderTarget(post ? target : null);
        pending.push(renderer.compileAsync(group, camera, scene));
      } finally {
        renderer.setRenderTarget(previous);
      }
      await tick();
    }
    await Promise.all(pending);
    let start = performance.now();
    // r160 installs uniforms injected by onBeforeCompile on the material
    // properties. The basic mobile upload pass never visits those textures.
    for (const m of programs) {
      for (const mat of [].concat(m.material)) {
        const props = renderer.properties?.get(mat);
        if (!post) props?.currentProgram?.getUniforms();
        for (const u of Object.values(props?.uniforms || {})) collect(u.value);
      }
      if (performance.now() - start > 4) {
        await tick();
        start = performance.now();
      }
    }
    for (const t of textures) {
      renderer.initTexture(t);
      if (performance.now() - start > 4) {
        await tick();
        start = performance.now();
      }
    }
    const seen = new Set();
    let batch = [], bytes = 0;
    for (const m of meshes) {
      let size = 0;
      const g = m.geometry;
      if (!seen.has(g)) {
        seen.add(g);
        size += g.index?.array.byteLength || 0;
        for (const a of Object.values(g.attributes)) size += a.array.byteLength;
      }
      if (m.isInstancedMesh) size += m.instanceMatrix.array.byteLength + (m.instanceColor?.array.byteLength || 0);
      if (batch.length && (bytes + size > 8 * 1024 * 1024 || batch.length >= 48)) {
        upload(renderer, stage, camera, target, batch);
        await tick();
        batch = [];
        bytes = 0;
      }
      batch.push(m);
      bytes += size;
    }
    if (batch.length) upload(renderer, stage, camera, target, batch);

    // Compile the depth variants and allocate the real light target while
    // the preview still owns the canvas. The first city draw refreshes it.
    const casters = new Map();
    for (const m of meshes) {
      if (!m.castShadow) continue;
      const key = [m.customDepthMaterial?.id, m.isInstancedMesh, m.material.side].join('/');
      if (!casters.has(key)) casters.set(key, m);
    }
    if (casters.size) {
      await tick();
      upload(renderer, stage, camera, target, [...casters.values()], true);
    }
  } finally {
    stage.children.length = 0;
    stage.overrideMaterial?.dispose();
    target.dispose();
  }
}
