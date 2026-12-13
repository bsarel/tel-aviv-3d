"""Extract Tel Aviv features from the Israel OSM extract into one JSON file."""
import json, sys
import osmium

src, out = sys.argv[1], sys.argv[2]
S, W, N, E = 32.020, 34.725, 32.155, 34.862

def inb(lon, lat):
    return W <= lon <= E and S <= lat <= N

KEEP_ROAD = ('highway', 'name', 'name:he', 'name:en', 'lanes', 'width', 'oneway', 'junction', 'bridge', 'tunnel',
             'layer', 'busway', 'bus', 'oneway:bus', 'psv', 'service', 'sidewalk', 'cycleway', 'surface', 'access', 'covered')
KEEP_RAIL = ('railway', 'name', 'tunnel', 'bridge', 'layer', 'usage', 'service', 'electrified', 'gauge')


class H(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.roads, self.rails, self.coast, self.points, self.areas, self.bld, self.boundary = [], [], [], [], [], [], []

    def node(self, n):
        t = n.tags
        if not t or not n.location.valid() or not inb(n.location.lon, n.location.lat):
            return
        k = None
        hw = t.get('highway')
        if hw in ('crossing', 'traffic_signals', 'bus_stop', 'street_lamp', 'stop'):
            k = hw
        elif t.get('railway') in ('station', 'halt', 'subway_entrance', 'tram_stop', 'level_crossing', 'crossing'):
            k = 'rail_' + t['railway']
        elif t.get('public_transport') == 'station':
            k = 'pt_station'
        elif t.get('amenity') in ('bench', 'bicycle_rental', 'cafe', 'restaurant', 'bar', 'fast_food', 'fuel'):
            k = t['amenity']
        elif t.get('natural') == 'tree':
            k = 'tree'
        elif t.get('place') in ('neighbourhood', 'suburb', 'quarter'):
            k = 'place_' + t['place']
        if k:
            d = {'k': k, 'id': n.id, 'lon': round(n.location.lon, 7), 'lat': round(n.location.lat, 7)}
            for tag in ('name', 'name:he', 'name:en', 'crossing', 'crossing_ref', 'station', 'subway', 'light_rail', 'genus', 'species', 'leaf_type'):
                if tag in t:
                    d[tag] = t[tag]
            self.points.append(d)

    def way(self, w):
        t = w.tags
        hw, rw = t.get('highway'), t.get('railway')
        is_coast = t.get('natural') == 'coastline'
        is_bld = 'building' in t or 'building:part' in t
        if not (hw or rw or is_coast or is_bld):
            return
        try:
            cs = [(round(n.lon, 7), round(n.lat, 7)) for n in w.nodes]
            ids = [n.ref for n in w.nodes]
        except osmium.InvalidLocationError:
            return
        if not any(inb(*c) for c in cs):
            return
        if hw:
            self.roads.append({'id': w.id, 'tags': {k: t[k] for k in KEEP_ROAD if k in t}, 'c': cs, 'n': ids})
        if rw and rw not in ('platform', 'platform_edge', 'buffer_stop', 'switch'):
            self.rails.append({'id': w.id, 'tags': {k: t[k] for k in KEEP_RAIL if k in t}, 'c': cs, 'n': ids})
        if is_coast:
            self.coast.append({'id': w.id, 'c': cs})
        if is_bld and w.is_closed():
            keep = {k: t[k] for k in ('building', 'building:part', 'height', 'building:levels', 'min_height', 'building:min_level',
                                       'roof:shape', 'roof:colour', 'building:colour', 'building:material', 'name', 'name:he') if k in t}
            self.bld.append({'id': w.id, 'tags': keep, 'c': cs})

    def area(self, a):
        t = a.tags
        kind = None
        nat, lei, lu, wat = t.get('natural'), t.get('leisure'), t.get('landuse'), t.get('water')
        if nat in ('water', 'beach', 'sand', 'wood', 'scrub', 'grassland', 'wetland'):
            kind = 'water' if nat == 'water' else nat
        elif t.get('waterway') == 'riverbank':
            kind = 'water'
        elif lei in ('park', 'garden', 'pitch', 'playground', 'golf_course', 'nature_reserve', 'stadium', 'track', 'dog_park', 'marina', 'swimming_pool'):
            kind = lei
        elif lu in ('grass', 'recreation_ground', 'meadow', 'cemetery', 'forest', 'village_green', 'railway', 'construction', 'brownfield'):
            kind = lu
        elif t.get('amenity') == 'parking' and t.get('parking', 'surface') == 'surface':
            kind = 'parking'
        elif t.get('man_made') in ('pier', 'breakwater', 'groyne'):
            kind = 'pier'
        elif t.get('area:highway') or t.get('place') == 'square' or (t.get('highway') == 'pedestrian' and t.get('area') == 'yes'):
            kind = 'plaza'
        is_tlv = t.get('boundary') == 'administrative' and t.get('admin_level') == '8' and 'Tel Aviv' in (t.get('name:en') or '')
        if not kind and not is_tlv:
            return
        polys = []
        try:
            for outer in a.outer_rings():
                ring = [(round(n.lon, 7), round(n.lat, 7)) for n in outer]
                holes = [[(round(n.lon, 7), round(n.lat, 7)) for n in inner] for inner in a.inner_rings(outer)]
                polys.append([ring] + holes)
        except osmium.InvalidLocationError:
            return
        if is_tlv:
            self.boundary = polys
            return
        if not any(inb(*c) for p in polys for c in p[0]):
            return
        self.areas.append({'k': kind, 'name': t.get('name:he') or t.get('name') or '', 'p': polys})


h = H()
h.apply_file(src, locations=True, idx='flex_mem')
json.dump({'roads': h.roads, 'rails': h.rails, 'coast': h.coast, 'points': h.points, 'areas': h.areas, 'osm_buildings': h.bld,
           'boundary': h.boundary}, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
print({k: len(v) for k, v in dict(roads=h.roads, rails=h.rails, coast=h.coast, points=h.points, areas=h.areas, bld=h.bld, boundary=h.boundary).items()})
