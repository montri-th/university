#!/usr/bin/env python3
"""Check the research team's campus rows (29, 30, 31, 38, 39) before a rebuild — the gate of every campus round.

  python3 -I scripts/check-campus-rows.py --tabs <tabs-dir> [--previous <tabs-dir>] [--accept SPATIAL-INSTCTX-… …]
                                          [--uni UNIREF-… …] [--out report.json]

Reads the same CSV tabs as scripts/build-data.py (scripts/xlsx-to-csv.py output, hash-checked) and reports every row
that breaks a rule the build or the method relies on. Errors stop the round (exit 1): the build would stop, or the page
would show something the evidence does not hold. Warnings go back to the research team with the row id. --uni limits
the report to some universities (rows of others are still read, for the joins). A link between a unit and a site in
two provinces is the build's to find (it places points in districts): meta.checks.siteUnitLinksDropped and
siteUnitProvinceConflicts in data/build-report.json. --previous is the export of the round before: a unit whose confirmed
campus, or whose “teaches at several campuses”, changed since then is an error until someone has read why and names it in
--accept (wave 4 of 2026-12-31 took back a decision of wave 1 and nobody saw it). Prints a short summary; --out writes
every finding as JSON. Never writes to the sheet or to data/.
"""
import argparse
import collections
import difflib
import importlib.util
import itertools
import json
import os
import re
import sys
from urllib.parse import urlsplit

from pyproj import Geod
from shapely.geometry import shape

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('build_data', os.path.join(HERE, 'build-data.py'))
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

GEOD = Geod(ellps='WGS84')
SITE_KINDS_NEW = {'main_campus', 'campus', 'education_area', 'education_centre', 'research_station',
                  'field_training_site', 'medical_teaching_site'}
YOLK = {'R0', 'R1', 'R2', 'R3', 'R4', 'R5', ''}
PLACE_WORD = re.compile(r'^(ตำบล|แขวง|อำเภอ|เขต|จังหวัด|กรุงเทพ)')


def decision(row):
    """What the research team decided about a reporting unit (38): its campus, several campuses, or nothing yet."""
    m = row['identity_link_method']
    if m.startswith('research_multi_campus_unit_not_linked'):
        return 'several campuses'
    if m.startswith('research_confirmed'):
        return ', '.join(B.jlist(row['matched_campus_site_ids_json']))
    return ''


def websites(group):
    """The hosts the rows of one faculty give as its page → whether one of them is the host's front page."""
    out = {}
    for r in group:
        u = urlsplit(r['faculty_information_url'])
        if u.netloc:
            out[u.netloc] = out.get(u.netloc, False) or u.path in ('', '/')
    return out


def maybe_one_faculty(a, b, own):
    """Why two faculties of one campus (B.faculty_groups) may be one under an old and a new name, or ''.

    own: the hosts exactly two faculties of the campus give — a faculty's own website, not a page of the university."""
    na, nb = (B.squeeze(g[0]['faculty_name_th']) for g in (a, b))
    wa, wb = websites(a), websites(b)
    for host in own & set(wa) & set(wb):
        if wa[host] or wb[host]:
            return f'both give {host}'
    unlinked = not all(any(r['academic_unit_context_id'] for r in g) for g in (a, b))
    if unlinked and min(len(na), len(nb)) >= 8 and (na in nb or nb in na):
        return 'one name holds the other, and one row names no academic unit'
    if difflib.SequenceMatcher(None, na, nb).ratio() >= 0.94:
        return 'the names differ by a few letters'
    return ''


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--tabs', required=True)
    ap.add_argument('--previous', help='the tabs of the round before: decisions taken back since then are errors')
    ap.add_argument('--accept', nargs='*', default=[], help='spatial_scope_id of a changed decision someone has read')
    ap.add_argument('--uni', nargs='*', default=[])
    ap.add_argument('--out')
    a = ap.parse_args()
    tabs, _, _ = B.read_tabs(a.tabs)
    scope = set(a.uni)
    found = []

    def say(level, tab, rid, rule, msg):
        found.append({'level': level, 'tab': tab, 'id': rid, 'rule': rule, 'message': msg})

    sites = {r['campus_site_id']: r for r in tabs['29_DEMO_SITES']}
    geoms = {r['geometry_id']: r for r in tabs['30_DEMO_GEOMETRY']}
    mine = {sid for sid, r in sites.items() if not scope or r['university_reference_id'] in scope}

    # ---------- 29_DEMO_SITES ----------
    seen = collections.Counter(r['campus_site_id'] for r in tabs['29_DEMO_SITES'])
    for r in tabs['29_DEMO_SITES']:
        sid = r['campus_site_id']
        if sid not in mine:
            continue
        if seen[sid] > 1:
            say('error', '29', sid, 'duplicate-id', f'{seen[sid]} rows share this id')
        lat, lon = B.num(r['latitude']), B.num(r['longitude'])
        role = B_coord_role(r['coordinate_status'])
        g = geoms.get(r['campus_geometry_id'])
        extent_ok = bool(g and g['selection_status'].startswith('selected') and g['geometry_type'] in ('Polygon', 'MultiPolygon'))
        if (lat is None) != (lon is None):
            say('error', '29', sid, 'half-point', 'latitude and longitude must be filled together')
        if lat is not None:
            if not role:
                say('error', '29', sid, 'coordinate-status', f'unknown coordinate_status {r["coordinate_status"]!r}')
            if not (5.5 <= lat <= 20.5 and 97.3 <= lon <= 105.7):
                say('error', '29', sid, 'outside-thailand', f'{lat}, {lon}')
            if role == 'extent' and extent_ok and not B.in_polys(B.polys_of(json.loads(g['geojson_geometry'])), lon, lat):
                say('warning', '29', sid, 'point-outside-extent', 'a point “inside the OSM extent” that is not inside it')
        if r['campus_geometry_id'] and not g:
            say('warning', '29', sid, 'geometry-missing', f'{r["campus_geometry_id"]} is not in 30_DEMO_GEOMETRY yet')
        elif g and not extent_ok:
            say('warning', '29', sid, 'geometry-not-selected', f'{r["campus_geometry_id"]}: {g["selection_status"]} {g["geometry_type"]}')
        name = r['site_name_th']
        if 'ชื่อพื้นที่จาก OSM' in name or re.search(r'ศูนย(?!์)', name):
            say('warning', '29', sid, 'name', f'not an official name: {name}')
        if r['site_kind'] and r['site_kind'] not in SITE_KINDS_NEW:
            say('warning', '29', sid, 'site-kind', f'{r["site_kind"]!r} is not one of the kinds a reader sees')
        if r['official_source_url'] and not B.public_url(r['official_source_url']):
            say('error', '29', sid, 'source-url', 'official_source_url is not a public page')
        if not r['official_source_url']:
            say('warning', '29', sid, 'source-url', 'no official page')
        area = B.label_parts(r['official_area_label'])[1]
        if area and PLACE_WORD.search(area):
            say('error', '29', sid, 'area-is-place', f'the area part names a place: {area}')
        if r['yolk_level'] not in YOLK:
            say('error', '29', sid, 'yolk-level', f'{r["yolk_level"]!r}')
        if r['yolk_level'] == 'R4' and lat is None and not extent_ok:
            say('error', '29', sid, 'yolk-r4-without-point', 'R4 needs a point Yolk can read')

    # ---------- 30_DEMO_GEOMETRY ----------
    for r in tabs['30_DEMO_GEOMETRY']:
        if r['campus_site_id'] not in mine or not r['selection_status'].startswith('selected'):
            continue
        gid = r['geometry_id']
        if r['legal_boundary_verified'] != 'FALSE' or r['physical_student_allocation_allowed'] != 'FALSE':
            say('error', '30', gid, 'legal-or-allocation', 'the demo draws neither a legal boundary nor an allocation')
        if r['feature_role'] not in B.GEOM_ROLES:
            say('error', '30', gid, 'role', f'unknown feature_role {r["feature_role"]!r}')
        try:
            g = json.loads(r['geojson_geometry'])
            shp = shape(g)
        except Exception as e:
            say('error', '30', gid, 'geojson', f'not GeoJSON: {e}')
            continue
        if r['feature_role'] == 'campus_extent' and g['type'] not in ('Polygon', 'MultiPolygon'):
            say('error', '30', gid, 'extent-type', g['type'])
        if g['type'] in ('Polygon', 'MultiPolygon'):
            if not shp.is_valid:
                say('warning', '30', gid, 'invalid-polygon', 'rings cross themselves')
            m2 = abs(GEOD.geometry_area_perimeter(shp)[0])
            given = B.num(r['area_m2_derived'])
            if not given or abs(given - m2) > 0.01 * m2:
                say('warning', '30', gid, 'area', f'area_m2_derived {given} vs geodesic {round(m2, 2)}')
        if not B.public_url(r['source_url']):
            say('error', '30', gid, 'source-url', 'no public source_url')

    # ---------- 31_DEMO_UNIT_SITES ----------
    pairs = collections.Counter((r['academic_unit_context_id'], r['campus_site_id']) for r in tabs['31_DEMO_UNIT_SITES'])
    ids31 = set()
    for r in tabs['31_DEMO_UNIT_SITES']:
        ids31.add(r['faculty_site_id'])
        if scope and r['university_reference_id'] not in scope:
            continue
        fid = r['faculty_site_id']
        if r['campus_site_id'] and r['campus_site_id'] not in sites:
            say('error', '31', fid, 'unknown-site', r['campus_site_id'])
        if r['academic_unit_context_id'] and pairs[(r['academic_unit_context_id'], r['campus_site_id'])] > 1:
            say('warning', '31', fid, 'duplicate-place', 'the same academic unit is placed at the same site twice')
        if not B.public_url(r['membership_source_url']):
            say('warning', '31', fid, 'source-url', 'no public membership_source_url')
        try:
            json.loads(r['selected_geometry_ids'] or '[]')
        except Exception:
            say('error', '31', fid, 'geometry-ids', 'selected_geometry_ids is not a JSON list')
        for gid in B.jlist(r['selected_geometry_ids']):
            if gid not in geoms:
                say('warning', '31', fid, 'geometry-missing', f'{gid} is not in 30_DEMO_GEOMETRY')
    # One faculty, one entry: the build joins the rows of a campus that have one name, and the rows the research team
    # points together (same_faculty_as:<faculty_site_id>). What it cannot see is one faculty under an old and a new name.
    groups, problems = B.faculty_groups([r for r in tabs['31_DEMO_UNIT_SITES'] if r['campus_site_id'] in sites])
    for fid, why in problems:
        say('error', '31', fid, 'same-faculty-target', why)
    of_site = collections.defaultdict(list)
    for g in groups:
        of_site[g[0]['campus_site_id']].append(g)
    for sid in sorted(mine & set(of_site)):
        hosts = collections.Counter(h for g in of_site[sid] for h in websites(g))
        own = {h for h, n in hosts.items() if n == 2} - {urlsplit(sites[sid]['official_source_url']).netloc}
        for x, y in itertools.combinations(of_site[sid], 2):
            why = maybe_one_faculty(x, y, own)
            if why:
                say('warning', '31', y[0]['faculty_site_id'], 'one-faculty-two-names',
                    f'{x[0]["faculty_name_th"]} ({x[0]["faculty_site_id"]}) and {y[0]["faculty_name_th"]}: {why}')

    # ---------- 38_CAMPUS_SPATIAL_STATUS: unit ↔ site ----------
    by_site = collections.defaultdict(list)
    for r in tabs['38_CAMPUS_SPATIAL_STATUS']:
        sid = r['spatial_scope_id']
        if not sid.startswith('SPATIAL-INSTCTX-'):
            continue
        uni_ids = B.jlist(r['university_reference_ids_json'])
        if scope and not (set(uni_ids) & scope):
            continue
        linked = B.jlist(r['matched_campus_site_ids_json'])
        m = r['identity_link_method']
        if len(linked) > 1:
            say('error', '38', sid, 'unit-many-sites', f'{len(linked)} sites; a unit names at most one')
        for s in linked:
            if s not in sites:
                say('error', '38', sid, 'unknown-site', s)
            by_site[s].append(sid)
        if m.startswith('research_confirmed'):
            if not linked:
                say('error', '38', sid, 'confirmed-without-site', 'research_confirmed needs a site')
            if not B.public_url(r['source_url']):
                say('error', '38', sid, 'confirmed-without-page', 'research_confirmed needs the public page that shows it')
    for s, units in by_site.items():
        if len(units) > 1:
            say('error', '38', s, 'site-many-units', ', '.join(units))
    if a.previous:
        before = {r['spatial_scope_id']: decision(r) for r in B.read_tabs(a.previous)[0]['38_CAMPUS_SPATIAL_STATUS']}
        for r in tabs['38_CAMPUS_SPATIAL_STATUS']:
            sid = r['spatial_scope_id']
            was, now = before.get(sid, ''), decision(r)
            if was and now != was and (not scope or set(B.jlist(r['university_reference_ids_json'])) & scope):
                say('warning' if sid in a.accept else 'error', '38', sid, 'decision-changed',
                    f'{r["institution_name"]}: {was} → {now or "no decision"} (page: {r["source_url"]})')

    # ---------- 39_FACULTY_SPATIAL_STATUS ----------
    for r in tabs['39_FACULTY_SPATIAL_STATUS']:
        if scope and r['university_reference_id'] not in scope:
            continue
        for fid in B.jlist(r['documented_faculty_site_ids_json']):
            if fid not in ids31:
                say('warning', '39', r['academic_unit_context_id'], 'unknown-faculty-site', fid)

    n = collections.Counter((f['level'], f['rule']) for f in found)
    print(json.dumps({'sites': len(mine), 'errors': sum(v for (lv, _), v in n.items() if lv == 'error'),
                      'warnings': sum(v for (lv, _), v in n.items() if lv == 'warning'),
                      'byRule': {f'{lv}:{rule}': v for (lv, rule), v in sorted(n.items())}}, ensure_ascii=False))
    if a.out:
        json.dump(found, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 1 if any(f['level'] == 'error' for f in found) else 0


def B_coord_role(status):
    """The build's reading of 29.coordinate_status (scripts/build-data.py coord_role), without building."""
    s = status
    for prefixes, role in ((('official_published', 'official_named', 'official_operator_published'), 'official'),
                           (('historical_MHESI2566', 'historical_official'), 'roster'),
                           (('derived_interior', 'use_osm_geometry'), 'extent'), (('named_faculty_building',), 'building'),
                           (('officially_linked', 'official_linked'), 'linked'), (('osm_named',), 'osm')):
        if s.startswith(prefixes):
            return role
    return ''


if __name__ == '__main__':
    sys.exit(main())
