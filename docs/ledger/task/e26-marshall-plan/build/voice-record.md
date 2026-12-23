# E26 voice record

Narration gemini-3.8-flash-tts, voice Charon, style
"Investigative, conversational". Two parts: 277.22s + 354.51s
(part 2 take r1), seam 1.6s silence, master 633.33s sha256
c64475afc6d21804faf85d663cc27356f20e9a3aec1756f5193462ad31d5641b
(build/tts-journal.jsonl, ACCEPTED 2026-12-23). Part loudness
-18.64 vs -18.98 LUFS; part 2 matched +0.25 dB + gentle comp.
Part 2 main take skipped the "Did it work?" results paragraph
(verified by Groq ASR + Gemini listen); whole part regenerated
as r1 after 3x HTTP 503. No intra-part splicing.
Single voice: median pitch 90-130 Hz at 00:30/01:30/mid/end in
both parts, no switch. Gemini listen FLAGGED: NONE both parts.
Alignment: narration-alignment.json (1408/1543 tokens matched,
numerals compressed by ASR). Captions: build/captions.srt, 102 cues.
Delivery substitutions (captions keep locked spelling):
$13 billion/1948 spelled out, Vyacheslav Molotov, Georges
Bidault, Czechoslovakia, Studebaker, Averell Harriman phonetic.
