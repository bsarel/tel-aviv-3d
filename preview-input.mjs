// MapControls listens for pointermove, which browsers can hold until the
// next frame. During preview use the earlier touch sample when available.
// Keep pointer capture and all camera math in MapControls. The normal move
// path remains available for pens, mice and browsers without raw events.
export function previewInput(canvas, active) {
  if (!('onpointerrawupdate' in canvas)) return canvas;
  let move;
  const latest = new Map();
  function raw(e) {
    if (!active() || e.pointerType !== 'touch') return;
    latest.set(e.pointerId, e.timeStamp);
    move(e);
  }
  function normal(e) {
    if (e.pointerType === 'touch' && e.timeStamp <= latest.get(e.pointerId)) return;
    move(e);
  }
  return {
    style: canvas.style,
    get clientWidth() { return canvas.clientWidth; },
    get clientHeight() { return canvas.clientHeight; },
    getBoundingClientRect: () => canvas.getBoundingClientRect(),
    setPointerCapture: id => canvas.setPointerCapture(id),
    releasePointerCapture: id => canvas.releasePointerCapture(id),
    addEventListener(type, fn, options) {
      if (type !== 'pointermove') return canvas.addEventListener(type, fn, options);
      move = fn;
      if (active()) canvas.addEventListener('pointerrawupdate', raw);
      canvas.addEventListener(type, normal);
    },
    removeEventListener(type, fn, options) {
      if (type !== 'pointermove') return canvas.removeEventListener(type, fn, options);
      latest.clear();
      canvas.removeEventListener('pointerrawupdate', raw);
      canvas.removeEventListener(type, normal);
    },
  };
}
