# Episode 21 — Voice record

Locked narration `narration.md` SHA-256
`4efa42e0ea660d3612f8d2c4951a1a36408a9d5a33cc0070111feb6fb47aac3c`
(text_lock sealed 2026-12-12). 1,636 spoken words, 103 sentences,
eight sections (Exhibit 124, Question 101, Rules 155, Machine 500,
Warning 137, Break 203, Ledger 333, Echo 83).

## Two-part narration (owner verdict 2026-12-12)

- Split at Warning opening: part 1 = 880 words, 5,411 chars;
  part 2 = 756 words, 4,650 chars.
- Model `gemini-3.8-flash-tts`, voice Charon, style exactly
  "Investigative, conversational", both parts.
- Part 1 main: 307.77 s, SHA-256
  `822d9876aaba5a252fe92f96860a57ecfc78139d06b5f1bea0684da4b5145b91`.
- Part 2 main: 289.28 s, SHA-256
  `2dbfab0bc279f89f168d23f4a187f68ea2a998e30f78d0a4e4e95680d4ec6d68`.
- Joined master `narration-master.wav` (runtime voice dir):
  597.45 s, SHA-256
  `956ff2c8be20c3dffc2a4d5f18488fd55f46c705b134386bd1b4531dbfedb3b9`
  (20 ms fades + 0.4 s sentence gap, no word splice).
- Journal `build/voice/tts-journal.jsonl`: one main DISPATCH +
  one completed main per part; synthesis_requests 2,
  repair_requests 0.
- ASR Groq whisper-large-v3 on joined master: deviations are
  formatting only (digits for spelled-out numbers); no
  mispronounced figure or name found. Report
  `build/voice/asr-report-main.json`.
- Sealed alignment `narration-alignment.json`
  (narration-alignment/1): 1,598 tokens, 1,554 matched,
  verify PASS.
