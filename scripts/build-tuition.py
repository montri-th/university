#!/usr/bin/env python3
"""data/tuition.json — published tuition per semester, by institution and by the faculty the notice names.

Reads tab 42_TUITION_TIERS of the research master — the tab the research team built for this reading ("ระดับราคาค่าเทอม ·
บาทต่อภาคการศึกษา", academic years 2569-2570, each row carrying its own notice and its place in it) — from the CSV of
the owner's .xlsx export (scripts/xlsx-to-csv.py), checked against the export manifest. The sheet itself is never
copied into this repository.

The grain is one comparable figure: a bachelor's-degree row whose programme type the notice calls regular ("ภาคปกติ",
"regular", "thai_regular", "ไทย"), with an amount, charged to a Thai student. The other rows stay as counts beside it
(lv/ty), so a reader can see how much of an institution's notice the figure speaks for. A notice that does not say the
programme type ("ไม่ระบุในประกาศ") is not read as regular. Three readings keep the figure to that grain:
  · the study mode (รูปแบบเรียน/ขอบเขต) wins over the type: a row the notice prints under ภาคพิเศษ, ภาคสมทบ or weekend
    classes is not regular, whatever its type column says (one notice puts the programme's language in the type column);
  · a programme's language is not its track — "ภาษาไทย" alone does not make a row regular;
  · a fee the notice charges a foreign student (นักศึกษาต่างชาติ, "/ foreign /", foreign_student) is left out and counted
    (`foreignRowsLeftOut`): it is often twice the Thai fee for the same programme and would lift the band.
One label, "ภาคปกติ / ภาคสมทบ", is a single amount the notice prints for both tracks, and reads as regular.

The fee item (รายการค่าเทอม) is nearly always the whole amount a student pays for the semester (a lump sum, "เหมาจ่าย",
tuition and fees). One item is explicitly a part of it — base tuition, published beside the institution's tuition and
fees for the same programmes — and is left out wherever that institution publishes a whole amount, so no programme is
counted twice (PART_ITEMS; `checks.partRowsLeftOut`).

An amount at or above REVIEW_MIN is read against the institution's own notice before it is published, because at that
distance from the rest (a 99th percentile of about 60,600) a per-semester, regular-track label is worth checking. One
confirmed by the notice is listed in CONFIRMED with where it was read and carries like any other; one not yet confirmed
is counted in `uc`, named on the panel and left out of the figures — never squeezed onto the end of the ramp.

Positional values only — the smallest, the quartiles, the largest, each one an amount a notice states. Nothing here is a
mean, and no figure crosses an institution.

  python3 -I scripts/build-tuition.py --tabs <csv dir with manifest.json> --checked 2026-12-03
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

TAB = '42_TUITION_TIERS'
REVIEW_MIN = 150_000
TIERS = [15_000, 30_000, 60_000]  # the research team's own price bands, as boundaries
YEARS = ['2569', '2570']
PART_ITEMS = {'base_tuition_regular_semester'}
# Read against the notice on 2026-12-02 (the research team, through ChatGPT): all four are per semester and printed under
# the notice's own ภาคปกติ heading — medical joint programme (p.2, years 1 and 4-6), bilingual dentistry and pharmacy joint
# programme (p.3).
CONFIRMED = {
    'UFEE-4a6f485d5819dfb968a8': 'notice p.2 · แพทยศาสตรบัณฑิต โครงการร่วม ชั้นปี 1',
    'UFEE-cfb737bc877eaae53ffa': 'notice p.2 · แพทยศาสตรบัณฑิต โครงการร่วม ชั้นปี 4-6',
    'UFEE-981bbfe2844aae30aed9': 'notice p.3 · ทันตแพทยศาสตรบัณฑิต หลักสูตร 2 ภาษา',
    'UFEE-f23eac8c6a669da44428': 'notice p.3 · เภสัชศาสตรบัณฑิต โครงการร่วม',
}
UNNAMED = 'ไม่ระบุคณะ'
SPECIAL = r'special|สมทบ|พิเศษ|เสาร|อาทิตย|ค่ำ|นอกเวลา|weekend|evening|part[_ ]time'
REGULAR_ALSO = {'ภาคปกติ / ภาคสมทบ'}  # one amount the notice prints for the regular and the associate track alike
FOREIGN = re.compile(r'นักศึกษาต่างชาติ|นักศึกษาชาวต่างชาติ|ชาวต่างประเทศ|/\s*foreign\s*/|foreign[ _]students?|non[- ]?thai'
                     r'|international[ _]students?|category\[ต่างชาติ', re.I)


def level(s):
    s = s or ''
    if re.search(r'^bachelor|ปริญญาตรี', s): return 'ba'
    if re.search(r'^master|ปริญญาโท|graduate_diploma|ประกาศนียบัตรบัณฑิต', s): return 'ma'
    if re.search(r'doctor|ปริญญาเอก', s): return 'phd'
    if re.search(r'certificate|ประกาศนียบัตร', s): return 'cert'
    return 'oth'


def track(kind, mode=''):
    """The programme's track from its type (ประเภทหลักสูตร) and its study mode (รูปแบบเรียน/ขอบเขต) — the mode wins."""
    s, m = (kind or '').strip(), (mode or '').strip()
    if m and re.search(SPECIAL, m): return 'spec'
    if s in REGULAR_ALSO: return 'reg'
    if not s: return 'unk'
    if re.search(r'international|นานาชาติ|inter\b', s): return 'intl'
    if re.search(SPECIAL, s): return 'spec'
    if re.search(r'regular|ปกติ|^ไทย$|thai', s): return 'reg'
    return 'oth'


def foreign_payer(r):
    return bool(FOREIGN.search(' | '.join([r['ประเภทหลักสูตร'], r['รูปแบบเรียน/ขอบเขต'], r['รายการค่าเทอม'], r['ตำแหน่งในประกาศ']])))


def amount(s):
    s = (s or '').replace(',', '').strip()
    return float(s) if re.fullmatch(r'\d+(\.\d+)?', s) else None


def q(a, p):
    i = (len(a) - 1) * p
    lo, hi = int(i), min(int(i) + 1, len(a) - 1)
    return a[lo] if lo == hi else round(a[lo] + (a[hi] - a[lo]) * (i - lo))


def read_tab(d):
    manifest = json.load(open(os.path.join(d, 'manifest.json'), encoding='utf-8'))
    sha = {s['title']: s['csv_sha256'] for s in manifest['sheets']}
    path = os.path.join(d, TAB + '.csv')
    if hashlib.sha256(open(path, 'rb').read()).hexdigest() != sha[TAB]:
        sys.exit(f'{TAB}: CSV does not match the export manifest')
    rows = list(csv.reader(open(path, encoding='utf-8')))
    for i, r in enumerate(rows[:12]):
        if r and r[0] == 'fee_observation_id':
            head = r
            return [dict(zip(head, x)) for x in rows[i + 1:] if any(c.strip() for c in x)], sha[TAB]
    sys.exit(f'{TAB}: no header row')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tabs', required=True)
    ap.add_argument('--out', default='data/tuition.json')
    ap.add_argument('--universities', default='data/universities.json')
    ap.add_argument('--checked', required=True)
    a = ap.parse_args()

    known = {u['key'] for u in json.loads(pathlib.Path(a.universities).read_text(encoding='utf-8'))['universities']}
    rows, tab_sha = read_tab(a.tabs)
    seen = set()
    for r in rows:
        if r['fee_observation_id'] in seen:
            sys.exit(f"{TAB}: {r['fee_observation_id']} twice")
        seen.add(r['fee_observation_id'])
    for k in CONFIRMED:
        if k not in seen:
            sys.exit(f'{TAB}: a confirmed observation is gone ({k}); read the notice again before publishing')

    by = collections.defaultdict(lambda: {'n': 0, 'lv': collections.Counter(), 'ty': collections.Counter(), 'src': set(),
                                          'yr': set(), 'rows': []})
    foreign_left_out = 0
    for r in rows:
        key = r['university_reference_id'].strip()
        if not key:
            continue
        u = by[key]
        u['n'] += 1
        lv, ty = level(r['ระดับปริญญา']), track(r['ประเภทหลักสูตร'], r['รูปแบบเรียน/ขอบเขต'])
        u['lv'][lv] += 1
        u['ty'][ty] += 1
        if r['แหล่งประกาศ'].strip():
            u['src'].add(r['แหล่งประกาศ'].strip())
        if r['ปีการศึกษาตามแหล่ง'].strip() in YEARS:
            u['yr'].add(r['ปีการศึกษาตามแหล่ง'].strip())
        v = amount(r['บาทต่อภาค'])
        if lv == 'ba' and ty == 'reg' and v and v > 0:
            if foreign_payer(r):
                foreign_left_out += 1
                continue
            u['rows'].append((r['fee_observation_id'], r['คณะตามแหล่ง'].strip() or UNNAMED, r['รายการค่าเทอม'].strip(), v))

    out, dropped, part_left_out, held_total = {}, [], 0, 0
    for key, u in by.items():
        if key not in known:
            dropped.append(key)
            continue
        whole = [x for x in u['rows'] if x[2] not in PART_ITEMS]
        use = whole if whole else u['rows']
        part_left_out += len(u['rows']) - len(use)
        held = [x for x in use if x[3] >= REVIEW_MIN and x[0] not in CONFIRMED]
        use = [x for x in use if not (x[3] >= REVIEW_MIN and x[0] not in CONFIRMED)]
        held_total += len(held)
        values = sorted(x[3] for x in use)
        fac = collections.defaultdict(list)
        for _, f, _, v in use:
            fac[f].append(v)
        faculties = []
        for f, vs in fac.items():
            if f == UNNAMED:
                continue  # the institution's figure counts them; a row named “no faculty” is not a faculty
            vs.sort()
            faculties.append([f, len(vs), int(vs[0]), int(q(vs, 0.5)), int(vs[-1]), 0])
        faculties.sort(key=lambda r: (-r[3], -r[1], r[0]))  # the dearest faculty first: the strip reads top-down
        lv, ty = u['lv'], u['ty']
        out[key] = {
            'n': u['n'], 'v': len(values),
            'q': [int(values[0]), int(q(values, .25)), int(q(values, .5)), int(q(values, .75)), int(values[-1])] if values else [],
            'lv': [lv['ba'], lv['ma'], lv['phd'], lv['cert'], lv['oth']],
            'ty': [ty['reg'], ty['spec'], ty['intl'], ty['oth'], ty['unk']],
            'src': len(u['src']), 'yr': sorted(u['yr']), 'uc': len(held), 'f': faculties,
        }

    banded = [r for r in out.values() if r['q']]
    meta = {
        'dataset': TAB, 'tabSha256': tab_sha, 'unit': 'บาทต่อภาค', 'level': 'ปริญญาตรี ภาคปกติ',
        'years': YEARS, 'checkedOn': a.checked, 'tiers': TIERS, 'unitCheckMin': REVIEW_MIN,
        'counts': {
            'observations': sum(u['n'] for u in by.values()),
            'institutions': len(by), 'linked': len(out), 'withBand': len(banded),
            'values': sum(r['v'] for r in out.values()),
            'faculties': sum(len(r['f']) for r in out.values()),
            'unitCheck': held_total, 'confirmedHigh': len(CONFIRMED), 'partRowsLeftOut': part_left_out,
            'foreignRowsLeftOut': foreign_left_out,
            'sources': sum(r['src'] for r in out.values()),
        },
    }
    pathlib.Path(a.out).write_text(
        json.dumps({'meta': meta, 'uni': dict(sorted(out.items()))}, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    c = meta['counts']
    print(f"{a.out}: {c['linked']} institutions ({c['withBand']} with a figure), {c['faculties']} named faculties, "
          f"{c['values']} values, {c['partRowsLeftOut']} part-of-fee rows and {c['foreignRowsLeftOut']} foreign-student rows "
          f"left out, {c['unitCheck']} held for review"
          + (f", {len(dropped)} not in the institution file" if dropped else ''))


if __name__ == '__main__':
    main()
