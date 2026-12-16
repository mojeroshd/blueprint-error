# E21 Petrodollar — defects list (delivered film, round 8)

Film sha256 bb75986c8f8f6fe751b9f53749c273b2425bad726236c04c6c6b70b405e949b1
Private viewing upload https://youtu.be/eeXtERqXsi0 — NOT approved,
NOT scheduled. Duration 604.587s, 18137 frames, 66 shots.
Render run 49812008837; determinism 66/66; artifacts deleted 0.
Captions read back 103/103. Thumbnail T1 (d1032929) attached;
served maxres perceptually identical (PSNR 44.91 dB, aHash Hamming 0).
Cold review: Gemini 3.8 Flash whole-film 480p copy, no factual
error alleged; agent contact-sheet viewing of final film frames.

## Per-shot defects (judged on final film frames)
- E21_02 0:11.3–0:15.1 opening cable illegible in 3.84s, no callout.
- E21_06 0:46.2–0:51.4 hook preview: $2.90/$11.65 shown ~76s before
  either amount is spoken (46.58s vs ~122.8/124.8s); breaks
  reveal-when-spoken, deliberate hook, owner decides.
- E21_08 0:59.3–1:18.9 loop diagram 19.6s; grammar "SAUDI RESERVES
  RECEIVES DOLLARS"; fourth node only at +17.18s.
- E21_11 1:27.1–1:31.6 Nixon quote plate small, low on empty matte;
  no archival Nixon audio, synthetic narration.
- E21_12 1:31.6–1:40.1 Connally extreme profile, mouth/chin tight
  at bottom edge, unlabeled face.
- E21_15 1:59.9–2:12.1 count $2.90→$11.65 fast, invented
  intermediates shown, plate over centre man's head.
- E21_21 3:07.3–3:13.2 Joint Commission timeline sparse;
  "EIGHT HUNDRED MILLION" small caps; "16" never shown.
- E21_24 3:29.7–3:45.1 Yamani 15.4s hold; $2–3B spoken, no plate.
- E21_25 3:45.1–3:47.8 December Protocol timeline sparse, 2.74s.
- E21_28/29 4:09.6–4:34.5 Eurodollar explanation dense.
- E21_35 5:09.6–5:21.9 Alpha Beta exterior held 9.36s before 12.3%
  plate; label omits "to Dec 1974".
- E21_37 5:30.9–5:45.5 supermarket-dc-1974-b aisle (NARA 555651,
  July 1974) murky/dark, reads modern to a cold viewer; 14.5s.
  (supermarket-dc-1974-c is NOT in the film, pool, or shotlist.)
- E21_40 6:08.1–6:17.0 claimed-expiry timeline sparse;
  "JUNE TWENTY-FOUR" milestone sits at the 1974-06 position while
  the narration says June 2024 — misleading placement.
- E21_42 6:20.3–6:32.7 treaty matte diagram; ~7s empty hold.
- E21_44 6:44.8–6:49.2 separate-mechanisms matte diagram sparse.
- E21_45 6:49.2–7:02.8 pump dial huge/busy, "00" gallons is period
  signage (not a fabricated zero), lingers 13.5s.
- E21_46 7:02.8–7:17.0 secrecy diagram: one node alone until
  +8.35s, frame mostly empty.
- E21_49 7:32.7–7:49.3 settle diagram subs early: "$11.65" at
  455.50s (~2s before spoken), "12.3%" at 460.50s (~1.7s early).
- E21_51 7:58.5–8:07.9 $2-3B over London Stock Exchange 1977–80
  under a 1974 line; busy frame.
- E21_52 8:07.9–8:15.5 $800M over 1973 tanker launch; blank dark
  plate frame at reveal start 493.00s.
- E21_54/55 8:23.6–8:36.2 reserve waffles left-half, right empty,
  percent small. 2025 figure is IMF COFER year-end via NY Fed
  Liberty Street Economics (2026-09-02), NOT an estimate; no
  estimate marking is correct.
- E21_57 8:49.1–8:53.8 exchange-rates board busy; caption over
  board text.
- E21_60 9:07.0–9:18.0 "ONE MEASURE MOVES" diagram empty until
  +2.98s, sparse.
- E21_61 9:18.0–9:26.5 euro/koruna b-roll generic.
- E21_63 9:31.6–9:45.0 crisis timeline sparse, small labels.
- E21_65 9:52.7–9:58.0 final diagram left-half, right empty.
- Whole film: synthetic narration texture; main number plates
  (6M 135.10s, $95B 148.72s, 12.3% 318.93s, $116.8B 442.06s,
  $14B 474.36s, $2-3B 482.44s, $800M 493.00s) land on spoken word;
  no bare fabricated zero; no quote plate over eyes/mouth.

## Evidence notes
- Runner final_gates exit 1 (counter false positives +
  unexpected_text untriaged); counter checker root-fixed 5d4dc910,
  local rerun on exact film 29/29, text-triage bound to bb75986c.
  Gate receipt mechanism landed (--receipt-out, bound in run record, seal verifies); local rerun 2026-12-16 FAIL eye_framing frame extraction (190) + small_speaker advisory ffmpeg error — receipt NOT persisted as PASS; runner receipt required next render.
- attestations-*.json are [] by design (zero-attestation era).
- sealed_on dates are immutable first-seal timestamps preserved
  on re-record; stage date is the production date.
- Reveal lag (audit measured): E21_15 count landing +0.42/+0.82s
  after spoken anchors; E21_51 $2-3B +0.20s; acoustic
  reveals_checked 0 in preflight word-sync (no acoustic proof).
- Verbatim headlines (audit): E21_02/04/48/53/56 headline text
  repeats narration wording; E21_27/39/45/49 partial.
- Mouth crops: E21_10 Nixon and E21_12 Connally mouth/chin tight
  at frame edge.
- E21_02 cable header clipped at frame edge.
- Raw Gemini r8 artifact now persisted:
  build/gemini-cold-review-r8.json.
