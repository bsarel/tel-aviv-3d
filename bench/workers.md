# Geometry workers and responsiveness

On both profiles the 95th percentile of completed zoom response times fell by 81%. The longest frame gap before handoff fell by 70%. The final WebGL render still causes a visible pause.

## Loading under interaction

These figures compare the progressive loader at `4d95d71` with the worker build at `9adf1d3`. Each cell shows before → after. Values are medians of three independent runs per build and profile.

| Metric | Desktop | Touch profile |
| --- | ---: | ---: |
| Completed zoom response, p50 | 29 ms → 27 ms | 27 ms → 33 ms |
| Completed zoom response, p95 | 488 ms → 93 ms | 526 ms → 100 ms |
| Completed zooms | 35 → 27 | 34 → 28 |
| Missed or unfinished zooms | 7 → 3 | 6 → 2 |
| Time in frame gaps beyond 50 ms | 5.61 s → 3.07 s | 5.10 s → 2.57 s |
| Wait for the next frame, p95 | 550 ms → 378 ms | 474 ms → 179 ms |
| Longest frame gap before handoff | 833 ms → 251 ms | 809 ms → 245 ms |
| Final gap to detailed frame | 1036 ms → 1043 ms | 687 ms → 684 ms |
| Navigation to detailed map | 18.86 s → 13.56 s | 18.14 s → 13.41 s |

The [loading benchmark](README.md#responsiveness-throughout-loading) schedules a centre-wheel event every 450 ms from the preview through handoff. A response requires a rendered change in camera distance and a subsequent animation frame. The shorter load finishes after fewer scheduled inputs. Typical touch-profile latency rose by 6.6 ms, even as the long delays improved. Completion percentiles exclude missed events, so read them alongside the missed counts and the frame trace. Every 10 ms of elapsed time contributes to the frame-wait calculation, even when the browser cannot dispatch input.

Both profiles ran locally in headless Chrome 159 on the same Apple M4 Pro using Metal, DPR 1. Desktop used 1280 × 720. The touch profile used 390 × 844 with touch enabled and the same synthetic wheel workload. No network throttling, external fonts, live transit, weather or aerial imagery. These are browser measurements on a desktop processor.

## Which work moved

One worker on the touch profile and two on desktop prepared building triangles, façade attributes, picking ranges, rooftop equipment, tree crown clearance and lamp gains. The page resolves scene-dependent rules, supplies deterministic seeds, and installs each batch in the original order. Workers transfer typed output buffers. A blocked or failed worker reruns the same calculation on the page.

The release also yields during bridge, storefront, coast and other scene construction, and shortens the pause after input. These changes contribute to the result. With only workers disabled and the new scheduling still active, one diagnostic run per profile measured a longest pre-handoff gap of 587 ms on desktop and 602 ms on touch. Workers brought those figures to 251 ms and 245 ms respectively. The single fallback run is indicative. The overall improvement cannot be attributed to workers alone.

## Visual checks

All four full-detail canvas captures matched exactly on each profile, including the night scene. First-frame triangle and draw-call counts, scene inventory, pixel ratio and per-view submitted work were unchanged. The pixel checks caught a split lighting state from mismatched module versions during development. A test now checks the import graph for duplicate URLs.

## Steady-state rendering

One desktop scene slowed down after loading. The Rothschild close-up measured 52.84, 51.89 and 50.98 FPS with the worker build versus 59.99, 60.01 and 60.03 FPS before. The last pair ran the worker build first. The median p95 frame interval rose from 18.5 to 19.9 ms. This scene still submitted 14,203,667 triangles and 774 draw calls per frame. The other daytime desktop views and all touch-profile views stayed near 60 FPS. The desktop night view remained around 50 FPS.

With workers disabled, the same close-up ran at 52.72 FPS and all four desktop captures still matched the baseline. This reproduces the slowdown on the fallback path. Its cause remains unresolved.

The loading improvements do not imply higher steady-state FPS. The final WebGL handoff still blocks for roughly a second on desktop, and the desktop close-up warrants separate GPU profiling.
