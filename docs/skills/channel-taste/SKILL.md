---
name: channel-taste
description: Use when making or checking a visual decision for a Blueprint Error episode — typography, text plates, credits, number cards, document shots, highlights, grade, image selection, or thumbnails — and before delivering any visual sample, as the pre-delivery checklist of the owner's settled rulings.
---

# Channel Taste — the owner's settled visual rulings, as a pre-delivery checklist

> Written for this toolchain, 2026-11-22, from the owner's settled rulings and the recorded production practice; no upstream.

## How to use this skill

These are **stable principles**, stated as the questions to ask before any visual
delivery. They encode the owner's settled rulings so a delivery can be checked
against them without re-deriving them each time.

- **Living sources:** the principles point to where the binding detail lives —
  the kit's `docs/FROZEN_FORMAT_V1.md` and the owner's rulings as recorded in
  MEMORY. Read those for the current form of a ruling; this checklist carries the
  principle, not a copy of the detail.
- **No hardcoded numbers here.** Ratios and thresholds drift as the format is
  tuned, so they are **not** written into this skill. They live in the Frozen
  Format `limits.json`, which is their single source.
- **Precedence:** where a ruling here and the Frozen Format doc disagree, the
  **Frozen Format doc and `limits.json` govern the numbers** and **this checklist
  governs the questions to ask**. A disagreement is reported, not silently
  resolved in favour of this file.

Run every item below against the delivered file before delivery. An item that
fails is fixed in the work, not argued away.

## Typography — word-by-word reveal

- [ ] Is the typography revealed **word by word, at the spoken onsets** — each
      word appearing as it is spoken? The onset is the ACOUSTIC onset measured
      from the narration audio, never the ASR stamp alone: a word after a pause
      stamped at the pause's start appears early and waits on screen (owner
      catch, E14, 2026-12-05 — "Start" sat 0.94 s early; mechanised in lib-2.16).
- This is a **CLOSED question**. The owner heard the alternatives and settled it.
  Do not reopen it, and do not propose alternatives (grouped reveals, full-sentence
  reveals) in a delivery, a brief, or a review triage.

## Text plates — hug, frosted, emptiest zone

- [ ] Does each text plate **hug the text** — no oversized boxes, no dead padding?
- [ ] Is the plate **frosted, so the backing ghosts through** it, rather than an
      opaque block?
- [ ] Is the plate placed on the **measured emptiest zone** of the picture — the
      zone actually measured as emptiest, not the zone that merely looked empty?

## Channel palette — Blueprint Error

- [ ] Do mattes, cards and the end card use the **Blueprint Error palette**:
      deep blueprint navy `#0B192C` ground, ivory `#F8FAFC` type, a single
      signal amber `#F59E0B` accent? No brown-gold surfaces.

## Credits — bottom-left, vertical amber bar, unfrosted plate

- [ ] Is every source photo and document file **100% raw and clean** — NO
      credit, watermark or caption burned into the image file itself?
- [ ] Does every credit pass **strictly through the shotlist `credit` field**,
      so the Remotion template renders it as a static plate that never zooms
      or pans with the picture?
- [ ] Is every credit **bottom-left**?
- [ ] Does it carry a **vertical amber (`#F59E0B`) bar at the credit's left**?
- [ ] Does it sit on an **unfrosted** plate? (The frosted-plate rule above is for
      narration text plates; credits are the stated exception.)

## Number cards — truly count, land on time, hold

- [ ] Does the number **truly count continuously** — rolling through the values —
      rather than stepping between a few static values?
- [ ] Does the count **land on time**, starting and finishing with its spoken
      moment?
- [ ] Does the **final value hold for its reading time** — long enough to be read —
      instead of vanishing or cutting away the instant it lands?

## Document quotes — typeset line + small source chip (S23 amendment, 2026-12-30)

- [ ] Is every document quote the **verbatim line typeset large and crisp in
      code** (QuoteCard `props.quote`), word for word the proof-checked source
      quote?
- [ ] Does the scan appear **only as a small source chip** with its citation
      (`props.source_chip {file, citation}`, top-right) — provenance, never the
      thing the viewer reads?
- [ ] Is there **no full-frame or reading-size page scan** anywhere (E09: 28 of
      41 assets were illegible photocopy plates)? From Episode 10 the validator
      refuses DocPage and any document used as a full-frame asset; the
      DocPage/highlight checks below apply to earlier episodes only.

## DocPage zooms — visible push-in, centre, readable throughout (before Episode 10)

- [ ] Is the zoom **visibly a push-in of about 1.6–2×** — a real zoom the viewer
      can see, not a token scale change? (The binding figures live in
      `limits.json`; the principle is that the zoom must read as a zoom.)
- [ ] Does the shot **start at a readable size** — never unreadably small?
- [ ] Does the zoom **land on the document's centre** — not drifted toward a focus
      paragraph or pushed aside to clear another element?
- [ ] Does it **hold at the final size for the spoken lines' reading time**, so the
      lines can actually be read before the shot ends?

## Highlights — draw on, exactly the spoken lines, body text only (DocPage, before Episode 10)

- [ ] Does each highlight **draw on progressively across the line**, like a marker
      stroke, as the line is spoken — never popping in as a full rectangle?
- [ ] Does it cover **exactly the lines the narration refers to at that moment** —
      no more, no fewer?
- [ ] Is it on **body text only — never page furniture** (running heads, headers,
      folios, reprint banners)?
- [ ] Is the band **slightly larger than the text it marks** — the full text
      inside the band with a **safe margin on every side**? A band that clips
      letters on any edge is a defect (owner ruling, 2026-11-25, caught by his
      own eyes on an E10 frame the reviews had passed).
- [ ] Does a multi-line band read as **ONE clean band** — never as thick
      per-line colour strips stacked on each other with visible seams and
      double-coloured overlaps where the strips meet? (Owner ruling,
      2026-12-01, on E12's §60 band: «هایلایت‌ها رنگ زخیم روهم افتاده نداشته
      باشن» — for future videos the highlight must not carry thick
      overlapping colour.)

## Shot backing — no black-screen shots

- [ ] Does **every shot carry a real visual backing** (photo, document, map —
      treated for text where text sits on it)?
- [ ] Is there **no text-only shot on a near-black matte**? A text-only matte reads
      to the owner as a black screen, whatever it was designed as.

## Composition — the viewer's-eye pass (owner catches, E11, 2026-11-30)

The owner caught all four of these in E11 AFTER the coordinator's full
frame review and the cold reviews had passed the film. They are quality
and composition defects, not correctness defects — the correctness
checklist does not see them. Ask these questions of every frame, with a
viewer's eye, not a proofreader's:

- [ ] **Face zooms land on the eyes.** Does every photo with a dominant
      face carry a measured face box, and does the zoom point sit in the
      eye band (the upper part of the box) — never the picture's centre,
      the chin, or the neck? A photo with no recorded face box does not
      ship. (E11: four text-over-photo shots zoomed off the face because
      no box had been recorded for them.)
- [ ] **Documents sit centred.** Is the printed content measured inside
      its image (content-box), with no one-sided blank margin beyond a
      real page margin (~18%)? Book scans are often spread scans — the
      printed page beside a blank facing page — and a crop that keeps
      the blank page puts the document off-centre on screen (E11_33/45/58).
      Re-crop to the printed page.
- [ ] **Every chart adds information.** For each chart frame: what does
      this show that the spoken words do not already say? If nothing,
      redesign the beat. Values within ~10% of each other never get a
      bar chart (E11_21: $58.6M vs $58.5M as two identical slabs). A
      line chart needs a real multi-point series from the research —
      a two-point straight slope is decoration, not data, and it hides
      the real path. The chart plate hugs its data; a mostly-empty
      plate is a defect, not a style.
- [ ] **Chart labels live inside the plate.** Do the first/last axis labels
      and point callouts sit fully inside the plate with a real margin —
      never flush to its edge or spilling outside it (owner catch, E14_35,
      2026-12-05; mechanised in lib-2.16 — the plot reserves the widest
      edge label's half-width plus margin)?

## The series grade — warm unified, image layer only

- [ ] Is the grade the **warm unified grade (grade 3)** — the owner's pick from the
      eye test — and is it applied to the **image layer only**?
- [ ] Do **charts and the ivory/amber-on-navy typography stay crisp**, outside the grade?
- [ ] Are the grade's calibration conditions held?
  - Deepest shadows **lifted slightly**, never crushed to black.
  - **Documents near-neutral, with the lightest touch** of the grade.
  - **Amber accents never bare on a light page** — always on a plate.
  - **Never warmer or more saturated than the approved test.** The approved test
    is the ceiling; a grade that exceeds it fails, however good it looks alone.
- A grade fixes colour mismatch. It never excuses a wrong-looking object — that is
  an identity problem (next item), not a grade problem.

## Image identity — read every image before use

- [ ] Has every image been **identity-read before use**: issuer / subject / date
      **as printed on the image itself**?
- [ ] Does that read include **page furniture** (running heads, headers, dates
      printed on the page) and the **credit text** that will appear on screen?
- An image whose own printed text contradicts the narration line it illustrates —
  or belongs to another era, issuer, or subject — is rejected before use, not
  explained after delivery.

## Image sourcing — Arkivism first, licence from the original page

- [ ] Was **Arkivism (arkivism.com) searched** as the discovery
      front-end before archive-by-archive hunting, with
      `arkivism_searched: Y/N` recorded in the pool record
      (N only with the reason)?
- [ ] Does every image's licence bind from the **ORIGINAL source
      page only** — never from Arkivism's public-domain label,
      which is a pre-filter, not proof?

## Thumbnails — dramatic scenes, agent-made in Google Flow, exact size

Owner rule changed 2026-12-02: the **agent builds the thumbnail images
itself in Google Flow**; the owner no longer renders them. (The older
owner's-own-creation-first rule is superseded — do not apply it.)

- [ ] Is the thumbnail a **dramatic AI-generated scene** (faces, story moment,
      motion) rather than a plain document / photo composite?
- [ ] Was it made by the agent in **Google Flow** (flow.google.com,
      the Flow/Gemini Pro account): New Project, model **Nano Banana 2.1**,
      aspect **16:9**, outputs **x4** (change the x2 default)?
- [ ] Does every prompt contain the phrase **"YouTube Thumbnail"** (at its
      start or within its text)?
- [ ] Per episode: **1 prompt × x4 = 4 images** in one project (one
      title + one thumbnail by default, docs/RULES.md K24; three concepts
      only past the K24 Test & Compare threshold), Download Project zip,
      best image picked — and if none of the four fit, the prompt re-rolled
      or revised (generation is free), never a defective image silently
      accepted?
- [ ] Was the prompt built from the **Flow prompt template** below, with
      every mobile-composition clause kept?
- [ ] Has the chosen image been **typeset by the agent to exactly 1280×720**,
      with crisp text — **at most 3 words**, sharing under 50% of the title's
      words (the thumbnail adds to the story-first title, never restates it)?
- [ ] Were the **real 320×180 and 160×90 previews** written by
      `thumbnail_contract.py proof` (beside the proof) opened and judged:
      subject, face/object and text still read at phone size, nothing
      clipped?

### Flow prompt template (mobile composition)

Fill the brackets; keep every clause. Most viewers meet the thumbnail at
phone size, so the composition is built for 320×180 first:

```text
YouTube Thumbnail, 16:9, dramatic cinematic scene: [the one story moment,
period-accurate]. Exactly ONE focal subject: [the person / object]. The
face or object is LARGE, filling roughly a third to half of the frame,
readable at phone size. Hard light/dark separation: the subject brightly
lit against a deep dark background, strong contrast, no midtone mush.
Leave one EMPTY DARK ZONE on the [left/right] third for up to 3 words of
text added later; no text, letters or logos in the image. No tiny props,
no signage, no small background details, no crowds.
```

## Sound — judged with every visual delivery

Included because a "visual" delivery is judged with sound on:

- [ ] Is the sound **narration + the approved music recipe only**?
- [ ] Does the **music bed cover the whole film** (owner rule 2026-12-10)? When a track ends, the next rotation track is placed on the
      timeline — no silent tail.
- [ ] Is there **no chapter-cut slap/shutter or repetitive effect** anywhere in the sample? Only a subtle, motivated UI/scene cue declared on the mix record may sound (RULES S27, owner 2026-12-31).
- [ ] Is the **horn motif absent**? It is banned forever, not merely unused.

## Verification

This checklist was applied correctly when:

- [ ] Every item above was checked on the delivered file, not on the design or the
      render settings
- [ ] No number in this skill was relied on — every ratio or threshold was read
      from the Frozen Format `limits.json`
- [ ] Any disagreement between this checklist and `docs/FROZEN_FORMAT_V1.md` was
      reported, with the Frozen Format doc governing the numbers
- [ ] No closed question (word-by-word typography above all) was reopened or
      offered as an alternative
