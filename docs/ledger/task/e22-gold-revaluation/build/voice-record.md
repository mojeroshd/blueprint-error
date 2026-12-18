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
