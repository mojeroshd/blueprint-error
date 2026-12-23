# E1 Production Notes

- Text lock: narration-locked.txt (1,000 words), approved hook verbatim, accuracy correction immediately after.
- Voice: two-part Gemini TTS, model gemini-3.8-flash-tts (named in AUDIO_POLICY.json, verified in live model list), voice Charon.
- Alignment: Groq whisper-large-v3, word + segment timestamps, both parts.
- Coverage check: Whisper transcript matched locked text apart from spelling/tokenization; one duplicated closing sentence in part 1 was trimmed at the segment boundary and part 1 was re-aligned.
- Visuals: CSB Vol. 2 figures and public-domain archival photos visually inspected; source credit on document/archival scenes; numbers carry units.
- Music: no cleared track found in repo; narration-only.
- Render cap: maximum 2 renders.
