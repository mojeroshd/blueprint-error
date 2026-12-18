# E22 pool sourcing list (prep, 2026-12-17)

Status: PARTIAL. No image downloaded, no licence bound yet. This is the
sourcing list for station 5 `images_licences`: every licence must bind
from the ORIGINAL source page (pool.json fields per E21 format:
file, verdict/audit_verdict, identity_as_read, narration_line, credit,
content_class, license, license_provenance, source_page_url, faces,
subject, depicted_period, line_year, source_year, source_date_text).
Arkivism (arkivism.com) is searched FIRST as discovery front-end for
each subject below and `arkivism_searched: Y/N` recorded in the pool
record; its public-domain label is a pre-filter, never proof, and
Arkivism provenance refuses at the seal (PRODUCTION-LINE station 5).
Not yet searched: arkivism_searched = N, reason: prep stage, sourcing
run is next. Period rule: depicted_period within 10 years of line_year
or present_day_line on a present-day line only.

REPEAT RULE: no repeated image within the video. 54 asset-backed
shots over 29 subjects means every reuse below needs a DISTINCT image
(different photo/crop of the named subject), e.g. 6 distinct Fort Knox
vault-interior frames, 6 Capitol angles, 6 Treasury angles, 4 statute
pages/crops. This is the largest sourcing gap.

## Routes verified by web search/fetch 2026-12-17 (exact URLs)

| asset_id (shots) | named subject | original-source route | licence expectation (verify on page) |
|---|---|---|---|
| treasury-gold-status-report-2026-11 (S3,S6,S7) | Treasury status report table 2026-11-30 | https://fiscaldata.treasury.gov/datasets/status-report-government-gold-reserve/u-s-treasury-owned-gold/ | US gov data; render own table page from dataset, bind dataset URL |
| usc-31-5117-statute (S4,S19,S20,S66) | 31 U.S.C. §5117 text | https://www.federalreserve.gov/frrs/statutes/transferring-gold-and-gold-certificates.htm and https://uscode.house.gov/us/usc/t31/s5117/ | US gov text, public domain; typeset own DocPage from statute text |
| gold-reserve-act-1934-statute (S50) | Gold Reserve Act, Statutes at Large p.337 | https://govtrackus.s3.amazonaws.com/legislink/pdf/stat/48/STATUTE-48-Pg337a.pdf#page=5 (prefer govinfo STATUTE-48 original at fetch) | US gov, public domain |
| proclamation-2072-1934 (S51) | Proclamation 2072, 1934-01-31 | https://www.govinfo.gov/content/pkg/STATUTE-48/pdf/STATUTE-48-Pg1730.pdf | US gov, public domain |
| executive-order-6102-poster (S48) | EO 6102 poster/order 1933 | https://en.Wikisource.org/wiki/Page:Executive_Order_No._6102.djvu/1 (discovery; bind NARA/LOC original scan) | US gov, public domain |
| frbny-gold-vault (S12,S62) | FRB NY gold compartment | https://commons.wikimedia.org/wiki/File:Goldvault_nyc.jpg (source: Federal Reserve Bank of New York; 344×500 only — LOW RES, gap) | public domain per Commons page, verify; need higher-res original from FRBNY |
| fort-knox-exterior (S2,S8,S56) | US Bullion Depository exterior | Commons category https://commons.wikimedia.org/wiki/Category:Postcards_of_Fort_Knox (postcards incl. Gold Vault (78762), U.S. Gold Depository (69807)/(69810)); modern exterior via Commons CC BY-SA file page | postcards public domain; modern CC BY-SA — bind per file |
| fort-knox-gold-delivery-1941 (S16) | 1941 gold delivery mail cars→Army trucks | Commons FortKnoxGold series via https://en.wikipedia.org/wiki/United_States_Bullion_Depository (bind Commons file page, US Post Office Dept photo) | public domain |
| mnuchin-fort-knox-2017 (S60) | Mnuchin inside vault 2017-08-21 | https://home.treasury.gov/news/recent-highlights/secretary-mnuchin-meets-with-senate-majority-leader-mcconnell-visits-fort ; vault photo Jill Westeyn, US Treasury, FOIA release via Commons | public domain (US gov/FOIA), verify file page |
| denver-mint (S11) | Denver Mint building | https://en.wikivoyage.org/wiki/File:Denver_mint.jpg (Larry D. Moore, CC BY 4.0, 880×574 — low res) or Commons Unitedstatesmint1.JPG via https://en.wikipedia.org/wiki/Denver_Mint | CC BY 4.0 / per file; prefer LOC HABS or Mint original |
| west-point-mint (S10) | West Point Mint building 2008 | West_Point_Mint.jpg via https://en.wikipedia.org/wiki/West_Point_Mint (bind Commons file page); also West Point silver 1938 (Nellie Tayloe Ross) same page | per file page, verify |
| frbny-vault-door (S25), frbny-building-today (S29) | FRBNY vault door / 33 Liberty St | New_York_Federal_Reserve_Bank_Vault.jpg + building photo via https://en.wikipedia.org/wiki/Federal_Reserve_Bank_of_New_York_Building | per file (building CC BY-SA reported); verify |

## Routes to fetch next (not yet verified — do not invent licence)

Discovery order per subject: Arkivism → LOC/NARA/Smithsonian/Commons/
agency original. Licence binds only from the original page found.

- fort-knox-vault-interior ×6 distinct: Mint/Treasury FOIA 2017 set,
  1974 visit frames, Commons. GAP: interior frames are scarce;
  6 distinct lawful frames unproven.
- fort-knox-visit-1974 (S59): Mary Brooks / Congress-press 1974
  interior. GAP: known photos may be press-copyrighted; licence
  unproven — fallback DocPage GAO/audit record + exterior.
- capitol-today ×6, treasury-building-today ×6: LOC/Commons CC or
  agency photos, distinct angles, present-day lines only.
- gold-bar-closeup-pd, gold-bars-stack-pd ×2: Commons CC0/PD
  (e.g. Stevebidmead CC0 reported) — must show named object (gold bar),
  not decorative; bind file page.
- saint-gaudens-double-eagle ×2: Smithsonian National Numismatic
  Collection 1933 double eagle photo (Jaclyn Nash, public domain
  reported) — bind Smithsonian record.
- roosevelt-1933-portrait (S53): LOC/NARA FDR 1933 portrait, PD;
  face box required, plate lower-third clear of eyes/mouth.
- gold-certificate-specimen (S27): Smithsonian/BEP specimen;
  on-screen label must say specimen (not a current certificate).
- constitution-appropriations-clause (S33): National Archives
  Constitution page, PD.
- feds-notes-2025-weiss (S39): federalreserve.gov FEDS Notes
  2025-08-01 PDF title page, US gov.
- treasury-oig-gold-audit (S58): Treasury OIG gold audit report
  cover (oig.treasury.gov), US gov; bind exact report/date used.
- esf-treasury-page (S54): Treasury Exchange Stabilization Fund
  page/report, US gov.
- south-africa-reserve-bank (S44), beirut-2002 ×2 (S45,S47):
  Commons CC photos of named place/period. GAP: 2002-period Beirut
  image with clean licence unproven; present-day Beirut would break
  period rule for a 2002 line — fallback MapShot + number card.
- bretton-woods-hotel-1944 (S67 EndCard): Mount Washington Hotel
  1944, Commons PD reported; check against series-catalogue EndCard.

## Chart/map data (own graphics, no image licence; source binds in shot props)

- S9/S42/S43 MapShot, S14/S52 SlopeChart2, S17/S55 TimelineChart2,
  S18 AnimatedLineChart (gold price series: source series + dates to
  bind before build; flat $42.22 statute line), S28 MoneyFlow2,
  S37 AreaCompare, S38 UnitGrid2, S46 ShareDonut2. Values only from
  claim-verification.md; node values carry claim binding at layout.

## Exact gaps blocking pool build

1. 6 distinct lawful Fort Knox vault-interior frames (S1,S5,S31,S34,S57,S61).
2. 1974 visit photo licence (S59).
3. FRBNY vault image resolution (344×500 Commons file too small for full frame).
4. Beirut 2002-period licensed image (S45,S47); South Africa Reserve Bank image (S44).
5. Distinct Capitol ×6 / Treasury ×6 / statute ×4 images (no-repeat rule).
6. Gold price series source for S18; ESF/OIG/FEDS exact document pages.
7. Arkivism discovery pass not yet run for any subject (record Y/N per pool).

## Sourcing run 2026-12-17 (gap subjects; viewed before description)

Arkivism: arkivism_searched = Y for Fort Knox gold vault, gold bars
vault, Beirut city, South African Reserve Bank, Federal Reserve Bank
gold vault (arkivism.com/search?q=..., 50 results each). No usable
named-subject hit: top hits were 1913 Boston vault door, 1914 Treasury
vaults, 1950 Beirut coast (Nationaal Archief), 1981-90 rand banknote,
1914 reserve-note vault. Discovery only; nothing bound from Arkivism.

Downloaded + viewed originals live in
~/workspace/studio-work/runtime/e22-pool/ (render-input layer, not git).

### Fort Knox interior x6 — SOURCED (S1,S5,S31,S34,S57,S61)
Source: U.S. Mint FOIA production, Request #2017-09-205, released
2018-04-06 (107 pp.); copy fetched:
http://cdn.cnn.com/cnn/2018/images/05/18/mint.ft..knox.production-3-29-18.final.pdf
sha256 of PDF on fetch: see runtime dir. Photos by Jill Westeyn,
U.S. Mint/Treasury, taken inside the U.S. Bullion Depository at Fort
Knox 2017-08-21 (FOIA note on each page); U.S. government work,
public domain. Six DISTINCT frames cropped 1790x1210, viewed:
- p25 Mnuchin holding bar before stacked-bar wall (f5e5d650...)
- p31 Gov. Bevin holding bar before stacked-bar wall (d9112d91...)
- p34 Treasurer Carranza holding bar before stacked-bar wall (169f4a73...)
- p39 Mnuchin + Sen. McConnell at vault scale, flags (79516ef7...)
- p44 Bevin signing chalk signature wall, bars at left (f35e6463...)
- p51 delegation group inside compartment, chalk walls (64e5bdd9...)
Caveat recorded: B&W halftone scan quality (email-print production),
people-centric; no empty-compartment frame exists in the release.
Depicted 2017 fits present-day lines (2026, within 10y) and the
2017 audit line exactly. Commons PD file for S60:
https://commons.wikimedia.org/wiki/File:Steven_Mnuchin_at_the_United_States_Bullion_Depository.tiff
(1640x1084, Jill Westeyn, 2017-08-21, Public domain — verified via
Commons API extmetadata 2026-12-17). Do not reuse p25 for S60.

### 1974 visit (S59) — licence NOT proven, fallback stands
Mint press release 1974-09-20 (usmint.gov) confirms inspection
1974-09-23, Mary Brooks, first photographing permitted inside,
147.4M oz in 13 compartments. The known Brooks interior photo is
AP/UPI press-copyrighted; no PD original found. DO NOT USE press
photo. Fallback: DocPage GAO/audit record + exterior, or 2017 frame
only on the 2017 half of the line. Gap remains open.

### FRBNY vault (S12,S62) — size gap CONFIRMED, partial route
https://commons.wikimedia.org/wiki/File:Goldvault_nyc.jpg
344x500, source Federal Reserve Bank of New York, Public domain
(verified Commons API). Viewed: colour stacked bars behind open
grille doors, portrait. Usable as PhotoCard/inset only, NOT full
frame. DVIDS 2024 Fleet Week tour images are PD high-res but show
tour/guide/building, not the compartment — identity mismatch, not
used. FRBNY photographic collections release on request with signed
release (slow route, not started). Gap: full-frame FRBNY interior.

### Beirut (S45,S47, line 2002) — SOURCED, period within 10y
- https://commons.wikimedia.org/wiki/File:Central_Beirut_(48706596).jpg
  1536x1024, upyernoz, 2005-09-27, CC BY 2.0. Viewed: central Beirut
  ruins/columns, church + al-Omari mosque, cranes. sha 728c4a1b...
- https://commons.wikimedia.org/wiki/File:Beirut_town.jpg
  921x691, Robysan, Oct 2005, CC BY-SA 3.0. Viewed: Beirut apartment
  towers + palms from road. Low res: PhotoCard only. sha 8d3dee4d...
Rejected: File:2005_Beirut_6423714281.jpg (description says Oct 2008,
identity/date conflict). Lebanon freedom-of-panorama warning noted
on Commons for architecture; CC licence binds from file page.

### South Africa Reserve Bank (S44, line 2024) — SOURCED with caveat
https://commons.wikimedia.org/wiki/File:South_African_Reserve_Bank_Building_in_Pretoria.jpg
1944x2592 portrait (EXIF-rotated file 2592x1944), Raw stuff,
2018-03-22, CC BY-SA 4.0. Viewed: dark SARB tower, Pretoria street.
2018 within 10y of 2024 line. Caveat: South Africa has no freedom
of panorama; Commons keeps it as free in the US only — record
honestly in pool licence provenance. sha 7654d584...

## Remaining gaps after 2026-12-17 run
1. 1974 interior photo licence (S59) — fallback DocPage/exterior.
2. FRBNY full-frame interior (S12,S62) — 344x500 PhotoCard only;
   FRBNY release-on-request not started.
3. Distinct Capitol x6 / Treasury x6 / statute x4 (no-repeat).
4. Gold price series S18; ESF/OIG/FEDS exact pages.
5. All other subjects in routes table still to download/view/bind
   at pool build (pool.json not yet created; seals still blocked
   upstream, see STATE.md).

## Sourcing run 2, 2026-12-17 (Capitol/Treasury/statute/docs/remaining)

All downloaded + viewed before description; originals in
~/workspace/studio-work/runtime/e22-pool/{capitol-treasury,statute,
documents,remaining}/ (render-input layer, not git). Licence binds
original page only; Commons licences verified via API extmetadata.

### Capitol x6 + Treasury x6 — SOURCED distinct, arkivism_searched=Y
Capitol (all CC BY/BY-SA, attribution; depicted 2017-2023):
- S21 capitol-today-1.jpg 14208x5851 CC BY-SA 3.0 Mys 721tx,
  File:West_Front_of_United_States_Capitol_in_December_2017.jpg,
  sha 9d7aaab1; winter west-front panorama.
- S24 capitol-today-2.jpg 5472x3648 CC BY-SA 4.0 Beethoven,
  File:2018-03-26_–_United_States_Capitol_East_Front,_viewed_from_the_east_–_Washington,_D.C.,_United_States.jpg,
  sha d02a0af0; east front straight-on.
- S32 capitol-today-3.jpg 6000x4000 CC BY-SA 4.0 Dikaiosp,
  File:United_States_Capitol_and_reflecting_pool.jpg, sha 0bf673b4;
  west front over reflecting pool, Grant Memorial.
- S35 capitol-today-4.jpg 5333x2285 CC BY 2.0 John Brighenti,
  File:US_Capitol_and_Reflecting_Pool_(51708704262).jpg, sha 75b9796a;
  night lit dome reflected.
- S41 capitol-today-5.jpg 4032x3024 CC BY-SA 4.0 Bearmann2005,
  File:United_States_Capital_West_Front_Side_View.jpg, sha 51aa89fc;
  low-angle east steps (title says West, image/description east).
- S65 capitol-today-6.jpg 3930x2615 CC BY-SA 4.0 Beethoven,
  File:2018-03-25_–_United_States_Capitol_West_Front,_viewed_from_the_Newseum_terrace_–_Washington,_D.C.,_United_States.jpg,
  sha 93a2176d; elevated distant west front.
Treasury (CC BY/BY-SA, attribution; depicted 2019-2026):
- S64 treasury-building-today-1.jpg 8256x5504 CC BY 4.0 G. Edward
  Johnson, File:Aerial_view_of_the_Treasury_Dept_with_semiquincentennial_banners_2026-06-08_13-29-14.jpg,
  sha 809d6a20; aerial whole block, 2026 banners (closing shot only).
- S30 treasury-building-today-2.jpg 7768x4370 CC BY 4.0 ajay_suresh,
  File:United_States_Department_of_the_Treasury_(55265815782).jpg,
  sha aaa3ba97; street colonnade.
- S36 treasury-building-today-3.jpg 5184x2916 CC BY 2.0 ajay_suresh,
  File:Department_of_the_Treasury_(53840295873).jpg, sha bec3b694;
  entrance, inscription legible.
- S22 treasury-building-today-4.jpg 3840x2560 CC BY-SA 4.0,
  File:The_Treasury_Department_North_side_20240601.jpg, sha 50573005;
  north front, Gallatin statue.
- S23 treasury-building-today-5.jpg 6000x4000 CC BY-SA 2.0 dconvertini,
  File:Washington_DC,_USA_-_9-2019.jpg, sha c39071f5; night north front.
- S26 treasury-building-today-6.jpg 6624x5300 CC BY 4.0 G. Edward
  Johnson, File:Department_of_the_Treasury_sign_Washington_DC_2025-12-17_10-40-05.jpg,
  sha f6c428ed; side entrance lettering/seals.
Rejected: Architect of the Capitol sunrise (Commons PD tag but
non-commercial restriction in description).

### Statute x4 — SOURCED distinct pages/crops, PD US gov
Text: https://uscode.house.gov/us/usc/t31/s5117/ ; printed U.S. Code
2024 Title 31 p.407 in govinfo USCODE-2024-title31-...-sec5118.pdf;
2008 ed. p.316 USCODE-2008-title31-...-sec5117.pdf.
- S4 statute/usc-31-5117-1.png 950x1415 sha 4c4b9620: 2024 p.407
  full (a)(b)(c), "42 and two-ninths" visible.
- S19 usc-31-5117-2.png 950x515 sha e6c28deb: subsection (b) alone.
- S20 usc-31-5117-3.png 950x340 sha 2c533fc4: tight crop of ceiling
  sentence.
- S66 usc-31-5117-4.png 950x710 sha 22452cb4: 2008 p.316 heading+(a).

### ESF / OIG / FEDS exact pages — SOURCED, PD US gov
- S54 documents/esf-fy2025-p8.png 2550x3300 sha 124bd359, Treasury
  FY24-25 ESF audit PDF p.8 (printed p.4) MD&A page (not KPMG pages):
  "Congress, in 1934, appropriated to the ESF $2.0 billion... Bretton
  Woods Agreements Act 1945 continued its operations permanently";
  FY2025 header proves still operating. Cover esf-fy2025-cover.png.
  Source https://home.treasury.gov/system/files/206/FY24-25-Audi-Report.pdf
- S58 documents/oig-27-017-cover.png (latest annual audit, Oct 2026,
  https://oig.treasury.gov/system/files/2026-11/OIG-27-017-%28508%29.pdf)
  + oig-ca-11-007-p1.png/p5.png (2011 testimony
  https://oig.treasury.gov/system/files/2021-01/OIG-CA-11-007.pdf):
  annual audits since 1993; end FY2008 all 42 compartments audited
  and under Official Joint Seals. Annual reports do NOT state the
  42-compartment fact — caption from testimony, not cover.
- S39 documents/feds-notes-2025-weiss-title.png 1861x1037 sha a09828c5,
  https://www.federalreserve.gov/econres/notes/feds-notes/official-reserve-revaluations-the-international-experience-20250801.html
  DOI 10.17016/2380-7172.3788; HTML-only (no PDF), local render crop
  of official HTML, date/title/author/opening legible.

### FRBNY release-on-request route — public route found, NOT submitted
Collections Inventory May 2012 District 2: photographic collections
"released to the public as requested after a release is signed and
returned stating an appropriate purpose of use", FRBNY Curatorial.
Current: https://www.newyorkfed.org/aboutthefed/history_archives.html
email ny_archives@ny.frb.org with contact + detailed records
description; signed Researcher Agreement; limited appointments.
Site terms https://www.newyorkfed.org/privacy/termsofuse allow site
content use with attribution; third-party needs owner permission.
No gold-vault-specific form. Owner/parent decision before any email.

### Remaining route subjects — SOURCED with caveats (remaining/)
- Status report S3/S6/S7: FiscalData API 2026-11-30 CSV/JSON,
  total 261,498,926.241 oz / $11,041,059,957.90, 8 rows; PD.
- Gold Reserve Act S50 remaining/gold-reserve-act-1934-p337.png PD
  govinfo STATUTE-48-Pg337.pdf; act starts lower half p.337.
- Proclamation 2072 S51 proclamation-2072-p1/p2.png PD govinfo
  STATUTE-48-Pg1730.pdf; p2 fixes 15 5/21 grains = $35.
- EO 6102 S48 executive-order-6102.jpg 671x1004 PD GPO poster via
  Commons File:Executive_Order_6102.jpg; LOW RES, NARA/LOC original
  not obtained (API key-walled) — provenance caveat.
- Fort Knox exterior x3 distinct: S2 3072x2304 CC BY-SA 4.0 Chris
  Light 2011 (period caveat >10y), S8 1242x932 CC BY-SA 4.0 2019
  frontal, S56 PD Tichnor postcard c.1930-45.
- Delivery 1941 S16 fort-knox-gold-delivery-1941.jpg PD Post Office
  Dept, trucks/train/soldiers.
- Mnuchin S60 mnuchin-fort-knox-2017.jpg 1280x846 PD Jill Westeyn
  FOIA derivative of Commons TIFF 1640x1084 (429 on original).
- Denver S11 3008x2000 CC BY-SA 3.0 2007; West Point S10 2462x1438
  CC BY-SA 3.0 2008 (period caveats, buildings unchanged in kind).
- FRBNY door S25 frbny-vault-door.jpg 800x534 licence UNPROVEN
  (blog credit) — do not bind as PD; building S29 3264x2138
  CC BY-SA 4.0 2013 (>10y caveat).
- Gold bar S15 gold-bar-closeup.jpg 3686x1573 CC BY 4.0 Ibex73 real
  Banque de France bar (CC0 CGI render rejected on viewing);
  stacks S13 PD US Mint West Point bars 2011, S40 CC BY-SA 4.0
  400oz bars 2014.
- Double eagle S49/S63 Smithsonian NNC PD Jaclyn Nash 1933 coin;
  obverse/reverse distinct crops of same photo.
- Roosevelt S53 roosevelt-1933-portrait.jpg PD LOC 1933-12-27.
- Certificate S27 gold-certificate-specimen.jpg PD NMAH $1,000 1934
  both sides; label specimen on screen.
- Constitution S33 constitution-appropriations-clause.jpg PD NARA
  page 2, Art I appropriations clause mid-page.
- EndCard S67: NO lawful 1944 hotel exterior found. Primary held
  bretton-woods-hotel-1944.jpg is 2024 CC BY-SA 2.0 (name is asset
  id, depicted 2024); alts PD Highsmith aerial 1980-2006, 1944
  Morgenthau 706x572. Parent ruling needed period vs recognisability.

### S18 gold price series — SOURCED
remaining/gold-price-series.csv sha 29ed3a33, 803 monthly rows
1960-01..2026-11, World Bank Pink Sheet CMO-Historical-Data-Monthly
"Gold" $/troy oz monthly avg, CC BY 4.0 attribution, updated
2026-12-02. Anchors: 1973 avg 97.33, 1980 avg 607.83, 2011 avg
1569.17, 2020 avg 1770.25, 2025 avg 3441.50, 2026 Jan-Nov avg
4444.91 (Nov 3821). Monthly average, not daily spot; flat $42.22
statute line own graphic.

## Remaining gaps after run 2
1. 1974 interior licence S59 — fallback DocPage/exterior stands.
2. FRBNY full-frame interior S12/S62 + vault door S25 licence;
   release-on-request route documented, not submitted.
3. EO 6102 high-res NARA/LOC original; Mnuchin TIFF original fetch.
4. EndCard S67 period ruling (2024 hotel vs PD aerial vs 1944 low-res).
5. Period >10y present-day lines: Fort Knox S2 2011, Denver 2007,
   West Point 2008, FRBNY building 2013, stacks 2011/2014 — record
   honestly at pool build; replace if seal refuses.
6. pool.json not yet created; seals blocked upstream (STATE.md).

## Independent verification pass, 2026-12-17 (run 2 items)

Capitol x6 + Treasury x6: all 12 files are exact SHA-1 matches to
their Wikimedia Commons originals (size + dimensions match), licence
+ author re-read from Commons API extmetadata; none rejected on
identity/licence/age (depicted 2017-2026, within 10y of present-day
lines; oldest capitol-today-1 Dec 2017). All 12 need attribution;
7 are CC BY-SA (share-alike in credits/description). Quality
caveats for layout, not licence: capitol-today-5 (S41) portico
clipped flush at right edge + car roof at bottom edge, Commons
title/description disagree east vs west (do not caption either);
capitol-today-3/-4 building small over reflecting pool (hierarchy
check at phone size); treasury-building-today-3 (S36) pedestrians +
orange construction fencing; treasury-building-today-6 (S26)
near-square, 16:9 crop must keep lettering inset;
treasury-building-today-1 (S64) 2026 semiquincentennial banners —
closing/present-day line only, never a 2025-or-earlier line.

Statute x4 + ESF/OIG/FEDS: PNGs viewed. usc-31-5117-1 full
(a)(b)(c) with ceiling sentence; -2 subsection (b) alone; -4 is
2008 heading+(a) only (no ceiling text — S66 callback only).
usc-31-5117-3 as first cropped had the top text line clipped;
re-cropped clean from usc-31-5117-1 (ceiling sentence, white
margins): now 950x205, sha 1efd3c94, supersedes 2c533fc4.
ESF esf-fy2025-p8.png shows FY2025 header + "Congress, in 1934,
appropriated to the ESF $2.0 billion" + 1945 continuation —
still-operating and $2B on one page. OIG cover OIG-27-017
(2026-10-29, deep-storage gold/silver audit as of 2026-09-30);
42-compartment/Official Joint Seals fact is on testimony
OIG-CA-11-007 p.5 (end FY2008), annual-since-1993 on p.1 — caption
from testimony, not the cover. FEDS title crop shows 2025-08-01,
Colin Weiss, $42.22 statutory vs ~$3,300 market, five countries;
no ~3%-of-GDP figure on that crop (do not caption it from there).

S18 series rechecked: 803 rows, no duplicates/gaps in month
sequence, sha 29ed3a33; annual means recomputed from the CSV match
the anchors above exactly (1973 97.33, 1980 607.83, 2011 1569.17,
2020 1770.25, 2025 3441.50, 2026 Jan-Nov 4444.91). Monthly
average only — chart must say monthly average, never spot price;
each plotted point binds to the one World Bank Pink Sheet series
(CC BY 4.0 attribution).

### Verification addendum 2 (checker detail, same pass)
- Statute: none of the 4 crops shows "31 U.S.C."/"TITLE 31" (page
  header cropped out); S4 DocPage caption/plate must carry the
  citation, or re-crop -1 with header at layout. govinfo-sec5118.pdf
  is the 2024-edition package (printed p.407, sec5117 left column);
  govinfo-2008-sec5117.pdf is 2008 ed. p.316; text identical. Cite
  House current page https://uscode.house.gov/us/usc/t31/s5117/
  plus one govinfo edition explicitly.
- ESF narration must say INITIAL $2B: same p.8 paragraph states
  Bretton Woods directed $1.8B to IMF, reducing appropriated
  capital $2.0B -> $200M. Audit PDF is OIG-26-011 (2026-01-16).
- FEDS ~3% of GDP is the Figure 2 note ("about 3 percent of U.S.
  GDP"), not on title crops; S39 needs Figure 2 frame or caption.
  Prefer feds-notes-2025-weiss-title.png; feds-weiss-title-07.png
  has web-share junk. Figure 2 reuse keeps its source attribution.
- Gold series: fingerprint matches World Bank Pink Sheet Dec 2026
  vintage (spot/annual values exact; full 803-cell diff against the
  official .xlsx still owed before chart seal). Definition seam:
  London PM fix monthly avg to May 2025, spot daily avg from
  Jun 2025. 1960-67 flat $35/yr era, not 96 independent months.
  Annual averages preferable for S18 (label "annual average";
  2026 endpoint only as labelled Nov 2026 monthly avg $3,821,
  never "today"/spot). Workbook:
  https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx

## Gap closure sourcing 2026-12-18 (8 of 8; assignment now 55 of 55 distinct)
Validated by script: 55 assigned, 55 distinct files, 0 missing in
~/workspace/studio-work/runtime/e22-pool/. All viewed before record.
- S3 documents/status-report-s3-full-table.png 1700x1780, S6
  documents/status-report-s6-locations.png 1700x1620, S7
  documents/status-report-s7-total.png 1700x1620: 3 distinct own
  graphics rendered from held FiscalData dataset (PD US gov data,
  https://fiscaldata.treasury.gov/datasets/status-report-government-gold-reserve/u-s-treasury-owned-gold/);
  totals recomputed 261,498,926.241 oz / $11,041,059,957.90.
  sha256 8e69ef14 / c2d35681 / 273d0265.
- S12 remaining/frbny-goldvault-s12.jpg 344x500 PhotoCard only:
  Commons File:Goldvault_nyc.jpg, source Federal Reserve Bank of
  New York, Public domain (Commons API extmetadata). Stacked bars
  behind open grille doors, viewed.
- S62 remaining/frbny-building-s62.jpg 2870x4065 PhotoCard substitute
  (vault file used once, at S12): Commons
  File:2015_Federal_Reserve_Bank_of_New_York_from_west.jpg,
  Beyond My Ken, 2015-04-28, CC BY-SA 4.0, own work. Street view of
  33 Liberty St, viewed; period caveat 2015 vs 2026 line (>10y).
- S25 remaining/frbny-building-s25.jpg 4080x2296 PhotoCard substitute
  for unproven vault door (Commons PD claim rests on blog credit
  cmi-gold-silver.com / artist Sarah Estes — do not bind): Commons
  File:Federal_Reserve_Bank_of_New_York_Building_003.jpg, Kidfly182,
  2025-12-16, CC BY 4.0, own work. Low-angle facade + flag, viewed,
  distinct from S29 (2013) and S62 (2015 west).
- S59 documents/oig-ca-11-007-p2-s59.png 2550x3300 DocPage fallback:
  Treasury OIG testimony OIG-CA-11-007 p.2 (PD US gov,
  https://oig.treasury.gov/system/files/2021-01/OIG-CA-11-007.pdf),
  1974 GAO audit of ~21% of Fort Knox bars + Congressional visit;
  distinct from S58 p.5. 3-of-13 figure rides the plate, not this
  page. sha256 8a24998d. Press photo still not used.
- S67 remaining/fort-knox-exterior-s67.jpg 2742x1747 EndCard:
  Commons File:An_exterior_view_of_the_United_States_Gold_Bullion_Depository_at_the_United_States_Army_Armor_Center.jpg,
  John Coffman, 1989-09-03, Public domain (NARA Combined Military
  Service Digital Photographic Files per Commons credit). B&W frontal
  exterior, viewed; distinct from S2 (2011 fence view), S8 (2019),
  S56 (postcard), S16 (1941 delivery). Period caveat: 1989 image on
  next-episode EndCard, building unchanged in kind; record honestly.
Shot-plan templates updated to match: S12/S25/S62 PhotoCard, S59
DocPage. Remaining pool-build blockers are upstream only (cues/
alignment/face measurements, catalogue queue reorder on main);
no asset gap remains.
