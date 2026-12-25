// Run within the page, so the workload is independent of automation round trips.
// Keep the original deadlines when a blocked main thread delays a wheel event.
export function trackLoading(pinch = false) {
  const interval = 450;
  const frames = [], probes = [];
  let first, next, pending, cityMs, sign = 1, detailed = false;
  const stage = () => cityMs ? 'Finishing textures and street life' : document.getElementById('load-msg')?.textContent.replace(/ [0-9].*/, '') || 'Handoff';
  const frame = () => {
    if (detailed) return;
    frames.push({ ms: performance.now(), stage: stage() });
    requestAnimationFrame(frame);
  };
  function wheel() {
    if (detailed) return;
    if (pending) return; // Let the previous change reach a frame before reversing it.
    const now = performance.now();
    pending = { due: next, dispatched: now, stage: stage() };
    do { next += interval; } while (next <= now);
    const canvas = document.querySelector('#scene canvas');
    if (document.elementFromPoint(innerWidth / 2, innerHeight / 2) !== canvas) throw Error('Map obscured');
    canvas.dispatchEvent(new WheelEvent('wheel', { deltaY: sign * 80, clientX: innerWidth / 2,
      clientY: innerHeight / 2, bubbles: true, cancelable: true }));
    sign *= -1;
  }
  // Chrome may group both pointer moves in one frame. Count the first
  // changed render for each scheduled pinch. An undelivered move is missed.
  function observeTouch(e) {
    if (detailed || !first || !e.isTrusted || e.pointerType !== 'touch' || pending) return;
    if (e.timeStamp < next - 5) return;
    while (e.timeStamp >= next + interval - 5) next += interval;
    pending = { due: next, dispatched: e.timeStamp, received: performance.now(), stage: stage() };
    next += interval;
  }
  if (pinch) {
    addEventListener('pointerrawupdate', observeTouch, true);
    addEventListener('pointermove', observeTouch, true);
  }
  let previous;
  window.capturePose = (renderer, camera, controls, city, ready = true) => {
    const full = city && ready;
    if (!renderer.info.render.triangles || detailed) return;
    const distance = camera.position.distanceTo(controls.target);
    const changed = Math.abs(distance - previous) > 1;
    previous = distance;
    const probe = changed && pending;
    if (probe) probe.submitted ??= performance.now();
    detailed = full;
    requestAnimationFrame(() => {
      const ms = performance.now();
      if (city && !cityMs) cityMs = ms;
      if (!first) {
        if (full) throw Error('Missing preview');
        first = ms;
        frame();
        next = first + 100;
        if (pinch) window.beginPinch(performance.timeOrigin + next, interval);
        else setTimeout(wheel, 100);
      }
      if (probe && probe === pending) {
        probes.push({ ...probe, ms });
        pending = null;
        if (!detailed && !pinch) setTimeout(wheel, Math.max(0, next - performance.now()));
      }
      if (full) {
        frames.push({ ms, stage: 'Handoff' });
        window.loadingTrace = { input: pinch ? 'pinch' : 'wheel', first, cityMs, end: ms, frames, probes, interval, pending };
      }
    });
  };
}

export function loadingStats({ input = 'wheel', first, end, frames, probes, interval }) {
  if (probes.length < 5 || frames.length < 2) throw Error('Insufficient rendered input samples');
  const round = n => Math.round(n * 10) / 10;
  const stats = values => {
    values.sort((a, b) => a - b);
    const p = q => round(values[Math.ceil(values.length * q) - 1]);
    return { p50: p(.5), p95: p(.95), max: p(1) };
  };
  // Uniformly sample time, including periods when JS could not dispatch a probe.
  const waits = [];
  let over50 = 0, worst = 0;
  for (let i = 1; i < frames.length; ++i) {
    const gap = frames[i].ms - frames[i - 1].ms;
    over50 += Math.max(0, gap - 50);
    worst = Math.max(worst, gap);
  }
  for (let t = first, i = 0; t < end; t += 10) {
    while (frames[i].ms < t) ++i;
    waits.push(frames[i].ms - t);
  }
  const scheduled = Math.max(0, Math.ceil((end - first - 100) / interval));
  return { firstMs: round(first), detailedMs: round(end), rendered: probes.length,
    missed: scheduled - probes.length, [input + 'Ms']: stats(probes.map(p => p.ms - p.due)),
    frameWaitMs: stats(waits), blockedMs: round(over50), worstGapMs: round(worst) };
}
