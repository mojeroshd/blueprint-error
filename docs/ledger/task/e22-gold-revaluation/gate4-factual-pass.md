# E22 — Factual pass (D16, fresh-eyes, pre-samples)

Checked 2026-12-18 by an agent that did not build the episode.
Scope per brief: narration.md and every on-screen text/number in
shotlist.json (67 shots, all props strings and chart/flow values
extracted and read) against claim-ledger.csv (C01–C12) and
claim-verification.md/.json. No rendered samples/film existed in
the packet at check time, so this binds the shotlist, not a
samples file; the scene_sample seal must rebind file_sha256 to
the samples artifact (D16) and re-check the open items below on
frames. Nothing was fixed silently; findings are recorded open.

Bound inputs (sha256):
- narration.md 2ab3c5dbeb992eef7e83fd49170acd81ac54e66d68f68b9bce5e4df0e1706b9c
- shotlist.json 9be9ffe600a01cd9d20b914a4556cf18975cb8b14455f05765d8a3f8dd702c28
- claim-ledger.csv 9a92e7c3f2b95d8571eb38222d2cde3d3b49c92cd71f757ee8113c085c49e781
- claim-verification.json 7f79aa52074235b1c6dd8a6f8251042f25d6f3a52851c9ae822c532ddf3bb0a1

## Verified claim-bound (narration + on-screen)

- C01: 261,498,926 oz / $11,041M book (narration rounds to
  261M / $11B, S01/S07); report dated 30 Nov 2026 (S03);
  Fort Knox 147,341,858 oz = 56.3%, on-screen "56%" (S08,
  derived, not a ledger claim_value); locations West Point /
  Denver / FRBNY / Mint working stock (S09–S13, pool identity
  reads match; S10/S11 carry no label, identity rests on pool).
- C02: 8,133 vs Germany 3,350 (S14), narration "about 3,350";
  261.5M oz = 8,133.5 t checks arithmetically.
- C03/C04: $35 (1934), $38 (1972), $42.22 (1973), 31 USC 5117,
  "42 and two-ninths" (S04/S15/S17/S19/S20) all as ledger.
- C05: Feb 2025 "monetize the asset side" (S22), Mar 2025
  "we're not revaluing the gold" (S23, partial quote of the
  spoken full sentence) — dated, no signal-reading.
- C06 mechanism narration: Treasury owns, Fed holds ~$11B
  certificates, new certificates, Fed credits the difference
  to the TGA, appropriation required, Congress changes the
  statute (S24–S33). Narration is correct; see F1 for S28.
- C07: 261.5M oz × $3,674.54 = $960.9B ("nearly $1 trillion",
  S02), gain $949.8B ≈ "$950B" (S28/S30/S37). Narration dates
  the market price to December 2026.
- C08: FY2026 net interest $1.05T (S36/S37), debt above $40T,
  gain < one year of interest. See F3/F4 on presentation.
- C09: five countries / 30 years (S42, map highlights all
  five incl. Curaçao/Saint Martin per pool identity);
  Germany 0.4% / Italy 1.1% (S43), South Africa 2024 ~2%
  (S44), Lebanon 2002 11%, debt ratio rose (S45/S46);
  US potential ~3% of GDP spoken, not shown as a figure.
- C10: $20.67 paid 1933, $35 booked Jan 1934 (S48/S50/S51/
  S52/S63), $2.8B paper profit (S53), $2B ESF then $1.8B to
  IMF 1945 (S54), timeline 1933-04→1934-01 / 1934-02 (S55).
- C11: annual IG audit (S58), 1974 3 of 13 compartments
  (S59), Secretary inside 2017 (S60), no full independent
  count (S61), "unknown means unknown" (S62); 42 compartments
  sealed by 2008 spoken only. See F5 on "outsiders … twice".
- C12: S18 chart points 1973 $97.33 … 2025 $3,441.50, Nov
  2026 $3,821 all match ledger values; statute flat $42.22;
  source line distinguishes annual average vs Nov 2026
  monthly. Points are every-third-year samples of the annual
  series, line interpolates — acceptable, recorded.
- EndCard S67 "NEXT / FORT KNOX" matches the catalogue
  snapshot queue head (Fort Knox Gold Audit).
- Banned claims: none present unnegated ("not a secret plan"
  is the allowed negation; no missing-gold, confiscation,
  price-target or one-signature wording).

## Findings (open, not fixed)

- F1 (viewer-visible, mechanism diagram S28): MoneyFlow shows
  EXISTING CERTS $11B + NEW CERTIFICATES $950B flowing into
  "TREASURY GENERAL ACCOUNT $961B". The TGA is credited only
  the difference (~$950B, as the narration correctly says);
  $961B is the total certificates outstanding / market value,
  not the TGA credit. As drawn it overstates the cash by
  $11B and mislabels the target. Fix before samples: target
  $950B, or relabel target as total certificates.
- F2 (record drift): claim-verification.json binds
  claim-ledger.csv at f14b9d34…, current ledger is 9a92e7c3…
  (C12 chart claim added after verification);
  claim-verification.md does not cover C12. Also verification
  .md prices the market at $3,684/oz (value $963B, gain $952B)
  while ledger C07 says $3,674.54 ($960.9B / $949.8B).
  Narration/on-screen roundings survive both, but the records
  disagree; rebind and align the price.
- F3 (on-screen dating): S02 "NEARLY $1 TRILLION", S36
  "INTEREST: $1.05T" and S30 "$950 BILLION" carry no date on
  screen (narration dates them: Dec 2026 / FY2026). The
  avoid-list bans an undated trillion; on screen it is undated.
- F4 (overstatement): S65 "$1.05T EVERY YEAR" and the close
  "paying $1.05T a year" present the single FY2026 figure as
  a recurring annual amount. Ledger supports FY2026 only.
- F5 (wording): narration "Outsiders have entered the Fort
  Knox vault twice: … and the Treasury Secretary in 2017" —
  the Secretary is not an outsider; C11 supports the visit,
  not the "outsiders twice" framing.
- F6 (share framing): S38 donut (gain 2.5% / "THE DEBT"
  97.5%) and S46 donut (Lebanon gain 11% / "THE ECONOMY"
  89%) draw a ratio-to-a-total as slices of a whole; the gain
  is not part of the debt/economy. 950/40,170 = 2.36%, so
  "about two and a half percent" (narration + S38) rounds up;
  verification.md itself says 2.4%.
- F7 (minor bindings/labels): S20 "42 AND TWO-NINTHS" is
  claim-bound to C04, the figure is C03. S17 source line cites
  31 U.S.C. § 5117 for the 1934/1972 price history, which the
  statute does not contain (C04 source is Atlas of Money).
  S14 shows 8,133 / 3,350 with no "tonnes" unit on screen.
  S27 caption "GOLD CERTIFICATES — $11B · SPECIMEN" sits over
  a $1,000 specimen certificate (pool identity); mitigated by
  SPECIMEN, still readable as the specimen's value. S48
  caption "EXECUTIVE ORDER 6102 — 1933" sits over a surrender
  poster, not the order itself (pool identity). Narration
  names four of the five C09 countries; the fifth
  (Curaçao/Saint Martin) is on the S42 map but never named,
  so the spoken count does not add up for a listener.

Verdict: PARTIAL — narration and on-screen figures are
claim-bound except F1 (diagram mislabels the TGA credit) and
F3/F4 (undated/overstated presentation); F2/F5/F6/F7 recorded.
No unrecorded factual defect found beyond the list above.

## Triage verdicts

- F1 S28 TGA $961B: FIXED on screen 2026-12-18 (below).
- F2 verification/ledger hash + $3,674 vs $3,684: FIXED
  2026-12-18 (below).
- F3 undated on-screen trillion/interest/gain: FIXED on
  screen 2026-12-18 (below).
- F4 "$1.05T EVERY YEAR": FIXED on screen 2026-12-18;
  narration "a year" residual recorded (below).
- F5 "outsiders … twice" incl. Secretary: OPEN narration
  wording only — on screen already separated, no re-TTS
  done; decision needed if narration is to change (below).
- F6 donut share framing + 2.5% vs 2.36%: FIXED on screen
  2026-12-18; narration "about two and a half percent"
  residual recorded (below).
- F7 minor bindings/labels/count: OPEN (recorded, not in
  the F1–F6 fix round).

## Fix round 2026-12-18 (F1–F6, on-screen/records)

Narration was NOT changed and no re-TTS was done; narration.md
sha256 unchanged 2ab3c5db…. Shotlist rebuilt from build/spec.py
(67 shots), affected stills deleted and re-rendered
(S02/S28/S30/S36/S37/S38/S46/S65, 3 probes each), still_preflight
PASS (validator/layout/geometry/word-sync 17 reveals/face-overlap/
endcard; zoom-framing advisory FAIL 17 findings, same count as
before the round, non-blocking under the lean contract).
New bound inputs (sha256):
- shotlist.json 89ddd669c58b5a1c5f63e4c82ad9106b67ad610f887737f20b91f889360d10ac
- claim-ledger.csv b6262ab27ac98740cf15ecec805be055f3d6622983d426940e0e3e949624d20a
- claim-verification.json 13955176aa90c1d302e97be6a3d9632704275a1a61d596b8692582985852544d

- F1: S28 MoneyFlow2 (EXISTING $11B + NEW $950B → TGA $961B)
  replaced. MoneyFlow2 requires 2–6 sources summing to the
  target, so a single-difference flow into the TGA cannot be
  drawn with it (LimitError on render); written downgrade to
  AreaCompare "TGA GETS ONLY THE DIFFERENCE", EXISTING CERTS
  $11B (C06) vs TGA CREDIT $950B (C07), source line dated
  Dec 2026 price. $961B no longer appears on screen.
- F2: claim-verification.json rebound to the current ledger
  (sha above) including C12; claim-verification.md now covers
  C12 (item 12). Price reconciled to the fetched source:
  $3,674.54/oz on 2026-12-17 (excerpt-c07), 261,498,926 oz =
  $960.9B, gain $949.8B ≈ $950B; the $3,684/$963B/$952B in
  verification.md was a transcription error, corrected and
  noted there and in the JSON notes. Ledger C07 aligned
  (963B value removed, 960.9B/949.8B stated). C12 source
  bound as S-C13: World Bank workbook fetched via
  scripts/source_fetch.py (research/sources/full-c13.xlsx +
  provenance-c13.json + transcription-c13.txt); its gold
  column (803 monthly cells 1960M01–2026M11) diffs 0 against
  gold-price-series-c12.csv (sha256 29ed3a33…), and annual
  averages recomputed from the monthly values match every
  ledger C12 value (1973 97.33 … 2025 3441.5, Nov 2026 3821).
  claim-verification-binding.json and line-text_lock.json
  rebound to the new verification sha.
- F3: dates on screen — S02 "NEARLY $1 TRILLION · DEC 2026",
  S30 "$950 BILLION · DEC 2026", S36 "FY2026 INTEREST:
  $1.05T" (also S37 label "FY2026 INTEREST", S38 source
  "· FY2026", S28 source "Dec 2026 price").
- F4: S65 "$1.05T EVERY YEAR" → "FY2026 INTEREST: $1.05T",
  reveal re-anchored to the spoken "interest". Residual:
  narration close still says "paying one trillion, fifty
  billion dollars a year in interest" — the FY2026 figure
  presented as a yearly amount in speech. Changing it needs
  a narration edit + re-TTS of part 2; not done, flagged.
- F5: no on-screen change needed — S59 "1974 / 3 OF 13
  COMPARTMENTS" and S60 "2017 / TREASURY SECRETARY INSIDE"
  already separate the visits and never say "outsiders".
  Residual OPEN: narration "Outsiders have entered the Fort
  Knox vault twice: … and the Treasury Secretary in 2017"
  mislabels the Secretary. Fixing it needs a narration edit
  + re-TTS of part 2; not done, flagged for decision.
- F6: S38 title "GAIN = 2.4% OF THE DEBT", segments
  REVALUATION GAIN 2.4% / DEBT (FOR SCALE) 97.6% (949.8/
  40,170 = 2.36%); ledger C08 aligned to 2.4/97.6. S46 title
  "GAIN = 11% OF ECONOMY", segments ONE-TIME GAIN 11% /
  ECONOMY (SCALE) 89%, centre LEBANON 2002. The large slice
  is now labelled as the denominator for scale, not a whole
  the gain is part of. Residual: narration says "about two
  and a half percent" against on-screen 2.4% — spoken
  rounding, recorded; changing it needs re-TTS, not done.

## Triage dispositions (structured, 2026-12-18 scene_sample seal)

- F1: ACCEPTED — fixed on screen (S28 AreaCompare, TGA
  CREDIT $950B; $961B removed). Evidence: fix round above,
  shotlist 89ddd669, preflight PASS bound to that shotlist.
- F2: ACCEPTED — fixed in records (verification rebound
  incl. C12, price reconciled $3,674.54). Evidence: fix
  round above, claim-verification.json 13955176.
- F3: ACCEPTED — fixed on screen (DEC 2026 / FY2026 dates
  on S02/S30/S36/S37/S38/S28). Evidence: fix round above.
- F4: ACCEPTED — fixed on screen (S65 FY2026 INTEREST);
  narration "a year" residual OPEN, recorded above, needs
  narration edit + re-TTS part 2; not viewer-breaking
  (figure itself claim-bound to FY2026), fix-next-time /
  owner decision.
- F5: ACCEPTED — OPEN narration wording only ("outsiders
  twice" incl. Secretary); on screen already separated
  (S59/S60). Needs narration edit + re-TTS part 2; not
  viewer-breaking, flagged for decision.
- F6: ACCEPTED — fixed on screen (2.4% / scale labels);
  narration "about two and a half percent" residual OPEN,
  recorded above; spoken rounding vs 2.36%, not
  viewer-breaking.
- F7: ACCEPTED — OPEN minor bindings/labels/count,
  recorded above; none viewer-breaking, fix-next-time.

No finding REJECTED. Open residuals F4/F5/F6/F7 are
recorded, not waived silently; publication hold applies
only to viewer-breaking defects (شورا 2026-12-16).
