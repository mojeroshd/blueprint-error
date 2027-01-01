# Scene as event — the live motion layer

One engine only: `TOOLCHAIN/FROZEN_FORMAT_V1/src/events.mjs`, consumed by
`layout.mjs` (geometry/validation/no-overlap) and `templates.tsx` (paint).
The former planning/diagnostic layer (`scene-as-event.mjs`, SVG proof) was
deleted 2026-12-14 (system audit): two incompatible engines, one orphaned
from rendering, is how motion stayed off screen. Do not rebuild a parallel
planner; extend `events.mjs` and the frozen templates.

## The rule

A scene is an event, not a slide: what changed at this moment, and which
element shows the change? Owner orders 2026-12-13 (RULES S23/S24):
commercial motion graphics always, animated SVG where it explains
(floating icons deleted 2026-12-14 — decoration, not motion),
creative data visualization, 2.5D depth, camera movement, transitions,
cinematic typography; no decorative images; abstract lines get diagrams.

## Event props (all optional, shot-local seconds)

- `props.icons` — DELETED (owner 2026-12-14): floating icons are
  decoration, not motion; layout and the validator reject the prop.
  Icons survive only inside diagram nodes (`nodes[].icon`).
- `props.diagram` `{nodes, steps, edges, layout}` — document/claim becomes
  an animated diagram; nodes land on spoken words.
- `props.compare` `{items:[{label, value, text, at}], delta?, mode?}` —
  number comparison; the delta is computed and verified at layout
  (`verifyCompareDelta`): a stated percent/multiplier/absolute difference
  contradicting first-to-last arithmetic refuses.
- `props.parallax` `{layers:[{file, depth}], move?, amount?}` — 2.5D
  differential layer motion on the frozen spring.
- `props.camera_path` `{keys:[{at, scale, x, y, blur?}]}` — keyframed
  push/pan/rack; `props.faces` keeps plates off faces.
- `shot.transition_in` `{kind: dissolve|push|wipe, dur_s, dir?}` —
  continuity transition carrying the object across the cut.

Beats (`at`) are seconds or `{word: i}` against `props.words` from the
sealed narration alignment.

Pacing gate (owner 2026-12-30, hard from Episode 10;
`validate_shotlist.check_visual_pacing`): a **visual event** is a shot
start or a meaningful in-shot beat — a qualified diagram's `at`,
`steps[]` and `edges[].at`, a real compare's `items[].at` and
`delta.at`, and a HeroObject's `chart.stages[].at` (cross_section
load/stress/crack/failure) or `chart.entries[].at` (ledger)
(`in_shot_event_beats`). No gap between consecutive visual
events may exceed 6.0 s from 0:00 to the end of the last non-EndCard
shot (the silent EndCard is exempt). Camera moves (`props.camera`,
`camera_path` keys, `parallax`) and text reveals are motion, not
events, and never reset the gap. The opening shot starts at 0:00 and
carries an event beat before 5.0 s or is an animated data template
(not a slideshow); a static photo with only a camera move never opens
the film. A shot without event props lays out and paints
exactly as before. Overlap is refused at layout, never silently moved;
proof suite: `tools/event_overlap_negative_tests.py` (CI).

## Ready-template inventory and selection (2026-12-14)

Every template in `contracts.json` / `templates.tsx` TEMPLATES is
listed exactly once below; `tools/template_motion_tests.py` (CI)
fails if a template is added, removed or renamed without this
table, if a kept template loses its golden sample, or if the
slideshow cap stops blocking. That is the anti-sidelining wire:
a ready template cannot silently disappear from selection, and
the scene station's `scenes_built` evidence carries the
per-template counts (`asset_mix.template_motion` in the
still_preflight record). Counts are shots in the E19/E20/E21
shotlists (read from their episode branches).

Selection rule: pick by the line's job, from this table, before
defaulting to KineticStatement. Abstract line -> diagram/chart/
map/number comparison; named person/place/document/object ->
its real image; a quote only when the words themselves are the
evidence. Decorative images are banned (RULES S23). For every
open episode from E2 the validator refuses a shotlist whose slideshow
shots (KineticStatement/QuoteCard/static NumberCard with no qualifying event —
see `asset_mix.template_motion`, the one motion definition; a two-box,
dials, or under-connected diagram is slideshow, not motion, and
floating icons never qualify) exceed 40% of non-EndCard
shots (predecessor-channel E19/E20/E21 measured 62%/61%/51%).

## Retention visual rules (owner, 2026-12-25)

The scene half of the five retention upgrades (narration half:
docs/STORY_FORMAT.md, "Retention upgrades"), for every episode from E2:

- **First 30 seconds:** every shot is 6 s or shorter; the opening
  picture is the paradox or the human decision, never a title-card
  date or casualty count.
- **Just-in-time hardware:** a mechanical cutaway (The Machine) is
  30–45 s, placed at the moment its part fails in the live timeline —
  never a multi-minute parts block after the hook.
- **`DocPage` for schematics and memos (before Episode 10; from E10
  memos are QuoteCard + source chip and schematics are rebuilt in
  code):** 3–5 `DocPage` shots per
  episode for dense engineering diagrams, schematics and official
  memos, each pushing in 1.5–2.0× (limits.json
  `docpage_min_end_zoom`/`docpage_max_end_zoom`) with a highlight band
  on the exact valve, part or line the narration names — never a
  static `PhotoFull` PNG panned across.
- **Named humans and real words:** 1–2 verbatim `QuoteCard`s per
  episode from real participants, transcripts or memos, credited; a
  portrait or organization `PhotoCard` names who the line is about.
- **No matte walls:** a dimmed real photo (`asset`) backs at least 80%
  of `NumberCard2` and `KineticStatement` shots; zero image-free text
  slides in The Break.
- **Diagram variety:** at most 4 three-node `chain` diagrams per
  episode; vary `layout` (`loop`, `web`) and reach for `MoneyFlow2`,
  `UnitGrid2`, `TimelineChart2` and the other ready templates where
  they fit the line's job.
- **`NumberCard2` discipline:** at most ~5 per episode, each a real
  quantitative magnitude with its unit — never a word ("NEITHER") on
  a number card.
- **No echo captions:** on-screen text never repeats the narration
  verbatim; it adds the label, number or document line the voice does
  not say.
- **Climax and chapters:** 2–3.5 s cuts through the climax; each
  chapter opens with a `shot.transition_in` (small vocabulary: cut,
  dissolve for time/place, wipe for mechanism direction).
- **Tight ending:** the wrap-up after the climax — one crisp
  accountability Ledger card plus the verdict and next-failure hook —
  is 20 s or less.

These rules are owner production rules checked in the director pass
(docs/skills/scene-director/SKILL.md) and the single-reviewer review (Gemini web `Neon`);
where the validator already measures a share (slideshow cap,
same-template run), that machine check also applies.

| Template | Class | E19 | E20 | E21 | Use when |
|---|---|---:|---:|---:|---|
| PhotoFull | kept-used | 0 | 0 | 2 | named place/object fills the frame, camera move |
| PhotoCard | kept-used | 6 | 8 | 2 | named person/place + name card |
| DocPage | kept-used | 4 | 1 | 0 | before Episode 10 only: document/schematic/memo is the evidence; 3–5 per episode, 1.5–2.0× push-in + highlight band (from E10 refused: QuoteCard + `props.source_chip`) |
| MapShot | kept-unused | 0 | 0 | 0 | geography/route movement on a period map (a raster map asset; for a locator / zoom map new shotlists prefer MapLocationZoom) |
| NumberCard | kept-unused | 0 | 0 | 0 | static number, or count whose sweep fits its plate |
| NumberCard2 | successor-used | 20 | 27 | 11 | real magnitude with comparison anchor; ~5 max, dimmed photo backing |
| QuoteCard | kept-used | 4 | 2 | 1 | verbatim words from the record; 1–2 per episode (slideshow unless event); from E10 also every document quote, typeset, with a small `props.source_chip {file, citation}` |
| KineticStatement | kept-used | 49 | 54 | 55 | claim text only with a qualifying event, else slideshow; dimmed photo backing |
| EndCard | kept-used | 1 | 1 | 1 | next-episode question, once |
| LineChart | kept-used | 0 | 0 | 2 | one series over time |
| AnimatedLineChart | kept-used | 2 | 0 | 0 | series drawn on its spoken beats |
| HeroObject | kept-unused | 0 | 0 | 0 | the episode's hero object, 2.5D: a structural cross-section walking load -> stress -> crack -> failure, or a Living Ledger whose claim-bound entries flow between accounts |
| DossierCastGrid | kept-unused | 0 | 0 | 0 | a people / cast breakdown: 2..5 named people (the inner circle, the board, the defendants), each with role, one key fact and an optional status badge; archival portrait optional (monogram fallback); timed spotlight cues walk the narration from person to person |
| PrimaryArtifactCard | kept-unused | 0 | 0 | 0 | a primary artifact shown verbatim: a tweet/post, an email, a newspaper headline, or a court / engineering filing, with the spoken phrase highlighted on the artifact's exact words (never guessed) |
| FlowNetworkDiagram | kept-unused | 0 | 0 | 0 | who-to-whom flow between 3..6 named parties: money or customer funds, a decision / approval chain, a load path through a structure, a network; edges draw one by one, the landed node is spotlit, one `broken` edge can stop short with a crimson X and its warning |
| MapLocationZoom | kept-unused | 0 | 0 | 0 | the canonical locator / zoom map: 1..3 real places on embedded vector geography, the camera flies and zooms from region to city (street overlays optional), each held stop with a date / caption card |
| CodeSpecTerminal | kept-unused | 0 | 0 | 0 | a real, cited code line, config flag, database record, spec / standard clause or terminal log shown verbatim, the spoken token marked on its exact line (never guessed), optional annotation |
| AreaCompare | kept-unused | 0 | 0 | 0 | two magnitudes as areas (promised vs present) |
| MoneyFlow2 | successor-unused | 0 | 0 | 0 | money flowing between named parties (Sankey) |
| DualLineChart2 | successor-unused | 0 | 0 | 0 | two series diverging/converging |
| WaterfallChart2 | successor-unused | 0 | 0 | 0 | step-by-step build-up/draw-down of a total |
| SlopeChart2 | successor-unused | 0 | 0 | 0 | before/after change per named item |
| ShareDonut2 | successor-unused | 0 | 0 | 0 | shares of one whole |
| TimeBreakdown2 | successor-unused | 0 | 0 | 0 | how a period/total splits over time |
| UnitGrid2 | successor-used | 0 | 0 | 2 | x-of-100 style proportion in units |
| TimelineChart2 | successor-used | 0 | 0 | 5 | dated events on a timeline |
| BarChart | banned | 0 | 0 | 0 | never from E13 (flat slabs, no comparison) |
| MoneyFlow | superseded | 0 | 0 | 0 | never from E14; use MoneyFlow2 |
| DualLineChart | superseded | 0 | 0 | 0 | never from E14; use DualLineChart2 |
| WaterfallChart | superseded | 0 | 0 | 0 | never from E14; use WaterfallChart2 |
| SlopeChart | superseded | 0 | 0 | 0 | never from E14; use SlopeChart2 |
| ShareDonut | superseded | 0 | 0 | 0 | never from E14; use ShareDonut2 |
| TimeBreakdown | superseded | 0 | 0 | 0 | never from E14; use TimeBreakdown2 |
| UnitGrid | superseded | 0 | 0 | 0 | never from E14; use UnitGrid2 |
| TimelineChart | superseded | 0 | 0 | 0 | never from E14; use TimelineChart2 |

Kept templates: 26 (17 kept + 9 successors); banned 1,
superseded 8 — 35 total (HeroObject 2026-12-30; DossierCastGrid and
PrimaryArtifactCard 2027-01-01; FlowNetworkDiagram, MapLocationZoom
and CodeSpecTerminal 2027-01-01). No kept template is deleted: the
unused ones (MapShot, NumberCard, AreaCompare, MoneyFlow2,
DualLineChart2, WaterfallChart2, SlopeChart2, ShareDonut2,
TimeBreakdown2, HeroObject, DossierCastGrid, PrimaryArtifactCard,
FlowNetworkDiagram, MapLocationZoom, CodeSpecTerminal) each render from their golden sample (layout
proof in CI; successors share their original's golden props
under the successor name, the edge-grid contract) and are
selection-listed above. Banned/superseded names stay in the
library only so sealed pre-ban packets replay; the validator
refuses them at/after their ban episode.

## Hero diagrams in the render path (E21, 2026-12-13)

`props.diagram` with a `layout` (`loop` | `chain` | `web`; `dials` deleted 2026-12-14, 2-node diagrams refused — at least 3 connected nodes)
is the premium diagram extension, painted by the frozen templates
themselves (layout.mjs geometry + templates.tsx EventLayer; QuoteCard
now paints the event layer too). Hosts: PhotoFull, PhotoCard,
KineticStatement, QuoteCard — layout refuses diagrams on
templates that do not paint the event layer. Without `layout`, the
legacy DocPage diagram shape is unchanged.

Shape: `{layout, title?, nodes:[{text, sub?, icon?, value?,
valueText?, claim?}], edges:[{from, to, at?, fray?}], steps:[...],
out?}` — steps/edge beats are shot-local seconds (word-anchored by
the episode spec). Glass nodes (gradient, gold border, shadow,
backdrop blur) carry measured title/sub/value text elements and an
icon slot; edges are cubic beziers with glow, a travelling pulse and
an arrowhead; a `fray` beat dashes and dims the edge. A node value must
carry `valueText` and a `claim` binding — invented numbers are
refused at layout. Clearance: icon/text containment inside its node
is legal; curved edges are judged by sampled-path assertion, never
rectangle overlap (layout.mjs assertEventClearance, mirrored in
tools/event_overlap.py). The one motion gate (asset_mix) counts a
connected hero diagram as motion/data-viz. First use: E21 S9 loop,
S31 chain, S78 web (S74 dials is a deleted class, to be rebuilt).

## Storytelling templates (DossierCastGrid, PrimaryArtifactCard — owner order 2027-01-01)

Two self-painting structured graphics from the storytelling registry
(`src/templates/storytelling/`), registered as shot templates: no
shot `asset`, no free-text `credit` (the attribution line renders
from `props.source`; portrait credits go there too), no event props.
Cues are integer frames at 30 fps inside the shot. Layout computes
every box and wrapped line (`story-geometry.mjs`) and the component
paints exactly those, so the phone floors (36 px essential, 30 px
attribution), the 64 px safe margin and the fail-closed fit apply
as everywhere else; an over-long prop set refuses instead of
clipping — shorten the copy or (cast) switch `layout`.

- **`DossierCastGrid`** — pick it for a people / cast breakdown.
  `props = {title, kicker?, members: [{name, role, keyFact,
  photoSrc?, status?: {label, tone crimson|gold|neutral|cream}}]
  (2..5), layout?: grid|sequential, spotlight?: [{fromFrame,
  index|null}] (strictly increasing) | activeIndex?, holdFrames?,
  revealDelay?, staggerFrames?, source}`. `photoSrc` is a bare pool
  file name under `img/`; omitted or failing to load, the card
  paints a deterministic monogram (initials + a shade hashed from
  the name) and the render never waits on it. Grid for up to 4 with
  room; 5 cards are narrow (two-line badges) — use `sequential` for
  long copy. Spotlight a person on the beat the narration names
  them.
- **`PrimaryArtifactCard`** — pick it for a tweet, an email, a
  headline or a court / engineering filing shown as the evidence.
  `props = {variant tweet|email|headline|court_filing, text (the
  artifact's exact words), highlightPhrase?, highlightOccurrence?,
  highlightColor? gold|crimson, highlightStartFrame?,
  highlightDurationFrames?, <variant fields>, source}`. The phrase
  must occur in `text` (exact substring; a case-insensitive match is
  accepted and paints the artifact's own characters); a phrase that
  is not there refuses. Crimson for the damning line, gold for the
  neutral key line. Engineering filings (NTSB dockets, inspection
  reports) use `court_filing` with the agency in `court` and the
  docket in `caseNumber`.

Both count toward the 4 distinct animated templates; neither is a
motion/data-viz shot for the director's motion quota, and the
artifact card (a document card, like QuoteCard) does not satisfy the
animated-opening rule. Typed non-photo for the visual allowlist.

## Storytelling templates, second set (FlowNetworkDiagram, MapLocationZoom, CodeSpecTerminal — owner order 2027-01-01)

Three more self-painting structured graphics from
`src/templates/storytelling/`, registered on the same contract as
the cast and artifact cards: no shot `asset`, no free-text `credit`,
`props.source` REQUIRED (the on-screen citation, RULES S06), no
event props, integer frame cues at 30 fps inside the shot. Layout
measures every box and wrapped line (`story-geometry.mjs`) and the
component paints exactly those: 36 px essential text, 30 px source
line, 64 px safe margin, no label painted over another label, node,
pill or card (fail closed — shorten the copy).

- **`FlowNetworkDiagram`** — pick it when the line is about WHO
  passed WHAT to WHOM: money or customer funds moving between named
  parties, a decision / approval chain, a load path through a
  structure, a network of 3..6 entities where one link is the story.
  `props = {kicker?, title?, nodes: [{id, label, role?, icon?, tone?,
  x?, y?}] (3..6), edges: [{from, to, label?, value?, broken?,
  warning?, curve?, tone?}] (1..8), layout? auto|manual, startFrame?,
  stepFrames?, drawFrames?, revealNodes?, spotlight?: [{fromFrame,
  nodeId|null}], source}`. Time `stepFrames` so each edge lands on the
  word that names it; the last edge must finish inside the shot. Mark
  the link that failed `broken` with a one-sentence `warning`. For
  PROPORTIONAL amounts (how much of the whole went where) use
  MoneyFlow2; this diagram is for the chain, not the shares.
- **`MapLocationZoom`** — pick it for a located event, a move between
  places or a zoom from region to city: the canonical locator / zoom
  map of the storytelling family (it replaces the retired standalone
  `LocatorMap`). `props = {kicker?, stops: [{name, lon, lat, zoom?,
  date?, caption?, holdFrames?, pinTone?}] (1..3), introFrames?,
  travelFrames?, holdFrames?, showRoutes?, showBorders?, overlays?:
  [{kind road|river|border|area, points, label?}], source}`. Geography
  is embedded vector data (Natural Earth 1:110m, public domain) — no
  tiles, no network; street detail comes only from `overlays`. The
  whole timeline (intro + travel + hold per stop) must end inside the
  shot. New shotlists prefer it over `MapShot`; MapShot stays
  registered, untouched, for sealed episodes (no gate changed).
- **`CodeSpecTerminal`** — pick it when the evidence is a code line, a
  config flag, a database record, a spec / standard clause or a
  terminal log. `props = {kicker?, windowTitle, language, variant?
  editor|terminal|spec, code, firstLineNumber?, highlights?: [{line,
  fromFrame, toFrame?, match?, tone?, annotation?: {label?, title,
  body?}}], reveal?, startFrame?, lineRevealFrames?,
  maxVisibleLines?, source}`. `code` is the REAL excerpt, cited in
  `source` (RULES S06: never invented or "illustrative" code — the
  validator refuses a source or title that says so); `match` must be
  an exact substring of its line (never guessed); each line must fit
  the code column at 36 px in the bundled IBM Plex Mono (the one
  monospace face, CodeSpecTerminal only — owner 2027-01-01; about 36
  characters beside an annotation), so excerpt short lines.

Recipe cards, hero-diagram rules, the motion presets, beat-timed VO
cues (`edgeStarts`, `arriveFrames`, cued spotlights / highlights) and
the subtle-SFX rules for all five storytelling templates:
docs/storytelling-recipes.md.

All three count toward the distinct animated templates; none is a
motion/data-viz shot for the director's motion quota (gates
unchanged); CodeSpecTerminal, a document-like card, does not satisfy
the animated-opening rule. Typed non-photo for the visual allowlist.

## Hero Object template (HeroObject, owner order 2026-12-30)

`HeroObject` is the reusable hero-object template (chart scaffold
family; builder `src/hero-object.mjs`, contract + limits entries,
validator mirror, edge-grid cases, `tools/hero_object_tests.py`
in CI). One template, two kinds, chosen by `props.chart.kind`:

- `cross_section` — a 2.5D structural member (`member.profile`
  i_beam | box | slab | eyebar, drawn on its end face) walking a
  failure progression in canonical order: `load` (arrows press on
  the top face) -> `stress` (a heat field on the front face at
  `crack_at`) -> `crack` (climbs from the tension face) ->
  `failure` (the member splits and the far piece swings down
  about the crack hinge). 2..4 stages, any strictly increasing
  subset; a skipped crack rides the failure beat.
- `ledger` — the Living Ledger: an open 2.5D account book with
  2..4 account columns; each of 1..5 entries
  `{at, from, to, label, value, valueText, claim}` is written as a
  row on its own beat while a money-flow arc carries a pulse from
  the paying account to the receiving one, where its amount lands.
  No running balance: every figure on screen is a declared,
  claim-bound entry (a `balance` key is refused by name).

Shape: `props = {source, title?, chart: {kind, reveal, out, ...}}`.
Beats (`stage.at` / `entry.at`) are shot-local seconds inside
`chart.reveal`, strictly increasing, the last >= 0.3 s before the
reveal end; the completed object holds >= 1.5 s. A figure carries
value + valueText + claim together. This channel's primary kind:
`cross_section`.

**One hero member across the episode (owner 2026-12-30, Hero Object
PR #2).** The cross-section recurs: each appearance declares
`chart.section_id` (the member's identity) + `chart.stage` (1, 2,
3 ... in shot order). Stages reached in earlier appearances are
listed first with `carried: true` and no `at` — they stand complete
from the first frame (load arrows pressing, stress field hot, crack
at full length) — and each appearance adds at least one new stage
on its own beat, later in load -> stress -> crack -> failure than
anything carried. `validate_shotlist.check_hero_section_stages`
refuses a skipped stage number, a dropped or changed carried stage,
a carried stage no earlier appearance reached, a replayed earlier
phase (load/stress never step back, the crack never shortens), any
appearance after failure (terminal), and a changed member or
`crack_at`. #27's grammar has no unload phase, so there is no
documented unload to exempt. Carried stages are not pacing events;
each new stage is. Tests: `tools/hero_section_stages_tests.py`.
