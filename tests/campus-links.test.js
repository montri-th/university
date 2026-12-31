/**
 * Campus rounds (0.1.42, owner 2026-12-30: “ช่วยเติมข้อมูล campus ต่างๆของ จุฬา ธรรมศาสตร์ มหิดล ให้ครบ และมีคุณภาพพอในการขึ้น demo web และ Yolk”):
 * a link the research team confirmed carries its page; a link by name alone never crosses provinces; what a site is
 * reads in the reader's words, in Thai and English; the build lists the next round's candidates.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import {load, readJSON} from './helpers.js';
import {hasPoint, LINKS, SITE_KIND, COORD_TH, unitWords} from '../js/model.js';
import {facultiesOf, unlocatedOf, buildSiteDetail} from '../js/profile-model.js';
import {reportedWord, renderSite} from '../js/panel.js';
import en from '../js/lang-en.js';

const plain = s => s.replace(/\s+/g, '');

test('a confirmed link names the public page that confirms it; other links name none', () => {
  const {data} = load();
  for (const s of data.sites) {
    if (s.link === 'confirmed') assert.match(s.linkUrl, /^https?:\/\/(?!docs\.google\.com|drive\.google\.com)/, `${s.id}: ${s.linkUrl}`);
    else assert.equal(s.linkUrl, '', `${s.id}: a ${s.link || 'missing'} link has no page`);
  }
  assert.ok(LINKS.confirmed.th && LINKS.confirmed.title);
});

test('a link by name alone never puts the unit in another province than the site’s point', () => {
  const {data, raw} = load();
  for (const s of data.sites.filter(x => x.unit && hasPoint(x) && ['name', 'name-ws', 'qualified'].includes(x.link))) {
    assert.equal(s.unit.province, s.province, `${s.id}: ${s.link} link across provinces`);
  }
  const report = readJSON('data/build-report.json').checks;
  assert.ok(Array.isArray(report.siteUnitLinksDropped), 'dropped links are reported');
  for (const c of report.siteUnitProvinceConflicts) assert.ok(['confirmed', 'pilot'].includes(c.link), `${c.site}: ${c.link}`);
  assert.equal(raw.meta.counts.sites, data.sites.length);
});

test('what a site is: every word has its English, and an unknown research value shows no chip', () => {
  const words = new Set(Object.values(SITE_KIND));
  for (const w of words) assert.ok(en.exact[w], `English for ${w}`);
  assert.ok(en.exact['ประเภทพื้นที่ตามที่ทีมวิจัยบันทึกจากหน้าทางการ']);
  assert.ok(en.exact[COORD_TH.osm], 'English for the OSM point');
  assert.equal(SITE_KIND.physical_site_as_officially_published_not_assumed_legal_campus, undefined);
});

test('the next round’s candidates: a unit with no site, the one free site of its university in its province', () => {
  const {data} = load();
  const report = readJSON('data/build-report.json').checks;
  const units = new Map(data.units.map(u => [u.id, u]));
  const sites = new Map(data.sites.map(s => [s.id, s]));
  const multi = new Set(report.unitsMultiCampus);
  for (const c of report.unitSiteCandidates) {
    assert.ok(!multi.has(c.unit), `${c.unit} teaches at several sites: not a candidate`);
    const u = units.get(c.unit), s = sites.get(c.site);
    assert.ok(u && s, `${c.unit} → ${c.site}`);
    assert.equal(u.site, null, `${c.unit} has no site yet`);
    assert.equal(s.unit, null, `${c.site} names no unit yet`);
    assert.equal(s.uni, u.uni);
    assert.equal(s.province, u.province);
  }
});

test('a campus lists a faculty once: no name twice, spaces aside, and its figure is what the student file wrote, added up', () => {
  const {data, campus} = load();
  let joined = 0;
  for (const [i, list] of campus.faculties) {
    const site = data.sites[i], names = list.map(f => plain(f.name));
    assert.equal(new Set(names).size, names.length, `${site.id}: a faculty is listed twice`);
    for (const f of list) {
      if (f.ufs) {
        assert.ok(f.ufs.length > 1 && new Set(f.ufs).size === f.ufs.length && f.ufs[0] === f.uf, `${site.id} ${f.name}: ufs`);
        assert.ok(f.ufs.every(k => site.unit.faculties[k]), `${site.id} ${f.name}: rows of the linked unit`);
      }
      if (!f.reported) continue;
      joined += f.reported.length > 1;
      assert.ok(f.reported.length, `${site.id} ${f.name}: an empty list says nothing`);
      assert.equal(f.reported.reduce((n, r) => n + r.students, 0), f.students, `${site.id} ${f.name}: the rows add up`);
      assert.ok(f.reported.every(r => r.name && r.unit && Number.isInteger(r.students)), `${site.id} ${f.name}: name, unit, students`);
      if (f.reported.length === 1) assert.notEqual(plain(f.reported[0].name), plain(f.name), `${site.id} ${f.name}: one row of its own name needs no word`);
    }
  }
  assert.ok(joined >= 9, `${joined} faculties whose students stand in several rows of the student file`);
});

test('no academic unit a placed faculty stands for is listed again as without a place', () => {
  const {data, campus} = load();
  for (const [i, site] of data.sites.entries()) {
    if (!site.unit) continue;
    const placed = facultiesOf(site, i, campus), left = unlocatedOf(site, placed);
    const taken = new Set(placed.flatMap(f => f.ufs || [f.uf]).filter(k => k >= 0).map(k => site.unit.faculties[k]));
    assert.ok(!left.some(f => taken.has(f)), `${site.id}: placed and unplaced`);
  }
});

test('the panel says where such a figure comes from, and the English page says it too', () => {
  assert.equal(reportedWord({name: 'คณะ ก'}), '');
  assert.equal(reportedWord({name: 'คณะ ก', reported: [{name: 'คณะก', students: 5}]}), '', 'a space is no other name');
  assert.equal(reportedWord({name: 'คณะ ก', reported: [{name: 'คณะ ข', students: 3370}]}), 'ชื่อในแฟ้ม อว. คณะ ข');
  assert.equal(reportedWord({name: 'คณะ ก', reported: [{name: 'คณะ ก', students: 1737}, {name: 'คณะก', students: 27}]}), 'รวมจากแฟ้ม อว. 1,737 + 27 คน');
  assert.equal(reportedWord({name: 'คณะ ก', reported: [{name: 'คณะ ข', students: 1709}, {name: 'คณะ ค', students: 1}]}), 'รวมจากแฟ้ม อว. คณะ ข 1,709 + คณะ ค 1 คน');
  const tools = {name: x => `<${x}>`};
  const english = text => { for (const [re, out] of en.patterns) { const m = re.exec(text); if (m) return typeof out === 'function' ? out(m, tools) : out; } return null; };
  assert.equal(english('ชื่อในแฟ้ม อว. คณะ ข'), '<คณะ ข> in the MHESI file');
  assert.equal(english('รวมจากแฟ้ม อว. 1,737 + 27 คน'), '1,737 + 27 students added up from the MHESI file');
  assert.equal(english('รวมจากแฟ้ม อว. คณะ ข 1,709 + คณะ ค 1 คน'), '<คณะ ข> 1,709 + <คณะ ค> 1 students added up from the MHESI file');
  const {data, index, campus} = load();
  const [i, list] = [...campus.faculties].find(([, l]) => l.some(f => f.reported?.length > 1));
  const f = list.find(x => x.reported?.length > 1), site = data.sites[i];
  const html = renderSite(buildSiteDetail(site, {data, campus, siteIndex: i}), {meta: data.meta, unit: unitWords('students'), index, osmDate: '2026-11-10'});
  assert.ok(html.includes(reportedWord(f)), `${site.id}: ${reportedWord(f)}`);
});

test('a unit that teaches at several campuses is linked to none of them; the build says which faculties it joined', () => {
  const {data} = load();
  const report = readJSON('data/build-report.json').checks;
  const multi = new Set(report.unitsMultiCampus);
  for (const s of data.sites) assert.ok(!s.unit || !multi.has(s.unit.id), `${s.id}: ${s.unit?.name} teaches at several campuses`);
  const southeast = data.units.find(u => u.name === 'มหาวิทยาลัยเซาธ์อีสท์บางกอก');
  assert.ok(multi.has(southeast.id) && southeast.site === null, 'Bang Na and Bang Phli: its contact page names two campuses');
  for (const j of report.facultyRowsJoined) {
    assert.ok(j.rows.length > 1 && ['name', 'research'].includes(j.by) && data.sites.some(s => s.id === j.site), `${j.site} ${j.name}`);
  }
});
