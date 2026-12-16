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

# E21 Petrodollar — defects list (correction round 3 film)

Film sha256
23eb652ade81e31b3208563cb13d14c61e4c25cf97e0baab8e0d716f236555d0
Duration 604.587s, 18137 frames, 66 shots, 724455674 bytes.
Render run 49672793742 (head 9ba92fd2) conclusion SUCCESS;
inputs prerelease deleted by cleanup, all artifacts deleted
after pull, count 0 verified. Determinism 66/66.
Gates: check_render PASS; final_gates PASS (eye_framing
198 frames, counter_film 19/19); advisory
small_speaker_check=PASS, unexpected_text_scan=FAIL triaged
(83 flags: period signage/document texture — Buckeye Federal
Savings sign E21_39, London signage E21_28 — plus low-conf
OCR noise; no undeclared overlay text found).
Preflight PASS (zoom_framing advisory FAIL 26 findings,
reported not blocking under lean contract).
Sample dd533be5 (64.876s, 960x540) built by build_samples.py.
Cold review: Gemini gemini-3.8-flash obtained on the sample
(build/gemini-cold-review-r3.json); Qwen no route in records.
Gemini findings triaged: 0:19 audio cut is the sample
excerpt seam (beginning->middle), not the film; Jeddah
similarity is across the same seam (53 unique assets, no
duplicate); supermarket freezer asset supermarket-dc-1974-b
is period 1974 but reads modern/murky to a cold viewer —
recorded as a remaining viewer defect; document cut at
0:10 is the designed cable beat, text small.
Frame-judged phone-size (640px): $2.90/$11.65 compare clear,
$95B and $2-3B plates readable over period documents,
E21_09 Nixon forehead inside frame, E21_12 Connally mouth
visible (chin tight at bottom edge), E21_23 Simon forehead
inside frame, timelines readable with leaders; E21_25
December Protocol remains sparse (small box, empty plate)
and E21_63 span wash is a large faint rectangle — remaining
viewer defects, not gate failures.
Round-3 attempts before this film: run 49642975707 film
2a60f9ef FAIL (mech settled sampled in fade-out, successor
chart centre probe missing, bar solid-fill magnitude,
plan-frames packaging error); run 49659643536 film
42144e6f FAIL (eye_framing E21_09 forehead only). All fixed
at root: per-element timeline paint + leaders, camera ty
pan, Connally reframe, counter OCR plate isolation,
advisory --mix wiring, successor CHART_TEMPLATES, settled
sample before fade-out, bar fill ink calibration.
Final delivered film is run 49696030740 sha256
a3ea0afb10d817b7271221675003e2a6051ff3e3a94f3f65c2082424fbc8c13a
(724525179 bytes), FINAL GATES PASS, determinism 66/66,
artifacts deleted count 0, prerelease gone. Earlier
identical-input successes 23eb652a / 7ac2430b differ only in
final encode bytes.
Private upload: https://youtu.be/47sQYhUCdtQ (private,
publishAt null, not scheduled, not approved). Captions
attached en and verified by read-back 103/103 cues.
Thumbnail T1 attached, maxres 1280x720 read back.
scene_sample and full_render resealed on this film.

# E21 re-render triage (audit NOT READY film 47sQYhUCdtQ a3ea0afb, 2026-12-15)
- E21_35 modern freezer -> supermarket-dc-1974-c period checkout
  (NARA 555652, July 1974, Erik Calonius); pool face record
  re-measured (previous record copied supermarket-b faces/source).
  Value plate covered a measured face box (egg-display false
  detection, viewed crop) — focal y 0.45 -> 0.8, manifest PASS.
- Matte redesign (modern/unrelated base removed, diagram/number
  on matte): E21_17 CIA modern aerial ($95B), E21_44 modern
  CONTRACT stock, E21_45 modern Treasury seal, E21_46 Zurich
  safe-deposit boxes, E21_49 millinery ledger, E21_51 Market
  Street Railway cert ($2-3B, reveal 3.94 -> 3.61 spoken onset),
  E21_52 Manhattan 1931 under 1978 ($800M), E21_04 modern relief
  map, E21_60 modern dollar stacks. commission-doc2 is 1941
  Mackenzie King conference, unrelated — not used.
- Kept after viewing: Riyadh palaces B/W documented 1974 on
  source page (2023 is scan/upload metadata), Yamani period
  halftone, bank-lending 1970s street/cars, reserve-share ECB +
  middle-east-oil-map in present-day section (caption TODAY /
  today narration), secrecy-safe already removed above.
- Zoom: E21_10 Nixon, E21_12 Connally scaleTo 1.05 tx0;
  E21_23 Albert 1.06 tx0; E21_24 Yamani 1.05. Noise false faces
  E21_07/14/26/28/32/45/52 documented, no framing change except
  london-victoria focal {0.5,0.45}. INCOMPLETE zoom rows mostly
  faceless documents/maps — triaged, no bulk no_face signing.
- Cable E21_02: focal {0.32,0.66} cropped left text on still;
  header focal {0.5,0.18} + lower zone.
- Round 4 (2026-12-15, merged origin/main c716e6f9/58086307/
  f7cda7af): source_year + verbatim source_date_text backfilled
  for all 52 pool assets from their original source pages;
  period_justification deleted everywhere. Source-page dates
  exposed relabels, all replaced, none retyped: gold-bars
  circa 1935 (quote now on matte), NYSE floor 1963 (London
  Stock Exchange 1977-80), Yamani halftone undated (Yamani
  CEC visit 30 Nov 1973), Eccles 2008 / ECB construction
  2014 / LOC map 2007 under today lines (exchange board
  2022, Treasury Building 2017, euro banknotes 2019),
  East Gay Street 1981 recorded as 1981. Matte/diagram caps
  restored with real bases (Jeddah motorcade 1974, Abadan
  refinery 1970, odd-even queue 1974, Simon/Ford/bankers
  1975, Chevron Hawaii launch 1973, dollar stacks today,
  out-of-gas attendants 1973, container ship 2022);
  diagrams 14 -> 11, matte text 12 -> 7 of 65, no 3-in-a-row.
  Own-word binding: 8 value labels reveal on their own
  spoken word (January/barrels/times/year/Treasury/single/
  months/projects), diagram nodes renamed to spoken words
  (bill, importing country, three things/different/blurred);
  unspoken-node web diagram replaced by present-day trade
  photo. Validator PASS 66 shots/52 assets; image gate
  52/52 clean.

## Round 4 preflight (2026-12-15 night)
- Face-overlap mechanism (c716e6f9) blocked 21 findings: diagram panels occlude any face in frame, false faces on tanks/pump/import-gas sign, supermarket plate over mouth, quote matte backdrop missing from assets.
- Fixes: S4 diagram -> headline over Humble tanks; S45 diagram base -> closed Portland station May 1974 (zero faces); S32 12.3% base -> Alpha Beta supermarket Santa Ana 1974 (CC BY 2.0, Werner Weiss/Orange County Archives); pump focal y0.1; quote backdrop copied to runtime assets.
- Preflight PASS all blocking layers; zoom-framing FAIL advisory (18 findings) under lean contract, recorded not blocking.

## Round 4 render run 49721417469 (film a173ded8, join FAIL, artifacts deleted 0, prerelease gone)
- Determinism 66/66. Final gates FAIL: counter E21_15/E21_51 (period signage OCR in value bbox), unexpected_text 67 flags untriaged.
- check_render 45 blocking: plate_lead 8 (own-word label paired to value-plate), photo_motion 5 (gentle cameras), mech_region 32 (node fade assumed 5f, template 8/9f; hero dial/pulse).
- Fixes: plate pairing excludes kid with own plate; diagram fade window 9f (hero 33f); cameras E21_10/12/23/24/62 to 1.13 travel; counter pre-onset OCR/ink requires IoU>=0.2 vs post mask (signage measured 0.03-0.11), anchor landing sampled past fade at expected count value. Counter local PASS 29/29 on a173ded8. Preflight PASS again (zoom advisory 20).
- Film viewed (contact sheet every 20s): period bases throughout, Yamani/Simon/Alpha Beta/closed station read correctly; quote plate small; matte diagrams sparse; pump dial and exchange board busy. No modern base seen.

## Round 5 render run 49750170111 (film e4ca171e, join FAIL text-triage only in final_gates; artifacts deleted 0, prerelease gone)
- Determinism 66/66, counter_film PASS, all final_gates checks PASS except unexpected_text 69 flags untriaged.
- check_render 33: mech_progression 32 (intermediate sampled at hero settle midpoint, node already final), photo_motion E21_23 (camera edit had not applied).
- Fixes: progression sample mid-fade (start+4); E21_23 camera 1.13 travel. Preflight PASS (zoom advisory 20).

## Round 6 render run 49763720886 (film a7ddbd3a, artifacts deleted 0, prerelease gone)
- Determinism 66/66, final_gates all PASS except unexpected_text 70 flags; check_render 2 INCOMPLETE (diagram node0 at frame 0, E21_36/E21_44).
- text-triage.json written bound to a7ddbd3a, 70 entries all period-signage (real signage: Liverpool/Senior Service bus, Beneficial Finance loan office; rest OCR garble).
- Fix: first diagram step floored 0.2s. Preflight PASS (zoom advisory 20).

## Round 7 render run 49776628561 film 98d12297 (artifacts 0, prerelease gone)
- Determinism 66/66, check_render 0 blocking, final_gates all PASS except unexpected_text 70 flags; text-triage.json rebound to 98d12297, local scan TRIAGE triaged.
- Agent viewed contact sheet every 20s: period bases throughout; Yamani Nov 1973, Simon 1975, Alpha Beta 1974, closed station, London bus, Fed plaque read correctly. Remaining defects: quote plate small; matte diagrams sparse (secrecy/treaty); pump dial huge/busy; exchange-rates board busy; reserve waffle small.
- 480p review copy 18.2MB. Sound: loudness/silence/black gates PASS on runner; local volumedetect pending at write.

## Evidence binding on r7 film 98d12297 (2026-12-16)
- Private upload https://youtu.be/hQMQmE3r_NE (private, not
  scheduled, not owner-approved).
- Samples binary matching scene-sample record cfe21413 found in
  packet build/samples.mp4 (no rebuild needed).
- Stills pack rebuilt from current stills (66 shots, 22 sheets)
  bound to shotlist 66cd54e5 + manifest 36a89828 + cues e50c064c;
  pack_sha256 cbb50df4.
- Cold triage r7: no external whole-film cold review exists
  (gemini-cold-r7.json absent); agent frame viewing of the final
  contact sheet recorded honestly, reviewed_duration_s 604.587,
  route agent-frame-viewing, factual_defects 0, accepted 4
  (quote plate small; matte diagrams sparse secrecy/treaty; pump
  dial + exchange board busy; reserve waffle small).
- Text-overlap report rerun bound to film 98d12297: verdict FAIL.
  Two headlines are verbatim 6-word narration sentences:
  E21_18 "RIYADH COULD NOT SPEND THAT FAST" and E21_65 "WATCH THE
  INCENTIVES, NOT THE MYTH" (transcript share 2/65 = 3.08%, under
  the validator 15% share cap, but the report verdict fails on any
  transcript-run surface). Release-evidence gate therefore FAIL
  (1 problem), down from 5. Fix requires rewording both headlines
  and a re-render, or an owner decision; the report was not edited
  to force PASS.

## Round 8 render run 49812008837 film bb75986c (2026-12-16)
- Headlines reworded: E21_18 "TOO MUCH, TOO FAST", E21_65/S60
  "FOLLOW THE INCENTIVES" (were verbatim narration). Shotlist
  2bb70e26, manifest aea24be2, preflight clean-tree PASS
  (zoom advisory 20), stills pack aea676f6, samples a7b1629b.
- Determinism 66/66, check_render 0 blocking. Runner final_gates
  exit 1: counter_film false positives E21_15/E21_47/E21_51/E21_52
  (period signage/building ink in value bbox; viewed pre-reveal
  frames show no plate/bare zero) + unexpected_text 70 untriaged.
  Counter root fix 5d4dc910 (digit-like interior discriminator,
  standing negative test, planted bare zero still FAILs); local
  counter rerun on exact film 29/29 PASS. Text-triage rebound to
  bb75986c, 70 period-signage, local scan TRIAGE triaged exit 0.
  Text-overlap PASS bound bb75986c, transcript_run_shots 0.
- Artifacts deleted count 0 (23 deleted), inputs prerelease gone.
- Agent viewed contact sheet every 20s + headline frames f160
  "TOO MUCH, TOO FAST" and f595 "FOLLOW THE INCENTIVES" clear;
  period bases throughout, numbers readable. Sound measured
  local loudnorm -14.67 LUFS, TP -1.41 dBTP; runner silence/black/
  sync/loudness PASS. Remaining defects: quote plate small; matte
  diagrams sparse (secrecy/treaty/final incentives); pump dial
  huge/busy; exchange-rates board busy; reserve waffle small.
- Gemini 3.8 Flash whole-film cold review obtained (480p copy,
  files/za46g2zdqmj6): thesis/diagrams/archival citations praised,
  no factual error alleged. Accepted: synthetic narration texture,
  no Nixon archival audio, opening cable illegible, unlabeled face,
  GAO small caps, June Twenty-Four ambiguity, 2025 reserve not
  marked estimate, koruna b-roll generic, Eurodollar leap dense,
  pump linger. Triaged cold-review-triage-r8.json R8-1..R8-7.

## Round 8 final — private viewing upload (2026-12-16)
- Film bb75986c uploaded PRIVATE for owner viewing:
  https://youtu.be/eeXtERqXsi0 (Studio eeXtERqXsi0). Not approved,
  not scheduled; no duplicate (catalogue current_film was r7
  hQMQmE3r_NE before this upload). Upload bound to sealed
  full_render hash; captions attached and read back 103 cues
  match; thumbnail T1 attached, read-back maxres 1280x720 viewed
  ("OIL FOR DOLLARS" custom thumbnail, not auto). Studio
  read-back: private, publishAt null, captions en standard.
- Catalogue current_film updated to eeXtERqXsi0 / bb75986c,
  owner_approved false, scheduled false.
- release_evidence_gate PASS (0 problems) on exact film
  bb75986c with samples a7b1629b.
- Contact sheet viewed again at final: period bases throughout,
  $2.90->$11.65 / $95B / 56% readable, no bare fabricated zero
  (pump dial 00 is period signage), no quote plate over eyes.
- Remaining accepted defects (owner decides as-is or fix):
  quote plate small; matte diagrams sparse (secrecy/treaty/final
  incentives, "ONE MEASURE MOVES" near-empty); pump dial huge/
  busy and lingers; exchange-rates board busy; reserve waffle
  small; synthetic narration texture, no Nixon archival audio;
  opening cable illegible; unlabeled face; GAO small caps;
  June Twenty-Four ambiguity; 2025 reserve not marked estimate;
  koruna b-roll generic; Eurodollar leap dense.
