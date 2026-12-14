# Implementation plan

Working plan for the improvements listed in the product plan. Each task has a status:
`todo`, `doing`, `done`, or `skipped` (with the reason). A feature ships only when real data supports it.

## Data pipeline

| Task | Status | Notes |
| --- | --- | --- |
| GTFS: routes in Tel Aviv (short/long name, agency, type) | done | `scripts/build_transit.py`; Open Bus `line_ref` equals GTFS `route_id`. 1,440 of 1,443 live trips matched in testing |
| GTFS: one shape per route, clipped to the city, simplified | done | routes without a shape (mostly trains) keep stop distances and use road routing |
| GTFS: stops with code, Hebrew and English names, route order | done | English names from `translations.txt` |
| English street names | done | municipal streets layer 940 (`shem_angli`), OSM `name:en` as fallback |
| Neighbourhood names for map labels | done | OSM `place=neighbourhood/suburb/quarter` |
| Search index (lines, stops, addresses, places) | done | built in the page from the loaded data; all 46,617 address points are searchable |

## Vehicles

| Task | Status | Notes |
| --- | --- | --- |
| Line-number labels above every vehicle (WebGL, constant size, declutter) | done | operator colour; clickable; a selected line keeps its labels at any distance |
| Follow the GTFS shape of the trip when available | done | forward-only projection on the shape; road-graph routing as fallback |
| Rubber-band correction instead of jumps | done | offset decays over a few seconds |
| Fade/scale in and out at trip start and end | done | |
| Light rail (Tevel) on the rails, ghosted underground | done | Red Line trains from the SIRI feed; translucent in the tunnel section |
| Headlights and tail lights at night | done | glow sprites, shown at dusk and night |
| LED sign alternates Hebrew and English | done | every 4.5 s |

## Camera and follow

| Task | Status | Notes |
| --- | --- | --- |
| Cinematic fly-to with an arc | done | |
| Click another bus while following switches smoothly | done | |
| Next / previous bus on the same line (`[` `]`) | done | |
| URL keeps camera, followed vehicle, language, layers | done | `#c=x,y,dist,az,pol&f=vehicle&t=time&l=lang` |
| Wider, higher follow camera for 33 m trains | done | |
| Driver's view while following (`V`) | done | camera at the driver's eye just ahead of the windscreen; drag to look around; cockpit overlay with speed, line and next stop; steps outside in the rail tunnel |

## Language

| Task | Status | Notes |
| --- | --- | --- |
| Hebrew and English UI with RTL/LTR layout | done | logical CSS properties; `L` switches |
| Data names in both languages | done | streets, stops, operators, destinations, styles |

## Search and panels

| Task | Status | Notes |
| --- | --- | --- |
| Unified search (`/`, Ctrl+K): lines, stops, addresses, places | done | Hebrew normalisation, keyboard navigation |
| Line view: route on the map, all its buses, bunching | done | |
| Stop panel: lines serving it, live buses on the way with ETA | done | ETA = distance along the route / recent speed; marked as an estimate |
| Vehicle panel: next stops with ETA | done | |
| Building highlight on selection | done | |

## City and atmosphere

| Task | Status | Notes |
| --- | --- | --- |
| Real sun position and a "now" mode | done | "now" is the default |
| Live weather from Open-Meteo (rain, clouds) | done | |
| Bus speed by street (session average from live movement) | done | built from bus movement during the visit; Open Bus speed aggregation is too coarse (~14 km cells) |
| Neighbourhood labels when zoomed out | done | |

## UX

| Task | Status | Notes |
| --- | --- | --- |
| Compass (face north) and "my location" with nearest stops | done | |
| Share link and screenshot | done | |
| Keyboard shortcuts and a help overlay | done | |
| Guided tour | done | names each place as it flies there; follows a moving bus every third stop |

## Buildings: accuracy and looks

| Task | Status | Notes |
| --- | --- | --- |
| OSM 3D building parts (shape, min height, colour, glass) | done | `scripts/build_parts.py` -> `parts.json`, 1,021 parts; used only where they cover at least 55% of the surveyed footprint |
| Landmark facades from photographs | done | seven facade variants in the shader; 17 buildings found by their OpenStreetMap name; helipad and mast as extra geometry |
| Tower variety and crowns | done | four glass tints, three wall rhythms, set-back plant floor |
| Parapets, roof tones, balcony bays, window frames, sky-tinted glass | done | all in the facade shader plus a lowered roof polygon |
| Tel Aviv Port: wooden deck, hangars with pitched roofs, carousel | done | deck = the plaza and pier areas inside the port; hangars = the large low sheds there |
| More landmarks (about 45 buildings in all) | done | an eighth facade variant (concrete grid); chimney, lighthouse, bell tower, minaret, spire and fountain as extra geometry |
| Sea drawn over the coarse municipal bathing zones; triangles outside an area's outline dropped; scanline sea underlay | done | fixed a sand-coloured wedge over the water off the port |
| Marina and Jaffa Port boats, beach parasols and lifeguard towers, lake boats, the Luna Park wheel | done | placed by rule on real areas (marina basin, sea behind the Jaffa breakwater, named OSM beaches); not individual real objects |
| Tiled hip roofs | done | 318 buildings tagged in OSM (`roofs.json`) plus small pre-1931 houses; near-rectangular footprints only |
| Domes, elevated interchanges, Rabin and Habima squares, HaTachana, boulevard kiosks | todo | next candidates |

Facades are drawn in code from what photographs show; no imagery or third-party 3D model is copied.

## Where a vehicle may be drawn

A vehicle is drawn only in a pose that passes every rule below; otherwise it keeps its last valid pose, or is not drawn.

| Rule | How |
| --- | --- |
| Whole body on the drawn asphalt | GTFS shapes are snapped to road centrelines; the lane offset is measured from the asphalt under the bus and clamped to its edge; ten outline points are tested each frame (`bodyFits`) |
| Never inside a building | the same outline points against building footprints; trains (33 m) are tested too and not drawn under or through a building |
| Never through a tree | trees within 0.8 m of the asphalt are not drawn; a low crown is drawn smaller or taller so it does not reach over the carriageway; trunk clearance is part of `bodyFits` |
| Never on another vehicle | a final pass on each frame's poses: the vehicle that should give way steps back along its own path; buses give way to trains |
| A queue bends with the street | the setback follows the ride's path instead of a straight line |
| No pops, no shrinking | the drawn pose glides to the fitted pose through valid poses only; vehicles are always full size |
| Follow camera | always flies in to the front of the vehicle; never inside a building or a tree crown |

### Collision audit

`window.__city.replay(url, startMin)` loads a recorded SIRI snapshot through the same ingest code as the live feed, and
`window.__city.audit(seconds, every)` simulates traffic and tests every drawn vehicle on every sampled frame.
Last run: three start times, every frame, about 3.66 million bus-frames, zero in every column
(off asphalt, in building, trunk, crown, bus on bus, bus on train, train in building).
Record a snapshot with the Open Bus `siri_vehicle_locations` query into `.audit/fixture.json` (not committed).

## Not possible with available data (for now)

- Israel Railways trains: not in the SIRI bus feed. Timetable-only trains were left out because the map shows live data only.
- Trip planning: no open journey-planner API for Israel; link out instead.
- Feed delay under ~5 minutes: needs registered direct access to MOT SIRI.
- Shared cache in front of Open Bus: needs a hosting account (e.g. Cloudflare).
