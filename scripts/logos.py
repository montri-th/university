#!/usr/bin/env python3
"""The universities' marks: LOGO_LIBRARY rows + their files → assets/logos/ and `universities[].logo`.

  python3 -I scripts/logos.py --library LOGO_LIBRARY.csv --files <folder> [--check]

Adds the marks of the library's rows with `logo_status` = collected to data/universities.json without rebuilding the
rest (the full build calls `ship` too). Inputs are internal and never committed. For every row:
  - the file's SHA-256 must equal `logo_sha256`, and its university must be in the data;
  - an SVG may hold drawing only: no script, no link to another host, no embedded page;
  - the page draws a mark at most 112 × 32 px, so a picture wider or higher than 400 px, or heavier than 60 KB, is
    scaled down (never recoloured, never cropped) and kept as WebP; everything else ships as its source publishes it;
  - the plate is the one the library names (`recommended_surface`); a mark that would vanish on it stops the build.
The shipped file is named by its own SHA-256; `sourceSha256` names the file of the library when the two differ.
"""
import argparse, csv, hashlib, io, json, os, re, sys

MAX_SIDE, MAX_BYTES = 400, 60_000
PLATES = {'light': (255, 255, 255), 'dark': (0x18, 0x23, 0x27)}          # styles.css --logo-plate-light / --logo-plate-dark


def sha(b):
    return hashlib.sha256(b).hexdigest()


def iso(d):
    d = (d or '').strip()
    m = re.fullmatch(r'(\d{4})-(\d{2})-(\d{2}).*', d)
    if m:
        return f'{m[1]}-{m[2]}-{m[3]}'
    m = re.fullmatch(r'(\d{1,2})/(\d{1,2})/(\d{4})', d)
    return f'{int(m[3]):04d}-{int(m[1]):02d}-{int(m[2]):02d}' if m else ''


def page_url(u):
    u = (u or '').strip().split('\n')[0].strip()
    if not re.match(r'^https?://', u) or re.search(r'docs\.google\.com|drive\.google\.com|localhost|\.local/|/Users/|file:', u):
        return ''
    return u


def picture(name, data):
    """The mark as an RGBA picture (an SVG is drawn 400 px wide)."""
    from PIL import Image
    if name.lower().endswith('.svg'):
        import cairosvg
        data = cairosvg.svg2png(bytestring=data, output_width=MAX_SIDE)
    im = Image.open(io.BytesIO(data))
    im.load()
    return im.convert('RGBA')


def vanishes(im, plate):
    """The share of the drawn pixels that cannot be told from the plate (contrast under 1.6)."""
    small = im.copy()
    small.thumbnail((200, 200))

    def lum(c):
        v = [x / 255 for x in c]
        v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    ground, drawn, lost = lum(plate), 0, 0
    for r, g, b, a in list(small.convert("RGBA").getdata()) if not hasattr(small, "get_flattened_data") else small.get_flattened_data():
        if a < 128:
            continue
        k = a / 255
        x = lum([c * k + p * (1 - k) for c, p in zip((r, g, b), plate)])
        drawn += 1
        lost += (max(x, ground) + .05) / (min(x, ground) + .05) < 1.6
    return lost / drawn if drawn else 1


def ship(rows, folder, assets, write=True):
    """{entity_id: logo record}; writes assets/logos/<sha16>.<ext>. Stops at the first row that breaks a rule."""
    from PIL import Image
    out, files = {}, {}
    for r in rows:
        if r.get('logo_status', 'collected') != 'collected':
            continue
        name = os.path.basename(r['logo_filename'])
        path = next((p for p in (os.path.join(folder, r['logo_filename']), os.path.join(folder, name)) if os.path.exists(p)), '')
        if not path:
            sys.exit(f'logo {name}: not in {folder}')
        data = open(path, 'rb').read()
        if sha(data) != r['logo_sha256']:
            sys.exit(f'logo {name}: SHA-256 differs from LOGO_LIBRARY')
        ext = os.path.splitext(name)[1].lower()
        if ext == '.svg':
            t = data.decode('utf-8', 'replace')
            if re.search(r'<script|<foreignObject|\son\w+\s*=|(?:href|src)\s*=\s*["\'](?:https?:)?//|url\(\s*["\']?(?:https?:)?//', t, re.I):
                sys.exit(f'logo {name}: the SVG holds more than a drawing')
        im = picture(name, data)
        surface = r['recommended_surface']
        plate = 'dark' if surface == 'dark' else 'light'
        if vanishes(im, PLATES[plate]) > .97:
            sys.exit(f'logo {name}: nothing of it can be seen on the {plate} plate')
        # an SVG keeps its own size words; its drawn proportions are what the page needs
        w, h = im.size
        record = {'sha256': r['logo_sha256']}
        if len(data) > MAX_BYTES or (ext != '.svg' and max(w, h) > MAX_SIDE):
            k = min(1, MAX_SIDE / max(w, h))
            small = im.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS) if k < 1 else im
            buf = io.BytesIO()
            small.save(buf, 'WEBP', quality=92, method=6, exact=True)
            if len(buf.getvalue()) < len(data):
                data, ext, (w, h) = buf.getvalue(), '.webp', small.size
                record = {'sha256': sha(data), 'sourceSha256': r['logo_sha256']}
        file = f'assets/logos/{record["sha256"][:16]}{ext}'
        files[file] = data
        out[r['entity_id']] = {'file': file, **record, 'surface': surface, 'w': w, 'h': h,
                               'page': page_url(r['logo_source_url']), 'checked': iso(r['logo_checked_on'])}
        if not out[r['entity_id']]['page'] or not out[r['entity_id']]['checked']:
            sys.exit(f'logo {name}: no public page or no day')
    if write:
        os.makedirs(os.path.join(assets, 'logos'), exist_ok=True)
        for file, data in files.items():
            open(os.path.join(assets, 'logos', os.path.basename(file)), 'wb').write(data)
    return out, files


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--library', required=True)
    ap.add_argument('--files', required=True)
    ap.add_argument('--root', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.library, encoding='utf-8')))
    logos, files = ship(rows, a.files, os.path.join(a.root, 'assets'), write=not a.check)
    path = os.path.join(a.root, 'data', 'universities.json')
    raw = open(path, encoding='utf-8').read()
    data = json.loads(raw)
    known = {u['key']: u for u in data['universities']}
    lost = sorted(set(logos) - set(known))
    if lost:
        sys.exit(f'logos of universities the data does not hold: {lost}')
    for k, logo in logos.items():
        known[k]['logo'] = logo
    n = sum(1 for u in data['universities'] if u['logo'])
    note = data['meta']['context']['logos']
    note['added'] = {'tab': 'LOGO_LIBRARY', 'checked': max(x['checked'] for x in logos.values()), 'files': len(logos)}
    note['files'] = n
    text = json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ('\n' if raw.endswith('\n') else '')
    rp = os.path.join(a.root, 'data', 'build-report.json')
    rep_raw = open(rp, encoding='utf-8').read()
    rep = json.loads(rep_raw)
    rep['checks']['logos'] = n
    rep_text = json.dumps(rep, ensure_ascii=False, indent=1) + ('\n' if rep_raw.endswith('\n') else '')
    if a.check:
        same = text == raw and rep_text == rep_raw and all(
            open(os.path.join(a.root, f), 'rb').read() == b for f, b in files.items())
        print('same bytes' if same else 'DIFFERENT')
        sys.exit(0 if same else 1)
    open(path, 'w', encoding='utf-8').write(text)
    open(rp, 'w', encoding='utf-8').write(rep_text)
    print(json.dumps({'added': len(logos), 'withLogo': n, 'universities': len(data['universities']),
                      'bytes': sum(map(len, files.values())), 'webp': sum(f.endswith('.webp') for f in files)}))


if __name__ == '__main__':
    main()
