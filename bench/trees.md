# Tree preparation and full map loading

The baseline is `3bd3685` and the candidate is `3b4d337`. Both ran under the same [browser harness](README.md#full-detail-and-tree-placement) in headless Chrome 159.0.8154.113 on an Apple M4 Pro with ANGLE Metal. Desktop used 1280 × 720 and the touch profile used 390 × 844 on the same computer, both at DPR 1. Local fixtures include the full city and its models. External feeds were disabled. These measurements exclude public network latency and do not predict performance on a physical phone.

## Loading with input

The full test starts at navigation and ends at the paint opportunity following the first city draw with surface maps and initialized street life. Earlier tests ended at city handoff. The distinction matters because traffic setup on the baseline could block the main thread after the map appeared.

Each row below summarizes three fresh browser runs. Timings are medians except for the maximum gap, which is the worst single interval across the three runs. The gap count is a total. Tree time is estimated from the progress label at each animation frame.

| Profile | Tree stage | Change | Full detail | Change | Maximum gap | Gaps ≥100 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Desktop | 3274 → 608 ms | 81.4% less time | 16.291 → 9.323 s | 42.8% less time | 3,405.3 → 75.9 ms | 17 → 0 |
| Touch | 3347 → 582 ms | 82.6% less time | 14.982 → 8.572 s | 42.8% less time | 635.9 → 74.9 ms | 6 → 0 |

The test dispatches alternating synthetic wheel inputs every 450 ms after the preview appears. Zoom p95 includes delayed dispatch and the wait for a changed camera pose to reach a paint opportunity. A pending input at the end counts as missed. Frame gaps are measured from the first visible preview through the full frame. The third desktop baseline had a long graphics stall and is included.

| Profile | Run | Preview ms | Tree ms | Tree max gap ms | City s | Full s | Worst gap ms | Zoom p95 ms | Rendered / missed |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Desktop | Before 1 | 273.6 | 3274 | 83.8 | 14.172 | 16.291 | 1396.0 | 151.1 | 33 / 3 |
| Desktop | Before 2 | 262.2 | 3193 | 72.6 | 13.890 | 16.118 | 1361.2 | 59.8 | 32 / 4 |
| Desktop | Before 3 | 549.8 | 3442 | 71.7 | 20.400 | 24.739 | 3405.3 | 990.8 | 40 / 14 |
| Desktop | After 1 | 260.9 | 621 | 62.1 | 9.437 | 9.478 | 75.9 | 46.4 | 21 / 0 |
| Desktop | After 2 | 258.6 | 532 | 20.0 | 9.266 | 9.323 | 71.6 | 44.1 | 20 / 0 |
| Desktop | After 3 | 262.1 | 608 | 61.9 | 9.311 | 9.311 | 66.8 | 34.9 | 20 / 0 |
| Touch | Before 1 | 168.6 | 3318 | 70.9 | 13.946 | 14.982 | 594.8 | 47.5 | 32 / 1 |
| Touch | Before 2 | 169.6 | 3347 | 72.4 | 13.868 | 14.796 | 531.5 | 44.2 | 31 / 2 |
| Touch | Before 3 | 200.7 | 3686 | 78.1 | 15.595 | 16.756 | 635.9 | 45.6 | 35 / 2 |
| Touch | After 1 | 178.0 | 582 | 68.4 | 8.662 | 8.662 | 68.4 | 46.0 | 19 / 0 |
| Touch | After 2 | 161.0 | 586 | 54.6 | 8.512 | 8.512 | 63.9 | 53.3 | 19 / 0 |
| Touch | After 3 | 162.4 | 555 | 61.9 | 8.572 | 8.572 | 74.9 | 68.7 | 19 / 0 |

All 118 scheduled inputs rendered on the candidate. The median of the three zoom p95s fell from 151.1 to 44.1 ms on desktop and rose from 45.6 to 53.3 ms on touch. The touch test uses a synthetic wheel while loading, so this statistic does not measure pinch latency. With only 19 touch probes per run, its p95 is the slowest completed probe.

## Close-ups and visual checks

The fixed camera suite runs separately, with 36 warm-up frames and 120 timed intervals per scene. Each comparison checks full-resolution RGBA values, pixel ratio, survey inventory and the fingerprint of all 323,104 trees. The fingerprint covers the ordered numeric attributes, including position, scales, rotation, tint and picking index. The runner also verifies that each mesh index points back to its tree.

| Profile | View | FPS before → after | Frame p95 before → after | Frames over 33 ms after | Changed pixels |
| --- | --- | ---: | ---: | ---: | ---: |
| Desktop | Overview | 60.02 → 60.00 | 17.2 → 17.1 ms | 0 | 0 |
| Desktop | Close | 60.00 → 60.00 | 17.2 → 17.1 ms | 0 | 0 |
| Desktop | Pan | 60.00 → 60.00 | 17.6 → 17.4 ms | 0 | 0 |
| Desktop | Night | 60.00 → 59.99 | 17.2 → 17.2 ms | 0 | 0 |
| Touch | Overview | 60.02 → 60.00 | 17.1 → 16.8 ms | 0 | 0 |
| Touch | Close | 60.00 → 60.00 | 16.7 → 16.8 ms | 0 | 0 |
| Touch | Pan | 60.00 → 60.00 | 16.7 → 16.8 ms | 0 | 0 |
| Touch | Night | 60.00 → 60.00 | 16.8 → 16.8 ms | 0 | 0 |

Draw calls, triangle counts and shadow triangle counts matched in all eight steady scenes. There was a small cost at the first city draw. Desktop submitted about 436 KiB of buffer data versus 140 bytes previously, and took 39.3 ms versus 37.0 ms. The additional work includes models that previously arrived later. The full test includes that work on both builds.

With both workers and the plan disabled (`--fallback --no-tree-plan`), the desktop tree fingerprint and all four captures still matched. The fixed-camera run submitted its first city frame at 11.20 s versus 9.02 s with acceleration. This fallback timing excludes the subsequent simulation and texture wait. A fresh `npm run build:trees -- --check` reproduced the placement bytes.

## What changed

- The 90,741-byte compressed plan stores the outcome of the kerb search for 325,355 survey records, crown fits, eligible traffic edges and lamp clearance decisions. The browser repeats the original offset arithmetic for 19,391 moves and retains the original tile order, seeded appearance and picking links. A missing or invalid file falls back to live calculations.
- The spatial searches prune distant roads and repeated kerb segments. Bridge preparation reuses elevations and avoids allocating vertex arrays for untouched surfaces. Workers start earlier, take the next available building tile and install completed tiles in survey order. The test machine used three workers on desktop and two in touch mode.
- Model requests and texture decoding start earlier. The main thread indexes routes and footpaths while a worker balances lamp brightness. Traffic, cycleway and streetscape setup yield between batches. The cycleway tests still populate furniture cells in their original order.
- Rendering resolution, detail thresholds, shadow settings and simulation density were held fixed. The end-to-end speedup includes all of these loading changes. The tree-stage column isolates the time spent in the tree phase, including work that still runs in the browser.

See [reproduction commands and asset maintenance](README.md#full-detail-and-tree-placement). Compare both builds with the same harness and use fresh output directories.
