# E22 narration record — 2026-12-18

Owner approved decoupling 2026-12-18 («تایید، همین الان اجرا کن»): narration dispatched
without waiting for the previous-episode 48h analytics seal. Analytics is advisory
pending (Studio first-48h values for E17 still to be read when available; never a gate).

- Text: narration.md sha256 2ab3c5dbeb992eef7e83fd49170acd81ac54e66d68f68b9bce5e4df0e1706b9c (d01535af)
- Route: voice_dispatch.py, gemini-3.8-flash-tts, Charon, style "Investigative, conversational", two parts, cap 10/part
- Part 1 main: 595 words, 219.61s, sha256 07f9ae4c9a2de838608251f86b48232518535460f967ef63a2b80c29d5900d5e, attempt 1 ACCEPTED
- Part 2 main: 738 words, 253.60s, sha256 760878a469f2603020162717c6ed115877a8cd611b5c417060796c18ebc85421, attempt 1 ACCEPTED
- Master (concat): 473.21s, sha256 eab874d655b817d62e9c1ee8d20be49fc385e89db803855042d5895f418a18a4
- Audio work dir: ~/workspace/studio-work/runtime/e22/voice/ (spec.json, tts-journal.jsonl, candidates/, narration-master.wav, ASR + listening transcripts)
- Verification, two independent listenings per part:
  1. Groq whisper-large-v3 ASR: figures/trap words present (261M, $11B, two-ninths x2, 5117, $950B, $2.8B, Fort Knox close); its transcript dropped "$1.8 billion"/"200 million" numerals in P2.
  2. Gemini audio transcription: both parts flagged no garbled/missing/mispronounced words; P2 confirms "$1.8 billion ... leaving 200 million" spoken — Groq drop was transcription-only.
- Trap words checked: two-ninths, fifty-one seventeen, forty-two and two-ninths vs forty-two twenty-two cents — all clean.

## Alignment + cues — 2026-12-18
- Joined ASR: runtime/e22/voice/asr-words.json, 1206 words (P1 536 + P2 670 offset 219.61s), sha256 3062b169580795e5a256752bd908cb9131aa1bbc2afa991fb97587a3dba0d95e. One impossible word excluded/clamped: final "Knox." end 473.57 > master 473.21, clamped to 473.21.
- Sealed alignment: narration-alignment.json, 1354 tokens, 1215 matched, 139 unmatched (headings/trap-words section + ASR numeral forms), narration sha 2ab3c5db, verify PASS.
- Acoustic onsets: 253 silence intervals measured on master (runtime/e22/voice/silences.json); seam pause near 219.61s join.
- Cues: build_cues.py (sections now episode data in build-spec.json; [SEAM] line excluded) -> runtime/e22/scenes/cues.json + captions.srt, 96 sentences, matched 1140/1332 tokens (85.6%, spelled numerals vs ASR digits), tiles 0-473.21.

## Part-2 re-TTS r1 — 2026-12-18 (defects 46/47)
- Text: narration.md sha256 067caa0a5e1b50ad17d8a84cb63d99445f9b4afd88753e7bd71bb9d19e7e1298
  (46: Congress/press 1974 + Secretary 2017, no twice/outsiders;
   47: surrender 1933, price rise 1934)
- Part 2 r1: 259.58s, sha256 231d331635c0cfdb73be661c9af2a1284bb4dec9645eeb98ddc6ebc43d79d1a6, attempt 1 ACCEPTED
- Two listenings: Groq whisper-large-v3 ASR (runtime/e22/voice/asr-p2-r1.json)
  + Gemini transcription (gem-p2-r1.txt) — corrected sentences and
  $2.8B/$2B/$1.8B/200M figures confirmed spoken.
- Master (P1-main + P2-r1): 479.19s, sha256 1b4198da5fc639e148b505b18ed5d7236205404f6e8622132aa25a7bfc1f197a
- Alignment resealed (1217/1354 matched), cues rebuilt 96 sentences
  0-479.19s, corrected ASR rebuilt.

## Both-parts re-TTS — 2026-12-18 (defects 54-58)
- Text sha256 0e38d8344c43ad296b75718d1fd500107ef1e1b7aedfeb15d317ba3754729248
  (54 one number official/other market; 55 fraction clause cut;
   56 Curacao and Saint Martin named; 57 two point four percent;
   58 interest in fiscal 2026)
- P1 r1 221.28s sha256 8b482e36bc7347e96897dbb2988ae20ce2460a19869ad63a29485c0d50ee2205
  (first dispatch 503 high demand, retry OK)
- P2 r2 265.00s sha256 647cb5778d946937cf598d8fc8a445566bea1ec6dd74c04c55133a30ed1a1698
- Two listenings each: Groq ASR + Gemini transcription confirm
  corrected lines and figures ($2.8B/$2B/$1.8B/200M, 2.4%).
- Master 486.28s sha256 be3f1bd1a3ca23a555200794b879fe092b58dde6dd238d5c91f6664eddf0448c
- Alignment resealed 1216/1356, cues 96 sentences 0-486.28s.

## Part-2 re-TTS r3 — 2026-12-18 (defect 62)
- Text sha256 6d6efdc4adeee21b1bda35f28fe669c241c127f33969699a618057d73460fa56
  (62: five countries spent proceeds from revaluing gold and
  foreign-exchange reserves — FEDS scope gold AND FX, not gold only)
- P2 r3 269.63s sha256 0eafa6683e5b9b49721df409eee06a098ab688392b06cab125773595bc0049b8
  (whole part, no splicing; P1 r1 unchanged 221.28s)
- Two listenings: Groq whisper-large-v3 ASR (runtime/e22/voice/asr-p2-r3.json,
  corrected scope line + figures heard; numeral drops transcription-only)
  + Gemini transcription (gem-P2-r3.txt, flagged NONE, $1.8B/200M confirmed).
- Master 490.91s sha256 048faae290afded4f956d747153e2b958903094695874fb77b01ade8a8afac23
- Alignment resealed, cues 96 sentences 0-490.91s, corrected ASR rebuilt.

## Part-2 re-TTS r4 — 2026-12-18 (defect 70)
- Text sha256 d5f157483a4ae456d9c858e619b8badb0b1026f6793eb2de7e430584a00cdf8e
  (70: "collecting a gain created when Congress rewrites the law" —
  statute attribution to Congress, no statute/statue trap word)
- P2 r4 261.60s sha256 772a0c6a31ffa262bbc9d1969a5a69b405f420dd322ab00ee26cdfac8adb8890
  (whole part, no splicing; P1 r1 unchanged 221.28s)
- Two listenings: Groq whisper-large-v3 ASR (asr-p2-r4.json,
  corrected line heard) + Gemini transcription (gem-P2-r4.txt,
  FLAGGED NONE).
- Master 482.88s sha256 f15e0ae02b1ba0426608adefa9c9ddfb607c9d6669dd2f6bfb521703c9b87248
- Alignment resealed 1222/1362, cues 96 sentences 0-482.88s,
  corrected ASR rebuilt, silences 240.

## Part-2 re-TTS r6 — 2026-12-19 (defect 80)
- Text sha256 db910edea180d5598201da07f8c3c41d0c01fb5f6cb351cf091e57fdae605397
  (80: "A Federal Reserve researcher" singular, FEDS Notes author
  Colin Weiss)
- P2 r5 275.74s REJECTED: both listenings heard "medal" for metal.
- P2 r6 266.41s sha256 2926b15ca9654b2d0205e1eaeee239a8794e8af71c2a7ba0ed919d885bd86591
  (whole part, no splice; P1 r1 unchanged 221.28s; one 503 retry)
- Two listenings: Groq ASR (singular heard, numeral drops
  transcription-only) + Gemini transcription (singular, "metal",
  figures $950B/$2.8B/$2B/$1.8B/$200M confirmed).
- Master 487.69s sha256 199f8754469af51c67d4da48ffa9641989e2d6add61d611b36e0dd8de3b2e656
- Alignment resealed 1232/1363, cues 96 sentences 0-487.69s,
  corrected ASR rebuilt, mix rebuilt REL -13.42.

## Part-2 re-TTS r7 — 2026-12-19 (defects 84 reopened, 86)
- Audio audit (fix8/fix9 same audio): "gain" at 453.03s heard
  "game" by faster-whisper base+small on final mix (Groq/Gemini
  hear gain, context-pulled) = REAL RISK; seam join 221.28s
  silence only 0.11s vs median sentence pause 0.535s.
- Text sha256 3465e18ecc24e89d76443ae440b09fc630e0bb5560dcd1f96c87c7ff6caecf30
  (84: "collecting the profit created when Congress rewrites
  the law" — same referent, no figure; "profit" is the
  episode's own word, "paper profit"/"Who profited?"; no claim
  change)
- P2 r7 284.94s sha256 0329382fae5e1dae154d397c90a79b5ffc539754c9b94c05cefcac59f194c6ce
  (whole part, no splice; P1 r1 unchanged 221.28s; one 503 retry)
- Two listenings: Groq ASR (asr-p2-r7.json, "collecting the
  profit created", singular researcher, numeral drops
  transcription-only, "medal" as in accepted r6 Groq) + Gemini
  transcription (gem-P2-r7.txt, "profit", singular, "metal",
  figures $950B/$1.05T/2.4%/3%/$2.8B/$2B/$1.8B/200M/$20.67/$35/$42
  confirmed).
- Master 506.92s sha256 9fbd88a51eaad9028cc0c66e6115a670e99416091bf3a4e4549a84a75a5dad0b
  = P1 221.28 + 0.7s inserted silence + P2 r7; seam silence
  measured 221.25-222.07 = 0.82s (-35dB). Master ASR hears
  "profit" 472.07s, no "game".
- Alignment resealed 1229/1363, cues 96 sentences 0-506.92s,
  corrected ASR rebuilt, silences 357.

## Part-1 re-TTS r3 — 2026-12-19 (fix11 chronology)
- Text: 1934 $35, then "Gold stopped backing the dollar in
  nineteen seventy-one", then 1972 $38, then 1973 $42.22 as
  separate sentences (96 sentences kept; r2 merged-sentence
  take superseded unused). Curaçao cedilla spelling in text.
- P1 r3 203.25s sha256 3d7bd0c258ae71d6bb4bcbc1f69301c8a1cfed321004f2aba5af3a99a701068a
  (whole part, no splice; P2 r7 unchanged 284.94s).
- Two listenings: Groq ASR (asr-p1-r3.json: 1934 $35, 1971
  backing ended, $38 1972, 1973 raised again; $42.22 numeral
  dropped transcription-only) + Gemini transcription
  (gem-P1-r3.txt: 1971/1972 $38/1973 $42.22, Title 31
  Section 5117, $950 billion confirmed).
- Master 488.89s sha256 cd03a64e32de747c7eb0c0745d792476e980c11da1928d96da1bba4eabb12f87
  = P1 r3 + 0.7s inserted silence + P2 r7; seam silence
  interval 203.24-203.95s.
- Alignment resealed 1222/1371, cues 96 sentences 0-488.89s,
  corrected ASR 1251/1346, silences 247. Mix rebuilt:
  REL -13.34 dB, LUFS -14.68, TP -1.59, 495.39s timeline.

## Seam-mix integration — 2026-12-20 (owner-approved sample)
- 1.8 s chapter pause inserted at 203.95 s (sample measured
  +1.774 s); part 2 loudness/EQ matched toward part 1
  (-1.0 dB, highshelf +2 dB @6 kHz, comp 2:1), gentle bus
  compression; music bridge bed +6 dB swell over pause,
  ducking under part 2 by 207.5 s (build_mix_e22.py).
- New narration master 490.69 s sha256
  eb9722fcffe5b20c1d6801447ca577a26cd68231166b649095a1daa521979e59;
  ASR/alignment/cues/captions shifted +1.8 s downstream of
  seam and rebuilt (96 cues, last 490.69 s).
- Mix 497.19 s sha256
  3d41a4929fafb1947ad07bf63db9f28ffd6439ed8bc5d9d980153aaaa1d0fe95,
  REL -13.62 dB, LUFS -14.63, TP -1.6.
