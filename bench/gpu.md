# Close-up rendering and GPU preparation

## What changed

- Close to the street, a tree tile can cover much more than the screen. The renderer now tests individual tree bounds against both the camera and the directional light's shadow volume. The bounds include wind motion. Trees that could affect either pass keep their original models, colours and order. The draw uses temporary instance attributes, leaving the original lists intact for picking and distance-based model changes.
- The preview and the detailed scene share the municipal aerial texture. Station elevations and stadium geometry are finalized before uploading. The preview remains interactive while the renderer compiles material variants against the real scene lights and initializes textures.
- The upload pass uses a 1 × 1 offscreen target and zero-length draws. Three.js r160 binds geometry and instance buffers even for those draws. The loader yields between batches targeting 8 MiB or 48 objects. A single large geometry or texture can exceed the budget. The normal first draw handles remaining resources, including newly visible meshes if the camera moved.
- Desktop uses the linear output path for postprocessing. Touch compiles for direct canvas output and uses a basic material for offscreen buffer binding. The warm-up restores the render target, culling, shadow updates and draw ranges before yielding. A failed warm-up falls back to ordinary rendering and fails the benchmark.

## Method

The comparison uses the [worker build](workers.md) at `2826d82` and the changes in `d931da3`. The [browser suite](README.md) ran in isolated headless Chrome 159 profiles using the same Apple M4 Pro and ANGLE Metal renderer at DPR 1. Desktop used 1280 × 720. The 390 × 844 touch profile used the same GPU. Files were served locally with seeded traffic, live feeds disabled and no network throttling. These measurements cover the tested views and device.

Each fixed view has 36 warm-up frames and 120 measured intervals. The loading test runs separately with scheduled zoom inputs every 450 ms from the first preview. It records animation callbacks through the paint opportunity after the first detailed draw. First-draw submission time and the final frame gap come from different workloads. Neither measures physical display latency.

## Responsiveness while loading

Medians of three fresh runs per build and profile, before → after. These baseline measurements differ from the earlier worker benchmark. Use the within-session comparisons below.

| Metric | Desktop | Touch |
| --- | ---: | ---: |
| Final gap to detailed frame | 1105 → 86 ms | 918 → 121 ms |
| Longest gap anywhere during loading | 1105 → 263 ms | 918 → 261 ms |
| Wait for next animation frame, p95 | 396 → 125 ms | 247 → 118 ms |
| Time beyond 50 ms per frame, summed | 3.43 → 2.32 s | 3.26 → 2.11 s |
| Completed zoom response, p50 | 31.9 → 22.0 ms | 30.7 → 31.1 ms |
| Completed zoom response, p95 | 115.4 → 82.6 ms | 147.3 → 113.5 ms |
| Missed or unfinished zooms | 3 → 1 | 2 → 0 |
| Navigation to detailed map | 15.00 → 13.93 s | 15.38 → 14.03 s |

The final gap shrank by 92% on desktop and 87% on touch. Across the six candidate traces, the largest gap that started during graphics preparation before the final frame was 110 ms. Each trace's longest pause occurred earlier, during the street furniture stage. The preview accepts input throughout, though frame delivery still occasionally stalls. Overall load times vary with local conditions.

## Steady-state rendering

Medians of three desktop runs, before → after. Triangles include the shadow pass.

| View | FPS | p95 interval (ms) | Triangles/frame (millions) |
| --- | ---: | ---: | ---: |
| Overview | 60.02 → 60.00 | 18.3 → 17.3 | 9.42 → 9.42 |
| Close | 48.50 → 55.67 | 23.0 → 19.0 | 14.20 → 11.19 |
| Pan | 59.48 → 59.51 | 18.2 → 17.8 | 10.69 → 9.59 |
| Night | 48.40 → 52.36 | 22.1 → 20.0 | 14.30 → 10.96 |

Desktop close-up reduced submitted triangles by 21% and gained 15% in median FPS. Before, it ran at 50.93, 48.50 and 46.36 FPS. After, it ran at 60.00, 55.67 and 54.99 FPS. This recovers much of the earlier regression, with room to improve consistency at 60 FPS.

Compaction adds CPU work when the camera moves. The median pan callback took 8.71 ms versus 7.10 ms before. Pan measured 50.64, 59.98 and 59.51 FPS after the change. One touch run per build held about 60 FPS in every view, with close-up triangles falling from 5.94 to 5.58 million.

## First detailed draw

| WebGL work during submission | Desktop | Touch |
| --- | ---: | ---: |
| First callback (ms) | 1202.8 → 102.8 | 741.4 → 116.3 |
| Program links | 98 → 11 | 90 → 9 |
| Buffer data (decimal MB) | 421.5 → 23.2 | 380.5 → 23.2 |
| 2D texture subimage calls | 45 → 0 | 41 → 5 |

Callback times use the fixed-view runs above. The harness counted WebGL calls on two of the three desktop baseline runs and all remaining runs. Counts agree across repeats. These reductions describe work moved out of the first visible draw. They do not represent total GPU memory savings.

## Visual checks

Zero pixels changed across the eight desktop and touch reference views. The comparison checks all RGBA channels at the original resolution in overview, close-up, pan and night views. Camera paths, pixel ratio, tree detail thresholds, shadow maps, lighting and postprocessing settings are unchanged. Each profile retains its scene inventory and first-frame triangle and draw-call counts.

A separate gesture test rendered a drag and wheel zoom on desktop in 987 ms and a drag and pinch on touch in 938 ms from navigation. The camera and target stayed within one centimetre of their preview positions at handoff in both runs.
