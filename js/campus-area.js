/**
 * University · campuses by เขต/อำเภอ and แขวง/ตำบล (js/sublevel.js says who stands where). Pure: no DOM, no map.
 *
 * Only campuses go below the province. The student file gives each reporting unit a province and nothing finer
 * (DATA_METHOD.md §2), so the students of an area smaller than a province are not known, and these views give no sum of
 * them: a campus row names its reporting unit's figure as that unit's, as everywhere on the page.
 * One campus is one, at the point the page draws it. A campus without a point stays with its province.
 */
import {buildCountRamp, classify} from './scales.js';
import {provinceByCode, siteOrder} from './model.js';
import {levelWord} from './shell/subareas.js';
import {LANG} from './shell/i18n.js';
import {esc, num, pct, metricTile, heading, siteList, provenance} from './panel.js';

const say = (th, en) => (LANG === 'en' ? en : th);

/** Campuses per area in the page's own count colours: the model js/sublevel.js, the map and its key read. */
export function buildCampusModel(rows, index, {metric = 'campuses'} = {}) {
  const n = new Map(index.areas.map(a => [a.id, 0]));
  for (const r of rows) if (n.has(r.area)) n.set(r.area, n.get(r.area) + 1);
  const ramp = buildCountRamp([...n.values()]);
  const areas = index.areas.map(a => { const c = classify(n.get(a.id), ramp); return {id: a.id, name: a.name, value: n.get(a.id), count: n.get(a.id), state: c.state, fill: c.fill}; });
  return {metric, areas, ramp, zeroCount: 0, noDataCount: 0};
}

/**
 * The districts of a province by their campuses, in the shape js/sublevel.js#subListHtml reads. `rows`: campuses under
 * the filters. A campus without a point, or with one in another province than its source names, is counted apart.
 */
export function buildDistrictLevel(rows, province, index) {
  const areas = index.areas.filter(a => a.province === province), known = new Set(areas.map(a => a.id)), mine = rows.filter(r => r.province === province);
  const none = mine.filter(r => !known.has(r.area)), noPoint = none.filter(r => !r.area).length;
  const by = new Map(buildCampusModel(mine, {areas}).areas.map(a => [a.id, {...a, state: a.value ? 'measured' : none.length ? 'unknown' : 'zero'}]));
  return {kind: 'D', metric: 'campuses', province, areas, count: mine.length, total: mine.length, get: id => by.get(id) || null,
    lost: {count: none.length, value: none.length, noPoint, conflict: none.length - noPoint, outside: 0}};
}

/** The rank of a district among those of its province that hold a campus: {rank, of}; null without one. */
export function districtRank(level, id) {
  const held = level.areas.map(a => level.get(a.id)).filter(a => a.value > 0), own = level.get(id)?.value || 0;
  return own ? {rank: held.filter(a => a.value > own).length + 1, of: held.length} : null;
}

/**
 * An open district, or an open subdistrict (`sub`: js/sublevel.js#subView): how many campuses, of how many universities,
 * its share of the area above, its subdistricts (`subareas`) and the campuses themselves. `lost`: campuses of the
 * province without a district; one of them may stand in an area that shows none.
 */
export function renderCampusArea({area, sites, total = 0, rank = null, lost = 0, sub = null, subareas = ''}, ctx = {}) {
  const level = sub ? 'S' : 'D', word = levelWord(level, area.province), province = provinceByCode(area.province)?.th || area.province, name = `${word}${area.name}`;
  const up = sub ? `<button type="button" class="link-button" data-action="select-area" data-id="${esc(sub.district)}">${esc(sub.over)}</button> · ` : '';
  const other = LANG === 'en' ? `<p class="subtle" lang="th" translate="no">${esc(name)}</p>` : area.nameEn ? `<p class="subtle">${esc(area.nameEn)}</p>` : '';
  const line = sub ? sub.rank : rank ? say(`อันดับ ${num(rank.rank)} จาก ${num(rank.of)} ${word}ที่มีวิทยาเขต`, `Rank ${num(rank.rank)} of ${num(rank.of)} districts with a campus`) : '';
  const above = sub ? levelWord('D', area.province) : 'จังหวัด', share = sites.length ? metricTile(pct(sites.length, total), say(`ของ${above}`, sub ? 'of the district' : 'of the province'), 'compare', say(`${num(sites.length)} จาก ${num(total)} แห่ง`, `${num(sites.length)} of ${num(total)} campuses`)) : '';
  const universities = new Set(sites.map(s => s.uni?.id).filter(Boolean)).size;
  const empty = sites.length ? '' : sub?.note || `<div class="empty-note" role="note"><strong>${lost ? say(`ยังไม่พบวิทยาเขตที่ระบุ${word}นี้ได้`, `No campus placed in this ${levelWord(level, area.province, 'en')} yet`) : say(`ไม่พบวิทยาเขตใน${word}นี้ตามตัวกรอง`, `No campus in this ${levelWord(level, area.province, 'en')} under this filter`)}</strong>${lost ? `<span>${say(`อีก ${num(lost)} แห่งของจังหวัดนี้ยังไม่มีพิกัด`, `${num(lost)} more of this province have no point yet`)}</span>` : ''}</div>`;
  const list = [...sites].sort(siteOrder);
  return `<section class="detail-head">
      <button type="button" class="btn quiet back" data-action="back">กลับ</button>
      <div class="identity"><i class="identity-pic pictogram pic-maps" aria-hidden="true"></i><div>
        <p class="eyebrow">${say(word, levelWord(level, area.province, 'en').replace(/^./, c => c.toUpperCase()))} · ${up}<button type="button" class="link-button" data-action="select-province" data-id="${esc(area.province)}">${esc(province)}</button></p>
        <h2>${esc(name)}</h2>${other}</div></div>
      ${sites.length ? `<div class="metrics compact is-three">${metricTile(sites.length, 'วิทยาเขต', 'maps')}${metricTile(universities, 'มหาวิทยาลัย', 'school')}${share}</div>` : ''}
      ${line ? `<p class="rank-line"><i class="pictogram pic-rank" aria-hidden="true"></i>${esc(line)}</p>` : ''}${empty}
    </section>
    ${subareas}${list.length ? `<section class="panel-section"><div class="section-heading">${heading('maps', 'วิทยาเขตบนแผนที่')}<span class="hint">${num(list.length)} แห่ง</span></div>${siteList(list)}</section>` : ''}
    ${provenance(ctx, `${name} · ${sub ? sub.where : province} · ขอบเขตของ CityMETER`, {students: list.some(s => s.unit), roster: list.some(s => s.roster.length)})}`;
}
