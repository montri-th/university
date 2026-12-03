#!/usr/bin/env python3
"""data/admission.json — seats offered in round 3 of TCAS 2569, by institution and by the faculty the table names.

Reads tab 47_TCAS69_ROUND3 of the research master: the CUPT table of TCAS69 round 3 (the revision of 2026-06-10) as the
research team transcribed it on 2026-12-03, one row per institution · campus · programme code · project code, with the
seats the table states for that row. Read from the CSV of the owner's .xlsx export (scripts/xlsx-to-csv.py), checked
against the export manifest. The sheet itself is never copied into this repository.

Seats are counted once per seat pool. Rows of one programme split by score criteria, or tied by one joint-admission
code across projects, print the same pool's seats on every row (Chulalongkorn's arts programme: 209 on seven rows of
joint code 2231 — 209 seats, not 1,463), so the rows are never added up. The research team marks every row with the
pool it draws on (`seat_pool_id`, the owner's decision of 2026-12-03); a pool whose rows state different seats stops
the build, and a row the team could not place in a pool (an empty `seat_pool_id`) is counted apart and left out of
every seat figure. A pool's seats belong to its faculty when all its rows name one faculty, else to “หลายคณะร่วมกัน”.

Province: the table names a campus, not a reporting unit. The research team gives each row the reporting unit of the
student file that reports that campus (`institution_context_id`, the owner's decision of 2026-12-04), and a pool is
placed in the province of its rows' units when they all lie in one province; a pool with a row without a unit, or with
units in several provinces, stays with its university only (`up`). A unit that is not the row's university's stops the
build. Nothing is placed by a campus name.

What a figure is: the seats the table offers in round 3 of one admission year — never the whole year's admissions,
never the students who will enrol, never a capacity, a demand or a share of the students in the file. Rounds 1, 2 and
4 are not in the tab. Joint admissions run by a consortium with no single institution (the medical schools' กสพท.)
have no university in the tab and are counted in the meta only.

  python3 -I scripts/build-admission.py --tabs <csv dir with manifest.json> --checked 2026-12-03
"""
import argparse
import collections
import csv
import hashlib
import json
import os
import pathlib
import re
import sys

TAB = '47_TCAS69_ROUND3'
YEAR, ROUND = '2569', '3'
SHARED = 'หลายคณะร่วมกัน'


def read_tab(d):
    manifest = json.load(open(os.path.join(d, 'manifest.json'), encoding='utf-8'))
    sha = {s['title']: s['csv_sha256'] for s in manifest['sheets']}
    if TAB not in sha:
        sys.exit(f'{TAB}: not in this export')
    path = os.path.join(d, TAB + '.csv')
    if hashlib.sha256(open(path, 'rb').read()).hexdigest() != sha[TAB]:
        sys.exit(f'{TAB}: CSV does not match the export manifest')
    rows = list(csv.reader(open(path, encoding='utf-8')))
    head = [h.strip() for h in rows[0]]
    need = {'academic_year', 'round', 'institution', 'campus', 'faculty', 'programme_code', 'project_code',
            'joint_admission_code', 'seats', 'source_url', 'source_published_on', 'read_on', 'university_reference_id',
            'dedupe_key', 'seat_pool_id', 'institution_context_id'}
    if need - set(head):
        sys.exit(f'{TAB}: missing columns {sorted(need - set(head))}')
    return [dict(zip(head, r + [''] * (len(head) - len(r)))) for r in rows[1:] if any(c.strip() for c in r)], sha[TAB]


def seats_of(v):
    v = (v or '').replace(',', '').strip()
    if not v:
        return None
    if not re.fullmatch(r'\d+', v):
        sys.exit(f'{TAB}: seats {v!r} is not a whole number')
    return int(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tabs', required=True)
    ap.add_argument('--out', default='data/admission.json')
    ap.add_argument('--universities', default='data/universities.json')
    ap.add_argument('--checked', required=True)
    a = ap.parse_args()

    data = json.loads(pathlib.Path(a.universities).read_text(encoding='utf-8'))
    known = {u['key'] for u in data['universities']}
    unis, units = data['universities'], data['units']
    unit_of = {k: (unis[units['uni'][i]]['key'], data['provinces'][units['province'][i]])
               for i, k in enumerate(units['key'])}  # institution_context_id → (university, province)
    rows, tab_sha = read_tab(a.tabs)
    if {(r['academic_year'], r['round']) for r in rows} != {(YEAR, ROUND)}:
        sys.exit(f'{TAB}: a row outside {YEAR} round {ROUND}')
    keys = collections.Counter(r['dedupe_key'] for r in rows)
    if any(n > 1 for n in keys.values()):
        sys.exit(f'{TAB}: a dedupe_key twice')
    sources = sorted({(r['source_url'].strip(), r['source_published_on'].strip()) for r in rows})
    if len(sources) != 1 or not sources[0][0].startswith('https://'):
        sys.exit(f'{TAB}: one public source expected, found {len(sources)}')

    pools = collections.defaultdict(list)
    counts = collections.Counter()
    by = collections.defaultdict(lambda: {'rows': 0, 'unresolved': 0, 'noSeats': 0, 'programmes': set(),
                                          'pools': collections.defaultdict(list)})
    for r in rows:
        counts['rows'] += 1
        counts['rowSum'] += seats_of(r['seats']) or 0
        key = r['university_reference_id'].strip()
        if not key:
            counts['rowsWithoutUniversity'] += 1  # a consortium's joint admission (กสพท.)
            continue
        if key not in known:
            counts['rowsNotInFile'] += 1
            continue
        u = by[key]
        u['rows'] += 1
        u['programmes'].add((r['campus'].strip(), r['programme_code'].strip()))
        cid = r['institution_context_id'].strip()
        if cid:
            if cid not in unit_of or unit_of[cid][0] != key:
                sys.exit(f"{TAB}: {r['dedupe_key']}: unit {cid} is not one of its university's")
        else:
            counts['rowsWithoutUnit'] += 1
        pool = r['seat_pool_id'].strip()
        if not pool:
            u['unresolved'] += 1
            continue
        pools[pool].append(r)
        u['pools'][pool].append(r)

    out = {}
    for key, u in by.items():
        seats, by_fac, fac_prog, by_prov, unplaced = 0, collections.Counter(), collections.defaultdict(set), collections.Counter(), 0
        for pool, members in u['pools'].items():
            if len(pools[pool]) != len(members):
                sys.exit(f'{TAB}: pool {pool} crosses institutions')
            values = {seats_of(r['seats']) for r in members}
            if len(values) != 1:
                sys.exit(f'{TAB}: pool {pool} states different seats {sorted(v for v in values if v is not None)}')
            v = values.pop()
            if v is None:
                u['noSeats'] += len(members)
                continue
            faculties = {r['faculty'].strip() for r in members}
            fac = faculties.pop() if len(faculties) == 1 else SHARED
            seats += v
            by_fac[fac] += v
            cids = [r['institution_context_id'].strip() for r in members]
            provs = {unit_of[c][1] for c in cids if c}
            if all(cids) and len(provs) == 1:
                by_prov[provs.pop()] += v
            else:
                unplaced += v
                counts['poolsNotPlaced'] += 1
            for r in members:
                fac_prog[fac].add((r['campus'].strip(), r['programme_code'].strip()))
        f = sorted(([name, by_fac[name], len(fac_prog[name])] for name in by_fac), key=lambda x: (-x[1], x[0]))
        out[key] = {'s': seats, 'n': u['rows'], 'p': len(u['programmes']), 'u': u['unresolved'], 'ns': u['noSeats'], 'f': f,
                    'pv': dict(sorted(by_prov.items(), key=lambda x: (-x[1], x[0]))), 'up': unplaced}
        counts['placedSeats'] += sum(by_prov.values())
        counts['unplacedSeats'] += unplaced
        counts['seats'] += seats
        counts['unresolvedRows'] += u['unresolved']
        counts['noSeatsRows'] += u['noSeats']
    counts['pools'] = sum(1 for p in pools.values() if p and p[0]['university_reference_id'].strip() in known)
    counts['universities'] = len(out)

    url, published = sources[0]
    meta = {
        'dataset': TAB, 'tabSha256': tab_sha, 'year': YEAR, 'round': ROUND, 'unit': 'ที่นั่ง', 'checkedOn': a.checked,
        'readOn': sorted({r['read_on'].strip() for r in rows})[-1],
        'source': {'th': 'ตารางสถิติ TCAS69 รอบ 3 ของ ทปอ.', 'en': 'CUPT TCAS69 round 3 table', 'url': url,
                   'publishedOn': published},
        'counts': dict(sorted(counts.items())),
    }
    pathlib.Path(a.out).write_text(
        json.dumps({'meta': meta, 'uni': dict(sorted(out.items()))}, ensure_ascii=False, separators=(',', ':')) + '\n',
        encoding='utf-8')
    c = meta['counts']
    print(f"{a.out}: {c['universities']} institutions, {c['seats']:,} seats in {c['pools']:,} pools "
          f"(the rows add to {c['rowSum']:,}), {c.get('unresolvedRows', 0)} rows without a pool, "
          f"{c.get('rowsWithoutUniversity', 0)} consortium rows, {c.get('rowsNotInFile', 0)} rows of institutions not in the file")


if __name__ == '__main__':
    main()
