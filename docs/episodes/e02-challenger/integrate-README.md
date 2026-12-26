# E02 Challenger — integrate + render (2026-12-25)

Visual fix (shotlist/pool/pad images) + audio fix (560.233s master,
seam first word 305.199s, REL -20.96 dB, master -14.5 LUFS) integrated:

- Shotlist/cues/data retimed to new words.json: boundary = first-word
  onset - 0.15s; seam shot 302.510-305.049 (2.539s); total 560.233s /
  16807 frames @30fps. Word-synced reveals recomputed (E02_061 quote,
  E02_091 value/label). Text-hold sweep: out extended where retiming
  shrank D6 hold (E02_024/071/092 class).
- Sealed alignment regenerated (narration_alignment.py build, PASS
  verify): asr sha256 6c1e4cb9..., alignment eb8a3d4b...
- gates/audio-master.wav = project/public/audio-master.wav = new master
  d336ead1...; TTS journal appended OK+ACCEPTED narration stem c5c8d0c0...
- Face/zoom sweep: authored navy mattes (2400x1200, *-matte2.jpg) for
  face-overlap/zoom-framing failures, statement zones moved
  (E02_063/069/083/087 lower), focal moved along visually-free axis
  just outside recorded face, no_face adjudications for diagram/chart/
  patch/lightning/document backings viewed 2026-12-25.
  Margins E02_090/101/103 min face top >=0.19, eye >=0.24 (need
  0.04/0.06); E02_093 no face (booster).
- still_preflight --source production exit 0: validator/layout/
  geometry/word-sync/assembly/window-gates/stills-pack/band-fit/
  face-overlap/face-stage/zoom-framing/chart-plate-margin/
  audio-denylist PASS; endcard + spec-parity advisory FAIL unchanged.
  Record sha256 32dd8ab8..., shotlist 57a112ed..., manifest cddd5c20...
- package_render_inputs official zip: render-inputs-e02-integrate.zip
  421.6 MB, 239 entries, sha256
  171d20f9e3cebb4f6cc514c7fae8cdd2180359218a9785ab5e44d4979f4876da
  (includes *-pad.jpg and *-matte2.jpg assets, gates stems/m4a/stills).
- Render dispatched on episode/e02-challenger with inputs_tag
  inputs-e02-20261225-171d20f9, chunk_frames 900 (not parts).
  render.yml parts edit stays on episode branch, never merged to main.
