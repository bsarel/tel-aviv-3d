# Street furniture and close-up shadows

## Rendering changes

- The loader gives the browser a chance to handle input between batches of stops, signals, fences, roundabouts, medians, bridge piers and landmarks. Bridge lamp placement checks nearby 12 m grid cells and indexes each new mast immediately. This preserves the original exclusion distance and placement order while avoiding a scan of the whole lamp survey for each candidate.
- Within 420 m of the target, the renderer filters rigid instances such as street furniture, façade fittings and parked cars alongside trees. Large road, marking and pitched roof layers use 200 m cells. Each cell includes the full bounds of every triangle it owns. Drawing selected runs in source order preserves overlapping road surfaces. Original indices, matrices and colours are restored before picking or simulation.
- The renderer projects the camera frustum into the sun's shadow map. It limits writes to a rectangle around visible receivers and rejects casters outside the projected hull. The bounds include the normal bias, filter samples and an extra 6 m guard for casters. Off-screen objects can still cast visible shadows. The map updates every frame at the original 4096² desktop and 2048² touch resolutions.
- The GPU preparation pass stages parent road meshes separately from their lower beach surfaces. It also prepares textures injected by shader hooks and warms representative depth materials with zero-length draws. The uniform lookup uses Three.js r160 internals and should be checked on upgrades.

The renderer trades some memory for less work on the GPU. Filtered instances and triangle indices use reusable buffers in addition to the original arrays. Crossing a cell boundary can require sorting and uploading new indices. The loader also spends time building the spatial index and yielding to the preview.

## How to reproduce

Compare the [previous GPU build](gpu.md) at `b90ffe9` with this change using the [browser suite](README.md). Run both checkouts with the same harness, using `--root` to select the baseline. Use fresh output directories on each repetition. Run each profile separately.

```sh
npm test
npm run bench -- --root ../before --out .bench/base
npm run bench -- --out .bench/current
npm run bench:compare -- .bench/base .bench/current
npm run bench -- --loading --root ../before --out .bench/load-base
npm run bench -- --loading --out .bench/load-current
npm run bench:loading -- .bench/load-base --after .bench/load-current
```

Add `--mobile` to both benchmark runs for touch. Isolated Chrome 159.0.8154.113 profiles used ANGLE Metal on one Apple M4 Pro at DPR 1, with 1280 × 720 desktop and 390 × 844 touch viewports. The touch profile uses the same desktop GPU. Tests used local assets and seeded street traffic, with external imagery, weather and live feeds disabled.

## Rendering results

Desktop medians from four runs at `b90ffe9` and three with the final changes in `2398dbd`. Each scene had 36 warm-up frames and 120 measured intervals per run. Counts are millions of submitted triangles per frame. The shadow column is included in the total. The last baseline run and all final runs recorded the separate shadow counter.

| View | FPS before → after | p95 interval (ms) | Total triangles (M) | Shadow triangles (M) |
| --- | ---: | ---: | ---: | ---: |
| Overview | 60.00 → 60.01 | 17.00 → 18.50 | 9.42 → 9.42 | 3.90 → 3.90 |
| Street, day | 54.27 → 59.96 | 19.90 → 18.40 | 11.19 → 7.45 | 3.70 → 2.61 |
| Pan | 59.76 → 59.51 | 17.55 → 18.50 | 9.59 → 7.24 | 3.34 → 2.82 |
| Street, night | 51.78 → 59.98 | 20.65 → 18.30 | 10.96 → 7.10 | 3.92 → 2.73 |

The three daytime close-ups averaged 59.94, 60.02 and 59.96 FPS. Nighttime averaged 60.00, 59.98 and 59.95. The longest of the 720 measured close-up intervals was 18.7 ms. Average throughput reached the 60 Hz target within timing noise, with some frames over the 16.7 ms budget. The overview and pan had slower p95 intervals. A pan frame reached 33.2 ms.

Close-ups submitted 33.4% fewer triangles by day and 35.2% fewer at night. The corresponding shadow reductions were 29.4% and 30.4%. Desktop median CPU callback time went from 5.29 to 5.39 ms by day and 5.30 to 5.69 ms at night. First detailed draw submission fell from 104.45 to 39.9 ms. Typed-array uploads through `bufferData` on that draw dropped from 23,173,112 to 140 bytes. The loader staged this work earlier.

The single touch comparison held 60.00 FPS by day and 60.03 at night after the change, with 5.58 → 3.69 million and 5.73 → 3.82 million triangles respectively. First detailed submission went from 125.3 to 32.5 ms.

## Visual checks

All four desktop controls matched. Against those controls and a separate touch baseline, all 16 final screenshot comparisons had zero changed RGBA pixels. Each run covered the overview, daytime close-up, end of the pan and nighttime close-up. An earlier, tighter shadow bound changed one pixel in two views, so the final version keeps the additional caster margin. The comparison threshold stayed at zero.

Pixel ratio and city inventories matched within each profile, including 2,284 stops, 1,125 signals and 1,191,731 road triangles. Tests also checked stop and signal picking metadata, triangle order, road crossings, off-camera casters, cache reuse and restoration after interrupted draws. These checks cover specific camera poses and lighting conditions. They cannot rule out differences at other viewpoints or in live traffic.

## Loading under input

Three fresh runs per build and profile, measured separately from steady-state FPS. The test alternates wheel zooms every 450 ms from the first visible preview through the paint opportunity after the first detailed frame. The touch profile uses the same input schedule. Animation callbacks approximate paint opportunities. Zoom percentiles cover completed inputs only.

| Median across runs | Desktop before → after | Touch before → after |
| --- | ---: | ---: |
| Longest street furniture gap | 268.4 → 72.5 ms | 266.4 → 75.0 ms |
| Longest gap anywhere | 268.4 → 75.0 ms | 266.4 → 82.1 ms |
| Gaps of at least 100 ms per run | 18 → 0 | 17 → 0 |
| Gap to the detailed frame | 89.4 → 50.3 ms | 134.7 → 37.1 ms |
| Time beyond 50 ms per frame, summed | 2.32 → 0.24 s | 2.16 → 0.18 s |
| Wait for next animation frame, p95 | 124.1 → 35.3 ms | 125.3 → 34.1 ms |
| Completed zoom, p50 | 24.6 → 31.6 ms | 21.2 → 30.8 ms |
| Completed zoom, p95 | 122.2 → 49.4 ms | 121.2 → 33.3 ms |
| Navigation to detailed map | 14.52 → 14.93 s | 14.11 → 14.60 s |

The baseline had 105 gaps of at least 100 ms across six runs. The final version had none. The longest gaps were 72.6, 75.0 and 83.7 ms on desktop and 75.0, 83.8 and 82.1 ms on touch. Five of the six maxima started during tree planting. This limit applies to the measured period after the preview appears.

The final version completed 194 of 196 scheduled zoom inputs. The last slot in one desktop run and one touch run fell within 51 ms of the end and did not finish. All 190 baseline inputs completed. The typical zoom took 7–10 ms longer even as the slowest responses improved substantially. Full detail arrived about 0.4–0.5 s later under repeated input.

Separate `--interaction` checks used browser-driven drag and wheel events on desktop and drag and pinch on touch. Measured from navigation, both gestures had visibly changed the map by 624 ms on desktop and 525 ms on touch. Camera drift at the handoff was below 0.01 m in both checks.
