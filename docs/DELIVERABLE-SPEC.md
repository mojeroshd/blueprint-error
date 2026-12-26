# DELIVERABLE SPEC — the ONE spec for the final film

**Status: SHIPPED with v2.11 Batch 13 (2026-11-27).** This
sheet is the human statement of every property the final
film must carry. The MACHINE values live in exactly one
file — `TOOLCHAIN/FROZEN_FORMAT_V1/src/deliverable-spec.json`
(schema `tal-deliverable-spec`): it is the single machine
home of every value asserted against the DELIVERED file,
and every gate that asserts such a value reads it from
there (`--spec`, defaulting to that path). Construction
contracts — how the file is PRODUCED, above all the
encode pin in `render_chunks.py` (the codec invocation,
preset and maxrate/VBV) — live with the producer and are
recorded in this written sheet (the Video codec and Rate
control rows); they are not spec values, and no spec
mutation moves them (narrowed Batch 14, red-team F-1.2
boundary). Changing a value in
that one file changes both `final_gates.py`'s and
`check_render.py`'s verdicts; no gate carries a second
copy (Batch 13 fixture B13-1/B13-2/B13-3 prove it).
Construction values — how shots are BUILT, not what the
delivered film must measure — stay in
`TOOLCHAIN/FROZEN_FORMAT_V1/src/limits.json` (the docpage
zoom family, counter windows, hold times, the shared
safe-margin geometry the layout engine and the checkers
both compute from, and `probe_start_offset_s`, a
checker-internal sampling parameter). A value belongs to
THIS spec iff a check asserts it against rendered or
delivered output.

Values were ratified by شورا in OQ-9, OQ-10, OQ-11
(`OQ11-RULING.md`) and OQ-12 (`OQ12-RULING.md`); the
pre-ruling draft of this sheet (in the v211 triage
directory) recorded 5 MISSING properties and 2 CONFLICTS —
all seven are resolved below, each marked with its
ruling. **Shipped masters are grandfathered**: E1–E10
were delivered under the values of their day (E10's
master, for example, averages 6.87 Mbps against the
8,000 kbps floor below) and are NOT re-opened; every
value here binds forward from Batch 13.
Grandfathering is a HUMAN disposition, recorded in
prose in the episode's own record — there is NO code
path for it (شورا Q5, Batch 16): no gate reads a
grandfathering flag, list or date to exempt a
deliverable from a value in this sheet, and the
Batch 16 suite greps the gate sources for
exemption-shaped branches against a pinned allowlist
so the absence stays proven, not merely asserted.

**Batch 14 amendments (2026-11-27, red-team fix batch):**
the flash row's region form (values unchanged); the
captions group removed from the machine spec (its values
live in this written sheet only — the JSON group had no
consumer); the intro's one-spec claim narrowed to the
delivered file, with construction contracts recorded as
the producer's; the media contract gains progressive
(field_order) as an asserted machine value.

**Batch 15 amendments (2026-11-27, Hark fix batch):**
the section-C black-screen row corrected to the
2026-11-23 recalibrated rule the code has carried since
(the sheet stated an unconditional FAIL the gate never
enforced); the face row's `resolution_limited` is
per-face (a sub-resolution face under an occluder is
INCOMPLETE even when other faces are found); the join
audio row rewritten for the deliverable bake (item A:
the trim is baked into the samples and a post-join
sync-offset proof replaces stream-copy identity on the
delivered file); the caption construction row now names
the spoken-bounds derivation and the ±100 ms assertion
in `publication_step.validate_srt`; two verdict-value
groups joined the machine spec — `probe_rules`
(check_render section B) and `small_speaker` (the
music check's secondary criteria) — each with
mutation fixtures in the Batch 15 suite.

**Batch 17 amendments (2026-11-28, B17-4):** the
safety/compliance values whose in-range spec values
could disarm their gates LEFT the machine spec for
code constants, at the same values this sheet
records: the A/V parity bound (50 ms —
`final_gates.AV_PARITY_MAX_ABS_S`), the loudness
band and true-peak ceiling (−15.5..−14.5 LUFS,
−1.0 dBTP — `final_gates.LOUDNESS_MIN_LUFS` /
`LOUDNESS_MAX_LUFS` / `TRUE_PEAK_MAX_DBTP`), and
the `av_parity`
and `loudness` groups are gone, and a spec
carrying them refuses at load. (The flash leg and
its spec group were deleted in the 2026-12-14
sunset; see the Video table.) Every remaining
numeric key in the machine spec carries a finite
plausibility range (schema meta-test, Batch 17
suite section B17C-4).

## Container / file

| Property | Target | Enforcement |
|---|---|---|
| Container | MP4, faststart (moov before mdat), no edit lists | `final_gates.py` media check (box walk) |
| Video resolution / rate | 1920×1080, 30 fps, progressive | media check (ffprobe) |
| Frame count | Decoded frame count == planned frame count, exact | `final_gates.py` frame_count (`--plan-frames`) |
| Video codec | H.264, High profile, Level 4.0, yuv420p, BT.709 tagged (primaries/transfer/matrix) | media check; the encode is PINNED in the library (`render_chunks.py` render_command: libx264 via Remotion `--codec h264`, `--pixel-format yuv420p`, `--color-space bt709`, `--x264-preset medium`) |
| Rate control | VBR: target 8,000 kbps, maxrate 25,000 kbps (inside High@L4.0 MaxBR), VBV ≤ 31,250 kbit (the L4.0 CPB cap; = 1.25× maxrate — Batch 16, شورا Q6: maxrate alone does not bound the buffer model). Gate floor: whole-file AVERAGE video bitrate ≥ 8,000 kbps, probe-verified. HRD: the pins are NAL-level values; when an encode SIGNALS HRD parameters in its SPS, the media check asserts the signalled bit_rate/CPB against these pins — plain x264 encodes signal none, and Remotion's render CLI exposes no x264-params pass-through, so production encodes currently signal none (named residual R-B16-Q6 in the Batch 16 ledger) | pins in `render_chunks.py` (`ENCODE_MAX_RATE`/`ENCODE_BUFFER_SIZE`) + machine spec (`media.video_maxrate_kbps`/`video_bufsize_max_kbit`); floor + HRD leg in media check |
| GOP structure | **Deliberate non-value** (OQ-11 item 1): not specified, not gated; recorded so the absence is a decision, not an oversight | — |
| Duration (absolute) | **Dormant** (OQ-11 item 3): duration is a derived display (frames ÷ fps). IF a duration check is ever built, its tolerance is ±1 frame (±33 ms) — written here so a future builder does not invent one | — |
| A/V parity | \|audio − video duration\| ≤ 50 ms | `final_gates.py` av_parity. Basis, measured 2026-11-27 (Batch 13 debt (c)(1)): the shipped pipeline's constant mux shortfall is −0.333 ms (−16 samples @48 kHz) on E9 and E10; E8 measures −6.667 ms (−320 samples), same sign and family, 7.5× inside the bound — the value stands |
| Determinism vs preflight | Normalised match (lib-2.17, programme item (g)): each probe is searched in a window (16 frames before / 4 after the nominal key frame, clamped to the shot); at the best-matching frame the structure must agree — raw changed pixels (max channel delta > 8) ≤ 40%, 32×18 block-mean diff ≤ 4.0 gray levels with ≤ 2% of blocks over 10, 96×54 thumbnail mean diff ≤ 10.0 with ≤ 2% of pixels over 16, edge disagreement ≤ 20%, translation vs the still ≤ 6 px. The single raw 0.5% threshold was retired: on E14's real probe set it failed 49 of 76 identical-content probes (probe-frame phase + encode/raster noise), so the check could only run as advisory noise | `determinism_check.py` (all values from the spec's `determinism` group) |

## Video

| Property | Target | Enforcement |
|---|---|---|
| Black events | ANY black event ≥ 0.15 s FAILS (spec `black.fail_event_s` 0.15; blackdetect d=0.05 = `black.detect_min_s`, pix_th=0.10); detector output is never explained away | `final_gates.py` black |
| Per-shot black screen | A shot with no real-image element whose midpoint frame is near-black AND flat FAILS: mean luma < 26.0 and stddev < 14.0 (0–255) — EXCEPT a text-only shot whose every element passed its section-B probe in the same run: its dark midpoint is the designed matte behind legible text, not a black screen (recalibration 2026-11-23, on the E1 calibration evidence: two QuoteCards at 21.5/11.1 and 21.7/12.2, fully legible; a failed or absent probe restores the FAIL). Batch 15 (§H F14): this sheet previously stated the FAIL unconditionally — the sheet was wrong, the code carried the recalibration; both directions are fixture-pinned | `check_render.py` section C (spec `render_checks`) |
| Centre content | Same midpoint statistic over the centre region: mean < 26 / std < 14 FAILS; chart plates use their own floors (mean < 8.0 / std < 6.0) | `check_render.py` section H |
| Frozen / still shots (photos) | Sampled PhotoFull/PhotoCard shots carry a camera path ≥ 0.14 with scale travel ≥ 0.10 | `check_render.py` section E |
| Highlight proof | For every banded DocPage shot: after the draw completes, the band's rect is warmer than its surround by mean R−B delta ≥ 6.0, and the undrawn part is still cold early in the draw (two-sided proof) | `check_render.py` section D; the same 6.0 is `pixel_oracle.py`'s band measurement — both read the spec |
| Highlight containment | The band contains its spoken lines' full ink with margin on every side and cuts no glyph of any nearby line (owner ruling 2026-11-25) | construction (Batch 8 ink-derived bands) + section D |
| Face coverage (OQ-12 basis) | Faces are derived from the RAW backing (YuNet ≥ 0.5, multi-scale, union across scales; 0.3–0.5 is a recorded review band, never silent). A face whose maximum derived on-screen width over the shot is < 2% of frame width is not a subject (1.5–2% is the logged glance band). Covering EITHER EYE is a violation at any area (eye = disk of radius 10% of derived width; occluders dilated by the 24 px transform-error bound at 1920; landmark validity fails closed, with the profile visible-eye + eye-band fallback before INCOMPLETE). Covered area ≥ 15% of the derived TRUE box is a violation (union of occluders from the first frame above zero opacity; frame-cropped faces use the visible portion as denominator; the worst frame decides). Every backing asset counts, document scans included; no raw backing → INCOMPLETE (fail-closed); faces < 11 px native are `resolution_limited` INCOMPLETE — per-face since Batch 15: a carrier whose floor-sized face would present below 11 px native is `resolution_limited` INCOMPLETE whenever an occluder overlaps it, even when other faces on the asset are found (found faces do not certify a hidden sub-resolution one). Covering the MOUTH is likewise a violation at any area (YuNet mouth-corner segment, mouth-band fallback; blocking — a quote attribution over Nixon's mouth shipped while only eyes were judged). Nose alone is not protected | `face_overlap.py` (+ `still_preflight.py` face layer). Written here only: these values live in face_overlap's constants and this sheet, never in the machine spec, because no second gate asserts them |
| Credit legibility at end state | Inside the credit box at the final hold: mean luma ≤ 70.0 and stddev ≥ 5.0 | `check_render.py` section F |
| DocPage content floor | At the landed frame, the visible page region's ink fraction ≥ 0.02 | `check_render.py` section G |
| Map registration | A MapShot's drawn line registers within 24 px at 1080 of its data path; ≥ 0.75 of sampled line points on-line; warmth delta ≥ 25 | `check_render.py` section I |
| Single-line text completeness | A single-line element's rendered ink span ≥ 0.88 of its expected width in its final hold | `check_render.py` section J |
| Text placement | No two text boxes overlap while both are visible; text sits inside the safe margins | `check_render.py` section A (margins are shared construction geometry in limits.json `global`, read by layout and checker alike) |
| Plate hug / lead | Hug-class plate padding within 8–32 px at 1080; a plate may lead its first word by at most 0.3 s | `check_render.py` sections A/C; `window_gates.py` plate_lead |
| Flash safety (photosensitive) | **Deleted 2026-12-14 sunset** — owner closed the topic 2026-11-30, report-only since, zero confirmed catches; the leg, spec group and `flash_check.py` are gone, legacy `flash=` checks pairs are accepted-and-dropped by release_check | — |
| Minimum legibility size | Minimum cap height **24 px at 1080p** for on-screen text classes, measured from font metrics (capHeight ÷ unitsPerEm × px size) — the owner's eye is the authority (demo B). Text inside DocPage scans is NOT bound. Below-floor classes are a post-merge DESIGN fix list, not a gate: credits 17.0 px, quote attributions 18.3 px, plate captions 19.7 px, chart labels 23.6 px. Shipped episodes are NOT re-rendered for this | written spec only (OQ-11 item 6); enforcement is the post-merge design fix, named here so it is not lost |

## Audio

| Property | Target | Enforcement |
|---|---|---|
| Integrated loudness | Target −14.5 LUFS; FAIL outside −15.5..−14.5 (OQ-9: never louder than the owner heard and approved). The draft's −15.5..−12.5 code band and the E10 record's "−14.5 ± 0.5" are both superseded by the ruling | `final_gates.py` loudness |
| True peak | FAIL above −1.0 dBTP, measured on the final encoded master (OQ-11 item 2; ±0.3 dB is meter accuracy and is never added) | `final_gates.py` loudness |
| Silence | No silence run ≥ 5 s anywhere (silencedetect noise=−50 dB, d=4.9) | `final_gates.py` silence |
| Audio stream | AAC-LC, 48 kHz, mono, ≥ 192 kbps (OQ-11 item 1: mono is the ONE deviation from stereo guidance, owner-approved by ear; 192 kbps is deliberate headroom, not a measured transparency threshold) | media check |
| Music bed level | Bed-to-narration ratio −21.0 dB ± 1.0 dB (owner order 2026-12-24, was −13.83 dB; OQ-10 resolves the draft's tolerance conflict: 1.0, not limits.json's old 1.5 — the dead ratchet copy in limits.json was removed in Batch 15; the spec is the one home), constant gain, real track, no follower; the bed's edges (14-frame fade-in, 0.75 s rotation crossfades, 2.75 s fade-out — `music_bed.build_bed`, recorded as `fade_windows`) are excluded from the ratio, which is measured on the bed body (Phase 2B) | `small_speaker_check.py` on mix stems (spec `music` group) |
| Music chain secondary criteria | Band loss ≥ −6 dB; mono-sum loss ≥ −3 dB; L/R correlation > 0.3; ≥ 90% of narration gaps ≥ 0.7 s recover the bed within 300 ms — verdict values, in the machine spec since Batch 15 (they were literals inside the checker) | `small_speaker_check.py` (spec `small_speaker` group) |
| Join audio handling | Chunk joins never re-encode (Batch 11). The DELIVERED file's audio is baked once at assembly (Batch 15, item A, under R-B13-1): the master is decoded honouring its edit list, cut/padded to the plan's exact sample count and encoded once to AAC-LC 256 kbps with the head trim IN the samples — the delivered file carries no edit list on either track, is faststart, and a post-join sync-offset proof (cross-correlation vs the master, bound = the spec's A/V parity ±50 ms) runs on the joined file inside `final_gates.py`; the verdict is recorded in the render run record bound to the final file's SHA-256 | `render_chunks.py` assemble_final + `final_gates.py` sync_offset |

## Captions

| Property | Target | Enforcement |
|---|---|---|
| Presence + verification | Captions (en) attached at publication and verified by READ-BACK: track list + cue-text comparison against the source SRT (captions.insert can report success with no track) | `youtube_upload.py` |
| Cue text fidelity | Served cue texts equal the source SRT's cue texts (whitespace-normalised, in order) | `youtube_upload.py` |
| Cue timing — construction bound | Each cue's start within ±100 ms of the sealed build alignment; each cue covers its sentence's last matched atom; cues never overlap (OQ-11 item 4a) | By DERIVATION plus a standing assertion: `episode_build.build_cue_spans` builds each cue from its sentence's own first/last matched atoms in the sealed alignment (cue_start/cue_end, riding beside the Batch-9 tiling spans, which are unchanged), and `make_cues` writes the SRT from those spoken bounds — cue 1 is not forced to 0.0 and no cue holds through a long silence. `publication_step.validate_srt` asserts every cue against the alignment's spoken span at the ±100 ms construction bound (Batch 15, §H F12; the older 333 ms owner tolerance still governs overlap/duration notes only). The value lives in this written sheet only — the machine spec carries no captions group (removed Batch 14, red-team F-1.1: the JSON group had no consumer) |
| Cue timing — acceptance bound | Each cue's start within ±0.5 s of the spoken word over the FINAL MASTER's audio, measured by an alignment independent of the build alignment (OQ-11 item 4b). **Citation, corrected at spec-writing time (Batch 13 debt (c)(3), primary sources read 2026-11-27):** the ±0.5 s figure traces to the DCMP Captioning Key's presentation-rate "borrowing" allowance of 15 frames before/after the audio (15 frames at 30 fps = 500 ms) — the Key states synchronisation itself only qualitatively ("approximately the same time as the audio"). The BBC Subtitle Guidelines v1.2.3 (June 2024) contain NO ±0.5 s figure: §5.2 allows anticipation/hangover up to 1.5 s and §5.4 forbids appearance more than 2 s after speech. Our bound therefore STANDS on the شورا ratification and the measurement below, and is STRICTER than the BBC's tolerances — it is not sourced from the BBC | Discharged on E10's master (Batch 13 debt (c)(2); this cell's wording corrected Batch 14, red-team F-5.2 — no re-measurement inside the bound is claimed): independent Groq whisper-large-v3 alignment over the final master mix aligns all 87 cues; 78/87 fall within ±0.5 s on the raw stamps. The 9 outliers are NOT resolved by that instrument: its focused-window re-measurement of them spanned −1.12..+0.54 s, and its pass-to-pass stamp jitter over the music bed reaches ~1.1 s, so the instrument cannot place them inside or outside the bound. The discharge rests on the chain instead: cue starts in the served SRT equal the sealed build span starts to ≤ 0.3 ms (exact); the span starts come from the build alignment over the clean narration text; and an ASR-free FFT cross-correlation of the narration stem against the master mix measures lag 0.0000–0.0003 s at 11 points across the timeline, excluding a systematic shift — the cues sit where the sealed alignment put them, and that alignment is anchored to the master |

## Content invariants (final layout / rendered frames)

| Property | Target | Enforcement |
|---|---|---|
| Element pixel probes | Every rendered element's sampled region must carry real content: per-kind (min stddev, min mean) — text/plate/band/path/chart/credit (5.0, —), photo/doc/map/backdrop (8.0, 14.0), matte (1.5, —). Verdict values, in the machine spec since Batch 15 (they were literals inside the checker) | `check_render.py` section B (spec `probe_rules` group) |
| Word-reveal sync | A word may reveal at most 0.05 s early / 0.20 s late against its ASR spoken onset | `word_sync_audit.py`; `still_preflight.py` (spec `word_sync` group) |
| First reveal | A shot with no real-image element shows its first text within 0.5 s of its start | `validate_shotlist.py`; `window_gates.py` first_reveal (spec `first_reveal` group) |
| Counter behaviour | Multi-value cards count CONTINUOUSLY through their anchors (stepped swaps are unrepresentable); a count's final value holds fully visible for its reading time | construction in limits.json (`count_min_window_s`) + layout/validator |
| Minimum hold | Text holds at least 1.2 s; reading time at 2.5 words/second | construction in limits.json `global` |
| Universal invariants | No overlay edge cuts any glyph; everything inside the frame after camera moves; no two text elements overlap; face coverage on photographic assets; minimum contrast/size — asserted over the final layout/rendered frames, independent of the builder's computation | the gates above |
