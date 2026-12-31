#!/usr/bin/env python3
"""Build data/universities.json and data/campus.json from the university research master.

Inputs (internal, never committed):
  --tabs     a directory of the research master's tabs, one CSV per tab with exact cell values, converted from the
             owner's .xlsx export of “CityMETER University & Faculty Thailand — Research Master 2026-10-31” (a Google
             Sheet of the research team, registry id research.TH.university; its address is not published). The export's
             SHA-256 and every tab's SHA-256 are recorded in meta.tabs (scripts/xlsx-to-csv.py writes manifest.json).
  --logos    the research team's logo package (university-web-logos-2026-11-09.zip, unzipped), every file checked
             against LOGO_LIBRARY.logo_sha256 before it is copied to assets/logos/.
Public inputs:
  --index    data/area-index.json (provinces and districts of CityMETER production; ids are production codes)
  --frames   district outlines (data/frames of montri-th/school @793da70; display geometry) — a site's เขต/อำเภอ by point
  --units    data/building-units (CityMETER Building V4 / OSM building units) — coverage check only
  --transit  a checkout of montri-th/transit (data/transit.json: rail stations of CityMETER · Transit)
  --shopping a checkout of montri-th/shoppingcenter (data/venues.json: CityMETER Shopping centers & retail venues)

Outputs: data/universities.json (first paint: units, universities, sites, roster points, stations), data/campus.json
(on demand: campus extents and faculty geometry, faculty memberships, programmes and fees of the pilot campuses),
data/build-report.json (counts and checks), assets/logos/.

TWO GRAINS, NEVER ADDED TO EACH OTHER (00_README of the sheet; DATA_METHOD.md §2)
  unit  = a reporting institution context of the MHESI student file, academic year 2568 semester 2
          (20_INSTITUTION_CONTEXTS, 303 rows): reported students as the source sums them, the province the source
          names for the unit, the institution type of 16_ENROLMENT. A unit is a reporting path, not a place.
  site  = a campus site the research team reviewed for the demo (29_DEMO_SITES, 190 rows): a published or reviewed
          reference point, an approximate extent (OpenStreetMap, never a legal boundary), faculty memberships.
STUDENTS are counted per unit and summed per province only (the unit's own province field). A unit's students are
never allocated to a site, a polygon, a building or a district (30_DEMO_GEOMETRY.physical_student_allocation_allowed =
FALSE; 38 “ห้ามจัดสรรยอดนักศึกษาลง polygon”). A site may show the students of the unit linked to it, named as the
unit's figure (“นักศึกษาตามหน่วยรายงาน …”):
  pilot   34_DEMO_ENROLMENT links the unit to the pilot campus (campus name and official directory)
  name    38_CAMPUS_SPATIAL_STATUS: the unit's raw name equals the name of the 2566 roster site the research team
          reviewed into this site (exact, or exact after whitespace) — a candidate link, said so in the source details
  qualified 38: a campus-qualified unit name matched to an official campus extent
ROSTER POINTS = 2566 MHESI campus roster records with a candidate coordinate inside Thailand that no demo site
represents (38 status historical_point_candidate_only): drawn quietly, never counted, never given students.

Never: a census of operating campuses, unique persons, people on a campus, a legal boundary, a rank of quality, a
comparable price. Not copied (meta.excludedFields): review queues, identities, crosswalks, raw source paths, internal
sheet / Drive URLs, staff tables, 07_FEES rows outside the pilot fee links, admission plans.
ENROLMENT CHANGE (DATA_METHOD.md §2a) = the students of the same academic unit (19_UNIT_PERIOD_STATS) in semester 2 of
2567 and of 2568, kept per faculty (the unit's faculty list) and summed per unit over the faculties that report in both
semesters only (`prev`, `cur`); the 2568/2 figure of every faculty must equal its 02_ACADEMIC_UNITS figure, or the build
stops. A faculty that reports under a new academic unit in 2568/2 is compared with the unit it continues when the
research team confirmed the pair (46_UNIT_CONTINUITY, 0.1.17): a group of pairs is read only when every pair in it is
confirmed and it ends in one academic unit of 2568/2; a split waits.
"""
import argparse, collections, csv, datetime, hashlib, json, math, os, re, sys, unicodedata

csv.field_size_limit(10 ** 9)
SHEET_TITLE = 'CityMETER University & Faculty Thailand — Research Master 2026-10-31'
PERIOD = ('2568', '2')
RAIL_MAX_M = 2000
TABS = ['00_README', '01_UNIVERSITIES', '02_ACADEMIC_UNITS', '03_CAMPUS_ROSTER', '08_QUALITY', '10_SOURCES',
        '16_ENROLMENT', '20_INSTITUTION_CONTEXTS', '26_FEE_COVERAGE', '28_DEMO_READINESS', '29_DEMO_SITES',
        '30_DEMO_GEOMETRY', '31_DEMO_UNIT_SITES', '32_DEMO_OFFERINGS', '33_DEMO_FEE_LINKS', '34_DEMO_ENROLMENT',
        '36_DEMO_FEE_CALCS', '37_NATIONAL_SPATIAL_STATUS', '38_CAMPUS_SPATIAL_STATUS', '39_FACULTY_SPATIAL_STATUS',
        '40_UNIVERSITY_COVERAGE', '19_UNIT_PERIOD_STATS', '46_UNIT_CONTINUITY', 'LOGO_LIBRARY', 'RETAIL_VENUE_LINKS']
# Enrolment change (DATA_METHOD.md §2a): the same academic unit in the same semester one year apart. 2568/1 is in
# 19_UNIT_PERIOD_STATS too, but a first semester always holds more students than the second of the same year, so it
# is never set beside a second semester.
TREND_FROM, TREND_TO = '2567_2', '2568_2'

# Institution groups (presentation) from the MHESI student file's institution type (16_ENROLMENT.institution_type_raw);
# the 2566 roster's types (03_CAMPUS_ROSTER.institution_type_raw) map to the same groups where they name the same kind.
TYPES = [
    ('autonomous', 'มหาวิทยาลัยรัฐในกำกับ', 'Autonomous public university'),
    ('public', 'มหาวิทยาลัยรัฐ (จำกัดรับ)', 'Public university (selective admission)'),
    ('open', 'มหาวิทยาลัยรัฐ (ไม่จำกัดรับ)', 'Open-admission public university'),
    ('rajabhat', 'มหาวิทยาลัยราชภัฏ', 'Rajabhat university'),
    ('rmut', 'มหาวิทยาลัยเทคโนโลยีราชมงคล', 'Rajamangala university of technology'),
    ('private', 'มหาวิทยาลัยเอกชน', 'Private university'),
    ('private_other', 'สถาบัน · วิทยาลัยเอกชน', 'Private institute or college'),
    ('outside', 'สถานศึกษานอกสังกัด อว.', 'Institution outside MHESI'),
    # Not a category of the MHESI file: the research team's own coverage scope (40_UNIVERSITY_COVERAGE) for an
    # institution with no 2568/2 unit and no 2566 roster row — a foreign university operating in Thailand (OPS list)
    # or an international postgraduate institute under its own charter.
    ('foreign', 'สถาบันต่างประเทศ · นานาชาติ', 'Foreign or international institution'),
]
COVERAGE_TYPE = {  # 40_UNIVERSITY_COVERAGE.coverage_scope → group, only for an institution the file and roster leave untyped
    'foreign_university_operating_in_thailand': 'foreign', 'international_postgraduate_institute_supplementary': 'foreign',
}
TYPE_INDEX = {t[0]: i for i, t in enumerate(TYPES)}
UNIT_TYPE = {
    'มหาวิทยาลัยรัฐในกำกับ': 'autonomous', 'มหาวิทยาลัยรัฐจำกัดรับ': 'public', 'มหาวิทยาลัยรัฐไม่จำกัดรับ': 'open',
    'มหาวิทยาลัยราชภัฎ': 'rajabhat', 'มหาวิทยาลัยราชภัฏ': 'rajabhat', 'มหาวิทยาลัยเทคโนโลยีราชมงคล': 'rmut',
    'มหาวิทยาลัยเอกชน': 'private', 'สถาบันเอกชน': 'private_other', 'วิทยาลัยเอกชน': 'private_other',
    'สถานศึกษานอกสังกัดฯ': 'outside',
}
ROSTER_TYPE = {  # 2566 roster vocabulary; มหาวิทยาลัยของรัฐ is resolved by name (ราชภัฏ / ราชมงคล) or stays public
    'มหาวิทยาลัยในกำกับรัฐ': 'autonomous', 'มหาวิทยาลัยเอกชน': 'private', 'วิทยาลัยเอกชน': 'private_other',
    'สถาบันเอกชน': 'private_other', 'สถานศึกษานอกสังกัด อว.': 'outside',
}
# Levels of the student file (LEV_NAME_TH) → four columns; the rest are “other” and stay named in DATA_METHOD.md.
LEVELS = {'ป.ตรี': 'ba', 'ป.โท': 'ma', 'ป.เอก': 'phd'}
UNIT_KINDS = {  # 02_ACADEMIC_UNITS.unit_kind_hint → short label (the hint itself says the label is the source's)
    'faculty_label_not_independent_organization_verification': 'faculty', 'college_label': 'college',
    'school_of_label': 'school', 'graduate_school_label': 'graduate', 'institute_label': 'institute',
    'discipline_or_department_label': 'department', 'school_label': 'school',
    'placeholder_no_faculty_not_a_faculty': 'none', 'campus_label_in_FAC_NAME_not_confirmed_faculty': 'campus',
    'other_source_unit_label_requires_review': 'other',
}
# 29_DEMO_SITES.coordinate_status → what the point is (shown in the source details, never as a caveat line)
COORD_ROLE = [
    ('official', 'จุดอ้างอิงที่มหาวิทยาลัยเผยแพร่'),
    ('roster', 'จุดทะเบียน อว. ปี 2566 ที่ทีมวิจัยตรวจกับกรอบ OpenStreetMap'),
    ('extent', 'จุดในกรอบพื้นที่ OpenStreetMap'),
    ('building', 'จุดอาคารที่มีชื่อของมหาวิทยาลัย'),
    ('linked', 'จุดอ้างอิงที่หน้าเว็บของมหาวิทยาลัยเชื่อมไป'),
    ('osm', 'จุดที่มีชื่อของมหาวิทยาลัยใน OpenStreetMap'),
]
GEOM_ROLES = {  # 30_DEMO_GEOMETRY.feature_role → drawn as
    'campus_extent': 'extent', 'faculty_building_footprint': 'building', 'known_faculty_building_footprint': 'building',
    'faculty_building_roof_footprint': 'building', 'known_shared_building': 'shared', 'shared_building_footprint': 'shared',
    'known_shared_building_footprint': 'shared', 'faculty_associated_building': 'building', 'candidate_building': 'building',
    'education_centre_building_footprint': 'building', 'faculty_mapped_area': 'area', 'faculty_associated_official_map_area': 'area',
    'faculty_research_site_partial_extent': 'area', 'faculty_reference_point': 'point', 'campus_reference_point': 'point',
    'official_campus_reference_point': 'point', 'official_linked_building_reference_point': 'point',
    'official_linked_reference_point': 'point', 'known_faculty_location_point': 'point', 'official_faculty_reference_point': 'point',
}
DEGREE = {'bachelor': 'ba', 'master': 'ma', 'doctorate': 'phd', 'master_or_graduate_certificate': 'ma',
          'doctorate_or_higher_graduate_certificate': 'phd', 'graduate_diploma': 'grad', 'higher_graduate_diploma': 'grad',
          'graduate_unspecified': 'grad'}
EXCLUDED = ['04_SOURCE_CROSSWALK', '05_REVIEW_QUEUE', '06_DATA_DICTIONARY', '07_FEES (beyond the pilot fee links of 33; the payer category of the tuition rows is read, never published)',
            '09_HISTORY', '11_IDENTITIES', '12–14 programme tables', '15_RESEARCH_COVERAGE', '17/22 staff tables',
            '18/25 outcomes', '19_UNIT_PERIOD_STATS (beyond the students of each academic unit in semester 2 of 2567 and 2568)', '46_UNIT_CONTINUITY (its confirmed pairs are read for the change; no pair is published)', '21_SOURCE_UNION', '23/24 CMU tables', '27_FEE_RESEARCH_LOG',
            '35_DEMO_REVIEW', '99_ADMISSION_PLAN', 'review notes, next actions, identity statuses, raw source locators',
            'internal sheet / Drive URLs', 'official institution codes of the MHESI roster (UNIV_ID)', 'canonical ids, source record numbers as fields']


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def read_tabs(d):
    manifest = json.load(open(os.path.join(d, 'manifest.json'), encoding='utf-8'))
    shas = {s['title']: s for s in manifest['sheets']}
    out, meta = {}, {}
    for t in TABS:
        path = os.path.join(d, t + '.csv')
        if sha256_file(path) != shas[t]['csv_sha256']:
            sys.exit(f'{t}: CSV does not match the export manifest')
        rows = list(csv.reader(open(path, encoding='utf-8')))
        # an unnamed column (a spacer the sheet keeps) is never read; it gets a name so a named one can't be shadowed
        head = [h.strip() or f'_unnamed_{i}' for i, h in enumerate(rows[0])]
        if len(set(head)) != len(head):
            sys.exit(f'{t}: duplicate header')
        width = len(head)
        body = []
        for r in rows[1:]:
            if len(r) > width and any(c.strip() for c in r[width:]):
                sys.exit(f'{t}: a row has cells beyond the header')
            body.append(dict(zip(head, (r + [''] * width)[:width])))
        out[t] = body
        meta[t] = {'rows': len(body), 'columns': width, 'sha256': shas[t]['csv_sha256']}
    return out, meta, manifest


def clean(s):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFC', str(s or '')).replace('​', '').replace('\xa0', ' ')).strip()


def th_key(s):
    return re.sub(r'\s+', '', unicodedata.normalize('NFC', str(s or '')).replace('ํา', 'ำ'))


def label_parts(label):
    """29.official_area_label is “<the place> | <the area the university publishes>”: the place (ตำบล … อำเภอ … จังหวัด …)
    and the area, each '' when absent. The place is read for the province only; the address column carries it on screen."""
    parts = [clean(x) for x in str(label or '').split('|', 1)]
    if len(parts) == 2:
        return parts[0], parts[1]
    one = parts[0]
    return (one, '') if re.search(r'ตำบล|แขวง|อำเภอ|เขต|จังหวัด|กรุงเทพ', one) else ('', one)


def whole(v):
    v = str(v or '').replace(',', '').strip()
    if not v:
        return None
    if not re.fullmatch(r'-?\d+(\.0+)?', v):
        sys.exit(f'whole number expected, got {v!r}')
    return int(float(v))


def amount(v):
    v = str(v or '').replace(',', '').strip()
    return round(float(v), 2) if re.fullmatch(r'-?\d+(\.\d+)?', v) else None


def num(v):
    v = str(v or '').strip()
    return float(v) if re.fullmatch(r'-?\d+(\.\d+)?', v) else None


def continuity(rows, period_students):
    """46_UNIT_CONTINUITY → ({new id: [old ids]}, {new id: university}, {waiting group kind: count}, [splits]).

    The research team pairs an academic unit that reported in 2567/2 only with the one that carries it in 2568/2 only.
    Pairs are grouped by the units they connect. A group is read when every pair in it is confirmed. One that ends in
    one academic unit of 2568/2 (a renamed faculty, a new reporting code, a move, or several merged into one) gives that
    unit a 2567/2 figure: the sum of the units it continues. One that ends in several (a split) cannot be given to one
    faculty: it is returned as (old ids, new ids, university) and read where its new units sit together in one reporting
    unit (main). A group with a pair still under review waits. A confirmed pair whose units do not report the way it
    says (old in 2567/2 only, new in 2568/2 only, the figures the tab states) stops the build."""
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    pairs = []
    for r in rows:
        o, n = r['old_academic_unit_context_id'].strip(), r['new_academic_unit_context_id'].strip()
        if not o or not n or r['relation'].strip() in ('partial_move', 'absorbed'):  # read by partial_moves(), absorbed()
            continue
        if (r['old_period'], r['new_period']) != ('2/2567', '2/2568'):
            sys.exit(f"46_UNIT_CONTINUITY: {r['pair_id']}: periods {r['old_period']} → {r['new_period']}")
        pairs.append((o, n, r))
        parent[find(o)] = find(n)
    groups = collections.defaultdict(list)
    for o, n, r in pairs:
        groups[find(n)].append((o, n, r))
    linked, uni, waiting, splits = {}, {}, collections.Counter(), []
    for members in groups.values():
        news = sorted({n for _, n, _ in members})
        if any(r['status'] != 'confirmed' for _, _, r in members):
            waiting['review'] += 1
            continue
        olds = sorted({o for o, _, _ in members})
        for o, n, r in members:
            po, pn = period_students.get(o, {}), period_students.get(n, {})
            if TREND_TO not in pn or TREND_FROM in pn:
                sys.exit(f'46_UNIT_CONTINUITY: {n} does not report in 2568/2 only')
            if TREND_FROM not in po or TREND_TO in po:
                sys.exit(f'46_UNIT_CONTINUITY: {o} does not report in 2567/2 only')
            if whole(r['students_old']) != po[TREND_FROM] or whole(r['students_new']) != pn[TREND_TO]:
                sys.exit(f"46_UNIT_CONTINUITY: {r['pair_id']}: students differ from 19_UNIT_PERIOD_STATS")
        refs = {r['university_reference_id'] for _, _, r in members}
        if len(refs) != 1:
            sys.exit(f'46_UNIT_CONTINUITY: a group crosses universities ({news[0]})')
        if len(news) > 1:
            splits.append((olds, news, refs.pop()))
            continue
        linked[news[0]], uni[news[0]] = olds, refs.pop()
    return linked, uni, dict(sorted(waiting.items())), splits


def partial_moves(rows, period_students):
    """46_UNIT_CONTINUITY rows of relation `partial_move` → (academic units left out of the change, their figures).

    A faculty that kept its academic unit but moved part of its students to a new unit in 2568/2 — often another
    reporting unit, another campus or province (Suan Sunandha's Nakhon Pathom and Samut Songkhram units, Assumption's
    Suvarnabhumi unit) — is no longer the same unit on both sides: its 2568/2 figure would read the move as a fall where
    it was reported and nothing where the students went. A move the research team confirmed takes the faculty out of the
    comparison in both semesters; the new unit stays a unit of 2568/2 only. The old unit must report in both semesters
    and the new one in 2568/2 only, or the build stops; a pair under review changes nothing."""
    out, new_ids = set(), set()
    for r in rows:
        if r['relation'].strip() != 'partial_move' or r['status'].strip() != 'confirmed':
            continue
        o, n = r['old_academic_unit_context_id'].strip(), r['new_academic_unit_context_id'].strip()
        po, pn = period_students.get(o, {}), period_students.get(n, {})
        if TREND_FROM not in po or TREND_TO not in po:
            sys.exit(f"46_UNIT_CONTINUITY: {r['pair_id']}: a partial move's unit must report in both semesters")
        if TREND_TO not in pn or TREND_FROM in pn:
            sys.exit(f"46_UNIT_CONTINUITY: {r['pair_id']}: a partial move's new unit must report in 2568/2 only")
        out.add(o)
        new_ids.add(n)
    stats = {'academicUnits': len(out), 'prev': sum(period_students[o][TREND_FROM] for o in out),
             'cur': sum(period_students[o][TREND_TO] for o in out), 'movedTo': sum(period_students[n][TREND_TO] for n in new_ids)}
    return out, new_ids, stats


def absorbed(rows, period_students):
    """46_UNIT_CONTINUITY rows of relation `absorbed` → ({unit: [academic units it absorbed]}, {unit: university}, stats).

    An academic unit that reported in 2567/2 only, whose students the file reports in 2568/2 under a unit that reports
    in both semesters — the same faculty under another code or another campus's reporting unit in the earlier file
    (Kasetsart's architecture faculty: 1,638 students under its Sriracha unit in 2567/2, 66 under Bangkhen's) — is part
    of that unit: the unit's 2567/2 figure is its own plus the units it absorbed. A unit absorbed by one unit only; the
    absorbing unit must report in both semesters and the absorbed one in 2567/2 only, with the figures the tab states,
    or the build stops; a pair under review changes nothing."""
    into, uni, olds = collections.defaultdict(list), {}, set()
    for r in rows:
        if r['relation'].strip() != 'absorbed' or r['status'].strip() != 'confirmed':
            continue
        o, n = r['old_academic_unit_context_id'].strip(), r['new_academic_unit_context_id'].strip()
        po, pn = period_students.get(o, {}), period_students.get(n, {})
        if TREND_FROM not in po or TREND_TO in po:
            sys.exit(f"46_UNIT_CONTINUITY: {r['pair_id']}: an absorbed unit must report in 2567/2 only")
        if TREND_FROM not in pn or TREND_TO not in pn:
            sys.exit(f"46_UNIT_CONTINUITY: {r['pair_id']}: the absorbing unit must report in both semesters")
        if whole(r['students_old']) != po[TREND_FROM] or whole(r['students_new']) != pn[TREND_TO]:
            sys.exit(f"46_UNIT_CONTINUITY: {r['pair_id']}: students differ from 19_UNIT_PERIOD_STATS")
        if o in olds:
            sys.exit(f"46_UNIT_CONTINUITY: {r['pair_id']}: a unit is absorbed twice")
        if uni.setdefault(n, r['university_reference_id']) != r['university_reference_id']:
            sys.exit(f"46_UNIT_CONTINUITY: {r['pair_id']}: an absorbing unit under two universities")
        olds.add(o)
        into[n].append(o)
    stats = {'pairs': len(olds), 'academicUnits': len(into), 'prev': sum(period_students[o][TREND_FROM] for o in olds)}
    return dict(into), uni, stats


def jlist(v):
    v = (v or '').strip()
    if not v:
        return []
    x = json.loads(v)
    return x if isinstance(x, list) else []


def haversine(lat1, lon1, lat2, lon2):
    r = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(h)))


def ring_contains(ring, x, y):
    inside, j = False, len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def polys_of(g):
    return [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates'] if g['type'] == 'MultiPolygon' else []


def in_polys(polys, x, y):
    return any(ring_contains(p[0], x, y) and not any(ring_contains(h, x, y) for h in p[1:]) for p in polys)


def interior_point(g):
    """A point inside the largest ring of a polygon: the ring's centroid when it falls inside, else the midpoint of the
    widest horizontal span through the centroid's latitude (deterministic; display only)."""
    polys = polys_of(g)
    best, best_a = None, -1
    for p in polys:
        ring = p[0]
        a = 0.0
        cx = cy = 0.0
        for i in range(len(ring) - 1):
            x0, y0 = ring[i][0], ring[i][1]
            x1, y1 = ring[i + 1][0], ring[i + 1][1]
            c = x0 * y1 - x1 * y0
            a += c
            cx += (x0 + x1) * c
            cy += (y0 + y1) * c
        if abs(a) > best_a:
            best_a, best = abs(a), (p, cx / (3 * a) if a else ring[0][0], cy / (3 * a) if a else ring[0][1])
    if not best:
        return None
    p, x, y = best
    if in_polys([p], x, y):
        return round(y, 6), round(x, 6)
    xs = []
    ring = p[0]
    for i in range(len(ring) - 1):
        (x0, y0), (x1, y1) = ring[i][:2], ring[i + 1][:2]
        if (y0 > y) != (y1 > y):
            xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    xs.sort()
    spans = [(xs[i + 1] - xs[i], (xs[i] + xs[i + 1]) / 2) for i in range(0, len(xs) - 1, 2)]
    if not spans:
        return round(ring[0][1], 6), round(ring[0][0], 6)
    return round(y, 6), round(max(spans)[1], 6)


class Districts:
    """เขต/อำเภอ outlines of the area index's frames (display geometry): the district a point falls in."""
    def __init__(self, frames_dir, provinces):
        self.items = []
        for code in provinces:
            frame = json.load(open(os.path.join(frames_dir, f'{code}.json'), encoding='utf-8'))
            for f in frame['areas']['features']:
                polys = polys_of(f['geometry'])
                xs = [p[0] for poly in polys for p in poly[0]]
                ys = [p[1] for poly in polys for p in poly[0]]
                self.items.append((str(f['id']), code, polys, min(xs), min(ys), max(xs), max(ys)))

    def find(self, lon, lat, near_m=3000):
        """(province, district, how): inside an outline, or else the nearest outline within near_m (display outlines are
        simplified, so a coastal point can fall just outside them)."""
        for did, code, polys, w, s, e, n in self.items:
            if w <= lon <= e and s <= lat <= n and in_polys(polys, lon, lat):
                return code, did, 'inside'
        kx = 111320 * math.cos(math.radians(lat))
        ky = 110540
        best, bd = None, near_m
        pad = near_m / ky + 0.01
        for did, code, polys, w, s, e, n in self.items:
            if not (w - pad <= lon <= e + pad and s - pad <= lat <= n + pad):
                continue
            for poly in polys:
                for ring in poly:
                    for i in range(len(ring) - 1):
                        ax, ay = (ring[i][0] - lon) * kx, (ring[i][1] - lat) * ky
                        bx, by = (ring[i + 1][0] - lon) * kx, (ring[i + 1][1] - lat) * ky
                        dx, dy = bx - ax, by - ay
                        t = max(0.0, min(1.0, -(ax * dx + ay * dy) / (dx * dx + dy * dy))) if dx or dy else 0.0
                        d = math.hypot(ax + t * dx, ay + t * dy)
                        if d < bd:
                            best, bd = (code, did), d
        return (best[0], best[1], f'nearest {round(bd)} m') if best else (None, None, '')


def public_url(u):
    u = (u or '').strip().split('\n')[0].strip()
    if not u.startswith('https://') and not u.startswith('http://'):
        return ''
    if re.search(r'docs\.google\.com|drive\.google\.com|localhost|\.local/|/Users/|file:', u):
        return ''
    return u


def repo_commit(path):
    head = open(os.path.join(path, '.git', 'HEAD')).read().strip()
    if head.startswith('ref:'):
        ref = head.split(' ', 1)[1]
        p = os.path.join(path, '.git', ref)
        if os.path.exists(p):
            return open(p).read().strip()
        for line in open(os.path.join(path, '.git', 'packed-refs')):
            if line.strip().endswith(ref):
                return line.split()[0]
    return head


def iso(d):
    d = (d or '').strip()
    m = re.fullmatch(r'(\d{4})-(\d{2})-(\d{2}).*', d)
    if m:
        return f'{m[1]}-{m[2]}-{m[3]}'
    m = re.fullmatch(r'(\d{1,2})/(\d{1,2})/(\d{4})', d)
    return f'{int(m[3]):04d}-{int(m[1]):02d}-{int(m[2]):02d}' if m else ''


SAME_FACULTY = 'same_faculty_as:'  # 31.unit_link_status: this row is another record of the faculty in the row it names


def squeeze(text):
    """A name without its spaces: the student file writes one faculty with and without a space before “และภาพพิมพ์”."""
    return re.sub(r'\s+', '', text or '')


def same_faculty_target(row):
    """The faculty_site_id this 31_DEMO_UNIT_SITES row points to, or ''."""
    s = row['unit_link_status'].strip()
    return s[len(SAME_FACULTY):].strip() if s.startswith(SAME_FACULTY) else ''


def faculty_groups(rows):
    """31_DEMO_UNIT_SITES rows of known sites → (one list of rows per faculty and site, problems), in the sheet's order.

    The tab holds one row per academic unit (02) and site. The student file reports some faculties under two names or in
    two reporting units, and some faculties keep an older row without an academic unit, so one faculty can have two rows
    at one site. Rows of a site are one faculty when their names agree, spaces aside, or when the research team read on
    the university's own page that they are one (renamed or merged) and points the row to the one with the faculty's
    current name: unit_link_status `same_faculty_as:<faculty_site_id>`.
    """
    by_id = {r['faculty_site_id']: r for r in rows}
    groups, problems = {}, []
    for r in rows:
        head, to = r, same_faculty_target(r)
        if to:
            head = by_id.get(to)
            fault = 'is not a row of 31_DEMO_UNIT_SITES' if head is None else \
                'is the row itself' if head is r else \
                'stands at another site' if head['campus_site_id'] != r['campus_site_id'] else \
                'belongs to another university' if head['university_reference_id'] != r['university_reference_id'] else \
                'points on to a third row' if same_faculty_target(head) else ''
            if fault:
                problems.append((r['faculty_site_id'], f'{SAME_FACULTY}{to} {fault}'))
                head = r
        groups.setdefault((r['campus_site_id'], squeeze(head['faculty_name_th'])), []).append(r)
    return list(groups.values()), problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--tabs', required=True)
    ap.add_argument('--xlsx', required=True, help='the owner’s .xlsx export the tabs were converted from (hash only)')
    ap.add_argument('--logos', required=True)
    ap.add_argument('--logo-zip', required=True)
    ap.add_argument('--index', required=True)
    ap.add_argument('--frames', required=True)
    ap.add_argument('--frames-ref', default='montri-th/school@793da70 data/frames')
    ap.add_argument('--units', required=True)
    ap.add_argument('--transit', required=True)
    ap.add_argument('--shopping', required=True)
    ap.add_argument('--read-on', default='2026-11-12')
    ap.add_argument('--sheet-modified', default='2026-11-11T17:17:26.638Z')
    ap.add_argument('--out', required=True)
    ap.add_argument('--assets', required=True)
    a = ap.parse_args()

    tabs, tab_meta, manifest = read_tabs(a.tabs)
    report = {'checks': {}, 'counts': {}, 'notes': []}
    checks = report['checks']

    # ---------- gazetteer ----------
    index = json.load(open(a.index, encoding='utf-8'))
    prov_by_name = {th_key(p['name']): p['id'] for p in index['provinces']}
    prov_codes = [p['id'] for p in index['provinces']]
    districts = Districts(a.frames, prov_codes)
    area_name = dict(zip(index['areas']['id'], index['areas']['name']))

    def province_of(name):
        code = prov_by_name.get(th_key(name))
        if not code:
            sys.exit(f'province name {name!r} is not a production province')
        return code

    def label_province(place):
        """The province an official label's place names (“… จังหวัด<name>” or กรุงเทพมหานคร), else ''."""
        m = re.search(r'จังหวัด\s*([^\s|;,/()]+)', place or '')
        if m:
            return prov_by_name.get(th_key(m.group(1)), '')
        return prov_by_name.get(th_key('กรุงเทพมหานคร'), '') if re.search(r'กรุงเทพมหานคร|กรุงเทพฯ', place or '') else ''

    # ---------- units (20 + 16 + 02) ----------
    ctx_rows = tabs['20_INSTITUTION_CONTEXTS']
    if {(r['academic_year_be'], r['semester']) for r in ctx_rows} != {PERIOD}:
        sys.exit('20_INSTITUTION_CONTEXTS: a period other than 2568/2')
    unit_type, levels, sexes = {}, collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    enrolment_periods = collections.Counter((r['academic_year_be_raw'], r['semester_raw']) for r in tabs['16_ENROLMENT'])
    if not enrolment_periods.get(PERIOD):
        sys.exit('16_ENROLMENT: no row of 2568/2')
    # 16_ENROLMENT holds later semesters too (2569/1 since the research team's file of 2026-12-04, read 2026-12-16): the
    # demo's period is 2568/2, so only its rows are read; the other semesters are counted in meta.checks, never mixed in
    checks['enrolmentPeriodsNotRead'] = {f'{y}/{t}': n for (y, t), n in sorted(enrolment_periods.items()) if (y, t) != PERIOD}
    for r in tabs['16_ENROLMENT']:
        if (r['academic_year_be_raw'], r['semester_raw']) != PERIOD:
            continue
        cid = r['institution_context_id']
        t = UNIT_TYPE.get(clean(r['institution_type_raw']))
        if not t:
            sys.exit(f'16_ENROLMENT: unknown institution type {r["institution_type_raw"]!r}')
        if unit_type.setdefault(cid, t) != t:
            sys.exit(f'16_ENROLMENT: {cid} has two institution types')
        n = whole(r['reported_student_count']) or 0
        levels[cid][LEVELS.get(clean(r['level_label_raw']), 'other')] += n
        sexes[cid][clean(r['sex_label_raw'])] += n
    unis_by_ref = {r['university_reference_id']: r for r in tabs['01_UNIVERSITIES']}
    faculties_by_ctx = collections.defaultdict(list)
    unit_ctx_students = {}
    for r in tabs['02_ACADEMIC_UNITS']:
        if r['latest_period_present'] != 'TRUE':
            continue
        ids = jlist(r['latest_institution_context_ids'])
        if len(ids) != 1:
            sys.exit('02_ACADEMIC_UNITS: a latest academic unit with no or several institution contexts')
        st = whole(r['reported_student_sum']) or 0
        unit_ctx_students[r['academic_unit_context_id']] = st
        # The academic unit's context id rides along (7th) only to place the site faculties below; never written.
        faculties_by_ctx[ids[0]].append([clean(r['academic_unit_name']), st, whole(r['reported_male_sum']) or 0,
                                         whole(r['reported_female_sum']) or 0, whole(r['programme_level_context_count']) or 0,
                                         UNIT_KINDS.get(r['unit_kind_hint'], 'other'), r['academic_unit_context_id']])
    period_students = collections.defaultdict(dict)  # academic unit context id → period → students
    for r in tabs['19_UNIT_PERIOD_STATS']:
        if r['measurement_basis'] != 'all_study_years_combined':
            sys.exit(f"19_UNIT_PERIOD_STATS: a basis the build does not read ({r['measurement_basis']!r})")
        v = whole(r['reported_student_sum'])
        if v is None or r['source_period'] not in (TREND_FROM, TREND_TO, '2568_1'):
            continue
        if r['source_period'] in period_students[r['academic_unit_context_id']]:
            sys.exit(f"19_UNIT_PERIOD_STATS: {r['academic_unit_context_id']} twice in {r['source_period']}")
        period_students[r['academic_unit_context_id']][r['source_period']] = v
    # ---------- continuity: a confirmed pair carries a faculty's 2567/2 figure from the academic unit it continues ----------
    linked_from, cont_uni, cont_groups, cont_splits = continuity(tabs['46_UNIT_CONTINUITY'], period_students)
    partial_old, partial_new, partial_stats = partial_moves(tabs['46_UNIT_CONTINUITY'], period_students)
    if partial_new & (set(linked_from) | {n for _, news, _ in cont_splits for n in news}):
        sys.exit('46_UNIT_CONTINUITY: a unit that receives a partial move is also continued from another')
    absorbed_into, absorbed_uni, absorbed_stats = absorbed(tabs['46_UNIT_CONTINUITY'], period_students)
    absorbed_ids = set(absorbed_into) | {o for olds in absorbed_into.values() for o in olds}
    other_ids = (set(linked_from) | {o for olds in linked_from.values() for o in olds} | partial_old | partial_new
                 | {x for olds, news, _ in cont_splits for x in [*olds, *news]})
    if absorbed_ids & other_ids:
        sys.exit('46_UNIT_CONTINUITY: a unit of an absorbed pair is in another pair')
    absorbed_used = set()
    linked_used = set()
    units = []
    faculty_place = {}  # academic unit context id → (unit key, index in that unit's faculty list as written)
    for r in ctx_rows:
        cid = r['institution_context_id']
        st, m, f = whole(r['reported_student_sum']), whole(r['reported_male_sum']), whole(r['reported_female_sum'])
        if st is None or st <= 0:
            sys.exit(f'{cid}: no reported students')
        lv = levels[cid]
        if sum(lv.values()) != st:
            sys.exit(f'{cid}: level sums {sum(lv.values())} ≠ unit total {st}')
        fac = sorted(faculties_by_ctx[cid], key=lambda x: (-x[1], x[0]))
        if sum(x[1] for x in fac) != st:
            sys.exit(f'{cid}: faculty sums ≠ unit total')
        prev = cur = 0
        for i, x in enumerate(fac):
            faculty_place[x[6]] = (cid, i)
            ps = period_students.get(x[6], {})
            if TREND_TO in ps and ps[TREND_TO] != x[1]:
                sys.exit(f'{x[6]}: 19_UNIT_PERIOD_STATS {TREND_TO} ≠ 02_ACADEMIC_UNITS ({ps[TREND_TO]} ≠ {x[1]})')
            before = ps.get(TREND_FROM) if x[6] not in partial_old else None
            if before is None and x[6] in linked_from:
                if cont_uni[x[6]] != r['university_reference_id']:
                    sys.exit(f'46_UNIT_CONTINUITY: {x[6]} is paired under another university')
                before = sum(period_students[o][TREND_FROM] for o in linked_from[x[6]])
                linked_used.add(x[6])
            if before is not None and x[6] in absorbed_into:
                if absorbed_uni[x[6]] != r['university_reference_id']:
                    sys.exit(f'46_UNIT_CONTINUITY: {x[6]} absorbs a unit under another university')
                before += sum(period_students[o][TREND_FROM] for o in absorbed_into[x[6]])
                absorbed_used.add(x[6])
            if before is not None and TREND_TO in ps:
                prev += before; cur += ps[TREND_TO]
                x.append(before)
            else:
                x.append(None)
        # [name, students, male, female, programmes, kind, students 2567/2 of the same academic unit or null]
        fac = [x[:6] + [x[7]] for x in fac]
        units.append({
            'key': cid, 'name': clean(r['institution_name_raw']), 'master': clean(r['institution_master_name_raw']),
            'uni': r['university_reference_id'], 'province': province_of(r['institution_province_raw']),
            'type': unit_type.get(cid) or sys.exit(f'{cid}: no institution type'), 'students': st, 'male': m or 0, 'female': f or 0,
            'ba': lv['ba'], 'ma': lv['ma'], 'phd': lv['phd'], 'other': lv['other'], 'faculties': fac,
            'programmes': whole(r['programme_level_context_count']) or 0, 'prev': prev, 'cur': cur,
        })
    units.sort(key=lambda u: (-u['students'], u['name']))
    unit_idx = {u['key']: i for i, u in enumerate(units)}
    total = sum(u['students'] for u in units)
    checks['unitsStudents'] = total
    if total != sum(whole(r['reported_student_sum']) or 0 for r in tabs['01_UNIVERSITIES']):
        sys.exit('units do not add up to 01_UNIVERSITIES')

    # ---------- universities ----------
    roster = tabs['03_CAMPUS_ROSTER']
    roster_by_rec = {int(r['source_record_number']): r for r in roster}

    def roster_type(r):
        t = clean(r['institution_type_raw'])
        if t in ROSTER_TYPE:
            return ROSTER_TYPE[t]
        name = clean(r['institution_name_raw'])
        return 'rajabhat' if 'ราชภัฏ' in name else 'rmut' if 'ราชมงคล' in name else 'public'

    uni_types = collections.defaultdict(set)
    for u in units:
        uni_types[u['uni']].add(u['type'])
    unis = []
    for r in tabs['01_UNIVERSITIES']:
        ref = r['university_reference_id']
        name = clean(r['university_name'])
        if not name:
            continue  # the unresolved blank master label (00_README): not a named university
        ts = uni_types.get(ref, set())
        if len(ts) > 1:
            sys.exit(f'{ref}: units of several types')
        unis.append({'key': ref, 'name': name, 'type': next(iter(ts)) if ts else '', 'students': whole(r['reported_student_sum']) or 0,
                     'latest': r['latest_period_present'] == 'TRUE', 'feeObs': whole(r['fee_observations_university_scope']) or 0,
                     'qualityObs': whole(r['quality_observations_university_scope']) or 0})
    uni_idx = {u['key']: i for i, u in enumerate(unis)}
    for u in units:
        if u['uni'] not in uni_idx:
            sys.exit(f'{u["key"]}: unit of an unnamed university')
    # a university without units in 2568/2 takes its type from the 2566 roster rows of its name (38 links them)
    roster_uni = collections.defaultdict(set)
    for r in tabs['38_CAMPUS_SPATIAL_STATUS']:
        if r['spatial_scope_id'].startswith('SPATIAL-MHESI2566-R'):
            rec = roster_by_rec[int(r['spatial_scope_id'].rsplit('R', 1)[1])]
            for ref in jlist(r['university_reference_ids_json']):
                roster_uni[ref].add(roster_type(rec))
    coverage_scope = {r['university_reference_id']: r['coverage_scope'] for r in tabs.get('40_UNIVERSITY_COVERAGE', [])}
    for u in unis:
        if not u['type']:
            ts = roster_uni.get(u['key'], set())
            u['type'] = next(iter(ts)) if len(ts) == 1 else ''
            u['typeFrom'] = 'roster2566' if u['type'] else ''
        if not u['type'] and coverage_scope.get(u['key']) in COVERAGE_TYPE:
            u['type'], u['typeFrom'] = COVERAGE_TYPE[coverage_scope[u['key']]], 'coverage40'
    checks['universitiesWithoutType'] = [u['name'] for u in unis if not u['type']]

    # ---------- logos ----------
    # The library holds a row for every university; those with a file on record (`logo_status` collected) are shipped by
    # scripts/logos.py: hash checked, drawing only, scaled to what the page draws, named by the shipped file's SHA-256.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from logos import ship
    logos, _ = ship(tabs['LOGO_LIBRARY'], a.logos, a.assets)
    for u in unis:
        u['logo'] = logos.get(u['key'])
    checks['logos'] = len(logos)

    # ---------- transit (CityMETER · Transit) ----------
    transit_path = os.path.join(a.transit, 'data', 'transit.json')
    transit = json.load(open(transit_path, encoding='utf-8'))
    tlines = {l['id']: l for l in transit['lines']}
    stations = []
    for s in transit['stations']:
        if not (isinstance(s.get('lat'), (int, float)) and isinstance(s.get('lng'), (int, float))):
            continue
        if s.get('status') not in ('operating', 'construction'):
            continue
        stations.append({'id': s['id'], 'name': s['name'], 'nameEn': s.get('nameEn') or '', 'lat': s['lat'], 'lon': s['lng'],
                         'status': s['status'], 'lines': [tlines[l]['short'] or tlines[l]['name'] for l in s.get('lineIds', []) if l in tlines],
                         'lineIds': s.get('lineIds', [])})
    stations.sort(key=lambda s: s['id'])

    def nearest(lat, lon, status):
        best, bd = None, RAIL_MAX_M + 1
        for i, s in enumerate(stations):
            if s['status'] != status:
                continue
            d = haversine(lat, lon, s['lat'], s['lon'])
            if d < bd:
                best, bd = i, d
        return (best, round(bd)) if best is not None else (-1, None)

    # ---------- shopping venues (CityMETER Shopping centers) ----------
    shop_path = os.path.join(a.shopping, 'data', 'venues.json')
    venues = {v['id']: v for v in json.load(open(shop_path, encoding='utf-8'))['rows']}

    # ---------- sites (29) ----------
    site_rows = tabs['29_DEMO_SITES']
    geoms = {r['geometry_id']: r for r in tabs['30_DEMO_GEOMETRY']}
    hist_by_site = collections.defaultdict(list)  # site → 2566 roster record numbers the research team matched to it
    ctx_link = {}
    multi_units = set()  # units the research team found teaching at several sites: the faculties place them (0.1.43)
    for r in tabs['38_CAMPUS_SPATIAL_STATUS']:
        sid = r['spatial_scope_id']
        if sid.startswith('SPATIAL-MHESI2566-R'):
            for s in jlist(r['matched_campus_site_ids_json']):
                hist_by_site[s].append(int(sid.rsplit('R', 1)[1]))
        elif sid.startswith('SPATIAL-INSTCTX-'):
            m = r['identity_link_method']
            if m.startswith('research_multi_campus_unit_not_linked'):
                multi_units.add(sid[len('SPATIAL-'):])
            kind = 'name' if m.startswith('exact_raw_name') else 'name-ws' if m.startswith('whitespace_only') else \
                'qualified' if m.startswith('campus-qualified') else 'confirmed' if m.startswith('research_confirmed') else ''
            # confirmed (0.1.42): the research team read the university's own page that places this unit's faculties or
            # programmes at the site; the page is the link's evidence and is published with it
            url = public_url(r['source_url']) if kind == 'confirmed' else ''
            if kind == 'confirmed' and not url:
                sys.exit(f'{sid}: a confirmed link without a public https source_url')
            for s in jlist(r['matched_campus_site_ids_json']):
                if kind:
                    ctx_link.setdefault(sid[len('SPATIAL-'):], []).append((s, kind, url))
    pilot_link = {}
    for r in tabs['34_DEMO_ENROLMENT']:
        if r['campus_site_id'] and r['institution_context_id'] and not r['academic_unit_context_id']:
            if r['physical_allocation_allowed'] != 'FALSE':
                sys.exit('34_DEMO_ENROLMENT: a physical allocation the build does not support')
            pilot_link[r['campus_site_id']] = (r['institution_context_id'], (r['academic_year_be'], r['semester']))
    site_unit = {}
    for cid, links in ctx_link.items():
        if len(links) > 1:
            sys.exit(f'{cid}: one unit links to {len(links)} sites')
        for s, kind, url in links:
            if s in site_unit and site_unit[s][0] != cid:
                sys.exit(f'{s}: two units link to one site')
            site_unit[s] = (cid, kind, url)
    for s, (cid, period) in pilot_link.items():
        if period != PERIOD:
            continue
        if s in site_unit and site_unit[s][0] != cid:
            sys.exit(f'{s}: 34 and 38 link different units')
        site_unit[s] = (cid, 'pilot', '')

    def coord_role(status):
        s = status
        if s.startswith('official_published') or s.startswith('official_named') or s.startswith('official_operator_published'):
            return 'official'
        if s.startswith('historical_MHESI2566') or s.startswith('historical_official'):
            return 'roster'
        if s.startswith('derived_interior') or s.startswith('use_osm_geometry'):
            return 'extent'
        if s.startswith('named_faculty_building'):
            return 'building'
        if s.startswith('officially_linked') or s.startswith('official_linked'):
            return 'linked'
        if s.startswith('osm_named'):  # a named OpenStreetMap point of a site OSM draws no area for (0.1.42)
            return 'osm'
        return ''

    sites, site_points = [], 0
    conflicts, dropped = [], []
    for r in site_rows:
        sid = r['campus_site_id']
        lat, lon = num(r['latitude']), num(r['longitude'])
        role = coord_role(r['coordinate_status'])
        ext = geoms.get(r['campus_geometry_id'])
        extent_ok = bool(ext and ext['selection_status'].startswith('selected') and ext['geometry_type'] in ('Polygon', 'MultiPolygon'))
        if 'do_not_plot' in r['coordinate_status']:
            lat = lon = None  # the roster coordinate conflicts with the reviewed extent (29.coordinate_status)
        if lat is None and extent_ok:  # no usable point: a point inside the reviewed extent, for the map only
            lat, lon = interior_point(json.loads(ext['geojson_geometry']))
            role = 'extent'
        if lat is not None and not role:
            sys.exit(f'{sid}: unknown coordinate status {r["coordinate_status"]!r}')
        prov = dist = None
        how = ''
        if lat is not None:
            site_points += 1
            prov, dist, how = districts.find(lon, lat)
            if not prov:
                sys.exit(f'{sid}: point more than 3 km outside every district')
            if how != 'inside':
                report['notes'].append(f'{sid}: district by the {how} outline (point outside the simplified outlines)')
        uref = r['university_reference_id']
        if uref not in uni_idx:
            sys.exit(f'{sid}: university {uref} is not a named university')
        link = site_unit.get(sid)
        unit = units[unit_idx[link[0]]] if link else None
        if unit and prov and unit['province'] != prov:
            # a link by name alone (name, name-ws, qualified) that puts the unit in another province than the site's
            # point is not shown (0.1.42): the name agrees but the place does not, so the research team confirms it on
            # the university's page first (38 research_confirmed…); a confirmed or pilot link stays and is reported
            if link[1] in ('name', 'name-ws', 'qualified'):
                dropped.append({'site': sid, 'unit': link[0], 'link': link[1], 'pointProvince': prov, 'unitProvince': unit['province']})
                link = unit = None
            else:
                conflicts.append({'site': sid, 'link': link[1], 'pointProvince': prov, 'unitProvince': unit['province']})
        t = unit['type'] if unit else unis[uni_idx[uref]]['type']
        hist = [roster_by_rec[n] for n in sorted(set(hist_by_site.get(sid, [])))]
        sites.append({
            'key': sid, 'name': clean(r['site_name_th']), 'uni': uni_idx[uref], 'type': t, 'kind': clean(r['site_kind']),
            'lat': lat, 'lon': lon, 'coord': role, 'province': prov or '', 'district': dist or '',
            'extent': r['campus_geometry_id'] if extent_ok else '', 'address': clean(r['address']),
            'officialArea': label_parts(r['official_area_label'])[1], 'officialUrl': public_url(r['official_source_url']),
            'checked': iso(r['checked_on']), 'unit': unit_idx[link[0]] if link else -1, 'link': link[1] if link else '',
            'linkUrl': link[2] if link else '',
            # the 2566 roster records the research team reviewed into this site: name and campus kind only (the
            # roster's official institution codes are not copied, meta.excludedFields)
            'roster': [{'name': clean(h['institution_name_raw']), 'campus': clean(h['campus_type_raw'])} for h in hist],
            'pilot': sid.startswith('PILOT-'),
        })
    # a site without a point keeps its province from its unit or its roster records, and then from the province its
    # official label names (29.official_area_label: “ตำบล … อำเภอ … จังหวัด …”, the research team's reading of the
    # university's page; 16 sites without a point were given one on 2026-12-03)
    label_prov = {r['campus_site_id']: label_province(label_parts(r['official_area_label'])[0]) for r in site_rows}
    checks['sitesProvinceFromLabel'] = []
    for s in sites:
        if not s['province']:
            if s['unit'] >= 0:
                s['province'] = units[s['unit']]['province']
            elif s['roster']:
                s['province'] = province_of(roster_by_rec[next(n for n in hist_by_site[s['key']])]['province_raw'])
            elif label_prov[s['key']]:
                s['province'] = label_prov[s['key']]
                checks['sitesProvinceFromLabel'].append(s['key'])
    # the label against the province the site has from its point or unit: reported, never applied
    checks['siteLabelProvinceConflicts'] = [
        {'site': s['key'], 'labelProvince': label_prov[s['key']], 'province': s['province']}
        for s in sites if label_prov[s['key']] and s['province'] and label_prov[s['key']] != s['province']]
    checks['siteUnitProvinceConflicts'] = conflicts
    checks['siteUnitLinksDropped'] = dropped
    checks['sitesWithoutPoint'] = [s['key'] for s in sites if s['lat'] is None]
    checks['sitesWithoutProvince'] = [s['key'] for s in sites if not s['province']]
    # candidates for the research team, never applied (0.1.42): a unit with no site whose university has exactly one site
    # in the unit's province, and that site names no unit — the next round confirms each on the university's own page
    # (38 research_confirmed…) or says why not (docs/CAMPUS_ROUNDS.md)
    linked_units = {s['unit'] for s in sites if s['unit'] >= 0}
    checks['unitsMultiCampus'] = sorted(multi_units)
    cands = []
    for i, u in enumerate(units):
        if i in linked_units or u['key'] in multi_units:
            continue
        here = [s for s in sites if s['uni'] == uni_idx[u['uni']] and s['province'] == u['province']]
        if len(here) == 1 and here[0]['unit'] < 0:
            cands.append({'unit': u['key'], 'unitName': u['name'], 'province': u['province'], 'students': u['students'],
                          'site': here[0]['key'], 'siteName': here[0]['name']})
    checks['unitSiteCandidates'] = sorted(cands, key=lambda c: -c['students'])

    # rail and retail per site
    retail = collections.defaultdict(list)
    for r in tabs['RETAIL_VENUE_LINKS']:
        v = venues.get(r['shopping_venue_id'])
        if not v:
            sys.exit(f'RETAIL_VENUE_LINKS: venue {r["shopping_venue_id"]} is not in CityMETER Shopping centers')
        rec = [h for h in roster if h['official_univ_id'] == r['source_record_id']]
        if len(rec) != 1:
            sys.exit(f'RETAIL_VENUE_LINKS: roster record {r["source_record_id"]} not unique')
        recno = int(rec[0]['source_record_number'])
        hits = [s for s in sites if recno in hist_by_site.get(s['key'], [])]
        for s in hits:
            retail[s['key']].append({'venue': v['id'], 'name': v.get('name') or '', 'nameEn': v.get('nameEn') or '',
                                     'rel': r['relationship_type'], 'evidence': public_url(r['evidence_url']), 'checked': iso(r['checked_on'])})
        if not hits:
            report['notes'].append(f'retail link {r["shopping_venue_id"]}: roster record {r["source_record_id"]} has no demo site')
    for s in sites:
        if s['lat'] is not None:
            s['rail'], s['railM'] = nearest(s['lat'], s['lon'], 'operating')
            s['rail2'], s['rail2M'] = nearest(s['lat'], s['lon'], 'construction')
        else:
            s['rail'] = s['rail2'] = -1
            s['railM'] = s['rail2M'] = None
        s['retail'] = retail.get(s['key'], [])

    # building units coverage (each site point inside a unit of data/building-units)
    unit_boxes = []
    for fn in os.listdir(a.units):
        if fn.endswith('.json') and fn != 'index.json':
            for u in json.load(open(os.path.join(a.units, fn), encoding='utf-8')).get('units', []):
                unit_boxes.append(u['bbox'])
    checks['sitesOutsideBuildingUnits'] = [s['key'] for s in sites if s['lat'] is not None and not any(
        b[0] <= s['lon'] <= b[2] and b[1] <= s['lat'] <= b[3] for b in unit_boxes)]

    # ---------- roster points (2566 records no demo site represents) ----------
    represented = {n for v in hist_by_site.values() for n in v}
    roster_points, roster_dropped = [], []
    for r in tabs['38_CAMPUS_SPATIAL_STATUS']:
        sid = r['spatial_scope_id']
        if not sid.startswith('SPATIAL-MHESI2566-R') or r['spatial_status'] != 'historical_point_candidate_only':
            continue
        n = int(sid.rsplit('R', 1)[1])
        if n in represented or r['coordinate_status'] != 'valid_Thailand_bbox_candidate_not_entrance':
            continue
        rec = roster_by_rec[n]
        lat, lon = num(r['latitude_candidate']), num(r['longitude_candidate'])
        prov, dist, how = districts.find(lon, lat)
        named = province_of(rec['province_raw'])
        if prov != named:  # a candidate coordinate that contradicts its own record's province is not drawn
            roster_dropped.append({'record': n, 'name': clean(rec['institution_name_raw']), 'recordProvince': named,
                                   'pointProvince': prov or '', 'lookup': how})
            continue
        refs = jlist(r['university_reference_ids_json'])
        roster_points.append({'key': f'R2566-{n:06d}', 'name': clean(rec['institution_name_raw']), 'type': roster_type(rec),
                              'campus': clean(rec['campus_type_raw']), 'lat': round(lat, 6), 'lon': round(lon, 6),
                              'province': prov, 'district': dist or '',
                              'uni': uni_idx[refs[0]] if len(refs) == 1 and refs[0] in uni_idx else -1})
    checks['rosterPointsNotDrawn'] = roster_dropped

    # ---------- campus geometry, faculty memberships (29–31) ----------
    site_idx = {s['key']: i for i, s in enumerate(sites)}
    geometry = []
    geom_idx = {}
    for r in tabs['30_DEMO_GEOMETRY']:
        if not r['selection_status'].startswith('selected'):
            continue
        if r['campus_site_id'] not in site_idx:
            continue
        role = GEOM_ROLES.get(r['feature_role'])
        if not role:
            sys.exit(f'30_DEMO_GEOMETRY: unknown role {r["feature_role"]!r}')
        if r['physical_student_allocation_allowed'] != 'FALSE' or r['legal_boundary_verified'] != 'FALSE':
            sys.exit(f'{r["geometry_id"]}: an allocation or a legal boundary the demo does not draw')
        g = json.loads(r['geojson_geometry'])

        def rnd(c):
            return [rnd(x) for x in c] if isinstance(c[0], list) else [round(c[0], 6), round(c[1], 6)]
        g = {'type': g['type'], 'coordinates': rnd(g['coordinates'])}
        geom_idx[r['geometry_id']] = len(geometry)
        # a point inside a polygon (deterministic): what the page joins to the drawn buildings (display only)
        pt = list(interior_point(g)) if g['type'] in ('Polygon', 'MultiPolygon') else [g['coordinates'][1], g['coordinates'][0]]
        geometry.append({'id': r['geometry_id'], 'site': site_idx[r['campus_site_id']], 'role': role, 'feature': r['feature_role'],
                         'name': clean(r['name']), 'g': g, 'pt': [pt[1], pt[0]], 'm2': num(r['area_m2_derived']), 'license': clean(r['source_license']),
                         'credit': clean(r['attribution']), 'src': public_url(r['source_url']), 'version': clean(r['source_version']),
                         'modified': (r['source_modified_at'] or '')[:10], 'checked': iso(r['checked_on']),
                         'evidence': [u for u in (public_url(x) for x in jlist(r['official_evidence_urls'])) if u]})
    for s in sites:
        s['extentGeom'] = geom_idx.get(s['extent'], -1)
        s['extentM2'] = geometry[s['extentGeom']]['m2'] if s['extentGeom'] >= 0 else None
    # One entry per faculty and site (0.1.47): rows of one faculty are joined (faculty_groups) — their students added up,
    # their areas and buildings together — and `reported` keeps what the student file wrote, row by row.
    site_faculties = collections.defaultdict(list)
    faculty_rows = []
    for r in tabs['31_DEMO_UNIT_SITES']:
        if not r['campus_site_id']:
            report['notes'].append(f'31_DEMO_UNIT_SITES {r["faculty_site_id"]}: no campus site in the source; not shown')
        elif r['campus_site_id'] not in site_idx:
            sys.exit(f'31_DEMO_UNIT_SITES: unknown site {r["campus_site_id"]}')
        else:
            faculty_rows.append(r)
    groups, problems = faculty_groups(faculty_rows)
    if problems:
        sys.exit('31_DEMO_UNIT_SITES: ' + '; '.join(f'{fid}: {why}' for fid, why in problems))
    joined = []
    for rows in groups:
        si = site_idx[rows[0]['campus_site_id']]
        su = sites[si]['unit']
        # first the row that speaks for the faculty: under its own name, with an academic unit, the larger figure
        rows = sorted(rows, key=lambda r: (bool(same_faculty_target(r)), not r['academic_unit_context_id'],
                                           -(unit_ctx_students.get(r['academic_unit_context_id']) or 0)))
        first = rows[0]
        name = clean(first['faculty_name_th'])
        ctxs = list(dict.fromkeys(r['academic_unit_context_id'] for r in rows if r['academic_unit_context_id']))
        reported = []  # what 02 reports for the faculty in 2568/2: name as written, students, reporting unit
        for c in ctxs:
            if c in unit_ctx_students:
                ukey, k = faculty_place.get(c, ('', -1))
                reported.append({'name': units[unit_idx[ukey]]['faculties'][k][0] if ukey else name, 'students': unit_ctx_students[c],
                                 'unit': units[unit_idx[ukey]]['name'] if ukey else ''})
        # `uf`: the faculty's index in the site's linked unit's faculty list (02), so the page can name the unit's
        # other academic units without a location; -1 when it is not one of them; `ufs` when it is several of them.
        ufs = [faculty_place[c][1] for c in ctxs if c in faculty_place and su >= 0 and units[su]['key'] == faculty_place[c][0]]
        gids = list(dict.fromkeys(geom_idx[g] for r in rows for g in jlist(r['selected_geometry_ids']) if g in geom_idx))
        with_geom = next((r for r in rows if any(g in geom_idx for g in jlist(r['selected_geometry_ids']))), first)
        entry = {'name': name, 'kind': clean(first['unit_kind']),
                 'students': sum(x['students'] for x in reported) if reported else None, 'uf': ufs[0] if ufs else -1,
                 'info': next(filter(None, (public_url(r['faculty_information_url']) for r in rows)), ''),
                 'source': next(filter(None, (public_url(r['membership_source_url']) for r in rows)), ''),
                 'geoms': gids, 'coverage': clean(with_geom['geometry_coverage']), 'checked': max(iso(r['checked_on']) for r in rows)}
        if len(ufs) > 1:
            entry['ufs'] = ufs
        if len(reported) > 1 or any(squeeze(x['name']) != squeeze(name) for x in reported):
            entry['reported'] = reported
        if len(rows) > 1:
            joined.append({'site': first['campus_site_id'], 'name': name, 'rows': [r['faculty_site_id'] for r in rows],
                           'by': 'research' if any(same_faculty_target(r) for r in rows) else 'name', 'students': [x['students'] for x in reported]})
        site_faculties[si].append(entry)
    checks['facultyRowsJoined'] = joined
    for si, lst in site_faculties.items():
        lst.sort(key=lambda f: (-(f['students'] or 0), f['name']))
        sites[si]['faculties'] = len(lst)
    # Located faculties that are not an academic unit of their site's linked unit (shown, never subtracted).
    checks['siteFacultiesOutsideLinkedUnit'] = sum(1 for lst in site_faculties.values() for f in lst if f['uf'] < 0)
    for s in sites:
        s.setdefault('faculties', 0)

    # ---------- programmes and fees of the pilot campuses (32, 33, 36) ----------
    links = collections.defaultdict(list)
    for r in tabs['33_DEMO_FEE_LINKS']:
        links[r['offering_id']].append(r)
    calcs = collections.defaultdict(list)
    for r in tabs['36_DEMO_FEE_CALCS']:
        calcs[r['offering_id']].append({'metric': r['metric'], 'amount': amount(r['amount']), 'currency': r['currency'],
                                        'method': clean(r['method']), 'status': clean(r['status'])})
    offerings = collections.defaultdict(list)
    fee_rows = 0
    for r in tabs['32_DEMO_OFFERINGS']:
        si = site_idx.get(r['campus_site_id'])
        if si is None:
            continue
        fees = []
        for f in links.get(r['offering_id'], []):
            amt = amount(f['amount'])
            if amt is None:
                continue
            fees.append({'type': f['programme_type'], 'component': f['fee_component'], 'amount': amt, 'currency': f['currency'],
                         'period': f['payment_period'], 'category': f['student_fee_category'], 'cohort': f['admission_cohort'],
                         'year': f['academic_year_be'], 'estimate': f['estimate_status'], 'selection': f['selection_status'],
                         'src': public_url(f['source_url']), 'locator': clean(f['source_locator'])})
        fee_rows += len(fees)
        offerings[si].append({'id': r['offering_id'], 'faculty': clean(r['source_faculty_label']), 'name': clean(r['programme_name_th']),
                              'level': DEGREE.get(r['degree_level'], 'other'), 'year': r['academic_year_be'], 'term': r['entry_term'],
                              'cohort': r['admission_cohort'], 'kind': r['record_kind'], 'selection': r['selection_status'],
                              'src': public_url(r['source_url']), 'checked': iso(r['checked_on']), 'fees': fees,
                              'calcs': calcs.get(r['offering_id'], [])})
    for si, lst in offerings.items():
        lst.sort(key=lambda o: (o['faculty'], o['level'], o['name']))
        sites[si]['offerings'] = len(lst)
        sites[si]['feeOfferings'] = sum(1 for o in lst if o['fees'])
    for s in sites:
        s.setdefault('offerings', 0)
        s.setdefault('feeOfferings', 0)

    # ---------- quality (08) and fee coverage (26), per university ----------
    quality = collections.defaultdict(list)
    for r in tabs['08_QUALITY']:
        ui = uni_idx.get(r['university_reference_id'])
        if ui is None:
            continue
        quality[ui].append({'framework': clean(r['framework']), 'authority': clean(r['authority']), 'scope': clean(r['scope_level']),
                            'programme': clean(r['programme_name_source']), 'faculty': clean(r['faculty_name_source']),
                            'status': clean(r['status_at_2026_10_31']), 'from': clean(r['valid_from']), 'until': clean(r['valid_until']),
                            'src': public_url(r['source_url']), 'checked': iso(r['checked_on'])})
    fee_cov = {}
    for r in tabs['26_FEE_COVERAGE']:
        ui = uni_idx.get(r['university_reference_id'])
        if ui is None:
            continue
        fee_cov[ui] = {'observations': whole(r['fee_observations']) or 0, 'sources': whole(r['official_sources_captured']) or 0,
                       'status': clean(r['source_price_availability_status']),
                       'urls': [u for u in (public_url(x) for x in re.split(r'\s*\|\s*', r['primary_urls'] or '')) if u][:4],
                       'checked': iso(r['checked_on'])}
    for i, u in enumerate(unis):
        u['quality'] = quality.get(i, [])
        u['fees'] = fee_cov.get(i)
        u['units'] = sum(1 for x in units if x['uni'] == u['key'])
        u['sites'] = sum(1 for s in sites if s['uni'] == i)

    # ---------- sources (10_SOURCES rows the build used) ----------
    src_rows = {r['source_url']: r for r in tabs['10_SOURCES']}
    student_src = src_rows.get('https://info.mhesi.go.th/open_data/univ_std_11_01_2568_2.csv')
    if not student_src or student_src['source_sha256'] != ctx_rows[0]['source_sha256']:
        sys.exit('10_SOURCES does not record the student file the units cite')
    roster_url = roster[0]['source_url']

    # ---------- provinces: totals for the checks ----------
    by_prov = collections.Counter()
    for u in units:
        by_prov[u['province']] += u['students']
    report['counts'] = {
        'units': len(units), 'students': total, 'universities': len(unis), 'universitiesWithUnits': sum(1 for u in unis if u['units']),
        'provincesWithUnits': len(by_prov), 'provincesWithoutUnits': sorted(set(prov_codes) - set(by_prov)),
        'sites': len(sites), 'sitesWithPoint': site_points, 'sitesWithExtent': sum(1 for s in sites if s['extentGeom'] >= 0),
        'sitesLinked': sum(1 for s in sites if s['unit'] >= 0), 'linkedStudents': sum(units[s['unit']]['students'] for s in sites if s['unit'] >= 0),
        'linkKinds': dict(collections.Counter(s['link'] for s in sites if s['link'])),
        'geometry': len(geometry), 'geometryRoles': dict(collections.Counter(g['role'] for g in geometry)),
        'facultyMemberships': sum(len(v) for v in site_faculties.values()), 'offerings': sum(len(v) for v in offerings.values()),
        'feeRows': fee_rows, 'rosterPoints': len(roster_points), 'stations': len(stations), 'logos': len(logos),
        'retailLinks': sum(len(s['retail']) for s in sites), 'topProvinces': by_prov.most_common(5),
    }

    # ---------- write ----------
    def intern_list(values):
        out = sorted(set(values))
        return out, {v: i for i, v in enumerate(out)}

    # universities the demo shows: with a 2568/2 unit, a demo site or a drawn roster point (01 also lists names of
    # earlier periods only; those stay in the sheet)
    used = {uni_idx[u['uni']] for u in units} | {s['uni'] for s in sites} | {p['uni'] for p in roster_points if p['uni'] >= 0}
    keep = sorted(used)
    remap = {old: new for new, old in enumerate(keep)}
    checks['universitiesNotShown'] = len(unis) - len(keep)
    for s in sites:
        s['uni'] = remap[s['uni']]
    for p in roster_points:
        p['uni'] = remap[p['uni']] if p['uni'] >= 0 else -1
    unis = [unis[i] for i in keep]
    uni_idx = {u['key']: i for i, u in enumerate(unis)}
    report['counts']['universities'] = len(unis)
    if any(not u['type'] for u in unis):
        sys.exit('a shown university has no institution type: ' + '; '.join(f"{u['key']} {u['name']}" for u in unis if not u['type']))
    checks.pop('universitiesWithoutType', None)
    report['counts']['rosterPoints'] = len(roster_points)

    provinces_used, prov_i = intern_list([u['province'] for u in units] + [s['province'] for s in sites if s['province']] + [p['province'] for p in roster_points])
    type_ids = [t[0] for t in TYPES]

    def col(rows, key, f=lambda v: v):
        return [f(r[key]) for r in rows]
    # ---------- enrolment change (same academic unit, same semester one year apart) ----------
    if linked_used != set(linked_from):
        sys.exit(f'46_UNIT_CONTINUITY: {len(set(linked_from) - linked_used)} paired units are not faculties of 2568/2')
    if absorbed_used != set(absorbed_into):
        sys.exit(f'46_UNIT_CONTINUITY: {len(set(absorbed_into) - absorbed_used)} absorbing units are not faculties of 2568/2')
    # a confirmed split: the unit it continues against its new academic units together, read at the reporting unit
    # that holds them all and listed there as one group (`groups`: [faculty indexes, 2567/2]); a split whose new units
    # sit in several reporting units waits
    unit_by_key = {u['key']: u for u in units}
    split_old, split_new, split_prev, split_cur = set(), set(), 0, 0
    for olds, news, uref in cont_splits:
        places = {faculty_place[n][0] if n in faculty_place else None for n in news}
        if None in places or len(places) != 1:
            cont_groups['split across reporting units'] = cont_groups.get('split across reporting units', 0) + 1
            continue
        u = unit_by_key[places.pop()]
        if u['uni'] != uref:
            sys.exit(f"46_UNIT_CONTINUITY: a split is paired under another university ({u['key']})")
        idx = sorted(faculty_place[n][1] for n in news)
        if any(u['faculties'][i][6] is not None for i in idx):
            sys.exit(f"46_UNIT_CONTINUITY: a part of a split is also compared on its own ({u['key']})")
        g_prev = sum(period_students[o][TREND_FROM] for o in olds)
        g_cur = sum(period_students[n][TREND_TO] for n in news)
        u['prev'] += g_prev
        u['cur'] += g_cur
        u.setdefault('groups', []).append([idx, g_prev])
        split_old |= set(olds)
        split_new |= set(news)
        split_prev += g_prev
        split_cur += g_cur
    absorbed_old = {o for olds in absorbed_into.values() for o in olds}
    linked_old = {o for olds in linked_from.values() for o in olds} | split_old
    from_only = sum(p[TREND_FROM] for k, p in period_students.items()
                    if TREND_FROM in p and TREND_TO not in p and k not in linked_old and k not in absorbed_old)
    to_only = sum(p[TREND_TO] for k, p in period_students.items()
                  if TREND_TO in p and TREND_FROM not in p and k not in linked_from and k not in split_new)
    matched_ids = [k for k, p in period_students.items() if TREND_FROM in p and TREND_TO in p and k not in partial_old]
    cont_prev = sum(period_students[o][TREND_FROM] for o in linked_old)
    cont_cur = sum(period_students[n][TREND_TO] for n in linked_from) + split_cur
    trend_meta = {
        'from': {'id': TREND_FROM, 'label': '2567/2', 'labelEn': 'academic year 2567 (2024), semester 2'},
        'to': {'id': TREND_TO, 'label': '2568/2', 'labelEn': 'academic year 2568 (2025), semester 2'},
        'basis': 'the same academic unit (19_UNIT_PERIOD_STATS.academic_unit_context_id) reporting in both semesters, or one the research team confirmed it continues or absorbs (46_UNIT_CONTINUITY), all study years combined; a unit that moved part of its students to a new unit (partial_move) is left out',
        'academicUnits': len(matched_ids) + len(linked_from),
        'continuity': {'tab': '46_UNIT_CONTINUITY', 'pairs': sum(len(v) for v in linked_from.values()),
                       'academicUnits': len(linked_from), 'splits': sum(len(u.get('groups', [])) for u in units),
                       'prev': cont_prev, 'cur': cont_cur, 'groupsWaiting': cont_groups, 'partialMoves': partial_stats,
                       'absorbed': absorbed_stats},
        'prev': sum(u['prev'] for u in units), 'cur': sum(u['cur'] for u in units),
        'fromOnlyStudents': from_only, 'toOnlyStudents': to_only,
        'source': {'th': 'แฟ้มนักศึกษา อว. ภาค 2 ปีการศึกษา 2567 และ 2568 (แท็บ 19_UNIT_PERIOD_STATS)',
                   'en': 'MHESI student files, semester 2 of academic years 2567 and 2568 (tab 19_UNIT_PERIOD_STATS)'},
    }
    if trend_meta['prev'] != (sum(period_students[k][TREND_FROM] for k in matched_ids if k in faculty_place) + cont_prev
                              + absorbed_stats['prev']):
        sys.exit('trend: the units do not add up to their matched academic units')
    checks['trend'] = {k: trend_meta[k] for k in ('academicUnits', 'prev', 'cur', 'fromOnlyStudents', 'toOnlyStudents', 'continuity')}

    meta = {
        'dataset': 'CityMETER University', 'datasetTh': 'CityMETER University',
        'registryId': 'research.TH.university', 'registryGroup': 'Living',
        'sheetTitle': SHEET_TITLE, 'sheetModified': a.sheet_modified, 'readOn': a.read_on,
        'readMethod': f'the owner’s .xlsx export of the whole workbook (Google Sheets, read {a.read_on}), every tab converted to CSV with exact cell values',
        'exportSha256': sha256_file(a.xlsx), 'tabs': tab_meta,
        'period': {'be': PERIOD[0], 'semester': PERIOD[1], 'label': '2568/2', 'labelEn': 'academic year 2568 (2025), semester 2'},
        'trend': trend_meta,
        'checkedOn': '2026-11-10',
        'sources': {
            'students': {'th': 'แฟ้มนักศึกษา อว. ปีการศึกษา 2568 ภาค 2', 'en': 'MHESI student file, academic year 2568 semester 2',
                         'url': student_src['source_url'], 'sha256': student_src['source_sha256'], 'checked': iso(student_src['checked_on']),
                         'rights': student_src['rights_status']},
            'roster': {'th': 'ทะเบียนสถานศึกษา อว. ปีการศึกษา 2566', 'en': 'MHESI institution roster, academic year 2566',
                       'url': roster_url, 'sha256': roster[0]['source_sha256'], 'checked': iso(roster[0]['checked_on'])},
            'osm': {'th': 'กรอบพื้นที่และอาคารจาก OpenStreetMap', 'en': 'OpenStreetMap areas and buildings', 'license': 'ODbL-1.0',
                    'credit': '© OpenStreetMap contributors'},
        },
        'counts': report['counts'],
        'context': {
            'rail': {'source': 'CityMETER · Transit (montri-th/transit)', 'commit': repo_commit(a.transit), 'file': 'data/transit.json',
                     'sha256': sha256_file(transit_path), 'release': (transit.get('meta') or {}).get('release', ''),
                     'asOf': (transit.get('meta') or {}).get('asOf', ''), 'maxM': RAIL_MAX_M},
            'retail': {'source': 'CityMETER Shopping centers (montri-th/shoppingcenter)', 'commit': repo_commit(a.shopping),
                       'file': 'data/venues.json', 'sha256': sha256_file(shop_path)},
            'districts': {'source': a.frames_ref, 'use': 'a site’s เขต/อำเภอ by its point, at build time'},
            'logos': {'file': os.path.basename(a.logo_zip), 'sha256': sha256_file(a.logo_zip), 'tab': 'LOGO_LIBRARY',
                      'rights': 'Source artwork retained. Reuse terms not established in source. (LOGO_LIBRARY.rights_notice)',
                      # every collected row of the library ships (scripts/logos.py), the later packages' files with them
                      'files': sum(1 for u in unis if u.get('logo'))},
        },
        'types': [{'id': t[0], 'th': t[1], 'en': t[2]} for t in TYPES],
        'excludedFields': EXCLUDED,
    }
    data = {
        'meta': meta,
        'provinces': provinces_used,
        'universities': [{k: u.get(k, '') for k in ('key', 'name', 'type', 'typeFrom', 'students', 'latest', 'units', 'sites', 'feeObs', 'qualityObs', 'logo', 'fees')} for u in unis],
        'units': {
            'key': col(units, 'key'), 'name': col(units, 'name'), 'uni': [uni_idx[u['uni']] for u in units],
            'province': [prov_i[u['province']] for u in units], 'type': [type_ids.index(u['type']) for u in units],
            'students': col(units, 'students'), 'male': col(units, 'male'), 'female': col(units, 'female'),
            'ba': col(units, 'ba'), 'ma': col(units, 'ma'), 'phd': col(units, 'phd'), 'other': col(units, 'other'),
            'programmes': col(units, 'programmes'), 'faculties': col(units, 'faculties'),
            # students of the academic units that report in both 2567/2 and 2568/2, in each period (0 = none matched)
            'prev': col(units, 'prev'), 'cur': col(units, 'cur'), 'groups': [u.get('groups', []) for u in units],
        },
        'sites': {
            'key': col(sites, 'key'), 'name': col(sites, 'name'), 'uni': col(sites, 'uni'),
            'type': [type_ids.index(s['type']) if s['type'] else -1 for s in sites], 'kind': col(sites, 'kind'),
            'lat': col(sites, 'lat'), 'lon': col(sites, 'lon'), 'coord': col(sites, 'coord'),
            'province': [prov_i[s['province']] if s['province'] else -1 for s in sites], 'district': col(sites, 'district'),
            'unit': col(sites, 'unit'), 'link': col(sites, 'link'), 'linkUrl': col(sites, 'linkUrl'), 'extent': col(sites, 'extentGeom'), 'extentM2': col(sites, 'extentM2'),
            'officialArea': col(sites, 'officialArea'), 'officialUrl': col(sites, 'officialUrl'), 'address': col(sites, 'address'),
            'faculties': col(sites, 'faculties'), 'offerings': col(sites, 'offerings'), 'feeOfferings': col(sites, 'feeOfferings'),
            'rail': col(sites, 'rail'), 'railM': col(sites, 'railM'), 'rail2': col(sites, 'rail2'), 'rail2M': col(sites, 'rail2M'),
            'retail': col(sites, 'retail'), 'roster': col(sites, 'roster'), 'pilot': col(sites, 'pilot'), 'checked': col(sites, 'checked'),
        },
        'roster': {
            'key': col(roster_points, 'key'), 'name': col(roster_points, 'name'), 'type': [type_ids.index(p['type']) for p in roster_points],
            'campus': col(roster_points, 'campus'), 'lat': col(roster_points, 'lat'), 'lon': col(roster_points, 'lon'),
            'province': [prov_i[p['province']] for p in roster_points], 'district': col(roster_points, 'district'), 'uni': col(roster_points, 'uni'),
        },
        'stations': stations,
    }
    campus = {
        'meta': {'dataset': 'CityMETER University', 'part': 'campus', 'sheetTitle': SHEET_TITLE, 'readOn': a.read_on,
                 'exportSha256': meta['exportSha256'], 'tabs': {t: tab_meta[t] for t in ('29_DEMO_SITES', '30_DEMO_GEOMETRY', '31_DEMO_UNIT_SITES', '32_DEMO_OFFERINGS', '33_DEMO_FEE_LINKS', '36_DEMO_FEE_CALCS')},
                 'credit': '© OpenStreetMap contributors (ODbL 1.0) for areas and buildings from OpenStreetMap; other sources per feature',
                 'rules': ['a polygon is an approximate extent for the map, never a legal boundary or land holding',
                           'a faculty building is evidence of a membership, never the faculty’s whole territory',
                           'students are never allocated to a site, a polygon or a building',
                           'a fee is shown as its source writes it: one programme, one mode, one period; never summed, averaged or annualised']},
        'geometry': geometry,
        'faculties': {str(k): v for k, v in sorted(site_faculties.items())},
        'offerings': {str(k): v for k, v in sorted(offerings.items())},
        'quality': {str(i): u['quality'] for i, u in enumerate(unis) if u['quality']},
    }
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'universities.json'), 'w', encoding='utf-8') as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(a.out, 'campus.json'), 'w', encoding='utf-8') as fh:
        json.dump(campus, fh, ensure_ascii=False, separators=(',', ':'))
    report['builtFrom'] = {'export': meta['exportSha256'], 'tabs': {t: v['sha256'][:16] for t, v in tab_meta.items()}}
    with open(os.path.join(a.out, 'build-report.json'), 'w', encoding='utf-8') as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    print(json.dumps(report['counts'], ensure_ascii=False))
    print(json.dumps({k: (v if not isinstance(v, list) or len(v) < 12 else f'{len(v)} items') for k, v in checks.items()}, ensure_ascii=False))
    for n in report['notes']:
        print('note:', n)


if __name__ == '__main__':
    main()
