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

## Assignment validation (executed 2026-12-17)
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
