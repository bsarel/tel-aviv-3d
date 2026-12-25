export function summary(records) {
  const n = records.length;
  const mean = key => records.reduce((sum, r) => sum + r[key], 0) / n;
  const intervals = records.map(r => r.interval).sort((a, b) => a - b);
  const round = v => +v.toFixed(2);
  return {
    fps: round(1000 / mean('interval')),
    p50: round(intervals[Math.ceil(n * 0.5) - 1]),
    p95: round(intervals[Math.ceil(n * 0.95) - 1]),
    over33ms: intervals.filter(v => v > 1000 / 30).length,
    cpuMs: round(mean('cpu')),
    ...(records[0]?.shadowTriangles == null ? {} : { shadowTriangles: Math.round(mean('shadowTriangles')) }),
    calls: Math.round(mean('calls')), triangles: Math.round(mean('triangles')),
  };
}

export function diffPixels(a, b) {
  const { width, height } = a;
  if (width !== b.width || height !== b.height) throw Error('Image sizes differ');
  const data = Buffer.alloc(a.data.length);
  let changed = 0, max = 0;
  for (let i = 0; i < data.length; i += 4) {
    let delta = 0;
    for (let c = 0; c < 4; c++) delta = Math.max(delta, Math.abs(a.data[i + c] - b.data[i + c]));
    if (delta) changed++;
    max = Math.max(max, delta);
    data[i] = delta ? Math.min(255, 64 + delta * 4) : 0;
    data[i + 3] = 255;
  }
  return { changed, max, diff: { width, height, data } };
}
