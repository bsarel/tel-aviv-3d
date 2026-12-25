import assert from 'node:assert/strict';
import { test } from 'node:test';
import { previewInput } from '../preview-input.mjs';
import { share } from './mobile-server.mjs';
import { loadingStats } from './loading.mjs';

test('preview forwards each finger once and preserves pointermove through handoff', () => {
  const canvas = new EventTarget();
  assert.equal(previewInput(canvas, () => true), canvas);
  canvas.onpointerrawupdate = null;
  let active = true;
  const target = previewInput(canvas, () => active);
  const moves = [];
  const move = e => moves.push([e.pointerId, e.timeStamp]);
  target.addEventListener('pointermove', move);
  const send = (type, id, ms, pointerType = 'touch') => {
    const e = new Event(type);
    Object.defineProperties(e, { pointerId: { value: id }, timeStamp: { value: ms }, pointerType: { value: pointerType } });
    canvas.dispatchEvent(e);
  };
  for (const id of [1, 2]) {
    send('pointerrawupdate', id, 10);
    send('pointermove', id, 10);
  }
  send('pointerrawupdate', 3, 15, 'mouse');
  send('pointermove', 3, 15, 'mouse');
  active = false;
  send('pointerrawupdate', 2, 20);
  send('pointermove', 2, 21);
  target.removeEventListener('pointermove', move);
  active = true;
  send('pointerrawupdate', 1, 30);
  send('pointermove', 1, 30);
  assert.deepEqual(moves, [[1, 10], [2, 10], [3, 15], [2, 21]]);
});

test('concurrent downloads share one budget and redistribute unused bytes', () => {
  const file = length => ({ body: Buffer.alloc(length), offset: 0, res: {
    write(chunk) { assert.ok(chunk.length); }, end() { this.done = true; },
  } });
  const a = file(2), b = file(20), c = file(20), queue = [a,b,c];
  share(queue, 12);
  assert.deepEqual([a.offset,b.offset,c.offset], [2,5,5]);
  assert.ok(a.res.done);
  assert.deepEqual(queue, [b,c]);
  share(queue, 1);
  assert.equal(b.offset + c.offset, 11);
  share(queue, 100);
  assert.equal(queue.length, 0);
  assert.ok(b.res.done && c.res.done);
});

test('pinch latency includes delayed dispatch and counts an unfinished deadline', () => {
  const probes = Array.from({ length: 5 }, (_, i) => {
    const due = 200 + i * 450;
    return { due, dispatched: due + 12, submitted: due + 30, ms: due + 45 };
  });
  const stats = loadingStats({ input: 'pinch', first: 100, end: 2460, interval: 450,
    frames: [{ ms: 100 }, { ms: 2460 }], probes });
  assert.equal(stats.pinchMs.p95, 45);
  assert.equal(stats.missed, 1);
  assert.equal(stats.worstGapMs, 2360);
});
