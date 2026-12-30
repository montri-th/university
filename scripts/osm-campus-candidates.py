#!/usr/bin/env python3
"""Campus candidates from an OpenStreetMap extract, for the research team to review into 30_DEMO_GEOMETRY.

  python3 -I scripts/osm-campus-candidates.py --pbf thailand-YYMMDD.osm.pbf --patterns patterns.json --out cand.json

Reads a Geofabrik country extract once (node locations in memory) and writes, as JSON:
  areas  every closed way or multipolygon tagged amenity=university|college|research_institute or landuse=education,
         and every other area whose name tags match a university's patterns (buildings only when they match);
  nodes  every node whose name tags match a university's patterns (named points for sites OSM has no area for).
Each candidate keeps the source coordinates unchanged (no hull, buffer, smoothing or simplification), its OSM id,
version and timestamp, selected tags, the geodesic area (WGS84) and a display point inside it (the same rule as
scripts/build-data.py interior_point). It is a candidate list, not a decision: a person or the research team matches
a candidate to an official site with evidence, and only then does a row go to 30_DEMO_GEOMETRY.

patterns.json: {"<university key>": ["<regex>", ...]} — matched against name, name:th, name:en, official_name,
alt_name, short_name, old_name and operator (case-insensitive).
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
import time

import osmium
import shapely.wkb
from pyproj import Geod
from shapely.geometry import mapping

NAME_KEYS = ('name', 'name:th', 'name:en', 'official_name', 'official_name:th', 'official_name:en', 'alt_name',
             'alt_name:en', 'short_name', 'old_name', 'operator', 'operator:en')
KEEP_TAGS = NAME_KEYS + ('amenity', 'landuse', 'building', 'leisure', 'office', 'healthcare', 'website', 'wikidata',
                         'addr:province', 'addr:district', 'addr:subdistrict', 'is_in:province')
EDU = {'university', 'college', 'research_institute'}
GEOD = Geod(ellps='WGS84')


def interior_point_fn():
    here = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location('build_data', os.path.join(here, 'build-data.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.interior_point


class Collect(osmium.SimpleHandler):
    def __init__(self, pats, min_m2):
        super().__init__()
        self.pats = pats
        self.min_m2 = min_m2
        self.wkb = osmium.geom.WKBFactory()
        self.areas, self.nodes = [], []
        self.failed = 0

    def match(self, tags):
        hits = []
        for key, rx in self.pats.items():
            for k in NAME_KEYS:
                v = tags.get(k)
                if v and rx.search(v):
                    hits.append(key)
                    break
        return hits

    def area(self, a):
        tags = a.tags
        edu = tags.get('amenity') in EDU or tags.get('landuse') == 'education'
        hits = self.match(tags) if any(k in tags for k in NAME_KEYS) else []
        if not edu and not hits:
            return
        try:
            g = shapely.wkb.loads(self.wkb.create_multipolygon(a), hex=True)
        except Exception:
            self.failed += 1
            return
        m2 = abs(GEOD.geometry_area_perimeter(g)[0])
        if m2 < self.min_m2 and not hits:
            return
        if len(g.geoms) == 1:
            g = g.geoms[0]
        self.areas.append({
            'osm': f"{'way' if a.from_way() else 'relation'}/{a.orig_id()}",
            'version': a.version, 'timestamp': a.timestamp.strftime('%Y-%m-%dT%H:%M:%SZ'),
            'tags': {k: tags.get(k) for k in KEEP_TAGS if k in tags}, 'match': hits, 'edu': edu,
            'm2': round(m2, 2), 'geometry': mapping(g)})

    def node(self, n):
        tags = n.tags
        if not any(k in tags for k in NAME_KEYS):
            return
        hits = self.match(tags)
        if hits:
            self.nodes.append({'osm': f'node/{n.id}', 'version': n.version,
                               'timestamp': n.timestamp.strftime('%Y-%m-%dT%H:%M:%SZ'),
                               'tags': {k: tags.get(k) for k in KEEP_TAGS if k in tags}, 'match': hits,
                               'lat': round(n.location.lat, 7), 'lon': round(n.location.lon, 7)})


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--pbf', required=True)
    ap.add_argument('--patterns', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--min-m2', type=float, default=1000.0)
    a = ap.parse_args()
    raw = json.load(open(a.patterns, encoding='utf-8'))
    pats = {k: re.compile('|'.join(f'(?:{p})' for p in v), re.I) for k, v in raw.items()}
    t0 = time.time()
    h = Collect(pats, a.min_m2)
    h.apply_file(a.pbf, locations=True, idx='flex_mem')
    ip = interior_point_fn()
    for c in h.areas:
        pt = ip(c['geometry'])
        c['pt'] = [pt[0], pt[1]] if pt else None
    h.areas.sort(key=lambda c: c['osm'])
    h.nodes.sort(key=lambda c: c['osm'])
    out = {'meta': {'pbf': os.path.basename(a.pbf), 'bytes': os.path.getsize(a.pbf), 'sha256': sha256_file(a.pbf),
                    'patterns': raw, 'minM2': a.min_m2, 'seconds': round(time.time() - t0),
                    'areas': len(h.areas), 'nodes': len(h.nodes), 'failedAreas': h.failed,
                    'license': 'ODbL-1.0', 'attribution': '© OpenStreetMap contributors'},
           'areas': h.areas, 'nodes': h.nodes}
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print(json.dumps(out['meta'], ensure_ascii=False))


if __name__ == '__main__':
    sys.exit(main())
