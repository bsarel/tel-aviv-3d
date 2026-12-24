// Runs independently from fixed-camera screenshots, with the live animation loop.
// Observe only rendered poses. A controls event alone doesn't mean the map changed on screen.
export function observeMap() {
  window.poses = [];
  window.capturePose = (renderer, camera, controls, detailed) => {
    const { domElement, info } = renderer;
    const pose = {
      detailed, position: camera.position.toArray(), target: controls.target.toArray(),
      distance: camera.position.distanceTo(controls.target), submitted: performance.now(),
    };
    if (!info.render.triangles || document.elementFromPoint(innerWidth / 2, innerHeight / 2) !== domElement) return;
    // Allow the submitted frame an opportunity to paint before reporting it.
    requestAnimationFrame(() => window.poses.push({ ...pose, ms: performance.now() }));
  };
}

export async function interact(page, mobile) {
  const { width, height } = page.viewportSize();
  const x = width / 2, y = height / 2;
  const cdp = mobile && await page.context().newCDPSession(page);
  const touch = (type, ...xs) => cdp.send('Input.dispatchTouchEvent', {
    type, touchPoints: xs.map((x, id) => ({ x, y, id: id + 1 })),
  });
  const wait = async (predicate, arg) => (await page.waitForFunction(predicate, arg,
    { timeout: 120000 })).jsonValue();
  const initial = await wait(() => window.poses[0]);
  if (mobile) {
    await touch('touchStart', x);
    await touch('touchMove', x + 50);
    await touch('touchEnd');
  } else {
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x + 50, y);
    await page.mouse.up();
  }
  const pan = await wait(start => window.poses.find(p =>
    Math.hypot(p.target[0] - start.target[0], p.target[2] - start.target[2]) > 1), initial);
  if (mobile) {
    await touch('touchStart', x - 45, x + 45);
    await touch('touchMove', x - 65, x + 65);
    await touch('touchEnd');
  } else await page.mouse.wheel(0, -80);
  const zoom = await wait(pan => window.poses.find(p => p.ms > pan.ms && p.distance < pan.distance * .99), pan);
  if (!initial.detailed && zoom.detailed) throw Error('Gestures did not complete on the preview');
  const png = await page.screenshot();
  const full = await wait(() => window.poses.find(p => p.detailed));
  const drift = Math.max(...['position', 'target'].flatMap(k =>
    full[k].map((v, i) => Math.abs(v - zoom[k][i]))));
  if (!initial.detailed && drift > .01) throw Error('Camera jumped during handoff by ' + drift + ' m');
  const round = n => Math.round(n * 10) / 10;
  return { png, interaction: { preview: !initial.detailed, visibleMs: round(initial.ms),
    panMs: round(pan.ms), usableMs: round(zoom.ms), detailedMs: round(full.ms),
    driftMetres: initial.detailed ? null : drift } };
}
