---
name: cold-review
description: Use when the finished film (540p draft or 1080p final) is ready for its cold first-viewer review and its Tier-1 broadcast audit (the installed Gemini skill `youtube-documentary-qa` on BOTH renders — Pass 1 on the 540p render, Pass 2 on the 1080p render; six pillars, P0/P1/P2 timestamped defects, each triaged [FIXABLE IN CUT] or [SYSTEMIC]; one fix commit; max-r2 ceiling, never an automatic Render #3) before delivery to the owner (full_render, F7/F8 — since 2026-12-05 the Gate 4 sample stage is NOT web-reviewed; its review is the deterministic checks plus the fresh-eyes factual pass in this skill), when a cold review needs to be run or triaged, or when the cold-review route (Gemini web `Neon`, `Thinking level: High` — the single reviewer, owner ruling 2026-12-29; AI Studio fallback) is invoked, fails, or returns findings.
---

# Cold Review — the cold first-viewer review of rendered video samples

> Written for this toolchain, 2026-11-22, from the owner's settled rulings and the recorded production practice; no upstream.

> **SCOPE CHANGE (2026-12-05, programme items (e)+(m) — read first):**
> the Gate 4 SAMPLE stage no longer routes samples or the stills pack
> to external web reviewers. Across E13+E14 the sample-stage web
> reviews produced zero accepted defects; everything frame-changing
> came from the owner, the deterministic checks or the factual
> sweeps. For scene_sample entries dated on or after 2026-12-06 the
> step is REMOVED, not optional: do not run these routes on samples,
> do not record a `cold_review` / `stills_review` for a scene_sample
> entry (episode_state refuses one), and do not re-add the step. The
> sample stage's review is the deterministic pre-cut checks (the
> stills pack is still assembled and measured by the stills/preflight
> machinery), the fresh-eyes factual pass below (D16, unchanged), and
> the owner's viewing of the finished film. **This skill's routes now
> serve the FINAL FILM only:** the video cold review binds at
> full_render (F7) and the stills-pack review at full_render (F8),
> exactly as written below. docs/STAGE_RULES.md D13/D14 carry the
> removal; docs/DECISIONS.md 2026-12-05 records it.

## What "cold" means

A cold review is a first viewing by someone who knows nothing about how the sample
was made. The reviewer gets the sample and the cold prompt below — and nothing else.

- **No complaint list.** Never tell the reviewer what to look for, what went wrong
  last time, or what the producer is worried about. A reviewer told what to find
  will find it, and the review's value is that it is cold.
- **No production context.** No stage records, no design notes, no reasoning, no
  claim about what the sample is supposed to prove.
- Only **ARTIFACT + CONTRACT** leave the house (see The one reviewer). No keys,
  accounts, or internal data in any prompt.

The review happens **before** delivery to the owner. The owner must never be the
first viewer.

## The cold prompt

Use this text verbatim, with no additions, no preamble, and no complaint list
attached:

```
Watch this video sample carefully from start to finish, as a first-time viewer who knows nothing about how it was made. It is a sample from an engineering documentary. Tell me everything a normal viewer would notice: anything that looks wrong, confusing, cheap, hard to read, badly timed, or off in the sound — and also what works well. Give timestamps for each point. Be specific and honest; do not be polite.
```

> **Provenance of the prompt text:** this is the standing prompt as recorded in the
> coordinator's records and used verbatim for every cold review since 2026-11-21;
> a full-text search of the kit records for an independently filed copy was
> attempted during this build. Treat the text above as the fixed text until the
> owner changes it explicitly; do not paraphrase, shorten, or "improve" it per run.

## The stills cold prompt (pre-render; stage rule F8)

Before the video render, the probe stills of ALL shots are assembled
into a pack (`tools/build_stills_pack.py`: contact sheets, one row
per shot with its spoken line printed under its frames, plus a
questions file) and reviewed cold. This review is a stage record:
the full_render entry carries a `stills_review` record whose
`pack_sha256` must equal the assembled pack's hash (episode_state.py
fails closed otherwise; adoption scope and the full record shape
are in docs/STAGE_RULES.md, rule F8). At the SAMPLE stage the pack
is assembled and measured by the deterministic machinery only —
its web review there (the former D14) was removed 2026-12-05; see
the scope note at the top of this skill.

Use this text verbatim for the stills review, with the pack's
questions appended after it (question text and shot labels exactly
as the pack's questions.json prints them):

```
Look at these contact sheets as a first-time viewer who knows nothing about how they were made. Each row is one shot from an engineering documentary, with the line spoken over it printed under its frames. Go through every row and tell me everything a normal viewer would notice: anything that looks wrong, confusing, cheap, hard to read, or out of place — and also what works well. Refer to each point by the shot label printed on its row. Be specific and honest; do not be polite.

Then answer the numbered questions below from the pictures alone, exactly as if the sound were off: for each one, write precisely what figure, route, or result you read. If a question's picture is not clear enough to answer, say so — do not guess.
```

The questions are the muted-viewer probe: one per NumberCard (its
held final frame), MapShot (its completed route) and chart (its
completed frame). The coordinator compares each answer with the
expected reading recorded in questions.json; every mismatch is a
triage item in the stills_review record, with a note. The reviewer is
Gemini web (`Neon`, `Thinking level: High`), recorded by name in
`routes` (owner ruling 2026-12-29). For the final film the agent
makes ONE low-size review copy (480p small, about 17 MB for a
ten-minute film), uploads it to the reviewer itself, and brings back the results — never handing the owner a
link or a prompt to run himself (owner order 2026-12-08). The
stills review never replaces
the video cold review — it runs BEFORE the render so the defects
it catches cost stills, not a render.

> **Provenance of the prompt text:** fixed text from the
> early-detection layer build (owner-approved proposal,
> 2026-11-23; docs/DECISIONS.md). It is a separate artifact from
> the video cold prompt above; do not merge them, and do not
> paraphrase either per run.

## The one reviewer (owner ruling 2026-12-29)

The cold review has ONE reviewer: **Gemini web, model `Neon`, with
`Thinking level: High`**, pre-render (the stills pack, F8) and
post-render (the exact delivered film, F7); pre-render it also
reads the script (storytelling/retention) and the narration audio
(docs/RULES.md A15, its one home). The former 4-account
panel (extra Google accounts, ChatGPT web, Qwen web) is retired; do
not run or require it. Record the route by name in `routes`
(`gemini-web-neon`).

- Route: gemini.google.com, via the saved Secure Vault login; pick
  the `Neon` model and set `Thinking level: High` before sending.
- It judges **sound + vision** together: the mix, the music
  audibility, the pacing, and the picture.
- Sign-in goes through the Secure Vault, never chat or files. Web
  sessions expire within ~a day; an expired session is a route
  failure to report (see Triage rules), not a reason to skip silently.
- **Fallback only when Gemini web is down (owner ruling,
  2026-11-25):** run the same review through **Google AI Studio**
  (aistudio.google.com, same Google account): attach the file, pick
  the strongest Gemini model that accepts video at its highest
  thinking level, and use the same cold prompt verbatim. Record the
  route as `gemini-aistudio`. AI Studio can also inspect only a time
  slice (`start_offset`/`end_offset`) — use it for focused re-reviews
  of the changed windows of a fixed film.
- **Verify every finding** on the actual file before accepting it:
  frame-check the picture at its timestamp and listen to / measure
  the audio (see Triage rules). The reviewer's word is never a
  verdict on its own.

### The one review copy (owner order 2026-12-08)

For cold review of a finished film, make **ONE low-size copy — 480p
small, about 17 MB for a ten-minute film** — and upload it to the
reviewer. The agent itself makes the copy, uploads it, and brings
back the results; never hand the owner a link or a prompt to run
himself.

### What leaves the house

- Only **ARTIFACT + CONTRACT** leave the house: the sample file under review and
  the cold prompt.
- **No keys, accounts, or internal data in any prompt** — no credentials, no
  session context, no stage records, no complaint list.

## The fresh-eyes factual viewer pass (Gate 4 sub-step, required)

Born 2026-12-04, from the owner's two E14 catches. The cold review judges
how the sample *feels*; nothing in it verifies what the sample *says*. This
pass is the factual complement, and it is **not** a cold route: the
reviewer is fresh, not blind — facts can only be checked against records.

- **Who:** an agent that did **not** build the episode (a subagent, or an
  external route with vision). The builder never runs this pass on their
  own episode — fresh eyes are the mechanism, not a courtesy.
- **Inputs — only these:** the finished sample file, and the intent
  records: the locked narration text, the claim ledger, and the series
  catalogue + production queue (`docs/series-catalogue.json`). No design
  notes, no stage reasoning, no triage history, no complaint list.
- **The factual checklist (facts only):** read **every** on-screen date,
  figure, name and title in the sample, and verify each against its
  record — dates, figures and names against the claim ledger and the
  locked text; chart and card values against the ledger; spoken figures
  against the locked text where the sample carries sound; and the
  EndCard promise against the catalogue and the queue (the card must
  name the queue's head and no already-published episode).
- **Output: mismatches only.** Each mismatch is reported as: timestamp /
  shot, what the screen shows, what the record says, and which record.
  No aesthetic judgement, no suggestions, no praise — aesthetics stay
  with the cold review. "No mismatches" is a complete report.
- **Triage:** every reported mismatch is frame-verified by the
  coordinator on the delivered file before it is acted on — the factual
  pass can misread too (E14: a reviewer's "May 1803" was a storyboard
  misread; the production frame read 1893). A mismatch the frames do not
  confirm is not a defect.
- **Placement:** runs on the finished Gate 4 sample, before the owner
  sees it; the report is recorded as the scene_sample entry's
  `factual_review` record (D16) — since 2026-12-05 this pass, with
  the deterministic pre-cut checks, IS the sample stage's review.
  The machine EndCard gate
  (`endcard_check`, in still_preflight) proves the card at preflight —
  this pass is the eyes-on-the-delivered-file backstop, and the only
  check that reads figures off the rendered charts and cards against
  the ledger.

## The fixed obvious-things checklist

Checked **on the delivered file, every time**, by the coordinator, in addition to
whatever the routes return. A sample is not ready for the owner until every item
below has been checked on the file itself:

- [ ] **Black / empty stretches:** no black or empty stretch ≥1s without frame
      proof of a designed element in it.
- [ ] **Text timing and collisions:** no text collisions, no text cut off, no text
      appearing before or after its spoken moment.
- [ ] **Readable text:** no unreadable text — text over busy backgrounds sits on a
      backing plate.
- [ ] **Asset identity audit:** no modern or wrong-era assets, and no asset whose
      own printed text contradicts the narration line it illustrates. The audit
      covers what is printed **on** the image — issuer, subject, date — including
      page furniture / running heads, and the on-screen credit text itself (a
      credit naming an unrelated institution is a defect even when the image
      texture is fine).
- [ ] **Music audibility:** music is not inaudible in narration gaps, and not off
      the approved bed ratio.
- [ ] **Sound effects:** no chapter-cut slap, shutter, whoosh or impact
      anywhere; any sound effect is a subtle, motivated UI/scene cue
      declared on the mix record (`music_bed.check_sfx_cues`: motivation
      ui | scene, a reason, >= 12 dB under the narration, never on a
      chapter cut). Narration + music carry the film.
- [ ] **Music acts:** the bed plays its declared acts — hook, analytical
      build, pre-failure tension — and drops to a deliberate low or
      silent breath under the casualties and the closing.
- [ ] **Counters:** no counter that steps instead of counting, and no counter that
      vanishes at its final value instead of holding it to be read.
- [ ] **Documents:** no document that starts unreadably small, and no document cut
      before it can be read.
- [ ] **Cast and artifact cards (DossierCastGrid / PrimaryArtifactCard):** the
      highlighted words on an artifact card are the spoken phrase, verbatim, on
      the artifact's own text; the spotlit person is the one the line names; a
      monogram is correct only where the shotlist names no `photoSrc` — a
      monogram where a portrait was named is a missing asset (defect).
- [ ] **Flow, map and code cards (FlowNetworkDiagram / MapLocationZoom /
      CodeSpecTerminal):** each edge lands on the words that name it and
      the broken link is the one the line says failed; the held map stop
      is the place the line names, on real geography; the marked code
      token is the spoken one on its exact line, and the excerpt's source
      line names a real file / spec (no "illustrative" or invented code —
      RULES S06). A missing or unsourced citation line is a defect.
- [ ] **Storytelling recipes (docs/storytelling-recipes.md):** each
      storytelling card keeps its recipe caps; at most one crimson accent
      and one shadowed callout per frame; no Mermaid-style boxes; each
      cued beat lands on (2 frames ahead of) the word that names it;
      any SFX is a subtle motivated S27 cue; title / thumbnail / cold
      open follow the three packaging rules.
- [ ] **Fresh-eyes factual pass:** the fresh-eyes factual viewer pass (above)
      has run on this file by an agent that did not build the episode, and
      every mismatch it reported is triaged.

## The Tier-1 broadcast audit (owner order 2026-12-31)

Every render — the **540p draft (Render #1)** and the **1080p final
(Render #2)** — is audited against the Tier-1 broadcast documentary bar
(PBS NOVA, BBC Horizon, HBO). The audit is a second, separate step: it
runs after the cold prompt's answer is in (so the cold read stays
cold), in the same Gemini web `Neon` / `Thinking level: High` session
on the same file. The Neon High review step ALWAYS invokes the
installed Gemini skill **`youtube-documentary-qa`** on the render,
with the fixed audit prompt below appended verbatim, on BOTH renders —
**Pass 1** on the 540p render and **Pass 2** on the 1080p render
(owner order 2026-12-31; applies to every current and future episode,
E10 included). A pass that ran without the skill is not a pass: the
route failure is reported (see Triage rules) and the pass is re-run
with it. The coordinator then frame- and audio-verifies every defect
on the file. The audit never replaces the cold review, the stills
review or the fresh-eyes factual pass.

The six pillars, each judged over the whole film:

1. **Narrative pacing** — the hook lands in the cold open; each
   chapter asks and answers its question; no stretch drags or rushes;
   the casualties and the closing get room to breathe.
2. **Visual / diagram integrity** — diagrams are episode-specific and
   accurate (2-3 hero cross-sections of the real members, real
   archival photos and highlighted official lines); charts use true
   quantitative scales with labelled values (a +25% change reads as
   100 vs 125); the declared spatial orientation never mirrors; no
   generic fallback metaphor (snapping box-beam, waves under land,
   unlabelled scales, empty conference circles, an envelope for a
   voicemail).
3. **Narration-to-screen factual and polarity sync** — every on-screen
   figure, name and date matches the spoken line at the moment it is
   spoken; every negation the narrator says survives on screen;
   violations, omissions, disqualifications and missing documents wear
   red crosses or stamps and verified items gold checks; callouts are
   authored copy, never narration cut mid-phrase.
4. **Voiceover continuity** — one voice, one session, one room: no
   timbre, pace, level or room-tone change between segments; no
   misread figure, slash form or abbreviation.
5. **Sound design / mix** — narration always intelligible over the bed
   at the approved balance; the music follows its acts; no chapter-cut
   slap/shutter, no repetitive effect; loudness steady across the film.
6. **Immersion breakers** — anything that pulls a viewer out: text
   collisions or clipping, a credit on top of geometry or branding,
   flashes, frozen frames, wrong-era or mislabelled assets, AI-looking
   people, places or documents (S06).

Severity: **P0** — wrong fact, reversed polarity, dropped negation,
broken audio/VO continuity, or anything that would embarrass the
channel on air (blocks upload; every fixable one goes into the Pass-1
fix commit, and one still present after Pass 2 is escalated to the
owner). **P1** — a visible or audible craft defect a Tier-1 editor
would send back (the top 3 fixable ones go into the Pass-1 fix commit;
the rest are logged). **P2** — polish (log; fix when the shot is
touched).

Output (the defect format): one line per defect, `P<n> | mm:ss(-mm:ss)
| pillar | what is wrong | what the Tier-1 version does`, sorted by
timestamp, then a one-line verdict per pillar. "No defects" under a
pillar is a complete answer for it. In the triage the coordinator
appends exactly one tag to every confirmed defect (see "Triage, the
one fix commit and the max-r2 ceiling" below); what happens to it is
decided there, and the render cap (docs/STAGE_RULES.md) still holds.

The fixed audit prompt (verbatim; a separate artifact from the cold
prompts — do not merge or paraphrase):

```
Now audit the same video as a senior editor at PBS NOVA, BBC Horizon or HBO would before air. Judge six pillars: (1) narrative pacing; (2) visual and diagram integrity — accurate, episode-specific diagrams and true-scale charts, consistent left/right orientation, no generic stand-in imagery; (3) narration-to-screen factual and polarity sync — every figure, name, date and negation on screen matches what is said at that moment, and positive versus negative marks are correct; (4) voiceover continuity — one voice, pace, level and room throughout; (5) sound design and mix — narration clear over music, music shaped to the story, no repetitive or unmotivated effects; (6) immersion breakers. List every defect as: P0/P1/P2 | timestamp | pillar | what is wrong | what the broadcast version would do. P0 = factual, polarity or audio-continuity errors that must not air; P1 = visible or audible craft defects; P2 = polish. Sort by timestamp, then give a one-line verdict per pillar. Be specific; do not be polite.
```

### Triage, the one fix commit and the max-r2 ceiling (owner order 2026-12-31)

1. **Triage tag on every defect.** Every defect the coordinator
   confirms on the file gets exactly one tag:
   - **[FIXABLE IN CUT]** — fixable inside this episode: its
     shotlist, copy, mix or assets.
   - **[SYSTEMIC]** — needs a toolchain or rule change. Log it for
     the owner (in the triage record and the delivery report, as a
     between-episodes backlog item, docs/RULES.md C03) and do NOT fix
     it in the episode.
2. **Pass 1 → ONE fix commit.** After Pass 1 (the 540p render), fix
   ALL [FIXABLE IN CUT] P0 defects plus the top 3 [FIXABLE IN CUT] P1
   defects (ranked by viewer impact; ties go to the earlier
   timestamp) in ONE single commit. The sweep-the-class rule
   (HANDOFF.md) applies inside that commit to the classes of the
   selected defects. Every other P1 is logged in the triage, not
   fixed in this episode; a P2 is logged and fixed only where that
   same commit already touches its shot.
3. **Hard max-r2 ceiling.** The whole sequence is: 540p render →
   Pass 1 → the one fix commit → 1080p render → Pass 2. There is
   never an automatic Render #3. Any [FIXABLE IN CUT] P0 still
   present after Pass 2 is escalated to the owner with its
   timestamps and the proposed fix, and no re-render happens; only
   an explicit written owner order can start another render (RENDER
   CAP, docs/STAGE_RULES.md). Defects Pass 2 finds below P0 are
   logged in the delivery report.

## Triage rules

Reviewer and machine findings are data, not verdicts. Triage every finding before
acting on it:

- **Frame-verify before accepting.** Every machine / reviewer finding is
  frame-verified on the delivered file before it is accepted. The web reviewers
  sample ~1 frame per second and misread fast motion and crossfade instants; a
  finding that the frames do not confirm is not a defect.
- **Excerpt map first (joined samples).** Before reading any review of a
  joined samples file, build the excerpt map: file time → episode time → the
  shots actually present, from the sealed shotlist. A timed finding that names
  content absent from the map is rejected as not describing the delivered
  file, without further work. (E11, 2026-11-29: the Gemini web route invented
  a full running order for the joined samples — charts and cards at
  timestamps where the file holds other shots; the Qwen route's descriptions
  mapped onto the file excerpt by excerpt. The map is what tells the two
  apart.)
- **The owner's eyes govern motion.** Where the owner and a reviewer disagree on
  motion (a counter reading as stepped, a zoom reading as a pan), the owner's
  eyes govern.
- **Settled owner decisions outrank reviewer suggestions.** A suggestion that
  contradicts a settled ruling is rejected on that basis — for example a reviewer
  asking for a chapter-cut sound effect, or for dropping the word-by-word reveal. Do not re-open
  settled questions because a cold reviewer raised them.
- **A failed route is reported, never silently skipped.** If a route cannot run
  (login expired, provider error, budget exhausted), the delivery report names
  the route and the reason. Skipping is acceptable; silent skipping is not.
- **Review before delivery.** All of the above happens before the sample reaches
  the owner. The owner must never be the first viewer — a defect the owner finds
  first is a failure of this process, not of the owner's eyes.

## Closing note — gate status

**Gate status (2026-11-22): this review IS a stage gate** — the owner approved
the F5 item explicitly («اجازه میدم», 2026-11-22): rules D13/F7 (`[machine]`)
in `docs/STAGE_RULES.md`, enforced by `scripts/episode_state.py` on
scene_sample and full_render records dated on or after 2026-11-22.

Before that approval this skill was a mandatory working procedure only, and
its closing note stated plainly that it did not claim gate status; that
position is superseded by the line above.
