import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { shadowRegion } from '../shadow-region.mjs';
import { indexLayer } from '../street-index.mjs';
import { closeVisibility } from '../close-visibility.mjs';

function setup() {
  const camera = new THREE.PerspectiveCamera(38, 16/9, 1.5, 30000);
  camera.position.set(48, 49, 65);
  camera.lookAt(0, 0, 0);
  camera.updateMatrixWorld();
  const sun = new THREE.DirectionalLight();
  sun.shadow.camera = new THREE.OrthographicCamera(-140, 140, 140, -140, 100, 6000);
  sun.shadow.mapSize.set(4096, 4096);
  sun.shadow.normalBias = .8;
  return { camera, sun };
}

test('visible receivers and casters along the sun ray survive shadow clipping', () => {
  const { camera, sun } = setup();
  for (const dir of [[-.45, .75, .48], [-.9, .22, -.3], [.4, .8, -.3]]) {
    sun.position.set(...dir).setLength(3000);
    sun.updateMatrixWorld();
    sun.shadow.updateMatrices(sun);
    const region = shadowRegion(camera, sun.shadow);
    const { x, y, z: w, w: h } = region.rect;
    assert.ok(w * h < 4096 ** 2);
    let samples = 0;
    for (const u of [-1, -.5, 0, .5, 1]) for (const v of [-1, 0, 1]) {
      const ray = new THREE.Vector3(u, v, 0).unproject(camera).sub(camera.position).normalize();
      for (const distance of [5, 50, 100, 200]) {
        const receiver = camera.position.clone().addScaledVector(ray, distance);
        const uv = receiver.clone().applyMatrix4(sun.shadow.matrix).multiplyScalar(4096);
        if (uv.x < 20 || uv.y < 20 || uv.x > 4076 || uv.y > 4076) continue;
        assert.ok(uv.x - 4 >= x && uv.y - 4 >= y && uv.x + 4 <= x+w && uv.y + 4 <= y+h);
        const caster = receiver.addScaledVector(sun.position, .05);
        assert.ok(region.intersectsSphere(new THREE.Sphere(caster, 1)));
        assert.ok(region.intersectsBox(new THREE.Box3().setFromCenterAndSize(caster, new THREE.Vector3(1, 1, 1))));
        samples++;
      }
    }
    assert.ok(samples > 20);
  }
});

test('road filtering keeps source order and crossing triangles, then restores picking indices', async () => {
  const g = new THREE.BufferGeometry();
  const data = [];
  for (const x of [0, 800, 200, 0]) data.push(x,0,0, x+1,0,0, x === 200 ? 0 : x,1,0);
  g.setAttribute('position', new THREE.Float32BufferAttribute(data, 3));
  g.setIndex([0,2,1, 3,4,5, 6,7,8, 9,10,11]);
  const mesh = new THREE.Mesh(g, new THREE.MeshBasicMaterial()), original = g.index;
  const layer = await indexLayer(mesh, async () => {});
  const { camera, sun } = setup();
  sun.position.set(300, 3000, 200);
  sun.shadow.map = new THREE.WebGLRenderTarget(4096, 4096);
  const render = closeVisibility(mesh, camera, sun, [layer]);
  assert.throws(() => render(() => {
    assert.ok(sun.shadow.map.scissorTest);
    assert.deepEqual([...g.index.array.slice(0, g.drawRange.count)], [0,2,1, 6,7,8, 9,10,11]);
    throw Error('aborted');
  }), /aborted/);
  assert.equal(sun.shadow.map.scissorTest, false);
  assert.deepEqual(sun.shadow.map.scissor.toArray(), [0,0,4096,4096]);
  assert.equal(g.index, original);
  assert.equal(g.drawRange.count, Infinity);
});

test('non-indexed roofs retain off-camera casters and reuse the cached index', async () => {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([
    0,0,0, 1,0,0, 0,1,0, 400,0,0, 401,0,0, 400,1,0,
  ], 3));
  const mesh = new THREE.Mesh(g, new THREE.MeshBasicMaterial());
  mesh.castShadow = true;
  const layer = await indexLayer(mesh, async () => {});
  const hidden = { intersectsBox: () => false };
  const light = { intersectsBox: box => box.min.x > 200 };
  layer.prepare(hidden, light);
  layer.apply();
  const { index } = g, version = index.version;
  assert.equal(g.drawRange.count, 3);
  assert.deepEqual([...index.array.slice(0, 3)], [3,4,5]);
  layer.restore();
  assert.equal(g.index, null);
  layer.prepare(hidden, light);
  layer.apply();
  assert.equal(g.index, index);
  assert.equal(index.version, version);
  layer.restore();
  layer.prepare(hidden, hidden);
  layer.apply();
  assert.equal(g.drawRange.count, 0);
  layer.restore();
  assert.equal(g.index, null);
});

test('street furniture with extra per-instance data stays aligned', () => {
  const { camera, sun } = setup();
  sun.position.set(300, 3000, 200);
  const world = new THREE.Group();
  const furniture = new THREE.InstancedMesh(new THREE.BoxGeometry(), new THREE.MeshBasicMaterial(), 8);
  furniture.userData.kind = 'furniture';
  for (let i = 0; i < 8; i++) {
    furniture.setMatrixAt(i, new THREE.Matrix4().makeTranslation(1000 * i, 0, 0));
    furniture.setColorAt(i, new THREE.Color());
  }
  const custom = furniture.clone();
  custom.geometry = furniture.geometry.clone();
  custom.geometry.setAttribute('gain', new THREE.InstancedBufferAttribute(new Float32Array(8), 1));
  world.add(furniture, custom);
  closeVisibility(world, camera, sun)(() => {
    assert.equal(furniture.count, 1);
    assert.equal(custom.count, 8);
  });
  assert.equal(furniture.count, 8);
});
