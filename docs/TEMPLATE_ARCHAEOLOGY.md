> Historical audit record (2027-01-01, owner order Phase A). Not instructions: active rules are docs/RULES.md; the revived component lives in TOOLCHAIN/FROZEN_FORMAT_V1/src/templates/storytelling/.

# Template archaeology — Blueprint Error visual templates (2027-01-01)

This audit was read-only and ran before any code change (owner order 2027-01-01, Phase A). It covered:

- `git log --all --stat` and `git log --all --diff-filter=D --name-only` across the main branch, the `episode/e10-fiu-bridge-rebuild` branch and all 49 tags.
- `git grep` over every tag and remote ref for template, card, map, diagram, timeline and highlight names.
- The full history of `src/templates.tsx` and `src/contracts.json`: each revision's `TEMPLATES` keys were parsed, with adds and removes diffed.
- Template counts from every shotlist in every ref: the Blueprint Error episodes E01–E10 on main, the E10 Render #3 shotlist at 710fbe02, and the Time And Ledger packets E8–E26 plus the lab packets on archive tags.

The Tier-1 judgment is measured against LEMMiNO, Vox and ColdFusion. It asks four things: does the template move with purpose, is the type set well, does it carry information or decorate, and how generic does it read. Three standing constraints hold throughout:

- S06: no AI-generated real people, places or documents.
- S23: documents appear as a typeset QuoteCard with an excerpt, never as atmosphere images.
- No generic metaphors.

## What the history shows

Remotion template code has only ever lived in one file, `TOOLCHAIN/FROZEN_FORMAT_V1/src/templates.tsx`. It is the only `.tsx`/`.jsx` file in the history of any ref.

- **Registry names never removed.** No template name was ever deleted from `TEMPLATES` or `contracts.json`. The only removal was the same-day revert of AnimatedLineChart: `3915cafa` reverted it, then `40d882c0` re-added it.
- **How templates were retired instead.**
  - **Supersession.** `SUPERSEDED_TEMPLATES` maps eight originals to their "2" successors from episode 14, a Time And Ledger numbering that was kept.
  - **Bans.** `BARCHART_BAN_FROM_EPISODE = 2`.
  - **Disuse.** Some templates are still registered but no Blueprint Error episode casts them.
- **The pre-frozen kit.** Before the frozen format came the Premium Dark 3D kit (v4.2, WebGL). It existed only as documentation: `EPISODE_SKELETON/STYLE_KIT.md` and its README. Its `src/cinema/` and `type.tsx` code was never committed to this repository.
  - Added: `41a456ca` (2026-11-04, under `TOOLCHAIN/RULES/reference/production/`).
  - Moved to `docs/archive/TOOLCHAIN-RULES/`, then deleted: `a7f2bdbe` (2026-12-12, "simplify round2 batch A").
  - The text survives at tags such as `archive/branch-episode-e12-2026-12-12`.
- **Never existed.** Email cards, tweet cards, headline cards and dossiers do not exist in any ref, as code or as docs. E10 typed its emails through QuoteCard with `quote.origin` set to `document`.

## Template usage by episode (Blueprint Error, main + E10 Render #3)

| Template | E01 | E02 | E03 | E04 | E05 | E06 | E07 | E08 | E09 | E10 main | E10 r3 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AreaCompare | | | 3 | 10 | | | | 4 | 3 | 11 | |
| DocPage | | 8 | 4 | 13 | 5 | 10 | 7 | 5 | 8 | | |
| DualLineChart2 | | | | 1 | | | | | | | |
| HeroObject | | | | | | | | | | | 4 |
| LineChart | | | 1 | | | | | | | | |
| MapShot | 1 | 3 | 4 | 1 | | | | 1 | | | |
| MoneyFlow2 | | | 1 | | | | | | | | |
| ShareDonut2 | | | 3 | 3 | 2 | 1 | | 2 | 2 | 3 | 1 |
| SlopeChart2 | | | 6 | 1 | | | | | | | |
| TimeBreakdown2 | | | 8 | | | | | | | | |
| TimelineChart2 | 1 | | | | | | | | | | |
| UnitGrid2 | | | 3 | 6 | | | | | | 2 | |
| WaterfallChart2 | | | 4 | 2 | 2 | 1 | 1 | | | 1 | 1 |

PhotoFull, PhotoCard, QuoteCard, NumberCard2, KineticStatement and EndCard are used in every episode.

## Archaeology table

| # | Template | Path | Added | Removed / status | Episodes that used it | Tier-1 judgment | Verdict |
|---|---|---|---|---|---|---|---|
| 1 | MoneyFlow | `src/templates.tsx` ChartShot + `src/layout.mjs` buildMoneyFlow | `ee9ed4c9` 2026-11-21 (v1.4 Remocn port) | Superseded by MoneyFlow2 from ep 14 (`af3218c2` 2026-12-04); still registered, never cast in BE | KB E8 Panic 1792, E9 1971 Gold Window, lab-screen | A stock Sankey whose ribbon length does not encode value. It reads as a Remocn widget, not an argument. | DISCARD (MoneyFlow2 is the fixed form) |
| 2 | DualLineChart | same | `05151004` 2026-11-25 | Superseded by DualLineChart2 (`81d4578a`) | KB lab-v29, lab-screen | Two static lines with colliding labels, a generic dashboard look. | DISCARD (successor) |
| 3 | TimelineChart | same | `ee9ed4c9` | Superseded by TimelineChart2 (`72f50558`) | KB lab-screen | A tick-mark timeline on a chart plate. Neat, but dates with no event drama. | DISCARD (successor) |
| 4 | ShareDonut | same | `ee9ed4c9` | Superseded by ShareDonut2 (`1eca5412`) | KB lab-screen | A pie donut, the most overused share visual on YouTube. | DISCARD (successor) |
| 5 | UnitGrid | same | `ee9ed4c9` | Superseded by UnitGrid2 (`e5a87063`) | KB lab-screen | A waffle that is left-pinned in 16:9, with a cramped readout. | DISCARD (successor) |
| 6 | SlopeChart | same | `ee9ed4c9` | Superseded by SlopeChart2 (`987fa6e3`) | KB E9, lab-screen | A slope drawn between categories as well as times; flat lines slipped through. | DISCARD (successor) |
| 7 | TimeBreakdown | same | `ee9ed4c9` | Superseded by TimeBreakdown2 (`bf23e256`) | KB lab-screen | A stacked time bar; reads as a spreadsheet. | DISCARD (successor) |
| 8 | WaterfallChart | same | `ee9ed4c9` | Superseded by WaterfallChart2 (`58fb71fa`) | KB lab-screen | A finance bridge chart with competent motion but accounting-slide typography. | DISCARD (successor) |
| 9 | NumberCard | `src/templates.tsx` NumberCard | `1e838b45` 2026-11-21 (the first eight templates) | Superseded by NumberCard2 (`cd883ce9`, the R8-F4 root fix) | BE E01 visual-rebuild (archived branch); KB E8–E13, E10 Silver Thursday, lab-v29 | The stepped counter read as a broken counter to the owner. NumberCard2 counts continuously. | DISCARD (successor) |
| 10 | BarChart | ChartShot | `ee9ed4c9` | Banned from E13 (`40d882c0` 2026-12-03); moved to E2 in the BE era reset (`6e10f1ae` 2026-12-25); registered but refused | KB E8, E9, E11, E12, E24, E25, E26 | A plain bar chart, the most generic information visual there is. | DISCARD |
| 11 | AnimatedLineChart | ChartShot + `src/animated-line-chart.mjs` | `8f407e28` 2026-12-03, reverted `3915cafa`, re-added `40d882c0` | Registered; **unused on main** (no BE episode) | KB E13, E17, E18, E19, E22 | A draw-on single line with broadcast ticks. Its motion is ColdFusion-grade, but it adds to chart load. | DISCARD from the port (stays registered, counts to the new 25 % cap) |
| 12 | LineChart | ChartShot | `ee9ed4c9` | Registered; used once (E03), unused since | BE E03; KB E8–E11, E10 Silver Thursday | A static line; AnimatedLineChart does the same job with motion. | DISCARD from the port (stays registered) |
| 13 | TimelineChart2 | ChartShot | `72f50558` 2026-12-04 | Registered, capped at 3 per episode; unused since E01 | BE E01; KB E14, E15, E21, E22 | A chart-plate timeline, clean but charty. A story timeline wants event moments, not ticks. | DISCARD from the port (stays registered) |
| 14 | MoneyFlow2 / DualLineChart2 / TimeBreakdown2 | ChartShot | `af3218c2` / `81d4578a` / `bf23e256` 2026-12-04 | Registered; unused since E03/E04 | BE E03 (MoneyFlow2, TimeBreakdown2), E04 (DualLineChart2); KB E14 | Sound successors, but finance-shaped. There is no structural-failure story for them to carry. | DISCARD from the port (stays registered) |
| 15 | source_chip (`ChipEl`) | `src/templates.tsx` ChipEl + layout QuoteCard | `f7f77bb0` 2026-12-30 (S23 amendment) | Replaced from E10 by `source_excerpt` (`6516d71c` 2027-01-01); code kept for sealed episodes | None on main | A thumbnail scan in the corner: illegible, and the owner called it noise. | DISCARD |
| 16 | Premium Dark 3D `CinemaShot` + WebGL props (Coin, Vault, Factory, Ship, Building, Tank, Pipe, **Document** …) | docs only: `EPISODE_SKELETON/STYLE_KIT.md` | `41a456ca` 2026-11-04 | Archived, then deleted `a7f2bdbe` 2026-12-12; code never committed | None in BE (pre-frozen era) | Glossy 3D props read as generic metaphors ("a coin for money"). The Document prop is a generated document (S06). | DISCARD |
| 17 | `GeoMap` (polygons + route + markers) | docs only | `41a456ca` | deleted `a7f2bdbe` | None | Plausible, but generated geography with no source. MapShot already draws real map assets with registered paths. | DISCARD (MapShot covers it) |
| 18 | `TimelineRail` | docs only | `41a456ca` | deleted `a7f2bdbe` | None | A 3D rail; duplicates TimelineChart2 (reuse ladder). | DISCARD |
| 19 | `TitleSlam` | docs only | `41a456ca` | deleted `a7f2bdbe` | None | A trailer slam with sheen, the most generic YouTube intro move. | DISCARD |
| 20 | `KineticNumber` (slot-reel numerals) | docs only | `41a456ca` | deleted `a7f2bdbe` | None | Slot reels are stepped motion, which the owner rejected (pilot -03). NumberCard2 counts continuously. | DISCARD |
| 21 | `LowerThird` / `SourceTag` / `AnchorLabel` / `Caption` | docs only | `41a456ca` | deleted `a7f2bdbe` | None | Covered by the credit element, the excerpt citation and chart labels. | DISCARD |
| 22 | `SplitPanel` | docs only | `41a456ca` | deleted `a7f2bdbe` | None | A two-up panel with no code to revive. QuoteCard + excerpt (the record) beside HeroObject (the mechanism) already carries "said vs happened". | DISCARD (re-propose as a new design if wanted) |
| 23 | `LedgerCard` | docs only | `41a456ca` | deleted `a7f2bdbe` | None | A finance-channel artifact; Time And Ledger's LivingLedger replaces it there. | DISCARD |
| 24 | `TerminalBlock` | docs only | `41a456ca` | deleted `a7f2bdbe` | None | Green-screen "hacker" text, a cliché. | DISCARD |
| 25 | **`HighlightSweep`** | docs only ("2D evidence moments, only inside a shot overlay") | `41a456ca` | deleted `a7f2bdbe` | None | The one idea that answers a live defect: a mark sweeping across the words being quoted, typographic and evidence-first (LEMMiNO/Vox document treatment). The original was a region placed by hand. | **REVIVE**, as the text-locked `TextLockedHighlight` (storytelling registry) |
| 26 | Remotion map-technique references (Mapbox / MapTiler / Cesium) | docs only: `reference/production/skills/remotion-best-practices/remotion-maps/` | `41a456ca` era | deleted `a7f2bdbe` | None | Network tiles at render time break determinism, and the techniques are not templates. | DISCARD |
| 27 | Email / tweet / headline cards, dossier | — | never existed in any ref | — | — | Faking UI chrome for real emails would manufacture documents (S06). The typeset QuoteCard with an excerpt is the channel's form (S23). | N/A (not revived) |
| 28 | Flow diagram (event layer: `DiagramNodeEl` / `DiagramEdgeEl`) | `src/templates.tsx` EventLayer | `aacec428` / `ee79c777` 2026-12-13 (scene-as-event) | **Live** on main (not archived) | E01–E10 (up to 135 diagram props in E10) | A live mechanism diagram. Kept as-is; out of scope. | (live — no action) |
| 29 | Annotated document (DocPage band + `DiagramLift`) | `src/templates.tsx` DocPage / DiagramLift | `1e838b45` / `aacec428` | **Live** | E02–E09 DocPage | Live. Its band is line-locked today; the Render #3 mirror text-locks it from E11. | (live — text-lock applied) |

## REVIVE: how `HighlightSweep` came back

It is revived as `TextLockedHighlight` in `src/templates/storytelling/`:

- **Modernized onto the contract.** It uses the theme tokens from `theme.ts`. `HIGHLIGHT_FILL` is `BP_AMBER` at 34 % alpha, so the WARM UNIFIED grade is unchanged. It runs on the 1920x1080 at 30 fps frame with the 64 px title-safe constant.
- **The sweep.** It runs on the format's baked spring (`motion.ts` `EASE.spring`).
- **Text-locked, not hand-placed.** `layout.mjs` derives the exact character spans of the quoted substring (`text-lock.mjs` `textLockSpans`, one exact occurrence or refuse). The renderer splits the line at those spans, so the browser lays out the highlighted characters itself and the mark cannot drift off the words.
- **The scan twin.** `textLockBand` / `tools/text_lock.py derive_band` builds the band from OCR word boxes.
- **Registered only through the existing route.** It is rendered by the already-registered `QuoteCard`, driven by `source_excerpt.highlight`, and judged by `validate_shotlist.check_text_locked_highlights` from Episode 11. No template name was added, and cadence is unchanged.
