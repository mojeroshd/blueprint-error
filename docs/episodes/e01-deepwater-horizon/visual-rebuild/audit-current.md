# E1 visual audit — current shotlist/assets

Date: 2026-12-24. Scope: `rebuild-e01/shotlist.json` (95 shots, 535.03 s),
`project/public/img/` (`csb-*.jpg`, `rig.jpg`, `satellite.jpg`, `shot-*.jpg`),
`fix_shots.py`, `check-contact.jpg`, `stills-contact.jpg`, `csb-contact.jpg`.
No files edited except this report.

## Method / certainty

- Replicated the `fix_shots.py` rules + fallback rotation over the current
  95 shots and pixel-matched every `shot-*.jpg` against every candidate
  source asset (center-crop z = 0.96/0.975/0.99, as `fix_shots.py` writes).
  **Rule mapping and pixel match agree on 95/95 shots** (match MSE ≈ 0.1).
  So the shot→source mapping below is ground truth, not inference.
- Visually inspected every distinct used source asset at full frame, plus
  the three contact sheets.
- Headline numbers: **95 shots use only 22 asset files = 16 underlying
  originals** (csb-012/013 families, rig family, satellite family collapse).
  That is below the owner's 25–35 distinct visuals, and the top asset is
  used 15× against a 2–3× cap. **22 of 95 shots (23%) are pure fallback
  rotation** — no keyword rule matched their line at all.

## 1. The Preliminary Examination / Phase I / Phase II table

**It is `csb-011.jpg`** (= `research/e01/csb-images/img-011.png`, confirmed on
`csb-contact.jpg` and full-frame inspection): the hatched-header Word-style
table "Preliminary Examination | Phase I | Phase II | CSB Sponsored Testing"
(yellow/blue pod columns, May 2010 – September 2012, bullet lists; it even
carries the source typo "Solendoid valves" three times).

It is assigned by the `fix_shots.py` rule
`test|procedure|factory acceptance|weekly|regulations|low-pressure|high-pressure → csb-011.jpg`,
which fires on any line containing those substrings — including "un**test**ed",
"**test**s", and a trailing "…and then **test** every redundant path" — and it
sits **before** the color-code/connector, deadman, hydraulic, battery, email
and exemplar rules, so it pre-empts the correct asset for several lines.

**15 shots, 100.9 s = 18.9% of the whole video** show this one table:

| Shot | Start | Dur | Trigger in line | Verdict |
|---|---|---|---|---|
| E01_029 | 150.2s | 4.1s | "high-pressure" | Wrong: line introduces valve Y103; table says nothing about it |
| E01_062 | 318.0s | 7.8s | "testing/test" | Misleading: line is the 3× sequence repeat; table is the 2010–12 investigation timeline. Also pre-empts the `three times → csb-025` rule |
| E01_066 | 339.4s | 5.5s | "untested" | Filler |
| E01_067 | 344.9s | 2.8s | "test" | Filler (the test that existed ≠ CSB examination phases) |
| E01_069 | 355.7s | 4.9s | "test" ×2 | Filler; also the frame in `stills-contact.jpg` where the table's right column is cropped off |
| E01_070 | 360.7s | 4.9s | "tested" | Filler |
| E01_071 | 365.6s | 9.8s | "procedure" (last sentence) | Wrong: line is internal emails / rebuilt inventory — `csb-023.jpg` (the email table) exists for this and is never used; the email rule is below the test rule |
| E01_074 | 379.0s | 3.7s | "test" | Filler (KineticStatement over table) |
| E01_075 | 382.7s | 9.2s | "Regulations/testing/high-pressure" | Filler: table contains no regulations |
| E01_076 | 391.9s | 4.0s | "Weekly…tests/low-pressure" | Filler: table contains no weekly tests |
| E01_078 | 405.2s | 3.6s | "test" | Filler |
| E01_081 | 416.8s | 6.3s | "factory acceptance test" | Wrong: table is post-incident CSB testing, not the manufacturer's FAT |
| E01_083 | 430.2s | 5.6s | "test" | Filler |
| E01_093 | 473.8s | 12.6s | "tests" (mid-line) | Wrong: summary line (crossed wires/batteries) over the table for 12.6 s |
| E01_100 | 510.1s | 16.2s | "test" (second half) | Wrong, worst case: the color-code-the-plugs fix line — the connector rule (`csb-012.jpg`) is pre-empted — held on the table for 16.2 s, the longest shot in the episode |

Consecutive runs of the table: E01_066–067 (8.2 s), E01_069–071 (19.7 s),
E01_074–076 (16.9 s). Per the owner's 2026-12-24 rule this asset class
(raw Word table) is banned outright; it needs a clean Remotion
timeline/callout card, used at most for the investigation-testing beat.

## 2. Every distinct source asset actually used

Correct credit key: `csb-*` = "Source: U.S. Chemical Safety Board" (CSB
Macondo Vol. 2 figures, via `prep_assets.py` from `csb-images/img-*.png`);
`rig*` = "Wikimedia Commons · Public domain"; `satellite*` =
"NASA/GSFC MODIS · Public domain" (both per `description.txt`).

| Asset | What it actually depicts (inspected) | Correct credit | Shots | Screen time | Shot IDs |
|---|---|---|---|---|---|
| csb-011.jpg | Preliminary Examination / Phase I / Phase II / CSB Sponsored Testing table (see §1) | CSB | 15 | 100.9s | 029, 062, 066, 067, 069, 070, 071, 074, 075, 076, 078, 081, 083, 093, 100 |
| csb-007.jpg | BOP control schematic: rig, MUX cable, blue/yellow control pods, LMRP + lower-stack accumulators, BOP control panel inset. Tall diagram, content ≈48% of frame width | CSB | 11 | 50.4s | 002, 012, 015, 023, 025, 036, 053, 064, 065, 087, 099 |
| csb-002.jpg | BOP stack cutaway: riser to rig (left strip), upper/lower annular, blue + yellow pods, blind shear / casing shear / pipe / test rams labelled. Content ≈36% of frame width, labels small | CSB | 10 | 35.9s | 014, 024, 026, 027, 045, 055, 084, 085, 086, 098 |
| csb-008.jpg | Solenoid valve cross-section, two states: coil/armature/valve gate closed (top), energized with magnetic field lines, fluid flowing (bottom). Content ≈30% of frame width | CSB | 8 | 41.2s | 028, 030, 046, 049, 050, 052, 060, 068 |
| csb-013-bottom.jpg | Bottom half of csb-013: "YELLOW POD BATTERIES AT TIME OF INCIDENT" (left, 9 V red) **and** "BLUE POD BATTERIES…" (right, 27 V red) — both pods, battery state | CSB | 7 | 46.2s | 021, 032, 035, 037, 038, 040, 082 |
| csb-015.jpg | Blind shear ram top view, 6 panels: centered vs buckled drillpipe × open/mid-way/closed, red BOP-wall circles | CSB | 6 | 49.5s | 010, 011, 020, 061, 088, 089 |
| rig.jpg | Deepwater Horizon burning, firefighting vessels spraying water, navy pillarbox bars (≈25% of frame) | Wikimedia | 5 | 37.2s | 004, 007, 019, 034, 077 |
| csb-013.jpg | Full 4-panel figure: miswiring in yellow/blue pod (top row) + batteries at time of incident (bottom row). Content ≈42% of frame width — all labels tiny | CSB | 4 | 23.6s | 001, 003, 039, 101 |
| csb-006.jpg | BOP control panel photos: full panel (left, labels unreadable) + close-up of LMRP connector / blind-shear-ram buttons (right) | CSB | 4 | 34.6s | 042, 043, 080, 097 |
| rig-fire-crop.jpg | Same rig-fire photo, tighter crop (flame column, vessels mostly cut out) | Wikimedia | 3 | 17.5s | 008, 041, 051 |
| csb-014-top.jpg | Flowchart top half: annular 9:43 pm → pipe ram 9:47 pm → WELL SEALED → buckling → EXPLOSION 9:49 pm → next box **cut off mid-sentence** ("…system activated minutes"). Content ≈24% of frame width | CSB | 3 | 11.0s | 016, 017, 018 |
| csb-013-top.jpg | Top half of csb-013: "MISWIRING IN YELLOW POD" (left, incorrectly-wired inset) **and** "MISWIRING IN BLUE POD" (right) — both pods, wiring state | CSB | 3 | 15.3s | 022, 044, 059 |
| csb-024.jpg | PETU (Portable Electronics Test Unit) diagram: test unit + hydraulic bottle → control pod SEM A/B digital computers | CSB | 3 | 11.6s | 031, 073, 094 |
| csb-003.jpg | Annular preventer cross-section: open / closed-with-pipe / closed-no-pipe. Content ≈23% of frame width | CSB | 2 | 11.8s | 006, 102 |
| csb-012-left.jpg | Photo of the actual as-found solenoid connector, gloved hands, handwritten pin numbers, wires exiting right | CSB | 2 | 9.5s | 048, 054 |
| csb-004.jpg | Ram preventer top view: open / closed-no-pipe / closed-with-pipe (red pipe circle) | CSB | 2 | 4.4s | 058, 079 |
| satellite.jpg | NASA MODIS view of the Gulf oil slick off the Louisiana coast, navy pillarbox | NASA | 2 | 11.1s | 090, 092 |
| csb-012-right.jpg | Diagram of correct connector wiring: pins 1+3 white, 2+4 black, labelled 1-2-3-4 | CSB | 1 | 5.8s | 047 |
| csb-012.jpg | Both halves together: as-found photo (left) + correct-wiring diagram (right) | CSB | 1 | 9.5s | 056 |
| csb-009.jpg | Single control pod diagram: 9 V + 27 V batteries → SEM A/B computers → solenoid coil with field lines | CSB | 1 | 2.8s | 057 |
| csb-025.jpg | AMF test-logic diagram: TEST 1 / TEST 2, power+comms vs hydraulic pressure red/green, "AMF should NOT fire / should fire" | CSB | 1 | 3.4s | 063 |
| satellite-crop.jpg | Same MODIS slick image, tighter crop | NASA | 1 | 1.8s | 096 |

Family totals (same original, different crops): csb-013 family **14 shots /
85.1 s**, rig family 8 / 54.7 s, csb-012 family 4 / 24.8 s, satellite
family 3 / 12.9 s. Only 16 underlying originals for 95 shots.

Unused in `project/public/img/` (22 files): csb-000 (rig fire, alternate
crop), csb-002-top/bottom, csb-005 (BOP component table), csb-008-top/bottom,
csb-010 (pressure/time graph), csb-014 + csb-014-bottom, csb-015-left/right,
csb-016 (drillpipe buckling CFD), csb-017/018/022/026 (regulatory/hazard
tables), csb-020 (fault tree), csb-021 (verification wheel), csb-023 (email
table — the right visual for E01_071), quote-bg-04/05/06. Several of these
are exactly the variety the episode is missing; the tables among them are
subject to the same no-raw-table rule as csb-011.

## 3. Defects

### 3a. Mislabeled source credits (6 shots)

`fix_shots.py` rewrote every `shot-*.jpg` image but never updated the
`credit` field, so credits describe the *previous* asset assignment:

| Shot | Image actually shown | Credit in shotlist | Correct credit |
|---|---|---|---|
| E01_008 (42.6s, 13.2s) | rig-fire-crop.jpg | Source: U.S. Chemical Safety Board | Wikimedia Commons · Public domain |
| E01_041 (217.2s) | rig-fire-crop.jpg | Source: U.S. Chemical Safety Board | Wikimedia Commons · Public domain |
| E01_051 (269.7s) | rig-fire-crop.jpg | Source: U.S. Chemical Safety Board | Wikimedia Commons · Public domain |
| E01_090 (462.7s, 8.6s) | satellite.jpg | Source: U.S. Chemical Safety Board | NASA/GSFC MODIS · Public domain |
| E01_096 (490.7s) | satellite-crop.jpg | Source: U.S. Chemical Safety Board | NASA/GSFC MODIS · Public domain |
| E01_094 (486.4s) | csb-024.jpg (PETU diagram) | NASA/GSFC MODIS · Public domain | Source: U.S. Chemical Safety Board |

E01_090 is visible in `check-contact.jpg` (bottom right): satellite slick,
caption "11 MEN DIED THAT NIGHT", credit "Source: U.S. Chemical Safety
Board" — wrong on screen. All other 89 credits match their image.

### 3b. csb-013 halves used on the wrong axis (10 shots)

`fix_shots.py` maps "blue pod → csb-013-bottom" and "yellow pod →
csb-013-top", as if top/bottom were the two pods. They are not: top =
*miswiring* in both pods, bottom = *batteries* in both pods; yellow/blue is
the left/right axis. Consequences: E01_021 "The blue pod had no battery
left" and E01_040/E01_038 (27 V) at least land on the battery half, but
E01_032 (blue-pod wiring traced), E01_035 (blue pod false signal),
E01_037, E01_082 (conclusion) show the battery half for wiring lines;
E01_022 (yellow pod battery), E01_044, and E01_059 (9-volt battery drained,
NumberCard "2 DEGREES C") show the miswiring half for battery lines. Every
one of these frames also shows the *other* pod at equal size, so the
narrated pod is never isolated. Fix is left/right quadrant crops of
csb-013, which do not exist yet in `img/`.

### 3c. Rule-order pre-emptions and keyword false positives

Beyond csb-011 (§1), first-match-wins ordering misfires on:

- E01_010 (55.8s, 10.2s): "stack of them — annular preventers… pipe rams…
  blind shear ram" → csb-015 (buckled-pipe figure) because the blind-shear
  rule precedes the stack rule; csb-002/csb-002-top is the stack visual.
  The buckled configuration is also shown ~6 minutes before buckling is
  narrated (E01_088).
- E01_020 (106.8s, 9.4s): deadman sequence line → csb-015 again (trailing
  "close the blind shear ram"), pre-empting the deadman rule.
- E01_068 (347.6s): rebuild-procedure line → csb-008 (solenoid) because
  "coil" precedes "procedure"; defensible image, wrong reason.
- E01_077 (395.9s, 9.4s): weekly-test line → rig.jpg because "crew" is in
  the rig-fire rule; burning rig under a test-logging line.
- E01_080 (411.3s): whole-system test line → csb-006 control panel because
  "silently" hits the diagnostics rule before the test rule.
- E01_087 (446.6s): "shear ram likely did fire" → csb-007 fallback;
  "April 20" does not match the "April 20, 2010" rig rule.
- E01_090 (462.7s): satellite because the line ends "Eleven men died" —
  the deaths beat and the 85-days beat (E01_092) share one image
  back-to-back for 11.1 s.
- E01_097 (492.5s): connector/battery/test-regime summary → csb-006
  control panel because "health check" hits the diagnostics rule.
- E01_063 (325.8s): exemplar-valve line → csb-025, but csb-025 depicts AMF
  test logic (power/hydraulics), not an exemplar valve; the caption in the
  table's last column is the only exemplar reference and it is on csb-011.

### 3d. Fallback filler (22 shots)

No rule matched; image is `fallback[i % 10]` rotation, i.e. arbitrary.
Worst mismatches: E01_008 (BOP introduction, 13.2 s over rig fire — the
machine being introduced is never shown), E01_051 "The valve stayed
closed" over rig fire, E01_041 "One backup brain was already dead" over
rig fire, E01_096 "No unknown material" over satellite slick, E01_006
"well being sealed" over annular-preventer diagram, E01_102 Challenger
EndCard backed by csb-003 annular diagram, E01_002 "That is the short
version" / E01_014 "No signal from the surface" / E01_045 / E01_055 /
E01_086 / E01_098 generic diagram wallpaper. Full list: E01_002, 006, 008,
014, 015, 025, 031, 041, 045, 051, 055, 057, 058, 073, 079, 086, 087, 094,
096, 098, 099, 102.

### 3e. Recycled / fake variety

- Counts vs the 2–3× cap: csb-011 15×, csb-007 11×, csb-002 10×, csb-008
  8×, csb-013-bottom 7×, csb-015 6×, rig 5×. 13 consecutive same-source
  runs (longest screen time: E01_042–043 csb-006, 21.0 s; E01_010–011
  csb-015, 20.6 s).
- The `shot-*.jpg` "unique" files are center-crops at z = 0.96/0.975/0.99
  of the same source: of 102 shot files on disk only 50 are byte-distinct,
  and e.g. shot-012/025/053/065/087 are the identical csb-007 frame. This
  defeats any duplicate-detection that hashes files instead of sources.
- E01_054 ("second solenoid 3A, miswired the same way") reuses the exact
  as-found Y103 photo from E01_048 — presented as a different valve.

### 3f. Cropped / unreadable diagrams

- csb-014-top: bottom flowchart box is cut mid-sentence in the asset
  itself ("…AMF/deadman system activated minutes" — rest missing), shown
  3× (E01_016–018); the three timeline beats all show the identical full
  flowchart, no highlight moves to 9:43 vs 9:47.
- Pillarboxed tall diagrams (content width in the 1920×1080 frame):
  csb-003 23%, csb-014-top 24%, csb-008 30%, csb-002 36%, csb-013 42%,
  csb-009 43%, csb-007 48%. At those sizes the labels (ram names, SEM,
  voltages) are not readable on a phone, and PhotoFull/KineticStatement
  caption plates sit over the diagram center (see `check-contact.jpg` top
  left / `stills-contact.jpg` "TWO BACKUP BRAINS" over csb-013).
- csb-011 in the rendered still (`stills-contact.jpg`, E01_069) is zoomed
  so the right-hand "CSB Sponsored Testing" column is cut off at the frame
  edge — the asset itself is whole; the template crop is not `contain`.
- csb-006 left panel: ~100 button labels, none legible; only the right
  close-up reads. csb-002 pod/ram labels and csb-013 quadrant labels are
  marginal at full frame, illegible under caption plates.
- rig.jpg / satellite.jpg carry baked-in navy pillarbox bars (content
  75% / 73% of width; crops 70% / 64%) — dead frame area on every use.
- `stills-contact.jpg` is stale (2026-12-23 23:30, pre-`fix_shots`): it
  shows csb-022 hazard table and a MoneyFlow pods chart that are not in the
  current shotlist. `check-contact.jpg` (2026-12-24 02:29) matches current
  mapping. Do not review against stills-contact.
- Orphan files: shot-005/009/013/033/072/091/095.jpg remain in `img/` for
  shot IDs E01_005/009/013/033/072/091/095 that no longer exist in the
  shotlist (95 shots, IDs run to E01_102).

## 4. Priority fixes (for the rebuild, not done here)

1. Remove csb-011 from all 15 shots; replace the investigation-testing
   beat with a clean Remotion timeline/callout card; give E01_029 (Y103),
   E01_071 (csb-023 email content as a card), E01_093, E01_100
   (connector, csb-012) their real visuals.
2. Fix the 6 credit fields (§3a) and make credit derive from the asset,
   not from a stale shotlist field.
3. Re-crop csb-013 by quadrant (yellow-left / blue-right ×
   miswiring-top / batteries-bottom) and remap the 10 half-shots.
4. Kill the keyword-rule assignment: hand-map shots to assets (22 fallback
   + §3c pre-emptions), enforce ≤3 uses per original and 25–35 distinct
   visuals — the unused pool (csb-005/010/016/020/021/023, csb-002-top,
   csb-015-left/right, csb-000) plus Remotion diagrams covers most gaps.
5. `fit: contain` for wide/tall diagrams; re-crop csb-014 so no box is
   cut mid-sentence; drop baked-in pillarbox by cropping rig/satellite
   to 16:9.
