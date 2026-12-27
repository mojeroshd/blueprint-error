# E3 Silver Bridge — fact check (Stage 1 research)

Repo base: `mojeroshd/blueprint-error` main `e5271cd9` (Phase 2 merged, PR #14).
Primary source: NTSB Highway Accident Report **NTSB-HAR-71-1**, *Collapse of
U.S. 35 Highway Bridge, Point Pleasant, West Virginia, December 15, 1967*
(adopted 16 Dec 1970; determination issued 6 Apr 1971 per WVDOT),
https://www.ntsb.gov/investigations/AccidentReports/Reports/HAR7101.pdf
Official summary page: https://www.ntsb.gov/investigations/Pages/80267.aspx

**Access gap (honest):** the scanned HAR7101.pdf fetched with no extractable
text in this session, so printed-page numbers below are only where a
secondary source explicitly cited them; everything else is quoted from the
NTSB's own summary page / WVDOT / FHWA official pages. Before shotlist/render,
re-verify each QuoteCard against the PDF scan page image (DocPage zoom) —
do not print a page number on screen until seen on the scan.

## The two numbers the parent asked to verify

### 1. "Inspected 9 days before" — TRUE date, WRONG noun
- West Virginia Department of Transportation (official history,
  https://transportation.wv.gov/silver-bridge): inspections noted 1959, 1963,
  1964; after a 1965 inspection ~$30,000 of recommended repairs completed;
  **two more inspections in summer 1967**, "with a final visit by the
  Commission's area maintenance engineer on **December 6**."
- Dec 6 → Dec 15 = **9 days**. But WVDOT calls Dec 6 a *visit* by the area
  maintenance engineer, not a full inspection. Script must say "visited nine
  days before; inspected twice that summer" — never "passed inspection nine
  days before." The paradox survives intact and is stronger told honestly.

### 2. "40% design load" — WRONG as stated; exact figure is 41% of design *live* load
- NTSB figure as reported in multiple report-derived sources: at collapse the
  bridge carried **only 41% of its design live load** (traffic load), and had
  carried greater loads before. "About 40%" is the rounded popular version.
- It is **not** 41% of total design load: most of the force in the eyebars was
  the bridge's own dead weight. Report-derived stress figures (secondary
  math from HAR-71-1 inputs, flag for page verification): dead-load stress in
  eyebar 330 ≈ 36,000 psi; traffic stress at collapse ≈ 4,900 psi (≈88%/12%).
- **Title adjusted accordingly:** *Silver Bridge Fell at 41% Load — One Hidden
  Crack* (48 chars). Thumbnail: **NO BACKUP** (unchanged, 2 words, complements
  title). Script always says "41 percent of the traffic load it was designed
  for," never "41% of its design load" unqualified.

## Verified claims used in script

| # | Claim | Verdict / source |
|---|---|---|
| 1 | Collapse ~5 p.m. EST, 15 Dec 1967, U.S. 35, Point Pleasant WV–Kanauga OH | CONFIRMED — NTSB summary page |
| 2 | 46 died, 9 injured; 37 vehicles on bridge, 31 fell (24 river, 7 Ohio shore); no pedestrians | CONFIRMED — NTSB summary. NOTE: WVDOT page says 32 vehicles; use NTSB 31, flag discrepancy, never mix |
| 3 | Initial failure: cleavage fracture, lower limb of eye of **eyebar 330** (north bar, north chain, Ohio side span) at **joint C13N**, first chain joint west of Ohio tower | CONFIRMED — NTSB summary, verbatim |
| 4 | Then ductile fracture upper limb; sister **eyebar 33** slipped off C13N pin; north chain separated; collapse moved eastward; 700-ft center + two 380-ft side spans + towers down in **about 1 minute** | CONFIRMED — NTSB summary. WVDOT eyewitness version: gunshot-like noise, "folding like a deck of cards" in <20 s for suspended portion — attribute as eyewitness, don't state both as one fact |
| 5 | Cause verbatim: flaw developed "over the 40-year life of the structure as the result of the joint action of stress corrosion and corrosion fatigue" | CONFIRMED — NTSB summary / HAR-71-1 cause |
| 6 | Contributing: in 1927 stress corrosion/corrosion fatigue not known in these materials under rural exposure; flaw location "inaccessible to visual inspection"; undetectable by any known method "without disassembly of the eyebar joint" | CONFIRMED — NTSB summary (note NTSB page typo "state of the are"; quote from report scan before on-screen use) |
| 7 | Only **two eyebars per link** — listed by NTSB among contributing elements; once 330 fractured, total chain failure "inevitable" (WVDOT quoting report) | CONFIRMED — NTSB conclusions via secondary quotation; verify page on scan |
| 8 | Crack size ~1/8 in (NBS lab: semicircular crack ~1/8-in radius, smaller ~1/16-in beside it, inside pinhole surface); FHWA rounds to 0.1 in / 2.5 mm deep | CONFIRMED range — script says "about an eighth of an inch"; NBS Fig. 7, printed p. 33 (secondary citation) |
| 9 | Opened Memorial Day 30 May 1928; aluminum paint → "Silver Bridge"; designed J.E. Greiner Company; built Gallia County Ohio River Bridge Co. with U.S. Steel's American Bridge Company subcontractor; original design wire cables, eyebar chain bid as cheaper alternate | CONFIRMED — WVDOT official history |
| 10 | Each link: pair of 2×12-in bars, 45–55 ft long, 11-in-diameter pins; chains = top chord of Warren stiffening truss; towers on rockers | CONFIRMED — WVDOT. (Some secondary sources say 11.5-in pins; use WVDOT 11-in) |
| 11 | Heat-treated carbon steel: ultimate 105,000 psi, elastic limit 75,000 psi, max working stress 50,000 psi | CONFIRMED — period/design sources via PSU + Structure Magazine |
| 12 | Pittsburgh Three Sisters eyebar bridges used alternating 8–9 eyebars per link (redundancy contrast) | Secondary (Structure Magazine) — verify before on-screen number card |
| 13 | Inspection history + Dec 6 visit (see above); state took over from private owner (1941 per secondary; WVDOT: private 1928–1941, then State Road Commission) | CONFIRMED — WVDOT |
| 14 | Twin bridge at St. Marys closed Dec 18 1967 (three days after collapse), reopened Feb 26 1968, closed again Dec 30 1968, permanent Jun 18 1969, demolished 1971 | CORRECTED 2026-12-26 pre-review: WVDOT "temporary closure" is loose; exact dates per WV Dept of Highways history / historical marker — script must not say "immediately" |
| 15 | Federal-Aid Highway Act signed 23 Aug 1968 by President Lyndon B. Johnson; §26 ordered national bridge inspection standards | CONFIRMED — FHWA official history |
| 16 | NBIS regulation enacted 27 Apr 1971; inspection at least every 2 years; first National Bridge Inventory followed | CONFIRMED — FHWA |
| 17 | FHWA Administrator Lowell K. Bridwell headed President Johnson's Task Force on Bridge Safety; NTSB + USDOT both began operations 1 Apr 1967 (months before collapse) | CONFIRMED — FHWA |
| 18 | Silver Memorial Bridge opened 15 Dec 1969, exactly 2 years after collapse, downstream near Henderson WV | CONFIRMED — Ohio History Connection / multiple |
| 19 | Mothman sightings began Nov 1966, ~13 months before collapse; no official record links them | Secondary — script keeps to one dismissive line, no date claim stronger than "the year before" |

## Verbatim QuoteCard candidates (credit exactly as shown)
1. NTSB cause: "a cleavage fracture in the lower limb of the eye of eyebar 330
   at joint C13N of the north eyebar suspension chain in the Ohio side span"
   — NTSB-HAR-71-1. (DocPage zoom on cause page; confirm printed page on scan.)
2. "The location of the flaw was inaccessible to visual inspection." — NTSB.
3. "…could not have been detected by any inspection method known… without
   disassembly of the eyebar joint." — NTSB contributing cause.
4. Eyewitness via WVDOT: "folding like a deck of cards" — credit
   "eyewitnesses, via West Virginia Department of Transportation," NOT a named
   individual.
5. FHWA: defect "0.1 inches (2.5 mm) deep" — FHWA NBIS history page.

## Do-not-say list
- "Inspected/passed inspection 9 days before" (it was a maintenance-engineer visit).
- "40% of design load" (41% of design **live/traffic** load; dead load dominated).
- "32 vehicles fell" mixed with NTSB counts (WVDOT vs NTSB discrepancy; pick NTSB).
- Any victim/survivor named or pictured without verified identity (E2 lesson).
- Mothman as cause/foreshadowing presented as fact.
- Printed HAR-71-1 page numbers on screen until read off the scan itself.

## Competitor note (for parent, not script)
Several Dec-2026 YouTube videos already use the ~40% / hidden-crack / no-backup
angle verbatim. Differentiation here: exact 41% + honest Dec-6-visit framing +
inspection-paradox spine (system worked as designed; flaw was uninspectable),
not overload debunk alone.
