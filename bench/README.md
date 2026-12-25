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
- On the first detailed draw, the runner also counts WebGL program links, bytes passed as typed arrays to `bufferData`, and `texSubImage2D` calls. These describe work left at handoff. They exclude earlier uploads, allocation-only calls, `bufferSubData` updates and driver-side copies. The runner restores the WebGL methods before measuring sustained FPS. Use `--loading` for the frame gap under input, including the paint opportunity.
- After the first frame and street assets load, each scenario gets 36 warmup frames, a timing anchor and 120 measured intervals by default. Use `--frames 240` for longer runs. Simulation advances by 1/60 s per frame so the camera path, animation and resolution are repeatable. Real wall time drives frame measurements. Adaptive resolution under real frame drops is outside this test.
- `report.json` includes the revision, renderer, raw intervals and counters. FPS uses total elapsed time. p50 and p95 are frame intervals in milliseconds. CPU time measures the frame callback, including any driver stalls. Draw calls and triangles are means across all passes, including shadows. Geometry and texture counts are Three.js allocations, not bytes.
- `shadowTriangles` counts the triangles submitted during Three.js shadow rendering each frame. This is a subset of the total triangle count. A scissor can reduce fragment work without changing that count. Comparisons show this metric when both runs recorded it.
- Compare several runs, alternating revisions. A steady 60 FPS can hide GPU savings at the refresh cap. Inspect the tail times and submitted work as well.
- Each PNG is the WebGL canvas at the end of the scene, outside the measured intervals. Comparison requires matching settings, GPU, browser and pixel ratio. It exits nonzero for any changed RGBA pixel and writes red-on-black difference PNGs next to the candidate. Repeat the baseline first to check determinism. Review any mismatches and check transitions and live traffic manually before release. These snapshots cover specific views, not every camera position.

The runner uses a separate random stream for cars so changing the number of Three.js objects cannot change traffic through UUID generation. After timing, it checks stop and signal instance positions against their lookup lists and counts all road and decoration triangles. The comparison rejects mismatched totals even if the missing objects were outside the screenshots.

Open `comparison.html` in the candidate directory for the metrics and side-by-side captures. Keep the two output directories in their relative locations so the report can load both sets of images. The report is local and does not contain the images inline.

See the [first optimization results](results.md) for measured savings, visual checks and trade-offs.

## Progressive loading

Run a separate browser session for the interaction budget. This leaves the fixed camera paths and pixel comparisons unchanged.

```sh
npm run bench -- --interaction --out .bench/drag
npm run bench -- --interaction --mobile --out .bench/pinch
npm run bench -- --interaction --network --out .bench/transfer
```

Add `--root /path/to/previous/checkout` for the baseline. The test still saves its results when the three-second budget is exceeded and exits with status 1. Each session writes `interaction.json` and an `interactive.png` screenshot taken after the timed gestures.

- `visibleMs` measures navigation to the first drawn map with an unobstructed canvas centre. The test waits for the next animation frame after submission to allow a paint. This is a browser timing proxy for display.
- `panMs` includes a mouse or one-finger drag moving the map target by over one metre. `usableMs` includes that drag followed by a wheel or two-finger pinch reducing camera distance by at least 1%. Both movements must appear in rendered poses. The test includes automation overhead.
- `detailedMs` uses the same observation for the detailed scene. When the preview appears, the test requires both gestures to complete there. The first detailed pose must preserve every camera and target coordinate within one centimetre.
- `--network` uses the [shared mobile link](#touch-zoom-on-a-mobile-connection) for the local interaction test.
- The regular fixed-camera report also records `navigableMs` from the preview's first paint opportunity. It uses full frame submission as a fallback for older builds. Use the interaction test to decide whether navigation meets the budget.

### Updating the preview

The static site serves the checked-in `preview/` directory. After changing the building, road, roof or tree surveys, their corrections or the places list, run `npm run build:preview` and `npm test`. Commit the updated tiles and index together. Each 2 km tile contains gzip-compressed JSON. Serve the bytes as ordinary binary files without assigning a gzip content encoding. The browser decompresses them with DecompressionStream.

The preview uses surveyed outlines, simplified façades and trees, street labels, and the existing ground texture. It fetches the closest tile first, then visible neighbours one at a time, retaining up to six tiles. A missing or corrupt first tile or unsupported decoder leaves startup to the detailed scene. A stalled preview stops holding up the full data requests after 1.5 seconds. The two scenes share the camera and controls. The preview releases its geometry, materials and textures after the first detailed draw.

See [progressive loading measurements](progressive.md) for the results and limitations.

## Responsiveness throughout loading

Run the current harness against both checkouts. The older checkout must have the interactive preview. Keep the browser, GPU, power state and viewport the same. Use a new output directory for every run. Add `--mobile` to both benchmark commands for the touch profile.

```sh
npm run bench -- --loading --root ../previous --out .bench/load-before
npm run bench -- --loading --out .bench/load-after
npm run bench:loading -- .bench/load-before --after .bench/load-after
```

Pass multiple directories on each side of `--after` to compare medians across runs. The first candidate directory receives a standalone `loading.html` with a timeline for each run. The raw `loading.json` includes timestamps, loading stages, worker URLs and counters.

- The test starts at the first visible preview. It sends a synthetic wheel input at the centre after 100 ms, then alternates direction every 450 ms through the first detailed render. By default the touch profile runs the same workload to isolate viewport and quality settings. Use `--interaction --mobile` separately for browser touch and pinch events.
- Each response runs from the scheduled deadline through a changed camera distance in a submitted frame and the next animation frame. This includes time spent waiting for the browser to dispatch the event. Paint timing is approximate. A blocked event loop skips overdue slots, and a pending zoom must render before the next reversal. The report counts skipped and unfinished slots separately from completed response percentiles.
- A separate animation-frame trace covers the entire interval including the final draw. Every 10 ms of elapsed time, the analysis estimates the wait to the next callback. It also sums the portion of each gap above 50 ms. Both measurements include time when no inputs could be sent. They can include GPU and scheduling delays. They are not CPU profiler measurements.
- The final gap ends at the first detailed frame's paint opportunity. The pre-handoff maximum excludes just that gap. The overview, close-up, pan and night pixel tests still run independently.
- The loading comparison counts all gaps of at least 100 ms and reports the longest gap that started during street furniture placement. Check each timeline for outliers even when the median count is zero.
- Use `--loading --fallback` on the candidate to disable Worker construction and run the same geometry code on the main thread. This keeps the new batching and scheduling policies in place. Normal benchmarks fail if the pool falls back unexpectedly or if the worker build launches no geometry workers.

See the [worker measurements](workers.md), [GPU staging results](gpu.md) and [street furniture and shadow benchmarks](street.md) for the measured changes and remaining stalls.

## Full detail and tree placement

Use the same harness on both checkouts. The full test keeps sending zoom inputs after the first city frame until the renderer has drawn with the surface maps and the street simulation has initialized. Timing ends at the next animation frame. This includes setup that previously ran after preview handoff. The comparison rejects mixed timing modes.

```sh
npm run bench -- --root /path/to/old-checkout --loading --full --out .bench/full-before
npm run bench -- --loading --full --out .bench/full-after
npm run bench:loading -- .bench/full-before --after .bench/full-after
```

Add `--mobile` to both browser runs for the touch profile. The tree stage and its longest gap use the progress label at the beginning of each animation interval. A stage boundary can shift by one frame. Loading gaps start at the first preview and include the last draw. Inspect the individual runs for the worst gap.

Fixed-camera tests also validate the tree picking links and fingerprint every tile's ordered tree records after timing. This checks position, type, scale, crown clearance, rotation, tint and the index in the picking mesh, including trees outside the camera paths. Compare the normal and fallback paths with the same baseline.

```sh
npm run bench -- --no-tree-plan --out .bench/no-plan
npm run bench:compare -- .bench/before .bench/no-plan
```

### Updating the placement asset

Run `npm run build:trees` after changing survey data or placement rules. The generator uses Chrome and local fixtures, disables the plan, and records the live calculations. Commit `tree-plan.bin` with its input changes. Run `npm run build:trees -- --check` to verify the decompressed bytes against a fresh build.

Change the data release in `app.js` when publishing new data, including JSON inputs. Bump the version in `tree-plan.mjs` for changes to placement logic, candidate order or binary format. The loader checks the version, release, binary survey fingerprint, counts and code ranges. With a missing or unusable asset the browser runs the original placement calculations. The fallback is slower.

See the [tree preparation measurements](trees.md) for results and limitations.

## Touch zoom on a mobile connection

Use the same harness for both checkouts. Run one browser at a time. Each output directory must be new.

```sh
npm run bench -- --mobile --loading --full --pinch --network --root ../previous --out .bench/pinch-before
npm run bench -- --mobile --loading --full --pinch --network --out .bench/pinch-after
npm run bench:loading -- .bench/pinch-before --after .bench/pinch-after
npm run bench -- --mobile --loading --full --pinch --network --mbps 50 --latency 30 --out .bench/fast
npm run bench -- --mobile --loading --full --pinch --network --warm --out .bench/repeat
```

- `--pinch` starts two touch points 96 CSS pixels apart. Chrome receives trusted two-finger moves alternating between 128 and 96 pixels. An external timer schedules the first move 100 ms after the preview and subsequent moves every 450 ms, even when page JavaScript is blocked. This tests repeated zoom steps during loading. It does not measure continuous gesture tracking or physical touchscreen latency.
- `loading.json` includes the deadline, browser timestamp, event receipt, first submitted frame with a camera distance change over one metre and the following animation frame. The response includes injection and queueing. Missed or unfinished moves are reported separately. With fewer than 20 responses the nearest-rank p95 is the maximum.
- `--network` adds 50 ms per request and shares 10 Mbit/s across active responses on a loopback HTTP server. Set `--mbps` and `--latency` to vary the link. Chrome loads the pinned Three.js modules from the same origin. The server gzips text and streams binary assets as stored. `transfers` records requested body sizes before benchmark instrumentation, excluding headers. `minTransferMs` estimates how long these bodies alone take at the configured bandwidth. Connection setup, mobile CPU/GPU limits, radio variability, packet loss and live data services are outside this model.
- `--warm` loads the full scene once without gestures and navigates away before measuring a fresh document in the same browser context. The fixture server gives static assets an hour of cache freshness. Check the measured bytes for cache misses. A deployed site's cache policy can differ.
- Run `--mobile --interaction --network` separately to check panning, pinch and camera continuity. Retain `--mobile --loading --full` for the historical wheel comparison. Loading comparisons reject different inputs, link settings and cache modes.

See [touch zoom measurements](zoom.md) for results.
