# Campus rounds — how the campus data gets complete

Since 0.1.42 (2026-12-30; owner, VERBATIM: “ช่วยเติมข้อมูล campus ต่างๆของ จุฬา ธรรมศาสตร์ มหิดล ให้ครบ และมีคุณภาพพอในการขึ้น demo web และ Yolk”). The research master is the only place campus data changes; the page and Yolk both read it. A round takes a group of universities to the bar below, the research team writing the rows, this repository checking and building them.

## The bar for one university

1. Every place the university's own pages name for teaching, training or research has its row in `29_DEMO_SITES` (closed, moved or duplicate rows are R0 with the reason).
2. The name is the official one; `site_kind` is one of the seven words a reader sees (`js/model.js#SITE_KIND`): `main_campus` · `campus` · `education_area` · `education_centre` · `research_station` · `field_training_site` · `medical_teaching_site`.
3. A point from the university's page or OpenStreetMap — never Google Maps — or none, said as none. An extent only from an OpenStreetMap area matched by name, operator and address, approximate and never legal.
4. The area the university publishes, as written, after the `|` of `official_area_label`.
5. Every reporting unit names one site with the page that confirms it (`38` `identity_link_method` `research_confirmed…`, `source_url`), or is recorded as a unit of several campuses and not linked (`research_multi_campus_unit_not_linked`; its faculties carry the places).
6. Every academic unit of `39_FACULTY_SPATIAL_STATUS` has a place in `31_DEMO_UNIT_SITES` from its own contact page, unless it is not a place. A faculty the student file still writes under an old name keeps that row, and its `unit_link_status` points to the row with the current official name: `same_faculty_as:<faculty_site_id>`, with the page that says it was renamed or merged as `membership_source_url`. Rows of one site with one name need no pointer: the build joins them (`DATA_METHOD.md` §6).
7. `yolk_level` R4 for a row with a point and evidence, R3 for an identity without a point yet.

## What the build does with it

- Link kinds (`js/model.js#LINKS`): `confirmed` (new) besides `pilot`, `name`, `name-ws`, `qualified`. A confirmed link must carry a public page, shown in the source details as “หน้าที่ยืนยัน”.
- A link by name alone that puts the unit in another province than the site's point is not shown and is listed in `meta.checks.siteUnitLinksDropped` (`data/build-report.json`); a confirmed or pilot link across provinces stays and is listed in `siteUnitProvinceConflicts`. The students always stay in the province the student file names.
- A unit that lists more than one site stops the build.
- `meta.checks.unitSiteCandidates`: every unit with no site whose university has exactly one site in the unit's province, that site naming no unit — the next round's list. Never applied by the build.
- `29.coordinate_status` `osm_named…`: a named OpenStreetMap point of a site OSM draws no area for.

## Tools

```sh
# OpenStreetMap candidates, offline, from a Geofabrik country extract (about 4 minutes for Thailand)
python3 -I scripts/osm-campus-candidates.py --pbf thailand-YYMMDD.osm.pbf --patterns patterns.json --out cand.json
#   patterns.json: {"<university key>": ["<regex of its names>", …]}

# The gate before a build: the round's rows against the rules (errors stop the round, warnings go back with the row id)
# --previous: a unit whose decision changed since the round before stops it, until someone has read why (--accept <spatial_scope_id>)
python3 -I scripts/check-campus-rows.py --tabs <tabs-dir> --previous <tabs-dir of the round before> --uni UNIREF-… UNIREF-… --out findings.json
```

Read every `one-faculty-two-names` warning against the university's pages, and open a sample of the evidence pages in every round, not only in the first.

Then the rebuild of `DATA_METHOD.md` §13, the tests, and a comparison with the previous release: the links, sites and faculties of universities outside the round must not change unless the sheet's history explains it.

## Order of rounds

1. The pilot (0.1.42): Chulalongkorn, Thammasat, Mahidol, and the National Sports University's Bangkok campus (a link across provinces).
2. `unitSiteCandidates` and the OpenStreetMap extents already in `30_DEMO_GEOMETRY` that wait for a site row (wave 1, 0.1.43: 114 of 118 units confirmed, 2 teach at several sites, 2 not confirmed; 32 extents matched, 7 new sites).
3. The universities with the most students in units without a site, twenty at a time (wave 2, 0.1.44: 14 universities, the others of the first twenty are networks).
4. The multi-campus networks (Mahachulalongkornrajavidyalaya, Mahamakut, Ramkhamhaeng, Sukhothai Thammathirat, the National Sports University, the Rajamangala and Rajabhat networks; wave 3, 0.1.44: 28 universities).
5. Everything else: extents, published areas and faculty places for every university (wave 4, 0.1.45: 128 universities and institutions; then a points round for the sites without a point, from the OpenStreetMap extract by the sites' own names).
6. A fix round (0.1.47): one faculty under two names (6 pointers), and a decision of wave 1 that wave 4 had taken back (Southeast Bangkok University teaches at two campuses). Both checks were added to the gate then.
