# Browser benchmark

Use Node 20+ and Chrome. Run from the repository root on a quiet machine, with the same power and display settings. Each run creates a new directory. Nothing is sent to a server.

```sh
npm ci
npm test
npm run bench -- --out .bench/before
# Make a change, then measure it in a fresh Chrome process
npm run bench -- --out .bench/after
npm run bench:compare -- .bench/before .bench/after
```

To measure another local checkout with this same harness, add `--root /path/to/checkout`. For a machine without Chrome, use `npx playwright install chromium` and pass `--channel chromium` on every run. Add `--mobile` on both sides to exercise the touch/low-quality path at 390 × 844 on the same GPU. This does not emulate a phone's processor. Desktop uses 1280 × 720. Both use one device pixel per CSS pixel.

## Reading the results

- Chrome runs headless. Playwright serves repository files and the matching Three.js build locally. Live transit, external fonts, weather and aerial imagery are excluded. Local cars and pedestrians remain enabled. Startup includes local file delivery, decoding, city construction and shader work. It does not predict download time on GitHub Pages.
- `dataMs`, `initMs` and `firstMs` are times from navigation to data ready, scene setup complete and first render submission complete. `drawMs` is the time spent in the first frame callback. GPU execution and display may finish later.
- After the first frame and street assets load, each scenario gets 36 warmup frames, a timing anchor and 120 measured intervals by default. Use `--frames 240` for longer runs. Simulation advances by 1/60 s per frame so the camera path, animation and resolution are repeatable. Real wall time drives frame measurements. Adaptive resolution under real frame drops is outside this test.
- `report.json` includes the revision, renderer, raw intervals and counters. FPS uses total elapsed time. p50 and p95 are frame intervals in milliseconds. CPU time measures the frame callback, including any driver stalls. Draw calls and triangles are means across all passes, including shadows. Geometry and texture counts are Three.js allocations, not bytes.
- Compare several runs, alternating revisions. A steady 60 FPS can hide GPU savings at the refresh cap. Inspect the tail times and submitted work as well.
- Each PNG is the WebGL canvas at the end of the scene, outside the measured intervals. Comparison requires matching settings, GPU, browser and pixel ratio. It exits nonzero for any changed RGBA pixel and writes red-on-black difference PNGs next to the candidate. Repeat the baseline first to check determinism. Review any mismatches and check transitions and live traffic manually before release. These snapshots cover specific views, not every camera position.

The runner uses a separate random stream for cars so changing the number of Three.js objects cannot change traffic through UUID generation. After timing, it checks stop and signal instance positions against their lookup lists and counts all road and decoration triangles. The comparison rejects mismatched totals even if the missing objects were outside the screenshots.

Open `comparison.html` in the candidate directory for the metrics and side-by-side captures. Keep the two output directories in their relative locations so the report can load both sets of images. The report is local and does not contain the images inline.

See the [first optimization results](results.md) for measured savings, visual checks and trade-offs.
