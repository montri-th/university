/**
 * Published tuition (js/tuition.js, data/tuition.json): the LDS `price` family exactly as approved, an axis built
 * from the research team's own thresholds, positional figures only, and a reading that never turns a fee into
 * quality, income or spending power.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import {load, readJSON} from './helpers.js';
import {decodeTuition, axisPos, priceIndex, priceFill, tuitionRank, tuitionAxisHTML, tuitionBandHTML, tuitionFacultiesHTML, TUITION_BANDS, baht} from '../js/tuition.js';
import {PRICE_SCALE, classColors, RAMP_STEPS, contrastRatio, inkFor} from '../js/scales.js';

const text = html => html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();

test('PRICE_SCALE is the approved LDS 0.9.7 price family: 41 samples, three anchors at 0/20/40, classes 3/5/7/9 projected from it', () => {
  assert.equal(PRICE_SCALE.scaleId, 'price');
  assert.equal(PRICE_SCALE.lut.length, RAMP_STEPS);
  assert.deepEqual([PRICE_SCALE.lut[0], PRICE_SCALE.lut[20], PRICE_SCALE.lut[40]], [...PRICE_SCALE.anchors]);
  assert.deepEqual(classColors(5, PRICE_SCALE), ['#F4F4DD', '#B7DCD0', '#74C4C2', '#4B978B', '#216D58']);
  assert.deepEqual(classColors(3, PRICE_SCALE), [...PRICE_SCALE.anchors]);
  assert.equal(PRICE_SCALE.scaleVersion, 'a4fcda655f3e10c43e8deab212d7da20335392a87c823a390ab81a69d38cfccc');
  assert.equal(PRICE_SCALE.themePolicy, 'identical-light-values-on-both-themes', 'the same HEX on light and dark');
  assert.ok(PRICE_SCALE.lut.every(hex => /^#[0-9A-F]{6}$/.test(hex)), 'exact sRGB samples, nothing interpolated');
  // the family's own classification contract is what this product relies on
  assert.equal(PRICE_SCALE.classificationMethod, 'consumer supplied with exact thresholds and unit');
  assert.equal(PRICE_SCALE.outlierPolicy, 'explicit; never silently clamp');
});

test('the axis is the published thresholds: 0 at the start, each band a quarter, the top the largest amount read', () => {
  const top = 120000;
  assert.equal(axisPos(0, top), 0, 'the axis is not truncated: it starts at 0');
  assert.equal(axisPos(15000, top), 0.25);
  assert.equal(axisPos(30000, top), 0.5);
  assert.equal(axisPos(60000, top), 0.75);
  assert.equal(axisPos(top, top), 1);
  assert.deepEqual([...TUITION_BANDS], [15000, 30000, 60000], 'the research team’s own bands');
  // inside a band the position is linear, and the whole axis only ever rises
  assert.ok(Math.abs(axisPos(7500, top) - 0.125) < 1e-9);
  let last = -1;
  for (let v = 0; v <= top; v += 500) { const p = axisPos(v, top); assert.ok(p >= last, `rises at ${v}`); last = p; }
  assert.ok(axisPos(top + 50000, top) <= 1, 'above the top sits at the end, never beyond the track');
});

test('an amount in the first three bands does not move when a larger one joins: the axis top only stretches the last band', () => {
  for (const v of [2000, 11600, 15000, 17200, 29999, 30000, 45000, 59999, 60000]) {
    assert.equal(axisPos(v, 120000), axisPos(v, 500000), `${v} holds its place`);
    assert.equal(priceIndex(v, 120000), priceIndex(v, 500000), `${v} keeps its colour`);
  }
  assert.ok(axisPos(90000, 500000) < axisPos(90000, 120000), 'inside the last band a higher top moves a value left');
  assert.equal(axisPos(60000, 500000), 0.75, 'the three published thresholds stay at a quarter, a half and three quarters');
});

test('colour comes from the amount, not its rank: the same baht is the same sample in every panel', () => {
  const top = 120000;
  assert.equal(priceFill(19000, top), priceFill(19000, top));
  assert.equal(priceIndex(0, top), 0);
  assert.equal(priceIndex(top, top), RAMP_STEPS - 1);
  assert.equal(priceIndex(15000, top), 10, 'a band boundary lands on a LUT sample of the approved table');
  assert.equal(priceFill(15000, top), PRICE_SCALE.lut[10]);
  assert.ok(priceIndex(40000, top) > priceIndex(20000, top), 'dearer is darker, the family’s one direction');
  // ink on the mark stays readable at both ends of the ramp
  for (const v of [2000, 19000, 60000, 120000]) assert.ok(contrastRatio(priceFill(v, top), inkFor(priceFill(v, top))) >= 4.5, `ink at ${v}`);
});

test('data/tuition.json: one grain, positional figures in order, every held amount counted and left out', () => {
  const raw = readJSON('data/tuition.json'), t = decodeTuition(raw);
  assert.equal(raw.meta.unit, 'บาทต่อภาค');
  assert.equal(raw.meta.level, 'ปริญญาตรี ภาคปกติ');
  assert.deepEqual(raw.meta.tiers, [...TUITION_BANDS]);
  assert.ok(raw.meta.years.length && raw.meta.years.every(y => /^25\d\d$/.test(y)));
  assert.ok(t.byUni.size >= 50 && t.withBand >= 30, `${t.byUni.size} institutions, ${t.withBand} with a figure`);
  let values = 0, faculties = 0;
  for (const [key, r] of t.byUni) {
    assert.ok(/^UNIREF-/.test(key));
    if (r.q) {
      const [min, p25, med, p75, max] = r.q;
      assert.ok(min <= p25 && p25 <= med && med <= p75 && p75 <= max, `${key}: the five values are in order`);
      assert.ok(min > 0, `${key}: every plotted amount is a real figure`);
      assert.ok(max <= t.axisTop, `${key}: inside the axis`);
      values += r.v;
    } else {
      assert.equal(r.faculties.length, 0, 'no faculty row without an institution figure');
    }
    for (const f of r.faculties) {
      assert.ok(f.min <= f.med && f.med <= f.max, `${key} ${f.name}: in order`);
      assert.ok(f.n > 0 && f.name, `${key} ${f.name}: a named faculty with amounts`);
      assert.ok(f.min >= r.q[0] && f.max <= r.q[4], `${key} ${f.name}: inside its institution’s own range`);
      faculties++;
    }
    // the dearest faculty first: the strip reads top-down
    const medians = r.faculties.map(f => f.med);
    assert.deepEqual(medians, [...medians].sort((a, b) => b - a), `${key}: ranked by median`);
  }
  assert.equal(values, raw.meta.counts.values);
  assert.equal(faculties, raw.meta.counts.faculties);
  // an amount at or above the review threshold is read against the institution's own notice before it is published;
  // `uc` counts the ones still unresolved, which the panel names and the figures leave out
  assert.equal(raw.meta.counts.unitCheck, [...t.byUni.values()].reduce((n, r) => n + r.uc, 0), 'held amounts are counted');
  const big = [...t.byUni.values()].filter(r => r.q && r.q[4] >= raw.meta.unitCheckMin);
  for (const r of big) assert.equal(r.uc, 0, 'an amount above the review threshold is published only once its notice confirms it');
  // the readings that keep one grain are counted, so a reader of the build can see what each one left out
  // (scripts/build-tuition.py: a part of the fee beside the whole, a fee charged to a foreign student)
  assert.ok(Number.isInteger(raw.meta.counts.partRowsLeftOut) && Number.isInteger(raw.meta.counts.foreignRowsLeftOut));
  // the payer comes from 07_FEES.student_fee_category by fee_observation_id, the notice's text catches the rest:
  // the two readings are counted apart and add up to what was left out
  assert.equal(raw.meta.payerTab, '07_FEES');
  assert.equal(raw.meta.counts.foreignByCategory + raw.meta.counts.foreignByTextOnly, raw.meta.counts.foreignRowsLeftOut);
  assert.ok(raw.meta.counts.confirmedHigh >= 0 && /^[0-9a-f]{64}$/.test(raw.meta.tabSha256), 'built from a checked export');
});

test('every institution with a figure is one in the student file, and its faculties are the notice’s own names', () => {
  const {data, tuition} = load();
  const keys = new Set(data.universities.map(u => u.id));
  for (const key of tuition.byUni.keys()) assert.ok(keys.has(key), `${key} is in the institution file`);
  const covered = [...tuition.byUni].filter(([, r]) => r.q).map(([k]) => data.universities.find(u => u.id === k));
  assert.ok(covered.every(Boolean));
  assert.ok(covered.reduce((n, u) => n + (u.students || 0), 0) > 500000, 'the layer covers a large part of the students in the file');
});

test('a reading never becomes a mean, a rank is always given its universe', () => {
  const t = decodeTuition(readJSON('data/tuition.json'));
  const one = [...t.byUni.values()].find(r => r.q);
  const rank = tuitionRank(one.q[2], t.medians);
  assert.ok(rank.of === t.withBand && rank.below < rank.of, 'the universe is the institutions that have a figure');
  assert.equal(tuitionRank(null, t.medians), null);
  assert.equal(tuitionRank(1, []), null);
  // the median of the whole set is one of the institutions' own medians, never an average of them
  assert.ok(t.medians.every(m => Number.isInteger(m)));
});

test('the figure is in the text, not only in the colour, and the axis labels every threshold', () => {
  const t = decodeTuition(readJSON('data/tuition.json'));
  const rec = [...t.byUni.values()].find(r => r.q && r.faculties.length > 3);
  const band = tuitionBandHTML(rec, t.axisTop), strip = tuitionFacultiesHTML(rec, t.axisTop), axis = tuitionAxisHTML(t.axisTop);
  for (const label of [...TUITION_BANDS, t.axisTop].map(baht)) assert.ok(axis.includes(label), `the axis labels ${label}`);
  const words = text(band);
  assert.ok(words.includes(baht(rec.q[2])) && words.includes(baht(rec.q[0])) && words.includes(baht(rec.q[4])), 'median, lowest and dearest are words');
  assert.ok(words.includes('บาท/ภาค'), 'the unit is on screen');
  for (const f of rec.faculties.slice(0, 5)) {
    assert.ok(strip.includes(f.name), `${f.name} is named`);
    assert.ok(text(strip).includes(baht(f.med)), `${f.name}: its median is a number on screen`);
  }
  // a fee is a fee: never presented as quality, income or spending power
  assert.ok(!/กำลังซื้อ|รายได้|ฐานะ|คุณภาพ|พร้อมใช้จ่าย|ความมั่งคั่ง/.test(words + text(strip)));
  assert.ok(!/<svg|<canvas/.test(band + strip), 'the strip is HTML the panel can read and translate');
});

test('an institution without a per-semester figure draws no bar, and an empty file renders nothing', () => {
  const t = decodeTuition(readJSON('data/tuition.json'));
  const bare = [...t.byUni.values()].find(r => !r.q);
  assert.ok(bare, 'the file keeps the institutions whose notices state no per-semester amount');
  assert.equal(tuitionBandHTML(bare, t.axisTop), '');
  assert.equal(tuitionFacultiesHTML(bare, t.axisTop), '');
  const empty = decodeTuition({meta: {}, uni: {}});
  assert.equal(empty.byUni.size, 0);
  assert.equal(empty.withBand, 0);
  assert.equal(empty.axisTop, TUITION_BANDS.at(-1), 'an empty file still has an axis');
  assert.equal(tuitionBandHTML(null, 1000), '');
});

test('every Thai sentence the tuition sections put on screen has English — the parts the shell splits included', async () => {
  const {translate, registerDictionary} = await import('../js/shell/i18n.js');
  registerDictionary((await import('../js/lang-en.js')).default);
  const {data, index, campus, tuition} = load();
  const {renderUniversity, renderOverview} = await import('../js/panel.js');
  const {buildUniversityProfile, buildOverview} = await import('../js/profile-model.js');
  const {unitWords, provinces, provinceByCode} = await import('../js/model.js');
  const {summarizeInsight} = await import('../js/area-insight.js');
  const nameOf = c => provinceByCode(c)?.th || c;
  const ctx = {meta: data.meta, unit: unitWords('students'), index, tuition, osmDate: '2026-11-10'};
  const uni = data.universities.find(u => tuition.byUni.get(u.id)?.faculties.length > 3);
  const held = data.universities.find(u => tuition.byUni.get(u.id)?.uc > 0);
  const cmi = data.units.filter(u => u.province === 'CMI');
  const html = [
    renderUniversity(buildUniversityProfile(uni, {campus}), ctx),
    held ? renderUniversity(buildUniversityProfile(held, {campus}), ctx) : '',
    renderOverview({insight: summarizeInsight(data.units, {province: 'CMI', provinces: provinces(), nameOf}),
      overview: buildOverview(cmi, data.sites.filter(s => s.province === 'CMI'),
        {province: 'CMI', types: data.types, allUnits: data.units, nameOf, stations: data.stations}), ctx}),
  ].join('');

  // the names of institutions, campuses and faculties are data, not interface words: they stay Thai
  const names = new Set([...data.universities.map(u => u.name), ...data.sites.map(s => s.name)]);
  for (const r of tuition.byUni.values()) for (const f of r.faculties) names.add(f.name);
  const THAI = /[฀-๿]/;
  const missing = new Set();
  // every text node and translatable attribute of the tuition sections
  const pieces = [];
  for (const section of html.match(/<section class="panel-section fee-section"[\s\S]*?<\/section>/g) || []) {
    for (const m of section.matchAll(/>([^<>]+)</g)) pieces.push(m[1]);
    for (const m of section.matchAll(/(?:title|aria-label)="([^"]+)"/g)) pieces.push(m[1].replace(/&quot;/g, '"'));
  }
  assert.ok(pieces.length > 40, `the sections put ${pieces.length} pieces of text on screen`);
  for (const raw of pieces) {
    for (const part of raw.split(' · ')) {
      const s = part.replace(/&amp;/g, '&').trim();
      if (!s || !THAI.test(s) || names.has(s)) continue;
      // a part that is a name followed by nothing else, or a bare number, needs no English
      if ([...names].some(n => s === n)) continue;
      if (translate(s) == null) missing.add(s.slice(0, 80));
    }
  }
  assert.deepEqual([...missing], [], 'every interface sentence and part has English');
});
