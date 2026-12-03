/**
 * Enrolment change (js/trend.js, DATA_METHOD.md §2a): the same academic units in semester 2 of two academic years,
 * the LDS `delta` family exactly as approved, three states (measured · small base · no data) and never a 0 % or a
 * “0 คน” for a comparison that does not exist.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import {load} from './helpers.js';
import {DELTA_SCALE, classColors, RAMP_STEPS, rampLegendHTML, contrastRatio} from '../js/scales.js';
import {changeOf, sumChange, deltaIndex, deltaFill, beyondDomain, classifyChange, changeRampModel, changeBarsHTML,
  changeHeadlineHTML, buildTrend, facultyTrend, trendFaculties, largestChanges, pctText, peopleText, TREND_DOMAIN, TREND_MIN_BASE, TREND_MIN_BASE_FACULTY} from '../js/trend.js';
import {buildProvinceModel, changeChips} from '../js/provinces.js';
import {renderOverview, renderUniversity, renderUnit, renderSite, changeAhaBlock} from '../js/panel.js';
import {buildOverview, buildUniversityProfile, buildUnitProfile, buildSiteDetail} from '../js/profile-model.js';
import {summarizeInsight} from '../js/area-insight.js';
import {unitWords, provinces, provinceByCode} from '../js/model.js';

const text = html => html.replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/\s+/g, ' ').trim();
const nameOf = c => provinceByCode(c)?.th || c;

test('DELTA_SCALE is the approved LDS 0.9.7 delta family: 41 samples, zero change at sample 20, classes 3/5/7/9 projected from it', () => {
  assert.equal(DELTA_SCALE.scaleId, 'delta');
  assert.equal(DELTA_SCALE.kind, 'diverging');
  assert.equal(DELTA_SCALE.lut.length, RAMP_STEPS);
  assert.deepEqual([DELTA_SCALE.lut[0], DELTA_SCALE.lut[20], DELTA_SCALE.lut[40]], [...DELTA_SCALE.anchors]);
  assert.deepEqual([...DELTA_SCALE.anchors], ['#CF5420', '#F1F3EC', '#3C9278']);
  assert.deepEqual(classColors(3, DELTA_SCALE), [...DELTA_SCALE.anchors]);
  assert.equal(classColors(5, DELTA_SCALE)[2], DELTA_SCALE.lut[20], 'an odd class count keeps zero change in the middle');
  assert.equal(DELTA_SCALE.pivot.index, 20);
  assert.equal(DELTA_SCALE.pivot.value, 0);
  assert.equal(DELTA_SCALE.scaleVersion, '07258fd1462e261aa1c2828f8ac084d4f19bc28c5c99acd3dcadc9dfbe7021fb');
  assert.equal(DELTA_SCALE.themePolicy, 'identical-light-values-on-both-themes', 'the same HEX on light and dark');
  assert.ok(DELTA_SCALE.lut.every(hex => /^#[0-9A-F]{6}$/.test(hex)), 'exact sRGB samples, nothing interpolated');
  assert.notEqual(DELTA_SCALE.noData, DELTA_SCALE.lut[20], 'no data never reads as zero change');
});

test('a change has three states and never a 0 % for a missing comparison', () => {
  assert.equal(changeOf(0, 1200).state, 'no_data', 'nothing in the earlier semester: no comparison');
  assert.equal(changeOf(0, 1200).pct, null);
  assert.equal(changeOf(null, 10).delta, null);
  const small = changeOf(TREND_MIN_BASE - 1, TREND_MIN_BASE + 400);
  assert.equal(small.state, 'small_base');
  assert.equal(small.delta, 401);
  const m = changeOf(2000, 2100);
  assert.equal(m.state, 'measured');
  assert.equal(m.pct, 5);
  assert.equal(changeOf(500, 520, {minBase: TREND_MIN_BASE_FACULTY}).state, 'measured', 'a faculty has its own floor');
  assert.equal(pctText(5), '+5.0%');
  assert.equal(pctText(-3.64), '−3.6%', 'a true minus sign');
  assert.equal(pctText(0.01), '0.0%');
  assert.equal(peopleText(0), 'ไม่เปลี่ยน', 'zero change is a measurement, never “0 คน”');
  assert.equal(peopleText(-12138), '−12,138 คน');
  assert.equal(peopleText(null), '');
});

test('only matched units add up: a unit reporting in one semester moves neither side', () => {
  const units = [{prev: 1000, cur: 1100}, {prev: 0, cur: 5000}, {prev: 3000, cur: 2700}];
  const c = sumChange(units);
  assert.deepEqual([c.prev, c.cur, c.delta], [4000, 3800, -200]);
  assert.equal(sumChange([]).state, 'no_data');
});

test('the ramp is symmetric about zero change; a change beyond an end takes the end sample and says so', () => {
  assert.equal(deltaIndex(0), 20);
  assert.equal(deltaIndex(TREND_DOMAIN), 40);
  assert.equal(deltaIndex(-TREND_DOMAIN), 0);
  for (const p of [0.4, 1, 2.5, 5, 7.3, 9.9]) assert.equal(deltaIndex(p) + deltaIndex(-p), 40, `±${p}%`);
  assert.equal(deltaIndex(33.4), 40);
  assert.equal(deltaIndex(-21.7), 0);
  assert.ok(beyondDomain(33.4) && !beyondDomain(9.9));
  assert.equal(deltaFill(-21.7), DELTA_SCALE.lut[0]);
  assert.equal(classifyChange({state: 'small_base'}).fill, DELTA_SCALE.noData, 'a small base gets no ramp colour');
  assert.equal(classifyChange({state: 'small_base'}).outline, DELTA_SCALE.zeroOutline);
  assert.equal(classifyChange(null).state, 'no_data');
  // the change is never written on its colour (some samples hold 4.5:1 with neither ink): the words sit beside the bar
  const bars = changeBarsHTML([{label: 'ก', change: changeOf(10000, 8800)}, {label: 'ข', change: changeOf(10000, 11200)}]);
  assert.equal((bars.match(/<span class="chg-bar[^>]*><\/span>/g) || []).length, 2, 'a bar carries no text');
  assert.ok(contrastRatio(DELTA_SCALE.lut[0], '#FFFFFF') < 4.5, 'which is why');
  const model = changeRampModel();
  assert.equal(model.lut.length, 41, 'the legend shows all 41 samples');
  const legend = rampLegendHTML(model);
  assert.equal((legend.match(/data-step=/g) || []).length, 41);
  assert.match(text(legend), /≤ −10% 0% ≥ \+10%/, 'explicit ends (≤ ≥), never a silent clamp');
  assert.match(legend, /aria-label="41 ระดับสีตามการเปลี่ยนแปลง ตั้งแต่ลดลง 10\.0% หรือมากกว่า ถึงเพิ่มขึ้น 10\.0% หรือมากกว่า"/);
});

test('data: every unit’s two semesters are the sums of its matched faculties, and the file’s totals reconcile', () => {
  const {raw, data} = load();
  const t = raw.meta.trend;
  assert.ok(t && t.from && t.to, 'the comparison names its two semesters');
  let prev = 0, cur = 0, matchedUnits = 0;
  for (const u of data.units) {
    const matched = trendFaculties(u).filter(f => f.prev > 0);
    if (!(u.prev > 0)) { assert.equal(matched.length, 0, `${u.id}: no comparison without a matched faculty`); continue; }
    matchedUnits++;
    assert.equal(u.prev, matched.reduce((n, f) => n + f.prev, 0), `${u.id}: 2567/2 is the matched faculties’ (a split as one)`);
    assert.equal(u.cur, matched.reduce((n, f) => n + f.students, 0), `${u.id}: 2568/2 is the same faculties’`);
    for (const g of u.groups) assert.ok(g.faculties.every(i => u.faculties[i] && !(u.faculties[i].prev > 0)), `${u.id}: a split's parts have no figure of their own`);
    assert.ok(u.cur <= u.students, `${u.id}: the matched part is part of today’s students`);
    prev += u.prev; cur += u.cur;
  }
  assert.equal(prev, t.prev);
  assert.equal(cur, t.cur);
  assert.ok(matchedUnits > 200, `${matchedUnits} reporting units have a comparison`);
  assert.ok(t.cur / raw.meta.counts.students > 0.85, 'the comparison covers most of today’s students');
  // a faculty under a new academic unit is compared with the one it continues only through a pair the research
  // team confirmed (46_UNIT_CONTINUITY): counted apart, inside the totals, never more than a part of them
  const c = t.continuity;
  assert.equal(c.tab, '46_UNIT_CONTINUITY');
  assert.ok(c.pairs >= c.academicUnits && c.academicUnits >= 0);
  assert.ok(c.prev <= t.prev && c.cur <= t.cur);
  assert.ok(Object.values(c.groupsWaiting).every(n => Number.isInteger(n) && n > 0), 'groups still waiting are counted');
  const faculties = data.units.reduce((n, u) => n + u.faculties.filter(f => f.prev > 0).length, 0);
  assert.equal(faculties, t.academicUnits, 'every compared faculty is one academic unit, matched or continued');
});

test('map: provinces coloured by change — measured from the ramp, small base and no data as their own states', () => {
  const {data, provincesGeo} = load();
  const m = buildProvinceModel(data.units, provincesGeo, {metric: 'change'});
  assert.equal(m.metric, 'change');
  assert.equal(m.ramp.lut.length, 41);
  let measured = 0;
  for (const p of m.provinces) {
    if (p.state === 'measured') { measured++; assert.equal(p.fill, deltaFill(p.change.pct), `${p.code}: its own sample`); }
    else assert.equal(p.fill, DELTA_SCALE.noData, `${p.code}: ${p.state} has no ramp colour`);
    if (p.state === 'small_base') assert.equal(p.outline, DELTA_SCALE.zeroOutline);
  }
  assert.ok(measured >= 40, `${measured} provinces measured`);
  assert.equal(m.provinces.length, 77);
  assert.equal(m.smallCount + m.noDataCount + measured, 77);
});

function trendViews() {
  const {data, index, campus, tuition} = load();
  const ctx = {meta: data.meta, unit: unitWords('students'), index, tuition, osmDate: '2026-11-10'};
  const national = renderOverview({insight: summarizeInsight(data.units, {provinces: provinces(), nameOf}),
    overview: buildOverview(data.units, data.sites, {types: data.types, allUnits: data.units, nameOf, stations: data.stations}), ctx});
  const bkkUnits = data.units.filter(u => u.province === 'BKK');
  const bkk = renderOverview({insight: summarizeInsight(data.units, {province: 'BKK', provinces: provinces(), nameOf}),
    overview: buildOverview(bkkUnits, data.sites.filter(s => s.province === 'BKK'),
      {province: 'BKK', types: data.types, allUnits: data.units, nameOf, stations: data.stations}), ctx});
  const many = data.universities.find(u => data.units.filter(x => x.uni?.id === u.id && x.prev > 0).length > 1);
  const uni = renderUniversity(buildUniversityProfile(many, {campus}), ctx);
  const unit = data.units.find(u => u.prev >= TREND_MIN_BASE && u.faculties.filter(f => f.prev > 0).length > 3);
  const unitHTML = renderUnit(buildUnitProfile(unit), ctx);
  const site = data.sites.find(s => s.unit?.prev > 0);
  const siteHTML = renderSite(buildSiteDetail(site, {data, campus, siteIndex: data.sites.indexOf(site)}), ctx);
  return {data, national, bkk, uni, unitHTML, siteHTML, unit, site};
}

test('panels: the change as a headline, its basis and coverage, the bars on one zero line — every one with its sign and arrow', () => {
  const {national, bkk, uni, unitHTML, siteHTML, unit, site} = trendViews();
  const n = text(national);
  assert.match(n, /แนวโน้มนักศึกษา ภาค 2 · ปี 2567 → 2568/);
  assert.match(n, /[▲▼◆] [+−]?\d+\.\d% [+−][\d,]+ คน/, 'the headline: arrow, percentage and people');
  assert.match(n, /[\d,]+ → [\d,]+ คนในหน่วยเดียวกัน · เทียบได้ \d+% ของนักศึกษาวันนี้/, 'the basis and the coverage');
  assert.match(n, /ลดลง \d+ จาก \d+ จังหวัดที่เทียบได้/);
  assert.match(n, /ตามประเภทสถาบัน/);
  assert.match(national, /data-action="select-province"/, 'a province bar opens the province');
  assert.match(national, /data-action="set-metric" data-value="change"/, 'the way to the map of change');
  assert.match(text(national), /⋯ อีก \d+ จังหวัด/, 'the rows between the ends are counted, not hidden');
  assert.match(bkk, /data-action="select-uni"/, 'a province lists its universities’ changes');
  assert.match(text(uni), /แต่ละหน่วยรายงาน/);
  assert.match(text(unitHTML), /แต่ละคณะ/);
  assert.match(text(siteHTML), /แนวโน้มนักศึกษาของหน่วยนี้/);
  assert.match(siteHTML, new RegExp(`data-action="select-unit" data-id="${site.unit.id}"`));
  for (const html of [national, bkk, uni, unitHTML, siteHTML]) {
    for (const row of html.match(/<span class="chg-value[^"]*">[^<]*</g) || []) {
      const v = row.replace(/^.*">/, '').replace(/<$/, '');
      assert.ok(/^[▲▼◆] [+−]?\d+\.\d%$/.test(v) || /^[+−][\d,]+ คน$/.test(v) || v === 'ไม่เปลี่ยน', `“${v}” carries its sign`);
    }
    assert.ok(!/(^|\s)0 คน/.test(text(html)), 'never “0 คน” for a change');
    assert.ok(!/\b0\.0% · ไม่เปลี่ยน/.test(text(html)));
  }
  // bars sit on one shared zero line: left for a decrease, right for an increase
  for (const bar of national.match(/<span class="chg-bar[^>]*>/g) || []) {
    assert.ok(/is-down" style="right:50%/.test(bar) || /is-up" style="left:50%/.test(bar), bar);
    assert.ok(DELTA_SCALE.lut.some(c => bar.includes(`background:${c}`)), 'a bar is drawn in a sample of the approved ramp');
  }
  assert.ok(unit.faculties.length > 0);
});

test('faculties: only those reporting in both semesters; a small faculty says its change in people', () => {
  const rows = facultyTrend([{name: 'ก', students: 900, prev: 1000}, {name: 'ข', students: 50, prev: 0}, {name: 'ค', students: 120, prev: 100}]);
  assert.deepEqual(rows.map(r => r.label), ['ก', 'ค']);
  assert.equal(rows.find(r => r.label === 'ค').change.state, 'small_base');
  const html = changeBarsHTML(rows);
  assert.match(text(html), /ค \+20 คน/);
  assert.equal(changeBarsHTML([{label: 'x', change: changeOf(0, 10)}]), '', 'nothing to compare draws nothing');
  assert.equal(changeHeadlineHTML(changeOf(0, 5)), '');
  const t = buildTrend([], {types: []});
  assert.equal(t.total.state, 'no_data');
});

test('every Thai sentence the change sections and the change legend put on screen has English', async () => {
  const {translate, registerDictionary} = await import('../js/shell/i18n.js');
  registerDictionary((await import('../js/lang-en.js')).default);
  const {data, index, campus} = load();
  const {national, bkk, uni, unitHTML, siteHTML} = trendViews();
  // names are data: universities, units, faculties and sites stay Thai; provinces and types have their English in the data
  const names = new Set([...data.universities.map(u => u.name), ...data.sites.map(s => s.name)]);
  for (const u of data.units) { names.add(u.name); for (const f of u.faculties) names.add(f.name); }
  for (const p of index.provinces) { assert.ok(p.nameEn, `${p.name} has English in the area index`); names.add(p.name); }
  for (const ty of data.types) { assert.ok(ty.en, `${ty.th} has English`); names.add(ty.th); if (ty.short) names.add(ty.short); }
  const THAI = /[฀-๿]/;
  const pieces = [];
  for (const html of [national, bkk, uni, unitHTML, siteHTML]) {
    for (const section of html.match(/<section class="panel-section chg-section"[\s\S]*?<\/section>/g) || []) {
      for (const m of section.matchAll(/>([^<>]+)</g)) pieces.push(m[1]);
      for (const m of section.matchAll(/(?:title|aria-label)="([^"]+)"/g)) pieces.push(m[1]);
    }
  }
  const legend = rampLegendHTML(changeRampModel());
  for (const m of legend.matchAll(/>([^<>]+)</g)) pieces.push(m[1]);
  for (const m of legend.matchAll(/aria-label="([^"]+)"/g)) pieces.push(m[1]);
  pieces.push(`นักศึกษาในหน่วยที่เทียบได้น้อยกว่า ${TREND_MIN_BASE.toLocaleString('en-US')} คนในภาค 2/2567`, 'ฐานน้อย', 'ไม่มีหน่วยเทียบได้',
    'ไม่มีหน่วยที่รายงานทั้งสองภาค', 'จังหวัด · การเปลี่ยนแปลงของนักศึกษา', 'การเปลี่ยนแปลง');
  assert.ok(pieces.length > 60, `${pieces.length} pieces of text`);
  const missing = new Set();
  for (const raw of pieces) {
    const whole = raw.replace(/&amp;/g, '&').replace(/&quot;/g, '"').trim();
    if (!THAI.test(whole) || names.has(whole) || translate(whole) != null) continue;
    for (const part of whole.split(' · ')) {
      const s = part.trim();
      if (!s || !THAI.test(s) || names.has(s)) continue;
      if (translate(s) == null) missing.add(s.slice(0, 90));
    }
  }
  assert.deepEqual([...missing], [], 'every interface sentence and part has English');
  assert.equal(translate('41 ระดับสีตามการเปลี่ยนแปลง ตั้งแต่ลดลง 10.0% หรือมากกว่า ถึงเพิ่มขึ้น 10.0% หรือมากกว่า'),
    '41 colour steps by change, from a fall of 10.0% or more to a rise of 10.0% or more');
});

test('the change view: its Aha, ranking and charts read the change — never the students’ ranking under a change map', async () => {
  const {data, index, tuition} = load();
  const ctx = {meta: data.meta, unit: unitWords('change'), index, tuition, osmDate: '2026-11-10'};
  const overview = buildOverview(data.units, data.sites, {types: data.types, allUnits: data.units, nameOf, stations: data.stations});
  const html = renderOverview({insight: summarizeInsight(data.units, {provinces: provinces(), nameOf}), overview, ctx});
  const t = text(html);
  const tr = overview.trend;
  assert.match(t, new RegExp(`ข้อค้นพบ ${tr.shrinking} จังหวัดที่นักศึกษาในหน่วยเดียวกันลดลง จาก ${tr.measured} จังหวัดที่เทียบได้ · ทั้งประเทศ [▲▼◆]`));
  const falls = largestChanges(tr.provinces, {falls: true});
  assert.ok(falls.length >= 1 && falls.length <= 3 && falls.every(r => r.change.delta < 0), 'at most three, all falls');
  for (const r of falls) assert.match(html, new RegExp(`data-action="select-province" data-id="${r.id}">${r.label}</button> <span class="data-number is-down">−[\\d,]+ คน`));
  assert.ok(!/จังหวัดที่มีนักศึกษามากที่สุด/.test(t), 'no students’ ranking beside a change map');
  assert.ok(!/ดูทุกจังหวัดบนแผนที่/.test(t), 'the map already shows every province');
  assert.ok(t.indexOf('แนวโน้มนักศึกษา') < t.indexOf('1,786,753'), 'the change comes first in the change view');
  // a province: its own change, and the universities that moved the most
  const bkkUnits = data.units.filter(u => u.province === 'BKK');
  const bkk = buildOverview(bkkUnits, data.sites.filter(s => s.province === 'BKK'), {province: 'BKK', types: data.types, allUnits: data.units, nameOf, stations: data.stations});
  const p = text(changeAhaBlock(bkk.trend, {province: 'BKK'}));
  assert.match(p, /[▲▼◆] [+−]?\d+\.\d% นักศึกษาในหน่วยเดียวกันในกรุงเทพมหานคร/);
  assert.match(p, /เปลี่ยนมากที่สุด/);
  assert.equal(largestChanges([{label: 'ก', change: {state: 'measured', delta: -5}}, {label: 'ข', change: {state: 'measured', delta: -5}}], {n: 1, falls: true}).length, 0, 'never through a tie');
  // the comparison charts under the change measure (js/charts.js): diverging bars, no students' bars
  const {renderInsightChart} = await import('../js/charts.js');
  const el = {innerHTML: '', querySelectorAll: () => []};
  globalThis.document = {getElementById: () => el};
  try {
    renderInsightChart({elementId: 'chart', view: 'provinces', units: data.units, allUnits: data.units, types: data.types, unit: unitWords('change'), metric: 'change'});
    assert.match(el.innerHTML, /การเปลี่ยนแปลงของนักศึกษาในหน่วยเดียวกันต่อจังหวัด · \d+ จังหวัดที่เทียบได้ · สีเดียวกับแผนที่/);
    assert.match(el.innerHTML, /class="chg-strip"/);
    assert.ok(!/class="chart-bars"/.test(el.innerHTML));
    renderInsightChart({elementId: 'chart', view: 'unis', units: bkkUnits, allUnits: data.units, types: data.types, unit: unitWords('change'), metric: 'change', province: 'BKK'});
    assert.match(el.innerHTML, /ต่อมหาวิทยาลัย · กรุงเทพมหานคร · \d+ แห่งที่เทียบได้/);
  } finally { delete globalThis.document; }
  // English for every new sentence
  const {translate, registerDictionary} = await import('../js/shell/i18n.js');
  registerDictionary((await import('../js/lang-en.js')).default);
  for (const s of ['จังหวัดที่นักศึกษาในหน่วยเดียวกันลดลง', 'จาก 53 จังหวัดที่เทียบได้', 'ลดลงมากที่สุด', 'เปลี่ยนมากที่สุด',
    'นักศึกษาในหน่วยเดียวกันทั้งประเทศ', 'ไม่มีจังหวัดที่ลดลง จาก 53 จังหวัดที่เทียบได้', '12 แห่งที่เทียบได้',
    'การเปลี่ยนแปลงของนักศึกษาในหน่วยเดียวกันต่อจังหวัด', 'การเปลี่ยนแปลงของนักศึกษาในหน่วยเดียวกันต่อมหาวิทยาลัย',
    'การเปลี่ยนแปลงของนักศึกษาในหน่วยเดียวกันต่อประเภทสถาบัน']) assert.ok(translate(s), s);
});

test('the change map’s province chips read the change, never the students', () => {
  const {data, provincesGeo} = load();
  const m = buildProvinceModel(data.units, provincesGeo, {metric: 'change'});
  const chips = changeChips(m);
  assert.equal(chips.length, m.provinces.filter(p => p.state === 'measured' || p.state === 'small_base').length, 'no chip without a comparison');
  for (const c of chips) {
    assert.ok(/^[▲▼◆] [+−]?\d+\.\d%$/.test(c.value) || /^[+−][\d,]+ คน$/.test(c.value) || c.value === 'ไม่เปลี่ยน', `${c.id}: “${c.value}”`);
    assert.match(c.title, /จาก [\d,]+ เป็น [\d,]+ คน$/);
  }
  const measured = m.provinces.filter(p => p.state === 'measured');
  const biggest = Math.max(...measured.map(p => Math.abs(p.change.delta)));
  assert.equal(Math.abs(m.provinces.find(p => p.code === chips[0].id).change.delta), biggest, 'the biggest move in people is placed first');
  const small = chips.filter(c => c.state === 'small');
  assert.ok(small.every(c => / คน$/.test(c.value) || c.value === 'ไม่เปลี่ยน'), 'a small base is said in people');
  assert.equal(changeChips(m, {code: 'CMI'})[0].id, 'CMI', 'the selected province first');
});

test('a confirmed split is one row: its new faculties together against the faculty they continue', () => {
  const unit = {faculties: [{name: 'ก', students: 300, prev: null}, {name: 'ข', students: 200, prev: null}, {name: 'ค', students: 900, prev: 800}],
    groups: [{faculties: [0, 1], prev: 450}]};
  const all = trendFaculties(unit);
  assert.equal(all.length, 4);
  assert.deepEqual(all[3], {name: 'ก + ข', students: 500, prev: 450, group: true});
  const rows = facultyTrend(all);
  assert.deepEqual(rows.map(r => r.label).sort(), ['ก + ข', 'ค']);
  assert.equal(rows.find(r => r.label === 'ก + ข').change.delta, 50);
  assert.deepEqual(trendFaculties({faculties: unit.faculties}).length, 3, 'no group, no extra row');
});

test('the change Aha shows the same change without the open-admission universities, where the scope holds them', async () => {
  const {data} = load();
  const tr = buildTrend(data.units, {types: data.types, nameOf});
  const open = data.units.filter(u => u.type?.id === 'open');
  assert.ok(open.length >= 2, 'the two open-admission universities');
  const rest = sumChange(data.units.filter(u => u.type?.id !== 'open'));
  assert.deepEqual(tr.withoutOpen.change, rest, 'the rest, by the same sums');
  assert.deepEqual([...tr.withoutOpen.excluded].sort(), [...new Set(open.map(u => u.uni.name))].sort());
  const t = text(changeAhaBlock(tr));
  assert.match(t, new RegExp(`ไม่นับมหาวิทยาลัยเปิด \\(.+\\) ทุกประเภท [▲▼◆] [+−]?\\d+\\.\\d% ไม่นับมหาวิทยาลัยเปิด [▲▼◆] [+−]?\\d+\\.\\d%`));
  // a province without an open-admission university has no such comparison; one with only them neither
  const cmi = buildTrend(data.units.filter(u => u.province === 'CMI'), {province: 'CMI', types: data.types, nameOf});
  assert.equal(cmi.withoutOpen, undefined);
  assert.equal(buildTrend(open, {types: data.types, nameOf}).withoutOpen, undefined);
  const bkk = buildTrend(data.units.filter(u => u.province === 'BKK'), {province: 'BKK', types: data.types, nameOf});
  assert.ok(bkk.withoutOpen && text(changeAhaBlock(bkk, {province: 'BKK'})).includes('ไม่นับมหาวิทยาลัยเปิด'));
  const {translate, registerDictionary} = await import('../js/shell/i18n.js');
  registerDictionary((await import('../js/lang-en.js')).default);
  for (const s of ['การเปลี่ยนแปลงเมื่อไม่นับมหาวิทยาลัยเปิด', 'ทุกประเภท', 'ไม่นับมหาวิทยาลัยเปิด', `ไม่นับมหาวิทยาลัยเปิด (${tr.withoutOpen.excluded.join(' · ')})`]) assert.ok(translate(s), s);
});
