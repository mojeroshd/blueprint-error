# Stage hard rules — the operational checklists

> Operational copy, not a new source of rules. The canonical text of every
> rule below is its cited source; this file states no rule of its own. Where
> this file and a source disagree, the source governs and this file is the
> defect (docs/RULES.md, C38). Adopted by owner decision, 2026-11-20
> (docs/DECISIONS.md): the scattered standing rules are consolidated here as
> one short checklist per production stage, the machine-checkable rules are
> enforced by the episode-state gate, and production runs through that
> system only — no side scripts bypassing the plan/gate machinery.

How enforcement works:

- `[machine]` — the episode-state gate reads the value from the stage's own
  record entry and fails closed (`scripts/episode_state.py`, core
  `TOOLCHAIN/SYSTEM/scripts/python/episode_state.py`).
- `[attestation]` — DELETED form (era deletion, 2026-12-11):
  zero attestation rules block in the one ruleset.
  Every former attestation rule is `[line]`, `[machine]`,
  or `[advisory]`, and an attestation line (`done`, `na`
  or `waived`) is refused if present at every episode
  number and date. Closed packets are hash-only and
  never re-judged, so their sealed attestation form is
  history, not a live form.
- `[line]` — covered by the production line: the rule's
  fact is read from its producer/read-back artifact
  bound as line evidence (docs/PRODUCTION-LINE.md); no
  agent-authored receipt exists.
- `[advisory]` — judgement with no tool producer: recorded as
  a note, never a tick, never blocking. Each advisory
  rule is named with its recorded reason in
  `ADVISORY_ATTESTATION_REASONS` (episode_state.py) — no silent
  demotions.
  `[machine]` includes the converted rules (M1, M3, F1, P1, P2, P3,
  P7) whose attestation was deleted because a machine
  check enforces them. The tag sets are pinned against the code tables
  by test; drift fails CI.
- Rule applicability keys to the stage entry's FIRST seal time — the moment the entry
  was first recorded, stored immutably; re-recording a stage never
  moves it. The entry's declared `date` is a data field, checked
  against the seal: a declared date more than 24 hours earlier than
  the first seal is refused unless a row of the exceptions register
  records the backfill. Era deletion (2026-12-11): the
  governance/grandfather split is deleted — every open entry
  faces the same checks whenever sealed, marker or no marker;
  closed packets verify hash-only and are never re-judged.
- Rule ids (T, M, X, V, D, F, P) are local to this file and exist so the
  gate and the record can name a rule in one token.

Release authority (flip, owner ruling 2026-12-10; docs/DECISIONS.md, THE
FLIP): the six release categories — claim/source
correctness, per-image permission, design-time framing, word-sync on the
sealed narration, film integrity, final viewing — decide release
(six gates, owner approved 2026-12-19; every other check reports only),
recomputed on the exact film bytes with an
independent cold pass and the owner's approval bound to the film hash.
The eighteen former blockers (nineteen at the flip; `upload.qc_block` was deleted in verification round-2 Batch 1) are advisory:
they still run and report, they do not block, and where one
of them appears below (D15, F8, F9, V1's count) its line states the
advisory force for flip-era entries; the old seal decides nothing new
and a pre-flip publication ruling cannot substitute for the recompute. Entries sealed
before the flip keep the form and force of their date; closed pre-flip
packets verify hash-only.

Cross-stage rules, enforced by the state-record mechanics themselves rather
than by attestation: read the recorded lessons and rules for a
stage before designing any method for it;
record every stage in the episode's one hash-bound `episode-state.json` —
work without the record is off-pipeline and invalid (AGENTS.md); run the
production-line stations as recorded internal checks, bind the owner's final-viewing
approval to the exact film hash, and seek owner approval otherwise only
for the sensitive list — deleting a video, the channel or a GitHub repository, or a
blocker unsolvable after genuine search (docs/RULES.md, C16); provider errors follow the one rule in
docs/RULES.md C18.

Production line (owner order, 2026-12-10; era deletion family 6, 2026-12-11): docs/PRODUCTION-LINE.md is the one ordered line; every open stage entry carries its ticked `line_checklist` (23 items — packaging + previous-distribution join the topic station, docs/PRODUCTION-LINE.md; no episode-era skips — the full item set applies to every open episode, from E2 onward) binding producer/read-back artifacts directly, or waived on a register row; judgement items are advisory notes, and the seal refuses an unticked stage, which also blocks recording the next stage. Publication enforces the line: `set-visibility` refuses unless every stage passes under current rules. Closed packets are hash-only.

Gate-file integrity (owner decision, 2026-11-22; docs/DECISIONS.md):
any change to this file, to `scripts/episode_state.py` or its core
module (`TOOLCHAIN/SYSTEM/scripts/python/episode_state.py`), or to the
Frozen Format limits, validators, negative tests or goldens lands in a
commit that touches nothing else; the commit message carries the
five-move summary — threshold moved / test made easier / checker
silenced / work unfinished / exception appeared, each answered yes or
no with one line; and a loosening never shares a commit with the work
it unblocks.

## Topic (state stage: topic)

- T1 — Pick a source-backed engineering, industrial, aviation or space failure with an official investigation record (USCSB, NTSB, NASA, NIST or equivalent) and a clear human decision at its centre, for a primarily American audience. [advisory] Source: docs/RULES.md [K23]; docs/CHANNEL.md. Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused.
- T2 — Open the claim ledger with the brief: give every claim its source quotation, document and page; record unsupported claims as gaps. [line] The typed production line covers this rule for every open entry (docs/PRODUCTION-LINE.md); an attestation line is refused. Source: docs/RULES.md [K03].
- T3 — Label every input's origin honestly (`native_collection`, `agent_fetched`, `owner_supplied`, `gemini_youtube_url`); never present an owner-supplied input as native or agent-fetched. [advisory] Source: docs/RULES.md [K04]. Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused.
- T4 — Preserve exact source entity names and roles; where sources conflict, record a gap instead of silently choosing. [advisory] Source: docs/RULES.md [K19]. Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused.
- T5 — Update the series catalogue (docs/series-catalogue.json) at this stage: when the episode's topic is committed, its topic leaves the queue (a topic committed out of order moves to the queue head, so the head is always the next episode in production); at publication the episode is appended to `published` in order. The maintenance act is attested here; its consequence is machine-enforced at the scene station by the still_preflight EndCard layer, which reads the record — not the episode's own outputs — and refuses a card that names a published topic in any field (kicker, title or subline, on any template) or a NEXT card that fails to name the queue head's card_title or names the in-production episode's own topic; the layer binds the catalogue's SHA-256 into the preflight record, and the seal requires the zoom-framing / EndCard bindings (layer verdicts, receipt-tool hashes, catalogue hash against the canonical catalogue) for every open scene_sample entry (era deletion family 4). [line] The typed production line covers this rule for every open entry (docs/PRODUCTION-LINE.md); an attestation line is refused. Source: docs/DECISIONS.md, 2026-12-04 (root-fix gates; gate repair round); TOOLCHAIN/FROZEN_FORMAT_V1/tools/endcard_check.py.
- T6 — Record the station-1 (topic) demand evidence for the exact target query before the topic locks: one strong signal blocks — outlier evidence (`scripts/gate1_outlier.py`) meeting the proven-audience floor (docs/RULES.md K25, the one home of the floor numbers; floor derived from the 2026-12-11 queue evidence gap: kept minimum 47,412 views, dropped maximum 41,639). Autocomplete (`scripts/gate1_autocomplete.py`) and Trends (`scripts/gate1_trends.py`) are advisory: bound if recorded, never required. For every open entry the topic seal machine-checks the outlier artifact (dated, typed, hash-bound, exact query, producer record with payload_sha256) and the floor, no exceptions-register row waives T6 (red-team 2026-12-11); the seal refuses otherwise. Relevance: a comparable counts when its title or description carries a query term or a declared topic subject term (`demand_evidence.subject_terms`, 1-12 terms, each appearing in the topic brief artifact; an unrelated comparable or an invented subject term refuses). A topic stage sealed under prior gate code stays valid on re-verify while its entry and evidence bytes are unchanged (hash-bound); new seals face the current rule. Closed packets are hash-only. [machine] Source: docs/DECISIONS.md, 2026-12-10 demand evidence; simplification + relevance fix 2026-12-11.

## Comparison (state stage: comparison)

- M1 — Fetch competitor transcripts (top videos for the target query; cap 5 relevant + 2 outliers, simplification 2026-12-11) by agent retrieval and record origin, method, retrieval date and exact-file SHA-256 for each; never wait on the owner (K25). [machine] Source: docs/RULES.md [K25]. Audit finding 1 (owner order, 2026-12-10; era deletion family 5): for every open entry the comparison seal additionally machine-checks the packet — a typed transcript artifact (transcripts/manifest.json typing a transcript with origin/method/date/SHA-256, hash-true to the preserved bytes, or a transcript provenance document of the same shape) AND a comments artifact (comments.json/comments.md, or under evidence/) must stand in the packet, or an exceptions-register row waiving M1 for this record's comparison stage must exist; the seal refuses otherwise. Closed packets are hash-only and never re-judged under this check. Verifier item 2 (2026-12-10): that floor was too thin — E18 sealed with 1 of 5 selected competitors' transcripts + 6 comments in total. For every open entry the seal machine-checks the per-competitor floor (era deletion family 6): the comparison entry carries `comparison_evidence` {`competitors`: [{`video_id`, `transcript` {`artifact`, `sha256`, `origin`, `method`, `date`} XOR `no_captions` {`method`, `date`, `detail`}, `comments` {`artifact`, `sha256`, `count`, `route`}}]} naming every selected competitor (non-empty, none twice), each with a typed hash-bound transcript artifact preserved in the packet or a recorded no-captions record, AND a comments artifact from the standing commentThreads route or a permitted_fallback route (`scripts/comment_mining.py`, `timeledger.comments.v1`; the binding's `route` and the artifact's own source both name commentThreads or permitted_fallback, the artifact's `video_id` matches the competitor) with the recorded `count` equal to the comments actually preserved — zero comments recorded honestly as count 0 over an empty list passes; empty-text rows do not count. Or an exceptions-register row waiving M1 for this record's comparison stage must exist; the seal refuses otherwise. Closed packets are hash-only and never re-judged under the floor.
- M2 — Record the comparison as content — covered angles, gaps, omissions, competitor errors and our truthful treatment difference; never treat titles or tone as the comparison. [advisory] Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused. Source: docs/RULES.md [K05].
- M3 — Finish and record the comparison before any Text Lock is recorded. [machine] Source: docs/RULES.md [K25]; AGENTS.md (episode state record). WS5 (2026-12-10): machine-enforced; the attestation line is refused if present for every open entry.

## Text (state stage: text_lock)

- X1 — Record the independent story-craft review sheet before the lock: eight items, each PASS or FAIL with quoted evidence from the script; a bare tick is invalid. [advisory] Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused. Source: docs/DECISIONS.md, 2026-11-19 (story-craft review sheet); docs/story_craft.md.
- X2 — Fix and re-review every FAIL and every independent-review watch item, or record an explicit waiver as a row in the Exceptions register (owner and expiry mandatory), before sealing the lock. [advisory] Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused. Source: docs/DECISIONS.md, 2026-11-19 (story-craft review sheet); docs/LESSONS.md, L353.
- X3 — Map every claim and number in the narration to the claim ledger; allow only declared roundings, verified against the precise sourced value. [line] The typed production line covers this rule for every open entry (docs/PRODUCTION-LINE.md); an attestation line is refused. Source: docs/DECISIONS.md, 2026-11-19 (declared roundings, option B); docs/story_craft.md, sheet item 8.
- X4 — Bind a duration plan to the actual script; never stretch, pad or speed the narration to hit a duration target. [advisory] Source: docs/story_craft.md (adaptive duration, v17). Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused.
- X5 — Verify every verbatim quotation in the narration as an exact substring of its cited source. [line] The typed production line covers this rule for every open entry (docs/PRODUCTION-LINE.md); an attestation line is refused. Source: docs/RULES.md [K03] (source quotation for every claim; mechanical form proven in the Episode 6 Stage 1 record). X5 is line-covered as tagged for every open entry and an attestation line is refused.
- X6 — Follow the locked story format: the narration follows docs/STORY_FORMAT.md — eight sections in order, shares within the flex rule, no section skipped without a row in the Exceptions register. Applies to text locks recorded on or after 2026-11-22. [advisory] Source: docs/STORY_FORMAT.md; docs/DECISIONS.md, 2026-11-22 (story format locked). Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused.
- X7 — Declare every planned QuoteCard in the text_lock evidence as a 'quotes_plan' file (a JSON list of {text, source} entries); every planned quotation must be a contiguous passage of the locked narration, so a quote the narration does not speak fails at text lock, not at scene stage. The plan binding is required text-lock data whenever X7 binds the entry (its adoption date derives from the v2.10 release; there is no separate date trigger and no opt-in), and the declared passages are the quotations the gate verifies — against the locked narration here and against the source corpus under X5. [line] The typed production line covers this rule for every open entry (docs/PRODUCTION-LINE.md); an attestation line is refused. Source: docs/DECISIONS.md, 2026-11-25 (v2.10 fix round; lab F-QUOTE-1); v2.11 Class C, 2026-11-26. X7 is line-covered as tagged for every open entry and an attestation line is refused.
- X8 — Complete the factual/claim verification BEFORE the text locks: every claim and number in the narration checked against its source, verdicts recorded per claim (supported / corrected / removed), no unsupported or unresolved claim standing. For every open entry the text_lock seal machine-checks it (era deletion family 6): the entry carries `claim_verification` {`artifact`, `sha256`} binding a typed artifact (schema `timeledger.claim-verification.v1`: `date` on or before the lock, `narration_sha256` equal to the locked narration bytes — a missing narration file fails closed — non-empty `claims` [{`id`, `verdict` supported/confirmed/corrected/removed, `source_evidence` referencing `sources`}], empty `unresolved`, and `claim_ledger` {`artifact`, `sha256`} binding the packet's claim-ledger.csv). Source authenticity (verification round-2 Batch 2): `sources` holds one source-evidence record per source {`id`, `locator`, `snapshot` {`artifact`, `sha256`}, `pinpoint` [, `transcription` {`artifact`, `sha256`}]} — the fetched snapshot (archive/print: preserved snapshot/photo + transcription) hash-bound in the packet, the quoted pinpoint substring-matching the snapshot/transcription text, and a fetch-provenance record {artifact, sha256} per source produced by `scripts/source_fetch.py` {tool, url, final_url on the same registrable domain, http_status, response_sha256, snapshot_sha256 matching the bound snapshot, excerpt + excerpt_offset (non-excerpt snapshot equals the response; excerpt bytes verified verbatim in the response at fetch time), fetched_at within [2020-01-01, verification date + 1d]} (red-team 2026-12-11) — a hand-placed snapshot, a plausible invented URL, or an invented pinpoint refuses (audit 2026-12-11), and ledger/claim source strings must match the referenced locator. Every verified id stands in the ledger; every ledger claim is verified, removed/banned in ledger status, or exempted on a fixed reason code (`not-in-narration`, `duplicate-of-verified`) or an applicable `X8-EXEMPTION` register row — free-text exemptions are deleted. Every figure in the locked narration, digit or spelled out in words for TTS (units/teens/tens/hundred/thousand/million/billion, hyphenated), binds a ledger value through the X3 narration-numbers machinery; every bare year in a date position is accounted by a ledger claim stating it or a `date` figure exemption; every relative comparison ("nearly as much again", "twice as much", "doubled") is declared in `comparisons` against a verified ledger claim; figure exemptions stand only on reason codes (`date`, `episode-number`, `section-reference`, `page-reference`, shape-checked) or an `X8-EXEMPTION` register row. The exact E18 wrong line ("Sixty-three million in 1778, and nearly as much again in 1779") fails here; the corrected line passes. Or a register row waiving X8 must exist, narrowed: stage-scoped to this record's text_lock, carrying an `approved` date, and named in docs/DECISIONS.md — the whole check cannot be waived silently. The seal refuses otherwise. Closed packets are hash-only and never re-judged under this check. [machine] Source: docs/DECISIONS.md, 2026-12-10 (claim verification before text lock; E18 B-3) and 2026-12-11 (verification round-2 Batch 2: spelled figures, source authenticity, exemption codes).

## Voice (state stage: voice)

- V1 — Synthesize the locked narration in TWO planned parts (owner ruling 2026-12-12; a one-part legacy take refuses at every episode), split at a section/breath boundary near the middle, same voice/style, joined seamlessly; alignment verified on the joined narration. Cap: up to 10 attempts per part, then rotate to the next Gemini key (docs/RULES.md [K06]); `checks.synthesis_requests` is the main-take count (2 for a clean two-part narration) and `checks.repair_requests` counts per-part regenerations of a part carrying an acoustically proven defect — word/sentence splices are retired (owner ruling, 2026-11-22) — each repair logged with its defect proof and post-repair verification in the voice record referenced by `checks.repair_log`; never retry automatically beyond the cap; a quota or rate-limit error follows docs/RULES.md C18. This count is advisory at the seal for every open entry, not stage-blocking; journal/count agreement and repair adjudication still bind, and the production-line narration_two_part item is the deciding form. [machine] Source: docs/RULES.md [K06].
- V1a — From Episode 10 (owner order 2026-12-31) the whole VO is ONE locked voice session: every segment carries the same voice id, model and settings (`voice_dispatch.voice_lock_refusal` refuses a plan or journal that differs; `voice_hygiene.py voice-lock --journal` re-checks the journal), the joined VO passes ONE EQ/room-tone/loudness chain once over the whole stem (`voice_hygiene.py chain`, −16 LUFS; `check_vo_chain` refuses per-segment chains or per-part loudness matching), and the TTS text is normalized first (`audioflow.spoken.normalize_narration`: a slash pair such as 11/12 is spoken "eleven-twelve"; ambiguous technical abbreviations expand from AUDIO_ALIASES.json `abbreviations`). [machine] Source: docs/DECISIONS.md, 2026-12-31 (broadcast standard).
- V2 — Deliver the whole episode in one flat, consistent voice style, exactly "Investigative, conversational" (docs/RULES.md [K07]); never vary style per section; allow only minimal inline bracket tags on individual words or sentences. [line] The typed production line covers this rule for every open entry (docs/PRODUCTION-LINE.md); an attestation line is refused. Source: docs/RULES.md [K07].
- V3 — Default audio route is docs/RULES.md [K07] (one home: model, voice, style, alignment, fallback rule). [line] The typed production line covers this rule for every open entry (docs/PRODUCTION-LINE.md); an attestation line is refused. Source: docs/RULES.md [K07].
- V4 — Bind the audio plan to the Text Lock receipt and to the request caps in code before any synthesis runs. [line] The typed production line covers this rule for every open entry (docs/PRODUCTION-LINE.md); an attestation line is refused. Source: docs/RULES.md [K06].
- V5 — Run the internal listening check (alignment verification and machine review) plus a listen-through at every section join, and record both before handoff export; a clean transcript diff does not clear a seam. [advisory] Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused. Source: docs/RULES.md [K06]; docs/DECISIONS.md, 2026-11-20 (voice direction reversed); docs/LESSONS.md, L359.
- V6 — Repair a proven misread by regenerating the WHOLE part (the narration is two parts — V1; word/sentence splices are retired — owner ruling, 2026-11-22); never let ASR disagreement alone authorize resynthesis. [advisory] Source: docs/RULES.md [K22]; docs/DECISIONS.md, 2026-11-22 (voice method amendment) and 2026-12-02 (single-take rule recorded); docs/LESSONS.md, L358. Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused.
- V7 — Exclude ASR words with impossible timestamps from alignment, record each exclusion with its reason, and count excluded words as uncovered. [line] The typed production line covers this rule for every open entry (docs/PRODUCTION-LINE.md); an attestation line is refused. Source: docs/RULES.md [K26].

## Scene design and samples (state stage: scene_sample)

- D1 — Designate two or three hero moments in the design and give them disproportionate craft (parallax, atmosphere, scored music in acts; no chapter-cut sound effect, S27). [advisory] Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused. Source: docs/DECISIONS.md, 2026-11-20 (lever 10).
- D2 — Carry the series motif: the Blueprint Error navy + amber identity, the recurring schematic/DocPage evidence look, and the closing accountability Ledger in the same card style every episode. [advisory] Source: docs/CHANNEL.md; docs/STORY_FORMAT.md. Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused.
- D3 — Show chains and flows as map flow; never use the two-big-black-boxes chain treatment. [advisory] Source: docs/DECISIONS.md, 2026-11-20 (map-flow standard). Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused.
- D4 — Use only licensed published content (PD, CC0, CC BY or CC BY-SA), period-accurate to about ten years, and never repeat an image within the episode. Image-stage discovery: search Arkivism (arkivism.com) as the discovery front-end before archive-by-archive hunting and record `arkivism_searched: Y/N` in the pool record (N only with the reason); Arkivism's public-domain label is a pre-filter, never proof — every image's licence binds from the ORIGINAL source page only, never from Arkivism's label. [line] The typed production line covers this rule for every open entry (docs/PRODUCTION-LINE.md); an attestation line is refused. Source: docs/RULES.md [S06]; docs/DECISIONS.md, 2026-12-05 (Arkivism adopted) and 2026-12-10 (image-stage checklist).
- D5 — Credit external archival evidence on screen on its own shot; decorative stock / generic atmosphere art is banned (S23); never use AI images of real people, of real places presented as real, or of documents. A document quote is the verbatim line typeset large in code on a QuoteCard (exact match to the proof-checked source quote) plus a small source-scan chip with its citation (`props.source_chip {file, citation}`); never a full-frame or reading-size page scan (S23 amendment 2026-12-30; validator-enforced from Episode 10). [advisory] Source: docs/RULES.md [S23]; docs/RULES.md [S06]. Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused.
- D6 — Hold every on-screen text fully revealed for at least its reading time: words ÷ 2.5 per second, with a floor of about 1.2 s. [machine] Source: docs/DECISIONS.md, 2026-11-20 (text-hold minimum); tag changed [attestation] → [machine] by the post-E8 fix build (شورا decision, 2026-11-24): the gate reads the hold from the preflight window-gate results bound into the stage record — the hold computation the validator already runs over the sealed shot list.
- D7 — Highlight exactly the spoken words and lines, on body text only — never chapter titles, running headers or whole-section bands — and set typography over busy backgrounds on a backing plate. [advisory] Source: docs/DECISIONS.md, 2026-11-20 (highlight rule tightened); docs/LESSONS.md, L356. Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused.
- D8 — Give each scene one explanatory job — initial state, meaningful action, readable payoff — with at least three labeled parts attached to the objects they name, understandable with the sound muted. [advisory] Source: docs/RULES.md [S25]. Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused.
- D9 — Plant the next episode's question in the final ~20 seconds. [line] The typed production line covers this rule for every open entry (docs/PRODUCTION-LINE.md); an attestation line is refused. Source: docs/DECISIONS.md, 2026-11-20 (lever 12).
- D10 — The music bed covers the whole film: when a track ends, the next rotation track is placed on the timeline; the bed never runs out before the film ends (docs/RULES.md [S27]). [advisory] Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused. Source: docs/RULES.md [S27].
- D11 — Open cold on the strongest moment or question in the 0:00–0:15 cold open — a concrete open loop before any exposition (owner 2027-01-01, docs/storytelling-recipes.md) — and keep every frame moving: animate data and concepts instead of showing static tables or stills where motion can carry them. [advisory] Source: docs/DECISIONS.md, 2026-11-20 (levers 1–9). Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused.
- D12 — Stage the complete episode set once at sample time and run the full stage test set before the samples are reviewed; render three 20-second samples (beginning, middle, end) at 960x540 plus 1080p stills for text readability. The samples half is MEASURED, not attested (v2.12 item 6): the scene-sample record's `deliverable` block names the samples file by SHA-256 with its declared resolution, fps, frames, duration, episode duration and the three excerpt windows (beginning, middle, end), and the gate probes the file itself — 960x540, 30 fps, and a total duration equal to the sum of the three excerpt windows (60 s unless the middle window's cue snap lengthens it — E15's middle is 28.71 s over one unbroken cue, total 68.71 s; the seal judges the windows against the one implementation's recomputation from the recorded cues, never against a flat 20 s per excerpt) — and fails on any disagreement between the declaration and the measurement (E12's record declared 1920x1080 and was marked done; a declaration is not a measurement). The 1080p-stills half is measured by the stills/preflight machinery. Measured for every open entry (era deletion family 3, 2026-12-11: no measurement-era gate; closed packets hash-only). The samples are built by the ONE sample path (programme items (e)+(m)): the windows come from the single implementation (`sample_windows.py`) computed from the rule and the narration's cue boundaries — the builder cuts exactly its output and the seal recomputes from it — the samples are cut from the episode's FULL MIX (the builder measures the bed and fails closed on a narration-only file; owner rule, 2026-12-04), the build publishes the set atomically with ONE completion manifest last, and the deliverable block — generated from the manifest, never declared beside it — names the manifest as `completion_manifest` {file, sha256}; the gate consumes the manifest: it recomputes the windows from the cue spans the manifest records, binds the manifest's measured output hash to the deliverable, and cross-checks the manifest's cues hash against the bound preflight record's. [machine] Source: docs/RUNBOOK.md (sample-time full-set staging); docs/CHANNEL.md (operations); v2.12 item 6 remainder (D12 measurement); whole-system synthesis §2e/§2m (2026-12-05).
- D13 — REMOVED (2026-12-06): sample-stage web cold review deleted; do not record `cold_review` for a scene_sample entry. [machine] Source: docs/DECISIONS.md, 2026-12-05 (removal).
- D14 — REMOVED (2026-12-06): sample-stage stills web review deleted; do not record `stills_review` for a scene_sample entry. [machine] Source: docs/DECISIONS.md, 2026-12-05 (removal).
- D15 — Keep text-page flat backing at or under 40% of runtime: a pool text page (document) used as backing under any template other than DocPage counts as flat backing, a DocPage subject treatment does not, and the mix is read from the `asset_mix` section of the preflight record bound into the stage record the same way as D6 (a missing binding or mix is BLOCKED); the only exception is a row of the exceptions register waiving D15 for this episode's scene_sample stage. D15 is advisory at the seal for every open entry, not stage-blocking (era deletion family 5) — the mix still measures and reports through the gating producer. [machine] Source: owner ruling, 2026-11-24 (asset-mix gate); docs/DECISIONS.md, 2026-11-24 (asset-mix gate D15).
- D16 — Run the fresh-eyes factual viewer pass on the DELIVERED FILM (six-gate item 20; core for every open episode, no advisory era): an agent that did not build the episode reads the finished film against the intent records (locked text, claim ledger, series catalogue, production queue) and verifies every on-screen date, figure and name and the EndCard promise; the scene_sample entry carries `factual_review` {`file_sha256` equal to the delivered film's SHA-256 — never samples.mp4 or the scene_sample artifact — `routes`, `triage_ref`} with the triage-resolution hash-binding mechanism (the triage_ref must resolve to the real structured triage file; entries sealed by the current tooling also store `triage_sha256`). Seal order: (1) seal scene_sample before the render — D16 is INCOMPLETE/advisory there, a sample-bound pass satisfies nothing; (2) render the film; (3) re-record scene_sample with the factual review bound to the delivered film hash; (4) seal full_render, then final_package — D16 is core at both. After a re-render, refresh the dependent seals as a consistent set in the same stage order (scene_sample with D16 re-bound to the new film, then full_render, then final_package); verification refuses the mixed intermediate state until the set is refreshed. Applies to every open entry (closed packets hash-only). [machine] Source: the cold-review skill (fresh-eyes factual viewer pass, 2026-12-04); six-gate item 20 (2026-12-19); seal-refresh order CodeRabbit 6430690138 (2026-12-20).

### Shot-list hard gates from Episode 3 (template diversity, silent EndCard)

Operational copy of docs/RULES.md [S24] (Phase 2A/2B owner orders,
2026-12-26; docs/DECISIONS.md). These are pre-render checks in
`TOOLCHAIN/FROZEN_FORMAT_V1/tools/validate_shotlist.py`
(`check_template_diversity`, `check_silent_endcard`); they run
wherever the validator runs (the scene station's preflight
included), report on the core check ids
`validator.template_contracts` and
`validator.narration_coverage_tiling`, and block (exit 1).
Episodes 1-2 are sealed and never re-judged; the gates bind every
shotlist from Episode 3. They add to, and never replace or weaken,
the mandatory single-reviewer review (Gemini web (`Neon`, `Thinking level: High`), pre-render and post-render;
docs/RULES.md [A15] is its one statement), and they do not touch
the music balance (REL −21.0 dB ±1.0).

- Template diversity — over the non-EndCard shots:
  PhotoCard/PhotoFull at most 70%; KineticStatement and
  TimelineChart2 at most 3 uses each per episode; never two
  KineticStatement shots back to back; at least 4 distinct
  animated templates from src/templates.tsx: BarChart, LineChart,
  DualLineChart2, AnimatedLineChart, WaterfallChart2, SlopeChart2,
  AreaCompare, ShareDonut2, UnitGrid2, TimeBreakdown2, MoneyFlow2,
  MapShot, DocPage, QuoteCard, NumberCard2. BarChart's own ban
  still applies wherever it binds.
- Visual plan (owner order 2026-12-26, from Episode 3) — the scene
  plan draws actively from docs/SCENE-AS-EVENT.md and the full active
  template library instead of defaulting to flat zooms, hard cuts and
  3-box chains. Pick by the line's job: the underused animated charts
  (WaterfallChart2, SlopeChart2, DualLineChart2, MoneyFlow2,
  TimeBreakdown2, UnitGrid2; also AnimatedLineChart, ShareDonut2,
  MapShot on a real basemap, QuoteCard); 2.5D depth via
  `props.parallax` (`tools/prep_parallax.py`) on key hero photos
  whose mask cleanly separates the subject; `props.diagram` with
  `layout: 'loop'` or `'web'` (`fray: true` on a broken link or
  failure) synced to narration beats, not only `chain`;
  `shot.transition_in` (dissolve/push/wipe) at chapter and section
  shifts, and a multi-keyframe `props.camera_path` where one photo
  carries several focal beats; `DocPage` with a `props.passage`
  highlight band and auto-zoom on real, legible archival documents
  (episodes before 10; from Episode 10 documents use the QuoteCard
  + source-chip format below).
- Cinematic floor (owner priority override 2026-12-29, HARD pre-render
  gate from Episode 8; E01–E06 closed and E07 in flight, never re-judged) —
  `validate_shotlist.check_cinematic_floor` plus the photo cap in
  `check_template_diversity` block the shotlist (core check
  validator.template_contracts) unless, over the non-EndCard shots:
  PhotoCard/PhotoFull are at most 55% (70% before Episode 8); at
  least 4 shots carry `shot.transition_in` of kind dissolve, push or
  wipe (a cut never counts); at least 2 shots carry real cinematic
  motion — `props.parallax` with at least 2 layers of distinct files
  and depths, or a `props.camera_path` with at least 2 distinct keys;
  and, when the episode has any DocPage, at least one DocPage carries
  a real highlight band (`props.passage` / `props.band_derived`), not
  all `band_none`. These floors are validator-only (check_render and
  the Actions join are unchanged). Use at least one asset-less
  black-and-gold QuoteCard per episode for a key quote: a QuoteCard
  with no `shot.asset` draws its backdrop from the QUOTE_BACKDROPS
  bank (src/layout.mjs) — encouraged, not gated.
- Visual allowlist (owner order 2026-12-30, HARD pre-render gate
  from Episode 10; earlier episodes, E09 included, are never
  re-judged) — `validate_shotlist.check_visual_allowlist` blocks the
  shotlist unless every shot template is typed, either a photo
  template (PhotoCard / PhotoFull / PhotoSplit, each binding a
  raster) or an explicit non-photo component (charts, HeroObject,
  NumberCard, KineticStatement, QuoteCard, MapShot, EndCard,
  DossierCastGrid, PrimaryArtifactCard, FlowNetworkDiagram,
  MapLocationZoom, CodeSpecTerminal).
  DocPage is in neither list: the positive visual spec's document
  format (1) below refuses it from Episode 10. Photo quality and
  pacing are NOT judged here (owner dedupe 2026-12-30): the unified
  hero photo floor (5) and the pacing/opening rules (2)–(3) below
  are the single source of truth, so each defect fires once.
- Positive visual spec (owner order 2026-12-30, HARD pre-render gate
  from Episode 10; E09 West Gate is the latest episode, E01–E09 keep
  the rules they were judged under, closed episodes never re-judged) —
  `validate_shotlist.check_visual_pacing`, `check_document_format`,
  the photo cap in `check_template_diversity` (core check
  validator.template_contracts) and `check_hero_photo_quality`
  (validator.asset_binding_audit, with `--assets-dir`) block the
  shotlist unless, over the non-EndCard shots:
  (1) document format — no DocPage shot and no pool `document` asset
  as any shot's full-frame `asset`; a document quote is a QuoteCard
  whose verbatim line (`props.quote`, held to the locked narration by
  the text-fidelity gate) is typeset large in code, with the scan as
  a small top-right chip `props.source_chip {file, citation}` (file
  in the pool, citation non-empty) — provenance, never the reading;
  (2) pacing — no gap longer than 6.0 s between consecutive visual
  events from 0:00 to the end of the last non-EndCard shot (the
  silent EndCard is exempt), where a visual event is a shot start or
  an in-shot SCENE-AS-EVENT beat: a qualified diagram's `at`/`steps`/
  edge `at`, a real compare's item/delta `at` (seconds or
  `{word: i}`) and a HeroObject stage/ledger-entry `at`; camera moves (`camera`, `camera_path`, `parallax`)
  and text reveals do not reset the gap;
  (3) opening — the first shot starts at 0:00 and carries a diagram/
  compare beat before 5.0 s or is an animated data template (charts,
  MapShot, NumberCard2, AreaCompare — not a slideshow), and a visual
  event lands inside (0, 5.0) s: never a static PhotoFull/PhotoCard
  with only a Ken Burns camera or camera_path;
  (4) photo cap — PhotoCard/PhotoFull/DocPage at most 30% (the
  channel mix is ~80% coded visuals / ~20% hero archival photos;
  55% for E08–E09, 70% before E08); the director pass's asset-backed
  runtime >=55% floor applies only before Episode 10;
  (5) hero photo quality — the one photo-quality check: every
  photo-role raster (a PhotoCard / PhotoFull / PhotoSplit asset, or a
  raster bound as a photo background to another template; never a
  QuoteCard `props.source_chip`, an `.svg`, MapShot, EndCard, a pool
  `visual_type` diagram/chart/vector/document/map on a non-photo
  template, or a generated in-house card) is at least 1200 px wide
  and 540 px tall, has at least 32 populated grey levels (a level is
  populated when it holds >= 0.1% of the pixels) and at least 15% of
  its pixels in the midtones (luminance 64–191); one finding per bad
  file. Photos are measured on disk: run the validator with
  `--assets-dir` (still_preflight does); a missing directory or file
  is INCOMPLETE, never a pass. From Episode 10 a photo the hero
  floor refuses is not reported again by the E03 1-bit/xerox scan
  check.
  Proof suite: `tools/visual_spec_negative_tests.py` (CI).
- Silent EndCard — every episode ends on a silent EndCard: the last
  shot is an EndCard, no EndCard carries cue_ids, and the EndCard
  starts at least 0.8 s after the last spoken word ends in the
  sealed narration alignment (`narration-alignment.json`, token and
  atom `end`). Pad the final cue's span with that silence so the
  last narrated shot ends there. An alignment that cannot measure
  the last word (absent, or its final token untimed) is INCOMPLETE,
  never a pass.
- Visual defects (`check_visual_defects`, owner order 2026-12-26
  after the E3 render) — asset clones: two or more shots whose
  files share one stem once a trailing -a/-b/-c/-d (or _a.._d) is
  stripped, and "— DETAIL" / "— CLOSE-UP" captions on such
  repeats; 1-bit / xerox scans: with `--assets-dir`, an asset whose
  grey pixels sit over 85% below 20 or above 235 (both ends
  present), or whose frame is over 75% blank white (generated
  in-house cards are not judged); dummy MapShot paths: two or more
  MapShots with the same `path.points`, or points all within 0.025
  of the straight chord; internal strings: "fact-check" in an
  on-screen source/credit, a "RECAP" prefix on an on-screen
  title/label, and a repeated AreaCompare (before.value,
  after.value) pair.

Data-to-template map — which data goes to which template:

| Data the line carries | Template |
|---|---|
| one series over time | AnimatedLineChart (drawn on its spoken beats) or LineChart |
| two series diverging or converging | DualLineChart2 |
| before and after per named item | SlopeChart2 |
| shares of one whole | ShareDonut2 |
| an x-of-100 proportion in units | UnitGrid2 |
| money moving between named parties | MoneyFlow2 |
| a total built up or drawn down step by step | WaterfallChart2 |
| how a period or total splits over time | TimeBreakdown2 |
| two magnitudes compared as areas | AreaCompare |
| dated events in sequence | TimelineChart2 |
| one headline figure counting against a comparison anchor | NumberCard2 (NumberCard for a static figure) |
| a document is the evidence | QuoteCard + `props.source_chip` (verbatim line typeset, scan as a small chip; DocPage only before Episode 10) |
| verbatim words are the evidence | QuoteCard |
| a tweet/post, an email, a newspaper headline or a court / engineering filing is the evidence | PrimaryArtifactCard (the artifact's exact words, spoken phrase highlighted — never guessed) |
| a people / cast breakdown (2–5 named people, role, key fact, status) | DossierCastGrid (portrait optional: monogram fallback; spotlight on the spoken beat) |
| geography, a route or a region | MapLocationZoom (the canonical locator / zoom map; MapShot remains only for sealed episodes' raster maps) |
| who passed what to whom: a money / decision / load-path chain between 3–6 named parties, one link broken | FlowNetworkDiagram (MoneyFlow2 when the amounts are proportional shares) |
| a code line, config flag, database record, spec / standard clause or terminal log is the evidence | CodeSpecTerminal (the real excerpt, cited; the spoken token marked on its exact line — never guessed) |
| a claim with no number, place or document (only with a qualifying event) | KineticStatement |
| the named person, place or object | PhotoCard or PhotoFull (30% cap from Episode 10; 55% E08–E09; 70% before) |
| the next episode's question | EndCard (silent, last) |

### Broadcast standard from Episode 10 (owner order 2026-12-31)

Positive specifications; E09 and earlier are sealed and never
re-judged, E10 FIU Bridge is re-rendered under them. Shot-list rules
live in `TOOLCHAIN/FROZEN_FORMAT_V1/tools/validate_shotlist.py`
(`BROADCAST_STANDARD_FROM_EPISODE = 10`) on existing core check ids,
so preflight exits 1 on a finding.

- Structured copy (`check_authored_copy`, validator.text_fidelity) —
  every QuoteCard callout declares `props.quote.origin`: `authored`
  (typeset shotlist copy, set upright) or `document` (a verbatim
  official line with `quote.source_ref` or a `source_chip`, and
  `quote.sync {cue, word}` on the exact spoken word). Authored copy
  that reuses narration reuses a whole phrase, boundary to boundary.
- Polarity (`check_copy_polarity`, validator.text_fidelity) — every
  negation the narration speaks about an item stays in that item's
  screen copy; a diagram node's `status` carries its polarity
  (positive + `check`, inked gold; negative + `cross` | `stamp`, inked
  status red) and its words agree (NOT QUALIFIED, MISSING, FAILED TO
  CLOSE); a node stating a violation/omission/missing item wears a
  negative mark.
- Source-credit corner (`tools/geometry_check.mjs`) — every source
  credit sits in the one lower-left corner of the safe frame, never on
  the EndCard, at least 16 px from branding, and never touches chart or
  diagram geometry or other text.
- Accurate charts (`check_chart_quantities`, validator.template_contracts)
  — comparison charts carry a title naming the quantity and unit and
  every item's label and exact valueText; a stated N% change draws two
  true magnitudes in the ratio 1 ± N/100 (100 vs 125 for +25%), never N
  of 100; a count stated in the chart copy equals the items drawn (or
  their total).
- Orientation lock (`check_spatial_orientation`) — an episode with
  spatial diagrams declares `orientation {left, right}` once at the top
  of the shotlist; hero cross-sections and diagrams read in it.
- Hero anchors (`check_hero_anchors`) — 2–3 HeroObject cross-sections
  (distinct `chart.section_id`, each `member.source` citing the real
  section), at least one licensed archival photo and one synced
  document quote.
- Generic metaphors (`check_generic_metaphors`,
  validator.asset_binding_audit) — the maintained
  `GENERIC_METAPHOR_RULES` table refuses a snapping box-beam, waves
  under a land structure, an unlabelled scale, an empty conference
  circle and an envelope for a voicemail.
- Music acts (`tools/music_bed.py --acts`) — 3–4 acts, hook → (build) →
  tension → breath, tiling the film; non-breath acts within ±1 dB of
  the body (the REL −21.0 dB ±1.0 balance holds); the closing breath and
  every declared casualty window at ≤ −12 dB or silent; breaths and act
  ramps are excluded from the level/balance measurement.
- SFX (`music_bed.check_sfx_cues`) — no chapter-cut slap/shutter class;
  a cue is declared with motivation ui | scene, a reason, ≥ 12 dB under
  the narration and ≥ 0.5 s from any chapter cut.
- Review — every 540p and 1080p render gets the Tier-1 broadcast audit
  (six pillars, P0/P1/P2 timestamped defects) in docs/skills/cold-review.

## Full render (state stage: full_render)

- F1 — Run the full render only after the scene station's checks pass, with the recorded scene sample verified against the episode state (boundary: docs/RULES.md C17, its single home). [machine] Source: docs/RULES.md [C17]; docs/RULES.md [S29]. WS5 (2026-12-10): machine-enforced; the attestation line is refused if present for every open entry.
- F2 — Route the render through the guarded render entry point only; install nothing and fetch nothing from the network during a render. [line] The typed production line covers this rule for every open entry (docs/PRODUCTION-LINE.md); an attestation line is refused. Source: docs/RULES.md [S38]; docs/RULES.md [S40].
- F3 — Render in timeline chunks; verify and hash each chunk before the next begins; join the chunks by stream-copy concatenation. Render privacy has one home, docs/RULES.md K09: while the repo is public the Actions route exposes inputs and film artifacts only for the render window (1-day retention, cleanup deletes the inputs prerelease, agent deletes run artifacts after the pull) — there is no separate chunk-prerelease rule and no chunk upload outside that window. [line] The typed production line covers this rule for every open entry (docs/PRODUCTION-LINE.md); an attestation line is refused. Source: docs/RUNBOOK.md (full render, chunked path); docs/RULES.md [K09].
- F4 — Deliver the accepted bytes without re-encoding; keep the render deterministic. [advisory] Source: docs/RULES.md [S29]; docs/CHANNEL.md. Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused.
- F5 — Six gates decide release; a new check is advisory by default and blocks only as core evidence of a gate (docs/RULES.md [C03]). [advisory] Source: docs/RULES.md [C03]. Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused.
- F6 — Review the moving video against the full channel rubric and the final checks, and record that review; stills alone never pass this stage. [line] The typed production line covers this rule for every open entry (docs/PRODUCTION-LINE.md); an attestation line is refused. Source: docs/RULES.md [A15]; docs/RULES.md [S29].
- F7 — Deliver the full render to the owner only with a recorded independent cold pass over the exact delivered file and the owner's final-viewing approval bound to that file's hash: the stage entry carries `cold_review` {`file_sha256` equal to the stage artifact's recorded SHA-256, `routes`, `triage_ref`}, the coordinator's triage of every finding (accepted / rejected-with-evidence / sample-context) is recorded with the stage record, and a re-render invalidates both the cold pass and the approval. The one reviewer is Gemini web (`Neon`, `Thinking level: High`) (owner ruling 2026-12-29), recorded by name in `routes`; every finding is frame/audio-verified on the delivered file before it is accepted. The `triage_ref` must resolve to the real structured triage file, and entries sealed by the current tooling also store its SHA-256 as `triage_sha256` (audit 2026-11-22, item H). For every open entry the final_package seal binds the same structured F7 evidence, and the six-category release decision derives final viewing from it (era deletion family 5); closed packets are hash-only. [machine] Source: docs/DECISIONS.md, 2026-11-22 (cold-review gate) and 2026-12-10 (THE FLIP); docs/RULES.md [A15]; the cold-review skill.
- F8 — The episode's stills pack (contact sheets of every shot's probe stills, tools/build_stills_pack.py) is assembled and measured by the deterministic stills/preflight machinery before the full render, and its independent review — recorded as `stills_review` {`pack_ref`, `pack_sha256` equal to the assembled pack's SHA-256, `routes`, `triage_ref`, `muted_probe`}, with the muted-viewer probe's expected readings from the shot list and every mismatch triaged in the record — is advisory at the seal for every open entry: it runs and reports, it does not block the render (era deletion family 5; viewer protection is carried by the deciding framing and final-viewing categories). The pre-render reviewer is Gemini web (`Neon`, `Thinking level: High`) (owner ruling 2026-12-29), its findings frame-verified on the stills. A changed shot list or still invalidates the pack. The scene_sample D14 refusal of a bound stills review still binds. [machine] Source: docs/DECISIONS.md, 2026-11-23 (early-detection layer) and 2026-12-10 (THE FLIP); the cold-review skill.
- F9 — The determinism spot-check must PASS at the join: the render record bound as the stage artifact carries a `determinism_check` / `spot-check` gate outcome of PASS with `probes_compared` ≥ 1 — the normalised comparison (temporal search window + structural match, values in the deliverable spec's `determinism` group) ran against the preflight key stills, which the checker resolves relocatably and verifies against the record's bound hashes. A FAIL, a BLOCKED or a missing outcome blocks at the render join for every open record (era deletion family 4); at the seal the spot-check is advisory for every open entry (era deletion family 5) — it runs and reports inside film integrity. [machine] Source: whole-system synthesis §2g and docs/DECISIONS.md, 2026-12-05 (programme item (g), lib-2.17).

### Render fast path (`max-r2`, owner-approved toolchain exception 2026-12-29)

The standard two-render path is: **Render #1 at `540p`** — dispatch `render.yml` with `resolution: 540p` (Remotion `--scale=0.5`, 960x540, identical 16:9 layout, full-quality audio); the film arrives as `final-540p-draft.mp4` with a `.draft.json` sidecar and goes straight to the single reviewer, Gemini web (`Neon`, `Thinking level: High`), with no 480p proxy transcode — Pass 1 of the Neon High review, which ALWAYS invokes the installed Gemini skill `youtube-documentary-qa` (docs/skills/cold-review/SKILL.md, owner order 2026-12-31) → **the one fix commit**: every verified defect is triaged [FIXABLE IN CUT] or [SYSTEMIC], and ALL fixable P0 defects plus the top 3 fixable P1 defects are fixed in ONE single commit ([SYSTEMIC] defects are logged for the owner, never fixed in the episode) → **Render #2 at `1080p`** (`resolution: 1080p`, the default) — Pass 2 of the Neon High review (`youtube-documentary-qa` again) and the YouTube Private upload. That is the hard max-r2 ceiling: there is never an automatic Render #3; any fixable P0 still present after Pass 2 is escalated to the owner with its timestamps and the proposed fix, and no re-render happens. On a 540p draft the 1080p pixel-sharpness/OCR verdicts are advisory only (check_render's core lines, final_gates `eye_framing`, `counter_film` and the `unexpected_text_scan` blocking class); audio, duration and film-integrity legs (frame_count, av_parity, silence, black, media with the geometry scaled to 960x540, sync_offset, the join proofs and the determinism spot-check) still block. A draft is never uploadable: `youtube_upload.py` refuses — fail closed — any file named as a draft, carrying a draft sidecar, under 1080 lines high, or whose height cannot be probed. The 1080p path, `check_render.py` and `still_preflight` are unchanged. The RENDER CAP below counts the 540p draft as Render #1; a GREEN 540p draft is not the cap's stop point — the one fix commit and Render #2 at `1080p` are the standard path (both still owner-directed and each on a new commit).

RENDER CAP (owner order 2026-12-26, hard operational rule): maximum 2 renders per episode. After the first GREEN render, or after render #2 whatever its outcome, the agent STOPS automatically and dispatches no further `render.yml` run until the owner explicitly approves it in writing. Never dispatch `render.yml` without a new git commit carrying the fix the next render is meant to prove (re-running the same commit is not a fix round). A render dispatched against these limits is a process violation, whatever its verdict. IDENTICAL RE-RENDER (owner order 2026-12-28, F4): after a failed run, `package_render_inputs.py` refuses a re-render whose TOOLCHAIN/ tree and failing shots' shotlist.json + manifest.json records are byte-identical to the recorded failed run (`tools/rerender_guard.py`, docs/RUNBOOK.md); `--allow-unchanged` is for transient CI retries only.

## Publication (state stage: final_package)

- P1 — Upload as private, then schedule in the next free cadence slot (docs/RULES.md C16, one home); never upload directly as public. [machine] Source: docs/RULES.md [C16]; docs/RUNBOOK.md (YouTube upload). WS5 (2026-12-10): machine-enforced; the attestation line is refused if present for every open entry.
- P2 — Verify with `channels.list` that the upload token sees the Blueprint Error channel (`@BlueprintError`, channel ID `UCnws7pyKBB_3JG5Dzx0PxBA`) before any upload; never upload with a token bound to another channel. [machine] Source: docs/RUNBOOK.md (OAuth picker rule); docs/LESSONS.md, L352. WS5 (2026-12-10): machine-enforced; the attestation line is refused if present for every open entry.
- P3 — Deliver captions as a separate `captions.srt`, never burned in, and verify the inserted captions track by read-back before claiming it exists. [machine] Source: docs/RUNBOOK.md (captions delivered as separate captions.srt, verified by read-back); docs/DECISIONS.md, 2026-11-10 (SRT in the publication package); docs/LESSONS.md, L351. WS5 (2026-12-10): machine-enforced; the attestation line is refused if present for every open entry.
- P4 — One title + one thumbnail by default (owner, 2026-12-11; docs/RULES.md [K24]): one story-first title (K24; HANDOFF.md packaging) — a recognizable disaster/entity anchor inside the first ~40 characters plus a specific number or contrast as the twist, at most 55 characters (K24 amendment 2026-12-30), never a dry textbook frame ("Explained", "What Was ..."); the query's subject words are the anchor, its question frame is never required (Phase 2B packaging order, 2026-12-26, replacing the former query-led title wording). One Flow prompt x4 composed for the phone (docs/skills/channel-taste/SKILL.md), best image picked, typeset exactly 1280×720 with at most 3 words of thumbnail text sharing under 50% of the title's words; the focal subject covers at least 40% of the frame; the thumbnail proof (`thumbnail_contract.py proof --anchor A --focal-bbox x0,y0,x1,y1`) refuses a title over 55 characters, without its anchor or a digit/spelled number/contrast marker, or with a banned frame, and a focal box under 40% of the frame, and writes real 320×180 and 160×90 previews beside the proof, which the reviewer inspects; the uploader reports an over-cap title as an advisory (docs/RULES.md [C03]). Validator requires >=1280×720 decodable JPG/PNG, at most 2,000,000 bytes, never artificially enlarged. Three concepts + Test & Compare only past the K24 threshold. Studio post-upload order has one home: docs/PRODUCTION-LINE.md station 7 (`studio_order`). [line] The typed production line covers this rule for every open entry; an attestation line is refused. Source: docs/RULES.md [K24]; docs/thumbnail-policy.md. Permanent packaging rules (owner 2027-01-01, docs/storytelling-recipes.md): title under 55 characters with a curiosity gap or concrete contrast (K24's cap above stays the mechanical check); thumbnail one focal face/object + at most 3 bold mobile-legible words, zero ad-suitability trigger words (no "DEAD", "KILLED").
- P5 — Before publication the final film stands on its final checks and the independent cold pass over the exact delivered file (F6/F7), inside the six-category release decision (docs/RULES.md [C03]); the one reviewer is Gemini web (`Neon`, `Thinking level: High`) (docs/RULES.md [A15], owner ruling 2026-12-29), every route actually run recorded by name in `routes`. Audit finding 5a (owner order, 2026-12-10): the final_package seal stands only with the same typed F7 evidence — its entry carries `cold_review` {`file_sha256` equal to the full_render film hash it packages, `routes` (the reviewer route actually run), `triage_ref`, `triage_sha256`} — and the triage hash is mandatory in the typed artifact at both stages; earlier final_package entries are never re-judged. The former Gemini API machine-QC mandate and its upload accounting block are deleted entirely, legacy route included (scatter-audit Batch B, 2026-12-10; verification round-2 Batch 1, 2026-12-11); waiver rows W6/W8 are deleted as dead (E12/E13 are closed, hash-only packets). [line] The typed production line covers this rule for every open entry (docs/PRODUCTION-LINE.md); an attestation line is refused. Source: docs/DECISIONS.md, 2026-12-10 (THE FLIP; scatter-audit Batch B); docs/RUNBOOK.md (Video review).
- P6 — Publish verified handoffs as versioned GitHub releases under K09 (repo public only while the Actions quota requires it, private again when it resets; the K09 never-list never enters a public release); never replace an existing release. Evidence/design packs live in GitHub, never as chat attachments: every pack for external agents is committed into the repo (docs/packs/<pack-name>/), the prompt names the repo path and commit and tells the agents to fetch the files themselves, and pack files or zips are never attached to the owner. [advisory] Source: docs/RULES.md [K09]; docs/DECISIONS.md, 2026-12-10 (visibility ruling). Advisory for every open entry (reason in `ADVISORY_ATTESTATION_REASONS`); an attestation line is refused.
- P7 — Set the video language and the title/description language to English in the upload metadata. [machine] Source: TOOLCHAIN/SYSTEM/scripts/python/youtube_upload.py (built-in defaults, 2026-11-20). WS5 (2026-12-10): machine-enforced; the attestation line is refused if present for every open entry.

## Exceptions register

A waiver of any rule above exists only as a row in this register. A
waiver mentioned in a stage record or a run report without a row here
is not a waiver. No owner, no waiver; no expiry, no waiver. Default
lifetime 90 days from the owner's approval. On expiry the rule bites
again until the owner renews the waiver — renewal is a NEW row with a
new reason, never an edited expiry — or the underlying item is fixed.
At most one renewal row per (rule, path): a third row requires fixing
the underlying item instead.

The single source is the machine-readable
`docs/exceptions-register.json`, which the episode-state gate
reads; there is no markdown copy — read the rows there. Seeded
2026-11-22 with the standing waivers, by the owner's delegated
approval of the same date (docs/DECISIONS.md).
