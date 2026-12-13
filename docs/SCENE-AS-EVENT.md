# Scene as event — the motion layer over FROZEN FORMAT v1 templates

Status: implemented as a planning/guard layer, executed proof green
(23/23 checks on the E21 petrodollar fixture, 12/12 negative cases).
The SVG renderer is diagnostic only — production frames still render
through the frozen templates; wiring planScene output into the render
path is the next step, not claimed here.
Scope: add-only. No template, layout, contract, validator or gate was edited.

## The rule

A scene is an event, not a slide. Every scene must be able to answer: *what
changed at this moment, and which element of the frame shows the change?* The
motion layer below enforces that by deriving every added element from the
event, and by refusing a scene that cannot show its change without overlapping
something.

## Reuse map (nothing new is invented)

| Capability | Vehicle (existing template) | What the layer adds |
|---|---|---|
| document-to-diagram | `MoneyFlow2` (source page: `DocPage`) | parses the document into nodes/links and emits the `flow` payload the template already declares |
| 2.5D parallax | `PhotoFull`, `PhotoCard`, `DocPage`, `MapShot`, `QuoteCard` | depth on the plate; offsets driven by the frozen baked spring in `src/camera.mjs` |
| animated SVG icons | any template (`props.icons`) | a fixed 8-icon stroke set, drawn with `pathLength=1` + dash offset, bound to the event time |
| number comparison | `NumberCard2` (partner `SlopeChart2`) | the from-value and the **computed** delta/percentage in a side rail |
| camera / transitions | `DocPage` `camera_move` (contracts v2.4) | the same record shape extended to `PhotoFull`/`MapShot`, plus the seam between events |
| no overlap | every scene | foreground boxes are reserved and audited; a box that fits nowhere raises instead of moving quietly |

## The six capabilities, as rules

1. **document-to-diagram.** `parseDocument` reads headings, bullets and stated
   relations (`A -> B`, `A leads to B`, `A funds B`, `A becomes B`). A document
   that states no relation is refused with `E_DIAGRAM_NO_RELATIONS` — the
   builder falls back to a `DocPage` move rather than inventing edges. Ranks are
   longest-path from the roots (cycle-safe), columns are one rank each, node
   width is capped so labels wrap instead of widening the column.
2. **2.5D parallax.** Plates carry `depth`; offset is
   `cam.cx * 240 * depth`, scale is `1 + (z - 1) * depth`. Progress comes from
   `springTable()` / `springAt()` in `src/camera.mjs`, so the motion is the
   already-baked, deterministic spring — not a second easing.
3. **Animated SVG icons.** Eight stroke icons in one 24x24 grammar, drawn with
   `pathLength="1"` and `stroke-dashoffset = 1 - progress`: one animator covers
   the whole set, and draw windows are clamped inside the scene.
4. **Number comparison.** `compareNumbers({a, b, unit})` computes delta,
   percentage, ratio and direction. A caller cannot supply a delta — a supplied
   one would be a claim, not a calculation. A zero baseline returns
   `pct: null` with the reason, and a flat comparison carrying a rising arrow is
   a violation.
5. **Camera / transitions.** `cameraPlan()` lands every move inside the shot
   (`land_s >= 0.6 s`, hold `>= 0.55 s`), and `pull-out` starts from a framed
   view instead of pulling out of nothing. Transitions: `cut`, `crossfade`,
   `whip`, `wipe`, `match-cut`; `match-cut` requires a document on the outgoing
   scene, and two crossfades in a row are refused.
6. **No overlap.** Foreground boxes (text, numbers, icons, diagram nodes, bounded
   panels) are pairwise checked with a 24 px gap (36 px text-to-text) at every
   frame. Full-bleed plates are plates, not collision bodies — the frozen layout
   dims them for exactly this reason.

## Guard codes

`E_OVERLAP`, `E_OUT_OF_FRAME`, `E_TEXT_DEPTH`, `E_LAYOUT_UNFIT`,
`E_TITLE_OVERFLOW`, `E_ICON_COUNT`, `E_ICON_WINDOW`, `E_ICON_UNKNOWN`,
`E_DIAGRAM_NO_RELATIONS`, `E_DIAGRAM_UNFIT`, `E_DIAGRAM_OVERLAP`,
`E_DIAGRAM_OUTSIDE`, `E_DIAGRAM_VEHICLE`, `E_NUMBER_DRIFT`,
`E_NUMBER_CONTRADICTION`, `E_NUMBER_UNFIT`, `E_UNIT_MISMATCH`,
`E_CAMERA_MOVE`, `E_CAMERA_WINDOW`, `E_CAMERA_HOLD`, `E_CAMERA_TRAVEL`,
`E_CAMERA_VEHICLE`, `E_MATCHCUT_UNMOTIVATED`, `E_DOUBLE_CROSSFADE`,
`E_ADJACENT_MOVE`, `E_SEQUENCE_GAP`, `E_CONTRACT_PROPS`, `E_DURATION`.

## API

```js
import { planSequence, planScene, parseDocument, layoutDiagram, toMoneyFlowProps,
         compareNumbers, cameraPlan, cameraStateAt, parallaxTransform,
         iconStateAt, auditScene, auditSequence } from "./scene-as-event.mjs";

const { scenes, audit } = planSequence({ shots, rotate_doc_moves: true });
```

`planScene(shot)` returns `{ scene_id, template, event, layers[], panel, camera,
transition, diagram, numbers, icons, guard }` — the scene graph the renderer
consumes, plus the guard ruling for that scene.

## Executed proof

```
node tools/scene_as_event_proof.mjs out          # 23/23 checks, exit 0
python3 tools/scene_as_event_negative_tests.py   # 12/12 refused, exit 0
```

Measured on the proof fixture (E21 petrodollar loop, 5 scenes, 26 s):
23/23 checks, minimum foreground gap 28 px across 782 sampled frames,
diagram 4 nodes / 3 links, 4 icons drawn to completion, delta `+$8.75` /
`+301.7%` computed from $2.90 to $11.65 (exact cents preserved), DocPage
move `pan-v` with a `match-cut` into the diagram. Template names and
required props are derived from `src/contracts.mjs`, not copied.

## Extending it

A new capability follows the same ladder the repository already uses: find the
template that can already carry it, add the modifier, then extend the edge grid
and contracts **first** if the envelope widens. Nothing in this layer may widen
a template's input envelope on its own.

## Hero diagrams in the render path (E21, 2026-12-13)

`props.diagram` with a `layout` (`loop` | `chain` | `dials` | `web`)
is the premium diagram extension, painted by the frozen templates
themselves (layout.mjs geometry + templates.tsx EventLayer; QuoteCard
now paints the event layer too). Hosts: PhotoFull, PhotoCard,
KineticStatement, QuoteCard — layout refuses diagram/icons on
templates that do not paint the event layer. Without `layout`, the
legacy DocPage diagram shape is unchanged.

Shape: `{layout, title?, nodes:[{text, sub?, icon?, value?,
valueText?, claim?}], edges:[{from, to, at?, fray?}], steps:[...],
out?}` — steps/edge beats are shot-local seconds (word-anchored by
the episode spec). Glass nodes (gradient, gold border, shadow,
backdrop blur) carry measured title/sub/value text elements and an
icon slot; edges are cubic beziers with glow, a travelling pulse and
an arrowhead; a `fray` beat dashes and dims the edge; dials are
qualitative (arc + needle, no number asserted). A node value must
carry `valueText` and a `claim` binding — invented numbers are
refused at layout. Clearance: icon/text containment inside its node
is legal; curved edges are judged by sampled-path assertion, never
rectangle overlap (layout.mjs assertEventClearance, mirrored in
tools/event_overlap.py). The motion checklist counts hero-diagram
shots as motion/data-viz. First use: E21 S9 loop, S31 chain,
S74 dials, S78 web.
