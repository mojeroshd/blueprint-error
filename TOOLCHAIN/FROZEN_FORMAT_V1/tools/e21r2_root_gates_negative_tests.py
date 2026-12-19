#!/usr/bin/env python3
"""Standing tests — E21 correction round 2, slice A
(numbers/text/diagram root gates, 2026-12-15).

Every deliberate violation must BLOCK; the clean control
must pass. Covered: counter anchors/reveals bound to
claim + spoken number onset (fake origins 0/0.01/1M,
early/late reveal, fixed-early label, unspoken compare),
statement cap even for headlines + narration-overlap share
cap, headline judgement in word_sync_audit (exemption
deleted), diagram step_anchors (None/mismatch/duplicate/
borrowed/lying onset/offset), TimelineChart2/UnitGrid2
element sync fail-closed, final_gates NOT_RUN/INCOMPLETE
blocking on the render path, counter_film_check on
RENDERED frames (0-jump and held-jump fail, smooth count
and clean reveal pass), and the E21 spec builder's NC2
onset/label/sync contract.

Run: python3 -B TOOLCHAIN/FROZEN_FORMAT_V1/tools/\
e21r2_root_gates_negative_tests.py
"""
import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import validate_shotlist as vs  # noqa: E402
import word_sync_audit as wsa  # noqa: E402
import final_gates as fg  # noqa: E402

FAILURES = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name
          + ("" if cond else f" :: {detail}"))
    if not cond:
        FAILURES.append(name)


def tok(token, onset, words=None):
    return {"token": token, "onset": onset,
            "end": onset + 0.3,
            "words": words or [token]}


# Alignment: shot window 0..10s. Spoken: "drivers paid
# six million barrels quadrupled september confidential".
ALIGNMENT = {"tokens": [
    tok("drivers", 0.5), tok("paid", 1.0),
    tok("num<6000000>", 2.0, ["six", "million"]),
    tok("barrels", 2.8), tok("quadrupled", 4.0),
    tok("september", 5.0), tok("confidential", 6.0),
    tok("households", 7.0)]}
CUES = {"C1": {"id": "C1", "span_start": 0.0,
               "span_end": 10.0,
               "text": "drivers paid six million barrels "
                       "quadrupled september confidential "
                       "households"}}
DESIGNATED = {"C05": {6000000.0}, "C03": {2.90, 11.65}}


def shot(props, tpl="NumberCard2", sid="E21_01"):
    return {"shot_id": sid, "template": tpl, "start": 0.0,
            "end": 10.0, "duration_s": 10.0,
            "narration": {"cue_id": "C1"}, "props": props}


def findings(shots):
    v = vs.Violations()
    vs.check_owner_viewing(v, shots, 21, alignment=ALIGNMENT,
                          cues=CUES, designated=DESIGNATED)
    return [f["text"] for f in v.findings]


def clean_props():
    return {
        "statement": {"text": "DRIVERS PAID",
                      "headline": True,
                      "groups": [{"text": "DRIVERS PAID",
                                  "at": 0.5}]},
        "value": {"text": "6M", "claim": "C05",
                  "reveal": [2.0, 2.7],
                  "sync": {"cue": "C1", "word": "six"}},
        "label": {"text": "BARRELS A DAY",
                  "reveal": [2.8, 3.5]},
        "diagram": {
            "layout": "chain",
            "nodes": [{"text": "DRIVERS"},
                      {"text": "SEPTEMBER"}],
            "steps": [0.5, 5.0],
            "step_anchors": [
                {"cue": "C1", "word": "drivers",
                 "onset_s": 0.5},
                {"cue": "C1", "word": "september",
                 "onset_s": 5.0}]}}


check("clean control passes", findings([shot(clean_props())]) == [],
      str(findings([shot(clean_props())])))


def mutated(fn):
    p = clean_props()
    fn(p)
    return findings([shot(p)])


check("fake origin 0.01 blocks", bool(mutated(lambda p: p.update(
    value={"text": "6M", "claim": "C05", "anchors": [
        {"at": 0.5, "value": 0.01,
         "sync": {"cue": "C1", "word": "drivers"}},
        {"at": 2.0, "value": 6,
         "sync": {"cue": "C1", "word": "six"}}]}))))
check("fake origin 1M blocks", bool(mutated(lambda p: p.update(
    value={"text": "6M", "claim": "C05", "anchors": [
        {"at": 0.5, "value": 1,
         "sync": {"cue": "C1", "word": "drivers"}},
        {"at": 2.0, "value": 6,
         "sync": {"cue": "C1", "word": "six"}}]}))))
check("zero anchor blocks (no string-match rule)",
      bool(mutated(lambda p: p.update(
          value={"text": "6M", "claim": "C05", "anchors": [
              {"at": 0.5, "value": 0,
               "sync": {"cue": "C1", "word": "drivers"}},
              {"at": 2.0, "value": 6,
               "sync": {"cue": "C1", "word": "six"}}]}))))
check("late reveal (word-end) blocks",
      bool(mutated(lambda p: p["value"].update(
          reveal=[3.0, 3.7]))))
check("early reveal blocks",
      bool(mutated(lambda p: p["value"].update(
          reveal=[1.0, 1.7]))))
check("fixed 0.35 label blocks",
      bool(mutated(lambda p: p["label"].update(
          reveal=[0.35, 1.05]))))
# Tenth audit: label riding the number onset (2.0, 'six')
# while its own word 'barrels' is spoken at 2.8 blocks.
check("label off its own spoken word blocks",
      any("own spoken word" in f for f in mutated(
          lambda p: p["label"].update(reveal=[2.0, 2.7]))),
      str(mutated(lambda p: p["label"].update(
          reveal=[2.0, 2.7]))))
check("label with no spoken content word blocks",
      any("no content word spoken" in f for f in mutated(
          lambda p: p["label"].update(
              text="TREASURY HOLDINGS"))))
# Tenth audit: diagram node on a chosen anchor ('paid')
# whose own text word is spoken elsewhere blocks.
def _off_node(p):
    p["diagram"]["nodes"][0] = {"text": "HOUSEHOLDS"}
    p["diagram"]["steps"][0] = 1.0
    p["diagram"]["step_anchors"][0] = {
        "cue": "C1", "word": "paid", "onset_s": 1.0}
check("diagram node off its own word blocks",
      any("off its own spoken word" in f
          for f in mutated(_off_node)),
      str(mutated(_off_node)))
def _unspoken_node(p):
    p["diagram"]["nodes"][0] = {"text": "EXPORTERS",
                                "sub": "SELL THE OIL"}
check("diagram node never named blocks",
      any("never names" in f for f in mutated(
          _unspoken_node)), str(mutated(_unspoken_node)))
# Quote zone validated against face box: lower plate band
# intersecting a low face blocks; high face passes.
def _quote_shot(box):
    return {"shot_id": "E21_11", "template": "QuoteCard",
            "start": 0.0, "end": 10.0, "duration_s": 10.0,
            "narration": {"cue_id": "C1"},
            "asset": {"file": "nixon.jpg"},
            "asset_id": "nixon",
            "props": {"quote": {"text": "suspend it",
                                "zone": "lower"},
                      "faces": {"boxes": [box]}}}
check("quote lower over low face blocks",
      any("lower plate band" in f for f in findings(
          [_quote_shot({"x0": 0.3, "y0": 0.55,
                        "x1": 0.6, "y1": 0.85})])),
      str(findings([_quote_shot(
          {"x0": 0.3, "y0": 0.55, "x1": 0.6, "y1": 0.85})])))
check("quote lower under high face passes",
      findings([_quote_shot({"x0": 0.3, "y0": 0.05,
                             "x1": 0.6, "y1": 0.40})]) == [],
      str(findings([_quote_shot(
          {"x0": 0.3, "y0": 0.05, "x1": 0.6, "y1": 0.40})])))
check("quote lower with no face evidence blocks",
      any("cannot be validated" in f for f in findings(
          [{**_quote_shot({"x0": 0.3, "y0": 0.05,
                           "x1": 0.6, "y1": 0.40}),
            "props": {"quote": {"text": "suspend it",
                                "zone": "lower"}}}])) )
check("unspoken compare without sync blocks",
      bool(mutated(lambda p: p.update(compare={"items": [
          {"label": "BEFORE", "value": 2.90,
           "text": "$2.90", "at": 0.5, "claim": "C03"},
          {"label": "JAN", "value": 11.65,
           "text": "$11.65", "at": 4.0, "claim": "C03",
           "sync": {"cue": "C1", "word": "quadrupled"}}]}))))
# E21 hook defect: claim-sourced compare figures revealed
# on a mention word in a shot that never speaks them.
# The claim-sourced-not-spoken exemption is deleted.
_compare_props = {**clean_props(), "compare": {"items": [
    {"label": "BEFORE", "value": 2.90,
     "text": "$2.90", "at": 4.0, "claim": "C03",
     "sync": {"cue": "C1", "word": "quadrupled"}},
    {"label": "JAN", "value": 11.65,
     "text": "$11.65", "at": 4.0, "claim": "C03",
     "sync": {"cue": "C1", "word": "quadrupled"}}],
    "delta": {"text": "ABOUT 4x", "at": 4.0,
              "sync": {"cue": "C1",
                       "word": "quadrupled"}}}}
check("claim-bound compare not spoken in shot blocks",
      any("not spoken in this shot" in f
          for f in findings([shot(_compare_props)])),
      str(findings([shot(_compare_props)])))


def findings_al(shots, alignment):
    v = vs.Violations()
    vs.check_owner_viewing(v, shots, 21, alignment=alignment,
                          cues=CUES, designated=DESIGNATED)
    return [f["text"] for f in v.findings]


_spoken_al = {"tokens": ALIGNMENT["tokens"] + [
    tok("num<2.9>", 4.0, ["two", "dollars", "ninety"]),
    tok("num<11.65>", 4.0,
        ["eleven", "dollars", "sixty-five"])]}
check("compare spoken in shot at spoken onset passes",
      findings_al([shot(_compare_props)],
                  _spoken_al) == [],
      str(findings_al([shot(_compare_props)],
                      _spoken_al)))
_late_al = {"tokens": ALIGNMENT["tokens"] + [
    tok("num<2.9>", 7.0, ["two", "dollars", "ninety"]),
    tok("num<11.65>", 7.5,
        ["eleven", "dollars", "sixty-five"])]}
check("compare early on mention word blocks even when "
      "spoken later in shot",
      any("reveals at 4.00s" in f
          for f in findings_al([shot(_compare_props)],
                               _late_al)),
      str(findings_al([shot(_compare_props)], _late_al)))
# Mirror layer: element_binding_problems sees the same
# unspoken compare (word_sync must not PASS over it).
import narration_alignment as _na_mirror  # noqa: E402
check("element bindings: unspoken compare blocks",
      any("not spoken in this shot" in x
          for x in _na_mirror.element_binding_problems(
              {"shots": [shot(_compare_props)]},
              ALIGNMENT, cue_ends={"C1": 10.0})),
      str(_na_mirror.element_binding_problems(
          {"shots": [shot(_compare_props)]}, ALIGNMENT,
          cue_ends={"C1": 10.0})))
check("element bindings: spoken compare passes",
      _na_mirror.element_binding_problems(
          {"shots": [shot(_compare_props)]},
          _spoken_al, cue_ends={"C1": 10.0}) == [],
      str(_na_mirror.element_binding_problems(
          {"shots": [shot(_compare_props)]}, _spoken_al,
          cue_ends={"C1": 10.0})))
# Diagram sub judged separately (E21_49 shape): DRIVERS
# step on 'driver' 2.8, $11.65 sub, 'eleven' spoken as a
# shared-atom number window [3.88, 5.24].
_sub_al = {"tokens": [
    tok("driver", 2.8),
    {"token": "at", "words": ["at"], "onset": 3.88,
     "end": 5.24, "atom_first": 9, "atom_last": 9},
    {"token": "num<11.65>", "words": ["eleven", "dollars",
     "sixty-five"], "onset": 3.88, "end": 5.24,
     "atom_first": 9, "atom_last": 9},
    tok("pump", 5.6), tok("september", 7.0)]}


def _sub_props(node):
    return {"diagram": {
        "layout": "chain",
        "nodes": [node, {"text": "SEPTEMBER"}],
        "steps": [2.8, 7.0],
        "step_anchors": [
            {"cue": "C1", "word": "driver",
             "onset_s": 2.8},
            {"cue": "C1", "word": "september",
             "onset_s": 7.0}]}}


check("numeric sub early with node title blocks",
      any("numeric sub" in f for f in findings_al(
          [shot(_sub_props({"text": "DRIVERS",
                            "sub": "$11.65"}))],
          _sub_al)),
      str(findings_al([shot(_sub_props(
          {"text": "DRIVERS", "sub": "$11.65"}))],
          _sub_al)))
check("numeric sub_at on spoken onset passes",
      findings_al([shot(_sub_props({
          "text": "DRIVERS", "sub": "$11.65",
          "sub_at": 3.88,
          "sub_sync": {"cue": "C1", "word": "eleven",
                       "onset_s": 3.88}}))],
          _sub_al) == [],
      str(findings_al([shot(_sub_props({
          "text": "DRIVERS", "sub": "$11.65",
          "sub_at": 3.88,
          "sub_sync": {"cue": "C1", "word": "eleven",
                       "onset_s": 3.88}}))], _sub_al)))
check("numeric sub_at on window midpoint passes",
      findings_al([shot(_sub_props({
          "text": "DRIVERS", "sub": "$11.65",
          "sub_at": 4.56,
          "sub_sync": {"cue": "C1", "word": "eleven",
                       "onset_s": 3.88}}))],
          _sub_al) == [],
      str(findings_al([shot(_sub_props({
          "text": "DRIVERS", "sub": "$11.65",
          "sub_at": 4.56,
          "sub_sync": {"cue": "C1", "word": "eleven",
                       "onset_s": 3.88}}))], _sub_al)))
check("numeric sub never spoken blocks",
      any("not spoken in this shot" in f
          for f in findings_al([shot(_sub_props({
              "text": "DRIVERS", "sub": "$9.99",
              "sub_at": 3.88,
              "sub_sync": {"cue": "C1", "word": "eleven",
                           "onset_s": 3.88}}))],
              _sub_al)))
check("qualitative sub early with title blocks",
      any("sub 'PUMP' paints" in f
          for f in findings_al([shot(_sub_props(
              {"text": "DRIVERS", "sub": "PUMP"}))],
              _sub_al)))
check("qualitative sub_at on own word passes",
      findings_al([shot(_sub_props({
          "text": "DRIVERS", "sub": "PUMP",
          "sub_at": 5.6,
          "sub_sync": {"cue": "C1", "word": "pump",
                       "onset_s": 5.6}}))],
          _sub_al) == [],
      str(findings_al([shot(_sub_props({
          "text": "DRIVERS", "sub": "PUMP",
          "sub_at": 5.6,
          "sub_sync": {"cue": "C1", "word": "pump",
                       "onset_s": 5.6}}))], _sub_al)))
check("sub_at without sub_sync blocks",
      any("no sub_sync" in f for f in findings_al(
          [shot(_sub_props({
              "text": "DRIVERS", "sub": "PUMP",
              "sub_at": 5.6}))], _sub_al)))
check("node text off own word blocks even when sub "
      "is on the step",
      any("off its own spoken word" in f
          for f in findings_al([shot(_sub_props(
              {"text": "SEPTEMBER",
               "sub": "DRIVER"}))], _sub_al)))
check("element bindings: numeric sub early blocks",
      any("numeric sub" in x
          for x in _na_mirror.element_binding_problems(
              {"shots": [shot(_sub_props(
                  {"text": "DRIVERS",
                   "sub": "$11.65"}))]},
              _sub_al, cue_ends={"C1": 10.0})))
check("headline over cap blocks",
      bool(mutated(lambda p: p["statement"].update(
          text="ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE"))))
# Renderable diagram fixtures (CR PR #8 review
# 6425046859): a hero diagram needs a PhotoFull | PhotoCard
# | KineticStatement | QuoteCard host, diagram.layout, and
# 3-6 nodes (layout.mjs heroDiagramElements) — the old
# NumberCard2 host + two-node chain, and a diagram with no
# layout, could never paint the titles these checks claim
# to judge. Each fixture below is built through the real
# layout consumer (tools/build_manifest.mjs, the same
# layout.mjs the renderer paints from) and judged on the
# painted element set: diagram-title present with its
# exact text and paint frame, statement elements absent
# (suppressed) or present (diagram removed). Pixel/OCR
# proof needs the Remotion host, which CI does not carry;
# the manifest element set is the closest real consumer
# available here.
def _renderable_diagram(title, title_at="absent",
                        nodes=("DRIVERS", "SEPTEMBER",
                               "HOUSEHOLDS"),
                        steps=(0.5, 5.0, 7.0),
                        words=("drivers", "september",
                               "households")):
    dg = {"layout": "chain", "title": title,
          "nodes": [{"text": t} for t in nodes],
          "steps": list(steps),
          "step_anchors": [
              {"cue": "C1", "word": w, "onset_s": s}
              for w, s in zip(words, steps)],
          "out": 10.0}
    if title_at != "absent":
        dg["titleAt"] = title_at
    return dg


def _diagram_shot(sid, props, template="KineticStatement"):
    return {"shot_id": sid, "template": template,
            "start": 0.0, "end": 10.0, "duration_s": 10.0,
            "asset": {"file": "a1.jpg"},
            "narration": {"cue_id": "C1"}, "props": props}


def _manifest_elements(shots):
    """Painted elements per shot via build_manifest.mjs;
    ({}, stderr) when the layout refuses the fixture."""
    with tempfile.TemporaryDirectory() as tmp:
        sp, mp = Path(tmp) / "s.json", Path(tmp) / "m.json"
        sp.write_text(json.dumps({"shots": shots}))
        r = subprocess.run(
            ["node", "tools/build_manifest.mjs", str(sp),
             str(mp), "1920", "1080", "30"],
            cwd=HERE.parent, capture_output=True, text=True)
        if r.returncode != 0:
            return {}, (r.stdout + r.stderr)[-400:]
        man = json.loads(mp.read_text())
        return ({sh["shot_id"]: sh.get("elements", [])
                 for sh in man.get("shots", [])}, "")


def _painted_title(elements):
    return next((e for e in elements
                 if e.get("role") == "diagram-title"), {})


def _statement_texts(elements):
    return [e.get("text") for e in elements
            if e.get("role") == "statement"]


# Transcript-run share: 1 of 4 shots is an 8-word verbatim
# run (>=60% overlap) -> 25% > 15% cap. The diagram layout
# suppresses the statement before paint — that unpainted
# transcript must not count. Removing the diagram paints
# it (statement elements in the layout output), and the
# share cap blocks again.
_transcript = ("DRIVERS PAID SIX MILLION BARRELS "
               "QUADRUPLED SEPTEMBER CONFIDENTIAL")
_runs = [_diagram_shot(f"E21_0{i}",
                       {"diagram":
                        _renderable_diagram("THE DEAL")},
                       template="PhotoFull")
         for i in range(3)]
_runs.append(_diagram_shot("E21_09", {
    "statement": {"text": _transcript, "headline": True,
                  "groups": [{"text": _transcript,
                              "at": 0.5}], "out": 10.0},
    "diagram": _renderable_diagram("THE DEAL")}))
_els, _err = _manifest_elements(_runs)
_tp_els = _els.get("E21_09", [])
check("diagram-suppressed transcript not counted",
      not any("narration-overlap" in f
              for f in findings(_runs))
      and _err == ""
      and _painted_title(_tp_els).get("text") == "THE DEAL"
      and _statement_texts(_tp_els) == [],
      f"{findings(_runs)} err={_err} "
      f"title={_painted_title(_tp_els)} "
      f"statement={_statement_texts(_tp_els)}")
del _runs[-1]["props"]["diagram"]
_els, _err = _manifest_elements(_runs)
check("transcript-run share cap blocks",
      any("narration-overlap" in f for f in findings(_runs))
      and _err == ""
      and " ".join(_statement_texts(
          _els.get("E21_09", []))) == _transcript,
      f"{findings(_runs)} err={_err} "
      f"statement={_statement_texts(_els.get('E21_09', []))}")
# CR PR #8: the diagram layout suppresses the statement
# but paints diagram.title as the headline — the painted
# title is judged with the headline rules (incl. the
# 4-word verbatim leg), never skipped with the statement.
_paper_cues = {"C1": {"id": "C1", "span_start": 0.0,
                      "span_end": 10.0,
                      "text": "that is the story you have "
                              "heard now look at the paper "
                              "in december"}}


def _title_shot(title):
    return _diagram_shot("E22_01", {
        "statement": {"text": "QUIET HEADLINE",
                      "headline": True,
                      "groups": [{"text": "QUIET HEADLINE",
                                  "at": 0.5}],
                      "out": 10.0},
        "diagram": _renderable_diagram(title)})


def _title_findings(title):
    v = vs.Violations()
    vs.check_owner_viewing(
        v, [_title_shot(title)], 22, alignment=ALIGNMENT,
        cues=_paper_cues, designated=DESIGNATED)
    return [f["text"] for f in v.findings]


check("painted diagram title transcript blocks (ep22)",
      any("narration-overlap" in f
          for f in _title_findings("NOW LOOK AT THE PAPER")),
      str(_title_findings("NOW LOOK AT THE PAPER")))
check("innocuous painted diagram title passes (ep22)",
      _title_findings("THE DEAL") == [],
      str(_title_findings("THE DEAL")))
# The judged titles actually paint, at the painter-default
# onset (titleAt absent -> 0.1s -> frame 3 at 30fps), and
# the statement they replace does not.
for _t in ("NOW LOOK AT THE PAPER", "THE DEAL"):
    _els, _err = _manifest_elements([_title_shot(_t)])
    _els = _els.get("E22_01", [])
    check(f"diagram title {_t!r} painted at frame 3, "
          f"statement suppressed (layout)",
          _err == ""
          and _painted_title(_els).get("text") == _t
          and (_painted_title(_els).get("frames")
               or {}).get("from") == 3
          and _statement_texts(_els) == []
          and not any(e.get("text") == "QUIET HEADLINE"
                      for e in _els),
          f"err={_err} title={_painted_title(_els)} "
          f"statement={_statement_texts(_els)}")
check("diagram None anchor blocks",
      bool(mutated(lambda p: p["diagram"].update(
          step_anchors=[None, p["diagram"]
                        ["step_anchors"][1]]))))
check("diagram length mismatch blocks",
      bool(mutated(lambda p: p["diagram"].update(
          step_anchors=p["diagram"]["step_anchors"][:1]))))
check("diagram duplicate anchor blocks",
      bool(mutated(lambda p: p["diagram"].update(
          steps=[0.5, 0.95],
          step_anchors=[
              {"cue": "C1", "word": "drivers",
               "onset_s": 0.5},
              {"cue": "C1", "word": "drivers",
               "onset_s": 0.5}]))))
check("diagram borrowed anchor blocks",
      bool(mutated(lambda p: p["diagram"]["step_anchors"][1]
                   .update(word="treasury"))))
check("diagram lying declared onset blocks",
      bool(mutated(lambda p: p["diagram"]["step_anchors"][1]
                   .update(onset_s=1.0))))
check("diagram step offset 0.45 blocks",
      bool(mutated(lambda p: p["diagram"].update(
          steps=[0.5, 5.45]))))
check("timeline unbound element blocks fail-closed",
      bool(findings([shot(
          {"chart": {"events": [{"from": "1974-06",
                                 "to": "1974-07",
                                 "label": "JUNE"}],
                     "reveal": [0.1, 3.0]}},
          tpl="TimelineChart2")])))
check("timeline bound element passes",
      findings([shot(
          {"chart": {"events": [{
              "from": "1974-09", "to": "1974-10",
              "label": "SEPT",
              "sync": {"cue": "C1", "word": "september",
                       "onset_s": 5.0},
              "reveal": [5.0, 5.7]}],
              "reveal": [0.1, 3.0]}},
          tpl="TimelineChart2")]) == [])
check("timeline early element reveal blocks",
      bool(findings([shot(
          {"chart": {"events": [{
              "from": "1974-09", "to": "1974-10",
              "label": "SEPT",
              "sync": {"cue": "C1", "word": "september",
                       "onset_s": 5.0},
              "reveal": [0.1, 0.8]}],
              "reveal": [0.1, 3.0]}},
          tpl="TimelineChart2")])))
# E21_40 shape: milestone placed 1974-06, label/anchor
# encode June 2024 — date geometry blocks; the 2024-06
# twin passes. Anchor word 'june' is not in ALIGNMENT, so
# bind on 'september'... use a June token alignment.
_june_al = {"tokens": [tok("june", 3.58),
                       tok("num<2024>", 3.92,
                           ["two", "thousand",
                            "twenty-four"])]}


def _tl40(at):
    return {"shots": [{
        "shot_id": "E21_40", "template": "TimelineChart2",
        "start": 0.0, "end": 10.0, "duration_s": 10.0,
        "narration": {"cue_id": "C1"},
        "props": {"chart": {"milestones": [{
            "at": at, "label": "JUNE TWENTY-FOUR",
            "anchor": "June two thousand twenty-four",
            "sync": {"cue": "C1", "word": "june",
                     "onset_s": 3.58},
            "reveal": [3.58, 4.28]}],
            "reveal": [0.1, 3.0]}}}]}


_v40 = vs.Violations()
vs.check_owner_viewing(_v40, _tl40("1974-06")["shots"], 21,
                       alignment=_june_al, cues=CUES,
                       designated=DESIGNATED)
check("timeline milestone 1974-06 labelled June 2024 "
      "blocks (date geometry)",
      any("date geometry" in f["text"]
          for f in _v40.findings),
      str([f["text"] for f in _v40.findings]))
_v40b = vs.Violations()
vs.check_owner_viewing(_v40b, _tl40("2024-06")["shots"], 21,
                       alignment=_june_al, cues=CUES,
                       designated=DESIGNATED)
check("timeline milestone 2024-06 labelled June 2024 "
      "passes", _v40b.findings == [],
      str([f["text"] for f in _v40b.findings]))
check("element bindings: timeline date geometry blocks",
      any("date geometry" in x
          for x in _na_mirror.element_binding_problems(
              _tl40("1974-06"), _june_al,
              cue_ends={"C1": 10.0})),
      str(_na_mirror.element_binding_problems(
          _tl40("1974-06"), _june_al,
          cue_ends={"C1": 10.0})))
check("unitgrid unbound state blocks fail-closed",
      bool(findings([shot(
          {"chart": {"total": 100, "reveal": [0.3, 3.0],
                     "states": [{"highlighted": 88,
                                 "countText": "88%",
                                 "value": 88,
                                 "valueText": "88%"}]}},
          tpl="UnitGrid2")])))

# --- word_sync headline judgement (exemption deleted) ---
_asr = [{"word": w, "start": t, "end": t + 0.3}
        for w, t in [("drivers", 0.5), ("paid", 1.0),
                     ("six", 2.0), ("million", 2.3),
                     ("barrels", 2.8), ("quadrupled", 4.0),
                     ("september", 5.0),
                     ("confidential", 6.0)]]


def _audit(text):
    sl = {"shots": [{
        "shot_id": "E21_01", "template": "KineticStatement",
        "start": 0.0, "end": 10.0, "duration_s": 10.0,
        "props": {"statement": {
            "text": text, "headline": True,
            "groups": [{"text": text, "at": 0.5}],
            "out": 10.0}}}]}
    violations, _stats = wsa.audit(sl, _asr, 0.05, 0.2)
    return violations


check("word_sync clean headline passes",
      _audit("DRIVERS PAID THE BILL") == [],
      str(_audit("DRIVERS PAID THE BILL")))
check("word_sync transcript headline blocks",
      bool(_audit("DRIVERS PAID SIX MILLION BARRELS "
                  "QUADRUPLED SEPTEMBER CONFIDENTIAL")))
check("word_sync 5-word verbatim headline blocks",
      bool(_audit("DRIVERS PAID SIX MILLION BARRELS")))
check("word_sync headline over cap blocks",
      bool(_audit("ONE TWO THREE FOUR FIVE SIX SEVEN "
                  "EIGHT NINE")))

# --- element bindings via word_sync (forwarded answer 1) ---
# Reproduced hole: audit() judged only statement words, so
# None step_anchor + unbound timeline + off-onset number
# passed with zero violations. narration_alignment.
# element_binding_problems is now wired into audit(),
# fail-closed without cue sheet or alignment.
_eb_sl = {"shots": [
    {"shot_id": "E21_01", "template": "NumberCard2",
     "start": 100.0, "end": 110.0, "duration_s": 10.0,
     "narration": {"cue_id": "C1"},
     "props": {"value": {"text": "6M",
                         "reveal": [0.5, 1.2],
                         "sync": {"cue": "C1",
                                  "word": "six"}},
               "diagram": {"nodes": [{"text": "A"},
                                     {"text": "B"}],
                           "steps": [0.5, 5.0],
                           "step_anchors": [
                               None,
                               {"cue": "C1",
                                "word": "september",
                                "onset_s": 5.0}]}}},
    {"shot_id": "E21_02", "template": "TimelineChart2",
     "start": 110.0, "end": 120.0, "duration_s": 10.0,
     "narration": {"cue_id": "C2"},
     "props": {"chart": {"events": [{
         "from": "1974-06", "to": "1974-07",
         "label": "JUNE"}], "reveal": [0.1, 3.0]}}}]}
_eb_asr = [{"word": "six", "start": 102.0, "end": 102.3},
           {"word": "september", "start": 105.0,
            "end": 105.3}]
_eb_al = {"tokens": [
    {"token": "num<6000000>", "onset": 102.0, "end": 102.3,
     "words": ["six", "million"]},
    {"token": "september", "onset": 105.0, "end": 105.3,
     "words": ["september"]}]}
_v, _ = wsa.audit(_eb_sl, _eb_asr, 0.05, 0.2,
                  cue_ends=None, alignment=_eb_al)
check("element bindings fail-closed without cue sheet",
      any("no cue sheet" in x for x in _v)
      and any("step_anchor is None" in x for x in _v)
      and any("no sync binding" in x for x in _v), str(_v))
_v, _ = wsa.audit(_eb_sl, _eb_asr, 0.05, 0.2,
                  cue_ends={"C1": 110.0, "C2": 120.0},
                  alignment=None)
check("element bindings fail-closed without alignment",
      any("no narration alignment" in x for x in _v),
      str(_v))
_eb_clean = {"shots": [{
    "shot_id": "E21_01", "template": "NumberCard2",
    "start": 100.0, "end": 110.0, "duration_s": 10.0,
    "narration": {"cue_id": "C1"},
    "props": {"value": {"text": "6M",
                        "reveal": [2.0, 2.7],
                        "sync": {"cue": "C1",
                                 "word": "six"}},
              "diagram": {"nodes": [{"text": "SEPTEMBER"}],
                          "steps": [5.0],
                          "step_anchors": [{
                              "cue": "C1",
                              "word": "september",
                              "onset_s": 5.0}]}}}]}
_v, _ = wsa.audit(_eb_clean, _eb_asr, 0.05, 0.2,
                  cue_ends={"C1": 110.0}, alignment=_eb_al)
check("element bindings clean bound passes audit",
      _v == [], str(_v))

# --- _off frames: shot-relative only, no dual-frame pass ---
# Shot start=100, spoken abs 102 (rel 2). A reveal/step/
# chart-reveal correct in the ABSOLUTE frame (102/105/115)
# is wrong shot-locally and must block in both layers.
def _frame_findings(props, tpl="NumberCard2", sid="E21_01",
                    start=100.0):
    shots = [{"shot_id": sid, "template": tpl,
              "start": start, "end": start + 10.0,
              "duration_s": 10.0,
              "narration": {"cue_id": "C1"},
              "props": props}]
    al = {"tokens": [
        {"token": "num<6000000>", "onset": 102.0,
         "end": 102.3, "words": ["six", "million"]},
        {"token": "september", "onset": 105.0,
         "end": 105.3, "words": ["september"]},
        {"token": "september", "onset": 115.0,
         "end": 115.3, "words": ["september"]}]}
    v = vs.Violations()
    vs.check_owner_viewing(
        v, shots, 21, alignment=al, cues={},
        designated={"C05": {6000000.0}})
    return [f["text"] for f in v.findings]


check("frame rel-correct reveal passes",
      _frame_findings({"value": {
          "text": "6M", "claim": "C05",
          "reveal": [2.0, 2.7],
          "sync": {"cue": "C1", "word": "six"}},
          "label": {"text": "MILLION",
                    "reveal": [2.0, 2.7]}}) == [])
check("frame absolute reveal blocks (validator)",
      bool(_frame_findings({"value": {
          "text": "6M", "claim": "C05",
          "reveal": [102.0, 102.7],
          "sync": {"cue": "C1", "word": "six"}},
          "label": {"text": "MILLION",
                    "reveal": [102.0, 102.7]}})))
check("frame absolute diagram step blocks",
      bool(_frame_findings({
          "value": {"text": "6M", "claim": "C05",
                    "reveal": [2.0, 2.7],
                    "sync": {"cue": "C1", "word": "six"}},
          "label": {"text": "MILLION",
                    "reveal": [2.0, 2.7]},
          "diagram": {"nodes": [{"text": "A"}],
                      "steps": [105.0],
                      "step_anchors": [{
                          "cue": "C1",
                          "word": "september",
                          "onset_s": 5.0}]}})))
check("frame absolute chart reveal blocks",
      bool(_frame_findings(
          {"chart": {"events": [{
              "from": "1974-09", "to": "1974-10",
              "label": "SEPT",
              "sync": {"cue": "C1", "word": "september",
                       "onset_s": 5.0},
              "reveal": [115.0, 115.7]}],
              "reveal": [0.1, 3.0]}},
          tpl="TimelineChart2", sid="E21_02", start=110.0)))
_eb_abs = {"shots": [{
    "shot_id": "E21_01", "template": "NumberCard2",
    "start": 100.0, "end": 110.0, "duration_s": 10.0,
    "narration": {"cue_id": "C1"},
    "props": {"value": {"text": "6M",
                        "reveal": [102.0, 102.7],
                        "sync": {"cue": "C1",
                                 "word": "six"}}}}]}
_v, _ = wsa.audit(_eb_abs, _eb_asr, 0.05, 0.2,
                  cue_ends={"C1": 110.0}, alignment=_eb_al)
check("frame absolute reveal blocks (word_sync layer)",
      bool(_v), str(_v))
# Headline cap: ours is <=8 unconditional — stricter than
# the forwarded <=12; a 9-12 word headline must block.
check("headline cap 8 unconditional (9 words blocks)",
      wsa.STATEMENT_WORD_CAP == 8
      and bool(_audit("ONE TWO THREE FOUR FIVE SIX SEVEN "
                      "EIGHT NINE")))

# --- final_gates NOT_RUN/INCOMPLETE blocking ---
_res = [{"id": "small_speaker_check", "verdict": "NOT_RUN",
         "detail": "inputs not supplied"},
        {"id": "unexpected_text_scan", "verdict": "FAIL",
         "detail": "3 flagged"}]
check("final_gates NOT_RUN blocks under require",
      len(fg.advisory_blocking_fails(_res, require=True)) == 1)
check("final_gates NOT_RUN advisory without require",
      fg.advisory_blocking_fails(_res, require=False) == [])
check("final_gates INCOMPLETE blocks under require",
      len(fg.advisory_blocking_fails(
          [{"id": "x", "verdict": "INCOMPLETE",
            "detail": "d"}], require=True)) == 1)
_fails, _ = fg.run_counter_film_check("film.mp4", None, None)
check("counter film check missing shotlist blocks",
      bool(_fails))

# --- E21 spec builder NC2 contract ---
sys.modules.setdefault("build_shotlist",
                       types.ModuleType("build_shotlist"))
_spec_path = (HERE.parents[2] / "docs" / "ledger" / "task"
              / "e21-petrodollar" / "build" / "spec.py")
_mod_spec = importlib.util.spec_from_file_location(
    "e21_spec", _spec_path)
_mod = importlib.util.module_from_spec(_mod_spec)
_mod_spec.loader.exec_module(_mod)


class _H:
    @staticmethod
    def W_at(cue, token, start, after=-1):
        return {"six": 3.0, "america": 0.5,
                "barrels": 3.6}.get(token.lower(), 1.0)

    @staticmethod
    def W_end(cue, token, start, after=-1):
        return 3.9

    @staticmethod
    def nc(asset, value, decimals, label, anchors, s, e,
           prefix="", unit="", template="NumberCard",
           kicker=None):
        dur = e - s
        if anchors is None:
            vp = {"text": f"{value}{unit}",
                  "reveal": [0.5, 1.7], "out": dur}
            lr = [0.3, 1.0]
        else:
            vp = {"text": f"{value}{unit}", "count": True,
                  "anchors": anchors, "out": dur}
            lr = [anchors[0]["at"], anchors[0]["at"] + 0.7]
        return {"template": template, "asset": asset,
                "props": {"value": vp,
                          "label": {"text": label,
                                    "reveal": lr,
                                    "out": dur}}}

    @staticmethod
    def ks_groups(text, groups, asset, s, e, zone="center"):
        return {"template": "KineticStatement",
                "asset": asset,
                "props": {"statement": {
                    "text": text,
                    "groups": [{"text": text, "at": 0.5}],
                    "zone": zone, "out": e - s}}}

    @staticmethod
    def pc(asset, title, subline, s, e, title_at=0.35):
        return {"template": "PhotoCard", "asset": asset,
                "props": {"card": {"title": title,
                                   "reveal": [title_at,
                                              title_at + 0.7],
                                   "out": e - s}}}

    @staticmethod
    def chart(tpl, asset, props, title, source, s, e):
        return {"template": tpl, "asset": asset,
                "props": props}


_H.W_at = staticmethod(_H.W_at)
_H.W_end = staticmethod(_H.W_end)
_spec = _mod.build_spec(_H)
# Rebuild NC2 through the spec's own S15 shape is indirect;
# drive build_spec's NC2 via a fresh spec dict entry is not
# exposed, so assert on the source contract + S15 build.
_s15 = _spec["S15"](0.0, 10.0)
_v = _s15["props"]["value"]
_l = _s15["props"]["label"]
check("spec NC2 final_at is spoken onset, label with it, "
      "sync bound",
      _v["reveal"][0] == 3.0 and _l["reveal"][0] == 3.6
      and _l["reveal"][0] >= _v["reveal"][0]
      and _v.get("sync", {}).get("word") == "six",
      json.dumps(_s15["props"])[:300])
_src = _spec_path.read_text()
check("spec NC2 refuses 'end' anchors, no 0.35 label",
      "label_at=0.35" not in _src
      and ", 'end'," not in _src)
check("spec diagram steps all word beats (no None/0.1)",
      "steps\":[0.1" not in _src
      and "step_anchors" in _src)

# --- counter_film_check on rendered frames ---
def _font():
    from PIL import ImageFont
    for cand in (
            "/usr/share/fonts/truetype/dejavu/"
            "DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/"
            "DejaVuSans.ttf"):
        if Path(cand).exists():
            return ImageFont.truetype(cand, 130)
    return ImageFont.load_default()


def _film(tmp, name, text_at):
    from PIL import Image, ImageDraw
    frames = Path(tmp) / name
    frames.mkdir()
    font = _font()
    for i in range(40):  # 4 s at 10 fps
        t = i / 10.0
        img = Image.new("RGB", (640, 360), "white")
        text = text_at(t)
        if text:
            d = ImageDraw.Draw(img)
            box = d.textbbox((0, 0), text, font=font)
            d.text(((640 - (box[2] - box[0])) / 2,
                    (360 - (box[3] - box[1])) / 2),
                   text, fill="black", font=font)
        img.save(frames / f"f{i:03d}.png")
    out = Path(tmp) / f"{name}.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-framerate", "10",
         "-i", str(frames / "f%03d.png"), "-c:v", "libx264",
         "-pix_fmt", "yuv420p", str(out)],
        check=True, capture_output=True)
    return out


def _counter_run(tmp, film, props, manifest=True):
    sl = {"shots": [{"shot_id": "E21_01", "start": 0.0,
                     "end": 4.0, "duration_s": 4.0,
                     "template": "NumberCard2",
                     "props": props}]}
    manifest = {"shots": [{"shot_id": "E21_01", "elements": [
        {"id": "E21_01:value",
         "bbox": {"x": 64, "y": 90, "w": 512, "h": 180}}]}]} \
        if manifest else {"shots": []}
    sl_p, mf_p = Path(tmp) / "sl.json", Path(tmp) / "mf.json"
    sl_p.write_text(json.dumps(sl))
    mf_p.write_text(json.dumps(manifest))
    r = subprocess.run(
        [sys.executable, "-B",
         str(HERE / "counter_film_check.py"),
         str(film), str(sl_p), str(mf_p)],
        capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


with tempfile.TemporaryDirectory() as tmp:
    reveal_props = {"value": {"text": "6M",
                              "reveal": [2.0, 2.7]}}
    clean = _film(tmp, "clean",
                  lambda t: "6M" if t >= 2.0 else "")
    rc, out = _counter_run(tmp, clean, reveal_props)
    check("film clean reveal passes", rc == 0, out)
    zero = _film(tmp, "zero",
                 lambda t: "6M" if t >= 2.0 else "0M")
    rc, out = _counter_run(tmp, zero, reveal_props)
    check("film 0-then-final fails", rc == 1, out)
    early = _film(tmp, "early", lambda t: "6M")
    rc, out = _counter_run(tmp, early, reveal_props)
    check("film early final fails", rc == 1, out)
    leg_props = {"value": {"text": "$11.65", "anchors": [
        {"at": 1.0, "value": 2.90},
        {"at": 3.0, "value": 11.65}]}}

    def smooth(t):
        if t < 1.0:
            # Real template: the value fades in AT the first
            # anchor (layout win.rs) — absent before it. The
            # pre-onset ink proof (audit 2026-12-15) fails
            # any digit ink held before the anchor.
            return ""
        if t > 3.0:
            return "11.65"
        u = (t - 1.0) / 2.0
        return f"{2.90 + (11.65 - 2.90) * u * u * (3 - 2 * u):.2f}"

    rc, out = _counter_run(tmp, _film(tmp, "smooth", smooth),
                           leg_props)
    check("film smooth real-to-real count passes",
          rc == 0, out)
    held = _film(tmp, "held",
                 lambda t: "11.65" if t >= 2.95 else "2.90")
    rc, out = _counter_run(tmp, held, leg_props)
    check("film held-jump count fails", rc == 1, out)
    # 2026-12-15 plant set (counter_film 5/7 through):
    # every one of these PASSED the old check.
    for _name, _draw, _props in [
            ("early by 0.25s",
             lambda t: "6M" if t >= 1.75 else "",
             reveal_props),
            ("late by 0.6s",
             lambda t: "6M" if t >= 2.6 else "",
             reveal_props),
            ("onset 0.2 zero before",
             lambda t: "6M" if t >= 0.2 else "0M",
             {"value": {"text": "6M",
                        "reveal": [0.2, 0.9]}}),
            ("final only around landing",
             lambda t: "6M" if 2.0 <= t < 2.8 else "",
             reveal_props),
            ("near final 6.4M for 6M",
             lambda t: "6.4M" if t >= 2.0 else "",
             reveal_props),
            ("held 0.1 before reveal",
             lambda t: "6M" if t >= 2.0 else "0.1M",
             reveal_props),
            ("two-step leg",
             lambda t: ("2.90" if t < 1.9 else
                        "7.70" if t < 2.9 else "11.65"),
             leg_props),
            ("leg wrong endpoints",
             lambda t: f"{4.0 if t < 1 else 10.0 if t > 3 else 4.0 + 6.0 * (t - 1) / 2:.2f}",
             leg_props),
            ("value no reveal/anchors",
             lambda t: "0M", {"value": {"text": "6M"}}),
            ("empty reveal list",
             lambda t: "0M",
             {"value": {"text": "6M", "reveal": []}}),
            ("single anchor",
             lambda t: "0M",
             {"value": {"text": "6M", "anchors": [
                 {"at": 1.0, "value": 6}]}})]:
        _f = _film(tmp, "plant-" + _name.replace(" ", "-")
                   .replace(".", "_").replace("/", "-"), _draw)
        rc, out = _counter_run(tmp, _f, _props)
        check(f"counter plant {_name} fails", rc == 1, out)
    rc, out = _counter_run(tmp, zero, reveal_props,
                           manifest=False)
    check("counter plant zero-then-final no bbox fails",
          rc == 1, out)

# Money-form normalizer + shared-atom window + hyphen word
# (E21 round 2 finish, 2026-12-15): "two dollars ninety"
# binds as num<2.9>; a shared-atom token ("from $2.90" one
# ASR atom) is a window, not a point onset; 'eight' never
# matches 'seventy-eight'.
import number_normalizer as _nn  # noqa: E402
import narration_alignment as _na  # noqa: E402
check("money form two dollars ninety",
      _nn.canonical_tokens(
          "from two dollars ninety before").tokens
      == ["from", "num<2.9>", "before"])
check("money form eleven dollars sixty-five",
      _nn.canonical_tokens(
          "to eleven dollars sixty-five in").tokens
      == ["to", "num<11.65>", "in"])
check("money form scale guard",
      "num<2.9>" not in _nn.canonical_tokens(
          "two dollars ninety billion people").tokens)
_toks = [
    {"token": "from", "words": ["from"], "onset": 10.0,
     "end": 10.84, "atom_first": 5, "atom_last": 5},
    {"token": "num<2.9>", "words": ["two", "dollars",
     "ninety"], "onset": 10.0, "end": 10.84,
     "atom_first": 5, "atom_last": 5},
    {"token": "seventy-eight", "words": ["seventy-eight"],
     "onset": 12.0, "end": 12.6, "atom_first": 6,
     "atom_last": 6},
    {"token": "eight", "words": ["eight"], "onset": 14.0,
     "end": 14.3, "atom_first": 7, "atom_last": 7}]
_shot = {"shot_id": "E21_15", "start": 8.0, "end": 16.0}
_on, _hole = _na._word_onset_rel(_shot, _toks, "two")
check("shared-atom onset is window",
      _on is None and _hole == (2.0, 2.84), f"{_on} {_hole}")
# Tenth audit: unknown onset inside a span is judged at the
# span midpoint +/- tol, never span-end + tol. E21_51 hole
# [3.74, 4.14], reveal 3.94 = midpoint passes; 4.34 fails.
import copy as _copy  # noqa: E402
_hole_shot = {"shot_id": "E21_51", "start": 478.497,
              "end": 487.937, "template": "NumberCard2",
              "props": {"value": {
                  "text": "$2-3B", "reveal": [3.94, 4.29],
                  "sync": {"cue": "E21_080",
                           "word": "two"}}}}
_hole_toks = [
    {"token": "take", "words": ["take"], "onset": 482.237,
     "end": 482.637, "atom_first": 1251, "atom_last": 1251},
    {"token": "num<2>", "words": ["two"], "onset": 482.237,
     "end": 482.637, "atom_first": 1251, "atom_last": 1251},
    {"token": "num<3000000000>", "words": ["three",
     "billion", "dollars"], "onset": 482.977,
     "end": 483.497, "atom_first": 1253,
     "atom_last": 1253}]
_hole_al = {"tokens": _hole_toks}
check("E21_51 reveal at hole midpoint passes",
      _na.element_binding_problems(
          {"shots": [_hole_shot]}, _hole_al,
          cue_ends={"E21_080": 487.937}) == [])
_late = _copy.deepcopy(_hole_shot)
_late["props"]["value"]["reveal"] = [4.34, 4.69]
check("reveal at hole end + tol fails (midpoint judge)",
      bool(_na.element_binding_problems(
          {"shots": [_late]}, _hole_al,
          cue_ends={"E21_080": 487.937})))
# CR8: "two through three billion" — the $2-3B reveal
# bound to the lower bound "two" is the same spoken range,
# not a different number (validator already accepts it).
_through_shot = {"shot_id": "E22_01", "start": 0.0,
                 "end": 8.0, "template": "NumberCard2",
                 "props": {"value": {
                     "text": "$2-3B", "reveal": [1.0, 1.35],
                     "sync": {"cue": "C1", "word": "two"}}}}
_through_toks = [
    {"token": "num<2>", "words": ["two"], "onset": 1.0,
     "end": 1.3},
    {"token": "through", "words": ["through"],
     "onset": 1.3, "end": 1.6},
    {"token": "num<3000000000>",
     "words": ["three", "billion"], "onset": 1.6,
     "end": 2.4}]
check("range reveal bound to lower bound via through",
      _na.element_binding_problems(
          {"shots": [_through_shot]},
          {"tokens": _through_toks},
          cue_ends={"C1": 8.0}) == [])
# Opus PR8: an unrelated preceding number ("five countries,
# $950B") is NOT a range lower bound — only a to/through
# connector or the displayed range's own lower bound carries
# the reveal. Both mirrors (validator + narration_alignment).
_prec_shot = {"shot_id": "E22_02", "start": 0.0, "end": 8.0,
              "template": "NumberCard2",
              "narration": {"cue_id": "C1"},
              "props": {"value": {
                  "text": "$950B", "reveal": [1.0, 1.35],
                  "sync": {"cue": "C1", "word": "five"}}}}
_prec_toks = [
    {"token": "num<5>", "words": ["five"], "onset": 1.0,
     "end": 1.3},
    {"token": "and", "words": ["and"],
     "onset": 1.3, "end": 1.8},
    {"token": "num<950000000000>", "words": ["nine",
     "hundred", "fifty", "billion"], "onset": 3.0,
     "end": 3.8}]
check("unrelated preceding number blocks (alignment mirror)",
      bool(_na.element_binding_problems(
          {"shots": [_prec_shot]}, {"tokens": _prec_toks},
          cue_ends={"C1": 8.0})))
_vp = vs.Violations()
vs.check_owner_viewing(_vp, [_prec_shot], 22,
                       alignment={"tokens": _prec_toks},
                       cues={}, designated={})
check("unrelated preceding number blocks (validator mirror)",
      any("sync offset" in f["text"]
          or "different spoken number" in f["text"]
          for f in _vp.findings),
      str([f["text"] for f in _vp.findings]))
# Opus PR8: base None (unreadable figure) must report, never
# crash formatting {base:g} in spoken_check.
_none_shot = _copy.deepcopy(_prec_shot)
_none_shot["props"]["value"]["text"] = "lots"
try:
    _none_probs = _na.element_binding_problems(
        {"shots": [_none_shot]}, {"tokens": _prec_toks},
        cue_ends={"C1": 8.0})
    _none_ok = bool(_none_probs)
except Exception as _e:  # noqa: BLE001
    _none_ok, _none_probs = False, [repr(_e)]
check("unreadable figure (base None) reports, no crash",
      _none_ok, str(_none_probs))
# Opus PR8: headline titleAt None boundary — anchor exactly
# at painter default + early_tol is NOT a bound claim, but
# titleAt null still judges title against measured onset.
# Renderable fixture (CR PR #8 review 6425046859): the
# diagram carries layout + 3 nodes, so the layout consumer
# paints the SEPTEMBER title (titleAt null -> painter
# default 0.1s) and suppresses the statement; cue sheet +
# alignment are supplied so element bindings judge the
# diagram steps instead of failing closed around the
# headline verdict.
def _headline_none_shot(anc):
    return _diagram_shot("E22_03", {
        "statement": {
            "text": "SEPTEMBER BILL", "headline": True,
            "groups": [{"text": "SEPTEMBER BILL",
                        "at": anc}], "out": 10.0},
        "diagram": _renderable_diagram(
            "SEPTEMBER", title_at=None,
            nodes=("DRIVERS", "SEPTEMBER", "CONFIDENTIAL"),
            steps=(0.5, 5.0, 6.0),
            words=("drivers", "september",
                   "confidential"))})


_headline_al = {"tokens": [
    tok("drivers", 0.5), tok("september", 5.0),
    tok("confidential", 6.0)]}


def _headline_none(anc):
    return wsa.audit(
        {"shots": [_headline_none_shot(anc)]}, _asr, 0.05,
        0.2, cue_ends={"C1": 10.0},
        alignment=_headline_al)[0]
# Actual boundary: early_tol=0.05, so anchor 0.1+0.05 is not
# a bound claim; titleAt None must still be judged against
# the measured spoken onset (CR PR #8 — at 0.3 the
# declared-anchor BEFORE already fires, so the old assertion
# passed even if titleAt=None wrongly got the explicit-title
# exemption and skipped measured-onset judging).
check("headline titleAt None at boundary still judged",
      any("BEFORE" in x and "measured spoken onset" in x
          for x in _headline_none(0.1 + 0.05)),
      str(_headline_none(0.1 + 0.05)))
# Painted onset vs alignment: layout paints the title at
# frame 3 (0.1s painter default for titleAt null), long
# before 'september' is spoken at 5.0s in _asr — the early
# paint the audit flags is the paint that would render,
# and the statement is suppressed beside it.
_els, _err = _manifest_elements(
    [_headline_none_shot(0.1 + 0.05)])
_els = _els.get("E22_03", [])
_title_el = _painted_title(_els)
_sept_onset = next(w["start"] for w in _asr
                   if w["word"] == "september")
check("headline titleAt None paints at 0.1s, before "
      "spoken onset, statement suppressed (layout)",
      _err == ""
      and _title_el.get("text") == "SEPTEMBER"
      and (_title_el.get("frames") or {}).get("from") == 3
      and 3 / 30 < _sept_onset - 0.05
      and _statement_texts(_els) == [],
      f"err={_err} title={_title_el} "
      f"september_onset={_sept_onset} "
      f"statement={_statement_texts(_els)}")
_on, _hole = _na._word_onset_rel(_shot, _toks, "eight")
check("eight does not match seventy-eight",
      _on == 6.0 and _hole is None, f"{_on} {_hole}")

# --- Round 3 (2026-12-15): gate-FAIL film 48d23e54 roots ---
# Counter OCR: background document digits are not a held 0;
# compare items judge in their own value box; $95B/$800M
# display lines read exactly (psm 7+8 whitelist union).
import counter_film_check as _cf  # noqa: E402
check("counter parse thousands as one number",
      _cf._parse_ocr_numbers("32,500,000 shares")
      == [32500000.0])
check("counter parse no o-to-0 fabrication",
      _cf._parse_ocr_numbers("$o5B SSooM") == [5.0])


def _bg_film(tmp):
    from PIL import Image, ImageDraw, ImageFont
    frames = Path(tmp) / "bgframes"
    frames.mkdir()
    try:
        small = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/"
            "DejaVuSans.ttf", 22)
        big = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/"
            "DejaVuSans-Bold.ttf", 130)
    except Exception:
        small = big = ImageFont.load_default()
    for i in range(40):
        img = Image.new("RGB", (640, 360), (30, 28, 24))
        d = ImageDraw.Draw(img)
        for j, line in enumerate((
                "447,500 shares Prior Preference Stock",
                "107,000 shares Common Stock 32,500,000",
                "SF01154 certificate No. 000123")):
            d.text((70, 110 + j * 34), line, fill=(210, 205, 190),
                   font=small)
        if i >= 20:
            d.rectangle([64, 90, 576, 270], fill=(18, 16, 14))
            d.text((190, 130), "$95B", fill=(230, 200, 140),
                   font=big)
        img.save(frames / f"f{i:03d}.png")
    out = Path(tmp) / "bg.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-framerate", "10",
         "-i", str(frames / "f%03d.png"), "-c:v", "libx264",
         "-pix_fmt", "yuv420p", str(out)],
        check=True, capture_output=True)
    return out


with tempfile.TemporaryDirectory() as tmp:
    rc, out = _counter_run(
        tmp, _bg_film(tmp),
        {"value": {"text": "$95B", "reveal": [2.0, 2.7]}})
    check("counter background document digits pass, "
          "$95B lands", rc == 0, out)

# TimelineChart2 per-element paint windows + leaders are in
# the manifest geometry the renderer paints (round 3: paint
# dumped the whole chart while sync claimed per-element).
_tl = {"shots": [{
    "shot_id": "T-TL3", "template": "TimelineChart2",
    "start": 0.0, "duration_s": 10.0,
    "asset": {"file": "a1.jpg"},
    "props": {"chart": {
        "axis": {"from": "1974-01", "to": "1979-01"},
        "events": [{"label": "PROJECT AGREEMENTS",
                    "from": "1974-06", "to": "1978-09",
                    "cue": "E21_032",
                    "anchor": "sixteen agreements",
                    "anchor_onset_s": 1.68,
                    "reveal": [1.68, 2.38]}],
        "milestones": [{"at": "1978-09",
                        "label": "EIGHT HUNDRED MILLION",
                        "cue": "E21_032",
                        "anchor": "eight hundred million",
                        "anchor_onset_s": 4.76,
                        "reveal": [4.76, 5.46]}],
        "reveal": [0.1, 3.0], "out": 10.0},
        "title": {"text": "THE JOINT COMMISSION",
                  "reveal": [0.1, 0.4], "out": 10.0},
        "source": "GAO"}}]}
with tempfile.TemporaryDirectory() as tmp:
    _sp, _mp = Path(tmp) / "s.json", Path(tmp) / "m.json"
    _sp.write_text(json.dumps(_tl))
    _r = subprocess.run(
        ["node", "tools/build_manifest.mjs", str(_sp),
         str(_mp), "1920", "1080", "30"],
        cwd=HERE.parent, capture_output=True, text=True)
    _m = json.loads(_mp.read_text()) if _r.returncode == 0 \
        else {}
    _els = (_m.get("shots") or [{}])[0].get("elements", [])
    _chart = next((e for e in _els if e.get("geometry")), {})
    _g = _chart.get("geometry") or {}
    _mech = (_chart.get("mech") or {}).get("elements", [])
    check("timeline bound bar/milestone carry paint win",
          bool(_g.get("bars")) and _g["bars"][0].get("win")
          == {"from": 50, "to": 71}
          and bool(_g.get("milestones"))
          and _g["milestones"][0].get("win")
          == {"from": 143, "to": 164},
          json.dumps(_g)[:300])
    check("timeline milestone label leader painted+recorded",
          bool(_g.get("leaders"))
          and any(e.get("leader") for e in _mech),
          json.dumps(_mech)[:300])

# Diagram sub paint window in the manifest layout paints
# from: sub_at 3.88 at 30fps -> frame 116, title at step.
_dg = {"shots": [{
    "shot_id": "T-DG3", "template": "PhotoFull",
    "start": 0.0, "duration_s": 12.0,
    "asset": {"file": "a1.jpg"},
    "props": {"diagram": {
        "layout": "chain", "title": "FOLLOW THE PAYMENT",
        "titleAt": 0.1, "purpose": "flow",
        "nodes": [
            {"text": "DRIVERS", "sub": "$11.65",
             "sub_at": 3.88,
             "sub_sync": {"cue": "C1", "word": "eleven",
                          "onset_s": 3.88}},
            {"text": "HOUSEHOLDS", "sub": "PUMP"},
            {"text": "IMPORTERS", "sub": "BORROW"}],
        "steps": [2.8, 6.0, 8.0],
        "step_anchors": [
            {"cue": "C1", "word": "driver",
             "onset_s": 2.8},
            {"cue": "C1", "word": "household",
             "onset_s": 6.0},
            {"cue": "C1", "word": "country",
             "onset_s": 8.0}],
        "out": 12.0}}}]}
with tempfile.TemporaryDirectory() as tmp:
    _sp, _mp = Path(tmp) / "s.json", Path(tmp) / "m.json"
    _sp.write_text(json.dumps(_dg))
    _r = subprocess.run(
        ["node", "tools/build_manifest.mjs", str(_sp),
         str(_mp), "1920", "1080", "30"],
        cwd=HERE.parent, capture_output=True, text=True)
    _m = json.loads(_mp.read_text()) \
        if _r.returncode == 0 else {}
    _els = (_m.get("shots") or [{}])[0].get("elements", [])
    _sub_el = next((e for e in _els
                    if e.get("role") == "diagram-node-sub"
                    and e.get("text") == "$11.65"), {})
    _title_el = next((e for e in _els
                      if e.get("role")
                      == "diagram-node-title"
                      and e.get("text") == "DRIVERS"), {})
    check("diagram sub paints from sub_at frame, title "
          "from step frame",
          (_sub_el.get("frames") or {}).get("from") == 116
          and (_title_el.get("frames") or {}).get("from")
          == 84,
          f"{_sub_el.get('frames')} "
          f"{_title_el.get('frames')} {_r.stderr[-200:]}")

# Advisory small-speaker: the binding ratio form is --mix
# (delivered film), never raw stems alone (round 3:
# raw -21.58 FAIL vs mix -13.83 PASS on the same film).
_seen = {}


def _fake_runner(cmd, timeout=None):
    _seen["cmd"] = cmd
    return 0, "SMALL-SPEAKER CHECK: PASS"


_args = types.SimpleNamespace(
    narration_stem="n.wav", bed_stem="b.wav")
fg.run_advisory_checks(_args, "spec.json",
                       runner=_fake_runner, film="final.mp4")
check("advisory small-speaker passes --mix film",
      "--mix" in _seen.get("cmd", [])
      and "final.mp4" in _seen.get("cmd", []),
      str(_seen.get("cmd")))


# Round 3b: successor chart templates take the chart-done
# centre probe (TimelineChart2 missing = designed pre-reveal
# failed as empty frame); settled sample precedes fade-out.
import check_render as _cr  # noqa: E402
check("TimelineChart2 in CHART_TEMPLATES",
      "TimelineChart2" in _cr.CHART_TEMPLATES
      and "UnitGrid2" in _cr.CHART_TEMPLATES)
check("settled frame caps before fade-out",
      _cr.mech_settled_frame(164, 175, 30) == 169
      and _cr.mech_settled_frame(260, 268, 30) == 262
      and _cr.mech_settled_frame(100, 268, 30) == 130
      and _cr.mech_settled_frame(267, 268, 30) is None)

# CI wiring: absence in CI is a failure.
_ci = (HERE.parents[2] / ".github" / "workflows"
       / "ci.yml").read_text()
check("suite wired into CI",
      "e21r2_root_gates_negative_tests" in _ci)

# --- E21 visual round: A1 digit-year label + diagram
# titleAt first-reveal (both gates demonstrably wrong) ---
def _a1_findings(label):
    _shot = {"shot_id": "E21_40", "template": "TimelineChart2",
             "start": 0.0, "end": 10.0, "duration_s": 10.0,
             "narration": {"cue_ids": ["C1"]},
             "props": {"chart": {"milestones": [{
                 "at": "2024-06", "label": label, "cue": "C1",
                 "anchor": "June two thousand twenty-four",
                 "anchor_onset_s": 1.0,
                 "reveal": [1.0, 1.7]}]}}}
    _cues = {"C1": {"id": "C1", "span_start": 0.0,
                    "span_end": 10.0,
                    "text": "In June two thousand twenty-four "
                            "posts claimed it had expired"}}
    _v = vs.Violations()
    vs.check_mechanism_bindings(_v, _shot, _cues, 0.25)
    return [f["text"] for f in _v.findings]


check("A1 month+digit-year label binds spoken year",
      not any("anchor-label-mismatch" in f
              for f in _a1_findings("JUNE 2024")),
      str(_a1_findings("JUNE 2024")))
check("A1 wrong digit year still blocks",
      any("anchor-label-mismatch" in f
          for f in _a1_findings("JUNE 1974")),
      str(_a1_findings("JUNE 1974")))
check("A1 bare digit year alone still blocks",
      any("anchor-label-mismatch" in f
          for f in _a1_findings("2024")),
      str(_a1_findings("2024")))
_dg_props = {"statement": {"text": "ONE MEASURE MOVES",
                           "groups": [{"text": "ONE MEASURE",
                                       "at": 0.71}]},
             "diagram": {"layout": "chain",
                         "title": "ONE MEASURE MOVES",
                         "titleAt": 0.1, "steps": [2.98]}}
check("first-reveal counts diagram titleAt",
      min(vs._first_reveal_times(_dg_props)) == 0.1,
      str(vs._first_reveal_times(_dg_props)))
_dg_late = copy.deepcopy(_dg_props)
_dg_late["diagram"]["titleAt"] = 0.9
check("first-reveal late titleAt still late",
      min(vs._first_reveal_times(_dg_late)) > 0.5,
      str(vs._first_reveal_times(_dg_late)))

print(f"\ne21r2_root_gates: "
      f"{'ALL PASS' if not FAILURES else FAILURES}")
sys.exit(1 if FAILURES else 0)
