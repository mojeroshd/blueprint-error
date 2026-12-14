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
commercial motion graphics always, animated SVG/icons where they explain,
creative data visualization, 2.5D depth, camera movement, transitions,
cinematic typography; no decorative images; abstract lines get diagrams.

## Event props (all optional, shot-local seconds)

- `props.icons` `[{name, at, x, y, size?, label?, out?}]` — stroke icons
  drawn on their spoken beat (`events.mjs` ICONS).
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
sealed narration alignment. A shot without event props lays out and paints
exactly as before. Overlap is refused at layout, never silently moved;
proof suite: `tools/event_overlap_negative_tests.py` (CI).
