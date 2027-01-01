# Production line — one line, ticked stage by stage (owner order 2026-12-10)

One explicit step-by-step line. **No stage advances until its
checklist is ticked complete.** For every open entry
this is machine-enforced, not prose (era deletion
family 6): every stage entry in
`episode-state.json` carries `line_checklist`, and the seal
refuses a missing, extra, unticked or unevidenced item
(`_line_checklist_errors` in
`TOOLCHAIN/SYSTEM/scripts/python/episode_state.py`). Because
record, verify and the previous-stage gate all run the same
check set, an unticked stage also blocks recording the next
stage. **Publication enforces the line too**:
`set-visibility` refuses unless every stage passes
`episode_state check` under current rules (every item,
every open episode from E2; no grandfathered era) — there is no hash-only identity route to
publication. Closed packets are hash-only, never re-judged.

Why: ticking used to be attestation presence (declared, not
evidenced) plus prose checklists no seal read. Every episode
found a new defect downstream — E18's wrong 1779 figure was
caught only after narration, scenes and a full render. The
line puts each check at its own station, with evidence,
before the next station starts.

Enforced items: **21 through Episode 20; 24 from
Episode 21** (packaging + previous_distribution join
the topic station; motion_checklist joins scene_sample,
owner 2026-12-13).

**Blueprint Error (2026-12-24, owner order): no episode-era
skips.** Every era threshold named on this page — the E20
two-part narration, the E21 packaging/distribution, motion
and director items and image enforcement, the E22 thumbnail
proof, listening record and core D16 — applies from E1 on
this channel: every episode faces the full item set. Only a
slug-less record (unknown episode number, test fixtures)
keeps the legacy item set; closed packets stay hash-only.

## How a tick works

Each enforced item binds its **producer or read-back artifact
directly** (Batch 3, 2026-12-11). There is no agent-authored
receipt: the former `timeledger.line-<item>.v1` schemas are
deleted, and a JSON file claiming a judgement was made ticks
nothing. The evidence is the tool's own output, the work
product file itself, or the platform's read-back:

- `{"status": "done", "evidence": {"artifact": "<packet-relative path>", "sha256": "<hex>"}}`
  — the evidence file is preserved in the episode packet, its
  bytes hash to the bound value, AND it validates as that
  item's producer artifact (schema + identity + binding to
  what it checked; `LINE_EVIDENCE_SCHEMAS` in
  `episode_state.py`). `thumbnail` binds one image file. One generic
  file ticks nothing; the same artifact file or the same
  sha256 bound to two distinct items refuses the seal,
  packet-wide across all stages. No producer is two items'
  evidence and there are no shared-evidence exceptions today;
  a future sharing must be declared in `LINE_SHARED_EVIDENCE`
  in code, named by `stage:item` keys with its reason.
- `{"status": "waived", "register": "<row id>"}` — standing
  only on an applicable exceptions-register row whose rule is
  `LINE:<stage>:<item>` (owner + expiry mandatory, as every
  waiver). There is no bare `na`.

Judgement items with no tool producer are **advisory notes,
not ticks**: `story_review`, `listening_check`,
`seeding_shorts_plan` and `distribution_loop` — except
that the recorded distribution loop
blocks the NEXT topic seal as the typed
`previous_distribution` tick (station 1); it never
blocks its own episode's release. The audience
items `content_gap` and `angle_hook` DO block (owner
topic-first ruling, 2026-12-11): structured packet files,
quality judged by the شورا/owner viewing, absence or an
empty shell refuses the seal. The advisory judgement items
above are recorded as notes and never block their own
episode (distribution blocks only the next topic) — an
agent-authored receipt for a judgement is self-attestation.
The same applies to the former `[attestation]` stage rules:
zero attestation rules block for every open entry; each is either
covered by a producer artifact below or advisory with its
recorded reason (`ADVISORY_ATTESTATION_REASONS`).

Record with `scripts/episode_state.py record ... --line-checklist FILE`
(JSON holding the stage's ticked items).

## The line

Stations in order; the state stage that seals each station in
parentheses. Detail rules stay in `docs/STAGE_RULES.md`; this
file is the one ordered line and names the evidence each tick
must bind.

### 1. Topic + demand (`topic`)
- [ ] `demand_evidence` — exact target query + one strong
      signal: dated, typed, hash-bound outlier artifact
      meeting the proven-audience floor (docs/RULES.md
      K25, the one home of the floor; rule T6). A
      comparable is relevant by query term or declared
      `subject_terms` (in the topic brief) in its title
      or description; a stage sealed under prior code
      stays valid while entry + evidence are unchanged.
      Autocomplete/Trends are advisory evidence only
      (evidence schema: `timeledger.gate1-outlier.v1`).
      Routes: `scripts/gate1_autocomplete.py`,
      `scripts/gate1_trends.py`, `scripts/gate1_outlier.py`
      (small-channel videos far above their subscriber base)
      and the per-candidate `scripts/gate1_topic_check.py`;
      routes and limits in docs/CAPABILITIES.md.
- [ ] `catalogue_updated` — series catalogue updated: topic
      committed as `in_production` for this episode, queue
      head is the next episode (evidence: the
      series-catalogue snapshot file itself, preserved in
      the packet).
- [ ] `packaging` — packaging decided at the topic
      station, BEFORE research: one
      story-first title (docs/STAGE_RULES.md P4: anchor/name
      in the first ~40 chars plus a number or contrast, <= 55 chars, no
      "Explained" / "What Was"), the thumbnail prompt, and
      the opening hook (evidence: `packaging.md` with
      `Title:` / `Thumbnail:` / `Hook:` lines; the
      Thumbnail line carries the prompt containing
      "YouTube Thumbnail"; the Title carries the Query's
      subject words, never its question frame). When the
      previous episode's 48h row carries a
      `packaging_recommendation` (its CTR verdict, from
      `scripts/analytics_checkpoint.py` via
      `scripts/distribution_record.py`), packaging.md answers
      it with a `CTR verdict: <action>` line naming that
      action (repackage / tighten / keep / measure_first) —
      the seal refuses a missing or different answer. The
      comparison station's title/thumbnail ticks bind the
      produced files.
- [ ] `previous_distribution` — the previous episode's
      distribution recorded before this topic seals:
      its 48h metrics row (impressions/CTR/views/subs
      + measured_at, never in the future; no waiver),
      plus Shorts and seeding recorded (evidence: typed
      `timeledger.distribution-48h.v1`, built by
      `scripts/distribution_record.py` from the day-2
      analytics pull and never hand-typed, naming the most
      recent episode PUBLISHED in the catalogue at least
      48h before measurement, metrics cross-checked
      against the bound `scripts/analytics_checkpoint.py`
      output carrying its producer signature/provenance,
      with non-empty `shorts` and `seeding` lists).

### 2. Competitor audit (`comparison`)
- [ ] `competitor_transcripts_comments` — top competitor
      videos for the exact query (cap: 5 relevant + 2 outliers); every
      selected competitor's transcript (or recorded
      no-captions; `scripts/transcript_fetch.py` into the
      packet, typed SHA-256 manifest) + top comments read
      (`scripts/comment_mining.py` per competitor, 1 quota
      unit per video), audience wants/requests/corrections
      noted; a competitor set with no comment evidence is
      recorded as such. Per-competitor floor (M1; evidence:
      a transcript/comments artifact bound in the
      `comparison_evidence` record).
- [ ] `content_gap` — gap table in `content-gap.md`
      (covered / missed / our primary-source angle rows;
      evidence: that file, structured, non-empty).
- [ ] `angle_hook` — `angle-hook.md` with an `Angle:` line
      and a `Hook:` line identical to packaging.md's
      Hook (packaging is the hook single home, from
      E21; present-day stakes first; evidence: that file).
- [ ] `title` — 1 story-first title, <= 55 chars
      (docs/STAGE_RULES.md P4; evidence: the titles file
      itself, 1 distinct numbered quoted title).
- [ ] `thumbnail` — 1 thumbnail made by the agent in
      Google Flow (Nano Banana 2.1, 16:9, x4; prompt
      contains "YouTube Thumbnail"; 1 prompt = 4 images;
      best image picked; text typeset by the agent at
      exactly 1280×720). Owner 2026-12-11: one by default;
      three concepts + Test & Compare only past the
      docs/RULES.md K24 threshold (evidence: the 1 thumbnail
      image file, >=1280×720 decodable PNG/JPEG; from
      Episode 22 plus its thumbnail proof record —
      `thumbnail_contract.py proof` binding image hash,
      prompt, title (<= 55 chars, carrying its --anchor),
      focal box (--focal-bbox, >= 40% of frame) and thumbnail text (<= 3
      words, < 50% shared with the title), with the real
      320×180 / 160×90 previews written beside the proof and
      verified by the seal).


### 3. Research verified → text lock (`text_lock`)
- [ ] `claims_verified` — every claim and number in the text
      verified against its primary source BEFORE the lock;
      unresolved claims are zero or explicitly removed
      (evidence: the X8 `timeledger.claim-verification.v1`
      artifact bound in the text_lock entry, binding the
      claim ledger, one preserved source snapshot + quoted
      pinpoint per source, spelled-out figures and bare
      years and comparisons accounted — STAGE_RULES X8).
      This station exists so a wrong figure dies here, not
      after render.
- [ ] `quotes_verified` — every verbatim quotation an exact
      substring of its cited source; quotes_plan declared
      (X5/X7; evidence: the `quotes_plan` JSON list bound in
      the entry evidence — each quote a passage of the
      locked narration with a real source locator).

Advisory note: `story_review` (independent story-craft
review sheet, every FAIL fixed/re-reviewed or waived; X1/X2).

### 4. Narration (`voice`)
- [ ] `narration_two_part` — narration in two parts
      (owner 2026-12-12; split at a section/breath boundary
      near the middle, joined seamlessly, alignment on the
      joined file), Charon, style exactly
      "Investigative, conversational" (V1–V4; evidence: the
      `tts-journal.jsonl` dispatch journal bound in
      `checks.tts_journal` — one main DISPATCH + one
      completed main take per part, parts [1, 2]
      (a one-part legacy take refuses), each naming model
      `gemini-3.8-flash-tts`, voice Charon, settled style).
      From E10 (owner 2026-12-31) the parts are ONE locked
      voice session — same voice id, model and settings for
      every segment (`voice_dispatch` refuses a mismatch;
      `voice_hygiene.py voice-lock --journal`) — the TTS text
      is normalized first (slash pairs, abbreviation table),
      and the joined VO runs through ONE chain
      (`voice_hygiene.py chain`: high-pass, fixed EQ, one
      room-tone bed, −16 LUFS) over the whole stem.
- [ ] `alignment_checked` — alignment verified, impossible
      ASR words excluded and counted (V7; evidence: the
      sealed `narration-alignment/1` artifact bound in
      `checks.narration_alignment`, chained to the locked
      narration hash).

Advisory note: `listening_check` (internal listening check;
V5) — the `listening_record.py` producer
record (measured narration facts + join listen-through,
PASS) binds in `checks.listening_record` and the
alignment_checked tick refuses without it. Order at this
station: narration is synthesized and aligned before the
voice stage seals.

### 5. Images + scenes + sample (`scene_sample`)
- [ ] `images_licences` — every image's licence binds from
      the ORIGINAL source page only (D4; evidence:
      `pool.json` itself — every asset's `license` on the
      D4 allowlist with a real `license_provenance` locator,
      and the pool hashing to the bound preflight record's
      `pool_sha256`). Arkivism (arkivism.com) is searched as
      the discovery front-end before archive-by-archive
      hunting and `arkivism_searched: Y/N` is recorded in
      the pool record (N only with the reason) as an
      advisory note; Arkivism's public-domain label is a
      pre-filter, never proof. Each asset
      also records identity_as_read + audit PASS,
      narration_line, subject (the named thing shown;
      decorative/atmosphere refuses), depicted_period +
      line_year — a line year more than 10 years from the
      depicted period refuses regardless of any
      period_justification free text (waiver deleted,
      audit 2026-12-15), present_day_line stands only on
      a present-day line, source_year + verbatim
      source_date_text bind depicted_period (relabel and
      filler text refuse, tenth audit), and Arkivism
      provenance refuses at the seal.
- [ ] `scenes_built` — full scene set built: counting number
      cards, eye-aimed zooms, readable labels, music bed
      covering the whole film, templates picked by the line's
      job from the ready-template inventory
      (docs/SCENE-AS-EVENT.md — abstract lines get a diagram/
      chart/map/number comparison, never decorative stock).
      From Episode 3 the plan also draws on the underused
      charts, parallax hero photos, loop/web diagrams,
      chapter transitions + camera paths and DocPage passages
      (docs/STAGE_RULES.md visual plan).
      The record's `asset_mix.template_motion` counts
      per-template use and the slideshow share
      (KineticStatement/QuoteCard/static NumberCard with no qualifying event;
      a two-box or under-connected diagram is slideshow, not
      motion); the validator refuses a
      slideshow share over 40% of non-EndCard shots
      (evidence: the `still_preflight` record bound into the
      stage entry — layer verdicts, shotlist/pool/cues
      hashes, self-hash true; its endcard layer carries the
      next-episode question, D9).
- [ ] `motion_checklist` — BLOCKING (owner 2026-12-13): reuse existing
      animated SVG/motion templates (MoneyFlow2, AnimatedLineChart, MapShot,
      UnitGrid2, ShareDonut2, TimelineChart2, charts; DossierCastGrid for a
      cast breakdown, PrimaryArtifactCard for a tweet/email/headline/filing,
      FlowNetworkDiagram for a who-to-whom chain, MapLocationZoom for a
      locator / zoom map, CodeSpecTerminal for a cited code/spec excerpt)
      — never rebuild from
      scratch, never decorative stock. Abstract line = animated diagram/
      data-viz with 2.5D parallax depth, living camera, continuity
      transition, kinetic typography; elements never overlap or clip;
      judge moving sample + frames, not stills only. Machine floor in
      validate_shotlist check_direction (>=15% motion, no 4-in-a-row). Evidence: `shotlist.json` itself — the seal
      recomputes the motion floors from its templates and requires it to
      hash to the bound preflight record's `shotlist_sha256`, so a tick over
      a decorative shotlist refuses; the moving sample is judged with
      sample_built.
- [ ] `director_pass` — BLOCKING (owner
      2026-12-14): chapter map declared (at text lock for
      future episodes; shot plan after alignment),
      narration seam is a chapter beat derived
      from the voice record (split + measured breath
      1.4-1.8s; pull-list images exist in pool), hero
      holds listed, transitions only cut/dissolve/wipe,
      archival/asset-backed runtime >=55% (before
      Episode 10 only), bare
      text-on-matte <=12% of shots, diagrams <=12 and
      only number/flow/time/place, same-template run <=3.
      Evidence: packet `build/direction.json` (after
      voice, before shotlist; no new station); the
      validator refuses scene_sample without it (one gate
      set: asset_mix.director_metrics + validate_shotlist
      check_direction; rule home docs/RULES.md S24).
- [ ] `sample_built` — one-path full-mix samples + stills
      measured by the deterministic machinery (D12;
      evidence: the `timeledger.samples-completion-manifest.v1`
      completion manifest).
- [ ] `factual_pass` — fresh-eyes factual pass over the
      samples: every on-screen date, figure, name, EndCard
      promise (D16; evidence: the factual-review triage
      whose hash the entry's review record binds).

### 6. Render + final checks + cold review (`full_render`)
Fast path (`max-r2`, 2026-12-29; docs/STAGE_RULES.md "Render
fast path"): Render #1 at `540p` (`render.yml` input
`resolution: 540p`; draft film `final-540p-draft.mp4`, sent
straight to Gemini web `Neon`, `Thinking level: High` — no
480p proxy; Pass 1 of the Neon High review, always through the
installed Gemini skill `youtube-documentary-qa`) → the one fix
commit (ALL [FIXABLE IN CUT] P0 + the top 3 [FIXABLE IN CUT] P1 in
ONE single commit; [SYSTEMIC] defects logged for the owner, never
fixed in the episode) → Render #2 at `1080p` (Pass 2, again through
`youtube-documentary-qa`, + YouTube Private upload). Hard max-r2
ceiling: never an automatic Render #3; a fixable P0 still present
after Pass 2 is escalated to the owner with its timestamps and the
proposed fix, and no re-render happens. A 540p draft never uploads
and never seals; the ticks below bind the 1080p film.
- [ ] `render_complete` — full render via GitHub Actions,
      deterministic encode (evidence: the full-render
      record the stage entry binds, naming the film
      deliverable hash and binding its machine run record).
- [ ] `final_checks` — final gates on the exact film bytes:
      film integrity, word-sync, framing (evidence: the
      render run record bound in the full-render record —
      its `gate_outcomes` carry exactly one
      `final_gates:final` PASS naming the exact film hash).
- [ ] `cold_review` — independent cold pass over the exact
      film by the single reviewer, Gemini web (`Neon`,
      `Thinking level: High`), run by the agent itself (one
      480p ~17 MB copy; findings frame/audio-verified; the owner is never handed a link or
      prompt to run), every finding triaged (F7; evidence:
      the cold-review triage whose hash the entry's review
      record binds). Every 540p and 1080p render also gets
      the Tier-1 broadcast audit through the installed
      Gemini skill `youtube-documentary-qa` (Pass 1 on the
      540p render, Pass 2 on the 1080p render;
      docs/skills/cold-review: six pillars, P0/P1/P2
      timestamped defects, each tagged [FIXABLE IN CUT] or
      [SYSTEMIC], owner 2026-12-31); fixes follow the one
      fix commit and the max-r2 ceiling above.

RENDER CAP (owner order 2026-12-26, hard operational rule): maximum 2 renders per episode. After the first GREEN render, or after render #2 whatever its outcome, the agent STOPS automatically and dispatches no further `render.yml` run until the owner explicitly approves it in writing. Never dispatch `render.yml` without a new git commit carrying the fix the next render is meant to prove (re-running the same commit is not a fix round). A render dispatched against these limits is a process violation, whatever its verdict.

### 7. Owner viewing → publish (`final_package`)
Order at this station (Batch 3): private viewing upload
first (captions attached and read back; the caption hash
binds in the full-render record until final_package seals),
then owner viewing and approval, then the Studio/API
read-back, then the final_package seal, then
`set-visibility` schedules the next cadence slot
(docs/RULES.md C16) — which
re-verifies every stage, the release recompute and the slot
before any visibility change.

- [ ] `owner_viewing_approval` — private film delivered with
      the defects list in the same message; approval
      evidence is the **verbatim owner approval message
      text + its date + the exact film sha256**
      (`timeledger.owner-approval.v1`), recorded only from
      an actual owner message in chat. There is no
      who-string check. Honestly stated: the repo alone
      cannot authenticate the message's origin — the chat
      record is the audit trail. What the schema refuses is
      an agent-typed approval with no quoted owner message.
- [ ] `publish_scheduled` — private upload standing ready to
      schedule (evidence: the `youtube_upload_record` the
      upload tool wrote — video_id, video/checked hashes
      binding the exact film, private, captions hash bound
      from the read-back). The scheduled slot itself is
      enforced by `set-visibility` (cadence slot per
      docs/RULES.md C16, single story-first title unless
      Test & Compare clears the K24 threshold); never
      upload directly as
      public.
- [ ] `studio_order` — Studio state verified by read-back
      (evidence: the `youtube_studio_readback` record from
      `youtube_upload.py studio-readback` — videos.list +
      captions.list: same video_id as the upload record,
      title, privacy, serving thumbnails, serving non-ASR
      English caption track). base custom thumbnail FIRST,
      then Test & compare (only past the K24 threshold),
      location United States, recording date
      on publication day only (Studio rejects a future
      recording date), guide comment posted and pinned —
      the Studio-only facts the API does not serve are
      advisory notes, verified by reopening the edit page;
      all Studio work is the agent's, the owner is never
      asked to click these.

### 8. Distribution (blocks the NEXT topic, never release)
Advisory notes: `seeding_shorts_plan` and `distribution_loop`
— two Shorts daily in the C16 cadence slots (docs/RULES.md C16), Quora/Reddit
seeding (browse-wait-post, disclosure), and a 48h metrics
row (impressions/CTR/views/subs) feeding the next topic
choice and, through its CTR verdict
(`packaging_recommendation`), the next episode's packaging
(station 1 `packaging`). Each Short's registry entry
carries its full-episode id, related video set and the 48h
views / viewed-vs-swiped pair (`scripts/shorts_registry.py
record`; "pending" only inside the 48h window). Recorded after publication; it never blocks this
episode's release, and the next topic seal
refuses without it (`previous_distribution`, station 1).

Evidence/design packs for external agents are not a line
item (conditional work, no per-episode producer); the rule's
single home is STAGE_RULES P6.
