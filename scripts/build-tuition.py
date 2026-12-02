#!/usr/bin/env python3
"""data/tuition.json — published tuition per semester, by institution and by the faculty the notice names.

Reads two aggregate files prepared from tab 42_TUITION_TIERS of the research master (the tab the research team
built for this purpose: "ระดับราคาค่าเทอม · บาทต่อภาคการศึกษา", academic years 2569-2570, each row carrying its
own source notice and its position in it). The research sheet itself is never copied into this repository, so the
aggregates arrive as two text files whose rows are:

  uni.txt  university_reference_id | observations | values | min,p25,med,p75,max | ba,ma,phd,cert,oth |
           reg,spec,intl,oth,unk | sources | years | faculties [| unit-check]
  fac.txt  uniref(8) | faculty as the notice names it | values | min,med,max [| unit-check]

Only bachelor's-degree rows whose programme type the notice calls regular ("ภาคปกติ") carry into min/median/max:
one grain, one comparable figure. The other rows stay as counts beside it (ty/lv), so a reader can see how much of
an institution's notice the figure speaks for. An amount at or above UNIT_CHECK_MIN is read against the institution's
own notice before it is published, because at that distance from the rest (a 99th percentile of 60,600) a
per-semester label is worth checking. `uc` counts the ones still unresolved, which the panel names and leaves out of
the figures; an amount the notice confirms carries like any other. In this reading all four such amounts were
checked on 2026-12-02 and confirmed, so `uc` is 0.

Positional values only — the smallest, the quartiles, the largest, each one an amount a notice actually states.
Nothing here is a mean, and no figure crosses an institution: the published notices price a programme at a
faculty in a year, and that is the boundary every number keeps.

  python3 -I scripts/build-tuition.py --uni <uni.txt> --fac <fac.txt> --out data/tuition.json --checked 2026-12-02
"""
import argparse
import json
import pathlib
import sys

UNIT_CHECK_MIN = 150_000
TIERS = [15_000, 30_000, 60_000]  # the research team's own price bands, as boundaries
YEARS = ['2569', '2570']


def ints(text):
    return [int(x) for x in text.split(',')] if text and text != '-' else []


def read_uni(path):
    out = {}
    for line in pathlib.Path(path).read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        p = line.split('|')
        if len(p) < 9:
            sys.exit(f'uni row has {len(p)} fields, expected 9 or 10: {line[:60]}')
        out[p[0]] = {
            'n': int(p[1]), 'v': int(p[2]), 'q': ints(p[3]),
            'lv': ints(p[4]), 'ty': ints(p[5]), 'src': int(p[6]),
            'yr': [y for y in p[7].split('+') if y in YEARS],
            'uc': int(p[9]) if len(p) > 9 and p[9] else 0, 'f': [],
        }
    return out


def read_fac(path):
    rows = []
    for line in pathlib.Path(path).read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        p = line.split('|')
        if len(p) < 4:
            sys.exit(f'faculty row has {len(p)} fields, expected 4 or 5: {line[:60]}')
        q = ints(p[3])
        rows.append((p[0], p[1], int(p[2]), q, int(p[4]) if len(p) > 4 and p[4] else 0))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--uni', required=True)
    ap.add_argument('--fac', required=True)
    ap.add_argument('--out', default='data/tuition.json')
    ap.add_argument('--universities', default='data/universities.json')
    ap.add_argument('--checked', required=True)
    a = ap.parse_args()

    known = {u['key'] for u in json.loads(pathlib.Path(a.universities).read_text(encoding='utf-8'))['universities']}
    uni = read_uni(a.uni)
    short = {}
    for key in uni:
        s = key[7:15]
        if s in short:
            sys.exit(f'two institutions share the short id {s}')
        short[s] = key

    faculties = 0
    for s, name, n, q, uc in read_fac(a.fac):
        key = short.get(s)
        if not key:
            sys.exit(f'faculty row names an institution the institution file does not: {s}')
        if n <= 0 or len(q) != 3:
            continue
        uni[key]['f'].append([name, n, q[0], q[1], q[2], uc])
        faculties += 1

    out, dropped = {}, []
    for key, rec in uni.items():
        if key not in known:
            dropped.append(key)
            continue
        # the dearest faculty first: a reader scanning the strip reads top-down
        rec['f'].sort(key=lambda r: (-r[3], -r[1], r[0]))
        if len(rec['q']) != 5:
            rec['q'] = []
        out[key] = rec

    banded = [r for r in out.values() if r['q']]
    meta = {
        'dataset': '42_TUITION_TIERS', 'unit': 'บาทต่อภาค', 'level': 'ปริญญาตรี ภาคปกติ',
        'years': YEARS, 'checkedOn': a.checked, 'tiers': TIERS, 'unitCheckMin': UNIT_CHECK_MIN,
        'counts': {
            'observations': sum(r['n'] for r in uni.values()),
            'institutions': len(uni), 'linked': len(out), 'withBand': len(banded),
            'values': sum(r['v'] for r in out.values()),
            'faculties': sum(len(r['f']) for r in out.values()),
            'unitCheck': sum(r['uc'] for r in uni.values()),
            'sources': sum(r['src'] for r in out.values()),
        },
    }
    pathlib.Path(a.out).write_text(
        json.dumps({'meta': meta, 'uni': out}, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    print(f"{a.out}: {meta['counts']['linked']} institutions "
          f"({meta['counts']['withBand']} with a figure), {meta['counts']['faculties']} faculty rows, "
          f"{meta['counts']['values']} values, {meta['counts']['unitCheck']} held for a unit check"
          + (f", {len(dropped)} not in the institution file" if dropped else ''))


if __name__ == '__main__':
    main()
