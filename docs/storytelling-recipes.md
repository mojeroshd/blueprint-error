# Storytelling recipes

Owner order 2027-01-01 07:36 EST (PR `storytelling-guardrails`). How to use
the five storytelling shot templates well, the editorial rules for hero
diagrams, beat-timed cues, and the three permanent YouTube packaging rules.
Shotlist writers read it before picking a storytelling template
(`docs/skills/scene-director/SKILL.md`); the cold reviewer checks against it
(`docs/skills/cold-review/SKILL.md`). The templates, their props and their
hard limits are in `docs/SCENE-AS-EVENT.md` ("Storytelling templates") and
`TOOLCHAIN/FROZEN_FORMAT_V1/src/contracts.json`; this page never loosens
them.

Every storytelling card needs `props.source`, the real record named on
screen (RULES S06). All painted text sits at or above the 36 px layout floor
(30 px for the attribution line). Layout refuses anything that does not fit.
It never shrinks below the floor or clips.

## Recipe cards

### DossierCastGrid

- **Use when** the line introduces 2–5 named people and their roles in one
  breath: the cast of an incident, a board, a chain of command.
- **Avoid** a single person (use a portrait shot), more than 5 people
  (split the beat), or people the line does not name.
- **Caps:** name ≤ 2 words where possible. Role ≤ 4 words. Key fact ≤ 8 words
  with one number. Status badge 1–2 words (`25 years`, `Cooperated`). Spotlight
  cues ≥ 18 frames apart, on the word that names the person.

### PrimaryArtifactCard

- **Use when** the words of a real tweet, email, headline or court /
  engineering filing are the evidence.
- **Avoid** paraphrase, composite or "representative" artifacts (S06: never
  invented), and an artifact whose point is not in its words.
- **Caps:** body ≤ 45 words. The highlight is the exact spoken phrase, ≤ 12
  words. Crimson highlight only for the damning line (one per frame).

### FlowNetworkDiagram

- **Use when** money, approvals or a load path passes between 3–6 named
  parties and one link breaks.
- **Avoid** proportional amounts (MoneyFlow2), more than 8 edges, and flows
  with no break or turn (say it in one line instead).
- **Caps:** node label ≤ 3 words. Role ≤ 3 words. Edge value ≤ 12 characters.
  Warning ≤ 8 words. One `broken` edge. Edges land on the words that name them
  (`edgeStarts`, beat-timed below).

### MapLocationZoom

- **Use when** the line places an event, moves between places, or zooms from
  a region to a city.
- **Avoid** more than 3 stops, invented routes, and maps that add no place
  the line names.
- **Caps:** stop name ≤ 4 words. Date ≤ 14 characters. Caption ≤ 10 words. The
  camera lands on each stop on the word that names it (`arriveFrames`). Each
  card stays up long enough to read: `dwell(words)` in
  `src/templates/storytelling/motion.ts`.

### CodeSpecTerminal

- **Use when** a real code line, config flag, database record, spec /
  standard clause or terminal log is the evidence.
- **Avoid** illustrative or invented code (S06), excerpts longer than the
  spoken point, and lines wider than the code column.
- **Caps:** 3–12 lines shown. Code rows are set in the bundled IBM Plex Mono at
  36 px, so about 36 monospaced characters per line fit beside an annotation
  (about 52 without one). Cut the excerpt or drop the annotation; layout
  never clips. Each `match` is the exact spoken token on its line. Annotation
  ≤ 12 words. Cite file, line numbers and version in `source`.

## Editorial hero-diagram rules

- **2–3 hero diagrams per episode.** A hero diagram is the one storytelling
  card the chapter is built around. More than 3 stops it being a hero.
- **No Mermaid look.** No default rounded boxes, no auto-layout arrows, no
  flowchart-tool palette. Nodes are editorial: serif labels, hairline rules,
  WARM UNIFIED tokens only.
- **No drop shadows**, except at most one `SHADOW_CALLOUT` per frame. That is
  the single lifted callout the eye must land on. Everything else sits flat on
  the plate.
- **At most one crimson accent per frame.** Crimson marks the failure: the
  broken edge, the damning phrase, the missing check. Crimson strokes and fills
  use the channel crimson. Crimson *words* use `STORY_CRIMSON_TEXT` (#E08B7B,
  7.03:1 on CHARCOAL). The stroke crimson is under 4.5:1 as text on dark
  backgrounds (`tools/contrast-check.mjs`).
- **4 px grid.** Offsets, gaps and radii are multiples of 4 px at 1080p.
- **Contrast.** Faint text is the cream at 50 % (`STORY_TEXT_FAINT`, 4.66:1 on
  CHARCOAL). No text under 18 px at 1080p. The WCAG minimum is 4.5:1 under
  24 px and 3.0:1 for large text and graphics. CI runs `tools/contrast-check.mjs`
  over the palette and every template.

## Motion presets

All easing comes from `src/templates/storytelling/motion.ts` and uses
Remotion `Easing` only. CSS transitions, timers and clocks are banned in
`src/templates/**` (`tools/lint-remotion.mjs`).

- `EASE.SETTLE` is an arrival that lands softly. `EASE.GLIDE` is a move
  between two states: edges, routes, marker sweeps. `EASE.EXIT` is a leave
  that accelerates away. `EASE.PRESS` is a short, firm emphasis.
- `STAGGER = {step: 4, max: 24, maxMovers: 3}`. Element *i* starts
  `min(i × step, 24)` frames late. At most 3 elements of one staggered group
  move at once.
- `dwell(words)` is the reading hold in frames: 0.5 s plus 3.3 words per
  second, never under 18 frames.

## Beat-timed cues (word-level VO)

`src/templates/storytelling/schemas/vo-cues.ts` turns a cue sheet into frame
props. Each cue names one word of the word-level alignment and one beat:

- DossierCastGrid `spotlight[]`
- PrimaryArtifactCard `highlightStartFrame`
- FlowNetworkDiagram `spotlight[]` and `edgeStarts[]`
- MapLocationZoom `arriveFrames[]`
- CodeSpecTerminal `highlights[].fromFrame`

The frame is `round((startMs − sceneStartMs) × fps / 1000) − 2`, so the
picture leads the word by 2 frames. The sheet is refused if:

- two cues share an anchor;
- the words run backwards;
- a cue frame falls outside the shot;
- cue frames do not strictly increase;
- spotlight cues sit closer than 18 frames;
- edge or stop cues do not cover every edge or stop exactly once.

A word aligned with confidence under 0.6 is a warning. Check it by ear.

## Beat-timed SFX (subtle, motivated cues only)

RULES S27 stays the rule, and `music_bed.check_sfx_cues` stays its check. The
mix is narration plus music. A sound effect is allowed only as a subtle,
motivated UI or scene cue declared on the mix record:

- `motivation ui | scene`
- a `reason`
- at least 12 dB under the narration
- at least 0.5 s from any chapter cut

Slap, shutter, whoosh, impact and horn are refused. On Blueprint Error the
working default is still no SFX, so a cue is the exception and needs its
reason. When a storytelling beat earns one:

- **Cue on the visual frame.** The sound lands on the frame the beat lands
  (the edge arrives, the stamp hits, the map pin drops). That frame already
  leads the VO by 2 frames.
- **At most 1 cue per second, at most 6 per template shot.**
- **Keep off stressed VO words.** Shift the cue ±3 frames off a stressed word,
  or duck it a further 12 dB under the S27 floor while the word sounds. Never
  raise it.
- **Licensed assets only.** Every SFX file is CC0 or licensed and recorded in
  `TOOLCHAIN/FROZEN_FORMAT_V1/assets/sfx/sfx-manifest.json` (file, sha256,
  licence, source URL). The manifest ships empty. No audio asset is in the
  repository until one is cleared.
- Audio targets are unchanged: the −16 LUFS narrator VO chain, the −14.5 LUFS
  final YouTube master, and the music bed's existing levels.

## YouTube packaging (permanent rules)

These three rules sit beside RULES K24 and STAGE_RULES P4 and D11. The
mechanical checks stay where they are: the title cap and the thumbnail proof.

1. **Title under 55 characters**, with a curiosity gap or a concrete
   contrast. Never a dry news summary. K24's mechanical cap stays "at most 55
   characters". Aim below it, and keep K24's anchor plus number or contrast.
2. **Thumbnail: one focal face or object, plus at most 3 bold,
   mobile-legible words.** Use zero ad-suitability trigger words: no "DEAD",
   "KILLED", "DEATH", "MURDER", "MASSACRE" or "GORE". Say the stakes with a
   number or contrast instead. K24's focal ≥ 40 % and ≤ 3 words still apply.
3. **0:00–0:15 cold open.** The hook opens immediately on a concrete open
   loop (the moment, the number, the question the film answers) before any
   exposition, context or channel intro.
