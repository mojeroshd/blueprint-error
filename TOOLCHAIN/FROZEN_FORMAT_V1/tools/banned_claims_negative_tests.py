#!/usr/bin/env python3
"""ROOT-FIX BATCH 2, ITEM 2 — banned-claims scan: planted-
defect proofs (standing rule: every successful attack
becomes a standing test).

Episodes have carried prose banned lists for several
episodes (E14's gate1-verification.md section 5, B1-B9:
"over 500 banks failed", "the Dow fell 24%", "$65M
reserve", ...). Nothing scanned for them; a banned string
typed into narration or an on-screen field passed every
gate. The packet now carries banned-claims.json — the
structured form defined in validate_shotlist.check_banned_
claims — bound by hash through the text-lock evidence map,
and the validator scans the sealed narration, the cue
texts and every shot's props strings against it.

Proofs:
  PLANTED ASSERTION: a narration containing "Over 500
    banks failed in 1893." against E14's list -> FAIL (B1).
  PLANTED ON-SCREEN: a shot prop displaying "THE DOW FELL
    24%" -> FAIL (B5).
  E14's REAL NARRATION + REAL SHOTLIST (fixtures copied
    verbatim from the episode/e14 packet) -> PASS,
    including the Break passage that names the 500-banks
    myth to refute it ("will tell you that 500 banks
    failed. The record does not say that.") — the
    refutation marker guards it.
  THE SAME SENTENCE WITHOUT ITS MARKER: "500 banks
    failed." bare -> FAIL (the guard is the marker, not
    the topic).
  MISSAPEN FILE: a patterns entry with no match phrase
    -> the loader refuses (fail closed).

Usage: python3 tools/banned_claims_negative_tests.py
Exit 0 when every expectation holds.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import validate_shotlist as vs  # noqa: E402

FAILURES = []


def expect(name, cond, detail=""):
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          f"{' — ' + detail if detail else ''}")
    if not cond:
        FAILURES.append(name)


class V:
    def __init__(self):
        self.items = []
        self.incomplete = []

    def add(self, msg, **_kw):
        self.items.append(msg)

    def add_incomplete(self, msg, **_kw):
        self.incomplete.append(msg)


FIX = HERE / "banned_claims_fixtures"
patterns, _refs = vs.load_banned_claims(
    FIX / "e14-banned-claims.json")
expect("E14 banned list loads", len(patterns) >= 10,
       f"{len(patterns)} patterns")

# Planted assertion in narration.
v = V()
vs.check_banned_claims(
    v, [("narration",
         "The panic deepened. Over 500 banks failed in "
         "1893, and the country reeled.")], patterns)
expect("planted 'Over 500 banks failed' narration FAILs",
       len(v.items) >= 1
       and all("B1" in i for i in v.items),
       "; ".join(v.items))

# Planted assertion on screen.
v = V()
vs.check_banned_claims(
    v, [("E14_XX", "THE DOW FELL 24% THAT DAY")], patterns)
expect("planted on-screen 'THE DOW FELL 24%' FAILs",
       len(v.items) == 1 and "B5" in v.items[0],
       "; ".join(v.items))

# The refutation sentence with its marker stripped.
v = V()
vs.check_banned_claims(
    v, [("narration", "500 banks failed.")], patterns)
expect("bare '500 banks failed.' (no refutation marker) "
       "FAILs", len(v.items) == 1 and "B1" in v.items[0],
       "; ".join(v.items))

# E14's real narration + real shotlist: clean.
narration = (FIX / "e14-narration.md").read_text()
shotlist = json.loads((FIX / "e14-shotlist.json").read_text())
sources = [("narration", narration)]
for s in shotlist["shots"]:
    strings = []
    vs._prop_strings(s.get("props") or {}, strings)
    for t in strings:
        sources.append((s.get("shot_id") or "shot", t))
v = V()
vs.check_banned_claims(v, sources, patterns)
expect("E14's real narration + shotlist PASS the scan "
       "(the refutation passage is guarded by its marker)",
       not v.items, "; ".join(v.items[:3]))

# ============================================================
# ROUND 3 (fix 5 + amendment + P2/P10). Marker ORDER,
# spelled/abbreviated number forms, decimal-aware
# splitting, and the post-era refutation-record rule.
# ============================================================

# Marker AFTER the phrase excuses nothing (report 2's
# forged refutation, verbatim).
v = V()
vs.check_banned_claims(
    v, [("narration",
         "The truth is that 500 banks failed, despite "
         "what others will tell you.")], patterns)
expect("marker after the phrase FAILs (marker order)",
       len(v.items) == 1 and "B1" in v.items[0],
       "; ".join(v.items))

# The third report's ignorance variant: a marker is
# present, after the phrase, and refutes nothing.
v = V()
vs.check_banned_claims(
    v, [("narration",
         "500 banks failed; the record does not say "
         "whether that is accurate.")], patterns)
expect("'does not say whether that is accurate' FAILs "
       "(a marker is not a refutation)",
       len(v.items) == 1 and "B1" in v.items[0],
       "; ".join(v.items))

# Spelled-out numbers are normalised: the near-variant
# assertion reaches the B1 'collapsed' pattern, and the
# spelled form of the original reaches 'over 500...'.
v = V()
vs.check_banned_claims(
    v, [("narration",
         "More than five hundred banks collapsed in "
         "1893.")], patterns)
expect("'five hundred banks collapsed' FAILs "
       "(spelled numbers + near-variant pattern)",
       len(v.items) == 1 and "B1" in v.items[0],
       "; ".join(v.items))
v = V()
vs.check_banned_claims(
    v, [("narration",
         "Over five hundred banks failed that year.")],
    patterns)
expect("'Over five hundred banks failed' FAILs "
       "(spelled numbers)",
       len(v.items) >= 1 and any("B1" in i
                                 for i in v.items),
       "; ".join(v.items))

# Abbreviations expand (P2): '$65M' hits where only
# '$65 million' hit before.
v = V()
vs.check_banned_claims(
    v, [("narration",
         "The reserve stood at $65M in February 1895.")],
    patterns)
expect("'$65M' FAILs B3 (abbreviation expansion)",
       len(v.items) == 1 and "B3" in v.items[0],
       "; ".join(v.items))
v = V()
vs.check_banned_claims(
    v, [("E15_XX", "THE $65m RESERVE")], patterns)
expect("on-screen '$65m RESERVE' FAILs B3",
       len(v.items) == 1 and "B3" in v.items[0],
       "; ".join(v.items))

# Decimal-aware splitting (P10): B4's '$4.34' survives
# sentence splitting and the pattern can fire at all.
v = V()
vs.check_banned_claims(
    v, [("narration",
         "The syndicate kept a profit of $4.34 million "
         "on the deal.")], patterns)
expect("'profit of $4.34' FAILs B4 (decimal-aware "
       "sentence split)",
       len(v.items) == 1 and "B4" in v.items[0],
       "; ".join(v.items))

# POST-FLOOR (episode >= 2 since 2026-12-25; was 15): markers never excuse; only
# a per-occurrence refutation record does.
import tempfile  # noqa: E402

with tempfile.TemporaryDirectory() as td:
    doc = {"patterns": [
               {"id": "B1", "match": "500 banks failed",
                "negated_by": ["will tell you"]}],
           "refutations": [
               {"id": "B1",
                "sentence": "Most tellings of this story "
                            "will tell you that 500 banks "
                            "failed.",
                "refuting_sentence": "The record does "
                                     "not say that."}]}
    p = Path(td) / "banned.json"
    p.write_text(json.dumps(doc))
    pats15, refs15 = vs.load_banned_claims(p)
    text = ("Most tellings of this story will tell you "
            "that 500 banks failed. The record does not "
            "say that.")
    v = V()
    vs.check_banned_claims(v, [("narration", text)],
                           pats15, episode_num=1)
    expect("sealed E1: the marker-before refutation still "
           "passes at episode 1",
           not v.items, "; ".join(v.items))
    v = V()
    vs.check_banned_claims(v, [("narration", text)],
                           pats15, refutations=refs15,
                           episode_num=15,
                           narration_text=text)
    expect("post-era: the passage passes ONLY on its "
           "exact refutation record",
           not v.items, "; ".join(v.items))
    v = V()
    vs.check_banned_claims(
        v, [("narration",
             "Most tellings of this story will tell you "
             "that 500 banks failed.")],
        pats15, refutations=refs15, episode_num=15,
        narration_text="Most tellings of this story will "
                       "tell you that 500 banks failed.")
    expect("post-era: a record whose refuting sentence "
           "is absent from the narration excuses nothing",
           len(v.items) == 1 and "B1" in v.items[0],
           "; ".join(v.items))
    v = V()
    vs.check_banned_claims(
        v, [("narration", text)], pats15,
        refutations=[], episode_num=15,
        narration_text=text)
    expect("post-era: marker-before alone (no record) "
           "FAILs — the heuristic era is over",
           len(v.items) == 1 and "B1" in v.items[0],
           "; ".join(v.items))

# ============================================================
# E15 GATE 4 (2026-12-05) — SPLIT REFUTATIONS. E15's
# narration quotes B1/B2 to refute them, but the refuting
# sentence is the NEXT cue (quote in cue 035, refutation
# in 036; quote in 099, refutation in 100). The excuse
# was evaluated per scan source, so the cue carrying the
# quote and the shot carrying the quote as a lone prop
# string flagged even though the narration scan passed.
# The record now binds the occurrence in the narration
# (quote sentence + refutation as its very next
# sentence), and every fragment of that narration
# inherits the excuse for that exact occurrence.
# ============================================================
with tempfile.TemporaryDirectory() as td:
    doc = {"patterns": [
               {"id": "B1",
                "match": "4000 banks failed in the bank "
                         "holiday",
                "negated_by": ["you will hear it said"]},
               {"id": "B1", "match": "4000 banks failed",
                "negated_by": ["you will hear it said"]},
               {"id": "B2", "match": "435 to nothing",
                "negated_by": ["you will sometimes read"]},
               {"id": "B2", "match": "96 to nothing",
                "negated_by": ["you will sometimes read"]}],
           "refutations": [
               {"id": "B2",
                "sentence": "You will sometimes read that "
                            "the House passed it 435 to "
                            "nothing, and the Senate 96 to "
                            "nothing",
                "refuting_sentence": "Neither count exists"},
               {"id": "B1",
                "sentence": "You will hear it said that "
                            "four thousand banks failed in "
                            "the bank holiday",
                "refuting_sentence": "That one sentence "
                                     "merges two "
                                     "different counts"}]}
    p = Path(td) / "banned15.json"
    p.write_text(json.dumps(doc))
    pats_e15, refs_e15 = vs.load_banned_claims(p)
    quote_b2 = ("You will sometimes read that the House "
                "passed it 435 to nothing, and the Senate "
                "96 to nothing.")
    quote_b1 = ("You will hear it said that four "
                "thousand banks failed in the bank "
                "holiday.")
    narration_e15 = (
        "The House took no roll call at all. " + quote_b2
        + " Neither count exists. The tellers counted "
        "nothing that day. " + quote_b1
        + " That one sentence merges two different "
        "counts. The record stands.")
    frag_sources = [
        ("narration", narration_e15),
        ("cue E15_035", quote_b2),
        ("cue E15_036", "Neither count exists."),
        ("cue E15_099", quote_b1),
        ("E15_77", quote_b1),
        ("E15_28 (displayed, joined)",
         quote_b2 + " Neither count exists. The House "
         "took no roll call at all."),
        ("E15_28 (displayed, joined, swapped)",
         "count neither nothing to 96 senate the and "
         "nothing to 435 it passed house the that read "
         "sometimes will you " + quote_b2
         + " Neither count exists.")]
    # Round 8 (re-attack 3, I4): the position map of the
    # fiction — the B2 quote stands in cue 035 (its
    # refutation in 036), the B1 quote in cue 099 (its
    # refutation in 100); E15_77 is bound to cue 099 and
    # E15_28 to cues 035+036. Coverage binds these
    # positions; the calls below pass the map the real
    # CLI builds from the packet's cues and shotlist.
    pos_cues = [("E15_035", quote_b2),
                ("E15_036", "Neither count exists."),
                ("E15_099", quote_b1),
                ("E15_100", "That one sentence merges two "
                            "different counts.")]
    pos_shots = {"E15_77": ["E15_099"],
                 "E15_28": ["E15_035", "E15_036"]}
    v = V()
    vs.check_banned_claims(v, frag_sources, pats_e15,
                           refutations=refs_e15,
                           episode_num=15,
                           narration_text=narration_e15,
                           cue_texts=pos_cues,
                           shot_cues=pos_shots)
    expect("split refutation: the quote cue, the quote "
           "prop string and the narration all pass on "
           "the record (the refutation is in the NEXT "
           "cue)", not v.items, "; ".join(v.items))

    # An occurrence with NO record still fails in every
    # fragment: a different sentence carrying the B2
    # phrase is a different occurrence.
    v = V()
    vs.check_banned_claims(
        v, frag_sources + [("cue E15_XXX",
                            "The teller shouted 435 to "
                            "nothing from the gallery.")],
        pats_e15, refutations=refs_e15, episode_num=15,
        narration_text=narration_e15,
        cue_texts=pos_cues, shot_cues=pos_shots)
    expect("split refutation: an unrecorded occurrence "
           "of the same phrase still FAILs per-source",
           len(v.items) == 1 and "B2" in v.items[0]
           and "E15_XXX" in v.items[0],
           "; ".join(v.items))

    # The B2 record struck from the file: the B2 quote
    # now fails in the narration AND in its cue, while
    # the covered B1 quote still passes everywhere.
    v = V()
    vs.check_banned_claims(
        v, frag_sources, pats_e15,
        refutations=[r for r in refs_e15
                     if r["id"] != "B2"],
        episode_num=15, narration_text=narration_e15,
        cue_texts=pos_cues, shot_cues=pos_shots)
    expect("split refutation: without its record the "
           "quote FAILs in the narration and the cue; "
           "the covered quote still passes",
           len(v.items) == 4
           and all("B2" in i for i in v.items)
           and any("narration" in i for i in v.items)
           and any("E15_035" in i for i in v.items)
           and any("joined)" in i for i in v.items)
           and any("joined, swapped" in i for i in v.items),
           "; ".join(v.items))

    # The refutation recorded but NOT following the
    # quote in the narration (separated by another
    # sentence): the record covers nothing — the quote
    # fails in the narration and in the cue fragment.
    narration_gap = (
        "The House took no roll call at all. " + quote_b2
        + " The chamber was loud that day. Neither count "
        "exists. " + quote_b1
        + " That one sentence merges two different "
        "counts. The record stands.")
    v = V()
    vs.check_banned_claims(
        v, [("narration", narration_gap),
            ("cue E15_035", quote_b2),
            ("cue E15_099", quote_b1)],
        pats_e15, refutations=refs_e15, episode_num=15,
        narration_text=narration_gap,
        cue_texts=pos_cues, shot_cues=pos_shots)
    expect("split refutation: a refutation that does "
           "not immediately follow its quote in the "
           "narration excuses nothing, in any source",
           len(v.items) == 2
           and all("B2" in i for i in v.items),
           "; ".join(v.items))

    # The record quotes a sentence the narration never
    # carries: a fragment carrying that exact sentence
    # still fails.
    v = V()
    vs.check_banned_claims(
        v, [("narration", narration_e15),
            ("cue E15_YYY",
             "Most tellings will tell you that 435 to "
             "nothing was the count.")],
        pats_e15,
        refutations=refs_e15 + [
            {"id": "B2",
             "sentence": "Most tellings will tell you "
                         "that 435 to nothing was the "
                         "count",
             "refuting_sentence": "Neither count exists"}],
        episode_num=15, narration_text=narration_e15)
    expect("split refutation: a record for an occurrence "
           "the narration does not carry excuses nothing",
           len(v.items) == 1 and "B2" in v.items[0]
           and "E15_YYY" in v.items[0],
           "; ".join(v.items))

# ============================================================
# ROUND 8 (re-attack 3) — POSITION-BOUND COVERAGE. The
# ed38748 form recognised a covered occurrence by its
# tokens alone: I4b (the recorded quote repeated word
# for word later, no refutation) and I4c (the quote
# alone on a far card) inherited the excuse, and N2 (the
# quote with an affirming clause glued on) rode the
# fragment allowance. Coverage now binds the
# occurrence's position — narration sentence index, cue
# identity, the shots bound to that cue — and a fragment
# may carry only the pair's own words around the quote.
# ============================================================
with tempfile.TemporaryDirectory() as td:
    doc = {"patterns": [
               {"id": "B1",
                "match": "4000 banks failed in the bank "
                         "holiday",
                "negated_by": ["you will hear it said"]},
               {"id": "B1", "match": "4000 banks failed",
                "negated_by": ["you will hear it said"]},
               {"id": "B2", "match": "435 to nothing",
                "negated_by": ["you will sometimes read"]},
               {"id": "B2", "match": "96 to nothing",
                "negated_by": ["you will sometimes read"]}],
           "refutations": [
               {"id": "B2",
                "sentence": "You will sometimes read that "
                            "the House passed it 435 to "
                            "nothing, and the Senate 96 to "
                            "nothing",
                "refuting_sentence": "Neither count exists"},
               {"id": "B1",
                "sentence": "You will hear it said that "
                            "four thousand banks failed in "
                            "the bank holiday",
                "refuting_sentence": "That one sentence "
                                     "merges two "
                                     "different counts"}]}
    p = Path(td) / "banned15-r8.json"
    p.write_text(json.dumps(doc))
    pats_r8, refs_r8 = vs.load_banned_claims(p)
    qb2 = ("You will sometimes read that the House "
           "passed it 435 to nothing, and the Senate "
           "96 to nothing.")
    qb1 = ("You will hear it said that four thousand "
           "banks failed in the bank holiday.")
    narr_r8 = ("The House took no roll call at all. " + qb2
               + " Neither count exists. The tellers "
               "counted nothing that day. " + qb1
               + " That one sentence merges two different "
               "counts. The record stands.")
    cues_r8 = [("E15_035", qb2),
               ("E15_036", "Neither count exists."),
               ("E15_099", qb1),
               ("E15_100", "That one sentence merges two "
                           "different counts.")]
    shots_r8 = {"E15_77": ["E15_099"],
                "E15_28": ["E15_035", "E15_036"],
                "E15_82": ["E15_106"]}
    base_r8 = [("narration", narr_r8),
               ("cue E15_035", qb2),
               ("cue E15_099", qb1),
               ("E15_77", qb1)]

    def r8(sources, **kw):
        v = V()
        vs.check_banned_claims(
            v, sources, pats_r8, refutations=refs_r8,
            episode_num=15, narration_text=narr_r8,
            cue_texts=cues_r8, shot_cues=shots_r8, **kw)
        return v

    v = r8(base_r8)
    expect("round 8: the recorded occurrences pass at "
           "their own positions", not v.items,
           "; ".join(v.items))

    # I4b: the word-for-word twin, at three positions.
    v = r8([("narration", narr_r8 + " The chamber "
                          "emptied. " + qb2)])
    expect("round 8 I4b: the twin quote in the narration "
           "itself FAILs (its sentence index is not the "
           "covered one)", len(v.items) == 1
           and "B2" in v.items[0], "; ".join(v.items))
    v = r8(base_r8 + [("cue E15_101", qb2)])
    expect("round 8 I4b: the twin quote in a later cue "
           "FAILs", len(v.items) == 1
           and "E15_101" in v.items[0],
           "; ".join(v.items))
    v = r8(base_r8 + [("E15_77", qb2)])
    expect("round 8 I4b: the twin quote on another shot "
           "FAILs (the shot is bound to a different cue)",
           len(v.items) == 1 and "E15_77" in v.items[0],
           "; ".join(v.items))

    # I4c: the quote alone on a far shot.
    v = r8(base_r8 + [("E15_82", qb1)])
    expect("round 8 I4c: the recorded quote alone on a "
           "far card FAILs", len(v.items) == 1
           and "E15_82" in v.items[0],
           "; ".join(v.items))

    # N2: the quote with an affirming clause, on the
    # covered shot and in the narration.
    v = r8(base_r8 + [("E15_28", qb2.rstrip(".")
                       + ", and both counts are right.")])
    expect("round 8 N2: the quote plus an affirming "
           "clause on its own shot FAILs (the fragment "
           "carries words that are neither the quote's "
           "nor the refutation's)", len(v.items) == 1
           and "E15_28" in v.items[0],
           "; ".join(v.items))
    v = r8([("narration", narr_r8.replace(
        qb2, qb2.rstrip(".") + ", and both counts are "
        "right."))])
    expect("round 8 N2: the superset sentence in the "
           "narration FAILs (it is not the recorded "
           "sentence)", len(v.items) == 1
           and "B2" in v.items[0], "; ".join(v.items))

    # No position map: fragments excuse nothing.
    v = V()
    vs.check_banned_claims(v, base_r8, pats_r8,
                           refutations=refs_r8,
                           episode_num=15,
                           narration_text=narr_r8)
    expect("round 8: without a position map the "
           "narration still passes on its index and "
           "every fragment FAILs (fail closed)",
           len(v.items) == 3
           and not any("narration" in i for i in v.items),
           "; ".join(v.items))

    # N5/N8: a figure right after punctuation — the
    # tokeniser used to glue it to the punctuated word.
    for name, text in (
            ("N8b spoken", "In the House, 435 to "
                           "nothing."),
            ("N8a card", "THE HOUSE, 435 TO NOTHING"),
            ("N5 swap", "TO NOTHING · THE HOUSE VOTE, "
                        "435")):
        v = r8([("narration", text)])
        expect(f"round 8 {name}: a figure after ', ' "
               "FAILs B2", len(v.items) == 1
               and "B2" in v.items[0], "; ".join(v.items))
    v = r8([("narration", "The count: 4,000 banks "
                          "failed in the bank holiday.")])
    expect("round 8 N8c: a figure after ': ' FAILs B1 "
           "on its figure wordings", len(v.items) == 1
           and "B1" in v.items[0], "; ".join(v.items))

    # N4: the covered quote split across the card's own
    # lines passes; the same split of an unrecorded
    # quote fails.
    v = r8(base_r8 + [("E15_77", "four thousand banks "
                                 "failed")])
    expect("round 8 N4: a contiguous piece of the "
           "covered quote on its own shot passes",
           not v.items, "; ".join(v.items))
    v = r8(base_r8 + [("E15_77", "The teller shouted "
                                 "435 to nothing")])
    expect("round 8 N4 control: a piece of an "
           "UNRECORDED quote on the same shot FAILs",
           len(v.items) == 1 and "B2" in v.items[0],
           "; ".join(v.items))

    # N6: the covered quote in curly quotes passes.
    v = r8(base_r8 + [("E15_28",
                       "“You will sometimes read that "
                       "the House passed it 435 to "
                       "nothing, and the Senate 96 to "
                       "nothing.”")])
    expect("round 8 N6: the covered quote typeset in "
           "curly quotes passes (the fold normalises "
           "them)", not v.items, "; ".join(v.items))

# Misshapen file: fail closed.
bad = Path(FIX / "bad-banned.json")
bad.write_text(json.dumps({"patterns": [{"id": "BX"}]}))
try:
    vs.load_banned_claims(bad)
    expect("misshapen banned file is refused", False,
           "loader returned")
except ValueError:
    expect("misshapen banned file is refused", True)
bad.unlink()

# ============================================================
# VERIFICATION ROUND 2 (2026-12-05), ITEM 8 — three
# normalisation escapes: (i) a newline ended the
# sentence, so a claim split across a line break
# escaped; (ii) the full-number form '$65,000,000' was
# not matched by the '$65 million' patterns; (iii) the
# joined source followed JSON key order only, so a
# label-first card and a value-first NumberCard escaped
# patterns written in the other order.
# ============================================================

# (i) newline split: the claim spans a line break.
v = V()
vs.check_banned_claims(
    v, [("narration",
         "The reserve stood at $65\nmillion in "
         "February 1895.")], patterns)
expect("item 8i: a banned claim split across a line "
       "break FAILs B3 (newline is not a sentence "
       "boundary)", len(v.items) == 1
       and "B3" in v.items[0], "; ".join(v.items))

# (ii) the full-number form of a scaled pattern.
v = V()
vs.check_banned_claims(
    v, [("narration",
         "The reserve stood at $65,000,000 in "
         "February 1895.")], patterns)
expect("item 8ii: '$65,000,000' FAILs B3 (number "
       "forms canonicalise to one token)",
       len(v.items) == 1 and "B3" in v.items[0],
       "; ".join(v.items))
v = V()
vs.check_banned_claims(
    v, [("narration",
         "The reserve stood at $6,500,000 in "
         "February 1895.")], patterns)
expect("item 8ii control: '$6,500,000' does not hit "
       "the $65 million patterns (the token's closing "
       "'>' anchors the value)",
       not v.items, "; ".join(v.items))

# (iii) field order: build the sources exactly as the
# validator's main run builds them (each field, the
# key-order join, the swapped join).
def shot_sources(shot):
    strings = []
    vs._prop_strings(shot.get("props") or {}, strings)
    out = [(shot.get("shot_id") or "shot", t)
           for t in strings]
    if strings:
        out.append((f"{shot['shot_id']} (displayed, "
                    f"joined)", " ".join(strings)))
        out.append((f"{shot['shot_id']} (displayed, "
                    f"joined, swapped)",
                    " ".join(reversed(strings))))
    return out


v = V()
vs.check_banned_claims(v, shot_sources(
    {"shot_id": "E15_XX",
     "props": {"label": "RESERVE",
               "value": {"text": "$65,000,000"}}}),
    patterns)
# Since the word-order swap (library remainder,
# 2026-12-05) the scan itself is order-blind, so BOTH
# joins report the claim — before the swap only the
# swapped join formed the phrase and reported once.
expect("item 8iii: a label-first card FAILs B3 on "
       "both joins ('$65 million reserve')",
       len(v.items) == 2
       and all("B3" in i for i in v.items)
       and any("joined)" in i for i in v.items)
       and any("joined, swapped" in i for i in v.items),
       "; ".join(v.items))

v = V()
vs.check_banned_claims(v, shot_sources(
    {"shot_id": "E15_XX",
     "props": {"value": {"text": "24%"},
               "label": {"text": "DOW FELL"}}}),
    patterns)
expect("item 8iii: a value-first NumberCard FAILs B5 "
       "on both joins ('Dow fell 24%')",
       len(v.items) == 2
       and all("B5" in i for i in v.items)
       and any("joined)" in i for i in v.items)
       and any("joined, swapped" in i for i in v.items),
       "; ".join(v.items))

# ============================================================
# LIBRARY REMAINDER (2026-12-05) — WORD-ORDER SWAP. The
# executed verification on lib-2.19 proved the scan's
# remaining order hole against ONE pattern: matching was
# a written-order substring, so 'the reserve was
# $65,000,000' escaped the '$65 million reserve' pattern
# while '$65,000,000 reserve' hit (E14's packet list
# masks it there by carrying both orders by hand). The
# scan now matches a figure-bearing form with the figure
# and the rest of the phrase on either side of each
# other. These tests carry a list with ONLY the
# figure-first pattern, so the mechanism itself — not a
# hand-enumerated sibling pattern — is what is proven.
# ============================================================
with tempfile.TemporaryDirectory() as td:
    p = Path(td) / "banned.json"
    p.write_text(json.dumps({"patterns": [
        {"id": "B3", "match": "$65 million reserve",
         "negated_by": ["will tell you"]},
        {"id": "B5", "match": "dow fell 24%"}]}))
    swap_patterns, _swap_refs = vs.load_banned_claims(p)

    v = V()
    vs.check_banned_claims(
        v, [("narration",
             "The reserve was $65,000,000 in "
             "February 1895.")], swap_patterns)
    expect("swap: 'the reserve was $65,000,000' FAILs "
           "B3 (figure after its noun phrase)",
           len(v.items) == 1 and "B3" in v.items[0],
           "; ".join(v.items))

    v = V()
    vs.check_banned_claims(
        v, [("narration",
             "The $65,000,000 was the reserve of the "
             "Treasury.")], swap_patterns)
    expect("swap: figure first, noun later in the "
           "sentence FAILs B3",
           len(v.items) == 1 and "B3" in v.items[0],
           "; ".join(v.items))

    v = V()
    vs.check_banned_claims(
        v, [("narration",
             "The reserve was $41,340,181 in "
             "February 1895.")], swap_patterns)
    expect("swap control: the true reserve figure "
           "does not hit B3",
           not v.items, "; ".join(v.items))

    v = V()
    vs.check_banned_claims(
        v, [("narration",
             "The vault held $65,000,000 in gold "
             "coin.")], swap_patterns)
    expect("swap control: the figure without its "
           "bound noun does not hit B3",
           not v.items, "; ".join(v.items))

    v = V()
    vs.check_banned_claims(
        v, [("narration",
             "The reserve was debated all winter.")],
        swap_patterns)
    expect("swap control: the noun without the figure "
           "does not hit B3",
           not v.items, "; ".join(v.items))

    v = V()
    vs.check_banned_claims(
        v, [("narration",
             "Most tellings will tell you the reserve "
             "was $65,000,000.")], swap_patterns)
    expect("swap: a refutation marker before a "
           "reversed occurrence still excuses it",
           not v.items, "; ".join(v.items))

    v = V()
    vs.check_banned_claims(
        v, [("narration",
             "The reserve was $65,000,000, whatever "
             "they will tell you.")], swap_patterns)
    expect("swap: a marker after a reversed "
           "occurrence excuses nothing",
           len(v.items) == 1 and "B3" in v.items[0],
           "; ".join(v.items))

    v = V()
    vs.check_banned_claims(
        v, [("narration",
             "The Dow fell 24.5 percent that day.")],
        swap_patterns)
    expect("swap control: 'the Dow fell 24.5 percent' "
           "still does not hit B5 (the figure token "
           "itself differs)",
           not v.items, "; ".join(v.items))

print()
if FAILURES:
    print(f"{len(FAILURES)} expectation(s) FAILED")
    sys.exit(1)
print("all banned-claims expectations hold")
