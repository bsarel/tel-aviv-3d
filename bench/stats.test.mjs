import test from 'node:test';
import assert from 'node:assert/strict';
import { diffPixels, summary } from './stats.mjs';

test('FPS uses elapsed time and p95 includes stalls', () => {
  const frames = [10, 10, 10, 50].map(interval => ({ interval, cpu: 5, calls: 10, triangles: 40 }));
  assert.deepEqual(summary(frames), { fps: 50, p50: 10, p95: 50, over33ms: 1, cpuMs: 5, calls: 10, triangles: 40 });
});
test('comparison catches a single changed channel and size changes', () => {
  const a = { width: 2, height: 1, data: Buffer.alloc(8) };
  const b = { ...a, data: Buffer.from(a.data) };
  assert.equal(diffPixels(a, b).changed, 0);
  b.data[6] = 1;
  assert.equal(diffPixels(a, b).changed, 1);
  assert.equal(diffPixels(a, b).max, 1);
  assert.throws(() => diffPixels(a, { ...b, width: 3 }), /sizes/);
});
