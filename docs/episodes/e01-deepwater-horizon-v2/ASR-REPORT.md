# Blueprint Error E1 v2 — Audio / ASR Report

Status: DONE 2026-12-24. Narration + music master built, all checks PASS.
No push/upload. Scripts: `audio/align_v2.py`, `audio/build_audio.py`,
metrics `audio/metrics.json`.

## TTS raw + defects found and removed

- Charon two-part raw: `voice-part1-raw.wav` 290.882 s (803 words),
  `voice-part2-raw.wav` 285.492 s (793 words), 24 kHz mono.
- **PROMPT LEAK in both raw parts**: first 20 ASR words of each part are the
  TTS instruction read aloud ("Read the following documentary narration
  aloud in an investigative, conversational tone, measured pace, clear
  enunciation. Read only the narration text."). Removed by trimming in the
  silence gap before narration onset: part 1 cut at raw 10.50 s ("On"
  onset ~10.70 s), part 2 cut at raw 9.80 s ("That" onset ~10.00 s).
  **Zero prompt leak in delivered narration** — first words "On April 20,
  2010, the Deepwater Horizon exploded…", seam first part-2 words "That
  afternoon, April 20, …".
- **Tail burst artifact**: last ~0.20 s of both raw parts is an identical
  loud DC/clipping burst (peak 1.00, |mean| up to 0.35). Trimmed: part 1
  ends raw 290.63 s, part 2 ends raw 285.26 s, 30 ms fade-out.
- Trimmed: `voice-part1-trim.wav` 280.13 s, `voice-part2-trim.wav`
  275.46 s. First active window 0.20 s, last active 280.10 / 275.45 s.

## Seam match (trimmed parts)

- Loudness: part 1 −18.51 LUFS (TP −1.13), part 2 −18.55 LUFS (TP −0.94);
  active-window RMS −17.75 vs −17.67 dB. Applied −0.10 dB to part 2.
- Pitch (autocorr F0, voiced frames): median 114.6 vs 110.6 Hz
  (3.6 %, ~0.6 semitone), geomean 118.7 vs 113.5 Hz; spectral centroid
  median 1309 vs 1357 Hz. Within natural variation — **no pitch shift**
  (would degrade more than it fixes); reviewers to confirm seam by ear.
- Join: `narration.wav` mono 48 kHz, **559.09 s (9:19)** =
  280.13 + **2.5 s inserted silence bridge** (chapter point, S058→S059;
  speech-to-speech gap ≈2.72 s, part 2 starts 282.63 s, first word
  282.85 s) + 275.46 + 1.0 s tail pad. Longest silence in narration is
  exactly the bridge (280.15–282.80 s). Narration −18.59 LUFS, peak 0.886.

## Groq Whisper alignment + ASR verification

- `whisper-large-v3`, verbose_json, word timestamps, per part
  (`align-part1.json` 826 words, `align-part2.json` 808 words, incl. the
  20 leak words each). After leak trim: **1,594 ASR words** with offsets
  in `asr-words.json` / `words.json` (part 2 offset +282.63−9.80 s).
- Vs locked script (1,596 words / 1,613 normalized tokens):
  - Raw-normalized WER **2.85 %** (S30 D8 I8), coverage **97.64 %** —
    almost all number formatting (27/9/87/11/17/24, "1 400") and compound
    splits (drill pipe, dead man).
  - Equivalence-normalized WER **0.25 %** (S4 D0 I0), coverage **99.75 %**.
  - Only 4 genuine deviations, flag for external reviewers:
    "a defect"→"the defect", "tube"→"tubed", "push"→"pushed",
    final "Challenger."→"challenging." (ASR mishear or TTS
    mispronunciation — check by ear at 557.7 s).
- Cues: `narration-map.csv` (117 sentences S001–S117, beat = chapter from
  shotlist plan) → repo `make_cues.py`: **117 spans, 0 incomplete**
  (`cues.json`, `captions.srt`). Seam cues S058 277.25–280.19,
  S059 282.85–288.21.

## Music bed + mix

- Filtered bank only; banned Hostile Planet / CAVERNS never used.
  `music_bed.py --episode E01 --bank audio/music-bank-filtered --no-fetch
  --build-bed bed.wav --duration 559.09`: single segment
  **EBB-Density-and-Time.mp3** (sha256 107b34b0…), take 559.09 s
  (`bed-record.json`, bed sha256 2098925e…). `bed.wav` stereo 44.1 kHz.
- Mix: bed downmixed mono, constant gain **−13.37 dB** (iterated against
  REL measured on the delivered mix), `bed-mixed.wav` = bed stem as mixed.
- Mastering: peak limiter `alimiter=limit=0.40` → loudnorm
  `I=-14.5:TP=-1.5:LRA=11`. Plain loudnorm undershot to −16.4…−15.8 LUFS
  under the TP ceiling on this speech crest; pre-limiting lands
  **`audio-master.wav` −14.72 LUFS, TP −1.49 dBTP**, mono 48 kHz, 559.09 s.
- **small_speaker_check PASS** (`small-speaker.json`): REL on mix
  **−13.81 dB** (approved −13.83 ±1.0), band loss −2.12 dB, mono loss
  0.0, L/R corr 1.0, 88 gaps ≥0.7 s, recovery frac 1.0.
- `review-audio.mp3`: mono 64 kbps, 48 kHz, 559.09 s, from audio-master.

## Deliverables (all in `audio/`)

`narration.wav`, `audio-master.wav`, `review-audio.mp3`, `bed.wav`,
`bed-mixed.wav`, `bed-record.json`, `cues.json`, `captions.srt`,
`asr-words.json`, `words.json`, `narration-map.csv`, `align-part{1,2}.json`,
`voice-part{1,2}-trim.wav`, `small-speaker.json`, `metrics.json`.
