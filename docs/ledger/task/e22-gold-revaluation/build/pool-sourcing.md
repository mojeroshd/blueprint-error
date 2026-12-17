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
