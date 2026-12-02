/**
 * Published tuition per semester (data/tuition.json, built by scripts/build-tuition.py from tab 42_TUITION_TIERS):
 * the figure the four user groups of PRODUCT_STATEMENT.md cannot get anywhere else beside a student count. The MHESI
 * open data says how many students a province holds; the universities' own notices say what a semester costs; nobody
 * joins them. This file is that join, read as the notices wrote it.
 *
 * Grain: bachelor's degree, programme type “ภาคปกติ” as the notice labels it, one amount per line of one notice for
 * one faculty in one academic year (2569–2570). Positional values only — the smallest, the quartiles, the largest,
 * each an amount a notice actually states. No mean, no figure crossing an institution, nothing summed.
 *
 * The axis (TUITION_BANDS): the research team published its amounts against four price bands — under 15,000 ·
 * 15,000 to under 30,000 · 30,000 to under 60,000 · 60,000 and over. Those thresholds are the axis, one equal
 * segment each, because they are the unit of meaning here and because most Thai bachelor's fees sit inside one
 * narrow band that a plain linear axis to the maximum would squeeze into a tenth of the width. The axis starts at 0
 * (not truncated), every boundary is labelled, and its top is the largest amount actually read (`axisTop`), never a
 * clamp. That is what the LDS `price` family asks for: `classificationMethod` “consumer supplied with exact
 * thresholds and unit”.
 *
 * Colour: LDS 0.9.7 `price` (js/scales.js#PRICE_SCALE, parity-checked), the sample of the amount's own position on
 * that axis — the value's colour, not its rank among the others, so the same baht is the same colour in every panel.
 * Colour is never the only carrier: the bar's position, the figure in text and the row's accessible name say the
 * same thing. The family's own note is the reading, and this product keeps to it — a higher fee is magnitude, not
 * quality, income or spending power. A fee is what a university charges, and that is all it is here.
 */
import {PRICE_SCALE, RAMP_STEPS, inkFor} from './scales.js';

/** The research team's own published price bands (บาท/ภาค), the thresholds of the axis. */
export const TUITION_BANDS = Object.freeze([15000, 30000, 60000]);
const BAHT = new Intl.NumberFormat('th-TH', {maximumFractionDigits: 0});
export const baht = v => (Number.isFinite(v) ? BAHT.format(Math.round(v)) : '');
/** “15,000” / “1.2 แสน” is never used: a fee is said in full, as the notice states it. */
export const bandLabels = top => [...TUITION_BANDS, top].map(baht);

/**
 * Pure: a model of the file — {meta, byUni: Map(key → record), axisTop, medians: sorted, withBand}.
 * A record is {n, v, q: [min, p25, med, p75, max], lv, ty, src, yr, uc, f: [{name, n, min, med, max, uc}]}.
 */
export function decodeTuition(json) {
  const meta = json?.meta || {};
  const byUni = new Map();
  let axisTop = 0;
  for (const [key, r] of Object.entries(json?.uni || {})) {
    const faculties = (r.f || []).map(([name, n, min, med, max, uc]) => ({name, n, min, med, max, uc: uc || 0}));
    const q = Array.isArray(r.q) && r.q.length === 5 ? r.q : null;
    byUni.set(key, {n: r.n || 0, v: r.v || 0, q, lv: r.lv || [], ty: r.ty || [], src: r.src || 0,
      yr: r.yr || [], uc: r.uc || 0, faculties});
    if (q) axisTop = Math.max(axisTop, q[4]);
    for (const f of faculties) axisTop = Math.max(axisTop, f.max);
  }
  const medians = [...byUni.values()].filter(r => r.q).map(r => r.q[2]).sort((a, b) => a - b);
  return {meta, byUni, axisTop: axisTop || TUITION_BANDS.at(-1), medians, withBand: medians.length};
}

/**
 * Pure: 0–1 along the band axis. The four segments (0–15,000 · 15,000–30,000 · 30,000–60,000 · 60,000–top) each
 * take a quarter of the width; inside a segment the position is linear. An amount above the top (there is none in
 * a built file) sits at 1 and is reported by the caller, never clamped silently.
 */
export function axisPos(value, top = TUITION_BANDS.at(-1)) {
  if (!Number.isFinite(value) || value <= 0) return 0;
  const edges = [0, ...TUITION_BANDS, Math.max(top, TUITION_BANDS.at(-1) + 1)];
  const segments = edges.length - 1;
  for (let i = 1; i < edges.length; i++) {
    if (value <= edges[i]) {
      const span = edges[i] - edges[i - 1];
      return ((i - 1) + (span > 0 ? (value - edges[i - 1]) / span : 1)) / segments;
    }
  }
  return 1;
}

/** Pure: the LDS `price` sample of an amount at its place on the axis (0 … RAMP_STEPS − 1). */
export const priceIndex = (value, top) => Math.round(axisPos(value, top) * (RAMP_STEPS - 1));
/** Pure: the approved HEX of an amount, the same on both themes. */
export const priceFill = (value, top) => PRICE_SCALE.lut[priceIndex(value, top)];

const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const pc = x => `${(x * 100).toFixed(2)}%`;

/** Pure: how many of the institutions that have a figure this one is dearer than — “สูงกว่า N จาก M แห่ง”. */
export function tuitionRank(median, medians) {
  if (!Number.isFinite(median) || !medians?.length) return null;
  return {below: medians.filter(m => m < median).length, of: medians.length};
}

/** The axis itself: four labelled segments, read once above the bars it measures. */
export function tuitionAxisHTML(top) {
  const marks = [...TUITION_BANDS, top];
  return `<div class="fee-axis" aria-hidden="true">${marks.map((m, i) => {
    const left = axisPos(m, top);
    return `<span class="fee-axis-mark${i === marks.length - 1 ? ' is-last' : ''}" style="left:${pc(left)}">${esc(baht(m))}</span>`;
  }).join('')}</div>`;
}

/**
 * One range on the axis: the smallest to the largest amount, the middle half darker when there is one, and the
 * median as a mark filled with its own `price` sample. `detail` is the row's title and accessible text.
 */
function rangeBar({min, med, max, p25 = null, p75 = null, top, detail}) {
  const a = axisPos(min, top), b = axisPos(max, top);
  const width = Math.max(0.012, b - a);
  const inner = Number.isFinite(p25) && Number.isFinite(p75)
    ? `<span class="fee-mid" style="left:${pc(axisPos(p25, top))};width:${pc(Math.max(0.008, axisPos(p75, top) - axisPos(p25, top)))}"></span>` : '';
  const fill = priceFill(med, top);
  return `<span class="fee-track" title="${esc(detail)}"><span class="fee-span" style="left:${pc(a)};width:${pc(width)}"></span>${inner}
    <span class="fee-median" style="left:${pc(axisPos(med, top))};background:${fill};border-color:${inkFor(fill) === '#FFFFFF' ? fill : '#182327'}"></span></span>`;
}

/** The institution's own range: min · middle half · median · max, with the count of amounts behind it. */
export function tuitionBandHTML(record, top) {
  if (!record?.q) return '';
  const [min, p25, med, p75, max] = record.q;
  const detail = `ค่าเทอมตามประกาศ ${baht(min)}–${baht(max)} บาท/ภาค · กลาง ${baht(med)} · ครึ่งกลาง ${baht(p25)}–${baht(p75)} · จาก ${baht(record.v)} รายการในประกาศ`;
  return `<div class="fee-band">
    <p class="fee-headline"><span class="fee-headline-value data-number">${esc(baht(med))}</span> <span class="fee-headline-unit">บาท/ภาค</span> <span class="fee-headline-label">ค่าเทอมกลาง ป.ตรี ภาคปกติ</span></p>
    ${tuitionAxisHTML(top)}
    ${rangeBar({min, med, max, p25, p75, top, detail})}
    <p class="hint fee-range">ถูกสุด ${esc(baht(min))} · แพงสุด ${esc(baht(max))} · <span class="fee-nowrap">ครึ่งกลาง ${esc(baht(p25))}–${esc(baht(p75))} บาท/ภาค</span><span class="sr-only"> จาก ${esc(baht(record.v))} รายการในประกาศ</span></p>
  </div>`;
}

/**
 * One row per faculty on the same axis — the strip that replaces a table of hundreds of amounts: which faculties of
 * this university are dear and which are not, in one look. Ranked dearest first (scripts/build-tuition.py).
 */
export function tuitionFacultiesHTML(record, top, {limit = 40} = {}) {
  const rows = (record?.faculties || []).filter(f => Number.isFinite(f.med));
  if (!rows.length) return '';
  const shown = rows.slice(0, limit);
  const body = shown.map(f => {
    const one = f.min === f.max;
    const detail = `${f.name} · ${one ? `${baht(f.med)} บาท/ภาค` : `${baht(f.min)}–${baht(f.max)} บาท/ภาค · กลาง ${baht(f.med)}`} · ${baht(f.n)} รายการในประกาศ${f.uc ? ` · อีก ${baht(f.uc)} รายการรอตรวจหน่วย` : ''}`;
    return `<li class="fee-row"><span class="fee-name">${esc(f.name)}</span>
      ${rangeBar({min: f.min, med: f.med, max: f.max, top, detail})}
      <span class="fee-value data-number">${esc(baht(f.med))}</span>
      <span class="sr-only">${esc(detail)}</span></li>`;
  }).join('');
  return `<ul class="fee-strip" aria-label="ค่าเทอมตามประกาศของแต่ละคณะ (บาทต่อภาค)">${body}</ul>
    ${rows.length > shown.length ? `<p class="hint">อีก ${esc(baht(rows.length - shown.length))} คณะในประกาศ</p>` : ''}`;
}
