# Storytelling registry

Shared contract and revived storytelling components for the Blueprint Error
frozen format (owner order 2027-01-01). The selection came from the template
history audit in `docs/TEMPLATE_ARCHAEOLOGY.md`. That doc lists every removed,
archived or unused visual template, gives a Tier-1 judgment for each, and
marks it REVIVE or DISCARD.

## Files

| File | What it holds |
|---|---|
| `contract.ts` | The one frame (1920x1080 at 30 fps) and the title-safe rectangle. The rectangle uses the format's existing 64 px constant, `global.safe_margin_px_at_1080` in `limits.json`, computed exactly as `layout.mjs` `baseEnv` does. It re-exports the theme tokens from `../../theme.ts`, plus the shared prop types. It defines no colour. `HIGHLIGHT_FILL` is `BP_AMBER` at 34 % alpha. |
| `motion.ts` | Shared spring and easing presets (`EASE.linear/spring/drift/smooth`, `SPRING.sweep/reveal/exit`, `progressAt`). They are built on the format's baked critically damped spring (`../../camera.mjs`). Every preset is monotone and lands exactly on 1, so data never overshoots. |
| `text-lock.mjs` | Text-locked highlight derivation. `textLockSpans` finds the one exact occurrence of the quoted substring in a typeset excerpt. `textLockBand` finds the OCR word boxes that spell the quote on a scan. Each one refuses rather than guesses. Its Python twin is `tools/text_lock.py`, and `tools/storytelling_render3_tests.py` pins their parity. |
| `TextLockedHighlight.tsx` | **REVIVE** of the Premium Dark 3D kit's `HighlightSweep`. The line is split at the exact character spans, and only those characters carry the marker. The marker sweeps on `EASE.spring`. |
| `story-geometry.mjs` | The ONE geometry of the storytelling shot templates (owner orders 2027-01-01): every box and wrapped line of `DossierCastGrid` / `PrimaryArtifactCard` / `FlowNetworkDiagram` / `MapLocationZoom` / `CodeSpecTerminal`, measured with the format's font metrics. `layout.mjs` instantiates it (injected measurer) for layout, registration and the painted-text law; the components paint exactly those boxes. Also the pure helpers: `findPhraseRange`, `resolveCue` / `cueEmphasis`, `initialsOf`, `monogramShadeIndex`. Types in `story-geometry.d.mts`. |
| `story-palette.ts` | The components' palette: WARM UNIFIED tokens from `../../theme.ts` plus `alpha()` tints of them; the one per-repository file (the channel crimson). |
| `DossierCastGrid.tsx` | Registered shot template `DossierCastGrid`: a people / cast breakdown (2..5 members, grid or sequential, timed spotlight cues). Portrait optional; omitted or failing to load, a deterministic monogram (the `<Img onError>` state flip releases delayRender). |
| `PrimaryArtifactCard.tsx` | Registered shot template `PrimaryArtifactCard`: tweet / email / headline / court_filing, the artifact's exact words with a never-guessed phrase highlight swept across line wraps. |
| `FlowNetworkDiagram.tsx` | Registered shot template `FlowNetworkDiagram` (second set, 2027-01-01): who-to-whom flow between 3..6 named parties (money, approvals, a load path); edges draw one by one, one `broken` edge stops short with a crimson X and its warning. Pure helpers `flowTimeline` / `flowActiveNode`. |
| `MapLocationZoom.tsx` | Registered shot template `MapLocationZoom`: the canonical locator / zoom map of the storytelling family — embedded Natural Earth 1:110m vector geography (no tiles, no package), a camera that flies and zooms between 1..3 stops (`mapCameraAt`, pure), a date / caption card per held stop. `MapShot` stays registered for sealed episodes. |
| `CodeSpecTerminal.tsx` | Registered shot template `CodeSpecTerminal`: a real, cited code / spec / standard / log excerpt in EB Garamond at the 36 px floor (no monospace face in the format), the spoken token marked as an exact `match` on its line (never guessed), optional annotation. Pure helpers `tokenizeCode` / `codeRows` / `findCodeMatch` / `codeScrollAt`. |
| `index.ts` | The registry: one `export` line per component, so parallel PRs do not conflict. |

## Registering a component

A storytelling component is never a new shot template by itself. It reaches
the screen only through the existing route:

1. A template in `src/templates.tsx` `TEMPLATES` renders it.
2. That template's envelope is in `src/contracts.json` and `src/limits.json`.
3. `tools/validate_shotlist.py` judges the props that drive it, with an era
   constant (`*_FROM_EPISODE`) so closed episodes are never re-judged.
4. The component has a test in `tools/storytelling_render3_tests.py`, and that
   suite runs in CI.
5. It is added to `index.ts` as one line.

`TextLockedHighlight` is rendered by the registered `QuoteCard` when a
`source_excerpt.highlight` is the exact quoted substring. No template name was
added, and cadence is unchanged.

`tools/sync_library.py` vendors `src/` recursively, so this folder ships with
the host bundle. `layout.mjs` imports `text-lock.mjs` and `templates.tsx`
imports `index.ts`.

`DossierCastGrid` and `PrimaryArtifactCard` (2027-01-01) are the first
components registered as shot templates of their own, by the same route:
`TEMPLATES` painters, `contracts.json` / `limits.json` envelopes,
`validate_shotlist.check_story_template`, golden props + edge-grid cases,
`tools/storytelling_templates_tests.py` and
`tools/storytelling_templates_smoke.mjs` in CI.

`FlowNetworkDiagram`, `MapLocationZoom` and `CodeSpecTerminal` (second
owner order 2027-01-01) follow the same route; `templates.tsx` imports
each of them by file. All five require `props.source` (RULES S06: the
on-screen citation of a real record).
