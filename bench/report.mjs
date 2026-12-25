import { relative, sep } from 'node:path';

const escape = value => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;')
  .replaceAll('>', '&gt;').replaceAll('"', '&quot;');
const number = value => value.toLocaleString('en-US', { maximumFractionDigits: 2 });

function row(label, a, b) {
  const change = a ? (b / a - 1) * 100 : null;
  const delta = change == null ? '—' : (change > 0 ? '+' : '') + change.toFixed(1) + '%';
  return `<tr><th scope="row">${label}</th><td>${number(a)}</td><td>${number(b)}</td><td>${delta}</td></tr>`;
}

function metrics(a, b, labels) {
  const rows = Object.entries(labels).map(([key, label]) => row(label, a[key], b[key])).join('');
  return `<table><thead><tr><th>Metric</th><th>Before</th><th>After</th><th>Change</th></tr></thead><tbody>${rows}</tbody></table>`;
}

export function renderReport(a, b, before, after, rows) {
  const base = relative(b, a).split(sep).map(encodeURIComponent).join('/');
  const { viewport, frames } = before.config;
  const revision = r => escape(r.revision.slice(0, 8)) + (r.dirty ? ' (modified)' : '');
  const startup = run => ({ navigableMs: run.startup.firstMs, ...run.startup });
  const sections = rows.map(({ name, changed, max }) => {
    const file = encodeURIComponent(name);
    return `<section>
      <h2>${escape(name)}</h2>
      <p class="${changed ? 'warning' : 'ok'}">${changed ? number(changed) + ' changed pixels · maximum channel difference ' + max : 'Pixel-identical captures'}</p>
      <div class="pair">
        <figure><figcaption>Before</figcaption><a href="${base}/${file}.png"><img src="${base}/${file}.png" alt="Baseline view"></a></figure>
        <figure><figcaption>After</figcaption><a href="${file}.png"><img src="${file}.png" alt="Candidate view"></a></figure>
      </div>
      ${changed ? `<p><a href="${file}.diff.png">View highlighted differences</a></p>` : ''}
      ${metrics(before.results[name], after.results[name], {
        ...(before.results[name].shadowTriangles != null && after.results[name].shadowTriangles != null
          ? { shadowTriangles: 'Shadow triangles / frame' } : {}),
        triangles: 'Triangles / frame', calls: 'Draw calls / frame', fps: 'FPS',
        p95: 'p95 interval (ms)', cpuMs: 'Callback (ms)', over33ms: 'Frames over 33.3 ms',
      })}
    </section>`;
  }).join('');
  return `<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>Tel Aviv 3D performance</title>
    <style>
    body{font:16px/1.5 system-ui;color:#162634;background:#f2f6f8;margin:3vw auto;padding:0 4%;max-width:1080px}
    h1,h2,p{margin:0 0 .6rem}h2{text-transform:capitalize}header{padding:1rem 0}
    section{background:white;border:1px solid #d5e1e8;margin-bottom:1.5rem;padding:2vw;border-radius:12px}
    table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;text-align:right;font-size:clamp(12px,2vw,16px)}
    th,td{padding:.45rem .25rem;border-bottom:1px solid #e1e8ed}th:first-child{text-align:left}
    thead{color:#496270}figure{margin:0}figcaption{color:#496270;margin:.25rem 0}
    .pair{display:grid;grid-template-columns:1fr 1fr;gap:1vw;margin-bottom:1rem}img{width:100%;display:block}
    .warning{color:#9b4000}.ok{color:#007557}a{color:#095da1}
    </style><header><h1>Tel Aviv 3D performance</h1>
    <p>${revision(before)} → ${revision(after)} · ${viewport.width} × ${viewport.height} · ${frames} frames per view</p>
    <p>Chrome ${escape(before.browser)} · ${escape(before.gpu)}</p>
    <p>Local assets, simulated traffic, no live feeds. Select any capture to inspect it at full size.</p></header>
    <section><h2>Startup</h2>${metrics(startup(before), startup(after), {
      navigableMs: 'Map ready¹ (ms)', initMs: 'Full scene ready (ms)', firstMs: 'Full frame submitted (ms)',
      calls: 'First frame draw calls', triangles: 'First frame triangles',
      ...(before.startup.programLinks != null && after.startup.programLinks != null ? {
        drawMs: 'First draw submission (ms)', programLinks: 'Program links',
        bufferBytes: 'Buffer data (bytes)', textureUploads: '2D texture subimage calls',
      } : {}),
    })}<p>¹ The preview gets a paint opportunity. Older builds use full frame submission as a proxy.
      The separate interaction test checks rendered pan and zoom.</p></section>${sections}</html>`;
}
