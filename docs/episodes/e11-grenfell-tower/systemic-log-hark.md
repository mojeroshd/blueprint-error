# E11 Grenfell — systemic defects for Hark (Pass 2, 2027-01-01)

Not patched inside the episode; toolchain-level:

1. QuoteCard copy trap: text-fidelity (contiguous narration) + structured-copy
   (phrase-whole only) + D6 hold together force single-word QuoteCards whenever
   no clause segment fits the shot (40 of 96 in E11). Authored headlines are
   refused on QuoteCard, PhotoCard is capped at 30%, KineticStatement at 3 uses.
   There is no template for an authored headline over a coded backing at scale.
2. HeroObject cross_section only draws a structural member (slab/beam). A wall
   build-up (ACM PE core, cavity chimney) has no hero template; E11 labels a
   beam COMPARTMENTATION / ACM PE CORE / VENTILATED CAVITY.
3. PrimaryArtifactCard headline variant defaults publication to "The
   Publication" when `publication` is omitted, and spec-parity only flags it
   advisory. Default should refuse or derive from authorName.
4. CodeSpecTerminal accepts invented spec summary lines with no verbatim-source
   check beyond the source string (S06 unenforced for `code` content).
5. Coded-backing motif identity is not gated: 6 drawings reused ~20x each
   passed validator + preflight (background audit counted (kind,variant)
   flips/crops as distinct). No motif-repetition cap in the gates.
6. CARD-by-cue authoring in the episode builder silently overwrote duplicate
   dict keys, giving consecutive identical card titles; no duplicate-copy gate.

## R3 (owner-authorized surgical)
- HeroObject cross_section is inherently a beam on supports; compartmentation replaced with KineticStatement chain, ACM/cavity heroes remain beam-shaped (validator requires 2-3 HeroObject sections).
- Gemini TTS accepts `seed` but ignores it: two identical seeded whole-narration requests differed (527.262s vs 527.592s).
- Validator derive_seam assumes a 2-part split; single-take narration needs the closing-breath seam declaration.
- Face detector false-positive on Grenfell fire photo (06-fire-wider-view) despite no_face adjudication; cropped backing passes.
