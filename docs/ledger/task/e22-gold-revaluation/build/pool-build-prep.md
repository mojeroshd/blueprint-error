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
