# Progressive map loading

The first map supports pan, zoom and jumps to named places while the detailed city builds. The starting Rothschild tile weighs 475 KiB. It shows the surveyed building outlines and heights, simplified façades, roads, labels and trees. Traffic, detailed landmarks, lighting effects, the inspector and other full-map tools arrive with the detailed scene.

## Time to use the map

The [interaction benchmark](README.md#progressive-loading) requires a rendered drag followed by a rendered zoom. Times start at navigation. The budget is three seconds. Before is `0d6bb19` and after is `6eada4c`.

| Profile | Before | After | Time saved | Preview visible | Full detail after |
| --- | ---: | ---: | ---: | ---: | ---: |
| Desktop, local | 15.70 s | 0.94 s | 94.0% | 0.24 s | 13.81 s |
| Touch, local | 13.78 s | 0.74 s | 94.7% | 0.17 s | 13.03 s |
| Desktop, simulated 10 Mbit/s | 24.26 s | 2.37 s | 90.2% | 1.85 s | 25.17 s |
| Touch, simulated 10 Mbit/s | 23.60 s | 1.95 s | 91.7% | 1.43 s | 23.63 s |

Local progressive results are medians of three runs per profile. Desktop gesture times ranged from 922 to 972 ms, touch from 726 to 901 ms. Each local baseline and each transfer result used one run. The transfer model adds 50 ms per request and queues response bytes on one shared link. Both profiles used headless Chrome 159 on Apple M4 Pro with Metal, DPR 1, local survey assets and seeded traffic. The touch profile uses real browser touch events at 390 × 844 on that same computer. There was no physical phone or live site test. Weather, external fonts, live buses and aerial photography were excluded.

## Image and handoff checks

The first detailed pose preserved the preview camera and target within a centimetre in every gesture run. Separate checks opened a saved Hebrew night view at Azrieli, jumped to Old Jaffa during loading and confirmed that the detailed map opened there. A corrupt starting tile also fell back to the full scene.

All eight fixed-camera comparisons had **zero changed RGBA pixels** across the overview, close-up, Azrieli pan and night views on the two profiles. The reference captures used `64f194c`, which has the same application as `0d6bb19`. Scene inventory, pixel ratio, first-frame triangles and draw calls matched. These checks cover the finished canvas. The temporary map has less detail and may show the edge of a tile until neighbours arrive.

## Costs

The detailed city still requires substantial processing. In the independent fixed-camera runs, desktop full frame submission moved from 13.40 to 13.80 s and touch from 13.08 to 12.78 s. With the transfer model, the first detailed paint opportunity moved from 24.00 to 25.17 s on desktop and 23.34 to 23.63 s on touch. The preview adds requests and GPU work. It yields priority to interaction during geometry construction, but individual initialization tasks and shader compilation can still briefly stall input. The gesture budget measures first use and does not guarantee continuous frame pacing throughout loading.
