# E02 eye + loudness fix3 (2026-12-25, run 51852363248)

Join gate failure (chunks all success, final.mp4 sha256
5b527d5c3a4b03154110591293c06c357160e3ba8792ba7937bac5d6e913ad2d):
final_gates FAIL (2) eye_framing only —
E02_067 end face top 0.018 eye 0.060; E02_089 start top 0.030
eye 0.115 (margins 0.04/0.06). Loudness advisory -17.52 LUFS
(band -15.5..-14.5), small_speaker FAIL advisory (spec ratio
-13.83 vs owner REL -21 rule; bed not raised), unexpected_text
INCOMPLETE advisory, determinism FAIL advisory (E02_098-101
still mismatch). check_render PASS, sync PASS, counter_film PASS.

Sweep-the-class: YuNet detector (score>=0.5) over all 312
integrate stills. Only real faces with top <0.04: 067/089.
Next real faces: E02_068 top 0.090, E02_013 top 0.097 (>2x
margin, untouched). E02_031 top<0 is a false face on ice pipes
(score 0.55, no human; passed final film, untouched).

Fix (gates/shotlist.json = project/src/shotlist.json, data.json):
- E02_067 focal y 0.2595 -> 0.02 (background man's head was
  cropped by cover objectPosition; head now top 0.085-0.092,
  eye 0.127-0.136 at start/mid/end gate sampling).
- E02_089 camera tyFrom -9.6 -> -2.0, tyTo -4.0 -> 0 (white-coat
  man's head pushed past top edge; now top 0.109-0.177,
  eye 0.198-0.249). Stills viewed: heads fully in frame,
  statement/caption plates clear of faces.

Audio (integrate regressed pass4 mono-loudness fix): master was
stereo -14.5 LUFS, final film mono bake measured -17.52.
Narration +0.5 dB + limiter 0.76 (attack 1, release 50),
bed -0.25 dB, master = narration dual-mono full amplitude + bed
+ limiter 0.76. Measured: narration -15.00 LUFS TP -1.42,
bed -35.72 TP -19.39, REL -20.72 dB (owner -21 +/-1),
master stereo -12.05 LUFS TP -1.59, master mono (final-film
mix) -15.07 LUFS TP -1.60 — inside -15.5..-14.5 band, TP <= -1.0.
Timing unchanged; TTS journal appended loudness3 OK+ACCEPTED
(narration sha256 8e682fb2...). Master sha256 de244a40...,
bed sha256 06d4f909...

Preflight: still_preflight.py --source production exit 0,
record e1785510... (shotlist 0ab388d7..., data 7cce02f8...,
manifest 57cbf641... copied to gates/manifest.json); core
layers PASS (validator/layout/geometry/word-sync/assembly/
window-gates/stills-pack/band-fit/face-overlap/face-stage/
zoom-framing/chart-plate-margin/audio-denylist); endcard +
spec-parity advisory FAIL unchanged class.

Package: render-inputs-e02-fix3.zip 421.3 MB, 239 entries,
sha256 ebea274e15f00a71077c314dda59f80e8bb653bbf5353fdfbb4bc8892ef971be,
tag inputs-e02-20261225-ebea274e, chunk_frames 900.
