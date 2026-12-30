/**
 * Campus rounds (0.1.42, owner 2026-12-30: “ช่วยเติมข้อมูล campus ต่างๆของ จุฬา ธรรมศาสตร์ มหิดล ให้ครบ และมีคุณภาพพอในการขึ้น demo web และ Yolk”):
 * a link the research team confirmed carries its page; a link by name alone never crosses provinces; what a site is
 * reads in the reader's words, in Thai and English; the build lists the next round's candidates.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import {load, readJSON} from './helpers.js';
import {hasPoint, LINKS, SITE_KIND, COORD_TH} from '../js/model.js';
import en from '../js/lang-en.js';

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
