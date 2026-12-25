import { trackLoading, loadingStats } from './loading.mjs';
import { observeMap, interact } from './interaction.mjs';
import { mobileServer } from './mobile-server.mjs';
import { chromium } from 'playwright';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { basename, resolve, join } from 'node:path';
import { execFileSync } from 'node:child_process';
import { parseArgs } from 'node:util';
import { scenes, measure, inventory, treeInventory } from './scenes.mjs';
import { summary } from './stats.mjs';

const { values } = parseArgs({ options: {
  out: { type: 'string' }, root: { type: 'string', default: '.' },
  frames: { type: 'string', default: '120' }, mobile: { type: 'boolean', default: false },
  loading: { type: 'boolean', default: false }, fallback: { type: 'boolean', default: false },
  interaction: { type: 'boolean', default: false }, network: { type: 'boolean', default: false },
  full: { type: 'boolean', default: false }, pinch: { type: 'boolean', default: false },
  warm: { type: 'boolean', default: false }, mbps: { type: 'string' }, latency: { type: 'string' },
  'no-tree-plan': { type: 'boolean', default: false },
  channel: { type: 'string', default: 'chrome' },
}});
if (values.full && !values.loading) throw Error('--full requires --loading');
if (values.loading && values.interaction) throw Error('Choose --loading or --interaction');
if (values.pinch && !(values.loading && values.mobile)) throw Error('--pinch requires --mobile --loading');
if (values.network && !(values.interaction || values.loading)) throw Error('--network requires --interaction or --loading');
if ((values.mbps || values.latency) && !values.network) throw Error('Use --network with --mbps or --latency');
if (values.warm && !(values.network && values.full && values.pinch)) throw Error('--warm requires --network --full --pinch');
const network = values.network ? { warm: values.warm, mbps: Number(values.mbps ?? 10), latencyMs: Number(values.latency ?? 50) } : null;
if (network && !(network.mbps > 0 && network.latencyMs >= 0 && Number.isFinite(network.mbps + network.latencyMs))) {
  throw Error('Invalid network profile');
}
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
  if (source.includes('const detailsReady = ')) {
    replace('detailsReady.catch(', 'detailsReady.then(() => { window.dataReady = performance.now(); }, () => {}); detailsReady.catch(');
  } else replace('prepareGrounds(D);', 'window.dataReady = performance.now(); prepareGrounds(D);');
  replace('loadMaterials(LOWQ, renderer).catch', 'window.materialsReady = loadMaterials(LOWQ, renderer); window.materialsReady.catch');
  replace('renderer.setAnimationLoop(frameLoop);', `
    renderer.info.autoReset = false;
    window.startup = { dataMs: window.dataReady, initMs: performance.now() };
    window.benchDraw = (fn, r) => {
      window.simTime += 1000 / 60;
      window.shadowTriangles = 0;
      r.info.reset();
      fn(window.simTime);
    };
    const shadowRender = renderer.shadowMap.render;
    renderer.shadowMap.render = function(...args) {
      const before = renderer.info.render.triangles;
      shadowRender.apply(this, args);
      window.shadowTriangles += renderer.info.render.triangles - before;
    };
    window.simTime = 0;
    lastT = 0;
    requestAnimationFrame(() => {
      // Count WebGL work left on the handoff frame. Remove the wrappers
      // before measuring sustained frame rates.
      const gl = renderer.getContext(), originals = {};
      const counts = { bufferBytes: 0, programLinks: 0, textureUploads: 0 };
      for (const key of ['bufferData', 'linkProgram', 'texSubImage2D']) {
        originals[key] = gl[key];
        gl[key] = function(...args) {
          if (key === 'bufferData') counts.bufferBytes += args[1]?.byteLength || 0;
          if (key === 'linkProgram') counts.programLinks++;
          if (key === 'texSubImage2D') counts.textureUploads++;
          return originals[key].apply(this, args);
        };
      }
      const t = performance.now();
      window.benchDraw(frameLoop, renderer);
      Object.assign(gl, originals);
      Object.assign(window.startup, counts);
      window.startup.navigableMs = performance.getEntriesByName('map-navigable')[0]?.startTime ?? performance.now();
      Object.assign(window.startup, { firstMs: performance.now(), drawMs: performance.now() - t,
        triangles: renderer.info.render.triangles, calls: renderer.info.render.calls });
    });
  `);
  // Only the visual animation clock is fixed. Actual frame timing and work budgets use real time.
  return source.replaceAll('performance.now() / 1000', '(window.simTime ?? 0) / 1000');
}

let server;
const browser = await chromium.launch({ headless: true, channel: values.channel, args: ['--enable-gpu'] });
try {
  const page = await browser.newPage({ viewport, deviceScaleFactor: 1, hasTouch: values.mobile,
    timezoneId: 'Asia/Jerusalem', locale: 'en-US', serviceWorkers: 'block' });
  const workers = [];
  page.on('worker', worker => workers.push(worker.url()));
  if (values.fallback) await page.addInitScript(() => { window.Worker = undefined; });
  page.on('requestfailed', r => {
    if (r.url().startsWith('http://localhost') || r.url().startsWith('http://127.0.0.1:') || r.url().includes('jsdelivr')) recordError(r.url());
  });
  const recordError = message => {
    console.error(message.slice(0, 400));
    if (!page.isClosed()) page.close().catch(() => {});
  };
  page.on('pageerror', e => recordError(e.stack || e.message));
  page.on('console', msg => {
    if (!values.fallback && msg.text().startsWith('Geometry worker unavailable')) recordError(msg.text());
    if (msg.text().startsWith('Graphics warm-up skipped')) recordError(msg.text());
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
  const source = await readFile(join(root, 'app.js'), 'utf8');
  if (values.interaction) await page.addInitScript(observeMap);
  let stopPinch, warming = values.warm;
  if (values.pinch) {
    const cdp = await page.context().newCDPSession(page);
    const x = viewport.width / 2, y = viewport.height / 2;
    let timer, stopped = false;
    const send = (radius, type) => cdp.send('Input.dispatchTouchEvent', {
      type, touchPoints: radius ? [x - radius, x + radius].map((x, id) => ({ id: id + 1, x, y })) : [],
    });
    // Keep the input clock outside the page so a busy main thread cannot
    // postpone input generation. Use the document's navigation time origin.
    await page.exposeFunction('beginPinch', async (due, interval) => {
      if (warming) return;
      await send(48, 'touchStart');
      let outward = true;
      function schedule() {
        if (stopped || page.isClosed()) return;
        timer = setTimeout(() => {
          send(outward ? 64 : 48, 'touchMove').catch(e => { if (!stopped) recordError(e.message); });
          outward = !outward;
          due += interval;
          schedule();
        }, Math.max(0, Math.ceil(due - Date.now())));
        timer.unref();
      }
      schedule();
    });
    stopPinch = async () => {
      stopped = true;
      clearTimeout(timer);
      await send(0, 'touchEnd');
    };
  }
  if (values.loading) await page.addInitScript(trackLoading, values.pinch ?? false);
  const hasPlan = source.includes('loadPlan(dataRelease)');
  const capture = values.full
    ? '  drawScene(); window.capturePose(renderer, camera, controls, true, !!(life && matU.uMOn.value));'
    : '  drawScene(); window.capturePose(renderer, camera, controls, true);';
  const app = values.interaction || values.loading
    ? source.replace('  drawScene();', capture)
    : instrument(source);
  const modules = new Set(['three.module.js', 'MapControls.js', 'OrbitControls.js', 'BufferGeometryUtils.js']);
  const transfers = [];
  function instrumentFile(path, data) {
    if ((values.interaction || values.loading) && path === 'preview.js') {
      return data.toString().replace('renderer.render(scene, camera);',
        'renderer.render(scene, camera); window.capturePose(renderer, camera, controls, false);');
    }
    if (path === 'tree-plan.bin' && values['no-tree-plan']) return null;
    if (path === 'life.js') return trafficScene;
    if (path === 'app.js') return app;
  }
  if (network || values.pinch) {
    server = await mobileServer({ root, network, transfers, instrument: instrumentFile, fail: recordError });
    // Playwright routing disables Chrome's HTTP cache. Only intercept
    // external services here, keeping native caching for the local origin.
    const session = await page.context().newCDPSession(page);
    session.on('Fetch.requestPaused', ({ requestId }) => {
      session.send('Fetch.failRequest', { requestId, errorReason: 'Failed' }).catch(() => {});
    });
    await session.send('Fetch.enable', { patterns: [{ urlPattern: 'https://*' }] });
  } else await page.context().route('**/*', async route => {
    const url = new URL(route.request().url());
    const path = url.pathname.slice(1) || 'index.html';
    if (path.includes('..') || !/^[\w./@-]+$/.test(path)) return route.abort();
    const three = url.origin === 'https://cdn.jsdelivr.net' && path.startsWith('npm/three@0.160.0/') && modules.has(basename(path));
    if (!three && url.origin !== 'http://localhost') return route.abort();
    const file = three ? resolve('node_modules/three', path.slice('npm/three@0.160.0/'.length)) : join(root, path);
    try {
      const body = instrumentFile(path, path === 'preview.js' ? await readFile(file) : null);
      if (body === null) return route.fulfill({ status: 204 });
      if (body) return route.fulfill({ body, contentType: 'text/javascript' });
      await route.fulfill({ path: file, headers: three ? { 'access-control-allow-origin': '*' } : {} });
    }
    catch (e) { recordError(e.message); await route.abort(); }
  });
  const url = (server?.origin ?? 'http://localhost') + '/#t=day&l=en';
  if (warming) {
    await page.goto(url, { waitUntil: 'commit' });
    await page.waitForFunction(() => window.loadingTrace, null, { timeout: 120000 });
    await page.goto('about:blank');
    workers.length = transfers.length = 0;
    warming = false;
  }
  await page.goto(url, { waitUntil: 'commit' });
  if (values.loading) {
    const trace = await (await page.waitForFunction(() => window.loadingTrace, null, { timeout: 120000 })).jsonValue();
    await stopPinch?.();
    const stats = loadingStats(trace);
    if (network) {
      stats.transferBytes = transfers.reduce((sum, item) => sum + item.bytes, 0);
      stats.minTransferMs = Math.round(stats.transferBytes * 8 / network.mbps / 1000);
    }
    if (values.full && !trace.cityMs) throw Error('Missing full-detail capture');
    console.log(stats);
    await writeFile(join(out, 'loading.json'), JSON.stringify({ revision: report.revision, dirty: report.dirty,
      viewport, browser: browser.version(), workers, fallback: values.fallback, full: values.full, network, transfers, stats, trace }, null, 2));
  } else if (values.interaction) {
    const { png, interaction } = await interact(page, values.mobile);
    await writeFile(join(out, 'interactive.png'), png);
    await writeFile(join(out, 'interaction.json'), JSON.stringify({
      revision: report.revision, dirty: report.dirty, viewport, network, browser: browser.version(), ...interaction,
    }, null, 2));
    console.log(interaction);
    if (interaction.usableMs >= 3000) process.exitCode = 1;
  } else {
    await page.waitForFunction(() => window.startup?.firstMs, null, { timeout: 120000, polling: 200 });
    console.log('Waiting for textures and street life');
    await page.waitForFunction(() => !!window.__city.life, null, { timeout: 30000 });
    report.browser = browser.version();
    report.workers = workers;
    report.fallback = values.fallback;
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
    report.trees = await page.evaluate(treeInventory);
    console.log('Scene totals', report.inventory, 'trees', report.trees?.count);
    await writeFile(join(out, 'report.json'), JSON.stringify(report, null, 2));
  }
  if (hasPlan) {
    const used = await page.evaluate(() => !!performance.getEntriesByName('map-tree-plan').length);
    if (used === values['no-tree-plan']) throw Error('Unexpected tree placement path');
  }
  if (source.includes('geometryPool(') && !values.fallback && !workers.some(url => url.includes('/geometry-worker.js'))) {
    throw Error('Geometry worker did not start');
  }
} finally {
  server?.close();
  await browser.close();
}
