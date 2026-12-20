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

## AI Studio Hydrogen part1 (2026-12-18, verified full-res)
28. E22_03 17s caption plate + credit obscure FRB Display / FRB NY Vault
    table rows; header "Government Gold Reserve" cropped at top edge.
    REAL viewer-breaking (extends 18).
29. E22_07 overlaps 45-58s — same as defect 1, fix applied.
30. E22_17 97s title lists 1934/1972/1973, chart shows only 1934+1973
    squares. REAL: add 1972 $38 square or retitle.
31. E22_28 179s "TGA" acronym before definition (defined E22_29
    "TREASURY GENERAL ACCOUNT" 185.6s). REAL: spell out on E22_28.
32. "$1.050B typo" 240s — REFUTED: frame reads $1,050B, correct;
    (C08) internal id covered by defect 23.

## Count update
N=32. Viewer-breaking open: 21, 23, 28, 30, 31 (+1-4 closure pending
re-render). Refuted: 32 (+20, 24-27).

## AI Studio Hydrogen part2 + Gemma (2026-12-18)
33. "$1.050B typo" 240s — REFUTED, see 32 ($1,050B correct).
34. "statue" spoken 442-444s — REFUTED: ASR word statute 443.81-444.53s,
    Gemini listening transcript "its own statute".
35. E22_39 highlight mismatch 249-257s — REAL: band on "only five
    countries" line while narration is Fed researchers / ~3% output.
36. Five countries, four narrated 268-294s — REAL gap: Germany, Italy,
    South Africa, Lebanon named; fifth (Curacao and Saint Martin) only
    in document. Label all five on map E22_42.
37. E22_55 timeline unfinished 354-362s — REAL cosmetic: empty box most
    of shot, labels arrive late (sync-bound).
38. Donut logic E22_38/E22_46 — REAL: centre "100%" with gain as slice
    of debt/economy misleads; centre should be gain % only.
39. C08-C10 internal ids — covered by defect 23, strip all.
Gemma had no audio input; its audio claims disregarded.

## Count update 2
N=39. Viewer-breaking open: 21, 23, 28, 30, 31, 35, 36, 38.
Cosmetic: 37 (+17-19, 22). Refuted: 32-34 (+20, 24-27).

## Neon part1 (2026-12-18)
40. Table/statute overlay collisions 14-58s, 113-117s — covered by
    defects 28, 1, 3.
41. Foreign bars 68s/78s — REAL viewer-breaking: Umicore bar E22_13 and
    PAMP SWITZERLAND bar E22_15 shown while narrating US gold; swap to
    US asset or crop markings (with defect 21 silver grade).
42. Missing tons unit E22_14 — REAL: "U.S. 8,133 · GERMANY 3,350" no
    unit; add TONNES.
43. Voice shift 86s — unverified, single narration part, no re-TTS.
    Seam 219s chapter card E22_34 masks join; orphan timing cosmetic.
44. Pillarbox constitution E22_33 211-217s — cosmetic black sides.
Missing 1972 / TGA covered by defects 30/31.

## Count update 3
N=44. Viewer-breaking open: 21, 23, 28, 30, 31, 35, 36, 38, 41, 42.

## Neon part2 (2026-12-18)
C08-C10, timeline, Fed highlight, fifth country, statue: defects
23, 37, 35, 36, 34.
45. Black dissolve frame 243.3s between E22_37/E22_38 — REAL.
46. "Outsiders have entered the Fort Knox vault twice" — REAL factual:
    FDR visited 1943; reword without twice/outsiders claim.
47. "In nineteen thirty-four, the Americans who surrendered gold" 430s —
    REAL factual: surrender ordered 1933; reword close. 46+47 need
    whole part-2 re-TTS (no splicing) + re-alignment.
48. Brooks photo credit wrong — REFUTED: 412s Mnuchin, credit Jill
    Westeyn, U.S. Treasury, correct.
49. Late NEXT card + hard end cut music/video — cosmetic, fade if easy.
50. "TREASURYSECRETARYINSIDE" spacing tight 412s — cosmetic.

## Count update 4
N=50. Viewer-breaking open: 21, 23, 28, 30, 31, 35, 36, 38, 41, 42,
45, 46, 47.

## Fix round 3 (2026-12-18, defects 28-50)
28. S3 pull-out crop to locations table head (header..FRB NY
    Vault bullion row); final still viewed, plates below table.
30. S17 retitled "1934 $35, 1973 $42.22" (two plotted values).
31. S28 title TREASURY ACCOUNT..., label TREASURY CREDIT.
35. S39 band removed (band_none, paraphrase), pull-out whole
    excerpt; final still viewed, no band.
36. S42 map labels baked for all five cases incl. CURACAO +
    SAINT MARTIN; still viewed.
37. Timeline labels sync-bound; cosmetic, accepted.
38. Donut centre cannot be gain-only (ShareDonut2 totals
    invariant: segments sum = declared total, gate evidence);
    misleading rest segment relabelled REST OF THE DEBT /
    REST OF ECONOMY, centre 100% TOTAL DEBT / LEBANON ECONOMY.
41. S13/S15 assets cropped to unmarked gold (nuggets/bar edge;
    bar end 999.9), foreign markings out of frame; stills viewed.
42. S14 title adds TONNES.
43/44/49. Cosmetic, accepted (no re-TTS for voice shift;
    pillarbox; EndCard fade not in template props).
45. S38 donut reveal [0,1.5] (was [0.1,3]) to close empty-plate
    gap after S37; verify on film frames.
46/47. Narration reworded + whole part-2 re-TTS take r1
    (259.58s, no splicing), two listenings (Groq ASR + Gemini
    transcription) confirm corrected sentences/figures.
    New master 479.19s, film 485.69s. Re-aligned, cues rebuilt.
48. Refuted (see above). 50. S60 subline shortened SECRETARY INSIDE.
Closure of all viewer-breaking items pending combined
re-render film frames. N=50.

## Helium part1 (2026-12-18)
51. "$42,22 comma typo" 79-85s — REFUTED: full-res 82s plate reads
    "$42.22 AN OUNCE" with period.
52. "his balance sheet" pronoun — REFUTED: narration "asset side of its
    balance sheet", antecedent the government, clear.
53. "$988B vs $950B gap unexplained" — REFUTED: no $988B in narration,
    spec or captions; gain ~$950B is market value minus $11B book,
    shown E22_28 existing certs vs TGA credit.

## Count update 5
N=53. Refuted add 51-53.

## Fix round 4 (2026-12-18, film 018739e8 frame review)
Combined re-render run 50348151102 film sha256
018739e80ad2e6440add60fe1c27bbde302c46818a0f84f9ba9b9a0dc17ef32b,
485.675s, frames viewed 17.5/41.9/52.1/58.6/62.6/70/76.5/82/
97.2/115.6/179.5/244.6/246.3/253.3/276.7: defects 1-4,21,23,
28,30,31,35,36,38,41,42 verified on film (41: bar markings
gone; Umicore credit remains, CC BY-SA attribution).
45: chart plate fade is template-level; dissolve on chart
refused by TRANSITION-OVERLAP gate (plate at frame 0), reveal
[0,1.5] kept; dip 244.5-245.0 accepted as template fade.
New from frame review: E22_07 "Booked at $42.22" line clipped
at bottom + photo-motion gate (travel 0.13<0.14): asset padded
bottom, focal 0.60, scaleFrom 1.16. E22_42 label plates
overlapped: repositioned, all five readable, no overlap.
Join gates still failing (pre-existing class): E22_58 band
delta, E22_13/E22_57 photo-motion, E22_09/E22_43 map
visibility, E22_55 mech, eye-framing E22_57/59/60,
unexpected-text untriaged. Samples rebuild refused locally
(Remotion finalizeFastStart) twice; samples stale.

## Opus audit NO-GO (2026-12-18)
54. Hook "Both numbers are official" — REAL factual: market value is
    not an official number. Reword + part-1 re-TTS.
55. "written when gold traded near that price" — REAL factual: 1973
    average $97.33 vs $42.22 statutory. Delete/reword + part-1 re-TTS.
56. Five countries, four named — defect 36, name Curacao and Saint
    Martin in narration/map.
57. Narration "two and a half percent" vs on-screen 2.4% — REAL,
    align narration to 2.4 + part-2 re-TTS.
58. FY2026 interest recurring wording "a year in interest" in close —
    REAL, say "in fiscal 2026" + part-2 re-TTS.
59. Stale records — refresh packet records to final film.
60. C11 source meltvalue.com blog — REAL provenance weakness: replace
    with OIG/GAO primary sources in claim ledger.

## Count update 6
N=60. Viewer-breaking factual open: 54-58, 60.

## Fix round 5 (2026-12-18, defects 54-60)
54/55/56/57/58 narration reworded, both parts whole re-TTS
(P1 r1 221.28s, P2 r2 265.00s, no splicing), two listenings
each, re-aligned, cues rebuilt. Film 492.78s expected.
60. C11 source replaced: Treasury OIG OIG-CA-11-007 +
OIG-27-017 primary reports (meltvalue blog removed).
59. Records refresh with final film pull.
Fix4 run 50364172695 cancelled (superseded), artifacts
deleted read-back 0, inputs prerelease deleted.

## Fix5 film (2026-12-18)
Run 50394936632 head 13e7dd9f inputs render-inputs-e22-1797630293
(re-upload after run 50385628793 chunk SegC 0-899 hung 47m,
cancelled, artifacts deleted 0; run 50393679326 plan failed
inputs already cleanup-deleted). Film sha256
82d187ea70e6e4d42e4087f82dc12ceb527534677ecec6a7f05d53fea40d7375
492.800s 635993456 bytes 1920x1080 30fps 14784 frames.
Artifacts deleted read-back 0; inputs prerelease deleted
(release not found). Frames viewed on this film: E22_03 17.5,
E22_06 42.5, E22_07 52.5/58.5 (All other locations + Booked
line + credit clear, no overlap), E22_09 63.0 labels,
E22_13 71.0 warm nuggets no brand, E22_14 76.5 TONNES,
E22_15 82.0 generic markings, E22_17 97.0 two values no
internal id, E22_19 117.0 statute whole, E22_26 168.7 card,
E22_28 181.0 Treasury credit, E22_38 250.5 donut rest-of-debt,
E22_39 257.0 excerpt no band, E22_42 279.0 five labels
readable no plate overlap, E22_60 423.0 SECRETARY INSIDE.
Join conclusion failure, pre-existing gate set only:
check_render E22_58 highlight delta 5.8<6.0, E22_13/E22_57
photo_motion, E22_09/E22_43 map_visibility, E22_55 mech
INCOMPLETE; final_gates unexpected_text_scan 144 untriaged
(advisory). E22_07 photo_motion now passes. Samples stale,
local rebuild refused twice earlier. Not sealed.

## Fix5 reviews triage (2026-12-18, film 82d187ea 492.800s)
61. Price arithmetic $3,821 vs $950B — REAL confusion: chart endpoint
    is Nov 2026 monthly average (labelled 110s frame), gain uses
    $3,674.54 on 2026-12-17 (C07) never shown. Fix: S28 source now
    "gain at $3,675/oz, 17 Dec 2026". Re-render required.
62. Five countries scope — PARTLY REAL: FEDS source itself says five
    countries incl. Curacao and Saint Martin as one case, but scope
    is gold AND FX reserve revaluation proceeds, narration says gold
    only. On-screen title changed FIVE CASES; spoken scope remains
    open pending part-2 re-TTS decision.
63. Lebanon/debt donut — REAL logic presentation: gain is not a slice
    of economy/debt. Segment relabelled ECONOMY/DEBT (SCALE);
    title already GAIN = x% OF. Re-render required.
64. Cropped tables — REAL at 17s: locations table bottom/total cut.
    S6 crop widened y0 0.24 y1 0.86. Re-render required.
65. 1972 missing on screen — REAL: narration says $38 1972, chart
    title omitted it (97s frame). Title now includes 1972 $38.
66. Voice swap 6:30 — UNVERIFIED: no ASR word error at 390s, RMS
    anomaly only; no second listening evidence of a different voice.
    NEXT-TIME unless owner hears it; re-TTS part 2 would be the fix.
67. $ glyph — REFUTED: full-res 82/97/110s frames read $42.22/$35
    clearly; section sign only in statute source line, correct.
68. Roosevelt portrait — REAL framing: chin/top cropped at 352s.
    S53 focal y 0.42, camera 1.0->1.04. Re-render required.
N=68. Open viewer-breaking: 61,62(spoken scope),63,64,65,68 pending
re-render frame proof. Refuted: 67. Next-time: 66.

## Fix6 film (2026-12-18, defects 61-68)
62 spoken scope reworded: "spent proceeds from revaluing gold and
foreign-exchange reserves"; whole part-2 re-TTS r3 (269.63s, no
splice), two listenings (Groq ASR + Gemini NONE), master 490.91s,
re-aligned/cues/mix/shotlist rebuilt, preflight PASS RC=0
(advisory zoom 11). S6 crop re-cut header->FRB row (widened crop
failed DocPage pull-out floor); Roosevelt portrait side-padded to
landscape (cover crop could not hold forehead+chin; validator
PASS, whole face in frame).
Run 50424938288 chunk SegB setup-python hung 20m: cancelled,
artifacts deleted 0, inputs cleanup-deleted. Re-dispatch run
50427540543 head 225aaeb8 inputs render-inputs-e22-1797644816.
Film sha256 1a7bce98c4219fa4ab27dc43fc16215f0384e60edcf0724c872a5fa0e6b44d69
497.451s 641290795 bytes 1920x1080 30fps 14923 frames.
Frames on this film: 64 E22_06 44.6 table whole header->FRB;
65 E22_17 103.6 title 1934 $35 / 1972 $38 / 1973 $42.22;
61 E22_28 183.7 source gain at $3,675/oz, 17 Dec 2026;
63 E22_38 251.1 DEBT (SCALE), E22_46 311.0 ECONOMY (SCALE);
62 E22_42 284.1 FIVE CASES title + film audio ASR 268-288s hears
"proceeds from revaluing gold and foreign exchange reserves";
68 E22_53 355.9 Roosevelt forehead+chin whole.
66 NEXT-TIME (unverified; new part-2 take). 67 REFUTED (unchanged).
Join conclusion failure, pre-existing gate set: check_render 6
(E22_58 highlight delta 5.8<6.0, E22_13/E22_53/E22_57
photo_motion, E22_09/E22_43 map_visibility); final_gates
eye_framing no-face E22_57/E22_59, E22_60 top margin,
unexpected_text_scan 161 untriaged (advisory). Artifacts deleted
read-back 0; inputs prerelease deleted (release not found).
N=68. Open viewer-breaking from 61-68: none. Next-time: 66.
Refuted: 67. Not sealed.

## Fix6 reviews triage (2026-12-18, film 1a7bce98 497.451s)
69. 1972 chart element — REAL: title listed 1972 $38, AreaCompare
    plotted only 1934/1973 (103s frame). Title reverted to the two
    plotted values; source line now "1972: $38 in between".
70. Statute attribution/pronunciation ~459s — REAL wording:
    "collecting a gain created by its own statute" attributes law
    to Treasury, contradicts ONLY CONGRESS. Reworded "collecting a
    gain created when Congress rewrites the law"; whole part-2
    re-TTS r4 (261.60s, no splice), two listenings (Groq ASR +
    Gemini FLAGGED NONE) hear corrected line.
71. Table residual/working stock — REAL: S6 table omitted Mint
    working stock + FRB display/coins (2,859,042 oz), rows did not
    sum to total; S3 crop omitted FRB display/coins 75,823 oz.
    S6 asset gains missing-stock footnote; S3 asset gains footnote
    "+ FRB display & coins: 75,823 oz · TOTAL 261,498,926 oz".
72. Squares scale — REFUTED: S28 $11B vs $950B side ratio ~9.4
    (area ratio 86, sqrt 9.29) on 183s frame; S17/S52 likewise
    area-proportional.
73. 2017 photo label — REFUTED: 424s frame chalkboard reads
    "Steve T Mnuchin 8/21/17"; photo is 2017, B&W grade only.
74. PROFITTED typo — REFUTED: spec/shotlist read "PROFITED AT
    THE NEW ONE" (single T).
75. Price reconcile $3,821 vs $3,675 — REAL clarity: S18 source
    now states both bases/dates (Nov 2026 monthly average $3,821;
    gain priced 17 Dec 2026 at $3,675/oz), matching S28 source.
N=75. Open viewer-breaking: 69,70,71,75 pending re-render frame
proof. Refuted: 72,73,74.

## Fix7 film (2026-12-18, defects 69-75)
Run 50444248087 head 4259215e inputs render-inputs-e22-1797654951.
Film sha256 b9cdffbee7a8dc8d3f900008f0e42d006d8fa9a4de6adddfe277d4d548b1cac1
489.387s 633052115 bytes 1920x1080 30fps 14681 frames.
Frames on this film: 71 E22_03 17s footnote total, E22_06 44s
Mint stock & FRB 2,859,042 oz; 69 E22_17 97s title two plotted
values + source "1972: $38 in between"; 75 E22_18 110s source
both price bases/dates. 70 film audio ASR 438-468s hears
"collecting a gain created when Congress rewrites the law".
72/73/74 REFUTED (above). Join conclusion failure, pre-existing
gate set class. Artifacts deleted read-back 0; inputs prerelease
deleted (release not found); local inputs zip deleted.
N=75. Open viewer-breaking from 69-75: none. Not sealed.

## Fix7 reviews triage (2026-12-19, film b9cdffbe 489.387s)
76. Cropped table 46-59s — REAL: S7 PhotoCard cover-cropped square
    asset, total box top and Booked/source bottom cut, credit over
    Booked line (48/56s frames). Asset padded to 16:9 landscape,
    camera static; still E22_07 mid shows whole table + source.
77. Obscured footnote — REAL: S6 caption plate covered centre of
    "+ Mint stock & FRB 2,859,042 oz" footnote (44s frame). Caption
    shortened to "30 NOV 2026", plate sits in the footnote's blank
    middle; still E22_06 final footnote fully readable.
78. WHO GETS orphan/splice — PARTLY REAL: seam card caption dark
    during dissolve dip (219.6s), legible gold in full hold
    (221.5s). Dissolve removed; card is the measured chapter beat
    (breath 1.4-1.8s gate PASS in preflight).
79. Timeline half empty — REAL: S55 axis 1933-1935, right half
    blank (368/371s frames). Axis ends 1934-12, second event bar
    1934 PROFITED AT NEW ONE; still E22_55 final filled.
80. Researchers singular — REAL: narration "Federal Reserve
    researchers" but FEDS Notes single author Colin Weiss (255s
    frame). Reworded "A Federal Reserve researcher"; whole part-2
    re-TTS r6 266.41s (r5 rejected: both listenings heard "medal";
    r6 Gemini hears "metal", Groq numeral drops transcription-only,
    singular heard by both). Master 487.69s sha 199f8754.
81. Dip black labels — REFUTED as standing defect: labels gold in
    full hold (221.5s, donut 305s); dark only in dissolve-dip
    frames, removed with 78.
82. Price basis spoken/label — PARTLY REAL: spoken "market price
    in December 2026, nearly a trillion" is consistent with
    $3,675/oz 17 Dec 2026 (261.5M oz = $960.9B); labels now state
    basis explicitly S2/S30 "AT $3,675/OZ".
83. 1972 element — REAL: only source line, no plotted element
    (97s frame). S17 now AnimatedLineChart 1934 $35 / 1972 $38 /
    1973 $42.22 labelled points; still E22_17 final.
N=83. Open viewer-breaking: 76,77,78,79,80,82,83 pending
re-render frame proof. Refuted: 81. Preflight PASS RC=0
(advisory zoom 11), shotlist 26c764b9.

## Fix8 film fff170dc 494.187s (run 50457176049, join failure =
## pre-existing gate set, film pulled)
76 CLOSED on frames: 52s whole table incl Booked/source lines.
77 CLOSED: 44s footnote fully readable, 30 NOV 2026 plate in gap.
78 CLOSED: 220s WHO GETS THE MONEY? gold legible, no dissolve dip.
79 CLOSED: 366.5s timeline filled both events, 2 YEARS centred.
80 CLOSED: narration singular researcher (master ASR + Gemini
   listening), 255s Colin Weiss author frame matches.
81 REFUTED (dip frames only).
82 CLOSED: 13s NEARLY $1 TRILLION AT $3,675/OZ, 195s $950 BILLION
   AT $3,675/OZ; spoken Dec 2026 matches 17 Dec basis.
83 CLOSED: 97s line chart $35/$38(1972)/$42.22 labelled.
N=83, open viewer-breaking from 76-83: none. Remaining open =
pre-existing gate adjudication + independent review of fff170dc.
Artifacts deleted read-back 0; inputs prerelease auto-cleaned.

## Fix8 reviews triage (2026-12-19, film fff170dc 494.187s)
84. gain/game 453s — REFUTED: Groq ASR + Gemini transcription
    both hear "collecting a gain created when Congress rewrites
    the law"; all 8 gain instances ASR gain, none game.
85. Timeline 2 YEARS — REAL: Apr 1933 surrender to Jan 1934 $35
    is 9 months; event2 false Dec-1934 end generated label.
    Axis 1933-03..1934-03, event2 Jan-Feb 1934, layout span
    label now months (<24) from first-to-last event start;
    still E22_55 final reads 9 MONTHS.
86. Splice pause 221.3s — REAL zero gap money.->Here at part
    join; visual chapter card holds over line opening by design
    (caption-hold gate refuses earlier cut, proven LimitError).
    NEXT-TIME audio pause (needs master/alignment rebuild).
87. Step chart S17 — REAL slope interpolation; hold points
    1934/1971.8 $35, 1972/1972.8 $38, 1973 $42.22; reveal
    lengthened to spoken values; still flat then steps.
88. Chronology — REAL 1971 convertibility after 1973 in
    narration order; S17 source now "convertibility ended
    1971"; S43 labels GERMANY '97 / ITALY '02; S54 caption
    ESF 1934 (no 1945 anticipation). S28 credit-before-TGA
    and cue71-on-timeline NEXT-TIME (reorder/hold gates).
89. Squares/bar scales — REFUTED: AreaCompare area-proportional
    measured S14 2.430/2.428, S28 88.0/86.4, S37 1.106/1.105,
    S52 1.697/1.693 on final frames.
90. $42 line S18 — REAL absent; AnimatedLineChart reference
    {value,label,claim} added (builder+validator+paint),
    dashed STATUTE $42.22 at true axis height; still visible.
N=90. Open viewer-breaking pending re-render: 85,87,88,90.
Refuted: 84,89. Next-time: 86,88-residual.

## Fix9 film 0fd009af 494.187s (run 50467785521, join failure =
## pre-existing gate set, film pulled, artifacts deleted 0)
85 CLOSED 366s 9 MONTHS. 87 CLOSED 102s step chart flat $35
then $38/$42.22 steps, source convertibility ended 1971.
88 CLOSED 286s GERMANY '97 / ITALY '02 labels.
90 CLOSED 112s dashed STATUTE $42.22 reference line labelled.
84/89 REFUTED. 86 + 88-residual NEXT-TIME.
N=90, open viewer-breaking from 84-90: none.

## Fix10 film a07d6f41 513.45s (run 50476411750, join failure =
## pre-existing gate set, film pulled, artifacts deleted 0)
84 CLOSED (reopened after fix8 refutation: faster-whisper
   base+small heard "game" on final mix): narration reworded
   "collecting the profit created when Congress rewrites the
   law"; P2 r7 284.94s, two listenings (Groq + Gemini) hear
   profit/singular/metal; master ASR "profit" 472.07s, no
   "game"; film audio = mix corr 0.99995 lag 0 (465-482s).
86 CLOSED: 0.7s silence inserted at seam; master seam silence
   measured 221.25-222.07 = 0.82s; film RMS dip 221.25-222.0
   (music only), chapter card WHO GETS THE MONEY? legible
   222.5s frame. Seam shot boundary moved to c44 token 4
   (223.05) so director breath 1.77s (token 7 gave 2.89s,
   preflight FAIL); preflight PASS RC=0 advisory zoom 11,
   shotlist 36e7cb93.
Frames: 102s step chart flat $35 then $38/$42.22 steps;
382s timeline 9 MONTHS filled both events.
N=90, open viewer-breaking from 84-90: none. 88-residual
NEXT-TIME remains. Inputs prerelease auto-cleaned; local
inputs zip deleted.

## Fix11 findings (2026-12-19, from fix10 film a07d6f41)
91. Chronology narration BLOCKER: 1972/1973 devaluations
    spoken before "gold stopped backing the dollar",
    implying convertibility ended after 1973. Fix: narration
    reordered 1934 $35 -> 1971 backing ended -> 1972 $38 ->
    1973 $42.22; P1 r3 re-voiced whole part, two listenings
    confirm order. Pending final-film audio proof.
92. Five-cases spelling BLOCKER: map/narration "Curacao"
    without cedilla. Fix: Curaçao in narration, pool
    identity, regenerated map label CURAÇAO + SAINT MARTIN.
    Pending final frame.
93. Stray card: REFUTED for cards persisting across cuts
    (midpoint + pre/post-cut frames all 67 shots, none
    persist). REAL sub-finding: S42/S43 map route endpoints
    drifted off baked dots under camera move (S42 endpoint
    in Brazil area, route crossed label). Fix: static map
    cameras. Pending final frames.
94. Caption/card collisions BLOCKER (critical): S4/S51/S59
    bottom cards covered document ink (S51 clipped toward
    edge); long DocPage captions stacked over credit strip
    S27/S39/S48/S50/S54/S58. Fix: top-anchored static cards
    S4/S51/S59; captions shortened to document name.
    Manifest overlap check: no plate/plate overlaps.
    Pending final frames.
95. Lebanon provenance BLOCKER: S45 card "LEBANON 2002"
    over 2005 Beirut photograph (beirut-central-2005,
    credit upyernoz, CC BY 2.0, Commons file page; Flickr
    author credit not independently re-proven by search —
    recorded, not claimed). Fix: card "LEBANON — BEIRUT,
    2005", subline "GAIN 11% · DEBT RATIO ROSE" separates
    photo year from 2002 gain year. S47 2025 credit
    Habibhelou CC BY-SA 4.0 verified on Commons.
    Pending final frame.
96. 2017 credit: VERIFIED/kept — S60 Jill Westeyn,
    U.S. Treasury, public domain FOIA release, 21 Aug 2017
    (Commons + Treasury highlight); credit/card no overlap
    on fix10 frame.
Also fix11: chart final-hold reveals S17/S18 shortened to
dur-2.2 (faster P1), S26 card reveal 0.3s, timeline paid
onset midpoint -0.14 (validator/word-sync tolerances),
preflight PASS RC=0 advisory zoom 11, shotlist 08a81115.
N=96. Open viewer-breaking pending re-render: 91,92,93,94,95.

## Fix11 film 14f7fd44 495.403s (run 50490806605, join
## failure = pre-existing gate set, artifacts deleted 0,
## inputs prerelease gone, local zip deleted)
91 CLOSED: master ASR 84-96s "In 1934... $35... Gold
   stopped backing the dollar in 1971. Congress then
   raised... $38 in 1972. In 1973..." order correct;
   chart frame 90.3s flat $35, source convertibility
   ended 1971, 1972 $38 / 1973 labels.
92 CLOSED: frame 263.3s map label CURAÇAO + SAINT MARTIN
   with cedilla, route endpoints on baked dots.
93 CLOSED/REFUTED: no card persists across cuts (67-shot
   transition sweep on fix10); frames 263.3/272s map
   endpoints glued to dots, no label crossing.
94 CLOSED: frames 22.5s top card statute, 163.1s caption
   GOLD CERTIFICATES · SPECIMEN clear of credit, 308s
   EXECUTIVE ORDER 6102, 327.6s top card PROCLAMATION
   2072 inside frame, 351s EXCHANGE STABILIZATION FUND,
   400.7s INSPECTOR GENERAL AUDIT, 412.6s top card 1974 —
   no caption/credit stacking.
95 CLOSED (label): frame 283.8s LEBANON — BEIRUT, 2005 /
   GAIN 11% · DEBT RATIO ROSE, credit upyernoz visible.
   Residual recorded: Flickr author credit not
   independently re-proven beyond Commons file page.
96 VERIFIED: frame 419s credit Jill Westeyn, U.S.
   Treasury bottom-left, 2017 SECRETARY INSIDE card
   bottom-right, no overlap.
N=96, open viewer-breaking from 91-96: none. 88-residual
NEXT-TIME remains. Independent review of exact fix11 film
still required before any ready claim.

## Fix12 round (2026-12-19, from fix11 frames)
97 BLOCKER timeline entry/labels: S55 held empty 9 MONTHS
   during cue71, bars entered late, label PROFITED AT NEW
   ONE. Fix: cue71 to S54, timeline starts on cue72,
   label PROFITED — THE NEW ONE, axis Apr1933-Feb1934,
   hold through "That is the precedent".
98 BLOCKER chart entry/price point: market chart entered
   during 1973 official-price cue20; first point "97" no $.
   Fix: cue20 to official chart S17, S18 starts cue21,
   first point $97, credit shortened for reading hold.
99 BLOCKER table framing/order: S3 rows unsorted
   (Denver first), caption covered footnote, footnote
   clipped. Fix: own-graphic rows reordered largest-first
   Fort/West/Denver/FRB/Mint, crop ends before footnote,
   caption shortened to 30 NOV 2026.
100 BLOCKER Lebanon caption: 2005 photo year read as
   transaction year. Fix: LEBANON — 2002 GAIN 11% /
   BEIRUT PHOTO 2005 · DEBT RATIO ROSE.
101 BLOCKER Bessent today: quote dropped "I can say
   today", attribution only SECRETARY. Fix: full quote
   "I can say today we\'re not revaluing the gold",
   SCOTT BESSENT · MAR 2025.
102 VERIFIED tonnes commas: fix11 frame 72s full-res crop
   reads U.S. 8,133 TONNES · GERMANY 3,350 (commas, not
   decimals). No change; re-verify on fix12 film.
103 BLOCKER audit wording: INSPECTOR GENERAL AUDIT alone
   implied full annual enumeration. Fix caption: ANNUAL
   AUDIT · SEALED COMPARTMENTS (document band: all 42
   compartments audited + placed under Official Joint
   Seals); narration unchanged, S61 no-full-count stands.
N=103. Closure proof pending fix12 final-film frames.

## Fix12 film 6badd98e 495.403s (run 50503435563, join
## failure = pre-existing gate set, artifacts deleted,
## inputs prerelease gone, local zip deleted)
97 CLOSED: timeline starts 361.94 on cue72; frame 363s
   PAID AT THE OLD PRICE bar present, 365-366s PROFITED
   — THE NEW ONE + 9 MONTHS hold through precedent line.
98 CLOSED: frame 96s official chart $42.22 during 1973
   cue; frame 104s market chart first point $97, endpoint
   $3,821, credit Nov 2026 avg / 17 Dec $3,675/oz.
99 CLOSED: frame 15s table largest-first Fort/West/
   Denver/FRB/Mint, no clipped footnote, caption clear.
100 CLOSED: frame 283s LEBANON — 2002 GAIN 11% /
   BEIRUT PHOTO 2005 · DEBT RATIO ROSE.
101 CLOSED: frame 145s quote "I can say today we're not
   revaluing the gold" — SCOTT BESSENT · MAR 2025.
102 CLOSED/VERIFIED: frame 72s 8,133 / 3,350 commas.
103 CLOSED: frame 406s ANNUAL AUDIT · SEALED
   COMPARTMENTS over banded all-42-compartments text.
N=103, open viewer-breaking from 97-103: none.
88-residual NEXT-TIME remains. Independent review of
exact fix12 film still required before any ready claim.
104 CLOSED (owner viewing fix12 je_evhCA0V8, 2026-12-19:
   map scene at 0:59 "خیییییییییلی سریع رد میشه"): map
   1.08s + West Point 0.94s + Denver 0.70s. Fix13 film
   bebebfd3 495.403s run 50525953368: map holds whole
   names sentence 58.52-64.78 (6.26s, route draws 4.5s),
   buildings follow >1s each (West Point 1.46, FRBNY
   card 2.36, Denver 1.06; gold bar 1.78 between), chart
   2.52. Frames 63/65.5/69/70.8 verified on final film.
   Preflight PASS RC=0 (zoom advisory 11). Join failure
   = pre-existing gate set class. Artifacts deleted 0,
   inputs prerelease gone, local zip deleted.
N=104, open viewer-breaking from 104: none.
105 BLOCKER montage sync: Denver Mint image 70.38-71.44
   sat under the Germany line (fix13 buildings spilled
   past the names sentence in wrong order). Fix: buildings
   re-synced in spoken names order West Point 64.78-66.24,
   Denver 66.24-68.02, New York 68.02-70.38, chart from
   the Germany line 70.38-74.58 (gold-bar shot dropped:
   nugget false-face detections blocked preflight).
   CLOSED on final film f6c0697f 497.216s run 50665856093:
   frames West Point 65s, Denver 67s, New York 69s,
   Germany chart 72s; seam chapter card 205s; whole-film
   contact sheet no blocker. Seam mix integrated (+1.8s,
   owner-approved sample), captions/alignment rebuilt,
   preflight PASS RC=0 (zoom advisory 11). Join failure
   = pre-existing gate set class. Artifacts deleted 0
   both runs, inputs prereleases gone, local zip deleted.
N=105, open viewer-breaking from 105: none.
