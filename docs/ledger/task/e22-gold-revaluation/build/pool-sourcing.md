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
