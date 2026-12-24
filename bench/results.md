# Street rendering and startup measurements

The first pass reduces the amount of geometry submitted to WebGL. The renderer now applies its usual distance checks on frame one. Three.js can also skip off-camera groups of shelters, poles, signals and street markings in the main and shadow passes. A spatial index narrows the search for traffic signals near each lamp during setup.

We kept the original draw order for pickable road surfaces. Splitting those too saved more triangles but changed a small number of pixels at overlaps. Shadow resolution, shadow refresh, materials, antialiasing and the post-processing pipeline are unchanged.

## Submitted work

The baseline is `5fdf4c5`, the application change is `64f194c`, and the [benchmark](README.md) uses 120 measured intervals per view. The touch profile uses the same desktop GPU as the desktop profile.

| View | Desktop triangles before → after | Reduction | Touch triangles before → after | Reduction |
| --- | ---: | ---: | ---: | ---: |
| First frame | 23.08M → 10.66M | 53.8% | 17.10M → 7.42M | 56.6% |
| Rothschild overview | 11.39M → 9.42M | 17.3% | 9.14M → 7.07M | 22.7% |
| Rothschild close-up | 16.34M → 14.20M | 13.1% | 8.15M → 5.94M | 27.0% |
| Azrieli pan | 12.66M → 10.69M | 15.5% | 8.48M → 6.38M | 24.7% |
| Dizengoff at night | 16.53M → 14.30M | 13.5% | 8.60M → 6.32M | 26.5% |

First-frame draw calls fell from 1,234 to 941 on desktop and from 881 to 687 on touch. Smaller batches increased draw calls after warmup by 1–7%. This trade-off deserves a check on devices limited by CPU time.

## Visual checks

All four end-of-scene canvas captures matched exactly on each profile. The checks also verified that 2,284 stop instances and 1,125 signal instances retained their position metadata. Road and decoration triangle totals matched across revisions. The first frame now uses the settled level of detail and is measured separately from the end-of-scene pixel checks.

## Timing

Chrome 159 on Apple M4 Pro, headless with Metal, local assets, device pixel ratio 1. Live buses, weather and aerial photography were off. Shader caches and power state affect the timings, particularly startup. Compare like-for-like runs on your own hardware.

Both columns show baseline → optimized. The second comparison ran the optimized build first.

| Metric | Run 1 | Run 2 |
| --- | ---: | ---: |
| Desktop scene setup | 13.02 → 12.19 s | 13.08 → 12.47 s |
| Desktop first frame submitted | 14.26 → 13.40 s | 14.29 → 13.77 s |
| Desktop close-up FPS | 60.0 → 52.3 | 49.3 → 60.1 |
| Desktop night FPS | 47.6 → 50.4 | 47.6 → 50.3 |
| Desktop night p95 frame interval | 21.6 → 20.8 ms | 21.7 → 20.6 ms |

Close-up FPS varied in both directions. The overview and pan stayed near 60 FPS. The touch profile reached its first frame in 13.08 s versus 14.00 s on the baseline, with all scenarios near 60 FPS. The reliable gains in this sample are fewer submitted triangles, less time preparing the city and a modest improvement at night. A real phone and live transit remain untested.
