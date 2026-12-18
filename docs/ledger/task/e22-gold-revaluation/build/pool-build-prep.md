# E22 pool build prep (2026-12-17 night)

Status: PARTIAL. pool.json NOT built — exact blocker below. This file +
pool-asset-assignment.json are the shotlist-finalization prep so pool
build is mechanical once unblocked.

## Exact blocker for pool.json
Station 5 `images_licences` evidence is pool.json bound to the
preflight record's pool_sha256 (docs/PRODUCTION-LINE.md station 5).
The pool builder (TOOLCHAIN/SYSTEM/scripts/python/build_pool_src.py)
pulls `narration_line` mechanically from cues.json (alignment spans)
and face boxes from face-measurements.json. Neither exists: topic /
comparison / text_lock are unsealed (previous_distribution Studio
48h values not yet readable; catalogue deadlock E21 in_production),
narration not dispatched, no alignment. Writing narration_line /
face / verdict values by hand now would be self-written data judged
against itself — refused. Pool build order once unblocked:
seals -> narration dispatch -> alignment cues -> face measurements
on assigned files -> fragments from pool-sourcing.md -> pool.json ->
still_preflight bind.

## Assignment validation (executed 2026-12-17; 8 gaps closed 2026-12-18, see end)
55 asset-backed shots; 47 assigned a distinct existing file in
~/workspace/studio-work/runtime/e22-pool/ (pool-asset-assignment.json),
0 duplicate files (no-repeat rule), 0 missing files.
8 unassigned, each with named reason:
- S3/S6/S7 status report: dataset held (CSV/JSON); needs 3 distinct
  rendered table crops at layout (own graphic, PD data).
- S12/S62 FRBNY vault: only 344x500 PD file held, same file twice =
  repeat + too small for PhotoFull. Redesign both to PhotoCard or
  obtain FRBNY release (route in pool-sourcing.md, not submitted).
- S25 FRBNY vault door: licence unproven (blog credit) — do not bind.
  Substitute: distinct Treasury/Capitol spare or MoneyFlow-adjacent
  diagram; decision at shotlist finalization.
- S59 1974 visit: licence unproven (press photo) — fallback DocPage
  GAO/audit record + exterior, per pool-sourcing.md.
- S67 EndCard: FIXED 2026-12-17 pre-lock — شورا order Fort Knox
  next; narration close, shot plan and draft now NEXT: FORT KNOX,
  asset fort-knox-exterior (held exterior, no-repeat vs S2/S16/S62
  assignment at pool build). Main docs/series-catalogue.json queue
  reorder is single-writer-on-main, still owed before endcard_check.

## Licence/period flags carried to pool build
All assigned licences bind original pages per pool-sourcing.md
(Commons CC BY/BY-SA attribution x Capitol/Treasury/Beirut/SARB/
mints/stacks; PD US gov statute/ESF/OIG/FEDS/FOIA interiors).
Period >10y on present-day lines to record honestly: S2 Fort Knox
2011, S10 West Point 2008, S11 Denver 2007, S29 FRBNY bldg 2013,
S13/S40 stacks 2011/2014. SARB no-FoP caveat (free in US only).
EO 6102 low-res provenance caveat. Faces needed: S1/S5/S31/S34/
S57/S61 interiors (people-centric), S53 Roosevelt, S60 Mnuchin —
plate lower-third clear of eyes/mouth; face measurement at build.
Narration fix before lock: S54 must say INITIAL $2B (ESF p.8:
$1.8B to IMF reduced capital to $200M).

## Gap closure 2026-12-18 (8 of 8; assignment now 55 of 55 distinct)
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

## Pool build executed 2026-12-18 — PARTIAL (38 of 55 pass)

Status: PARTIAL (38 of 55), open: 17 refused assets named below.
pool.json IS built and committed with this record; the refusals are
recorded honestly in the pool, not falsified or dropped. Replacing
the refused assets (or a شورا/owner ruling on period for historical
documents) is the open work; nothing here claims the pool seals.

Built, in order:
- Staged `runtime/e22/scenes/assets/<asset_id>.jpg` for all 55
  assigned files (asset ids = assignment file stems, exactly as
  `build/spec.py` references; PNG converted, EXIF transposed —
  S44 SARB portrait — long edge capped 2560; originals stay in
  `runtime/e22-pool/`).
- Face measurements: TOOLCHAIN `measure_faces.py` (YuNet) on all 55
  staged assets. Raw output preserved as
  `runtime/e22/scenes/face-measurements-raw.json`. Adjudicated
  `face-measurements.json`: manual boxes added where YuNet missed
  visible faces (interiors p31 Bevin, p44 Bevin signing, p51 group
  x6, p39 McConnell second face), one false detection removed on
  the gold certificate (kept box = Cleveland portrait). Speck/false
  detections adjudicated to face_none via `drop_face` in
  `build/pool-build.json` (tiny pedestrians/statues, architecture
  and engraving false positives; no face subject in the viewed
  identity). Result: 9 assets with face boxes (6 interiors, S27
  certificate portrait, S53 Roosevelt, S60 Mnuchin), 31 face_none,
  15 documents with neither.
- Sourcing fragments `runtime/e22/scenes/sourcing-fragments.json`
  (55 entries: identity_as_read from viewing, credit, license,
  license_provenance + source_page_url on the original page,
  subject, depicted_period, line_year, source_year/source_date_text,
  arkivism_searched Y x26 / N x29 with reason, audit PASS).
  Generator kept beside it: `make_sourcing_fragments.py`.
- `build/pool-build.json`: id_prefix E22, fragments list, asset_cues
  (shot->cue from `build/spec.py` DESIGN over cues.json, also kept
  as shot_cues), face_none attestation, drop_face set.
- Ran TOOLCHAIN `build_pool_src.py` -> 55 assets (raw output kept
  as `pool-src-build-raw.json`), then merged fragment rich fields +
  adjudicated faces + fragment content_class into
  `runtime/e22/scenes/pool-src.json` (`build_pool_json.py` beside
  it) so build_shotlist carries provenance/period into pool.json
  instead of dropping them; packet `pool.json` written in the E21
  dict shape (55 assets, 39 photograph / 16 document, plus
  arkivism_searched/note, shot and provenance notes).
  pool.json sha256
  58ede99ec83261b37bdf87075caccc29c9756be3597107ee94d4c08533131c57.

Validation executed 2026-12-18 against the real consumer code
(`episode_state._license_family`, `_is_source_locator`,
`_image_enforcement_problems`): 38 pass, 17 refused:
- Period >10y (15): S2 Fort Knox exterior 2011 vs 2026 (15y),
  S10 West Point 2008 (18y), S11 Denver 2007 (19y), S13 West Point
  bars 2011 (15y), S16 1941 delivery vs fossil line (85y),
  S27 1934 gold certificate vs present certificates line (92y),
  S29 FRBNY building 2013 (13y), S33 Constitution 1787 vs present
  appropriation line (239y), S40 400oz bars 2014 (12y),
  S47 Beirut town 2005 vs lesson line (21y), S54 FY2025 ESF page
  vs 1934/1945 line (91/80y), S59 2011 OIG testimony vs 1974 line
  (37y), S62 FRBNY building 2015 (11y), S66 2008 statute edition
  vs 1973 line (35y), S67 1989 EndCard exterior vs present line
  (37y).
- Licence provenance (1): S8 Fort Knox exterior 2019 — sourcing
  record holds only "1242x932 CC BY-SA 4.0 2019 frontal"; exact
  Commons title/author not recorded and not re-identified by
  search, so attribution cannot bind. S27 also lacks its exact
  NMAH object-page URL (record NU.78.5.798 identified by serial
  A00000058A; Series of 1934 on the note itself), and S11's
  photographer is unrecorded — both already in the period list.
- Source date (1): S12 FRBNY gold vault — Commons file page states
  Date NA; depicted_period/source_year left null rather than
  claiming the 2010 upload year as the depicted year.

Line-year choices on multi-year shots are recorded per asset
(`line_year_basis`): S54 1934, S56 1934, S58 2008, S63 1934,
S64 2026, S66 1973 — the year of the spoken fact the image
evidences, never chosen to dodge a refusal (S54/S66 still refuse).

Still open outside the pool: the 3 MapShot base maps
(map-usa-gold-locations, map-world-five-countries,
map-europe-germany-italy) are referenced by spec.py and are not
pool assets; S18 series binding and DocPage passage lines remain
per spec-prep.md. Catalogue queue reorder on main still owed
before endcard_check.

## Refusals fix executed 2026-12-18 — pool validation 55 of 55 pass

All 17 refusals fixed honestly (no date falsified; retouch/upload/CMS
dates never claimed as depicted dates). Revalidated 2026-12-18 with
the real consumer (`episode_state._image_enforcement_problems`,
`_license_family`, `_is_source_locator`): **55 pass, 0 refused**.
pool.json sha256
344560df9ee96c936a60f83e82329953f878435250b1fa0fd7d02fbab0c818b6.
55 assigned files, 55 distinct hashes, 55 distinct staged assets;
assignment stems = pool ids = spec.py A ids. Faces re-measured
(YuNet) on the 14 replacement assets and adjudicated by viewing
(manual boxes x2 on the S8 steps frame; tiny-pedestrian and
gold-granule false detections to drop_face): 12 assets with face
boxes, 28 face_none, 15 documents with neither.

Historical-document line_year (basis recorded per asset in pool.json):
- S16 1941 delivery: line_year 1934, the fossil-price anchor of the
  chapter (cues 15-16, cue 17 names the 1934 setting); captioned
  A FOSSIL PRICE, not presented as present-day Fort Knox.
- S27 Series of 1934 certificate: line_year 1934 (document year);
  caption labels SPECIMEN; provenance bound to NMAH record
  NU.78.5.798 by serial A00000058A (nmah_1388712 is serial
  A00000060A, a different note — not bound).
- S33 Constitution page: line_year 1787 (document year); the clause
  itself creates the appropriation requirement the line invokes.

Replacements (all viewed before record, licence from original page):
- S2 fort-knox-interior-2017-p28 (FOIA interior, McConnell holding a
  bar, 2017, PD): no genuine 2016+ licensed Fort Knox exterior
  exists on Commons — apparent 2019 files are retouches of
  2003/1989/1968 photos (SHA-1 + file history verified). The 2011
  exterior's recorded provenance URL was also wrong (it pointed at
  S8's file). Market-value shot now shows the gold itself.
- S8 fort-knox-exterior-2017-p67 (FOIA steps exterior, 2017, PD):
  SHA-1 identified the held file as File:U.S. Bullion
  Depository-adjust2.jpg, Cliff 2003 retouched 2019 — claimed 2019
  depicted date was not honest.
- S67 fort-knox-exterior-2017-p20 (FOIA entrance steps, UNITED
  STATES DEPOSITORY lettering, 2017, PD), distinct from S8/S56.
- S10 west-point-mint-2019: frame at 4.5s of U.S. Mint West Point
  Quarters B-Roll (2 April 2019, PD), exterior with lettering.
- S11 denver-mint-2023: Nur, CC BY-SA 4.0, 14 Nov 2023 (Exif).
- S12 frbny-building-s12: Kidfly182, CC BY-SA 4.0, 19 Apr 2022.
  The undated vault photo (Date NA) had no recoverable depicted
  date; cue 12 names the bank, so a recent building frame is
  subject-honest. Distinct from S25/S29/S62.
- S13 gold-bar-umicore-2016: Umicore AG, CC BY-SA 4.0, 12 Oct 2016,
  real photograph (CC0 stack and Krastsvetmet graphic viewed and
  rejected as render-like); not claimed as U.S. bars.
- S40 gold-ingot-bar-banque-france-2022: Ibex73, CC BY 4.0,
  17 Sep 2022; distinct composition from S15 same-session bar.
- S29 frbny-building-2026-s29: Ajay Suresh, CC BY 4.0, 26 May 2026.
- S62 frbny-building-2019-s62: Ajay Suresh, CC BY 2.0, 22 Jun 2019.
- S47 beirut-2025: Habibhelou, CC BY-SA 4.0, 22 Mar 2025, downtown
  Beirut mosque/cathedral aerial for the present-day lesson line.
- S54 gold-reserve-act-1934-p341-sec10: 48 Stat. 341 section 10
  crop, $2,000,000,000 line visible, PD (govinfo). FY2025 page
  dropped: its still-operates fact is cue 71, next shot.
- S59 gao-fod-75-10-p2: GAO FOD-75-10 p.2, 10 Feb 1975, 13 sealed
  compartments / inventory of 3, PD; no official GAO copy located,
  fetched mirror recorded honestly as fetch location.
- S66 public-law-93-110-1973: 87 Stat. 352 crop, 21 Sep 1973,
  forty-two and two-ninths dollars, PD (govinfo).

Updated: pool.json, build/pool-asset-assignment.json, build/spec.py
asset ids, build/pool-build.json (asset_cues, drop_face, face_none
attestation), build/shot-plan.md asset names; runtime fragments
generator + sourcing-fragments.json, pool-src.json, staged assets
and face measurements beside them. Still open outside the pool:
3 MapShot base maps, S18 series binding, DocPage passage lines,
catalogue queue reorder on main (unchanged).
