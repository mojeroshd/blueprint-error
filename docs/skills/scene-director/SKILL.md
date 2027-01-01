---
name: scene-director
description: Scene Director — whole-film direction pass for Blueprint Error engineering-failure documentaries: acts/chapters, rhythm, seam beats, transitions vocabulary, hero holds. Use before shotlisting and again on the assembled film.
---

# Scene Director

Owner ruling 2026-12-14: scene design is directed as a whole film, not
per-shot template filling. A director pass runs BEFORE shotlisting
(period photos/documents sourced first) and again on the assembled
film (frames + timing), before owner viewing.

## The pass, in order
1. **Acts/chapters first.** Divide narration into chapters by argument
   turn, not by template availability. Each chapter gets: key question,
   establishing real photo/document, detail shots, one hero hold
   (number/document/comparison held long enough to read), exit beat.
2. **Narration seam = chapter break.** Two-part narration split sits
   inside a deliberate beat: chapter title or key question over a
   related real photo/document, music breath (bed dips/pauses), thought
   pause before part 2 speaks. Tone/speed change must read as a new
   chapter, never as a splice. Gate: seam shot is a chapter beat with
   >=1.2s hold before/after, no diagram mid-reveal across the seam.
3. **Rhythm variation.** Shot lengths vary with meaning: establishing
   wide -> detail -> evidence -> hero hold. No metronome cuts; no
   same-template run >3; semantic change every 2.5-4s, new composition
   every 7-11s, nothing static >12s.
4. **J/L-cut feel under continuous narration.** Picture changes land
   slightly before/after sentence ends, not always on them; next
   chapter's picture may arrive under the last words of the previous
   (L) or narration leads into a held picture (J). Judge cuts by
   playing across them.
5. **Breath beats.** Deliberate pause/hold before a reveal and after
   it lands; music dips under key lines, returns after. Silence is a
   tool, not dead air: the held frame must carry meaning.
6. **Transitions: small vocabulary.** Hard cut default; dissolve only
   for time/place change; wipe only for mechanism direction. No
   decorative transitions. Every transition answers: what does it clarify?
7. **Juxtaposition meaning.** Adjacent shots must argue: claim ->
   document, part -> failure, decision -> consequence, warning ->
   overrule.
   If a shot could move unchanged into another episode, cut it.
8. **Coded base, hero photos (owner 2026-12-30, from Episode 10).**
   About 80% of shots are coded visuals (diagrams, structural
   cross-sections, charts, maps, number comparisons, typeset document
   quotes) and about 20% hero archival photos — PhotoCard/PhotoFull at
   most 30% of non-EndCard shots, each >= 1200 px wide and full-tone
   (validator). A document is quoted, not scanned: verbatim line on a
   QuoteCard + small `props.source_chip {file, citation}`; never a
   DocPage or a full-frame page scan. No gap over 6.0 s between visual
   events (shot starts, diagram/compare beats; camera moves do not
   count), and 0:00-0:05 opens on an animated outcome/tension event.
   Floating icons and decorative stock banned; present-day imagery
   only for present-day lines.
   **One recurring hero member (Hero Object PR #2):** plan the
   episode's structural cross-section (HeroObject `cross_section`)
   as one object that returns at each act turn — same
   `chart.section_id`, `chart.stage` 1, 2, 3 ...; earlier stages
   `carried: true` (no `at`, complete from frame one), at least one
   new stage animating in per appearance, never stepping back, and
   nothing after failure (docs/SCENE-AS-EVENT.md "Hero Object").
   **Storytelling cards (owner 2027-01-01):** a people / cast
   breakdown is a `DossierCastGrid` (2-5 named people: role, one key
   fact, optional status badge and archival portrait — a monogram
   stands in when none is pooled; spotlight each person on the beat
   the line names them). A tweet, email, headline or court /
   engineering filing shown as the evidence is a `PrimaryArtifactCard`
   with the artifact's exact words and the spoken phrase highlighted
   (the phrase must occur in the text; crimson for the damning line).
   Neither takes a shot asset or credit: the source line is
   `props.source` (docs/SCENE-AS-EVENT.md "Storytelling templates").
   **Second set (owner 2027-01-01):** a who-to-whom chain (money,
   approvals, a load path; 3-6 named parties, one link `broken`
   with its warning) is a `FlowNetworkDiagram`; a located event,
   a move between places or a region-to-city zoom is a
   `MapLocationZoom` (preferred over MapShot for new shotlists);
   a code line, flag, record, spec clause or terminal log shown as
   the evidence is a `CodeSpecTerminal` with the real, cited
   excerpt and the spoken token as an exact `match`. All three
   require `props.source` (RULES S06) and take no shot asset or
   credit (docs/SCENE-AS-EVENT.md "Storytelling templates, second
   set"). Before picking any of the five, read the recipe cards
   (when to use / avoid, word and size caps, 2–3 hero diagrams per
   episode, one crimson accent per frame) and time its beats to the
   spoken words: docs/storytelling-recipes.md.

9. **Retention upgrades (owner 2026-12-25; narration half in
   docs/STORY_FORMAT.md, scene half in docs/SCENE-AS-EVENT.md).**
   Check each on the plan and again on the assembled film:
   - **0:00 paradox hook, just-in-time hardware:** the film opens
     inside the paradox or a tense human decision (never a date/
     casualty lead); every shot in the first 30 s is <= 6 s; The
     Break's live timeline starts right after The Question (~0:35);
     mechanical cutaways are 30-45 s, placed where each part fails;
     the opening mystery stays unresolved until the climax.
   - **Named humans, orgs and real quotes:** every chapter names a
     real person or organization from the record on screen or in the
     line; 1-2 verbatim `QuoteCard`s per episode from participants,
     transcripts or memos. No faceless "the crew".
   - **Schematics and memos:** from Episode 10 a memo/report line is
     a QuoteCard (verbatim, typeset) + source-scan chip and a
     schematic is rebuilt in code (diagram / structural cross-section);
     before Episode 10, 3-5 `DocPage` shots with 1.5-2.0x push-in +
     highlight band. Never a static `PhotoFull` PNG pan over a
     schematic.
   - **Visual variety / anti-matte-wall:** dimmed real photo backing
     behind >= 80% of `NumberCard2` and `KineticStatement` shots;
     <= 4 three-node `chain` diagrams (vary layout; `MoneyFlow2`,
     `UnitGrid2` where they fit); zero image-free text slides in The
     Break; no echo captions repeating narration verbatim; 2-3.5 s
     cuts at the climax; a `transition_in` opens each chapter.
   - **Disciplined `NumberCard2`, tight ending:** <= ~5 `NumberCard2`
     shots, real quantitative magnitudes only (never a word like
     "NEITHER"); the wrap-up after the climax is <= 20 s with one
     crisp accountability Ledger card.

## Gate (deliberate violation must block)
Director checklist in production line: chapters declared, seam beat
present, hero holds listed, transition vocabulary respected,
asset-backed runtime share >=55% (before Episode 10; from Episode
10 the positive visual spec in item 8 instead), same-template run <=3, and the
retention upgrades above (item 9) checked and recorded in the
director pass. A shotlist
without a director pass does not seal scene_sample.

Prior art: documentary editing practice — split edits (J/L) hide
seams, silence/breath before-after key lines, cut for emotion/story
before geometry (Murch), assembly->rough->fine stages, chapter
hinges worked as transitions not footage faults.

## Restored skeleton (existed Nov, orphaned Dec — owner 2026-12-14)
Retention structure: paradox open loop at 0:00, live timeline from
~0:35, re-hook every 60-90s, close loops explicitly (opening mystery
at the climax), story sheet before scenes, ~8 chapters.
Directing levers (13): establishing, detail, evidence document,
hero number, comparison, map, portrait, chapter title, breath beat,
juxtaposition, callback object, present-day stake, next-episode hook.
NOT restored: per-section narration direction, SFX, horn motif,
directing_inputs contract.

## Blueprint Error look and credits (owner 2026-12-24)
- Palette: deep blueprint navy `#0B192C` ground, ivory `#F8FAFC`
  type, a single signal amber `#F59E0B` accent. No brown-gold mattes
  or cards.
- Credits: source photos and documents stay 100% raw and clean — NO
  credit, watermark or caption is ever burned into an image file.
  Credits pass strictly through the shotlist `credit` field, so the
  Remotion template renders them as a static plate that never zooms
  or pans with the picture.

## Root-correction principle (owner 2026-12-14)
Every fix lands in the permanent production path/rules/tests;
the current episode is only the proof case. No episode-only patches.
