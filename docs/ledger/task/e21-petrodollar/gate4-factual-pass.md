# E21 — Factual pass (scene stage)

Checked 2026-12-12 against claim-verification.json (13 claims:
12 confirmed, 1 corrected) and the locked narration:

- Every on-screen figure is a claim-bound NumberCard anchor:
  $2.2 billion aid and $2.90 to $11.65 oil (C03), 6 million
  barrels a day imports (C05), $95 billion producer revenues and
  $14 billion Saudi rise (C04), $800 million Joint Commission
  projects (C07), 12.3% consumer prices (C11), 50-year claimed
  treaty term labelled never produced (C13), $116.8 billion
  Saudi Treasury holdings March 2016 (C10), $2 to $3 billion
  Treasury securities (C08), 64% to 56% reserve share (C01),
  88% FX transactions (C02).
- The fifty-year secret-pact claim is presented as a claim that
  was never produced, never as fact. June 1974 commission,
  September 1974 Treasury decision and December 1974 protocol
  are kept as separate mechanisms with separate dates.
- Labels name measure and date so no figure reads as a
  different statistic than its source.
- Portrait caption: Ahmed Zaki Yamani, Saudi petroleum
  minister. Handshake photo card: June 1974 Joint Commission
  captioned with the photo date and place (Nixon with King Faisal, Riasa Palace,
  15 July 1974, NARA 194585).
  
- Quote verbatim from locked narration and Nixon address:
  "suspend temporarily the convertibility of the dollar
  into gold" (C12).
- No asset is captioned with a place it does not show;
  later-dated backings carry no era caption. Mismatched
  candidates found on contact sheets were rejected and
  replaced or dropped (recorded in build/spec.py design).

Verdict: PASS — no factual defect found at scene stage.

## Triage verdicts

- F1 on-screen figures claim-bound: ACCEPTED — every NumberCard
  anchor carries its claim id and label measure/date.
- F2 banned fifty-year treaty claim: ACCEPTED — presented only
  as a claim never produced, never as fact.
- F3 portrait captions: ACCEPTED — Yamani named with role;
  Nixon/Faisal photo captioned with its own date and place.
- F4 quote verbatim: ACCEPTED — Nixon QuoteCard matches locked
  narration and the 15 August 1971 address text.
- F5 asset era truth: ACCEPTED — mismatched candidates rejected
  on contact sheets; later backings carry no era caption.
