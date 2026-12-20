#!/usr/bin/env python3
"""FROZEN FORMAT — regression tests for the v2.5 word-sync pairing
fix (shora 2026-11-24, defect A: E9's correct shotlist false-failed
94 pairings in the v2.4 auditor — display digit tokens never
expanded, glued multi-word ASR atoms never split, voice-stage-
adjudicated spelling variants rejected).

v2.6 additions (red-team A1/A2, 2026-11-24): numbers >= 10,000
spell through the full scale recursion (the "$12,500" fixture
passes; a wrong large number still fails), and the apostrophe is
significant for token identity ("We'll" != "Well", "it's" !=
"its", both directions fail; agreeing apostrophes pair).

  GOOD  digit display token pairs with the ASR digit atom (1944)
  GOOD  digit display token pairs with spoken word atoms (15/fifteen)
  GOOD  glued ASR atom splits on the build's even rule (to $40)
  GOOD  decimal currency pairs form-for-form ($42.22 in a glued atom)
  GOOD  adjudicated variant pairs WITH its record (defences)
  GOOD  legacy concatenation pairing unchanged (brand-new, tenpenny)
  GOOD  continuation inside one atom's expansion (thirty percent)
  BAD   wrong digit vs speech (1944 displayed, 1945 spoken)
  BAD   wrong decimal digit vs speech ($42.22 vs $42.23)
  BAD   deliberately shifted onset (0.30 s early)
  BAD   mistimed sub-token of a glued atom (timed from atom start,
        not from its even-split slice)
  BAD   spelling variant with NO adjudication record
  BAD   spelling variant whose pair the record does not name
  BAD   token integrity: fewer data entries than rendered tokens
        (the pilot -02 B6_C3 class the auditor was built to catch)

Usage: python3 tools/word_sync_negative_tests.py
Exit 0 when every expectation holds.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import word_sync_audit as wsa  # noqa: E402

EARLY, LATE = 0.05, 0.20
BASE = 100.0  # shot start (episode-absolute)


def shot(text, ats):
    toks = text.split()
    assert len(toks) == len(ats)
    return {"shot_id": "T_01", "template": "KineticStatement",
            "start": BASE, "end": BASE + 30.0,
            "props": {"statement": {
                "text": text,
                "words": [{"text": t, "at": a}
                          for t, a in zip(toks, ats)]}}}


def asr(*atoms):
    """atoms: (word, start_offset, end_offset) shot-relative."""
    return [{"word": w, "start": BASE + s, "end": BASE + e}
            for w, s, e in atoms]


def run(text, ats, atoms, variants=frozenset()):
    sl = {"shots": [shot(text, ats)]}
    v, _stats = wsa.audit(sl, asr(*atoms), EARLY, LATE, variants)
    return v


CASES = []


def case(name, expect_fail, *args, **kw):
    v = run(*args, **kw)
    ok = (len(v) > 0) if expect_fail else (len(v) == 0)
    CASES.append((name, ok, v))


# GOOD: digit token vs digit atom — onsets identical (E9_07's shape)
case("digit token vs digit atom (1944)", False,
     "written in 1944 at Bretton",
     [0.50, 0.70, 0.97, 1.79, 2.21],
     [("written", 0.50, 0.70), ("in", 0.70, 0.97),
      ("1944", 0.97, 1.79), ("at", 1.79, 2.21),
      ("Bretton", 2.21, 2.51)])

# GOOD: digit token vs spoken word atom (E9_31's '15'/'fifteen')
case("digit token vs word atom (15)", False,
     "August 15 advisers", [0.10, 0.40, 0.90],
     [("August", 0.10, 0.40), ("fifteen", 0.40, 0.90),
      ("advisers", 0.90, 1.40)])

# GOOD: glued atom split evenly — 'to $40' spans [2.00, 2.70];
# the build's split gives 'to' 2.00, '$40' 2.35 (E9_13's shape)
case("glued atom even split (to $40)", False,
     "spiked to $40 an ounce", [1.00, 2.00, 2.35, 2.70, 2.90],
     [("spiked", 1.00, 2.00), ("to $40", 2.00, 2.70),
      ("an", 2.70, 2.90), ("ounce", 2.90, 3.40)])

# GOOD: decimal currency inside a glued atom (E9_45's shape)
case("decimal in glued atom ($42.22)", False,
     "second to $42.22 an ounce", [0.50, 1.00, 1.97, 2.94, 3.20],
     [("second", 0.50, 1.00), ("to $42.22", 1.00, 2.94),
      ("an", 2.94, 3.20), ("ounce", 3.20, 3.80)])

# GOOD: adjudicated variant WITH its record (E9_13's defences)
case("variant with record (defences)", False,
     "The defences had begun", [0.10, 0.40, 0.90, 1.20],
     [("The", 0.10, 0.40), ("defenses", 0.40, 0.90),
      ("had", 0.90, 1.20), ("begun", 1.20, 1.60)],
     variants=frozenset({("defences", "defenses")}))

# GOOD: legacy concatenation pairing (brand-new, tenpenny)
case("legacy concatenation (brand-new)", False,
     "a brand-new tenpenny nail", [0.10, 0.40, 0.90, 1.30],
     [("a", 0.10, 0.40), ("brand", 0.40, 0.65), ("new", 0.65, 0.90),
      ("ten", 0.90, 1.10), ("penny", 1.10, 1.30),
      ("nail", 1.30, 1.60)])

# GOOD: continuation — 'percent' is sub-token 1 of the '30%' atom
case("continuation in one atom (30%)", False,
     "thirty percent margin", [0.10, 0.35, 0.80],
     [("30%", 0.10, 0.80), ("margin", 0.80, 1.20)])

# BAD: wrong digit vs speech
case("wrong digit (1944 vs 1945)", True,
     "written in 1944 at Bretton",
     [0.50, 0.70, 0.97, 1.79, 2.21],
     [("written", 0.50, 0.70), ("in", 0.70, 0.97),
      ("1945", 0.97, 1.79), ("at", 1.79, 2.21),
      ("Bretton", 2.21, 2.51)])

# BAD: wrong decimal digit vs speech
case("wrong decimal digit ($42.22 vs $42.23)", True,
     "second to $42.22 an ounce", [0.50, 1.00, 1.97, 2.94, 3.20],
     [("second", 0.50, 1.00), ("to $42.23", 1.00, 2.94),
      ("an", 2.94, 3.20), ("ounce", 3.20, 3.80)])

# BAD: deliberately shifted onset (0.30 s before the spoken onset)
case("shifted onset (-0.30 s)", True,
     "written in 1944 at Bretton",
     [0.50, 0.70, 0.67, 1.79, 2.21],
     [("written", 0.50, 0.70), ("in", 0.70, 0.97),
      ("1944", 0.97, 1.79), ("at", 1.79, 2.21),
      ("Bretton", 2.21, 2.51)])

# BAD: mistimed sub-token — '$40' timed at the glued atom's start
# (2.00) instead of its even-split slice (2.35): 0.35 s early
case("mistimed glued sub-token ($40)", True,
     "spiked to $40 an ounce", [1.00, 2.00, 2.00, 2.70, 2.90],
     [("spiked", 1.00, 2.00), ("to $40", 2.00, 2.70),
      ("an", 2.70, 2.90), ("ounce", 2.90, 3.40)])

# BAD: variant with NO adjudication record
case("variant without record (defences)", True,
     "The defences had begun", [0.10, 0.40, 0.90, 1.20],
     [("The", 0.10, 0.40), ("defenses", 0.40, 0.90),
      ("had", 0.90, 1.20), ("begun", 1.20, 1.60)])

# BAD: variant whose pair the record does not name
case("variant not in record (defences)", True,
     "The defences had begun", [0.10, 0.40, 0.90, 1.20],
     [("The", 0.10, 0.40), ("defenses", 0.40, 0.90),
      ("had", 0.90, 1.20), ("begun", 1.20, 1.60)],
     variants=frozenset({("cancelled", "canceled")}))

# GOOD (v2.6 red-team A1): a >= 10,000 display token expands to
# its spoken forms — the red team's exact fixture (correct timing
# false-failed under v2.5 because num_words returned ["12500"]).
case("large number pairs ($12,500)", False,
     "Losses reached $12,500 by Friday",
     [0.50, 0.90, 1.40, 3.20, 3.50],
     [("Losses", 0.50, 0.90), ("reached", 0.90, 1.20),
      ("twelve", 1.40, 1.70), ("thousand", 1.70, 2.00),
      ("five", 2.00, 2.20), ("hundred", 2.20, 2.50),
      ("by", 3.20, 3.40), ("Friday", 3.50, 3.90)])

# GOOD (v2.6 A1): millions spell through the same recursion.
case("millions pair ($3,250,000)", False,
     "the fund held $3,250,000 in gold",
     [0.10, 0.40, 0.70, 1.00, 2.60, 2.90],
     [("the", 0.10, 0.40), ("fund", 0.40, 0.70),
      ("held", 0.70, 1.00), ("three", 1.00, 1.30),
      ("million", 1.30, 1.60), ("two", 1.60, 1.85),
      ("hundred", 1.85, 2.10), ("fifty", 2.10, 2.35),
      ("thousand", 2.35, 2.60), ("in", 2.60, 2.90),
      ("gold", 2.90, 3.30)])

# BAD (v2.6 A1): a WRONG large number against speech still fails.
case("wrong large number ($13,500 vs spoken 12,500)", True,
     "Losses reached $13,500 by Friday",
     [0.50, 0.90, 1.40, 3.20, 3.50],
     [("Losses", 0.50, 0.90), ("reached", 0.90, 1.20),
      ("twelve", 1.40, 1.70), ("thousand", 1.70, 2.00),
      ("five", 2.00, 2.20), ("hundred", 2.20, 2.50),
      ("by", 3.20, 3.40), ("Friday", 3.50, 3.90)])

# GOOD (v2.6 red-team A2): apostrophe agreement pairs — a
# contraction and a possessive spelled the same on both sides.
case("apostrophe agreement (We'll / Treasury's)", False,
     "We'll audit the Treasury's vault",
     [0.10, 0.50, 0.80, 1.10, 1.60],
     [("We'll", 0.10, 0.50), ("audit", 0.50, 0.80),
      ("the", 0.80, 1.10), ("Treasury's", 1.10, 1.60),
      ("vault", 1.60, 2.00)])

# BAD (v2.6 A2): apostrophe collisions must NOT pair, either
# direction — a script typo is a token-identity failure.
case("apostrophe collision (display Well, spoken We'll)", True,
     "Well lose everything", [0.50, 0.90, 1.30],
     [("We'll", 0.50, 0.90), ("lose", 0.90, 1.30),
      ("everything", 1.30, 1.80)])
case("apostrophe collision (display We'll, spoken Well)", True,
     "We'll lose everything", [0.50, 0.90, 1.30],
     [("Well", 0.50, 0.90), ("lose", 0.90, 1.30),
      ("everything", 1.30, 1.80)])
case("apostrophe collision (display its, spoken it's)", True,
     "its value vanished", [0.10, 0.50, 0.90],
     [("it's", 0.10, 0.50), ("value", 0.50, 0.90),
      ("vanished", 0.90, 1.40)])

# BAD: token integrity — 2 entries for 3 rendered tokens (-02 class)
_sl = {"shots": [{"shot_id": "T_02", "template": "KineticStatement",
                  "start": BASE, "end": BASE + 30.0,
                  "props": {"statement": {
                      "text": "certificates were not",
                      "words": [{"text": "certificates", "at": 0.1},
                                {"text": "were", "at": 0.5}]}}}]}
_v, _ = wsa.audit(_sl, asr(("certificates", 0.1, 0.5),
                           ("were", 0.5, 0.8), ("not", 0.8, 1.0)),
                  EARLY, LATE)
CASES.append(("token integrity (entries < tokens)", len(_v) > 0, _v))


# --- Diagram title timing (PR #8 CR10/CR11/CR12) ---
# Headline groups-mode host carrying a diagram title. Other
# layers (element binding) may add their own violations for
# these minimal diagrams, so expectations filter to the
# title/transcript legs under test.
def _dg_case(name, ok, shot_doc, atoms):
    v, stats = wsa.audit({"shots": [shot_doc]}, asr(*atoms),
                         EARLY, LATE)
    CASES.append((name, ok(v, stats), v + stats["incomplete"]))


def _dg_shot(text, group_at, diagram, words=None):
    props = {"statement": {"text": text, "headline": True,
                           "groups": [{"text": text,
                                       "at": group_at}]},
             "diagram": diagram}
    if words is not None:
        props["words"] = words
    return {"shot_id": "T_09", "template": "KineticStatement",
            "start": BASE, "end": BASE + 30.0,
            "duration_s": 30.0, "props": props}


def _title_v(v):
    return [x for x in v if "painted diagram title" in x]


# CR11: titleAt {word: i} resolves to that word's at (0.62),
# no TypeError, no title violation.
_dg_case("diagram titleAt {word:i} resolves (CR11)",
         lambda v, s: not _title_v(v) and not s["incomplete"],
         _dg_shot("NO SUCH TREATY", 0.62,
                  {"title": "NO SUCH TREATY",
                   "titleAt": {"word": 1}},
                  words=[{"text": "NO", "at": 0.0},
                         {"text": "SUCH", "at": 0.62}]),
         [("such", 0.62, 0.9), ("treaty", 0.9, 1.3)])
# CR11/CR12: titleAt null paints at the 0.1 default and
# passes only with a measured title-word onset at/before it.
_dg_case("diagram titleAt null + measured onset passes",
         lambda v, s: not _title_v(v) and not s["incomplete"],
         _dg_shot("FOLLOW PAYMENT", 0.0,
                  {"title": "FOLLOW PAYMENT", "titleAt": None}),
         [("follow", 0.0, 0.4), ("payment", 0.4, 0.9)])
# CR12: absent titleAt with no measured title word in the
# shot is INCOMPLETE, never a pass on the default.
_dg_case("diagram titleAt absent, unmeasured -> INCOMPLETE",
         lambda v, s: any("painted diagram title" in x
                          for x in s["incomplete"]),
         _dg_shot("FOLLOW PAYMENT", 0.0,
                  {"title": "FOLLOW PAYMENT"}),
         [("unrelated", 0.0, 0.4), ("speech", 0.4, 0.9)])
# CR12: a fabricated declared anchor (0.2) with titleAt at
# the anchor still fails against the measured onset (3.0).
_dg_case("diagram fabricated anchor fails measured onset",
         lambda v, s: any("measured" in x for x in _title_v(v)),
         _dg_shot("FOLLOW PAYMENT", 0.2,
                  {"title": "FOLLOW PAYMENT", "titleAt": 0.2}),
         [("follow", 3.0, 3.4), ("payment", 3.4, 3.9)])
# Explicit headline-first titleAt 0.1 with the anchor at
# shot start (E21's authored shape): the EARLY side is
# not re-judged against later speech, but a title with
# no measured title word at all is INCOMPLETE (below).
_dg_case("diagram explicit headline-first title passes",
         lambda v, s: not _title_v(v) and not s["incomplete"],
         _dg_shot("ADDING UP WHO PAID", 0.0,
                  {"title": "ADDING UP WHO PAID",
                   "titleAt": 0.1}),
         [("who", 1.12, 1.4), ("paid", 1.4, 1.8)])
# CR PR #8 review 6431424242: an explicit titleAt that
# reveals AFTER the measured spoken onset (past the late
# tolerance) rejects, even in the headline-first shape
# whose early side is exempt.
_dg_case("diagram explicit title late vs measured onset "
         "fails",
         lambda v, s: any("AFTER" in x and "measured" in x
                          for x in _title_v(v)),
         _dg_shot("ADDING UP WHO PAID", 0.0,
                  {"title": "ADDING UP WHO PAID",
                   "titleAt": 5.0}),
         [("who", 1.12, 1.4), ("paid", 1.4, 1.8)])
# CR PR #8 review 6431424242: painted diagram titles are
# judged on every hero host (layout.mjs
# HERO_DIAGRAM_HOSTS), not only KineticStatement headline
# groups. A PhotoFull host with no statement at all: an
# absent titleAt with unspoken title words is INCOMPLETE,
# and an explicit titleAt before the measured onset is a
# bound claim that fails measured.
def _host_shot(template, diagram):
    return {"shot_id": "T_10", "template": template,
            "start": BASE, "end": BASE + 30.0,
            "duration_s": 30.0,
            "props": {"diagram": diagram}}


for _host in ("PhotoFull", "PhotoCard", "QuoteCard"):
    _dg_case(f"diagram title judged on {_host} host "
             f"(absent titleAt, unmeasured)",
             lambda v, s: any(
                 "painted diagram title" in x
                 for x in s["incomplete"]),
             _host_shot(_host, {"title": "FOLLOW PAYMENT",
                                "layout": "chain"}),
             [("unrelated", 0.0, 0.4), ("speech", 0.4, 0.9)])
_dg_case("diagram title on PhotoFull host, explicit "
         "titleAt late vs measured onset fails",
         lambda v, s: any("AFTER" in x for x in _title_v(v)),
         _host_shot("PhotoFull",
                    {"title": "FOLLOW PAYMENT",
                     "layout": "chain", "titleAt": 5.0}),
         [("follow", 1.0, 1.4), ("payment", 1.4, 1.9)])
_dg_case("diagram title on PhotoFull host, headline-first "
         "explicit titleAt passes",
         lambda v, s: not _title_v(v) and not s["incomplete"],
         _host_shot("PhotoFull",
                    {"title": "FOLLOW PAYMENT",
                     "layout": "chain", "titleAt": 0.1}),
         [("follow", 1.0, 1.4), ("payment", 1.4, 1.9)])
# CR PR #8 review 6432180098 (Major): the late check binds
# to the title phrase's ordered run, not the earliest
# incidental content word — 'payment' at 1.0s before
# 'follow payment' at 5.0s must not fail a title at 5.0s.
_dg_case("diagram late check binds phrase run, not "
         "incidental word",
         lambda v, s: not _title_v(v)
         and not s["incomplete"],
         _host_shot("PhotoFull",
                    {"title": "FOLLOW PAYMENT",
                     "layout": "chain", "titleAt": 5.0}),
         [("payment", 1.0, 1.4), ("arrived", 1.4, 1.8),
          ("follow", 5.0, 5.4), ("payment", 5.4, 5.9)])
# Same shape with NO ordered run measured (only the
# incidental word): INCOMPLETE for the late judgement,
# never a violation judged on one shared word, never a
# silent pass.
_dg_case("diagram late check, no ordered run -> "
         "INCOMPLETE",
         lambda v, s: not _title_v(v) and any(
             "ordered title-phrase run" in x
             for x in s["incomplete"]),
         _host_shot("PhotoFull",
                    {"title": "FOLLOW PAYMENT",
                     "layout": "chain", "titleAt": 5.0}),
         [("payment", 1.0, 1.4), ("arrived", 1.4, 1.8)])
# The early side keeps the earliest any-content-word rule:
# absent titleAt (painter default 0.1) before the
# incidental 'payment' at 1.0s still fails early, even
# though the phrase run is at 5.0s.
_dg_case("diagram early check keeps earliest word",
         lambda v, s: any("BEFORE" in x and "1.00s" in x
                          for x in _title_v(v)),
         _host_shot("PhotoFull",
                    {"title": "FOLLOW PAYMENT",
                     "layout": "chain"}),
         [("payment", 1.0, 1.4), ("arrived", 1.4, 1.8),
          ("follow", 5.0, 5.4), ("payment", 5.4, 5.9)])
# CR PR #8 review 6432180098: explicit titleAt, no
# headline anchor, no measured title-word onset records
# INCOMPLETE (both host shapes) instead of passing with
# no entry. This is the E21 explicit-titleAt shape; a
# sealed packet re-judged under this rule changes result.
_dg_case("diagram explicit titleAt unmeasured -> "
         "INCOMPLETE (PhotoFull)",
         lambda v, s: any(
             "explicit titleAt with no headline anchor"
             in x for x in s["incomplete"]),
         _host_shot("PhotoFull",
                    {"title": "FOLLOW PAYMENT",
                     "layout": "chain", "titleAt": 0.1}),
         [("unrelated", 0.0, 0.4), ("speech", 0.4, 0.9)])
_dg_case("diagram explicit titleAt unmeasured -> "
         "INCOMPLETE (headline groups, anchor 0)",
         lambda v, s: any(
             "explicit titleAt with no headline anchor"
             in x for x in s["incomplete"]),
         _dg_shot("ADDING UP WHO PAID", 0.0,
                  {"title": "ADDING UP WHO PAID",
                   "titleAt": 0.1}),
         [("unrelated", 0.0, 0.4), ("speech", 0.4, 0.9)])
# CR10: a statement suppressed by diagram.layout is not
# transcript-judged; the same statement without a layout is.
_verbatim = [("drivers", 0.0, 0.3), ("households", 0.3, 0.7),
             ("importers", 0.7, 1.1), ("paid", 1.1, 1.4),
             ("more", 1.4, 1.7)]
_dg_case("suppressed diagram statement skips transcript",
         lambda v, s: not any("reproduces the narration" in x
                              for x in v),
         _dg_shot("DRIVERS HOUSEHOLDS IMPORTERS PAID MORE",
                  0.0,
                  {"title": "WHO PAID", "titleAt": 0.1,
                   "layout": "chain"}),
         _verbatim)
_dg_case("painted headline transcript still fails (control)",
         lambda v, s: any("reproduces the narration" in x
                          for x in v),
         _dg_shot("DRIVERS HOUSEHOLDS IMPORTERS PAID MORE",
                  0.0,
                  {"title": "WHO PAID", "titleAt": 0.1}),
         _verbatim)


def main() -> int:
    bad = 0
    for name, ok, v in CASES:
        print(f"{'ok  ' if ok else 'FAIL'} {name}"
              + ("" if ok else f"  -> {v[:2]}"))
        bad += 0 if ok else 1
    print(f"\n{len(CASES) - bad}/{len(CASES)} expectations hold")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
