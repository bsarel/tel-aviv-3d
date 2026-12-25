import { readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

const args = process.argv.slice(2), split = args.indexOf('--after');
if (split < 1 || split === args.length - 1) throw Error('Supply baseline directories, --after, then candidate directories');
const dirs = args.filter(d => d !== '--after');
const runs = await Promise.all(dirs.map(async dir =>
  JSON.parse(await readFile(join(dir, 'loading.json'), 'utf8'))));
const { browser, viewport } = runs[0];
const input = runs[0].trace.input ?? 'wheel';
for (const run of runs) {
  if (run.browser !== browser || JSON.stringify(run.viewport) !== JSON.stringify(viewport) ||
      (run.trace.input ?? 'wheel') !== input || JSON.stringify(run.network ?? null) !== JSON.stringify(runs[0].network ?? null) ||
      run.trace.interval !== runs[0].trace.interval || !!run.full !== !!runs[0].full) throw Error('Mismatched browser, viewport, network or input schedule');
}

const before = runs.slice(0, split), after = runs.slice(split);
const median = values => {
  values.sort((a,b) => a - b);
  const i = Math.floor(values.length / 2);
  return (values[i] + values[values.length - 1 - i]) / 2;
};
const metrics = {
  'Zoom response p50 (ms)': s => s[input + 'Ms'].p50,
  'Zoom response p95 (ms)': s => s[input + 'Ms'].p95,
  'Skipped or unfinished inputs': s => s.missed,
  'Time beyond 50 ms per frame (ms)': s => s.blockedMs,
  'Wait for next frame p95 (ms)': s => s.frameWaitMs.p95,
  'Frame gaps of 100 ms or longer': (_, { frames }) =>
    frames.slice(1).filter((f, i) => f.ms - frames[i].ms >= 100).length,
  'Tree preparation (ms)': (_, { frames }) =>
    frames.slice(1).reduce((t, f, i) => t + (frames[i].stage.startsWith('Planting trees') ? f.ms - frames[i].ms : 0), 0),
  'Longest tree gap (ms)': (_, { frames }) =>
    Math.max(0, ...frames.slice(1).map((f, i) => frames[i].stage.startsWith('Planting trees') ? f.ms - frames[i].ms : 0)),
  'Longest street furniture gap (ms)': (_, { frames }) =>
    Math.max(0, ...frames.slice(1).map((f, i) => frames[i].stage.startsWith('Placing street furniture') ? f.ms - frames[i].ms : 0)),
  'Longest gap excluding final interval (ms)': (_, { frames }) =>
    Math.max(...frames.slice(1, -1).map((f, i) => f.ms - frames[i].ms)),
  'Final gap to detailed frame (ms)': (_, { frames }) => frames.at(-1).ms - frames.at(-2).ms,
  'Longest frame gap overall (ms)': s => s.worstGapMs,
  ...(runs[0].full ? {
    'City handoff (s)': (_, trace) => trace.cityMs / 1000,
    'City with materials and street life (s)': s => s.detailedMs / 1000,
  } : { 'Detailed map (s)': s => s.detailedMs / 1000 }),
};
const rows = Object.entries(metrics).map(([name, value]) => {
  const [a,b] = [before, after].map(group => median(group.map(r => value(r.stats, r.trace))));
  return { name, before: +a.toFixed(2), after: +b.toFixed(2), change: a ? ((b / a - 1)*100).toFixed(1) + '%' : '—' };
});
// Short runs often have fewer than twenty completed inputs, so their
// nearest-rank p95 is the maximum. Keep that series and show all probes too.
function pooled(group) {
  const values = group.flatMap(r => r.trace.probes.map(p => p.ms - p.due)).sort((a, b) => a - b);
  return {
    responses: values.length,
    missed: group.reduce((total, r) => total + r.stats.missed, 0),
    p95: +values[Math.ceil(.95 * values.length) - 1].toFixed(1),
    maxGap: Math.max(...group.map(r => r.stats.worstGapMs)),
  };
}
const totals = { Before: pooled(before), After: pooled(after) };
console.table(rows);
console.table(totals);
const escape = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const seconds = ms => (ms / 1000).toFixed(2) + ' s';
const scale = Math.ceil(Math.max(...runs.map(r => r.trace.end)) / 1000);
function timeline({ trace, stats }, i) {
  const width = ms => 1000 * ms / (scale * 1000);
  const marks = [];
  for (let j = 1; j < trace.frames.length; j++) {
    const prev = trace.frames[j - 1], gap = trace.frames[j].ms - prev.ms;
    if (gap <= 50) continue;
    marks.push(`<rect x="${width(prev.ms + 50)}" width="${width(gap - 50)}" height="23" fill="#bc4a2c">
      <title>${seconds(prev.ms)} · ${escape(prev.stage)} · ${Math.round(gap)} ms gap</title></rect>`);
  }
  for (const p of trace.probes) {
    const latency = p.ms - p.due;
    marks.push(`<rect y="30" x="${width(p.due)}" width="${Math.max(1, width(latency))}" height="14" fill="#076997">
      <title>${seconds(p.due)} · ${escape(p.stage)} · ${Math.round(latency)} ms to zoom</title></rect>`);
  }
  if (runs[i].full) {
    const x = width(trace.cityMs);
    marks.push(`<line x1="${x}" x2="${x}" y1="0" y2="46" stroke="#50328a" stroke-width="2">
      <title>First city frame · ${seconds(trace.cityMs)}</title></line>`);
  }
  return `<p>${i < split ? 'Before' : 'After'} · ${seconds(trace.end)} to detail · ${stats.rendered} rendered · ${stats.missed} missed</p>
    <svg viewBox="0 0 1000 48" width="100%" role="img" aria-label="Browser frame gaps and zoom response times">
    <rect x="${width(trace.first)}" width="${width(trace.end - trace.first)}" height="47" fill="#edf1f3"/>${marks.join('')}</svg>`;
}
const html = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Map responsiveness during loading</title><style>
body{font:16px/1.5 system-ui;color:#143042;max-width:980px;margin:4vw auto;padding:0 4vw}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;text-align:right}
th,td{border-bottom:1px solid #dae3ea;padding:7px}th:first-child,td:first-child{text-align:left}
h1,h2{line-height:1.15}h2{margin-top:2em}svg{display:block}p{margin-bottom:.45rem}
</style><h1>Map responsiveness during loading</h1>
<p>Chrome ${escape(browser)} · ${escape(viewport.width)} × ${escape(viewport.height)} · medians of per-run measurements</p>
<table><thead><tr><th>Metric</th><th>Before</th><th>After</th><th>Change</th></tr></thead><tbody>
${rows.map(r => '<tr>' + Object.values(r).map(v => '<td>' + escape(v) + '</td>').join('') + '</tr>').join('')}
</tbody></table>
<h2>All runs combined</h2>
<table><thead><tr><th>Group</th><th>Responses</th><th>Missed</th><th>Pooled zoom p95 (ms)</th><th>Worst gap (ms)</th></tr></thead>
<tbody>${Object.entries(totals).map(([name, t]) => '<tr><td>' + name + '</td><td>' + t.responses + '</td><td>' +
  t.missed + '</td><td>' + t.p95 + '</td><td>' + t.maxGap + '</td></tr>').join('')}</tbody></table>
<h2>From navigation through the last measured draw</h2>
<p>Each row spans 0–${scale} seconds. Grey covers the first preview through the detailed frame.
<b style="color:#bc4a2c">Orange</b> shows the portion of each frame gap beyond 50 ms.
<b style="color:#076997">Blue</b> shows scheduled zoom inputs through their rendered response. ${runs[0].full ? 'The purple line marks the first city frame. Timing continues through textures and street life.' : ''} Hover for details.</p>
${runs.map(timeline).join('')}
<p>Alternating ${input === 'pinch' ? 'two-finger pinch moves' : 'synthetic wheel events'} every ${Number(runs[0].trace.interval)} ms. ${runs[0].network ? runs[0].network.mbps + ' Mbit/s shared, ' + runs[0].network.latencyMs + ' ms request latency, ' + (runs[0].network.warm ? 'repeat visit.' : 'cold cache.') : 'Local fixtures.'} Zoom percentiles cover completed inputs.
The frame wait samples every 10 ms and includes stalls that prevented input dispatch. Timing uses animation frames as a paint proxy.</p></html>`;
const file = join(dirs[split], 'loading.html');
await writeFile(file, html);
console.log('Open', file);
