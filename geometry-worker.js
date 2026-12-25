import { evenLamps } from './night.js?v=6';
import { buildTile, fitCrowns } from './geometry.mjs?v=1';

// Workers have no document import map. Use the exact URL resolved by the page.
let three;
self.onmessage = async ({ data: { task, input, threeURL } }) => {
  try {
    if (task === 'warm') {
      three = await import(threeURL);
      self.postMessage({ result: null });
      return;
    }
    const result = task === 'lamps' ? { gain: evenLamps(input) } : task === 'buildings'
      ? buildTile(input, three ??= await import(threeURL))
      : await fitCrowns(input);
    const buffers = Object.values(result).filter(ArrayBuffer.isView).map(a => a.buffer);
    self.postMessage({ result }, buffers);
  } catch (error) {
    self.postMessage({ error: String(error) });
  }
};
