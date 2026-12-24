import test from 'node:test';
import assert from 'node:assert/strict';
import { renderReport } from './report.mjs';

test('HTML links to both captures and flags differences', () => {
  const result = { calls: 2, triangles: 24, fps: 50, over33ms: 0, p95: 28, cpuMs: 8 };
  const run = {
    config: { frames: 100, viewport: { width: 100, height: 100 } },
    revision: 'abcd', browser: '100', gpu: '<device>',
    startup: { ...result, firstMs: 30, initMs: 20 }, results: { pan: result },
  };
  const preview = { ...run, startup: { ...run.startup, navigableMs: 5 } };
  const html = renderReport('runs/base A', 'runs/after', run, preview, [{ name: 'pan', changed: 1, max: 5 }]);
  assert.match(html, /src="..\/base%20A\/pan.png"/);
  assert.match(html, /src="pan.png"/);
  assert.match(html, /pan.diff.png/);
  assert.match(html, /Map ready.*<td>30<\/td><td>5<\/td>/);
  assert.match(html, /&lt;device&gt;/);
});
