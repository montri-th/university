/**
 * TCAS 2569 round-3 seats (js/admission.js, data/admission.json, scripts/build-admission.py, DATA_METHOD.md §6c): one
 * table, one round, one year; every seat pool counted once (the rows are never added up); a university's figure by
 * the faculty the table names; a province lists only the universities whose every reporting unit lies in it.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import {load, readJSON} from './helpers.js';
import {decodeAdmission, admissionLabel, admissionSource, admissionUniversityHTML, admissionProvinceHTML,
  admissionNationalHTML, SHARED_FACULTY} from '../js/admission.js';
import {renderOverview, renderUniversity} from '../js/panel.js';
import {buildOverview, buildUniversityProfile} from '../js/profile-model.js';
import {summarizeInsight} from '../js/area-insight.js';
import {unitWords, provinces, provinceByCode} from '../js/model.js';

const text = html => html.replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/\s+/g, ' ').trim();
const nameOf = c => provinceByCode(c)?.th || c;
const raw = () => readJSON('data/admission.json');

test('data/admission.json: one table, round 3 of 2569, a public source; every pool once, so the seats are fewer than the rows add to', () => {
  const r = raw(), m = r.meta;
  assert.equal(m.dataset, '47_TCAS69_ROUND3');
  assert.equal(m.year, '2569');
  assert.equal(m.round, '3');
  assert.match(m.source.url, /^https:\/\//);
  assert.match(m.source.publishedOn, /^\d{4}-\d{2}-\d{2}$/);
  assert.match(m.tabSha256, /^[0-9a-f]{64}$/, 'built from a checked export');
  const unis = Object.values(r.uni);
  assert.equal(unis.reduce((n, u) => n + u.s, 0), m.counts.seats, 'the total is the institutions’');
  assert.ok(m.counts.seats < m.counts.rowSum, 'pools shared by several rows are counted once');
  for (const [key, u] of Object.entries(r.uni)) {
    assert.ok(/^UNIREF-/.test(key));
    assert.equal(u.f.reduce((n, f) => n + f[1], 0), u.s, `${key}: the faculties add up to the institution`);
    assert.ok(u.f.every(f => f[1] > 0 && f[2] > 0 && f[0]), `${key}: a named faculty with seats and programmes`);
    assert.deepEqual(u.f.map(f => f[1]), [...u.f.map(f => f[1])].sort((a, b) => b - a), `${key}: the most seats first`);
    assert.ok(u.n >= u.u + u.ns, `${key}: rows apart are rows of the table`);
  }
});

test('every institution with seats is one of the file; a consortium’s joint admission has no institution and stays in the meta', () => {
  const {data} = load();
  const r = raw();
  const keys = new Set(data.universities.map(u => u.id));
  for (const key of Object.keys(r.uni)) assert.ok(keys.has(key), `${key} is in the institution file`);
  assert.ok(Number.isInteger(r.meta.counts.rowsWithoutUniversity ?? 0));
});

test('seats placed by province only through a reporting unit of the university, and placed plus unplaced is the whole', () => {
  const {data} = load();
  const r = raw();
  for (const [key, u] of Object.entries(r.uni)) {
    if (!u.pv) continue;
    const uni = data.universities.find(x => x.id === key);
    const where = new Set(uni.units.map(x => x.province));
    for (const code of Object.keys(u.pv)) assert.ok(where.has(code), `${uni.name}: seats in ${code} where it has a reporting unit`);
    assert.equal(Object.values(u.pv).reduce((a, b) => a + b, 0) + u.up, u.s, `${uni.name}: placed + not placed = all`);
  }
  if (Object.values(r.uni).some(u => u.pv)) assert.equal(r.meta.counts.placedSeats + r.meta.counts.unplacedSeats, r.meta.counts.seats);
});

test('a university’s panel: the round, the year and the table in the heading, the total and one bar per faculty', () => {
  const {data, campus, tuition} = load();
  const admission = decodeAdmission(raw());
  const [key, rec] = [...admission.byUni].sort((a, b) => b[1].seats - a[1].seats)[0];
  const uni = data.universities.find(u => u.id === key);
  const html = renderUniversity(buildUniversityProfile(uni, {campus}), {meta: data.meta, unit: unitWords('students'), tuition, admission});
  const t = text(html);
  assert.match(t, /จำนวนรับ TCAS 2569 รอบ 3/);
  assert.match(t, new RegExp(`${rec.seats.toLocaleString('th-TH')} ที่นั่ง`));
  assert.match(t, new RegExp(`${rec.programmes.toLocaleString('th-TH')} หลักสูตร`));
  assert.equal((html.match(/admission-bars/g) || []).length, 1);
  assert.match(t, /ตารางสถิติ TCAS69 รอบ 3 ของ ทปอ\./, 'the provenance line names the table');
  // the words of a capacity, a demand, a rate or a whole year never come with these seats
  for (const word of ['ความจุ', 'ความต้องการ', 'อัตรา', 'ทั้งปี', 'รับได้ทั้งหมด']) assert.ok(!t.includes(word), word);
  assert.equal(admissionUniversityHTML(null), '');
  assert.equal(admissionUniversityHTML({rows: 0}), '');
});

test('a province: bars only for universities whose every reporting unit lies in it; the others are counted, never placed', () => {
  const {data} = load();
  const admission = decodeAdmission(raw());
  for (const code of ['BKK', 'KKN', 'CMI', 'SKA']) {
    const units = data.units.filter(u => u.province === code);
    const overview = buildOverview(units, data.sites.filter(s => s.province === code), {province: code, types: data.types, allUnits: data.units, nameOf});
    const html = admissionProvinceHTML(overview.universities, admission, {province: code, limit: 200});
    if (!html) continue;
    const ids = [...html.matchAll(/data-action="select-uni" data-id="([^"]+)"/g)].map(m => m[1]);
    for (const id of ids) {
      const uni = data.universities.find(u => u.id === id);
      if (admission.placement) assert.ok(admission.byUni.get(id).byProvince?.[code] > 0, `${uni.name} has seats placed in ${code}`);
      else assert.ok(uni.units.every(x => x.province === code), `${uni.name} is placed in ${code} only with all its units there`);
    }
    if (admission.placement) {
      // the province's total is the seats placed in it, and the bars are its parts
      const placedHere = overview.universities.reduce((n, u) => n + (admission.byUni.get(u.id)?.byProvince?.[code] || 0), 0);
      if (placedHere) assert.match(text(html), new RegExp(`^${admissionLabel(admission.meta)} ที่นั่ง ${placedHere.toLocaleString('th-TH')} ที่นั่ง ${ids.length} มหาวิทยาลัย`));
    }
    const others = overview.universities.filter(u => admission.placement ? admission.byUni.get(u.id)?.unplaced > 0
      : admission.byUni.get(u.id)?.rows && !u.uni.units.every(x => x.province === code));
    if (others.length) assert.match(text(html), new RegExp(`อีก ${others.length} มหาวิทยาลัยมี`));
  }
});

test('the whole country: one fact line, the seats of the institutions the table covers', () => {
  const {data, index, tuition} = load();
  const admission = decodeAdmission(raw());
  const overview = buildOverview(data.units, data.sites, {types: data.types, allUnits: data.units, nameOf, stations: data.stations});
  const html = renderOverview({insight: summarizeInsight(data.units, {provinces: provinces(), nameOf}), overview,
    ctx: {meta: data.meta, unit: unitWords('students'), index, tuition, admission}});
  assert.match(text(html), new RegExp(`จำนวนรับ TCAS 2569 รอบ 3 ${admission.seats.toLocaleString('th-TH')} ที่นั่ง จาก ${admission.universities} มหาวิทยาลัย`));
  assert.equal(admissionNationalHTML(null), '');
  assert.equal(admissionLabel({year: '2569', round: '3'}), 'จำนวนรับ TCAS 2569 รอบ 3');
  assert.match(admissionSource(admission.meta), /^ตารางสถิติ TCAS69 รอบ 3 ของ ทปอ\. \d+ /);
  assert.equal(SHARED_FACULTY, 'หลายคณะร่วมกัน');
});

test('every Thai sentence the seat sections put on screen has English', async () => {
  const {translate, registerDictionary, registerNames} = await import('../js/shell/i18n.js');
  registerDictionary((await import('../js/lang-en.js')).default);
  const {data, campus, tuition, indexJSON} = load();
  // province names come into English from the area index at runtime (js/lang.js), as they do here
  registerNames(indexJSON.provinces.filter(p => p.nameEn).map(p => [p.name, p.nameEn]));
  const admission = decodeAdmission(raw());
  const names = new Set([...data.universities.map(u => u.name), SHARED_FACULTY]);
  for (const rec of admission.byUni.values()) for (const f of rec.faculties) names.add(f.name);
  const html = [];
  for (const key of [...admission.byUni.keys()].slice(0, 12)) {
    const uni = data.universities.find(u => u.id === key);
    html.push(renderUniversity(buildUniversityProfile(uni, {campus}), {meta: data.meta, unit: unitWords('students'), tuition, admission}));
  }
  for (const code of ['BKK', 'KKN', 'CMI']) {
    const units = data.units.filter(u => u.province === code);
    const overview = buildOverview(units, [], {province: code, types: data.types, allUnits: data.units, nameOf});
    html.push(admissionProvinceHTML(overview.universities, admission, {province: code}));
  }
  html.push(admissionNationalHTML(admission));
  const THAI = /[฀-๿]/;
  const pieces = [];
  for (const h of html) {
    for (const section of h.match(/<section class="panel-section admission-section"[\s\S]*?<\/section>|<p class="fact-line">(?:(?!<\/p>)[\s\S])*?TCAS[\s\S]*?<\/p>/g) || []) {
      for (const m of section.matchAll(/>([^<>]+)</g)) pieces.push(m[1]);
      for (const m of section.matchAll(/(?:aria-label)="([^"]+)"/g)) pieces.push(m[1]);
    }
  }
  pieces.push(admissionSource(admission.meta));
  assert.ok(pieces.length > 20, `${pieces.length} pieces`);
  const missing = new Set();
  for (const p of pieces) {
    const whole = p.replace(/&amp;/g, '&').trim();
    if (whole === 'ที่นั่ง') continue; // after a bold number: the '.nowrap' context of js/lang-en.js
    if (!THAI.test(whole) || names.has(whole) || translate(whole) != null) continue;
    for (const part of whole.split(' · ')) {
      const s = part.trim();
      if (s && THAI.test(s) && !names.has(s) && translate(s) == null) missing.add(s.slice(0, 90));
    }
  }
  assert.deepEqual([...missing], [], 'every interface sentence and part has English');
  assert.equal(translate('จำนวนรับ TCAS 2569 รอบ 3'), 'Seats in TCAS round 3, 2026');
});
