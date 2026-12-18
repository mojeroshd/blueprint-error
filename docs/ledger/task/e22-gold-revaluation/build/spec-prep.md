# E22 final shotlist spec prep (2026-12-18)

Status: PARTIAL (spec authored + timing-validated; shotlist NOT
built — exact blockers below).

## Done
- `build/spec.py`: 67 shots, templates exactly per
  `build/shot-plan.md` (machine-checked 67/67, incl. S12/S25/S62
  PhotoCard, S59 DocPage from the pool gap closure), interface
  `build_spec(H) + DESIGN` per TOOLCHAIN `build_shotlist.py`,
  studied from E21 `build/spec.py` (680 lines).
- DESIGN maps every shot to cue spans: 96/96 cues touched exactly
  once, in order, no gaps; cue spans tile 0–473.21 s; S67 EndCard
  covers cue 96 (470.67) + 6.5 s hold = 479.71 s total
  (`build/build-spec.json` endcard_hold). Token splits cut cues at
  spoken-word onsets: S10/S11/S12 place names (c12), S14 Germany
  (c13), S34 seam at c43 "dollar", S49 c65 "paid", S51 c66 "and",
  S54 c69 "and", S60 c82 "and" (Treasury Secretary).
- Reveals bind to spoken words via `W_at` (builder acoustic-onset
  refinement over `runtime/e22/voice/narration-master.wav` /
  silences); every anchor word machine-checked present in its cue.
  Numbers reveal on the spoken value; no count from a fabricated
  zero anywhere (counting only between real values, currently
  unused). On-screen text = headline/number/name/question only.
  Plates low; eye/mouth protection rides pool-src `faces` ->
  `props.faces` in the builder (S1/S5/S31/S34/S57/S61 interiors,
  S53 Roosevelt, S60 Mnuchin).
- Asset ids = `pool-asset-assignment.json` file stems, 55/55
  distinct; pool-src must use these exact ids.

## Exact blockers to running build_shotlist
Executed 2026-12-18:
`build_shotlist.py --packet …/e22-gold-revaluation --scenes
runtime/e22/scenes --spec build/spec.py` ->
`FileNotFoundError: runtime/e22/scenes/asr-corrected.json`.
In order:
1. `scenes/asr-corrected.json` absent (build_corrected_asr.py from
   sealed voice ASR; scenes currently holds only cues.json +
   captions.srt).
2. `scenes/pool-src.json` absent (next failure after 1): needs the
   55 assigned files + licence/identity/narration_line/credit/
   content_class + measured faces/focals (spec FOCAL is a
   placeholder) + DocPage passage lines for band derivation.
3. MapShot contract requires a map base asset; plan assigned none.
   Spec references `map-usa-gold-locations` (S9),
   `map-world-five-countries` (S42), `map-europe-germany-italy`
   (S43) — 3 map bases to source/bind in pool (path points are
   placeholders until the map image is chosen).
4. S18 AnimatedLineChart: only two honest bound points today
   (1973 $42.22 statute C04, Dec 2026 $3,674 market C07). A real
   multi-point market series with per-point source must bind, or
   the beat is redesigned — never interpolate.
5. Short montage shots S9 1.2 s / S10 1.0 s / S11 0.7 s (place
   names spoken 62.02–64.98): below reading hold; director/pool
   stage must merge or accept name-only cards. Flagged, not hidden.
6. Series-catalogue queue reorder on main still owed before
   endcard_check (S67 NEXT: FORT KNOX), per pool-build-prep.md.

Next mechanical step once 1–3 land: run build_shotlist, then
validate_shotlist must PASS; fix findings in spec.py only.
