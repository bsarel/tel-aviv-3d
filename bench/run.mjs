import { chromium } from 'playwright';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { basename, resolve, join } from 'node:path';
import { execFileSync } from 'node:child_process';
import { parseArgs } from 'node:util';
import { scenes, measure, inventory } from './scenes.mjs';
import { summary } from './stats.mjs';

const { values } = parseArgs({ options: {
  out: { type: 'string' }, root: { type: 'string', default: '.' },
  frames: { type: 'string', default: '120' }, mobile: { type: 'boolean', default: false },
  channel: { type: 'string', default: 'chrome' },
}});
if (!values.out) throw Error('Supply --out .bench/baseline or another new directory');
const frames = Number(values.frames);
if (!Number.isInteger(frames) || frames < 10) throw Error('Need at least 10 frames');
const root = resolve(values.root), out = resolve(values.out);
await mkdir(resolve(out, '..'), { recursive: true });
await mkdir(out);
const viewport = values.mobile ? { width: 390, height: 844 } : { width: 1280, height: 720 };
const config = { trafficSeed: 42, scenes, frames, warmup: 36, viewport, deviceScaleFactor: 1 };
const git = (...args) => execFileSync('git', args, { cwd: root, encoding: 'utf8' }).trim();
const report = { revision: git('rev-parse', 'HEAD'), dirty: !!git('status', '--porcelain', '--untracked-files=no'),
  config, results: {} };

// Instrument only the copy served to the test. The application ships no benchmark code.
function instrument(source) {
  function replace(token, value) {
    if (source.split(token).length !== 2) throw Error('Missing or ambiguous benchmark hook: ' + token);
    source = source.replace(token, () => value);
  }
  replace('prepareGrounds(D);', 'window.dataReady = performance.now(); prepareGrounds(D);');
  replace('loadMaterials(LOWQ, renderer).catch', 'window.materialsReady = loadMaterials(LOWQ, renderer); window.materialsReady.catch');
  replace('renderer.setAnimationLoop(frameLoop);', `
    renderer.info.autoReset = false;
    window.startup = { dataMs: window.dataReady, initMs: performance.now() };
    window.benchDraw = (fn, r) => {
      window.simTime += 1000 / 60;
      r.info.reset();
      fn(window.simTime);
    };
    window.simTime = 0;
    lastT = 0;
    requestAnimationFrame(() => {
      const t = performance.now();
      window.benchDraw(frameLoop, renderer);
      Object.assign(window.startup, { firstMs: performance.now(), drawMs: performance.now() - t,
        triangles: renderer.info.render.triangles, calls: renderer.info.render.calls });
    });
  `);
  // Only the visual animation clock is fixed. Actual frame timing and work budgets use real time.
  return source.replaceAll('performance.now() / 1000', '(window.simTime ?? 0) / 1000');
}

const browser = await chromium.launch({ headless: true, channel: values.channel, args: ['--enable-gpu'] });
try {
  const page = await browser.newPage({ viewport, deviceScaleFactor: 1, hasTouch: values.mobile,
    timezoneId: 'Asia/Jerusalem', locale: 'en-US', serviceWorkers: 'block' });
  page.on('requestfailed', r => {
    if (r.url().startsWith('http://localhost') || r.url().includes('jsdelivr')) recordError(r.url());
  });
  const recordError = message => {
    console.error(message.slice(0, 400));
    if (!page.isClosed()) page.close().catch(() => {});
  };
  page.on('pageerror', e => recordError(e.message));
  page.on('console', msg => {
    if (msg.text().startsWith('Stage')) console.log(msg.text());
    if (msg.text().startsWith('street life') || (msg.type() === 'error' && !msg.text().includes('net::ERR_FAILED'))) recordError(msg.text());
  });
  await page.addInitScript(trafficSeed => {
    new MutationObserver(() => {
      const msg = document.getElementById('load-msg')?.textContent;
      if (msg && msg !== window.lastStage && !msg.includes('%') && !msg.startsWith('Loading data')) {
        window.lastStage = msg;
        console.log('Stage', msg);
      }
    }).observe(document, { childList: true, subtree: true });
    let seed = 91;
    Math.random = () => ((seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296);
    // Three.js consumes random numbers to create UUIDs for every mesh.
    // Adding batches must not reshuffle the fleet.
    window.trafficRandom = () => ((trafficSeed = (Math.imul(1664525, trafficSeed) + 1013904223) >>> 0) / 4294967296);
    Date.now = () => 1798106400000 + (window.simTime || 0);
  }, config.trafficSeed);
  const life = await readFile(join(root, 'life.js'), 'utf8');
  if (!life.includes('createTraffic({ ...X,')) throw Error('Missing traffic hook');
  const trafficScene = life.replace('createTraffic({ ...X,', 'createTraffic({ ...X, rnd: window.trafficRandom,');
  const app = instrument(await readFile(join(root, 'app.js'), 'utf8'));
  const modules = new Set(['three.module.js', 'MapControls.js', 'OrbitControls.js', 'BufferGeometryUtils.js']);
  await page.route('**/*', async route => {
    const url = new URL(route.request().url());
    const path = url.pathname.slice(1) || 'index.html';
    if (path.includes('..') || !/^[\w./@-]+$/.test(path)) return route.abort();
    if (url.origin === 'https://cdn.jsdelivr.net' && path.startsWith('npm/three@0.160.0/') && modules.has(basename(path))) {
      return route.fulfill({ path: resolve('node_modules/three', path.slice('npm/three@0.160.0/'.length)),
        headers: { 'access-control-allow-origin': '*' } });
    }
    if (url.origin !== 'http://localhost') return route.abort();
    if (path === 'life.js') return route.fulfill({ body: trafficScene, contentType: 'text/javascript' });
    if (path === 'app.js') return route.fulfill({ body: app, contentType: 'text/javascript' });
    try { await route.fulfill({ path: join(root, path) }); }
    catch (e) { recordError(e.message); await route.abort(); }
  });
  await page.goto('http://localhost/#t=day&l=en', { waitUntil: 'commit' });
  await page.waitForFunction(() => window.startup?.firstMs, null, { timeout: 120000, polling: 200 });
  console.log('Waiting for textures and street life');
  await page.waitForFunction(() => !!window.__city.life, null, { timeout: 30000 });
  report.browser = browser.version();
  Object.assign(report, await page.evaluate(async () => {
    await window.materialsReady;
    const gl = window.__city.renderer.getContext(), ext = gl.getExtension('WEBGL_debug_renderer_info');
    return { startup: window.startup, gpu: gl.getParameter(ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER) };
  }));
  for (const k of Object.keys(report.startup)) report.startup[k] = +report.startup[k].toFixed(1);
  console.log(report.gpu, report.startup);
  for (const scene of scenes) {
    const { records, png, ...stats } = await page.evaluate(measure, { scene, frames, warmup: config.warmup });
    await writeFile(join(out, scene.name + '.png'), Buffer.from(png, 'base64'));
    report.results[scene.name] = { ...stats, ...summary(records), records };
    console.log(scene.name, summary(records));
  }
  report.inventory = await page.evaluate(inventory);
  console.log('Scene totals', report.inventory);
  await writeFile(join(out, 'report.json'), JSON.stringify(report, null, 2));
} finally {
  await browser.close();
}
