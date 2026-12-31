# CityMETER · University — data and method

How `data/universities.json` and `data/campus.json` are built, what one row and one figure mean, and what the demo
never claims. Every number below is a snapshot of release 0.1.19 (built 2026-12-04 from the research master as the
owner exported it a second time that night, after the research team recorded the partial moves and the absorbed
units; §2a was read then, §6c on the first export of that night, §5, §6b and the site counts on the second export of
2026-12-03, and the earlier sections keep the figures of the release that wrote them where nothing changed). The page computes everything from the data at run time, so these are
fixtures, not constants.

## วิธีนับ — อ่านตัวเลขในหน้าอย่างไร

หน้าจอไม่มีคำเตือน (กติกาเดียวกับ CityMETER · Hotel ที่เจ้าของตั้งไว้ 1 พ.ย. 2569: งดข้อความเตือนบนจอ) ทุกบรรทัดที่มาท้ายหน้ามีลิงก์ “วิธีนับ” มาที่นี่ ขอบเขตของตัวเลขอยู่ตรงนี้ที่เดียว

- **นักศึกษา** = จำนวนนักศึกษาตามแฟ้มนักศึกษาของ อว. ปีการศึกษา 2568 ภาค 2 (`univ_std_11_01_2568_2.csv`) ตามที่แฟ้มรวมไว้ต่อหน่วยรายงาน ไม่ใช่จำนวนคนที่อยู่ในวิทยาเขต จำนวนที่นั่ง อัตราการเข้าเรียน หรือขนาดตลาด ตัวเลขเป็นยอดที่แฟ้มรวมไว้ ไม่ได้ตรวจว่าเป็นจำนวนคนที่ไม่ซ้ำกัน
- **หน่วยรายงาน** = มหาวิทยาลัย วิทยาเขต หรือสถาบันที่แฟ้มรายงานแยกไว้ (303 หน่วย) เป็นเส้นทางการรายงาน ไม่ใช่สถานที่ หน่วยหนึ่งอาจรวมนักศึกษาของหลายพื้นที่
- **จังหวัด** = จังหวัดที่แฟ้มระบุให้หน่วยรายงานนั้น นักศึกษาของหน่วยทั้งหมดนับในจังหวัดนั้น ไม่แบ่งตามจุดหรือวิทยาเขต มหาวิทยาลัยรัฐไม่จำกัดรับ (รามคำแหง · สุโขทัยธรรมาธิราช) รายงานนักศึกษาทั้งหมดไว้ในจังหวัดของหน่วย แม้นักศึกษาเรียนทางไกลหรือที่ศูนย์ในจังหวัดอื่น หน้าแรกจึงมีแท่งเทียบ “ไม่นับมหาวิทยาลัยเปิด” · จังหวัดที่ไม่มีหน่วยรายงาน = 0 ในแฟ้มนี้ (ขอบไม่มีสี) ไม่ได้แปลว่าไม่มีการเรียนการสอนในจังหวัด
- **สัดส่วนของประเทศ** = นักศึกษา (หรือหน่วยรายงาน) ในจังหวัดที่เลือก ÷ ทั้งประเทศในตัวกรอง · **สัดส่วนของจังหวัด** (เมื่อเลือกจังหวัด) = ของมหาวิทยาลัยที่เลือก ÷ ทั้งจังหวัด
- **ประเภทสถาบัน** = จัดกลุ่มเพื่ออ่านแผนที่ จากประเภทสถาบันในแฟ้ม อว. (`16_ENROLMENT.institution_type_raw`): รัฐในกำกับ · รัฐ (จำกัดรับ) · รัฐ (ไม่จำกัดรับ) · ราชภัฏ · ราชมงคล · เอกชน · สถาบันและวิทยาลัยเอกชน · นอกสังกัด อว. · สถาบันต่างประเทศ · นานาชาติ (0.1.14: สถาบันที่ไม่มีในแฟ้ม อว. แต่ทีมวิจัยระบุขอบเขตว่าเป็นมหาวิทยาลัยต่างประเทศที่เปิดในไทยหรือสถาบันบัณฑิตศึกษานานาชาติ, `40_UNIVERSITY_COVERAGE.coverage_scope`) ไม่ได้บอกคุณภาพหรืออันดับ
- **ระดับ** = คอลัมน์ระดับของแฟ้ม: ป.ตรี · ป.โท · ป.เอก · อื่น ๆ (ปวช. ปวส. ประกาศนียบัตรบัณฑิต ประกาศนียบัตรบัณฑิตชั้นสูง ประกาศนียบัตร และอนุปริญญา)
- **คณะของหน่วยรายงาน** = ป้ายคณะในแฟ้ม (`FAC_NAME`) พร้อมนักศึกษาชาย/หญิงตามแฟ้ม ป้ายเป็นของแฟ้ม ไม่ได้ยืนยันว่าเป็นหน่วยงานแยก
- **วิทยาเขต** (“แห่ง” บนแผนที่) = พื้นที่ของมหาวิทยาลัยที่ทีมวิจัยตรวจสำหรับเดโม (`29_DEMO_SITES`, 432 แห่ง) ไม่ใช่สำมะโนวิทยาเขตที่เปิดสอน และชื่อพื้นที่บางแห่งมาจาก OpenStreetMap
- **การเปลี่ยนแปลงของนักศึกษา** (แนวโน้มนักศึกษา และแผนที่ “การเปลี่ยนแปลง”) = นักศึกษาของหน่วยวิชาการ (คณะ) เดียวกันในภาค 2 ปีการศึกษา 2567 เทียบภาค 2 ปีการศึกษา 2568 รวมทุกชั้นปีตามแฟ้ม อว. นับเฉพาะคณะที่รายงานทั้งสองภาค (“คนในหน่วยเดียวกัน”) คณะที่เปิดใหม่ ปิด หรือเปลี่ยนชื่อการรายงานไม่ถูกนับทั้งสองฝั่ง จึงบอกเสมอว่าเทียบได้กี่ % ของนักศึกษาวันนี้ · ไม่เทียบภาค 1 กับภาค 2 (ภาค 1 มีนักศึกษามากกว่าภาค 2 ของปีเดียวกันเสมอ) · **ฐานน้อย** = นักศึกษาที่เทียบได้ในภาค 2/2567 น้อยกว่า 1,000 คน (คณะ: 200 คน) แสดงการเปลี่ยนแปลงเป็นจำนวนคน ไม่แสดง % และไม่ลงสี · ไม่ใช่อัตราการรับเข้า จำนวนผู้สมัคร หรือการคาดการณ์ ลดหรือเพิ่มไม่ได้บอกว่าดีหรือแย่
- **นักศึกษาตามหน่วยรายงาน** (บนหน้าวิทยาเขต) = นักศึกษาของหน่วยรายงานที่ผูกกับวิทยาเขตนั้น บอกชื่อหน่วยและวิธีผูก (ตรงกับรายชื่อนำร่อง · ชื่อตรงกับทะเบียน อว. 2566 ทุกตัวอักษร · ตรงเมื่อไม่นับช่องว่าง · ชื่อที่ระบุวิทยาเขต) ไม่ใช่จำนวนคนในพื้นที่นั้น วิทยาเขตที่ไม่มีหน่วยผูกไม่แสดงตัวเลขนักศึกษา (ไม่ใช่ 0)
- **กรอบราว N ไร่** = พื้นที่ของกรอบจาก OpenStreetMap ที่ทีมวิจัยจับคู่ (ตร.ม. ÷ 1,600) เป็นค่าประมาณ ไม่ใช่โฉนด แนวเขตตามกฎหมาย หรือเนื้อที่ทางการ · **เนื้อที่** = ตามที่มหาวิทยาลัยเผยแพร่ แสดงตามที่เขียนไว้
- **คณะในพื้นที่นี้** = คณะที่ทีมวิจัยระบุว่าอยู่ในพื้นที่นี้ (`31_DEMO_UNIT_SITES`) พร้อมรูปอาคาร พื้นที่ หรือจุดของคณะเมื่อมี · “N คนตามหน่วยรายงาน” ข้างชื่อคณะ = นักศึกษาของคณะนั้นในแฟ้ม อว. ของหน่วยรายงานที่ทีมวิจัยผูกไว้ ไม่ใช่คนในพื้นที่หรือในอาคาร (หน้าอาคารจึงแสดงชื่อคณะอย่างเดียว) · คณะหนึ่งมีหนึ่งรายการต่อวิทยาเขต (0.1.47): ถ้าแฟ้มเขียนคณะเดียวไว้หลายรายการ หน้าเว็บรวมยอดและบอกทุกรายการที่รวม (“รวมจากแฟ้ม อว. 737 + 27 คน”) ถ้าแฟ้มใช้ชื่ออื่น บอกชื่อนั้นไว้ข้างยอด (“ชื่อในแฟ้ม อว. …”) · **อาคารของคณะ** = อาคารบนแผนที่ที่จุดภายในของรูปคณะตกอยู่ · **คณะในอาคารนี้** = คณะที่รูปของคณะตกในขอบอาคารนั้น ความสูง “สูงราว” เป็นค่าประมาณของชุดข้อมูลอาคาร
- **ค่าธรรมเนียมตามประกาศ** = บรรทัดค่าธรรมเนียมในประกาศของมหาวิทยาลัย (14 พื้นที่นำร่อง) ตามหลักสูตรและแผนที่ประกาศระบุ แต่ละบรรทัดมีภาค (ปกติ/พิเศษ/นานาชาติ ฯลฯ) ส่วนประกอบ ช่วงที่จ่าย (ต่อภาค ต่อปี ตลอดหลักสูตร) กลุ่มนักศึกษา และรุ่นที่รับเข้า ในสกุลเงินของประกาศ (บาท หรือ CNY ไม่แปลงค่า) ไม่ใช่ค่าใช้จ่ายทั้งปริญญา ระดับราคา หรือการเทียบระหว่างมหาวิทยาลัย และ “หลักสูตรในประกาศ” ไม่ได้ยืนยันว่าหลักสูตรนั้นเปิดรับในปีนี้
- **การรับรองคุณภาพ** = ตามที่หน่วยงานเผยแพร่ (กรอบ สถานะ ช่วงปี ผู้รับรอง ลิงก์) ไม่ใช่คะแนนหรืออันดับ
- **ทะเบียน 2566** (จุดสีเทา) = จุดในทะเบียนสถานศึกษาของ อว. ปีการศึกษา 2566 ที่ยังไม่มีพื้นที่ที่ทีมวิจัยตรวจ ไม่นับรวมและไม่มีนักศึกษา จุดที่อยู่นอกจังหวัดของระเบียนตัวเองไม่วาด
- **ใกล้รถไฟฟ้า / รัศมีสถานี** = ระยะตรงจากจุดอ้างอิงของสถานีที่เปิดแล้วใน CityMETER Transit (รอบสถานี 1 กม.) ไม่ใช่ระยะเดิน เวลาเดินทาง หรือเขตบริการ · **สถานีที่กำลังสร้าง** = โครงการ ยังไม่ใช่บริการ
- **ภูมิประเทศ** = พื้นดินรอบจุด (รัศมี 500 ม. ต้นไม้ 300 ม.) จาก SRTM 30 ม. และแผนที่ OSM ไม่ใช่การประเมินความเสี่ยง
- **โลโก้** = ตราที่มหาวิทยาลัยเผยแพร่เอง จากชุดโลโก้ของทีมวิจัย 104 จาก 173 ชื่อ (ตรวจ 9 พ.ย. และ 25 ธ.ค. 2569) ใช้เพื่อระบุมหาวิทยาลัย แหล่งไม่ได้ระบุเงื่อนไขการนำไปใช้ซ้ำ · ชื่อที่ยังไม่มีไฟล์แสดงเฉพาะชื่อ

## 1. Sources

| Input | What it is | Published here? |
|---|---|---|
| Research master “CityMETER University & Faculty Thailand — Research Master 2026-10-31” | The research team's Google Sheet (registry `research.TH.university`). Release 0.1.19 reads the owner's second .xlsx export of 2026-12-04 (the sheet last modified 2026-12-03 17:50 UTC; SHA-256 `e46f9f00…228d`, 37,354,416 bytes); every tab converted to CSV with exact cell values (`scripts/xlsx-to-csv.py`; 54 tabs, each tab's SHA-256 in `meta.tabs`). Against the first export of that night (`0034dbe7…0a3b`, read by 0.1.18) only `46_UNIT_CONTINUITY` changed (76 → 120 pairs, §2a). Against the third export of 2026-12-03 (`755a3102…8483`, read by 0.1.17), the first export of 2026-12-04 had: `46_UNIT_CONTINUITY` holds the research team's second pass (§2a); `47_TCAS69_ROUND3` gained `seat_pool_id` and `institution_context_id`, longer notes on 434 rows and, on four Suranaree rows the table leaves blank, the seats of their joint-admission pool from the CUPT PDF (§6c); and another job of that evening (“CV-SHEET-A”, logged in a new tab `99_CHANGE_LOG`) added two empty tracking columns, `row_updated_at` and `row_change_id`, to `02_ACADEMIC_UNITS` and `29_DEMO_SITES` — no value of those tabs changed, and the build reads them by header. 25 tabs are read by `scripts/build-data.py#TABS`, two by `scripts/build-tuition.py` (`42_TUITION_TIERS`, and `07_FEES` for the payer category of those rows only) and one by `scripts/build-admission.py` (`47_TCAS69_ROUND3`). Earlier releases: 0.1.16 the second export of 2026-12-03 (`672bf7bd…8d1a`), 0.1.14 and 0.1.15 the first (`b77545cc…8905`). Release 0.1.2 read the export of 2026-11-12 08:18 (`2ab7cda4…f017`), taken after the Chula pilot (§6a). | No: neither the sheet, its address, its export nor its cells. Only the fields below, per record. |
| MHESI student file 2568/2 | `https://info.mhesi.go.th/open_data/univ_std_11_01_2568_2.csv` (SHA-256 `2decc2b3…2922`, checked 2026-10-31), summed by the research team per reporting unit in `20_INSTITUTION_CONTEXTS` and per unit · faculty · level in `16_ENROLMENT`. | Students per unit, level, faculty and sex, as the file reports them. |
| MHESI institution roster 2566 | `https://data.mhesi.go.th/…/univ_uni_11_01_2566.xlsx` (SHA-256 `5d18193c…4582`, checked 2026-10-31), in `03_CAMPUS_ROSTER`. | Names, campus labels and candidate points. Not the official institution codes (UNIV_ID). |
| Universities' own pages | Official URLs, faculties, programme and fee announcements (`32_DEMO_OFFERINGS`, `33_DEMO_FEE_LINKS`), quality pages (`08_QUALITY`), published areas, as the research team recorded them with their public links. | Yes, with the link of each page. |
| OpenStreetMap | Campus extents and faculty buildings the research team matched (`30_DEMO_GEOMETRY`, ODbL). | Yes, the geometry, credited. |
| Logo package | `university-web-logos-2026-11-09.zip` (SHA-256 `4a7cdb90…70fa`), `LOGO_LIBRARY`; every file is checked against `logo_sha256` before it is copied. | 15 files, content-addressed (`assets/logos/<sha16>.<ext>`). |
| Logo round of 2026-12-25 | 89 more marks, each from the university's own site or official account, one row per university in `LOGO_LIBRARY` (file, SHA-256, plate, page, day). `scripts/logos.py` checks every file against the row, refuses an SVG that holds more than a drawing, scales a picture over 400 px or 60 KB down (never recoloured, never cropped; `sourceSha256` names the library's file) and stops when a mark cannot be seen on its plate. | 89 files, 104 in all for 173 universities. The other 69 have no file on record: 0 invented, the page shows their name. |
| CityMETER · Transit | `montri-th/transit` `data/transit.json` (release transit-data-2026-10-31-r1, commit and SHA-256 in `meta.context.rail`). | Stations near the sites (id, names, lines, status, reference point). |
| CityMETER · Shopping Center | `montri-th/shoppingcenter` `data/venues.json` (commit and SHA-256 in `meta.context.retail`), linked by `RETAIL_VENUE_LINKS`. | 4 venue links (name and venue id). |
| Area index, provinces, buildings | `data/area-index.json`, `data/provinces.geojson`, `data/boundary-receipts.json` copied byte for byte from `montri-th/school` @793da70 (there from CityMETER production base info with receipts); `data/building-units/` = those of the CityMETER · Hotel build (via School) plus the 44 อปท. round the campuses this demo evaluated by the same rule (§10a); district outlines of that commit's `data/frames/` are read at build time only. | Yes. |

## 2. Two grains, never added to each other

- **Unit** = a reporting institution context of the student file 2568/2 (`20_INSTITUTION_CONTEXTS`, 303 rows): the students as the source sums them, the province the source names for the unit, the institution type of `16_ENROLMENT`, the faculties and levels of `16_ENROLMENT` (each unit's faculties and levels add up to its students; `tests/data.test.js`). A unit is a reporting path, not a place.
- **Site** = a campus area the research team reviewed for the demo (`29_DEMO_SITES`, 574 rows since campus wave 4 of 2026-12-31 — 466 after waves 2 and 3, 439 after wave 1, 432 after the campus round of 2026-12-30, 421 after the research team's national pass of 2026-12-02, 190 before; 448 with a point, 251 with an extent): a published or reviewed reference point, an approximate extent, faculty memberships, programmes and fees for the pilot campuses, the nearest stations.
- **Students are counted per unit and summed per province only.** A unit's students are never allocated to a site, a polygon, a building or a district (`30_DEMO_GEOMETRY.physical_student_allocation_allowed = FALSE`; `38_CAMPUS_SPATIAL_STATUS`: “ห้ามจัดสรรยอดนักศึกษาลง polygon”).
- A university (`01_UNIVERSITIES`, 173 shown: 156 with units, the others with sites or roster points only; 24 with neither are not shown) sums its units; the units of the latest period carry the `01_UNIVERSITIES` totals.

## 2a. Enrolment change — the same academic units, semester 2 of 2567 and 2568 (0.1.14; continuity 0.1.17–0.1.19)

The question every developer, operator, appraiser and bank asks before a student building — is the market round this
campus growing or shrinking? — and the one no public source answers on a map: the MHESI files are separate semester
snapshots, and nobody lines up the same unit across them. The research team did, in `19_UNIT_PERIOD_STATS` (one row
per academic unit per period, `academic_unit_context_id`, all study years combined, `measurement_basis`
`reported_students_all_study_years`).

- **Pairing**: an academic unit counts when it reports in semester 2 of 2567 **and** in semester 2 of 2568 — the same
  semester one year apart. 2568/1 is in the tab too and is never set beside a second semester (a first semester always
  holds more students than the second of its year). 1,478 academic units report in both.
- **Continuity** (0.1.17, `46_UNIT_CONTINUITY`): a faculty that reports under a new academic unit in 2568/2 is compared
  with the unit it continues when the research team confirmed the pair from the programmes the two share or an
  official document (a renamed faculty, a new reporting code, a move; the owner's decision of 2026-12-03: a new tab,
  pairs with evidence only). Pairs are grouped by the units they connect, and a group is read only when every pair in it
  is confirmed. One that ends in one academic unit of 2568/2 gives that unit a 2567/2 figure: the sum of the units it
  continues. A split (0.1.18) cannot be given to one faculty: its new units are compared together, as one row “A + B”,
  where they sit in one reporting unit (`units.groups`), and wait when they sit in several. A confirmed pair whose units
  do not report the way it says stops the build (`scripts/build-data.py#continuity`). The second export of 2026-12-04
  holds 120 pairs, 103 confirmed and 17 under review; of the pairs between a unit of 2567/2 only and one of 2568/2
  only, 61 continue 59 academic units one to one or by a merge, 2 splits are read, 3 splits across reporting units
  (Western University's graduate school, nursing and medicine) and 7 groups under review wait (`meta.trend.continuity`).
- **Partial moves** (0.1.18; recorded 0.1.19): a faculty that keeps its academic unit but moves part of its students to
  a new unit in 2568/2 — often another reporting unit, another campus or province — is no longer the same unit on both
  sides; a move the research team confirms (relation `partial_move`) takes it out of the comparison in both semesters
  (`scripts/build-data.py#partial_moves`). 17 confirmed pairs take 11 academic units out (17,415 students in 2567/2,
  3,781 in 2568/2; their new units hold 12,973): Suan Sunandha's logistics college (2,579 → 4 in its Bangkok unit while
  its Nakhon Pathom unit reports 1,957) and three more of its colleges, Assumption's business administration (3,225 → 53
  while its Suvarnabhumi unit reports 3,175) and its science faculty, Stamford's business faculty (to its Rama 9 and
  Asoke units), Pacific Institute of Management Science (to its Nimit Mai unit), Dhurakij Pundit, Rajapruk and
  Bansomdejchaopraya Rajabhat. Seven more are under review (Suan Sunandha's political science among them).
- **Absorbed units** (0.1.19, `absorbed`): an academic unit that reported in 2567/2 only, whose students the file
  reports in 2568/2 under a unit that reports in both semesters — the same faculty under another code or another
  campus's name in the earlier file — is part of that unit: its 2567/2 figure is the unit's own plus the units it
  absorbed (`scripts/build-data.py#absorbed`; a unit absorbed once only, the absorbing unit reporting in both
  semesters, or the build stops). 14 confirmed pairs add 5,289 students of 2567/2 to 14 units, ten of them
  Kasetsart's: its 2567/2 file reports faculties of Bangkhen and Sriracha under one another's names (the row named
  architecture at Sriracha, 1,638 students, holds the seven programmes of Sriracha's management sciences), which the
  research team matched by their programmes; four are Rajamangala Phra Nakhon's. Kasetsart compared: +5.0%, not
  +12.7%. Three more are under review (UTCC's graduate school, which its faculties absorbed in 2568/2, among them).
- **Coverage**: 1,526 academic units are compared (1,478 − 11 moved in part + 59 continued), and 2 splits: 1,619,010
  students in 2567/2, 1,666,308 in 2568/2. Units in one period only, and not continued, hold 94,716 (2567/2 only) and
  116,664 (2568/2 only) students; they move neither side, and every headline says what share of today's students the
  comparison covers (93% nationally; 92% before the continuity pairs).
- **Reconciliation**: the 2568/2 figure of every faculty in tab 19 equals its `02_ACADEMIC_UNITS` figure, or the build
  stops; a reporting unit's `prev`/`cur` are the sums of its matched, continued and absorbing faculties and its splits,
  and the national totals equal the matched academic units plus the continued and absorbed ones (`tests/trend.test.js`).
- **Aggregation**: a university, a province, a type adds the matched faculties' sums of its units — never an average of
  percentages, never a unit's change carried into a place it does not report in.
- **States** (LDS EVID-05): *measured* · *small base* (fewer than 1,000 matched students in 2567/2 for a province, a
  university, a unit or a type; 200 for a faculty — a percentage on so few people swings on one programme, so the change
  is said in people, drawn without a colour and outlined on the map) · *no data* (no academic unit reports in both
  semesters). Never a 0% for a missing comparison; a measured zero change reads “ไม่เปลี่ยน”, never “0 คน”.
- **Colour**: LDS 0.9.7 `delta` (sample 20 = zero change; the exact route the Location Intelligence Profile reuses for
  `li.demand_growth`), all 41 samples, ±10% at its ends; a change beyond an end takes the end sample and keeps its exact
  figure, and the legend says “≤ −10%” and “≥ +10%” (the family's outlier policy: explicit, never a silent clamp). The
  same HEX on both themes. Colour never carries alone: every change has its sign, an arrow (▲ ▼ ◆) and the side of its
  bar on one zero line. A fall is not called bad, nor a rise good.
- **The change view** (the map's third measure): the Aha, the ranking and the comparison charts read the change too —
  nationally, how many comparable provinces fell and the ones that lost the most students in the same units (at most
  three, never through a tie); in a province, its own change and the universities that moved the most. Beside it
  (0.1.19), where the scope holds an open-admission university and something else, the same change without them on
  one zero line — the students' Aha shows their share the same way, and they move the headline: Bangkok's fall is
  Ramkhamhaeng's, Nonthaburi's rise Sukhothai Thammathirat's. The students' ranking, types and levels stay in the
  students' views, where the map reads them.
- **Snapshot (2567/2 → 2568/2, 0.1.19)**: +2.9% (+47,298) nationally, +4.6% (+59,436) without the open-admission
  universities; 12 of 53 comparable provinces fell. Bangkok −0.3% (−1,999) is still the largest fall in people and is
  Ramkhamhaeng's (−17,478): without the open-admission universities Bangkok rose +3.7% (+15,479). The largest rises in
  people: Pathum Thani +10,070 (+7.5%), Nonthaburi +5,195 (+10.5%; −2.2% without Sukhothai Thammathirat, +5,340) and
  Nakhon Pathom +4,668 (+7.2%). By type: private universities +7.0%, autonomous public +4.9%, Rajamangala +4.2%,
  Rajabhat +3.3%, open admission −3.6%. Earlier: 0.1.18 +2.4% (+38,868), Bangkok −10,657, of which Suan Sunandha
  −9,201 and Assumption −3,803 were moves (above); 0.1.17 +2.2% (+35,125); 0.1.14–0.1.16 +2.2% (+34,549).

## 3. Province membership

The province the source names for the unit (`20_INSTITUTION_CONTEXTS`), mapped to the 77 production provinces of the area index. 68 provinces have at least one unit; 9 have none (บึงกาฬ · ชัยนาท · กำแพงเพชร · มุกดาหาร · แม่ฮ่องสอน · พังงา · สิงห์บุรี · สตูล · ตราด) and are measured zero. Nothing is re-assigned by a point or a name at runtime.

A site's เขต/อำเภอ (shown on its chip) is the district outline its point falls in, at build time (School @793da70 frames; a point outside every simplified outline takes the nearest outline within 3 km and is noted: 1 site, 22 m). The district is a label of the point, never a membership of students.

### 3a. Campuses by district and subdistrict

A province goes on to its districts and their subdistricts for campuses only: `at=BKK/D/1002`, `at=BKK/S/100201`. The codes, the names and the outlines of the subdistricts are those CityMETER · Administrative Area publishes (`../administrativearea/data/subdistricts/<CODE>.json`, format `citymeter-subdistricts/1`), read by relative URL one province at a time and never copied here. They are frames for navigation and counting, not an official boundary certificate.

- **What is counted.** One campus is one, at the point the page draws it. 448 of 574 campuses have a point and stand in a district and a subdistrict (78.0%); the other 126 stay with their province and are said as “ไม่ระบุเขต/อำเภอ”.
- **Students stay at the province.** The student file names a province for each reporting unit and nothing finer, so an area below a province shows no sum of students; a campus names its reporting unit's figure as that unit's (§4).
- **The sum.** The subdistricts of a district plus “ไม่ระบุแขวง/ตำบล” are its campuses, and the districts of a province plus “ไม่ระบุเขต/อำเภอ” are the campuses of the province (`tests/sublevel.test.js`).
- **Not known is not zero.** An area without a campus reads as none only when every campus above it has a place; otherwise it is hatched, because one of them may stand there.
- **Colours.** The page's count scale over the subdistricts of the open district (`js/campus-area.js`). No figure per square kilometre.

## 4. Site ↔ unit links

A site shows the students of at most one unit, and a unit is linked to at most one site (`tests/data.test.js`; a unit that lists more than one site in 38 stops the build). 286 sites are linked (1,688,066 students of their units):

| Link | Count | Rule |
|---|---|---|
| `pilot` | 11 | `34_DEMO_ENROLMENT` links the unit to the pilot campus (period 2568/2) |
| `name` | 97 | `38_CAMPUS_SPATIAL_STATUS`: the unit's raw name equals the name of the 2566 roster site the research team reviewed into this site, letter for letter |
| `name-ws` | 24 | the same, equal once whitespace is ignored |
| `qualified` | 1 | a campus-qualified unit name matched to an official campus extent |
| `confirmed` | 153 | since 0.1.42: 38 `identity_link_method` `research_confirmed…` — the research team read the university's own page (or a government page) that places the unit's faculties or programmes at the site; the page (`source_url`) is published with the link (“หน้าที่ยืนยัน”) and the build stops without one |

The source details of a site say which rule made its link (`js/model.js#LINKS`). A link by name alone (`name`, `name-ws`, `qualified`) that puts the unit in another province than the site's point is not shown (`meta.checks.siteUnitLinksDropped`, none in 0.1.47): the names agree but the places do not, so the research team confirms it first. A confirmed or pilot link across provinces stays and is listed in `meta.checks.siteUnitProvinceConflicts`: one in 0.1.42, the National Sports University's Bangkok campus, whose official address is in Thanyaburi, Pathum Thani, while the student file reports the unit under Bangkok — the students stay in the unit's province. A unit whose faculties study on several campuses is not linked to any of them (38 `research_multi_campus_unit_not_linked`): since 0.1.42 Mahidol's Bangkok unit (16,284 students; faculties at Phaya Thai, Bangkok Noi and Salaya), which the name rule had linked to Salaya; Salaya names the Nakhon Pathom unit (12,853 students, all its faculties there). Its faculties carry the places (§6). Southeast Bangkok University is one of them again since 0.1.47: its contact page names two campuses, Bang Na and Bang Phli; campus wave 1 had recorded that, wave 4 linked the unit to Bang Na alone, and 0.1.45 and 0.1.46 showed its 1,909 students there.

The build lists the next round's candidates and never applies them (`meta.checks.unitSiteCandidates`: 118 units, 205,331 students in 0.1.42; none in 0.1.43 — campus wave 1 confirmed 114, found 2 teaching at several sites and could not confirm 2; a unit the research team marks as teaching at several sites, `research_multi_campus_unit_not_linked`, is never a candidate: `meta.checks.unitsMultiCampus`, 14 in 0.1.47): a unit with no site whose university has exactly one site in the unit's province, that site naming no unit. How a round runs: `docs/CAMPUS_ROUNDS.md`.

## 5. Points, extents and faculty geometry

- **Point** of a site (`29_DEMO_SITES.coordinate_status`), shown in the source details: a reference point the university or its operator publishes · a 2566 roster point the research team checked against the OpenStreetMap extent · a point inside the extent · a building that carries the university's name · a point a university page links to · since 0.1.42 a named OpenStreetMap point (`osm_named…`) of a site OSM draws no area for. 21 sites have no point (they count everywhere except as a pin). Since 0.1.16 every site has a province: from its point, else its unit, else its roster records, else the province its official label names — 12 sites (`meta.checks.sitesProvinceFromLabel` in `data/build-report.json`; the research team filled the label of 16 sites without a point on 2026-12-03).
- **Official label** (`29_DEMO_SITES.official_area_label`) is “<place> | <area>”, the research team's reading of the university's page: the place (ตำบล … อำเภอ … จังหวัด …) is read for the province only — the address carries it on screen — and the area the university publishes is shown as written: a single figure as a chip (“เนื้อที่ 848 ไร่”), a longer note under the sources (“เนื้อที่ที่เผยแพร่”). No label names another province than its site's point or unit (`meta.checks.siteLabelProvinceConflicts`, empty). The national pass (0.1.14) put the place before the area; until 0.1.16 the whole label stood under “เนื้อที่ที่เผยแพร่”, so 399 places read as an area and the three single figures of 0.1.13 (Kasetsart Bangkhen 848 ไร่, the Suphan Buri learning area 761 ไร่, Mahasarakham's in-town area 368 ไร่) lost their chip. 30 sites publish an area: 13 as a chip, 17 as a note (14 before the campus round of 2026-12-30).
- **What a site is** (`29_DEMO_SITES.site_kind`, since 0.1.42 a chip in the site panel, `js/model.js#SITE_KIND`): ที่ตั้งหลัก · วิทยาเขตหรือศูนย์ · พื้นที่การศึกษา · ศูนย์การศึกษา · สถานีวิจัย · พื้นที่ฝึกภาคสนาม · สถานที่ศึกษาทางการแพทย์, and the older research words that name a faculty site or an office; an explanatory research value (such as `physical_site_as_officially_published_not_assumed_legal_campus`) shows no chip.
- **Extents and faculty geometry** (`30_DEMO_GEOMETRY`, 502 features): `extent` 252, faculty `building` 138, `shared` building 13, faculty `area` 24, faculty `point` 75. Since 0.1.42 a faculty without a building of its own may carry the OpenStreetMap area named for it (`osm_named_faculty_area_approximate`: Mahidol's Phaya Thai faculties and Siriraj), approximate and never legal. Each feature carries an interior point (`pt`) computed at build time for the building join. Geometry stays on its own site (`tests/data.test.js`).
- **Roster points** (83 since the national pass; 162 before): records of the 2566 roster with a candidate point inside Thailand that no reviewed site represents. 9 records whose point lies in another province than the record's own are not drawn (`meta.checks.rosterPointsNotDrawn`).

## 6. Faculties, programmes, fees, quality

- Faculty memberships (1,745 in 0.1.47; 605 before the campus waves, 229 before the national pass) from `31_DEMO_UNIT_SITES`, with the faculty's kind as the source labels it, its geometry when the research team found one, and the students its academic unit reports in the latest period (`02_ACADEMIC_UNITS.reported_student_sum`), shown on the campus as “N คนตามหน่วยรายงาน” and never on a building. Each membership carries `uf`, its index in its site's linked unit's faculty list (−1 when its academic unit is not one of that unit's; 317, mostly sites without a linked unit; `meta.checks.siteFacultiesOutsideLinkedUnit`).
- **One faculty, one entry** (0.1.47). The tab has one row per academic unit (02) and site, and one faculty can have two: the student file writes it in two ways (“… ประติมากรรม และภาพพิมพ์” and “… ประติมากรรมและภาพพิมพ์”) or in two reporting units, or an older row names no academic unit. Rows of a site are one faculty when their names agree, spaces aside, or when the research team read on the university's own page that a faculty was renamed or merged and points the row to the one with the current name (31 `unit_link_status` `same_faculty_as:<faculty_site_id>`; the build stops on a pointer to a missing row, another site or another university). The entry has the current name, the students of its academic units added up, and the areas and buildings of all its rows. `reported` keeps what 02 wrote — name, students, reporting unit — whenever that is not one row under the shown name, and the page prints it beside the figure; `ufs` holds the indexes when the linked unit lists the faculty more than once. 23 entries join two or three rows (`data/build-report.json` `checks.facultyRowsJoined`), 5 of them by the research team's reading; until 0.1.46 the page listed those 23 faculties, in 18 campuses, twice.
- **The linked unit's other faculties** (0.1.2; owner 2026-11-12 07:31, why only one Chulalongkorn faculty appears): a campus panel names, folded under “คณะอื่นตามหน่วยรายงาน · ยังไม่มีตำแหน่งบนแผนที่”, the academic units of its linked unit (`02_ACADEMIC_UNITS`, latest period) that none of its located faculties is, with the student file's figure — never on the map, never “in this area”. A located faculty without an academic unit in the research data (uf −1) keeps only a row of exactly its name out of that list, so no faculty is shown both placed and unplaced; no figure moves. Placeholder rows of the file (`none`) and campus labels (`campus`) are not faculties and are left out (`js/profile-model.js#unlocatedOf`, `tests/views.test.js`).
- Programmes (503) in the universities' fee announcements (`32_DEMO_OFFERINGS`) and their fee lines (627, `33_DEMO_FEE_LINKS`), for the 14 pilot areas of Kasetsart, Chulalongkorn, Khon Kaen and Prince of Songkla universities. Each line keeps its amount, currency (THB 624, CNY 3), period, track, component, student category, cohort, academic year, estimate label and public source; the page reads the codes in words (`js/model.js#FEE_WORDS`, `cohortWords`) and never sums, averages or compares lines. A line the source marks as a component already included in a total says so (“รวมอยู่ในยอดรวมแล้ว”).
- Quality observations (228, `08_QUALITY`): framework, programme or faculty, status, dates, authority, source link — verbatim.
- Fee coverage of a university (`26_FEE_COVERAGE`): how many fee lines the research team holds and from how many sources.

## 6b. Published tuition per semester (0.1.11, `42_TUITION_TIERS`)

A second, separate reading of fees, at its own grain, from the tab the research team built for it (“ระดับราคาค่าเทอม ·
บาทต่อภาคการศึกษา”, academic years 2569–2570). It does not replace §6's fee lines and never mixes with them.

- **Grain**: bachelor's degree, the programme type the notice calls “ภาคปกติ”, charged to a Thai student, one amount per
  line of one notice for one faculty in one year. The build reads the tab itself from the export (its SHA-256 in
  `meta.tabSha256`; since 0.1.14). In 0.1.16: 1,234 amounts of 2,865 rows; 53 of the tab's 54 institutions are in the
  institution file, 37 of them state a per-semester bachelor's regular amount, across 276 faculties as the notices name
  them (256 before the research team named the faculty of 346 rows on 2026-12-03 from each institution's own programme
  register or 2569 admission notice — Phayao 298, Nakhon Ratchasima Rajabhat 46, Thaksin 2 — so Phayao's 65 amounts now
  read by 18 faculties).
- **Three readings that keep the grain** (0.1.14, `scripts/build-tuition.py`), each counted in `meta.counts`:
  - *the study mode wins over the type*: a row the notice prints under ภาคพิเศษ, ภาคสมทบ or weekend classes
    (`รูปแบบเรียน/ขอบเขต`) is not regular, whatever its type column says. One notice (RMUTI) puts the programme's language
    in the type column (“ภาษาไทย”); before 0.1.14 its special-programme fees were read as regular (median 33,000 → 9,300).
    A language is not a track: “ภาษาไทย” alone no longer makes a row regular. One label, “ภาคปกติ / ภาคสมทบ”, is a
    single amount the notice prints for both tracks and reads as regular.
  - *a foreign student's fee is left out* (`foreignRowsLeftOut`, 43): the payer comes from `07_FEES.student_fee_category`
    of the same `fee_observation_id` (นักศึกษาต่างชาติ; the research team filled the category of 2,912 rows on
    2026-12-03), and a row whose place in the notice says นักศึกษาต่างชาติ, “/ foreign /” or foreign_student is left out
    as well. The two readings are counted apart (`foreignByCategory` 43, `foreignByTextOnly` 0 in 0.1.16: they agree on
    every row). At Burapha these rows were half the “regular” rows and about twice the Thai fee for the same programme
    (median 37,000 → 22,500 in 0.1.14); at Khon Kaen three rows.
  - *a part of the fee is not read as the whole* (`partRowsLeftOut`, 102): Chiang Mai publishes base tuition
    (`base_tuition_regular_semester`) beside tuition and fees (`tuition_and_fees`); only the whole amount is read wherever
    the institution publishes one. The research team read both notices on 2026-12-03: the base tuition is the 2569
    regular rate, the whole amounts are the first semester of the 2570 intake — not a double count, but a part is not
    what a student pays, so it never stands beside wholes. Pibulsongkram's “ค่าบำรุงการศึกษา” is its whole per-semester
    fee by credit band (one-time fees such as the 1,500-baht new-student registration aside).
- **Figures**: positional only — smallest, lower quartile, median, upper quartile, largest, each one an amount a notice
  states. Nothing is summed, nothing is averaged, and no figure crosses an institution: the notices price a programme at
  a faculty in a year, and that is the boundary each number keeps. A campus panel shows its **university's** figure,
  named as the university's, because a notice prices a faculty, not a campus.
- **Comparison** (what changes from the §6 rule, and only for this reading): a median may be read against other
  institutions' medians, and the universe is named every time it is — “สูงกว่า N จาก M แห่งที่เก็บค่าเทอมได้”, with M the
  institutions that have a figure, never the 170 in the file. The §6 fee lines are still never summed, averaged or
  compared.
- **Axis**: the research team's own four published price bands (under 15,000 · 15,000–30,000 · 30,000–60,000 · 60,000 and
  over) as four equal segments, starting at 0 and ending at the largest amount read. The thresholds are the unit of
  meaning here, and most Thai bachelor's fees sit in one narrow band that a plain linear axis would squeeze to a tenth of
  the width. Every boundary is labelled on screen.
- **Amounts far from the rest**: an amount at or above 150,000 บาท is read against the institution's own notice before
  it is published, because at that distance from the rest (a 99th percentile of 60,600 and a median near 20,000) a
  per-semester, regular-track label is worth checking. Five were found. Four at Srinakharinwirot: the research team
  opened the notice on 2026-12-02 and confirmed every one — the medical joint programme at 150,000 for year 1 and
  200,000 for years 4–6, the bilingual dentistry programme at 500,000, and the pharmacy joint programme at 150,000, all
  per semester and all printed under the notice's own ภาคปกติ heading. One at Northern College: its pharmacy programme at
  150,000, which the research team read against the college's fee table on 2026-12-03 — per semester, 2570, under the
  heading ชำระต่อภาคการศึกษา (ภาคปกติ / ภาคสมทบ); held in 0.1.14 and 0.1.15, published since 0.1.16. They are published
  like any other amount, listed by id in `scripts/build-tuition.py#CONFIRMED` (a confirmed row that disappears from the
  tab stops the build). `uc` counts the ones a notice has not settled; the panel names those and the figures leave them
  out, never clamped onto the end of the ramp (LDS `price`: “explicit; never silently clamp”). In 0.1.16 `uc` is 0.
- **Why the axis survives that**: the band axis is what makes a 500,000 reading safe to publish beside a 15,000 one.
  The first three segments are fixed by the published thresholds, so every amount under 60,000 — which is 99% of them —
  keeps exactly the same position and the same colour whether the largest amount read is 120,000 or 500,000. Only the
  last segment stretches (`tests/tuition.test.js`).
- **Colour**: LDS 0.9.7 `price` (ราคา), the sample of the amount's own position on that axis, so the same baht is the same
  colour in every panel. Colour never carries alone: the bar's position, the figure beside it and the row's accessible
  name say the same thing. A higher fee is magnitude — never quality, income or spending power (the family's own note,
  and `li.spending_readiness` of the Location Intelligence Profile, which requires stated budget *and* purchase
  intention, is a different measure this product does not publish).
- **Not published**: the institutions' own notices, their addresses and the research sheet; the per-faculty join key.

## 6c. Seats in TCAS 2569 round 3 (`47_TCAS69_ROUND3`, `scripts/build-admission.py`, `js/admission.js`)

The owner's decisions of 2026-12-03: a new tab for TCAS 2569 round 3 from the CUPT table; seats shown in the
university's and the province's panels, not on the map; a `seat_pool_id` column so that seats shared by several rows
are counted once.

- **Source**: the CUPT table of TCAS69 round 3, the revision of 2026-06-10 (`https://assets.mytcas.com/69/TCAS69-R3-MinMax-10June26.xlsx`),
  transcribed by the research team on 2026-12-03, one row per institution · campus · programme code · project code, with
  the seats the table states for the row (sub-majors added once per joint-admission code inside a project, the tab's
  own header note).
- **Pools**: rows of one programme split by score criteria, or tied by one joint-admission code across projects, print
  the same pool's seats on every row — Chulalongkorn's arts programme prints 209 on seven rows of joint code 2231: 209
  seats, not 1,463. The research team marks every row with the pool it draws on (`seat_pool_id`); the build counts each
  pool once, stops when a pool's rows state different seats or a pool crosses institutions, and leaves out of every
  figure a row the team could not place (an empty `seat_pool_id`), counting it apart. A pool's seats belong to its
  faculty when its rows name one faculty, else to “หลายคณะร่วมกัน”.
- **Province**: the table names a campus, not a reporting unit, so nothing is placed by a campus name. The research team
  gives each row the reporting unit of the student file that reports that campus (`institution_context_id`, the
  owner's decision of 2026-12-04; 4,521 of 4,821 rows); a pool is placed in the province of its rows' units when they
  lie in one, and a pool with a row without a unit, or with units in several provinces, stays with its university
  (`pv`, `up` in `data/admission.json`). A unit that is not the row's university's stops the build.
- **Figures**: a university's seats, the programmes (campus · programme code) it offers in the round, its seats by the
  province of its reporting units and one bar per faculty the table names; a province's seats placed in it (0.1.19: the
  total first, then its universities); the country, one line. 0.1.18: 155,381 seats in 4,307 pools at 76 institutions of the file (adding
  every row, the consortium's and an institution outside the file included, would give 174,618), 151,772 placed in a
  province and 3,609 not (182 pools: Ubon Ratchathani, Rajamangala Isan and Songkhla Rajabhat have no reporting unit
  in the 2568/2 file; one Kasem Bundit row has none; one Mae Jo pool of 150 seats draws on units in two provinces);
  Kasetsart 11,943 (Bangkok 5,251 · Chon Buri 2,672 · Nakhon Pathom 2,590 · Sakon Nakhon 1,430); Bangkok 52,116 placed
  seats, then Pathum Thani 13,668 and Chiang Mai 8,700.
- **What a figure is not**: the year's admissions (rounds 1, 2 and 4 are not in the tab), the students who will enrol,
  a capacity, a demand, or a share of the students in the file — seats are never divided by students. A consortium's
  joint admission with no single institution (the medical schools' กสพท.) and an institution outside the file are
  counted in `meta.counts` only.

## 6a. The Chula pilot in the research master (2026-11-12)

The owner approved it at 07:56 (pilot the approach at Chulalongkorn University) after asking whether the faculties' own web pages could place them. Written into the research master itself, in place (tabs 10, 30, 31, 39; header map and row ids checked first, every block read back, then confirmed cell by cell in the next export: only the intended cells differ) — the demo reads it from that export, as always; nothing is patched in `data/`.

- **Evidence**: the university's own campus map, Chula Maps (`https://www.chula.ac.th/about/contact/maps/`, read in the owner's browser 2026-11-12, 461,615 bytes, SHA-256 `77d75f85…63f1`; `10_SOURCES` `SOURCE-0a07f494-8250-5ad4-b850-22ecf798e076`): its layer “คณะ/ วิทยาลัย/ สถาบัน” places 20 faculties and colleges with a coordinate of their own (`markersData`, `department_post`). Its base map is OpenFreeMap; nothing here comes from Google (the faculties' contact pages embed Google Maps, whose coordinates are not taken).
- **Rule** (the research team's own next action for these rows: “ตรวจ directory และ contact คณะปัจจุบัน จับคู่ campus/อาคาร/ชั้นกับแผนผังอ้างพิกัด”): a held national candidate — an OSM feature with the faculty's exact name (`30_DEMO_GEOMETRY`, `faculty_location_candidate_unconfirmed`) — is confirmed when the official map's marker for the same faculty stands within 100 m of it or inside it; the nearest is selected, the others stay held. A faculty with no candidate takes the official marker itself as a reference point (as the research master already does for KKU Medicine).
- **Result**: 13 faculties confirmed on OSM (12 points 10–73 m from the marker; Architecture's marker inside OSM way 200671039, a 1,055 m² building) and 6 placed by the official marker (Medicine, Psychology, Nursing, Sports Science, Allied Health Sciences, the Petroleum and Petrochemical College) — 19 new rows in `30_DEMO_GEOMETRY` (`CHULA-OSM-…`, `CHULA-MAPS-…`) and `31_DEMO_UNIT_SITES` (`CHULA-FACULTY-SITE-…`), 19 rows of `39_FACULTY_SPATIAL_STATUS` updated. Chulalongkorn (Pathumwan) shows 20 located faculties instead of 1; the 6 the official map does not place (บัณฑิตวิทยาลัย, วิทยาลัยประชากรศาสตร์, วิทยาลัยวิทยาศาสตร์สาธารณสุข, สถาบันนวัตกรรมบูรณาการ, ศศินทร์, สำนักวิชาทรัพยากรการเกษตร) are named without a location.
- **Limits**: reference points, not territories, entrances or floors; the reuse licence of the university's map data is not established (`source_license` `not_specified`); a faculty may use several buildings.

## 7. Context from the same registry (straight lines, build time)

- Rail: every station of CityMETER · Transit with a reference point; a site's nearest operating station within 2 km and its nearest station under construction (straight line between reference points; `tests/data.test.js` recomputes each distance). The station panel lists the sites within 1 km.
- Retail: the CityMETER Shopping Center venues the research team linked to a site (`RETAIL_VENUE_LINKS`), opened in that demo by venue id.

## 8. What the page computes

- Province totals of the measure under the filters (type, province, search); the national or provincial Aha (`js/area-insight.js`): at most three provinces (or universities in a province) with the most of the measure, never cutting through a tie and never every item that holds the measure; the share with numerator and denominator; the same share without the `open` type as a second bar; the provinces with no unit.
- Ranks, type and level bars, the province chart (in the map's colour), the university ranking — all from the same units.
- The enrolment change (§2a) of the scope, its types, its provinces or universities, a university's units, a unit's
  faculties, a campus's unit — sums of matched faculties only, then one percentage per row.
- Sites near a site (≤ 3 km), other campuses of the university, sites round a station (≤ 1 km), the faculty buildings of a campus (the drawn buildings holding a faculty geometry's interior point), the drawn buildings in a campus extent (§10b) and the faculty labels (§10b).

## 9. Colour and categorical rules

- Students: `li.supply` of the Location Intelligence Profile for LDS 0.9.7; reporting units: the base `count` family. All 41 LUT samples by rank among the measured nonzero provinces; identical HEX on both themes; zero is an outline (EVID-05 `measured_zero`), never a level.
- Enrolment change: the base `delta` family (§2a), positioned by value on ±10% with zero change at sample 20; small base and no data are states (the no-data fill, an outline for a small base), never a sample of the ramp.
- Published tuition: the base `price` family on the research team's own bands (§6b).
- Types: LDS series by stable id with the series shape cue (`js/cues.js`); no star.
- `npm run check:lds -- --lds <base> --li <profile>` compares every shipped value with both source files.

## 10. Map: symbols, names, terrain, buildings

One pin per site with a point, coloured by type; extents dashed; faculty buildings outlined in the open campus; roster points quiet grey, never clickable; stations quiet rings. Campus names in the middle of the view (≤ 9, phone ≤ 5). Terrain from SRTM 30 m and OSM.

**Where buildings are drawn in detail** (0.1.2; owner 2026-11-12 07:31: unlike Hotel, University shows no 3D buildings beyond campus boundaries; `js/regions.js`): a campus is drawn with its surroundings — its extent and a square reaching 800 m past it, at least 1,000 m from its centre (a campus with only a point: 1,000 m); a faculty building adds a square round itself; a station a square 1.2 km round it. Wherever the reader moves the camera away from the subject, from zoom 12 in, a square 3 km round the camera joins (its centre snapped to 1.5 km, re-read after a move), so the detail follows the reader as the Hotel's district focus does; below zoom 12 nothing is read. The massing keeps the z14 tiles nearest the camera (16 on a desktop; a phone shapes the buildings within 900 m of the camera from zoom 14).

## 10b. An open campus: buildings in its extent and faculty names (0.1.3)

Owner 2026-11-12 11:12: highlight every campus building and label mapped faculties across all universities if possible. Both apply to every campus that has what they need — an extent (164 of 190 sites) or a located faculty (24 sites, 178 faculties on 168 labels in this build).

- **Buildings in the extent** (`js/campus-buildings.js`): a drawn building (OpenStreetMap, or CityMETER Building V4 inside a CityMETER unit) is lit with the open campus when the interior point of one of its pieces lies inside the extent and outside its holes; all its pieces are lit. The faculty buildings are lit as well, even outside the extent. What it is: a building inside the approximate OpenStreetMap extent the research team selected. What it is not: a building the university owns or uses, a faculty building, a land boundary. Never counted on screen: how many are drawn depends on the device's map budget.
- **Faculty names** (`js/faculty-labels.js`): each located faculty of the open campus (`31_DEMO_UNIT_SITES` → `30_DEMO_GEOMETRY`) is named at its reference point, else at the interior point of its building or shared building, else of its mapped area; faculties at one place share a label. A place is evidence of where a faculty is, never its territory, an entrance or a floor. The label carries the name only; the students stay in the panel with their source.

## 10a. Buildings per area round the campuses

Owner 2026-11-12 07:31: provincial areas lacking OSM 3D coverage are missing supplementary CityMETER buildings. The Hotel build decided the building source only for อปท. holding a hotel (Bangkok: every เขต); an อปท. round a campus without a hotel drew OpenStreetMap however few buildings OSM maps there.

- **Selection** (`scripts/build-campus-units.py`): every อปท. of the production base info (`municipalityInfos`, Bangkok excluded) whose production outline meets a campus's surroundings square (the same 1,000 m / 800 m as the page) and that the Hotel build did not evaluate: 68 by box, 44 by outline, in 22 provinces.
- **Rule**: the Hotel build's, unchanged — CityMETER Building V4 where its count in the unit (production `building/info/lv1/{province}?version=V4`) is at least 1.15 × the OpenStreetMap count, else OSM; the OSM box count is an upper bound that decides when it is 0 or 1.15 × it is still ≤ the CityMETER count, else the polygon count (outer rings minus holes, ≤ 200 vertices). OSM counts: Overpass API `out count` of ways tagged `building=*`, OSM of 2026-11-12, run in the owner's browser (the build container cannot reach Overpass): 39 by the box upper bound, 3 with no OSM building in the box, 2 by polygon.
- **Result**: 43 units drawn from CityMETER Building V4, 1 from OSM (อบต.สำเภาล่ม, Ayutthaya: CityMETER 2,688, OSM 2,641). Outlines and counts with receipts (`<file>.meta.json`: URL, status, bytes, SHA-256, time) stay in the build directory; `data/building-units/index.json` `meta.campusUnits` records the selection, the rule, the Overpass bases and the SHA-256 of the plan and the counts. New tile units take slots after the last one, so every earlier building id is unchanged. Totals: 3,943 units on CityMETER Building V4, 48 on OSM. Every campus point of that build fell inside a unit; of the 421 sites since 2026-12-02, three fall outside (`sitesOutsideBuildingUnits`: NATIONAL-MHESI2566-R000202, NATIONAL-OFFICIAL-PBRU-PONG-SALOT, NATIONAL-OFFICIAL-SWU-BODHI-WATTHANA-NAKHON) and draw OpenStreetMap until the selection is run again for them; within a 1.5 km square round each campus, 155 of 188 campuses lie wholly in CityMETER units (124 before), 33 partly (62), none outside (2); the units still on OSM are towns OSM maps closely (Ayutthaya's old city among them).

## 11. Not published

`meta.excludedFields`: 04_SOURCE_CROSSWALK, 05_REVIEW_QUEUE, 06_DATA_DICTIONARY, 07_FEES beyond the pilot fee links of 33 (its payer category is read for §6b, never published), 09_HISTORY, 11_IDENTITIES, the programme tables 12–14, 15_RESEARCH_COVERAGE, staff tables 17/22, outcomes 18/25, 19_UNIT_PERIOD_STATS beyond the students of each academic unit in semester 2 of 2567 and 2568 (§2a), 21_SOURCE_UNION, CMU tables 23/24, 27_FEE_RESEARCH_LOG, 35_DEMO_REVIEW, 99_ADMISSION_PLAN; review notes, next actions, identity statuses, raw source locators; internal Sheet / Drive URLs; the roster's official institution codes (UNIV_ID); canonical ids and source record numbers as fields.

## 12. Research follow-ups (reported, not patched in `data/`)

- 1 linked site whose point lies in another province than its unit's, confirmed on a government page (§4; 2 before the
  campus round of 2026-12-30, 3 before the national pass).
- No unit–site candidates left after campus wave 1 (§4, `docs/CAMPUS_ROUNDS.md`); 3 units (642 students) are still without a site in 0.1.47 (48 after wave 1, 33 after waves 2 and 3); 14 teach at several sites and their faculties place them.
- 5 academic units may be a faculty the page already places under its current name; the university's own pages do not say so yet, so they stay as they are: Khon Kaen's วิทยาลัยการเมืองการปกครอง (วิทยาลัยกิจการและนโยบายสาธารณะ?) and วิทยาเขตหนองคาย (คณะสหวิทยาการ?), Prince of Songkla Surat Thani's คณะนวัตกรรมเกษตร and โครงการจัดตั้งคณะนวัตกรรมการเกษตรและประมง (คณะนวัตกรรมการเกษตร ประมง และอาหาร?), KMITL's สำนักวิจัยนาโนเทคโนโลยีพระจอมเกล้าลาดกระบัง (คณะเทคโนโลยีนวัตกรรมบูรณาการ?).
- 3 sites of the campus round have no point: a search of OpenStreetMap by name found neither an area nor a point for Chulalongkorn's Lai Nan
  station (Wiang Sa, Nan), its veterinary training centre (Mueang Nakhon Pathom) or its Si Chang marine station.
- `16_ENROLMENT` holds the 2569/1 student file too since the research team's pass of 2026-12-16 (22,718 rows): the
  demo's period stays 2568/2 and the build reads only its rows (`meta.checks.enrolmentPeriodsNotRead`); moving to
  2569/1 is a separate decision (a first semester is never set beside a second, §2a).
- `30_DEMO_GEOMETRY` `GEOM-NATIONAL-FACULTY-RELATION-3061712` (Chula pilot): `area_m2_derived` 3,823 m² against a
  geodesic area of 7,073 m² for its rings (`scripts/check-campus-rows.py`); the research team reads it again.
- 9 roster points in another province than their record's (§5).
- 126 sites without a point (`data/build-report.json`): the 21 of 0.1.42 and the sites the campus waves added from official pages (education centres, research stations, the main campuses of institutions that had none) for which a search of the OpenStreetMap extract by name found neither an area nor a point — they may be there under another name or without one; the points round of 2026-12-31 found 10 more in the OpenStreetMap extract by their own names. Every one has a province (§5).
- 8 sites outside the building units (§10a; since 0.1.42 Mahidol's Sop Prap research centre in Lampang, since 0.1.43 RMUTI's Nong Rawiang centre and Ubon Ratchathani Rajabhat's Ban Yang Noi learning centre, since 0.1.45 Buriram Community College and Kantana Institute at Khlong Yong).
- Tuition (§6b), after the research team's pass of 2026-12-03 (payer category of 2,912 rows, track of Kalasin's 6,
  RMUTI's 5 and Payap's 36 rows, faculty names of 346 rows, Northern College confirmed): Mae Fah Luang's 39 bachelor
  rows stay “ไม่ระบุในประกาศ” because its notice prints no track, so it has no figure; Nakhon Pathom Rajabhat's clause
  3(1) covers both tracks without assigning its two plans (ก/ข) — kept out; 243 rows still name no faculty.
- `99_ADMISSION_PLAN` is held by the research team (no period, duplicated rows); the only admission figure published is
  round 3's seats from tab 47 (§6c).
- Units reporting in one of the two semesters only (§2a): 94,716 and 116,664 students are not continued yet; 7 groups,
  7 partial moves and 3 absorbed units under review and 3 splits across reporting units wait. A check the research
  team runs against the build: the change of a university's compared units against the change of all its units in the
  file — 13 universities differed by more than 5 points in 0.1.18 and were reviewed for 0.1.19; a gap that remains
  is a new faculty (counted on one side only, as the method says) or a pair still under review.
- Round-3 seats (§6c): 32 rows without a pool (22 the table leaves incomplete, 8 of two joint codes whose seats
  disagree at Mahidol and Suranaree, 2 Silpakorn rows that draw on three pools at once) and 183 rows without a reporting
  unit (Rajamangala Isan, Songkhla Rajabhat and Ubon Ratchathani have no unit in the 2568/2 file; one Kasem Bundit row);
  one Mae Jo pool (political science, Phrae and Chumphon, 150 seats) stays with its university.
- `02_ACADEMIC_UNITS` and `29_DEMO_SITES` carry two tracking columns of the CV-SHEET-A job (`row_updated_at`,
  `row_change_id`, empty in the export of 2026-12-04); the build reads neither and publishes neither.
- 2 rows of `31_DEMO_UNIT_SITES` without a campus site in the source; not shown.
- Universities, units, sites and faculties have no English names in the master: they stay Thai on English pages.

## 13. Rebuild

```sh
# 1. The owner's .xlsx export of the research master (internal, never committed) → one CSV per tab
python3 -I scripts/xlsx-to-csv.py <export.xlsx> <tabs-dir>
# 1a. The gate of a campus round (docs/CAMPUS_ROUNDS.md): the round's rows against the rules; errors stop the round
python3 -I scripts/check-campus-rows.py --tabs <tabs-dir> --previous <tabs-dir of the round before> --uni <UNIREF-…> … --out findings.json
#     OpenStreetMap candidates for the research team, offline, from a Geofabrik extract
python3 -I scripts/osm-campus-candidates.py --pbf thailand-YYMMDD.osm.pbf --patterns patterns.json --out cand.json
# 1b. data/tuition.json — tab 42_TUITION_TIERS of the same export (needs data/universities.json; run after step 2
#     when the institutions change)
python3 -I scripts/build-tuition.py --tabs <tabs-dir> --checked <YYYY-MM-DD>
# 2. The dataset (stops when a tab does not match the export manifest or a reconciliation fails)
python3 -I scripts/build-data.py --tabs <tabs-dir> --xlsx <export.xlsx> \
  --logos <folder of the library's files (every collected row's file)> --logo-zip <university-web-logos-2026-11-09.zip> \
  --index data/area-index.json --frames <montri-th/school@793da70>/data/frames --units data/building-units \
  --transit <montri-th/transit checkout> --shopping <montri-th/shoppingcenter checkout> \
  --read-on <YYYY-MM-DD> --sheet-modified <the sheet's modifiedTime> --out data --assets assets
# 2b. Only new marks: the collected rows of LOGO_LIBRARY and their files (the rest of the data stays as it is)
python3 -I scripts/logos.py --library <LOGO_LIBRARY.csv> --files <folder of the library's files> [--check]
# 3. data/admission.json — tab 47_TCAS69_ROUND3 of the same export (needs the data/universities.json of step 2: the
#    reporting units place the pools; stops on a pool that states two figures, crosses institutions or names a unit of
#    another university)
python3 -I scripts/build-admission.py --tabs <tabs-dir> --checked <YYYY-MM-DD>
```

Rebuilt on 2026-11-12 from the same inputs, the three data files equalled the earlier build of that day apart from the sheet's address, which the build no longer writes, and the 15 logos were byte-identical; the shipped files are that rebuild. `scripts/xlsx-to-csv.py` reproduced the SHA-256 of all 43 tabs.

Release 0.1.47 was built from the export of 2026-12-31 after the fix round (31 cells: the reporting unit of Southeast Bangkok University, six `same_faculty_as` pointers and the spelling of one name): against 0.1.46 the data differ only in that unit's link, in the faculty lists of 29 campuses (23 entries fewer in 18 of them; `reported` beside a figure in 24 entries), and in `meta`; `data/tuition.json` and `data/admission.json` are byte-identical.

Release 0.1.45 was built from the export of 2026-12-31 after campus wave 4 (every other university: the autonomous and public universities, the Rajabhat universities with one site, the private universities and the other institutions) and the points round: against 0.1.44 the data differ only in those universities' sites (108 new, among them the first site of the institutions that had none, and Mahidol's Golden Jubilee Medical Center from the OpenStreetMap list), official names, kinds, addresses and published areas (212 sites carry one; every site that is not R0 now has one of the seven kinds), 33 OpenStreetMap extents, 27 `confirmed` links, 3 more units marked as teaching at several sites, 634 faculty memberships, 10 points found in the OpenStreetMap extract by the sites' own names, the province and geometry indexes that shift (Chai Nat and Sing Buri now have a site), and `meta`; `data/tuition.json` and `data/admission.json` are byte-identical.

Release 0.1.44 was built from the export of 2026-12-31 after campus waves 2 and 3 (14 universities with the most students in units without a site; the multi-campus networks: Mahachulalongkornrajavidyalaya, Mahamakut, Ramkhamhaeng, Sukhothai Thammathirat, the National Sports University, the nine Rajamangala universities and the Rajabhat universities with more than one site): against 0.1.43 the data differ only in those 42 universities' sites (27 new, official names, kinds, addresses and published areas), 16 OpenStreetMap extents, 8 `confirmed` links, 7 units marked as teaching at several sites, 505 faculty memberships, the geometry indexes that shift, and `meta`; `data/tuition.json` and `data/admission.json` are byte-identical.

Release 0.1.43 was built from the export of 2026-12-31 (after campus wave 1, `docs/CAMPUS_ROUNDS.md`): against 0.1.42 the data differ only in 114 new `confirmed` links (each with its page), 32 OpenStreetMap extents the research team matched to a site (26 sites that had none, and 6 of the 7 new sites; the seventh has a named OpenStreetMap point), the geometry indexes that shift with them, `meta`, and `meta.checks` (`unitsMultiCampus`; `unitSiteCandidates` now empty); `data/tuition.json` and `data/admission.json` are byte-identical.

Release 0.1.42 was built from the export of 2026-12-30 (after the campus round of Chulalongkorn, Thammasat and Mahidol): against 0.1.41 the data differ only in the sites, geometry, faculty memberships and links of those three universities and the National Sports University's Bangkok campus (now `confirmed`), the geometry indexes that shift with the 14 new features, `meta`, and six logos of the first package that now ship as the smaller copies `scripts/logos.py` makes (their originals are unchanged); `data/tuition.json` and `data/admission.json` are byte-identical. Every collected logo's original must be in `--logos`: the two packages in the research team's logo folder, and for the three marks added after them the shipped file, which is the original (same SHA-256).

Release 0.1.2 was built from the export taken after the Chula pilot (§6a): against 0.1.1 the data differ only in `meta.tabs`, `meta.exportSha256`, Chulalongkorn's faculty count (1 → 20), the 19 new geometries and memberships, each membership's `uf`, and `meta.checks`; the logos are byte-identical.

Building units round the campuses (§10a), when the campuses or the rule change:

```sh
python3 -I scripts/fetch-base.py --out $BUILD/api        # from montri-th/hotel: production base info with receipts
python3 -I scripts/build-campus-units.py fetch --api $BUILD/api --data data --units data/building-units --out $BUILD/campus-units
# Overpass counts of $BUILD/campus-units/overpass-plan.json in a browser → osm-counts.json (rows: id, osm, osmUpper, osmMethod, osmBaseDay)
python3 -I scripts/build-campus-units.py apply --plan $BUILD/campus-units/plan.json --counts osm-counts.json --units data/building-units
```

## Names, links, buildings and people round a point (release 0.1.46)

- **A name typed.** The list under the search box is made in the browser from the data of this page (`js/find.js`) and from the names of provinces, districts and subdistricts of CityMETER · Administrative Area (`data/market/names.json`). A name written another way, on the other keyboard layout or with a word one or two keys off is still found; a guess stands apart under its own heading. A press opens the view the name means, and nothing in the data changes.
- **The building of a pin.** While nothing is open, a close view colours the building each point stands in, else the nearest one within 25 m. Footprints are OpenStreetMap, or CityMETER Building V4 where the unit rules say so. It does not confirm that the place occupies that building. CityMETER’s buildings are waited for 2.5 seconds at most; until they come, or when the service does not answer, OpenStreetMap’s are drawn in their place.
- **People round a point.** About how many people live within a distance of a point comes from CityMETER · Resident: the registered people of November 2026, shared over the buildings that should be homes, in squares of about 180 m. It is an estimate, rounded to two figures. It says nothing about who passes by, who buys, or tenants and workers registered elsewhere.
- **Kept places.** A place kept with «เก็บ» stays in the reader's own browser; which place it is, is never sent.

## Counting the use of the page (release 0.1.48)

When the page is left, one line of numbers goes to citymeter.pages.dev itself: which page, its language, a small or a wide screen, opened from another page of the site, by a link or by itself, first time, again or often, the seconds it was on screen, and how many times something was opened, found by typing, shared, kept, compared or followed (`js/shell/tally.js` holds the whole list). There is no name of a place in it, no words typed, no address, no code for a reader or a device, and no cookie; nothing ties one line to another. The lines are kept for up to three months, and totals after that. A line under the answer says so and turns it off for that browser; a browser that asks not to be tracked is not counted, and neither is a copy of the page on another site.

## How the published page receives the register (release 0.1.50)

- **The whole country first.** Every record with what a view of the country needs: its name, its area, its figures, and its point rounded to two decimals of a degree (about 1 km). Counts, lists, searches and shared links read this file alone.
- **The rest by province.** The exact point and what only the record's own panel says (the address and official links of a campus) come when a reader opens a record, a province or a district, or moves the map close enough for a kilometre to be seen (zoom 9). A record opens on its exact point; subdistricts are counted on exact points.
- **Nothing is dropped.** The file in this repository is whole. Where the site is put together it is divided and proved to make the same register again; a part of another release is never mixed in.
