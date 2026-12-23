---
name: cold-review
description: Use when the finished film is ready for its cold first-viewer review before delivery to the owner (full_render, F7/F8 — since 2026-12-05 the Gate 4 sample stage is NOT web-reviewed; its review is the deterministic checks plus the fresh-eyes factual pass in this skill), when a cold review needs to be run or triaged, or when any of the cold-review routes (Gemini web, ChatGPT web, Gemini API defect pass) is invoked, fails, or returns findings.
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
- Only **ARTIFACT + CONTRACT** leave the house (see The three routes). No keys,
  accounts, or internal data in any prompt.

The review happens **before** delivery to the owner. The owner must never be the
first viewer.

## The cold prompt

Use this text verbatim, with no additions, no preamble, and no complaint list
attached:

```
Watch this video sample carefully from start to finish, as a first-time viewer who knows nothing about how it was made. It is a sample from a history documentary. Tell me everything a normal viewer would notice: anything that looks wrong, confusing, cheap, hard to read, badly timed, or off in the sound — and also what works well. Give timestamps for each point. Be specific and honest; do not be polite.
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
Look at these contact sheets as a first-time viewer who knows nothing about how they were made. Each row is one shot from a history documentary, with the line spoken over it printed under its frames. Go through every row and tell me everything a normal viewer would notice: anything that looks wrong, confusing, cheap, hard to read, or out of place — and also what works well. Refer to each point by the shot label printed on its row. Be specific and honest; do not be polite.

Then answer the numbered questions below from the pictures alone, exactly as if the sound were off: for each one, write precisely what figure, route, or result you read. If a question's picture is not clear enough to answer, say so — do not guess.
```

The questions are the muted-viewer probe: one per NumberCard (its
held final frame), MapShot (its completed route) and chart (its
completed frame). The coordinator compares each answer with the
expected reading recorded in questions.json; every mismatch is a
triage item in the stills_review record, with a note. The route is
any independent reviewer route actually run, recorded by name —
no named route is mandatory. For the final film the agent makes
ONE low-size review copy (480p small, about 17 MB for a
ten-minute film), uploads that same copy to every reviewer
itself, and brings back the results — never handing the owner a
link or a prompt to run himself (owner order 2026-12-08). The
stills review never replaces
the video cold review — it runs BEFORE the render so the defects
it catches cost stills, not a render.

> **Provenance of the prompt text:** fixed text from the
> early-detection layer build (owner-approved proposal,
> 2026-11-23; docs/DECISIONS.md). It is a separate artifact from
> the video cold prompt above; do not merge them, and do not
> paraphrase either per run.

## The three routes

Run the routes that apply to the sample. Each route is a different viewer with
different limits; none substitutes for another. No named route is
mandatory: any independent reviewer route actually run counts,
recorded by name in `routes` (STAGE_RULES F7/F8). The routes below
are the known options, not a required set.

### 1. Gemini web — sound + vision

- Route: gemini.google.com, via the saved Secure Vault login.
- This is the only web route that judges **sound + vision** together: the mix,
  the music audibility, the pacing, and the picture.
- Sign-in goes through the Secure Vault, never chat or files. Web sessions expire
  within ~a day; an expired session is a route failure to report (see Triage
  rules), not a reason to skip silently.

### 2. ChatGPT web — visual second opinion only

- Route: chatgpt.com, via the saved Secure Vault login.
- **Visual second opinion only. It cannot judge sound subjectively** — never treat
  its audio comments as a mix verdict.
- Sign-in goes through the Secure Vault, never chat or files. Web sessions expire
  within ~a day.

### 3. Gemini API defect pass — fixed-prompt defect hunter

- Route: the kit's `scripts/gemini_qc.py`.
- A fixed-prompt defect hunter, not an impression reviewer: it hunts the defects
  its prompt names (for example text clipping/overflow and alignment defects).
- **Budget-capped per episode: 4 requests, hard cap 5, enforced by the tool.**
  The cap is not this skill's to raise; an exhausted budget is a route failure
  to report.
- **Fallback when the API route is down (owner ruling, 2026-11-25):** if the
  API route fails on the provider's side, run the same Gemini review through
  **Google AI Studio** (aistudio.google.com, signed in with the same Google
  account as the Gemini web route): attach the sample, pick the strongest
  Gemini model that accepts video, and use the same cold prompt verbatim.
  Record the route as `gemini-aistudio` in the stage record, distinct from
  `gemini-api`.
- **File slicing (Google, announced 2026-11-23; verified from Google's own
  blog):** the Gemini API and AI Studio can inspect only a slice of an
  uploaded file — for video/audio a time range (`start_offset`/`end_offset`),
  plus fps, resolution, and content layers (transcript / frames / audio).
  Use it for focused re-reviews: send only the changed windows of a fixed
  film instead of the whole file. Wiring it into `gemini_qc.py` is pending
  work, to land with the tool's next update.

### 4. Qwen web — sound + vision, short clips only

- Route: chat.qwen.ai (sign in using the owner's private credentials store; never store account emails or logins in this repo). Model: **Qwen3.5-Omni-Plus** (Qwen3.8-Omni-Flash is
  the fallback).
- Verified 2026-11-25 on a 90-second clip of E9: it genuinely processes BOTH
  the picture and the soundtrack — it read on-screen texts exactly and
  paraphrased the narration's actual topics. Its specific sound complaints
  that day (a constant hiss, music swelling over the voice) did NOT match the
  measured mix or the Gemini web hearing — triage its findings like any
  other route's, frame-verify before accepting.
- **Upload limit in practice:** the full review encode (~31 MB) failed five
  times with Qwen's own "Upload failed" error; a 90-second 1.8 MB clip
  uploaded at once. Use Qwen for short windows (of the finished film —
  samples are no longer web-reviewed; see the scope note at the top),
  not whole episodes. An age-confirmation dialog (birth year) gates
  the first send.

### The one review copy (owner order 2026-12-08)

For cold review of a finished film, make **ONE low-size copy — 480p
small, about 17 MB for a ten-minute film — and use that same copy for
every AI reviewer** (Gemini, ChatGPT, Qwen). The agent itself makes
the copy, uploads it to the reviewers, and brings back their results;
never hand the owner a link or a prompt to run himself. Basis: E15's
47 MB copy worked for Gemini and ChatGPT but Qwen refused it
repeatedly; the 17 MB copy worked for all three.

### What leaves the house

- Only **ARTIFACT + CONTRACT** leave the house: the sample file under review and
  the cold prompt (web routes) or the tool's fixed prompt (API route).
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
- [ ] **No sound effects:** no sound effect is present. SFX are removed;
      narration + music only.
- [ ] **Counters:** no counter that steps instead of counting, and no counter that
      vanishes at its final value instead of holding it to be read.
- [ ] **Documents:** no document that starts unreadably small, and no document cut
      before it can be read.
- [ ] **Fresh-eyes factual pass:** the fresh-eyes factual viewer pass (above)
      has run on this file by an agent that did not build the episode, and
      every mismatch it reported is triaged.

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
  asking for banned SFX, or for dropping the word-by-word reveal. Do not re-open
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
