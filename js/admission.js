/**
 * Seats offered in round 3 of TCAS 2569 (data/admission.json, built by scripts/build-admission.py from tab
 * 47_TCAS69_ROUND3 of the research master, which transcribes the CUPT round-3 table of 2026-06-10).
 *
 * What a figure is: the seats the CUPT table offers in round 3 (Admission) of one admission year, counted once per seat
 * pool — rows of one programme split by score criteria or tied by a joint-admission code share one pool, so the rows
 * are never added up. Never the year's admissions (rounds 1, 2 and 4 are not in the tab), never the students who will
 * enrol, never a capacity, a demand or a share of the students in the file, and never divided by them.
 *
 * Where it is shown (owner 2026-12-03: show seat counts in university and province panels): a university's panel, by the faculty the table
 * names and by the province of its reporting units; a province's panel, the seats placed in it. The table names a
 * campus, not a reporting unit: the research team gives every row the reporting unit that reports that campus
 * (`institution_context_id`, owner 2026-12-04), and a pool is placed in the province of its rows' units when they lie in
 * one (`pv`); a pool that cannot be placed stays with its university (`up`) — never placed by a campus name. A file
 * without the placement falls back to the universities whose every reporting unit lies in the province. Not on the map.
 *
 * The bars are lengths in the university's own series colour (as the faculty bars of the student file); the value is
 * always printed beside them, so colour never carries the figure.
 */

const NUM = new Intl.NumberFormat('th-TH');
const num = v => NUM.format(Math.round(v || 0));
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const nw = s => `<span class="nowrap">${s}</span>`;
const pic = (kind, cls = '') => `<i class="${cls ? `${cls} ` : ''}pictogram pic-${esc(kind)}" aria-hidden="true"></i>`;
/** The faculty bucket of a pool whose rows name several faculties (scripts/build-admission.py#SHARED). */
export const SHARED_FACULTY = 'หลายคณะร่วมกัน';
const TH_MONTHS = ['ม.ค.', 'ก.พ.', 'มี.ค.', 'เม.ย.', 'พ.ค.', 'มิ.ย.', 'ก.ค.', 'ส.ค.', 'ก.ย.', 'ต.ค.', 'พ.ย.', 'ธ.ค.'];
const thaiDate = iso => {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || '');
  return m ? `${Number(m[3])} ${TH_MONTHS[Number(m[2]) - 1]} ${Number(m[1]) + 543}` : '';
};

/**
 * Pure: a model of the file — {meta, byUni: Map(key → record), universities, seats}. A record is
 * {seats, rows, programmes, unresolved, noSeats, faculties: [{name, seats, programmes}]}.
 */
export function decodeAdmission(json) {
  const meta = json?.meta || {};
  const byUni = new Map();
  for (const [key, r] of Object.entries(json?.uni || {})) {
    byUni.set(key, {seats: r.s || 0, rows: r.n || 0, programmes: r.p || 0, unresolved: r.u || 0, noSeats: r.ns || 0,
      faculties: (r.f || []).map(([name, seats, programmes]) => ({name, seats, programmes})),
      byProvince: r.pv || null, unplaced: r.up || 0});
  }
  const placement = [...byUni.values()].some(r => r.byProvince);
  return {meta, byUni, universities: byUni.size, seats: meta.counts?.seats || 0, placement};
}

/** The heading every admission figure carries: the round, the year and the table it comes from. */
export function admissionLabel(meta = {}) {
  return `จำนวนรับ TCAS ${meta.year || '2569'} รอบ ${meta.round || '3'}`;
}

/** The source as the provenance line names it. */
export function admissionSource(meta = {}) {
  const d = thaiDate(meta.source?.publishedOn || '');
  return `${meta.source?.th || 'ตาราง TCAS รอบ 3 ของ ทปอ.'}${d ? ` ${d}` : ''}`;
}

function bars(rows, {series = 1, max = 1, label = ''} = {}) {
  return `<ul class="mix-list admission-bars" aria-label="${esc(label)}">${rows.map(r => `
    <li title="${esc(r.title)}"><span class="mix-label">${esc(r.name)}</span>
      <span class="mix-track" aria-hidden="true"><span class="mix-fill category-${series}" style="width:${Math.max(3, Math.round((r.seats / Math.max(1, max)) * 100))}%"></span></span>
      <span class="mix-value data-number">${num(r.seats)}</span></li>`).join('')}</ul>`;
}

/**
 * A university's round-3 seats: the total, then one bar per faculty the table names (at most `limit`, the rest
 * counted). '' when the university has no row in the table.
 */
export function admissionUniversityHTML(rec, {meta = {}, series = 1, limit = 12, nameOf = c => c} = {}) {
  if (!rec || !rec.rows) return '';
  const label = admissionLabel(meta);
  const shown = rec.faculties.slice(0, limit);
  const rows = shown.map(f => ({name: f.name, seats: f.seats,
    title: `${f.name} · ${num(f.seats)} ที่นั่ง · ${num(f.programmes)} หลักสูตร · ${label}`}));
  const rest = rec.faculties.length - shown.length;
  const apart = rec.unresolved + rec.noSeats;
  // seats of a university with units in several provinces, by the province of the unit that reports each campus
  const provs = Object.entries(rec.byProvince || {});
  const where = provs.length > 1 || (provs.length && rec.unplaced) ? `<p class="hint admission-where">ตามจังหวัดของหน่วยรายงาน ${provs.map(([code, n]) =>
    nw(`<span class="place-name">${esc(nameOf(code))}</span> <strong class="data-number">${num(n)}</strong>`)).join(' · ')}${rec.unplaced ? ` · ${nw(`ยังไม่ระบุจังหวัด <strong class="data-number">${num(rec.unplaced)}</strong>`)}` : ''}</p>` : '';
  return `<section class="panel-section admission-section"><div class="section-heading"><h3>${pic('programme')}${esc(label)}</h3><span class="hint">ที่นั่ง</span></div>
    <p class="admission-total">${nw(`<strong class="data-number">${num(rec.seats)}</strong> ที่นั่ง`)} <span class="hint">${nw(`${num(rec.programmes)} หลักสูตร`)} · ${nw(`${num(rec.faculties.filter(f => f.name !== SHARED_FACULTY).length)} คณะ`)}</span></p>
    ${where}
    ${rows.length ? bars(rows, {series, max: shown[0]?.seats || 1, label: `${label} ตามคณะ (ที่นั่ง)`}) : ''}
    ${rest > 0 ? `<p class="hint">อีก ${num(rest)} คณะ</p>` : ''}
    ${apart > 0 ? `<p class="hint">อีก ${num(apart)} แถวในตารางไม่ได้ระบุที่นั่งแยก</p>` : ''}</section>`;
}

/**
 * A province's universities with round-3 seats placed in it: those whose every reporting unit lies in the province.
 * `universities` are the universities with units in the province (each {id, name, series, uni: {units}}). The others
 * are counted (their names in the line's title); their seats are on their own panels.
 */
export function admissionProvinceHTML(universities, admission, {province = '', limit = 10} = {}) {
  if (!admission?.byUni?.size || !province) return '';
  const label = admissionLabel(admission.meta);
  const placed = [], elsewhere = [];
  for (const u of universities || []) {
    const rec = admission.byUni.get(u.id);
    if (!rec || !rec.rows) continue;
    if (admission.placement) {
      // the seats the research team placed in this province by reporting unit; a university whose seats here cannot
      // be placed (a pool without a unit, or across provinces) is counted
      const here = rec.byProvince?.[province] || 0;
      if (here > 0) placed.push({u, rec, seats: here});
      if (rec.unplaced > 0) elsewhere.push({u, rec});
      continue;
    }
    const units = u.uni?.units || [];
    (units.length && units.every(x => x.province === province) ? placed : elsewhere).push({u, rec, seats: rec.seats});
  }
  if (!placed.length && !elsewhere.length) return '';
  placed.sort((a, b) => b.seats - a.seats || a.u.name.localeCompare(b.u.name, 'th'));
  const shown = placed.slice(0, limit);
  const list = shown.length ? `<ul class="mix-list admission-bars" aria-label="${esc(label)} ตามมหาวิทยาลัย (ที่นั่ง)">${shown.map(({u, seats}) => `
    <li><button type="button" class="mix-row" data-action="select-uni" data-id="${esc(u.id)}" title="${esc(u.name)} · ${num(seats)} ที่นั่ง · ${esc(label)}"><span class="mix-label">${esc(u.name)}</span>
      <span class="mix-track" aria-hidden="true"><span class="mix-fill category-${u.series}" style="width:${Math.max(3, Math.round((seats / Math.max(1, shown[0].seats)) * 100))}%"></span></span>
      <span class="mix-value data-number">${num(seats)}</span></button></li>`).join('')}</ul>` : '';
  const more = placed.length > shown.length ? `<p class="hint">อีก ${num(placed.length - shown.length)} มหาวิทยาลัย</p>` : '';
  // seats that cannot be placed in this province: counted here, on the university's own panel (the ranking opens it)
  const others = elsewhere.length ? `<p class="hint admission-elsewhere" title="${esc(elsewhere.map(({u}) => u.name).join(' · '))}">${admission.placement
    ? `อีก ${num(elsewhere.length)} มหาวิทยาลัยมีที่นั่งที่ยังระบุจังหวัดไม่ได้ ดูในหน้ามหาวิทยาลัย`
    : `อีก ${num(elsewhere.length)} มหาวิทยาลัยมีหน่วยรายงานหลายจังหวัด ดูจำนวนรับในหน้ามหาวิทยาลัย`}</p>` : '';
  const count = new Set([...placed, ...elsewhere].map(x => x.u.id)).size;
  // placed by reporting unit, the province's seats add up: the total first, as on a university's panel
  const total = admission.placement && placed.length
    ? `<p class="admission-total">${nw(`<strong class="data-number">${num(placed.reduce((n, x) => n + x.seats, 0))}</strong> ที่นั่ง`)} <span class="hint">${nw(`${num(placed.length)} มหาวิทยาลัย`)}</span></p>` : '';
  return `<section class="panel-section admission-section"><div class="section-heading"><h3>${pic('programme')}${esc(label)}</h3><span class="hint">${admission.placement ? 'ที่นั่ง' : nw(`${num(count)} มหาวิทยาลัย`)}</span></div>
    ${total}${list}${more}${others}</section>`;
}

/** The whole country: one fact line — how many universities the table covers and their seats. */
export function admissionNationalHTML(admission) {
  if (!admission?.byUni?.size) return '';
  const m = admission.meta;
  return `<p class="fact-line">${pic('programme', 'fact-icon')}${esc(admissionLabel(m))} ${nw(`<strong class="data-number">${num(admission.seats)}</strong> ที่นั่ง`)} จาก ${nw(`${num(admission.universities)} มหาวิทยาลัย`)}</p>`;
}
