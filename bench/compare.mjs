import { renderReport } from './report.mjs';
import { readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { PNG } from 'pngjs';
import { diffPixels } from './stats.mjs';

const [a, b] = process.argv.slice(2);
if (!a || !b) throw Error('Usage: npm run bench:compare -- .bench/baseline .bench/candidate');
const read = async dir => JSON.parse(await readFile(join(dir, 'report.json'), 'utf8'));
const before = await read(a), after = await read(b);
for (const key of ['config', 'browser', 'gpu', 'inventory']) {
  if (JSON.stringify(before[key]) !== JSON.stringify(after[key])) throw Error('Mismatched ' + key);
}
if (before.trees && after.trees && JSON.stringify(before.trees) !== JSON.stringify(after.trees)) {
  throw Error('Tree placement, picking order or appearance changed');
}
const metrics = (x, y, keys) => Object.fromEntries(keys.map(k => [k, [x[k], y[k]].join(' → ')]));
for (const run of [before, after]) run.startup.navigableMs ??= run.startup.firstMs;
console.table([metrics(before.startup, after.startup, ['navigableMs', 'dataMs', 'initMs', 'firstMs', 'calls', 'triangles'])]);
if (before.startup.programLinks != null && after.startup.programLinks != null) {
  console.table([metrics(before.startup, after.startup, ['drawMs', 'programLinks', 'bufferBytes', 'textureUploads'])]);
}
const rows = [];
for (const { name } of before.config.scenes) {
  const x = before.results[name], y = after.results[name];
  if (x.ratio !== y.ratio) throw Error('Pixel ratio changed for ' + name);
  const capture = async dir => PNG.sync.read(await readFile(join(dir, name + '.png')));
  const { changed, max, diff } = diffPixels(await capture(a), await capture(b));
  if (changed) {
    await writeFile(join(b, name + '.diff.png'), PNG.sync.write(diff));
    process.exitCode = 1;
  }
  rows.push({ name, ...metrics(x, y, ['fps', 'p95', 'cpuMs', 'calls', 'triangles',
    ...(x.shadowTriangles != null && y.shadowTriangles != null ? ['shadowTriangles'] : [])]), changed, max });
}
console.table(rows);
const reportPath = join(b, 'comparison.html');
await writeFile(reportPath, renderReport(a, b, before, after, rows));
console.log('Open', reportPath);
