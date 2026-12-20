# E23 narration record — 2026-12-20 (rebuild)

- Text: narration.md sha256 c16b2fe66c7fa78b5b5e19c755fb299fd351fc5dff4ec9b585dd82325ad4a951, 1,591 spoken words
- Route: voice_dispatch.py, gemini-3.8-flash-tts, Charon, style "Investigative, conversational", two parts, cap 10/part
- Part 1 main: 647 words, 236.30s, sha256 115f046fcd507a268be7c9d7e78be4a45267e5bd46848e6177324400f7f80698, attempt 1 ACCEPTED
- Part 2 main: 944 words, 350.93s, sha256 153795ec419862f0d2364125d81d7824bae8d024c4601bf4ec89f4deeea62b89, attempt 1 ACCEPTED
- Seam mix (owner-approved E22 recipe, no take-matching): Part 2 loudness matched toward Part 1 (-1.1 dB; measured -18.33 vs -19.46 LUFS) + gentle compression 2:1, 1.6s chapter pause inserted at 236.30s; music bridge over chapter card in build_mix_e23.py.
- Master: 588.83s, sha256 32413e118248af5f782ebfafd371485ee4148c3fa6130c648036539913f3668d, runtime/e23/voice-v2/narration-master.wav
- Two independent listenings per part: Groq whisper-large-v3 ASR (598 + 897 words, figures 147,341,858 / 56.3 / 91,604 / 97% / 92% / five thousandths of one percent present) + Gemini transcription FLAGGED: NONE both parts.
- Alignment: narration-alignment.json sealed, 1613 tokens, 1489 matched, verify PASS.
- Acoustic silences: 207 intervals, runtime/e23/voice-v2/silences.json.
