/**
 * Enrolment change — is the student market round a campus growing or shrinking? The question every developer,
 * operator, appraiser and bank asks before a student building, and the one no source in PRODUCT_STATEMENT.md §2.3
 * answers on a map: the MHESI files are separate semester snapshots, and nobody lines up the same unit across them.
 *
 * Reading (DATA_METHOD.md §2a): the same academic unit (19_UNIT_PERIOD_STATS.academic_unit_context_id) reporting in
 * semester 2 of academic year 2567 and in semester 2 of 2568 — one year apart, the same semester, all study years
 * combined, as the file reports them. A unit, a university, a province or a type adds up only those matched academic
 * units in each period (`prev`, `cur`), so a faculty that opened, closed or changed its reporting name moves neither
 * side; the share of today's students that the comparison covers is said beside it. 2568/1 is in the tab too and is
 * never set beside a second semester: a first semester always holds more students than the second of its year.
 *
 * States (LDS EVID-05): measured · small base (fewer than TREND_MIN_BASE matched students in 2567/2 — a percentage on so
 * few people swings on one faculty, so the change is said in people and drawn without a colour) · no data (no academic
 * unit reports in both semesters). Never a 0 % for a missing comparison.
 *
 * Colour: LDS 0.9.7 `delta` (js/scales.js#DELTA_SCALE), symmetric about zero change at sample 20, its ends at
 * ±TREND_DOMAIN %. A change beyond an end takes the end sample and keeps its exact figure in text, with the legend
 * saying “or more” — explicit, never a silent clamp (the family's outlier policy). Colour never carries alone: every
 * change carries its sign, an arrow and the side of its bar. A decrease is not called bad nor an increase good.
 */
import {DELTA_SCALE, RAMP_STEPS, inkFor} from './scales.js';

export const TREND_DOMAIN = 10;       // ±10 % — the ramp's ends
export const TREND_MIN_BASE = 1000;   // matched students in 2567/2 below which a percentage is not drawn (province, university, unit, type)
export const TREND_MIN_BASE_FACULTY = 200; // the same for one faculty: most faculties are far smaller than a campus (median 467)
const PIVOT = 20;

const NUM = new Intl.NumberFormat('th-TH', {maximumFractionDigits: 0});
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
/** “+2.2%” · “−3.6%” (a true minus sign) · “0.0%”. */
export function pctText(p) {
  if (!Number.isFinite(p)) return '';
  const r = Math.round(p * 10) / 10;
  return `${r > 0 ? '+' : r < 0 ? '−' : ''}${Math.abs(r).toFixed(1)}%`;
}
/** “+34,549” · “−12,138” people. */
export function deltaText(d) {
  if (!Number.isFinite(d)) return '';
  return `${d > 0 ? '+' : d < 0 ? '−' : ''}${NUM.format(Math.abs(Math.round(d)))}`;
}
/** The change in people as words: “+34,549 คน” · “−12,138 คน” · “ไม่เปลี่ยน” (a zero change is a measurement, never “0 คน”). */
export const peopleText = d => (Number.isFinite(d) ? (Math.round(d) === 0 ? 'ไม่เปลี่ยน' : `${deltaText(d)} คน`) : '');
export const arrowOf = p => (p > 0 ? '▲' : p < 0 ? '▼' : '◆');

/** Pure: the change of an aggregate of matched students. */
export function changeOf(prev, cur, {minBase = TREND_MIN_BASE} = {}) {
  if (!(prev > 0) || !Number.isFinite(cur)) return {prev: prev || 0, cur: cur || 0, delta: null, pct: null, state: 'no_data'};
  const delta = cur - prev;
  return {prev, cur, delta, pct: (delta / prev) * 100, state: prev < minBase ? 'small_base' : 'measured'};
}

/** Pure: matched students of a list of units ({prev, cur}) — the units' own sums, never across periods. */
export function sumChange(units, opts) {
  let prev = 0, cur = 0;
  for (const u of units || []) { if (u?.prev > 0) { prev += u.prev; cur += u.cur || 0; } }
  return changeOf(prev, cur, opts);
}

/** Pure: the `delta` sample of a percentage — 20 at zero, 0 at −TREND_DOMAIN or less, 40 at +TREND_DOMAIN or more. */
export function deltaIndex(pct, domain = TREND_DOMAIN) {
  if (!Number.isFinite(pct)) return PIVOT;
  const i = PIVOT + Math.round((pct / domain) * PIVOT);
  return Math.max(0, Math.min(RAMP_STEPS - 1, i));
}
export const deltaFill = (pct, domain) => DELTA_SCALE.lut[deltaIndex(pct, domain)];
/** Pure: true when a change sits beyond an end of the ramp (its colour is the end sample; its figure stays exact). */
export const beyondDomain = (pct, domain = TREND_DOMAIN) => Number.isFinite(pct) && Math.abs(pct) > domain;

/** Pure: a change → {state, fill, ink, outline} for a map frame or a bar (no-data and small base never get a ramp colour). */
export function classifyChange(c) {
  if (!c || c.state === 'no_data') return {state: 'no_data', fill: DELTA_SCALE.noData, ink: '#182327', outline: null};
  if (c.state === 'small_base') return {state: 'small_base', fill: DELTA_SCALE.noData, ink: '#182327', outline: DELTA_SCALE.zeroOutline};
  const fill = deltaFill(c.pct);
  return {state: 'measured', fill, ink: inkFor(fill), outline: null};
}

/** The legend model (js/scales.js#rampLegendHTML shape): all 41 samples, ticks at the two ends and at zero change. */
export function changeRampModel(domain = TREND_DOMAIN) {
  return {
    lut: [...DELTA_SCALE.lut], steps: RAMP_STEPS, min: -domain, max: domain, unit: '%',
    format: v => pctText(v),
    ariaLabel: `${RAMP_STEPS} ระดับสีตามการเปลี่ยนแปลง ตั้งแต่ลดลง ${Math.abs(domain).toFixed(1)}% หรือมากกว่า ถึงเพิ่มขึ้น ${Math.abs(domain).toFixed(1)}% หรือมากกว่า`,
    // short ticks that still say the ends hold everything beyond them (≤ / ≥): the accessible name says it in words
    ticks: [{index: 0, label: `≤ −${Math.abs(domain)}%`}, {index: PIVOT, label: '0%'}, {index: RAMP_STEPS - 1, label: `≥ +${Math.abs(domain)}%`}],
    levels: [-domain, 0, domain], zero: {fill: DELTA_SCALE.noData},
  };
}

/**
 * One diverging bar per row on a shared scale: a zero line in the middle, the bar to the left for a decrease and to the
 * right for an increase, as long as the change up to the ramp's end, in the change's own `delta` sample; the arrow, the
 * signed percentage and the signed number of people in text beside it. rows: [{label, change, id?, title?}].
 * A row whose comparison is a small base shows its change in people only; one with no comparison is left out.
 */
export function changeBarsHTML(rows, {action = '', domain = TREND_DOMAIN, ariaLabel = '', gapAfter = -1, gapText = ''} = {}) {
  const shown = (rows || []).filter(r => r.change && r.change.state !== 'no_data');
  if (!shown.length) return '';
  const body = shown.map((r, i) => {
    const gap = i === gapAfter + 1 && gapText ? `<li class="chg-gap" aria-hidden="true"><span>⋯</span> <span>${esc(gapText)}</span></li>` : '';
    const c = r.change, measured = c.state === 'measured';
    const share = measured ? Math.min(1, Math.abs(c.pct) / domain) : 0;
    const left = c.pct < 0, width = (share * 50).toFixed(2);
    const fill = measured ? deltaFill(c.pct, domain) : DELTA_SCALE.noData;
    const words = measured ? `${arrowOf(c.pct)} ${pctText(c.pct)}` : peopleText(c.delta);
    const title = r.title || `${r.label} · ${measured ? `${pctText(c.pct)} · ` : ''}${peopleText(c.delta)} · จาก ${NUM.format(c.prev)} เป็น ${NUM.format(c.cur)} คน`;
    const bar = measured && share > 0
      ? `<span class="chg-bar${left ? ' is-down' : ' is-up'}" style="${left ? 'right' : 'left'}:50%;width:${width}%;background:${fill}"></span>` : '';
    const tag = action && r.id ? 'button' : 'span';
    const attrs = action && r.id ? ` type="button" class="chg-row chg-row-link" data-action="${esc(action)}" data-id="${esc(r.id)}" aria-label="${esc(title)}"` : ` class="chg-row" title="${esc(title)}"`;
    return `${gap}<li><${tag}${attrs}><span class="chg-name">${esc(r.label)}</span><span class="chg-track" aria-hidden="true"><span class="chg-zero"></span>${bar}</span>
      <span class="chg-value data-number${measured ? (left ? ' is-down' : ' is-up') : ''}">${esc(words)}</span></${tag}></li>`;
  }).join('');
  return `<ul class="chg-strip"${ariaLabel ? ` aria-label="${esc(ariaLabel)}"` : ''}>${body}</ul>`;
}

/** The headline of a change: the arrow and percentage large, then the people and the two semesters. */
export function changeHeadlineHTML(c, {coverage = null} = {}) {
  if (!c || c.state === 'no_data') return '';
  const measured = c.state === 'measured';
  const dir = !measured ? '' : c.pct < 0 ? ' is-down' : ' is-up';
  const big = measured ? `${arrowOf(c.pct)} ${pctText(c.pct)}` : peopleText(c.delta);
  const people = measured ? peopleText(c.delta) : '';
  const cover = Number.isFinite(coverage) ? ` · เทียบได้ ${Math.round(coverage * 100)}% ของนักศึกษาวันนี้` : '';
  return `<p class="chg-headline"><span class="chg-headline-value data-number${dir}">${esc(big)}</span>${people ? ` <span class="chg-headline-people data-number">${esc(people)}</span>` : ''}</p>
    <p class="hint chg-basis">${esc(NUM.format(c.prev))} → ${esc(NUM.format(c.cur))} คนในหน่วยเดียวกัน${esc(cover)}</p>`;
}

/**
 * Pure: the trend of a scope of units — the overview (national or one province) under the current filters.
 * {total, coverage, byType: [{label, id, change}], withoutOpen?: {change, excluded: [university names]},
 *  provinces?: [{code, label, change}], shrinking?, measured?, universities?: [{id, label, change}]}
 */
export function buildTrend(units, {province = '', types = [], nameOf = c => c, universities = []} = {}) {
  const total = sumChange(units);
  const students = (units || []).reduce((n, u) => n + (u.students || 0), 0);
  const coverage = students > 0 ? total.cur / students : null;
  const byType = types.map(t => ({id: t.id, label: t.short || t.th, title: t.th, change: sumChange(units.filter(u => u.type?.id === t.id))}))
    .filter(r => r.change.state !== 'no_data').sort((a, b) => order(b.change) - order(a.change));
  const out = {total, coverage, byType};
  // The open-admission universities report every student in their unit's province (the students' Aha shows its share
  // without them too): the same change without them, where the scope holds them and something else
  const open = (units || []).filter(u => u.type?.id === 'open');
  if (open.length && open.length < units.length) {
    const change = sumChange(units.filter(u => u.type?.id !== 'open'));
    if (change.state !== 'no_data') out.withoutOpen = {change, excluded: [...new Set(open.map(u => u.uni?.name).filter(Boolean))]};
  }
  if (!province) {
    const by = new Map();
    for (const u of units || []) { if (!by.has(u.province)) by.set(u.province, []); by.get(u.province).push(u); }
    out.provinces = [...by].map(([code, list]) => ({id: code, code, label: nameOf(code), change: sumChange(list)}))
      .filter(r => r.change.state !== 'no_data').sort((a, b) => order(b.change) - order(a.change));
    const measured = out.provinces.filter(r => r.change.state === 'measured');
    out.measured = measured.length;
    out.shrinking = measured.filter(r => r.change.pct < 0).length;
  } else {
    out.universities = (universities || []).map(u => ({id: u.id, label: u.name, change: changeOf(u.prev, u.cur)}))
      .filter(r => r.change.state !== 'no_data').sort((a, b) => order(b.change) - order(a.change));
  }
  return out;
}
/**
 * Pure: the rows with the largest change in people, for the change view's Aha — at most `n`, never cutting through a tie
 * (js/area-insight.js#topWithoutTie, the same rule as the students' Aha). `falls` keeps measured decreases only.
 */
export function largestChanges(rows, {n = 3, falls = false} = {}) {
  const pool = (rows || []).filter(r => r.change && Number.isFinite(r.change.delta) && r.change.delta !== 0
    && (falls ? r.change.state === 'measured' && r.change.delta < 0 : r.change.state !== 'no_data'));
  const size = r => (falls ? -r.change.delta : Math.abs(r.change.delta));
  pool.sort((a, b) => size(b) - size(a) || String(a.label).localeCompare(String(b.label), 'th'));
  if (pool.length <= n) return pool;
  let k = n;
  while (k > 0 && size(pool[k - 1]) === size(pool[k])) k--;
  return pool.slice(0, k);
}

/** Comparator: the biggest increase first, the biggest decrease last, small bases after every measured change. */
export const byChange = (a, b) => order(b.change) - order(a.change);
/** Sort key: measured changes by percentage, then small bases by people (they never outrank a measured change). */
function order(c) { return c.state === 'measured' ? c.pct : c.state === 'small_base' ? -1e6 + (c.delta || 0) / 1e6 : -2e6; }

/**
 * Pure: a unit's faculties for the trend, with each confirmed split (`unit.groups`, 46_UNIT_CONTINUITY) as one more row
 * — its new faculties together (“A + B”) against the faculty they continue. The parts keep no figure of their own.
 */
export function trendFaculties(unit) {
  const fs = unit?.faculties || [];
  return [...fs, ...(unit?.groups || []).map(g => {
    const parts = g.faculties.map(i => fs[i]).filter(Boolean);
    return {name: parts.map(f => f.name).join(' + '), students: parts.reduce((n, f) => n + f.students, 0), prev: g.prev, group: true};
  })];
}

/** Pure: the trend of a set of faculties ({name, students, prev}) — faculties reporting in both semesters only. */
export function facultyTrend(faculties, {unitLabel = null} = {}) {
  return (faculties || []).filter(f => f.prev > 0).map(f => ({
    id: '', label: unitLabel ? `${f.name} · ${unitLabel(f)}` : f.name,
    change: changeOf(f.prev, f.students, {minBase: TREND_MIN_BASE_FACULTY}),
  })).sort((a, b) => order(b.change) - order(a.change));
}
