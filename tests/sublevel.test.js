/**
 * Province → district → subdistrict on University (js/sublevel.js, js/campus-area.js, js/app.js, js/panel.js#renderOverview).
 *
 * Campuses go down, students do not. The page's own options (createSubLevel) and its own openLevel are read from
 * js/app.js and run here on the published data. tests/fixtures/subdistricts-cut.json holds two districts of the outline
 * files CityMETER · Administrative Area publishes, their rows as published.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import * as model from '../js/model.js';
import {buildAreaIndex, areaLabel} from '../js/areas.js';
import {buildCampusModel, buildDistrictLevel, districtRank, renderCampusArea} from '../js/campus-area.js';
import {buildBreadcrumb, DATASET} from '../js/breadcrumb.js';
import {createSubLevel, districtOfCode, provinceOfCode} from '../js/sublevel.js';
import {createCodec, serialize} from '../js/shell/url.js';
import {SUBAREA_BASE, openedBy} from '../js/shell/subareas.js';

const DISTRICTS = ['1002', '5001'];
const read = f => JSON.parse(readFileSync(new URL(`../${f}`, import.meta.url), 'utf8'));
const app = readFileSync(new URL('../js/app.js', import.meta.url), 'utf8');
const cut = read('tests/fixtures/subdistricts-cut.json');
const areaIndex = read('data/area-index.json');
model.setProvinces(areaIndex.provinces);
const index = buildAreaIndex(areaIndex), data = model.decodeDataset(read('data/universities.json'), index);
const names = d => { const a = index.byId.get(d), p = model.provinceByCode(a.province); return {district: {th: areaLabel(a), en: a.nameEn}, province: {th: p.th, en: p.en}}; };
const FILTERS = [{}, {type: data.types[0].id}, {search: 'ราชภัฏ'}];
const text = html => html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');

function pageLevel({missing = false, lang = 'th'} = {}) {
  const made = /const subs = createSubLevel\((\{[\s\S]*?\n\})\);/.exec(app)?.[1];
  assert.ok(made, 'the page makes its level in js/app.js');
  const fetchJSON = async url => { const code = url.replace(SUBAREA_BASE, '').replace('.json', ''); if (missing || !cut[code]) throw Object.assign(new Error('not found'), {status: 404}); return cut[code]; };
  const scope = {fetchJSON, outlineJSON: fetchJSON, LANG: lang, DATASET, state: {index}, buildCampusModel, hasPoint: model.hasPoint, onOutlines() {}, partial() {}, console: {warn() {}}};
  return createSubLevel(new Function(...Object.keys(scope), `return (${made});`)(...Object.values(scope)));
}
const world = async options => { const subs = pageLevel(options); for (const d of DISTRICTS) await subs.ensure(d); return subs; };

test('the subdistricts and the campuses without one are the campuses of the district, under every filter', async () => {
  const subs = await world();
  for (const f of FILTERS) for (const d of DISTRICTS) {
    const sites = model.filterSites(data.sites, f), level = subs.open(d, sites, 'campuses'), at = level.areas.map(a => level.get(a.id));
    assert.equal(level.total, sites.filter(s => s.district === d).length, `${d} ${JSON.stringify(f)}: the figure the page shows`);
    assert.equal(at.reduce((n, a) => n + a.value, 0) + level.lost.value, level.total);
    assert.ok(at.every(a => a.count === a.value), 'the number of records of each, for its name on the map');
    for (const a of at) { if (a.state === 'zero') assert.equal(level.lost.count, 0); assert.equal(Boolean(a.fill), a.state === 'measured' || a.state === 'zero'); }
  }
});

test('the districts and the campuses without one are the campuses of the province, and a district is a zero only when every campus has a place', () => {
  for (const p of index.provinces) {
    const level = buildDistrictLevel(data.sites, p.id, index), sites = data.sites.filter(s => s.province === p.id), at = level.areas.map(a => level.get(a.id));
    assert.equal(level.total, sites.length, p.id);
    assert.equal(at.reduce((n, a) => n + a.value, 0) + level.lost.value, level.total, p.id);
    assert.equal(level.lost.noPoint + level.lost.conflict, level.lost.count);
    assert.ok(at.every(a => a.state !== 'zero' || !level.lost.count));
    const held = at.filter(a => a.value > 0);
    if (held.length) assert.equal(districtRank(level, held.sort((a, b) => b.value - a.value)[0].id).rank, 1);
  }
});

test('an address with a subdistrict opens it; one with a code no outline holds, or without outlines, opens its district', async () => {
  const levels = /levels: (\[[^\]]*\]), place: (\{[^}]*\}), provinceOf: provinceOfCode/.exec(app);
  assert.ok(levels, 'the levels of the address stand in js/app.js');
  const codec = createCodec({dataset: DATASET, levels: new Function(`return ${levels[1]}`)(), place: new Function(`return ${levels[2]}`)(), provinceOf: provinceOfCode});
  const open = /\nfunction openLevel\(\) \{[\s\S]*?\n\}\n/.exec(app)?.[0], own = /\nconst openDistrict = [^\n]*\n/.exec(app)?.[0];
  assert.ok(open && own, 'openLevel and openDistrict stand in js/app.js');
  const run = (state, subs) => new Function('state', 'subs', 'districtOfCode', `${own}${open} return openLevel;`)(state, subs, districtOfCode)();
  const subs = await world();
  for (const d of DISTRICTS) {
    const province = provinceOfCode(d), code = subs.open(d, data.sites, 'campuses').areas[0].id;
    assert.equal(codec.decode(`?at=${province}/S/${code}`).own.get('sub'), code);
    assert.equal(codec.decode(`?at=${province}/D/${d}`).own.get('district'), d);
    assert.equal(serialize(codec.encode(new URLSearchParams({sub: code}))), `at=${province}/S/${code}`);
    const state = {siteNational: data.sites, panel: {mode: 'sub', id: code}, fell: false};
    run(state, subs);
    assert.deepEqual([state.panel, state.fell, state.subLevel.district], [{mode: 'sub', id: code}, false, d]);
    const crumbs = buildBreadcrumb({province, area: index.byId.get(d), sub: subs.crumb(code)});
    assert.deepEqual(crumbs.map(c => c.level), ['country', 'province', 'area', 'sub']);
    // No outline holds the code 99 of a district.
    Object.assign(state, {panel: {mode: 'sub', id: `${d}99`}, fell: false}); run(state, subs);
    assert.deepEqual([state.panel, state.fell, state.subLevel.district], [{mode: 'area', id: d}, true, d]);
    assert.deepEqual(openedBy({province, kind: 'S', code: `${d}99`}, subs.store), {province, district: d, sub: ''});
  }
  const none = await world({missing: true}), state = {siteNational: data.sites, panel: {mode: 'sub', id: `${DISTRICTS[0]}01`}, fell: false};
  // The page asks once more for the district it opens; the subdistrict closes when that fails too.
  run(state, none); await new Promise(resolve => setTimeout(resolve, 0)); run(state, none);
  assert.deepEqual([state.panel, state.fell, state.subLevel], [{mode: 'area', id: DISTRICTS[0]}, true, null]);
  assert.match(app, /^ {2}'subareas': \[/m, 'the page has words for the part that is missing');
});

test('an open area counts campuses and names each one; it never adds up the students of their reporting units', async () => {
  const subs = await world(), ctx = {meta: data.meta, index};
  for (const d of DISTRICTS) {
    const level = subs.open(d, data.sites, 'campuses'), above = buildDistrictLevel(data.sites, provinceOfCode(d), index), sites = data.sites.filter(s => s.district === d);
    const list = subs.listHtml(level, {names: names(d)}), html = renderCampusArea({area: index.byId.get(d), sites, total: above.total, rank: districtRank(above, d), lost: above.lost.count, subareas: list}, ctx);
    const students = sites.reduce((n, s) => n + (s.unit?.students || 0), 0);
    assert.doesNotMatch(html, /undefined|NaN|ตร\.กม\./);
    assert.equal(html.split('data-action="select-site"').length - 1, sites.length);
    assert.equal(html.split('class="hint panel-foot provenance"').length - 1, 1, 'one line of dataset, source, date and boundary');
    assert.ok(!text(html).includes(students.toLocaleString('th-TH')), 'no sum of students below a province');
    for (const a of level.areas) assert.equal(list.split(`data-id="${a.id}"`).length - 1, 1, a.id);
    const top = [...level.areas].sort((a, b) => level.get(b.id).value - level.get(a.id).value)[0];
    const sub = renderCampusArea({area: top, sites: level.rowsOf(top.id), total: level.total, sub: subs.view(level, top.id, {names: names(d)})}, ctx);
    assert.ok(sub.includes(`<h2>${subs.word(level)}${top.name}</h2>`) && sub.includes(`data-action="select-area" data-id="${d}"`));
    assert.doesNotMatch(sub, /undefined|NaN/);
  }
  // The districts of a province stand in its panel, five of them and the rest one press away.
  const list = subs.listHtml(buildDistrictLevel(data.sites, 'BKK', index), {names: {province: {th: 'กรุงเทพมหานคร', en: 'Bangkok'}}, limit: 5});
  assert.match(text(list), /^ ?เขตในกรุงเทพมหานคร จำนวนวิทยาเขต 1 /);
  assert.match(text(list), /อีก \d+ เขต 6 /);
  assert.equal(list.split('data-action="select-area"').length - 1, index.areas.filter(a => a.province === 'BKK').length);
});
