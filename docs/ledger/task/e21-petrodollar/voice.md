# Episode 21 — Voice record

Locked narration `narration.md` SHA-256
`4b78d18f1897f8f9a33fae332b721dad5c0e53afa0461d32badd05208b297e0a`
(director redesign re-lock 2026-12-14). 1,643 spoken words,
103 sentences. The two CIA-hedge sentences ($14B receipts,
$95B price shock) are spoken as CIA estimates, matching the
on-screen CIA FORECAST labels.

## Two-part narration (owner verdict 2026-12-12)

- Split at Warning opening; part 1 text byte-identical to the
  first lock, part 2 re-voiced as repair take r1 for the CIA
  hedge wording.
- Model `gemini-3.8-flash-tts`, voice Charon, style exactly
  "Investigative, conversational", both parts.
- Part 1 main: 307.77 s, SHA-256
  `822d9876aaba5a252fe92f96860a57ecfc78139d06b5f1bea0684da4b5145b91`.
- Part 2 repair r1: 288.44 s, SHA-256
  `04ee33d44a7232f2458ae1b7b5a08281755cc9a8588bae3eff16efbaf58a809c`
  (1 attempt, no rotation). ASR heard both new CIA sentences
  verbatim.
- Seam breath: 1.436 s measured breath inserted at 308.134 s
  for the THE BILL ARRIVES chapter beat (E21_31 ends 309.57,
  breath 1.800 s on screen).
- Joined master `narration-master.wav` (runtime voice dir):
  598.046 s, SHA-256
  `936d2f6246d50612e7a800b8e6fa232a34604dbf08c4236f44128edb2ac86bc2`.
- Journal `build/voice/tts-journal.jsonl`: one main DISPATCH +
  one completed main per part, plus ACCEPTED rows for the
  re-voice/seam masters; synthesis_requests 2,
  repair_requests 1 (part-2 CIA-hedge re-voice; repair log
  summarised in this record, runtime voice/revoice-r1/report.md).
- ASR Groq whisper-large-v3 on joined master: deviations are
  formatting only (digits for spelled-out numbers); no
  mispronounced figure or name found.
- Sealed alignment `narration-alignment.json`
  (narration-alignment/1): 1,605 tokens, 1,572 atoms,
  narration_sha256 bound to the re-locked text, verify PASS.

## Repair 1

Part-2 CIA-hedge re-voice (2026-12-14): narration lines 31/37
now speak the $14B/$95B figures as CIA estimates. One repair
take, 288.44 s, SHA-256
`04ee33d44a7232f2458ae1b7b5a08281755cc9a8588bae3eff16efbaf58a809c`;
ASR heard both sentences verbatim; alignment rebuilt and
sealed against the re-locked narration.

Defect proof: the part-2 main take spoke the $14B Saudi
receipts rise and the $95B exporter revenues as fact, while
claim C04 binds both to a CIA forecast/estimate (FRUS vol.36
doc 277); the on-screen cards already labelled them CIA
FORECAST, so narration and picture contradicted each other.

Post-repair verification: ASR (Groq whisper-large-v3) heard
"whose receipts the CIA estimated would rise by about $14
billion in a single year" and "a price shock the CIA
estimated would move $95 billion toward exporters" verbatim;
narration-alignment rebuilt (1,605 tokens, 1,572 atoms) and
verify PASS against the re-locked narration hash.
