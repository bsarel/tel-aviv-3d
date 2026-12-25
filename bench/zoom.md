# Touch zoom during loading

The original wheel regression is fixed on the touch viewport. Median run p95 dropped from 53.3 to 25.0 ms. The browser-driven pinch test met the 50 ms goal on the 10 Mbit/s profile and missed it on the 50 Mbit/s profile. No measured cold run on the candidate had a frame gap of 100 ms or longer. Both cold connections missed the 10-second full-detail target.

## Loading with gestures

Values below show before → after. The 10 Mbit/s link adds 50 ms per request. The 50 Mbit/s link adds 30 ms. Timings use medians of three runs unless marked pooled or worst. Counts are totals.

| Profile | Preview ms | Full detail s | Zoom p95 ms | Pooled p95 ms | Worst gap ms | Gaps ≥100 ms | Rendered / missed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 Mbit/s cold | 1662.9 → 1647.8 | 22.882 → 22.886 | 63.1 → 38.4 | 63.8 → 38.4 | 173.7 → 74.2 | 4 → 0 | 141 / 0 → 142 / 1 |
| 50 Mbit/s cold | 769.7 → 760 | 11.421 → 10.708 | 71.6 → 55.1 | 71.6 → 55.1 | 77.3 → 87.8 | 0 → 0 | 71 / 0 → 66 / 0 |
| Local wheel | 162.4 → 184.1 | 8.572 → 9.561 | 53.3 → 25 | 46.0 → 26.0 | 74.9 → 69.9 | 0 → 0 | 57 / 0 → 64 / 0 |

The slower connection spends longer waiting for downloads, so a greater share of inputs arrive while the main thread is free. Compare each profile with its own baseline. The last scheduled move of the third 10 Mbit/s run had no measured response before full detail. On the faster link, seven of 66 moves took at least 50 ms. Four occurred during street furniture placement, two during graphics preparation and one during building setup.

Full detail arrived 0.71 s sooner on the faster link and took essentially the same time on the slower link. The local wheel run took 0.99 s longer than in the earlier benchmark. Its median stayed below 10 seconds, with one run just over. The higher maximum gap on the faster link also warrants watching.

### Individual runs

Each cell lists the three runs in order. Zoom p95 excludes missed inputs.

| Profile | Build | Full detail s | Zoom p95 ms | Worst gap ms | Rendered / missed |
| --- | --- | ---: | ---: | ---: | ---: |
| 10 Mbit/s cold | Before | 22.887 · 22.882 · 22.505 | 63.1 · 79.2 · 58.9 | 173.7 · 169.5 · 163.7 | 47/0 · 47/0 · 47/0 |
| 10 Mbit/s cold | After | 22.837 · 22.886 · 23.417 | 43.2 · 38.4 · 37.7 | 66.9 · 68.4 · 74.2 | 47/0 · 47/0 · 48/1 |
| 50 Mbit/s cold | Before | 11.028 · 11.421 · 11.613 | 71.6 · 61.5 · 76.1 | 77.3 · 77 · 71.6 | 23/0 · 24/0 · 24/0 |
| 50 Mbit/s cold | After | 10.585 · 10.708 · 10.725 | 49.5 · 55.1 · 61.8 | 70.8 · 87.8 · 70.5 | 22/0 · 22/0 · 22/0 |
| Local wheel | Before | 8.662 · 8.512 · 8.572 | 46 · 53.3 · 68.7 | 68.4 · 63.9 · 74.9 | 19/0 · 19/0 · 19/0 |
| Local wheel | After | 9.561 · 9.550 · 10.008 | 25 · 24.2 · 26 | 65.1 · 69.2 · 69.9 | 21/0 · 21/0 · 22/0 |

## Repeat visit and camera continuity

A single 10 Mbit/s repeat visit per build transferred zero bytes in the measured navigation. Full detail went from 8.900 to 9.871 s. Pinch p95 went from 68.6 to 66.8 ms and the worst gap from 69.2 to 74.4 ms. Both runs completed every probe. The repeat visit met the full-detail budget and missed the pinch budget. It is a spot check, with no estimate of run-to-run variability.

In a separate cold 10 Mbit/s interaction check, the candidate preview appeared at 1.672 s. A one-finger drag moved the target by 1.744 s, and a two-finger pinch changed camera distance by 1.810 s. Camera and target drift at the first city draw was under 0.001 m.

## Close-ups and visual checks

The fixed-camera test measures 120 intervals after 36 warm-up frames per scene. It runs separately from the input and network benchmarks. Every pixel in the overview, close-up, pan and night views matched the previous build on both profiles. The pixel ratio, scene inventory and ordered fingerprint of all 323,104 trees also matched. Regenerating the tree plan from the 325,355 survey records reproduced the stored plan.

| Profile | Close-up FPS | Frame p95 ms | Draw calls | Triangles | Shadow triangles | Changed pixels across four views |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Touch | 60 → 60 | 16.8 → 18.2 | 447 | 3,688,057 | 1,179,401 | 0 |
| Desktop 1280 × 720 | 60 → 57.7 | 17.1 → 18.6 | 735 | 7,446,203 | 2,611,140 | 0 |

The touch close-up met the 60 FPS average. Its frame p95 exceeded 16.7 ms, so individual frames still varied. The first desktop pass fell below 60 FPS in the close-up and night scenes. The latter averaged 56.1 FPS.

### Same-session cross-check

Because desktop performance differed from the earlier session, I reran the baseline and candidate consecutively on the same machine. This pair is separate from the main results. The desktop close-up was 56.40 → 56.94 FPS with frame p95 of 18.8 → 18.6 ms. Night was 54.73 → 55.41 FPS. All four views again matched pixel for pixel. Both builds fell short of 60 FPS in this pair.

The corresponding single local wheel check measured 45.0 → 25.3 ms p95, 9.722 → 9.846 s to full detail and 77.4 → 65.4 ms worst gap. The original build also took longer than it did in the earlier session. The full 0.99 s difference from the historical timing cannot be attributed to the code change alone.

## How to read the numbers

The [mobile link tests](README.md#touch-zoom-on-a-mobile-connection) used the same runner on `c867dcb` and `60d5759`. The local wheel and fixed-camera baselines come from [the previous round](trees.md) at `3b4d337`, which has identical application code to `c867dcb`. Headless Chrome 159.0.8154.113 ran on an Apple M4 Pro with ANGLE Metal. The touch viewport was 390 × 844 at DPR 1. The connection profiles model shared bandwidth and per-request latency on a local HTTP server. These are desktop measurements with touch enabled. A phone's CPU, GPU, pixel density, radio and display can all change the result.

Each cold profile and the historical wheel workload used three fresh browsers per build. Preview and full detail are measured from navigation. Full detail requires a city draw with both the material maps and street life available, followed by the next animation frame. Frame gaps cover the interval from the first preview through that final callback. The worst gap and the count of gaps at least 100 ms include every run.

Pinch p95 covers the time from a scheduled two-finger move to a submitted change in camera distance and the following animation frame. This includes browser input queueing. The callback approximates a paint opportunity. It cannot measure when the pixels reach a physical screen. Chrome receives repeated steps every 450 ms while both fingers stay down. The historical workload sends synthetic wheel events on the same viewport. Each run's nearest-rank p95 can equal its slowest input, so the table also gives the p95 across all completed events. Missed inputs are counted separately.

## What changed

- During preview, MapControls receives the earlier touch sample where the browser supports it. Duplicate ordinary moves are suppressed per finger. The existing camera calculations, pointer capture and mouse controls stay in place. A high-priority preview draw groups input before the next animation frame.
- Street data loads first. Building data can transfer during street construction. The remaining survey requests enter the queue before the vehicle and pedestrian models. The original building buffer stays intact for the tree plan consistency check.
- Street indexes, buildings, near trees, coastal geometry, furniture and shader compilation run in smaller batches. On the touch quality tier, long batches leave a short gap for browser input before the next background task. Roof and column batches retain source indices in place of temporary copies of every transform.

## Download budget

At 10 Mbit/s a 10-second window can carry at most **12.5 MB** before protocol overhead. This cold route requests about **23.33 MB** of encoded bodies. The root data files account for 12.18 MB and the models add 7.01 MB. Those two groups alone exceed the budget. Transferring all requested bodies takes about 18.66 seconds at the configured rate, even with no connection setup or processing. Actual bytes vary with camera coverage and cache state.

The next place to look is delivery of the survey and models. Lossless packing or spatial delivery could reduce the bytes needed for the current view. Any view-specific milestone should be measured separately from completing the entire city.
