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
