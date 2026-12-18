# E22 defects list — film d05453aa, 479.701s, 14391 frames (2026-12-18)

Opened from join gate failures (run 50304695744) + whole-film frame viewing:
mid + end frame of every shot (134 frames, sheets in runtime
`e22/final/review-frames/sheet_{mid,end}_1..6.jpg`), timestamps below.

## Viewer-breaking (fix at root, re-render)
1. E22_07 credit plate overlaps "All other locations" label — 52.1s, 58.6s.
2. E22_06 bottom line "Published monthly by the Treasury" clipped at frame
   edge — 41.9s, 44.8s.
3. E22_19 document bottom line clipped, caption plate overlaps document
   text (check_render band probe/containment) — 115.6s, 118.0s.
4. E22_09 map route dots tiny, no labels, route unreadable in 1.2s — 62.6s
   (check_render map visibility).

## Detector false / advisory (adjudicated by frames, no re-render for these)
5. determinism E22_66 still mismatch — frame 464.5/472.9s readable,
   "WATCH THE LEDGER" plate visible; still-vs-film sampling difference.
6. check_render E22_39 containment — 253.3/257.2s FEDS text + highlight
   visible, caption readable.
7. check_render E22_58 band delta 5.7<6.0 — 394.5/400.5s highlight band
   visible on 42-compartments line.
8. check_render E22_13/E22_57 photo-motion floor — 71.8s gold bar,
   384.1/387.9s face clear, plates readable; slow push only.
9. check_render E22_43 map visibility — 278.1/280.0s Germany/Italy labels
   and route visible.
10. check_render E22_55 mech region post-frame — 358.1/361.6s timeline
    labels inside frame; sparse but readable.
11. final_gates eye_framing no-face E22_57 — face clear 384.1s, false.
12. final_gates eye_framing no-face E22_59 — document shot, no face
    expected, 405.8/410.3s.
13. final_gates E22_60 face-top margin — head fully in frame 412.1/413.2s.
14. final_gates no counter checks ran — no counter shots in shotlist.
15. unexpected_text_scan 134 untriaged flags — document/coin/building
    text visible in frames is the intended imagery; advisory scan.
16. Run record unsigned — no seal HMAC key on runner; record-form only.

## Own frame findings, cosmetic/fix-next-time (not viewer-breaking)
17. DocPage crops clip document margins E22_04 22.8s, E22_20 124.3s,
    E22_54 349.6s, E22_66 464.5s — headline/highlight readable.
18. Caption plates overlap document body text E22_03 17.5s, E22_27 172.7s,
    E22_48 311.4s, E22_51 328.0s, E22_58 394.5s, E22_59 405.8s — plate
    itself readable, spoken line not obscured.
19. E22_44 tower crop fills frame 282.5s; E22_53 FDR face large 340.2s,
    chin in frame; E22_39 document small in upper frame 253.3s.

## Fix round 1 (2026-12-18, shotlist d67b3f5c)
1. S7 focal y 0.45->0.634 + pull-back 1.13->1.0: total box,
   All other locations and Booked line all clear of credit
   and card (stills E22_07 start/mid/final viewed).
2. S6 crop to locations table (y 0.265-0.80, clean margin
   above the Published line) + pull-out: whole table lands
   inside frame, caption/credit below text (E22_06 stills
   viewed). Pan-v over the wider crop was unrepresentable
   (centre travel 6.29% < 12% gate).
3. S19 crop y1=0.94 (clean line boundary) + pull-out,
   band_none (no printed line spoken verbatim; banded
   pull-out unrepresentable, band-fit view 55.6%W below
   end floor): whole excerpt lands inside frame,
   caption/credit below document (E22_19 stills viewed).
4. S9 place labels + larger dots baked into map base
   (render_maps.py; label plate cannot hold D6 in 1.2 s),
   route draws 0.7 s, recorded camera push (E22_09 stills
   viewed: DENVER/WEST POINT/NEW YORK/FORT KNOX readable).
Full preflight PASS (RC=0; zoom-framing advisory only,
17 findings, same class as before). Samples windows
(0-20 / 228-249 / 460-480 s) contain none of the fixed
shots, so samples unchanged.

## External reviews 2026-12-18 (Gemini + Qwen, film d05453aa)
20. Qwen 4 readability findings — REFUTED, full-res frames 22/97/327/465s
    readable.
21. Gemini FEINGOLD bar looks silver 68-72s — REAL, full-res 70s frame:
    bar/nuggets grey-silver under grade. Viewer-breaking, fix grade/asset.
22. Gemini plate "IS IT ACTUALLY THERE?" low contrast ~380s — fade-in
    only: 380s plate faint, 386s full-res gold-on-black readable.
    Fix-next-time: shorten fade.
23. Gemini source line internal id "(C04)" 97s — REAL, full-res frame;
    shotlist also carries (C06)(C07)(C08)x2(C09)(C10)x2 on-screen.
    Viewer-breaking, strip all internal claim ids from source lines.
24. Gemini next-day $35 — REFUTED: Gold Reserve Act Jan 30 1934,
    proclamation Jan 31; narration "the next day" correct.
25. Gemini FDR crop — REFUTED: 380s frame is Mnuchin (2017, Jill
    Westeyn credit), head/chin in frame; FDR E22_53 chin in frame 340.2s.
26. Gemini document body text as background — REFUTED: documents are the
    named subject, headline/highlight readable (see 17-18 cosmetic).
27. Spoken interest wording ~469s verified from captions: 461.9-470.7s
    "who is left paying the interest the morning after"; $1.05T/yr
    spoken 446.9-455.7s "one trillion, fifty billion dollars a year in
    interest". No defect.

## Fix round 2 (2026-12-18, shotlist c8afab78)
Run 50321603498 (fix round 1 only) cancelled before join;
its 19 artifacts deleted (read-back 0), inputs prerelease
deleted by cleanup. Combined re-render carries rounds 1+2.
21. S13 gold asset warm-graded before bake (R x1.3, B x0.1,
    saturation x1.4; original in scenes/assets-original/):
    FEINGOLD bar reads warm gold in E22_13 mid still viewed.
    False-face adjudication box updated to the warmed
    detection (bar, no human face, viewed).
23. Internal claim ids stripped from all on-screen source
    lines in spec.py (C04/C06/C07/C08x2/C09/C10x2); shotlist
    grep (C..) = 0; E22_17/E22_28 stills viewed clean.
22. No fix (adjudicated fade-in only, 386s readable).
Full preflight PASS (RC=0; zoom-framing advisory only).

## Count
N=27. Viewer-breaking 1-4, 21, 23: fixes applied + stills
viewed, closure pending combined re-render film frames.
Adjudicated false/advisory: 5-16, 20, 24-27. Cosmetic
fix-next-time: 17-19, 22.
