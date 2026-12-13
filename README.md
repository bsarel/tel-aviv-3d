# Tel Aviv in 3D

A browser map of all of Tel Aviv-Yafo in 3D, with live buses.

**Live site:** https://harelsaragoptibus.github.io/tel-aviv-3d/

## What it shows

- **Buildings.** Every building in the municipality's open GIS layer (45,490), each with its measured height (2019 survey), floor count and year built. Facades follow the building's era: early eclectic, International Style (White City), early statehood, 1970s–90s, contemporary, and high-rise glass. Buildings around the city edge come from OpenStreetMap.
- **Streets and rail.** Streets with sidewalks, lane markings and crosswalks. Rail track, parks, beaches, the Yarkon and the sea.
- **Trees.** 25,700 trees from the municipal tree survey, drawn by species. More trees are placed by rule along streets and in parks.
- **Bus stops.** 2,300 bus stops; most have their name, stop code and address.
- **Live buses.**
  - Real positions from the Ministry of Transport SIRI feed, via Open Bus. That feed runs 5–15 minutes behind real time.
  - Each bus is matched to the street network and follows the roads between GPS reports. It keeps to its lane, overtakes where the street has a free lane, and queues behind another bus where it doesn't.
  - Buses wear approximate operator colours and a front LED sign showing the line number and destination.
  - Click a bus to follow it.

## Data sources and licences

- Buildings, addresses, bus stops, gardens, beaches and the tree survey: [Tel Aviv-Yafo municipality open GIS data](https://opendatasource.tel-aviv.gov.il/), layers 513, 928, 956, 551, 968 and 628.
- Streets, rail, land cover and buildings outside the city: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. The extract comes from [Geofabrik](https://download.geofabrik.de/).
- Live bus positions and line names: Ministry of Transport SIRI and GTFS, served by the [Open Bus Stride API](https://open-bus-stride-api.hasadna.org.il/docs) of [The Public Knowledge Workshop](https://www.hasadna.org.il/).
- Rendering: [three.js](https://threejs.org/).

Operator colours are approximations. No company logos are used.

## Rebuilding the data

The scripts in `scripts/` rebuild the files from the sources:

1. `gis_layer.py <layer> <dir> <page>` downloads a municipal layer in pages.
2. `osm_extract.py <israel.osm.pbf> <out.json>` extracts Tel Aviv from the Israel OSM file. It needs `pip install osmium`.
3. `build_city.py <src dir> <out dir>` writes `meta.json`, `areas.json` and the binary layers.

The page loads the binary layers as base64 text (`*.b64.txt`).
