# Tel Aviv in 3D

A browser map of all of Tel Aviv-Yafo in 3D, with live buses.

**Live site:** https://harelsaragoptibus.github.io/tel-aviv-3d/

## What it shows

- **Buildings.** Every building in the municipality's open GIS layer (45,490), each with its measured height (2019 survey), floor count and year built. Facades follow the building's era: early eclectic, International Style (White City), early statehood, 1970s–90s, contemporary, and high-rise glass. Buildings around the city edge come from OpenStreetMap.
  - **3D parts.** Where OpenStreetMap volunteers modelled a building in parts (stepped towers, drums, wings, with colours), those parts replace the single block. The measured municipal height still sets the scale.
  - **Landmarks.** Buildings people recognise get their real facade, drawn in code from photographs: the white window grid of the Azrieli towers, the diagrid of Landmark TLV, the banded Shalom Meir Tower and ToHa, the framed Matcal Tower with its landing pad, the Marganit mast, Azrieli Sarona, Meier on Rothschild, Moshe Aviv, Electra and the Alon towers. Also the concrete grid of City Hall, Habima and the Culture Palace, the Reading chimney and lighthouse, Jaffa's clock tower, St Peter's Church and the Hassan Bek minaret, the Dizengoff Square fountain, and some twenty more towers.
  - **Tel Aviv Port.** The wooden deck, the hangars with pitched roofs, the carousel and the breakwater.
  - **The shore.** Yachts on jetties in Tel Aviv Marina, boats in Jaffa Port, parasols in clusters and a lifeguard tower on each named beach.
  - **Old quarters.** Tiled hip roofs where OpenStreetMap tags a pitched roof, and on small pre-1931 houses.
  - **Parks.** Rowing boats on the park lakes and the big wheel at Luna Park.
  - **Everyday buildings.** Roofs sit behind a parapet and vary in tone; plaster varies from building to building; post-war blocks and White City buildings have balcony bays; towers differ in glass tint and wall rhythm and end in a set-back plant floor.
- **Streets and rail.** Streets with sidewalks, lane markings and crosswalks. Rail track, parks, beaches, the Yarkon and the sea.
- **Trees.** 25,700 trees from the municipal tree survey, drawn by species. More trees are placed by rule along streets and in parks.
- **Bus stops.** 2,300 bus stops; most have their name, stop code and address.
- **Live buses.**
  - Real positions from the Ministry of Transport SIRI feed, via Open Bus. That feed runs 5–15 minutes behind real time.
  - Each bus is matched to the street network and follows the roads between GPS reports. It keeps to its lane, overtakes where the street has a free lane, and queues behind another bus where it doesn't.
  - A vehicle is only ever drawn with its whole body on the asphalt, outside every building, clear of trees and clear of other vehicles. If no such position exists (a tunnel, a depot), it is not drawn.
  - Each bus is joined to its GTFS line and follows the line's own route shape where the feed has one.
  - Buses wear approximate operator colours and a front LED sign that alternates the destination in Hebrew and English. Line numbers float above every vehicle.
  - Red Line light rail trains run on the rails and show as translucent in the tunnel section.
  - Headlights and tail lights come on at dusk and night.
  - While following, `V` switches to the driver's view: the road through the windscreen, a dashboard with speed, line and next stop, and drag to look around. `Esc` steps back outside.
  - Click a bus to follow it. The panel shows its next stops with estimated arrival times. `[` and `]` move to the previous or next bus on the same line.
- **Search.** Lines, stops, addresses, streets, neighbourhoods and places, in Hebrew or English (`/` or Ctrl+K).
- **Lines and stops.** A line view draws the route and all its live buses, and shows where they bunch. A stop panel lists the lines that serve it and the buses on the way, with estimated arrival times.
- **Speed map.** Colours streets by the average bus speed measured during your visit.
- **Time and weather.** The sun follows the real time of day ("now"), or pick day, dusk or night. Live weather from Open-Meteo, including rain.
- **Hebrew and English.** The whole interface switches language and direction (RTL/LTR).
- **Street level.** Close to the street the city gains detail built only around the viewer: textured asphalt and pavers, kerbs, windows and balconies with real depth, full trees, lamp posts and traffic lights. Phones get a lighter version and the resolution adapts to the frame rate.
- **Photographic view (`P`).** Real aerial imagery replaces the drawn ground, sea, beaches and parks, and is also laid on the roofs of the 3D buildings, so from above the city reads as a photograph with depth. Below about 400 m from the street the imagery (0.3 to 0.5 m per pixel) fades into the drawn ground, which stays sharp. Off until asked for: each first switch-on in a visit uses one session of a monthly quota.
- **Touch.** One finger pans; two fingers pinch to zoom about the point between them, twist to turn the map, and slide up or down together to tilt. Double tap zooms in, a two-finger tap zooms out. The mouse wheel and trackpad pinch zoom towards the pointer.
- **Map tools.** Face north, my location with the nearest stops, a share link that keeps the view, a screenshot, a guided tour and keyboard shortcuts (`?`).

## Data sources and licences

- Buildings, addresses, bus stops, gardens, beaches and the tree survey: [Tel Aviv-Yafo municipality open GIS data](https://opendatasource.tel-aviv.gov.il/), layers 513, 928, 956, 551, 968, 628 and 940 (English street names).
- Streets, rail, land cover and buildings outside the city: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. The extract comes from [Geofabrik](https://download.geofabrik.de/).
- Live bus positions and line names: Ministry of Transport SIRI and GTFS, served by the [Open Bus Stride API](https://open-bus-stride-api.hasadna.org.il/docs) of [The Public Knowledge Workshop](https://www.hasadna.org.il/).
- Lines, stops and route shapes: the Ministry of Transport [GTFS feed](https://gtfs.mot.gov.il/gtfsfiles/israel-public-transportation.zip).
- Weather: [Open-Meteo](https://open-meteo.com/).
- Aerial imagery in the photographic view: Google Photorealistic 3D Tiles, served through [Cesium ion](https://cesium.com/platform/cesium-ion/) and drawn with [3DTilesRendererJS](https://github.com/NASA-AMMOS/3DTilesRendererJS). For Israel this tile set holds satellite imagery on terrain and no 3D building mesh, so the buildings stay the ones drawn here. The page carries a public Cesium ion token restricted to this site's address.
- Rendering: [three.js](https://threejs.org/).

Operator colours are approximations. No company logos are used.

## Rebuilding the data

The scripts in `scripts/` rebuild the files from the sources:

1. `gis_layer.py <layer> <dir> <page>` downloads a municipal layer in pages.
2. `osm_extract.py <israel.osm.pbf> <out.json>` extracts Tel Aviv from the Israel OSM file. It needs `pip install osmium`.
3. `build_city.py <src dir> <out dir>` writes `meta.json`, `areas.json` and the binary layers.
5. `build_parts.py <osm_tlv.json> <out dir>` writes `parts.json` (OpenStreetMap 3D building parts) and `roofs.json` (buildings tagged with a pitched roof).
4. `build_transit.py <gtfs dir> <out dir>` writes `transit.json` (lines, route shapes and stops) from the unzipped MOT GTFS feed.

The page loads the binary layers as base64 text (`*.b64.txt`).
