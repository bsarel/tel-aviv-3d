import { evenLamps } from './night.js?v=6';
import { buildTile, fitCrowns } from './geometry.mjs?v=1';

// Each lane has at most one outstanding tile. Keep the small input available
// for recovery if a worker fails to start, stalls or cannot clone a record.
export function geometryPool(three, mobile, yieldBatch) {
  const cores = navigator.hardwareConcurrency || 2;
  const count = cores >= 8 ? (mobile ? 2 : 3) : mobile || cores < 4 ? 1 : 2;
  return Array.from({ length: count }, () => {
    let worker;
    function close() {
      worker?.terminate();
      worker = null;
    }
    try {
      worker = new Worker(new URL('./geometry-worker.js?v=2', import.meta.url), { type: 'module' });
    } catch (error) {
      console.warn('Geometry worker unavailable', error);
    }
    async function run(task, input) {
      if (worker) {
        let timer;
        try {
          return await new Promise((resolve, reject) => {
            timer = setTimeout(() => reject(Error('Geometry worker timed out')), 15000);
            worker.onerror = event => {
              event.preventDefault();
              reject(Error(event.message || 'Worker failed to load'));
            };
            worker.onmessageerror = () => reject(Error('Invalid geometry response'));
            worker.onmessage = ({ data }) => data.error ? reject(Error(data.error)) : resolve(data.result);
            worker.postMessage({ task, input, threeURL: import.meta.resolve('three') });
          });
        } catch (error) {
          close();
          console.warn('Geometry worker unavailable', error);
        } finally {
          clearTimeout(timer);
        }
      }
      if (task === 'warm') return;
      if (task === 'lamps') return { gain: evenLamps(input) };
      return task === 'buildings' ? buildTile(input, three) : fitCrowns(input, yieldBatch);
    }
    return { run, close };
  });
}
