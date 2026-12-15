# E21 Petrodollar — defects list (owner-viewing fix film)

Film: https://youtu.be/TNPDXfJ7zng (private, NOT scheduled, NOT approved)
sha256 7934c0d66df47840d1fb38f956f6ae14398a04808d53245839933c2d13a31c94
Duration 604.587s, 18137 frames. Render run 49540803946 success;
inputs/artifacts deleted, count 0. Captions 103/103 read back, thumbnail attached.

## Fixed (owner viewing F1DN6S8nxz4)
- On-screen text headline-only: statement words 653 -> 115 (26 shots),
  film cap 2.5 words/shot + <=12/shot validator-blocking from E21.
  Ending: WATCH THE INCENTIVES, NOT THE MYTH.
- Numbers: no fabricated zero. Final number reveals exactly when
  spoken (6M frame-verified: no 0M, 6M at spoken word); real-to-real
  $2.90->$11.65 counts smoothly. Validator blocks zero first anchor.
  counter_film_check OCR: old film 7/7 legs held; counting leg animates.
- Quote plates lower-frame gold/black, eyes/mouth clear (frame-verified);
  validator requires quote.zone=lower over photos from E21.
- Diagram nodes reveal on spoken word (step_anchors measured <=0.45s,
  deliberate offset blocks); EV shifting/forcing deleted; connector
  deadline relative to node. SETTLE: drivers 2.8 / households 7.8 /
  importers 12.7 (was households ~7s early).
- S42 secrecy diagram re-anchored; S2 diagram dropped (cannot settle).

## Remaining defects / judgement items
1. Synthetic narration flat at rhetorical questions; no archival Nixon audio.
2. Sepia/grain over modern assets.
3. Diagram grammar "Saudi Reserves receives" (1:03); dark timeline/GAO 3:07.
4. Sparse scenes E21_47/50/51/52/54/56; large portrait crops E21_10/22.
5. Counter intermediates (real-to-real) fly by fast per Gemini cold review.
6. Advisory face_overlap 95, zoom_framing 33 (lean contract;
   canonical count = preflight-record.json findings list,
   now face_check.finding_count at the producer — triage's
   98 was a hand count, corrected round 2). Round 2: face
   occlusion BLOCKING from E21, landmark-mouth rule,
   no-face-registered fail-closed, modern assets redesigned
   to diagram/timeline/headline-matte in build/spec.py
   (S10 split portrait/quote-backdrop; S6/S23/S30/S32/S34/
   S37/S38/S42/S48/S58/S60 matte; S5/S7/S33 centre plates).
   Regen required before render (shot ids shift +1 after
   S10B): build_pool_src.py, then build_shotlist.py
   --packet docs/ledger/task/e21-petrodollar --scenes
   <runtime scenes> --spec build/spec.py, then preflight.
   Eye-hit shots S5/S7 centre plates simulated PASS;
   S6/S19/S23/S25/S32/S33/S34/S45/S48/S58 redesigned
   matte/caption. Remaining eye/mouth hits: 0 by design,
   unproven until regen + preflight (blocking gate).
7. Gemini cold review 0 factual defects; Qwen not run (no route).
