# E3 Silver Bridge — pre-render review packet (NO render dispatched)

Title: Silver Bridge Fell at 41% Load — One Hidden Crack
Thumbnail text: NO BACKUP (local proof only; Google Flow final by parent on Pro account)
Duration: 588.058s (9:48.058), 108 shots, avg 5.44s, photo 63.6%, Kinetic 6, Timeline 0
Audio: Charon two-part, uniform tempo 1.07 pitch-preserved (raw 10:21 -> 9:48), seam 278.252-279.852s, last word 582.372s, silent EndCard 583.372-588.058s
Music: Your Suggestions (Unicorn Heads) + EBB (Density & Time), REL -20.88dB, master -14.51 LUFS / TP -1.50

Review inputs: stage2/script-locked.md, stage2/review-audio.mp3, stage2/contact-sheet.jpg (+1..4), stage2/captions.srt, package/thumbnail-local-proof.jpg + previews, package/metadata.json, package/description.txt

BLOCKERS before render:
1. E4 queue-head card_title not supplied -> EndCard generic "NEXT INVESTIGATION", endcard preflight INCOMPLETE. Set catalogue queue head, retitle EndCard, rerun stills for EndCard + preflight + repackage.
2. Validator FAIL 1: director seam derivation uses raw Part1 journal duration (299.25s incl. rejected r1) vs tempo-adjusted seam 278.252s. Needs parent/Hark ruling: accept tempo+seam, or remove tempo (film ~10:27, over 10:00 target), or toolchain seam-derivation fix.
3. Validator INCOMPLETE 2: S6 plate-over-numeric unmeasured for E03_014 (33 specimen) and E03_095 (15 Gallipolis) NumberCard backings; measurer refused both. Package verify-inputs refuses on this. Fix by swapping those two backings to measurable images + restill/preflight/repackage, or region measurement accepted by toolchain.
4. 4-account pre-render review (3 Google + 1 Qwen) not run by this subagent; human listen pending (ASR+waveform only). Listen for Kanauga/Gallia/Greiner/eyebar, voice seam at 04:38-04:40.
5. MEMORY.md now says title 40% / "9 days after inspection" — locked script + fact-check say 41% of design live/traffic load and Dec 6 maintenance visit (not inspection). Parent to reconcile; do not revert to 40%/inspected wording without NTSB check.
6. Image-to-line: captions/credits truthful, but some backing choices are thematic context (modern town/rail/memorial, NTSB secondary-fracture figures). Reviewers inspect contact sheet; sweep-fix weak matches. Distinct real visuals used: 34 (03/04/39 excluded: tiny/false-face resolution; 07 aerial excluded: false face; 13 capped 1 use: false face on crop c). AreaCompare repeats at close (BARS/SPANS/STRENGTH) due asset-capacity; reviewers may flag.
7. Samples (3x20s 960x540) not built.

Render inputs zip: package/render-inputs-e03.zip, 237 files extracted, sha256 in package/package.log. DO NOT dispatch until blockers 1-4 resolved and render authorised (max-r2).
