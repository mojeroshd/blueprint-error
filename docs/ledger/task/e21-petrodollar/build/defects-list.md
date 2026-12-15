# E21 Petrodollar — defects list (correction round 2 film)

Film: NOT uploaded (gate FAIL — upload withheld, not scheduled,
not approved). Previous private film https://youtu.be/TNPDXfJ7zng
(7934c0d6) remains the last uploaded draft; it will not publish.
Round-2 film sha256
48d23e54eaf773323362d951b448a05f78913b81ec2bd6432effe9021c097de8
Duration 604.587s, 18137 frames, 66 shots. Render run 49613805558
(head 690a0431) conclusion FAILURE at join gates; inputs prerelease
deleted by cleanup, all 23 artifacts deleted after pull, count 0.
Join carried 21/21 chunks (carried:true, 0s). Determinism 66/66.
Captions file 103 cues ready, NOT uploaded/read back (no upload).

## Frame-judged on the produced film (phone-size, 640px frames)
- Numbers: no fabricated zero seen; $2.90/$11.65 compare clear
  (48.5s), $11.59 intermediate real-to-real count (124.7s), 6M
  (135.4s), $95B (149.5s), $116.8B (442.5s), $2-3B (482.8s),
  $800M (493.5s) all present and readable. Counter OCR gate
  nevertheless FAILs E21_06/17/51/52: it reads background
  document digits (SF01154, $32,500,000) as a held 0 and
  misreads $95B as 5 / $800M as 0 — checker OCR calibration
  defect, numbers themselves verified on frames.
- Quote plate lower-frame over gold bars, no face covered (89.5s).
- Headline-only text on judged frames; no narration sentences.
- Modern assets: judged number/timeline frames are period or
  matte/diagram; $116.8B over Treasury building is the
  present-day section.
- E21_12 Connally profile fills the frame, mouth cut at bottom
  edge (95.8s/99.5s) — composition defect, matches eye gate.
- Timeline frames sparse: December Protocol small empty box
  (226.5s), milestone dots tiny at axis ends (190.5s/578.5s).

## Blocking gate defects (join, run 49613805558)
1. check_render mech (all 4 TimelineChart2 shots E21_21/25/40/63):
   region static across draw window, no progression at
   intermediate frame, label displaced with no leader/colour
   match — 20 blocking lines incl. 3 INCOMPLETE region proofs.
2. photo_motion E21_23: camera path 0.140 / scale travel 0.060
   below floor (0.14 / 0.1) — reads frozen (spec scaleTo 1.06).
3. final_gates eye_framing E21_12 mid+end: no face detected on
   portrait shot (extreme profile close-up).
4. counter_film OCR E21_06/17/51/52 as above.
5. Advisory FAILs: small_speaker_check, unexpected_text_scan.

## Other remaining defects / judgement items
1. Synthetic narration flat at rhetorical questions; no archival
   Nixon audio.
2. Sepia/grain over modern assets.
3. Diagram grammar "Saudi Reserves receives" (1:03); dark
   timeline/GAO 3:07 (carried from previous list, not re-judged).
4. Sparse scenes and large portrait crops (E21_12 proven above).
5. Cold review NOT obtained for this hash: Gemini route twice
   503 (3.8/3.5-flash) + 404 (2.5-flash); Qwen no route.
   No external opinion is claimed for this film.
6. Scene_sample/full_render seals stale (voice resealed round 2,
   downstream chain broken); reseal + upload withheld until
   gates pass — ledger self-check red on exactly this.
7. Zoom-framing advisory 25 findings (preflight r2i), lean
   contract, reported not blocking.
