#!/usr/bin/env python3
"""Deliberate bad cases for text_overlap_report (audit
2026-12-15): transcript headline, transcript moved to
caption, missing cues INCOMPLETE, legit headline PASS,
explicit text classes (headline/number/question, label =
document/name, quote exempt listed)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import text_overlap_report as tor  # noqa: E402

FAIL = []
NARR = ("the treasury certified a surplus and the deposit "
        "banks lost their coin within four months")


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAIL.append(name)


def shot(sid, surface, text):
    return {"shot_id": sid, "template": "KineticStatement",
            "narration": {"cue_ids": ["C1"]},
            "props": {surface: {"text": text}}}


cues = {"C1": {"id": "C1", "text": NARR}}
bad = {"shots": [shot("X_01", "statement",
                      "THE TREASURY CERTIFIED A SURPLUS AND "
                      "THE DEPOSIT BANKS")]}
r = tor.build_report(bad, cues, episode=21)
check("8-word verbatim headline FAILs",
      r["verdict"] == "FAIL", str(r["film"]))
bad2 = {"shots": [shot("X_01", "caption",
                       "the treasury certified a surplus and "
                       "the deposit banks lost their coin")]}
r = tor.build_report(bad2, cues, episode=21)
check("transcript moved to caption FAILs",
      r["verdict"] == "FAIL", str(r["film"]))
r = tor.build_report(bad, {}, episode=21)
check("missing cues INCOMPLETE, never PASS",
      r["verdict"] == "INCOMPLETE", str(r["film"]))
good = {"shots": [shot("X_01", "statement",
                       "A SURPLUS THAT BROKE BANKS")]}
r = tor.build_report(good, cues, episode=21,
                     film_sha256="a" * 64)
check("legit headline PASSes, bound to film hash",
      r["verdict"] == "PASS"
      and r["film_sha256"] == "a" * 64, str(r["film"]))

# CR PR #8 review 6430044715: titleAt null paints at the
# renderer default 0.1s (layout.mjs dg.titleAt ?? 0.1),
# exactly like absent — both surface derivations must
# give the title a usable visible interval; an
# unresolved {word: i} beat stays uncertifiable (None).
import unexpected_text_scan as _uts_title  # noqa: E402


def _title_shot(title_at):
    _dg = {"layout": "chain", "title": "THE DEAL",
           "nodes": [{"text": "ALPHA"}], "steps": [0.5]}
    if title_at != "absent":
        _dg["titleAt"] = title_at
    return {"shot_id": "S1", "template": "KineticStatement",
            "start": 10.0, "end": 20.0, "duration_s": 10.0,
            "props": {"diagram": _dg}}


for _ta, _want in ((None, 10.1), ("absent", 10.1),
                   (2.0, 12.0), ({"word": 9}, None)):
    _tor_from = tor.diagram_surfaces(
        _title_shot(_ta))[0]["visible_from_s"]
    _uts_from = _uts_title.diagram_surfaces(
        _title_shot(_ta))[0]["visible_from_s"]
    check(f"diagram title visible_from for titleAt="
          f"{_ta!r} is {_want} in both derivations",
          _tor_from == _want and _uts_from == _want,
          f"tor={_tor_from} uts={_uts_from}")

# Explicit classes: every allowed class counted, label is
# document/name, quote exempt but listed and measured.
mixed = {"shots": [
    shot("X_01", "statement", "A SURPLUS THAT BROKE BANKS"),
    shot("X_02", "statement", "$116.8B"),
    shot("X_03", "statement", "WHO HELD THE COIN?"),
    shot("X_04", "caption", "WILLIAM SIMON · 1974"),
    shot("X_05", "quote",
         "the treasury certified a surplus and the deposit "
         "banks lost their coin")]}
r = tor.build_report(mixed, cues, episode=21)
check("all five text classes counted explicitly",
      r["film"]["class_counts"] == {
          "headline": 1, "number": 1, "question": 1,
          "label": 1, "quote": 1}
      and set(r["text_classes"]) == {
          "headline", "number", "question", "label",
          "quote"},
      str(r["film"]))
check("label class is document/name, PASSes",
      [x for x in r["shots"] if x["class"] == "label"][0]
      ["verdict"] == "PASS"
      and "document/name" in r["text_classes"]["label"],
      str(r["shots"]))
quote_row = [x for x in r["shots"]
             if x["class"] == "quote"][0]
check("quote exempt listed, measured, never FAIL",
      quote_row["exempt"] is True
      and quote_row["transcript_run"] is True
      and quote_row["verdict"] == "PASS"
      and r["film"]["exempt_surfaces"] == 1
      and r["verdict"] == "PASS", str(quote_row))
# A label that is a narration transcript is not a
# document/name label — it FAILs like a caption transcript.
bad3 = {"shots": [shot(
    "X_01", "label",
    "the treasury certified a surplus and the deposit "
    "banks lost their coin")]}
r = tor.build_report(bad3, cues, episode=21)
check("transcript in label FAILs, class still label",
      r["verdict"] == "FAIL"
      and r["film"]["class_counts"]["label"] == 1,
      str(r["film"]))
# Tenth audit: 6-word verbatim run passed at min 7. E21
# legit non-quote max run measured 5 (label/question), so
# run>=6 FAILs, run=5 PASSes.
six = {"shots": [shot(
    "X_01", "statement",
    "TREASURY CERTIFIED A SURPLUS AND THE")]}
r = tor.build_report(six, cues, episode=21)
check("6-word verbatim run FAILs",
      r["verdict"] == "FAIL"
      and r["shots"][0]["verbatim_run"] == 6
      and r["caps"]["verbatim_run_min"] == 6, str(r))
five = {"shots": [shot(
    "X_01", "caption", "STOP SELLING OIL IN DOLLARS")]}
r = tor.build_report(five, {"C1": {"id": "C1", "text":
    "stop selling oil in dollars only, the cable said"}},
    episode=21)
check("5-word verbatim label run PASSes (legit max)",
      r["verdict"] == "PASS"
      and r["shots"][0]["verbatim_run"] == 5, str(r))
# E21_02 shape: 5-word 100%-verbatim headline passed the
# 6/7 caps. Headline/question with overlap 1.0, >=4 words
# and a >=4 verbatim run FAILs; labels keep the old rule;
# closed episodes are not re-judged.
paper = {"shots": [shot("E21_02", "statement",
                        "NOW LOOK AT THE PAPER")]}
paper_cues = {"C1": {"id": "C1", "text":
    "that is the story you have heard now look at the "
    "paper in december"}}
r = tor.build_report(paper, paper_cues, episode=21)
check("5-word verbatim headline FAILs",
      r["verdict"] == "FAIL"
      and r["shots"][0]["verbatim_run"] == 5
      and r["shots"][0]["overlap_share"] == 1.0, str(r))
q = {"shots": [shot("E21_53", "statement",
                    "WHO BORE THE QUIET COST?")]}
r = tor.build_report(q, {"C1": {"id": "C1", "text":
    "who bore the quiet cost anyone whose currency was "
    "not the dollar"}}, episode=21)
check("5-word verbatim question FAILs",
      r["verdict"] == "FAIL"
      and r["shots"][0]["class"] == "question", str(r))
r = tor.build_report(paper, paper_cues, episode=20)
check("closed episode not re-judged by headline rule",
      r["verdict"] == "PASS", str(r["film"]))
r = tor.build_report(
    {"shots": [shot("E21_02", "caption",
                    "NOW LOOK AT THE PAPER")]},
    paper_cues, episode=21)
check("5-word verbatim label still PASSes (label rule)",
      r["verdict"] == "PASS", str(r["film"]))
# CR8: a diagram layout suppresses the statement before
# paint (layout.mjs heroDiagramElements) — the unpainted
# statement is not a surface; the same text painted (no
# diagram) still FAILs above. Fixtures are renderable
# diagrams (layout.mjs requires 3-6 nodes, one step per
# node) with innocuous node labels, so the regression
# shape can actually appear in a film.
def _diagram(title=None, node_texts=("TREASURY", "BANKS",
                                     "COIN")):
    dg = {"layout": "chain",
          "nodes": [{"text": t} for t in node_texts],
          "steps": [0.5 + i for i in range(len(node_texts))]}
    if title is not None:
        dg["title"] = title
    assert 3 <= len(dg["nodes"]) <= 6
    assert len(dg["steps"]) == len(dg["nodes"])
    return dg


_supp = shot("E22_01", "statement",
             "NOW LOOK AT THE PAPER")
_supp["props"]["diagram"] = _diagram(title="THE DEAL")
_supp["props"]["caption"] = {"text": "THE DEAL"}
_supp.update({"start": 0.0, "end": 4.0, "duration_s": 4.0})
r = tor.build_report({"shots": [_supp]}, paper_cues,
                     episode=22)
check("diagram-suppressed statement not judged",
      r["verdict"] == "PASS"
      and all(x["surface"] != "statement"
              for x in r["shots"]), str(r))
_supp2 = shot("E22_02", "statement", "A QUIET HEADLINE")
_supp2["props"]["diagram"] = _diagram(
    title="NOW LOOK AT THE PAPER")
r = tor.build_report({"shots": [_supp2]}, paper_cues, episode=22)
check("painted diagram title judged, suppressed statement dropped",
      any(x["surface"] == "diagram.title" for x in r["shots"])
      and all(x["surface"] != "statement" for x in r["shots"]),
      str(r))
check("diagram title judged by headline rule (5-word run FAILs)",
      r["verdict"] == "FAIL", str(r))
_supp3 = shot("E22_03", "statement", "A QUIET HEADLINE")
_supp3["props"]["diagram"] = _diagram(
    node_texts=("NOW LOOK AT THE PAPER", "BANKS", "COIN"))
r = tor.build_report({"shots": [_supp3]}, paper_cues, episode=22)
check("titleless diagram node text collected and judged",
      any(x["surface"].startswith("diagram.nodes")
          for x in r["shots"]), str(r))
# CR PR #8 Major: declaration checks are preflight; from
# ep22 --film alone must not yield a final PASS. Rendered
# evidence (unexpected_text_scan report + triage) bound to
# the film, covering every diagram shot, earns final.
_film = "a" * 64
_inputs = {"shotlist_sha256": "s" * 64,
           "manifest_sha256": "m" * 64}
r = tor.build_report({"shots": [_supp]}, paper_cues,
                     episode=22, film_sha256=_film,
                     inputs=_inputs)
check("ep22 film without rendered evidence INCOMPLETE preflight",
      r["verdict"] == "INCOMPLETE"
      and r["stage"] == "preflight"
      and r["rendered_evidence"]["required"]
      and r["rendered_evidence"]["problems"], str(r))
# Complete certifying evidence shape (CR PR #8 review
# 6426069946): terminal scan outcome, fixed detection
# policy, measured OCR frame count, film-extracted
# binding, per-frame readings, and per-surface diagram
# readings inside each surface's visible interval
# (title 0.1-4.0, nodes 0.5/1.5/2.5-4.0; read at 3.0).
# Region-bound readings (CR PR #8 review 6429625073):
# each reading was OCR'd from its own surface's rendered
# region and carries that surface/element/region
# identity; full-frame words alone certify nothing.
_surface_meta = [
    ("diagram.title", "E22_01:diagram-title",
     {"x": 80, "y": 80, "w": 500, "h": 110}),
    ("diagram.nodes[0].text",
     "E22_01:diagram-node-0-title",
     {"x": 80, "y": 210, "w": 600, "h": 110}),
    ("diagram.nodes[1].text",
     "E22_01:diagram-node-1-title",
     {"x": 80, "y": 340, "w": 320, "h": 110}),
    ("diagram.nodes[2].text",
     "E22_01:diagram-node-2-title",
     {"x": 430, "y": 340, "w": 320, "h": 110})]
_readings = []
for _w, _meta in zip(
        ("THE", "DEAL", "TREASURY", "BANKS", "COIN"),
        [_surface_meta[0], _surface_meta[0],
         _surface_meta[1], _surface_meta[2],
         _surface_meta[3]]):
    _readings.append({
        "word": _w, "conf": 91.0, "timestamp_s": 3.0,
        "surface": _meta[0], "element_id": _meta[1],
        "region": _meta[2]})
_ev = {"film_sha256": _film,
       "inputs": dict(_inputs),
       "scan_status": "complete",
       "scan_complete": True,
       "incomplete_shots": [],
       "ocr_frames_scanned": 3,
       "detection_policy": {"min_conf": 40.0,
                            "min_len": 4,
                            "fixed": True,
                            "certifying": True},
       "film_binding": {"verified": True,
                        "method": "film-extracted-frames",
                        "problems": []},
       "shots": {"E22_01": {
           "words_read": 5, "flags": [],
           "usable_words_read": 5,
           "usable_readings": _readings,
           "frames": [{
               "label": "final", "timestamp_s": 3.0,
               "frame_in_shot": 90,
               "source": "supplied-still-coordinates",
               "words_read": 5,
               "usable_readings": [
                   {"word": r["word"],
                    "conf": r["conf"]}
                   for r in _readings],
               "surface_readings": [
                   {k: r[k] for k in (
                       "surface", "element_id",
                       "region", "word", "conf")}
                   for r in _readings]}],
           "diagram_surfaces": [
               {"surface": "diagram.title",
                "text": "THE DEAL",
                "element_id": _surface_meta[0][1],
                "region": _surface_meta[0][2],
                "visible_from_s": 0.1,
                "visible_to_s": 4.0,
                "readings": _readings[:2],
                "read": True},
               {"surface": "diagram.nodes[0].text",
                "text": "TREASURY",
                "element_id": _surface_meta[1][1],
                "region": _surface_meta[1][2],
                "visible_from_s": 0.5,
                "visible_to_s": 4.0,
                "readings": [_readings[2]],
                "read": True},
               {"surface": "diagram.nodes[1].text",
                "text": "BANKS",
                "element_id": _surface_meta[2][1],
                "region": _surface_meta[2][2],
                "visible_from_s": 1.5,
                "visible_to_s": 4.0,
                "readings": [_readings[3]],
                "read": True},
               {"surface": "diagram.nodes[2].text",
                "text": "COIN",
                "element_id": _surface_meta[3][1],
                "region": _surface_meta[3][2],
                "visible_from_s": 2.5,
                "visible_to_s": 4.0,
                "readings": [_readings[4]],
                "read": True}],
           "ocr_min_conf": 40.0}},
       "flags": [],
       "triage": {"status": "triaged",
                  "film_sha256": _film}}
r = tor.build_report({"shots": [_supp]}, paper_cues,
                     episode=22, film_sha256=_film,
                     inputs=_inputs,
                     rendered_evidence=dict(
                         _ev, film_sha256="b" * 64,
                         triage={"status": "triaged",
                                 "film_sha256": "b" * 64}))
check("rendered evidence wrong film hash INCOMPLETE",
      r["verdict"] == "INCOMPLETE"
      and r["stage"] == "preflight", str(r))
r = tor.build_report({"shots": [_supp]}, paper_cues,
                     episode=22, film_sha256=_film,
                     inputs=_inputs,
                     rendered_evidence=dict(_ev, shots={}))
check("rendered evidence missing diagram shot INCOMPLETE",
      r["verdict"] == "INCOMPLETE"
      and r["stage"] == "preflight", str(r))
r = tor.build_report({"shots": [_supp]}, paper_cues,
                     episode=22, film_sha256=_film,
                     inputs=_inputs,
                     rendered_evidence=dict(
                         _ev, inputs={
                             "shotlist_sha256": "0" * 64,
                             "manifest_sha256": "m" * 64}))
check("rendered evidence shotlist hash mismatch INCOMPLETE",
      r["verdict"] == "INCOMPLETE", str(r))
r = tor.build_report({"shots": [_supp]}, paper_cues,
                     episode=22, film_sha256=_film,
                     inputs=_inputs, rendered_evidence=_ev)
check("complete rendered evidence PASSes final (ep22)",
      r["verdict"] == "PASS" and r["stage"] == "final"
      and r["rendered_evidence"]["valid"]
      and r["rendered_evidence"]["covered_diagram_shots"]
      == ["E22_01"], str(r))
# CR PR #8 review 6430401364 (Major): painted text
# tokenisation discards must not be exempted. A
# valueText "9" tokenised to nothing, so the consumer
# skipped the unread surface and the readable title/
# nodes carried final PASS; "$116.8B" and "$116.8M"
# both tokenised to 116.8, so the wrong magnitude
# certified. Both tokenizers preserve single figures
# and magnitude/unit tokens, and an unread "9" beside
# read surfaces is INCOMPLETE.
import unexpected_text_scan as _uts_tok  # noqa: E402
check("single figure and magnitude letters survive "
      "both tokenizers, B != M",
      _uts_tok.tokens("9") == {"9"}
      and set(tor._surface_tokens("9")) == {"9"}
      and _uts_tok.tokens("$116.8B")
      != _uts_tok.tokens("$116.8M")
      and "B" in _uts_tok.tokens("$116.8B")
      and "M" in set(tor._surface_tokens("$116.8M"))
      and set(tor._surface_tokens("$116.8B"))
      == _uts_tok.tokens("$116.8B"),
      f"uts9={_uts_tok.tokens('9')} "
      f"tor9={tor._surface_tokens('9')} "
      f"B={_uts_tok.tokens('$116.8B')} "
      f"M={_uts_tok.tokens('$116.8M')}")
import copy as _copy_tok  # noqa: E402
_val_shot = _copy_tok.deepcopy(_supp)
_val_shot["props"]["diagram"]["nodes"][0][
    "valueText"] = "9"
_val_ev = _copy_tok.deepcopy(_ev)
_val_ev["shots"]["E22_01"]["diagram_surfaces"].append({
    "surface": "diagram.nodes[0].valueText",
    "text": "9",
    "element_id": "E22_01:diagram-node-0-value",
    "region": {"x": 80, "y": 320, "w": 120, "h": 60},
    "visible_from_s": 0.5, "visible_to_s": 4.0,
    "readings": [], "read": False})
r = tor.build_report({"shots": [_val_shot]}, paper_cues,
                     episode=22, film_sha256=_film,
                     inputs=_inputs,
                     rendered_evidence=_val_ev)
check("unread valueText 9 beside read surfaces "
      "INCOMPLETE, never final PASS",
      r["verdict"] == "INCOMPLETE"
      and r["stage"] == "preflight"
      and any("valueText" in p for p in
              r["rendered_evidence"]["problems"]),
      str(r["rendered_evidence"]["problems"]))
# CR PR #8 majors: missing input bindings and empty /
# incomplete / alias-only coverage are INCOMPLETE, never
# rendered proof (stale stills, unreadable diagram text).
for _name, _bad_ev in (
        ("missing shotlist binding",
         dict(_ev, inputs={"manifest_sha256": "m" * 64})),
        ("missing manifest binding",
         dict(_ev, inputs={"shotlist_sha256": "s" * 64})),
        ("no input bindings", dict(_ev, inputs={})),
        ("empty OCR record words_read=0",
         dict(_ev, shots={"E22_01": {"words_read": 0,
                                     "flags": []}})),
        ("scan_incomplete record",
         dict(_ev, shots={"E22_01": {
             "scan_incomplete": "tesseract could not run"}})),
        ("skipped record",
         dict(_ev, shots={"E22_01": {"skipped": "document"}})),
        ("alias-only coverage, no measurements",
         dict(_ev, shots={},
              covered_shot_ids=["E22_01"],
              shots_scanned=["E22_01"])),
        ("bare shot-id list coverage",
         dict(_ev, shots=["E22_01"])),
        # CR PR #8 (review 6425046859): words_read counts
        # low-confidence tokens the scanner discarded
        # from flags. A confidence-3 token alone
        # (words_read=1, flags=[], triaged) is unreadable
        # diagram text — INCOMPLETE, never coverage.
        ("low-confidence token only, words_read=1",
         dict(_ev, shots={"E22_01": {
             "words_read": 1, "flags": [],
             "usable_words_read": 0,
             "usable_readings": [],
             "ocr_min_conf": 40.0}})),
        ("usable reading below scanner threshold",
         dict(_ev, shots={"E22_01": {
             "words_read": 1, "flags": [],
             "usable_words_read": 1,
             "usable_readings": [
                 {"word": "DEAL", "conf": 3.0}],
             "ocr_min_conf": 3.0}})),
        ("words_read with no usable readings recorded",
         dict(_ev, shots={"E22_01": {"words_read": 5,
                                     "flags": []}})),
        # Unverified stills beside a declared film hash
        # certify nothing, however clean they read.
        ("no film binding for judged stills",
         {k: v for k, v in _ev.items()
          if k != "film_binding"}),
        ("film binding verified=false",
         dict(_ev, film_binding={
             "verified": False, "method": None,
             "problems": ["unverified stills"]}))):
    r = tor.build_report({"shots": [_supp]}, paper_cues,
                         episode=22, film_sha256=_film,
                         inputs=_inputs,
                         rendered_evidence=_bad_ev)
    check(f"rendered evidence {_name} INCOMPLETE",
          r["verdict"] == "INCOMPLETE"
          and r["stage"] == "preflight"
          and not r["rendered_evidence"]["valid"], str(r))
# CR PR #8 review 6426069946 bad cases: incomplete scan
# with empty flags, custom detection policy, pack-only
# binding, caption-only readings, out-of-interval reads.
import copy as _copy  # noqa: E402
for _name, _mut in (
        ("incomplete scan, empty flags, triaged",
         lambda e: e.update(
             scan_status="incomplete",
             scan_complete=False,
             incomplete_shots=["E22_09"])),
        ("no terminal scan outcome recorded",
         lambda e: (e.pop("scan_status"),
                    e.pop("scan_complete"))),
        ("OCR failure on a non-diagram shot",
         lambda e: e["shots"].update(
             {"E22_09": {"scan_incomplete":
                         "tesseract exited 1"}})),
        ("custom min-conf detection policy",
         lambda e: e.update(detection_policy={
             "min_conf": 80.0, "min_len": 4,
             "fixed": False, "certifying": False})),
        ("diagnostic (non-certifying) policy",
         lambda e: e["detection_policy"].update(
             certifying=False)),
        ("pack-only film binding",
         lambda e: e.update(film_binding={
             "verified": True, "method": "stills-pack",
             "problems": []})),
        ("no OCR frames recorded",
         lambda e: e.update(ocr_frames_scanned=0)),
        ("empty flags but no triage verdict",
         lambda e: e.pop("triage")),
        # A readable caption (THE DEAL) beside a missing
        # diagram: title tokens read, node surfaces not.
        ("caption-only readings, diagram missing",
         lambda e: e["shots"]["E22_01"].update(
             diagram_surfaces=e["shots"]["E22_01"]
             ["diagram_surfaces"][:1])),
        # Node read before its visible interval opens.
        ("node read before its visible interval",
         lambda e: e["shots"]["E22_01"]
         ["diagram_surfaces"][3].update(readings=[
             {"word": "COIN", "conf": 91.0,
              "timestamp_s": 0.2,
              "surface": "diagram.nodes[2].text",
              "element_id": _surface_meta[3][1],
              "region": _surface_meta[3][2]}])),
        # Surface claim with no matching per-frame
        # surface-region read.
        ("surface claim absent from frame readings",
         lambda e: e["shots"]["E22_01"].update(
             frames=[dict(
                 e["shots"]["E22_01"]["frames"][0],
                 surface_readings=[])])),
        # CR PR #8 review 6429625073: every word read
        # only in the title/caption region — node claims
        # beside it certify nothing.
        ("caption-region readings certify no node",
         lambda e: e["shots"]["E22_01"]["frames"][0]
         .update(surface_readings=[
             dict(r, surface="diagram.title",
                  element_id=_surface_meta[0][1],
                  region=_surface_meta[0][2])
             for r in e["shots"]["E22_01"]["frames"][0]
             ["surface_readings"]]))):
    _bad = _copy.deepcopy(_ev)
    _mut(_bad)
    r = tor.build_report({"shots": [_supp]}, paper_cues,
                         episode=22, film_sha256=_film,
                         inputs=_inputs,
                         rendered_evidence=_bad)
    check(f"rendered evidence {_name} INCOMPLETE",
          r["verdict"] == "INCOMPLETE"
          and r["stage"] == "preflight"
          and not r["rendered_evidence"]["valid"],
          str(r["rendered_evidence"]["problems"]))
# Episodes <=21 grandfathered: sealed E21 shape (film
# hash, no rendered-evidence field) stays final PASS.
r = tor.build_report(good, cues, episode=21,
                     film_sha256=_film)
check("ep21 film PASS grandfathered final, no evidence",
      r["verdict"] == "PASS" and r["stage"] == "final"
      and not r["rendered_evidence"]["required"], str(r))
# Rendered-film fixture (CR PR #8): the shape cases
# above prove validation logic only. Here diagram
# title/node text is rendered into a frame, encoded as
# a real mp4 film, and read back through the real
# unexpected_text_scan CLI with --film: the scanner
# extracts the judged frames from the film itself, so
# the stills-map deliberately points at the OPPOSITE
# image (blank map beside a text film; text map beside
# a blank film) — coverage must follow the film, never
# the supplied stills. The blank film scans clean of
# flags but reads no diagram surface, so the verdict
# stays INCOMPLETE. Both sides judge the SAME shotlist
# file (CR PR #8 additional minor): the diagram shot is
# written once and loaded back for build_report, so the
# scanner/report input hashes bind the same input.
import hashlib  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path as _Path  # noqa: E402

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

_SCANNER = str(_Path(__file__).resolve().parent
               / "unexpected_text_scan.py")


def _font(size=72):
    try:
        return ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/"
            "DejaVuSans-Bold.ttf", size)
    except OSError:
        return ImageFont.load_default(size=size)


def _render_frame(path, lines):
    img = Image.new("RGB", (1280, 720), (196, 188, 170))
    d = ImageDraw.Draw(img)
    y = 90
    for line in lines:
        d.text((90, y), line, fill=(30, 28, 24),
               font=_font())
        y += 130
    img.save(path)


def _encode(still, film, seconds=2):
    enc = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-loop", "1",
         "-framerate", "30", "-i", str(still),
         "-t", str(seconds), "-c:v", "libx264",
         "-pix_fmt", "yuv420p", str(film)],
        capture_output=True, text=True)
    assert enc.returncode == 0, enc.stderr[-300:]
    return hashlib.sha256(film.read_bytes()).hexdigest()


def _write_docs(td, manifest, shotlist, pool):
    paths = {}
    for name, doc in (("manifest", manifest),
                      ("shotlist", shotlist),
                      ("pool", pool)):
        p = td / f"{name}.json"
        p.write_text(json.dumps(doc))
        paths[name] = p
    return paths


def _inputs(paths):
    return {
        "shotlist_sha256": hashlib.sha256(
            paths["shotlist"].read_bytes()).hexdigest(),
        "manifest_sha256": hashlib.sha256(
            paths["manifest"].read_bytes()).hexdigest()}


# The one diagram shot both sides judge: title + 3
# nodes, steps inside the 2 s film so every surface is
# visible at the mid/final probes.
_film_shot = {
    "shot_id": "E22_01", "template": "KineticStatement",
    "asset_id": "a1", "start": 0.0, "end": 2.0,
    "duration_s": 2.0,
    "narration": {"cue_ids": ["C1"]},
    "props": {
        "statement": {"text": "NOW LOOK AT THE PAPER"},
        "caption": {"text": "THE DEAL"},
        "diagram": {"layout": "chain", "title": "THE DEAL",
                    "nodes": [{"text": t} for t in
                              ("TREASURY", "BANKS",
                               "COIN")],
                    "steps": [0.2, 0.5, 0.8]}}}


def _scan_evidence(td, film_still, map_still):
    film = td / "film.mp4"
    film_sha = _encode(film_still, film)
    # Manifest elements in layout.mjs hero-diagram shape:
    # each surface's own element + bbox, matching where
    # _render_frame paints the lines (y 90/220/350), so
    # region OCR measures each surface separately.
    manifest = {"env": {"fps": 30, "width": 1280,
                        "height": 720},
                "shots": [{
                    "shot_id": "E22_01",
                    "template": "KineticStatement",
                    "elements": [
                        {"id": "E22_01:diagram-title",
                         "kind": "text",
                         "role": "diagram-title",
                         "text": "THE DEAL",
                         "bbox": {"x": 80, "y": 80,
                                  "w": 500, "h": 110}},
                        {"id": "E22_01:diagram-node-0-title",
                         "kind": "text",
                         "role": "diagram-node-title",
                         "parent": "E22_01:diagram-node-0",
                         "text": "TREASURY",
                         "bbox": {"x": 80, "y": 210,
                                  "w": 600, "h": 110}},
                        {"id": "E22_01:diagram-node-1-title",
                         "kind": "text",
                         "role": "diagram-node-title",
                         "parent": "E22_01:diagram-node-1",
                         "text": "BANKS",
                         "bbox": {"x": 80, "y": 340,
                                  "w": 290, "h": 110}},
                        {"id": "E22_01:diagram-node-2-title",
                         "kind": "text",
                         "role": "diagram-node-title",
                         "parent": "E22_01:diagram-node-2",
                         "text": "COIN",
                         "bbox": {"x": 390, "y": 340,
                                  "w": 220, "h": 110}}]}]}
    shotlist = {"episode": "E22", "shots": [_film_shot]}
    pool = {"assets": {"a1": {
        "content_class": "photograph", "file": "a1.png",
        "identity_as_read": "", "credit": "",
        "narration_line": ""}}}
    paths = _write_docs(td, manifest, shotlist, pool)
    smap = td / "map.json"
    # Explicit moments (start/mid/final probes of the
    # 2 s shot): a still with no recognized moment now
    # fails the film scan INCOMPLETE (review 6432180098).
    smap.write_text(json.dumps(
        {"E22_01": [{"path": str(map_still),
                     "timestamp_s": t}
                    for t in (0.4, 1.0, 1.567)]}))
    triage = td / "triage.json"
    triage.write_text(json.dumps(
        {"film_sha256": film_sha, "entries": []}))
    out = td / "scan-report.json"
    r = subprocess.run(
        [sys.executable, _SCANNER,
         "--manifest", str(paths["manifest"]),
         "--shotlist", str(paths["shotlist"]),
         "--pool", str(paths["pool"]),
         "--stills-map", str(smap),
         "--require-triage", "--triage", str(triage),
         "--film", str(film), "--out", str(out)],
        capture_output=True, text=True)
    evidence = json.loads(out.read_text()) \
        if out.exists() else {}
    # Same shotlist file on the report side.
    judged = json.loads(
        paths["shotlist"].read_text())["shots"]
    return r, evidence, _inputs(paths), film_sha, judged


with tempfile.TemporaryDirectory() as _td:
    _td = _Path(_td)
    _frame = _td / "frame.png"
    _render_frame(_frame, ["THE DEAL", "TREASURY",
                           "BANKS COIN"])
    _blank = _td / "blank.png"
    _render_frame(_blank, [])
    # Text film, blank stills-map: judged frames come
    # from the film, so coverage is measured anyway.
    _r, _evidence, _real_inputs, _film_sha, _judged = \
        _scan_evidence(_td, _frame, _blank)
    _surfaces = _evidence["shots"]["E22_01"][
        "diagram_surfaces"]
    check("film-extracted diagram frames scan triaged, "
          "complete, fixed policy, surfaces read",
          _r.returncode == 0
          and _evidence.get("triage", {}).get("status")
          == "triaged"
          and _evidence.get("scan_status") == "complete"
          and _evidence.get("scan_complete") is True
          and _evidence.get("detection_policy") == {
              "min_conf": 40.0, "min_len": 4,
              "fixed": True, "certifying": True}
          and _evidence.get("ocr_frames_scanned") == 3
          and "OCR frames: 3" in _r.stdout
          and all(s["read"] for s in _surfaces)
          and _evidence["inputs"] == _real_inputs
          and _evidence.get("film_sha256") == _film_sha
          and _evidence.get("film_binding") == {
              "verified": True,
              "method": "film-extracted-frames",
              "problems": []},
          _r.stdout[-300:] + _r.stderr[-200:]
          + str(_evidence)[:400])
    r = tor.build_report({"shots": _judged}, paper_cues,
                         episode=22, film_sha256=_film_sha,
                         inputs=_real_inputs,
                         rendered_evidence=_evidence)
    check("scan of film-extracted diagram frames earns "
          "final PASS (same shotlist both sides)",
          r["verdict"] == "PASS" and r["stage"] == "final"
          and r["rendered_evidence"]["valid"]
          and r["rendered_evidence"]
          ["covered_diagram_shots"] == ["E22_01"], str(r))
    # Blank film, text stills-map: the old clean still
    # must not certify the new film — no diagram surface
    # is read from the film itself.
    _r, _evidence, _real_inputs, _film_sha, _judged = \
        _scan_evidence(_td, _blank, _frame)
    check("blank film reads no diagram surface, "
          "no flags, despite text stills-map",
          _evidence["shots"]["E22_01"]
          ["usable_words_read"] == 0
          and _evidence["flags"] == []
          and not any(s["read"] for s in
                      _evidence["shots"]["E22_01"]
                      ["diagram_surfaces"]),
          _r.stdout[-300:] + str(_evidence)[:300])
    # CR PR #8 review 6430044715: the certifying scan
    # itself fails incomplete over unread surfaces —
    # scan_status=complete / exit 0 let final_gates PASS
    # a film whose diagram text was never read.
    check("certifying scan over unread diagram surfaces "
          "is incomplete, exit 3, never complete",
          _r.returncode == 3
          and _evidence.get("scan_status") == "incomplete"
          and _evidence.get("scan_complete") is False
          and _evidence.get("incomplete_shots")
          == ["E22_01"]
          and "scan_incomplete" in _evidence["shots"]
          ["E22_01"]
          and _evidence["shots"]["E22_01"]
          ["unread_diagram_surfaces"],
          _r.stdout[-300:] + str(_evidence)[:300])
    r = tor.build_report({"shots": _judged}, paper_cues,
                         episode=22, film_sha256=_film_sha,
                         inputs=_real_inputs,
                         rendered_evidence=_evidence)
    check("missing/unreadable diagram text INCOMPLETE, "
          "never final PASS",
          r["verdict"] == "INCOMPLETE"
          and r["stage"] == "preflight"
          and not r["rendered_evidence"]["valid"], str(r))
    # CR PR #8 review 6429625073: BANKS painted only as
    # a caption at the frame bottom, its node region
    # blank — full-frame OCR reads BANKS, but the node
    # surface stays unread and the verdict INCOMPLETE.
    _caption = _td / "caption.png"
    _img = Image.new("RGB", (1280, 720), (196, 188, 170))
    _d = ImageDraw.Draw(_img)
    for _y, _line in ((90, "THE DEAL"),
                      (220, "TREASURY"),
                      (350, "COIN"),
                      (600, "BANKS")):
        _x = 394 if _line == "COIN" else 90
        _d.text((_x, _y), _line, fill=(30, 28, 24),
                font=_font())
    _img.save(_caption)
    _r, _evidence, _real_inputs, _film_sha, _judged = \
        _scan_evidence(_td, _caption, _blank)
    _surfaces = {s["surface"]: s for s in
                 _evidence["shots"]["E22_01"]
                 ["diagram_surfaces"]}
    check("caption BANKS does not certify missing "
          "BANKS node region",
          _surfaces["diagram.nodes[1].text"]["read"]
          is False
          and _surfaces["diagram.title"]["read"]
          and _surfaces["diagram.nodes[0].text"]["read"]
          and _surfaces["diagram.nodes[2].text"]["read"]
          and any(r["word"] == "BANKS" for r in
                  _evidence["shots"]["E22_01"]
                  ["usable_readings"]),
          _r.stdout[-300:] + str(_surfaces)[:500])
    check("one unread node surface fails the certifying "
          "scan incomplete, naming that surface",
          _r.returncode == 3
          and _evidence.get("scan_status") == "incomplete"
          and _evidence["shots"]["E22_01"]
          ["unread_diagram_surfaces"]
          == ["diagram.nodes[1].text"],
          _r.stdout[-300:] + str(_evidence)[:300])
    r = tor.build_report({"shots": _judged}, paper_cues,
                         episode=22, film_sha256=_film_sha,
                         inputs=_real_inputs,
                         rendered_evidence=_evidence)
    check("caption-only node word INCOMPLETE, never "
          "final PASS",
          r["verdict"] == "INCOMPLETE"
          and r["stage"] == "preflight", str(r))

# --- Scanner bad cases (CR PR #8 review 6426069946) ---
sys.path.insert(0, str(_Path(__file__).resolve().parent))
import unexpected_text_scan as _uts  # noqa: E402


def _plain_docs(td, shot_extra=None, elements=None):
    shot = {"shot_id": "S1", "template": "NumberCard",
            "asset_id": "a1", "start": 0.0, "end": 4.0,
            "duration_s": 4.0}
    if shot_extra:
        shot.update(shot_extra)
    manifest = {"env": {"fps": 30, "width": 1280,
                        "height": 720},
                "shots": [{"shot_id": "S1",
                           "template": shot["template"],
                           "elements": elements or [
                               {"id": "t", "kind": "text",
                                "text": "REGISTERED"}]}]}
    pool = {"assets": {"a1": {
        "content_class": "photograph", "file": "a1.png",
        "identity_as_read": "", "credit": "",
        "narration_line": ""}}}
    return _write_docs(td, manifest,
                       {"shots": [shot]}, pool), shot


def _run_scanner(paths, smap, extra):
    out = _Path(smap).parent / "scan-out.json"
    r = subprocess.run(
        [sys.executable, _SCANNER,
         "--manifest", str(paths["manifest"]),
         "--shotlist", str(paths["shotlist"]),
         "--pool", str(paths["pool"]),
         "--stills-map", str(smap), "--out", str(out),
         *extra], capture_output=True, text=True)
    rep = json.loads(out.read_text()) \
        if out.exists() else {}
    return r, rep


with tempfile.TemporaryDirectory() as _td:
    _td = _Path(_td)
    _paths, _shot = _plain_docs(_td)
    _clean = _td / "clean.png"
    _render_frame(_clean, ["REGISTERED"])
    _stray = _td / "stray.png"
    _render_frame(_stray, ["HOUSEKEEPING", "REGISTERED"])
    _film = _td / "film.mp4"
    _sha = _encode(_stray, _film, seconds=4)
    _triage = _td / "triage.json"
    _triage.write_text(json.dumps(
        {"film_sha256": _sha, "entries": []}))
    _smap = _td / "map.json"

    # Fixed policy: certifying at --min-conf 80 BLOCKS
    # before OCR; the artifact says why.
    _smap.write_text(json.dumps({"S1": [str(_clean)]}))
    _r, _rep = _run_scanner(_paths, _smap, [
        "--require-triage", "--triage", str(_triage),
        "--film", str(_film), "--min-conf", "80"])
    check("certifying scan at custom min-conf BLOCKS",
          _r.returncode == 4
          and _rep.get("scan_status") == "blocked"
          and _rep.get("detection_policy", {}).get(
              "certifying") is False
          and _rep.get("ocr_frames_scanned") == 0
          and "film_sha256" not in _rep,
          _r.stdout[-300:] + str(_rep)[:300])
    # The same custom threshold stays available as a
    # diagnostic scan, recorded non-certifying.
    _r, _rep = _run_scanner(_paths, _smap,
                            ["--min-conf", "80"])
    check("custom min-conf diagnostic scan runs, "
          "recorded non-certifying",
          _r.returncode == 0
          and _rep.get("scan_status") == "complete"
          and _rep["detection_policy"]["certifying"]
          is False
          and _rep["film_binding"]["verified"] is False,
          _r.stdout[-300:] + str(_rep)[:300])

    # Forged pack: correct film digest, clean still
    # hashes — pack-only certification BLOCKS and
    # certifies nothing; with --film the judged frames
    # come from the film and its HOUSEKEEPING flags.
    _pack = {"tool": "build_stills_pack.py",
             "inputs": {
                 "film_sha256": _sha,
                 "shotlist_sha256": _inputs(_paths)[
                     "shotlist_sha256"],
                 "manifest_sha256": _inputs(_paths)[
                     "manifest_sha256"]},
             "shots_detail": [{
                 "shot_id": "S1",
                 "stills": [_clean.name],
                 "stills_sha256": {
                     _clean.name: hashlib.sha256(
                         _clean.read_bytes())
                     .hexdigest()},
                 "probes": [{
                     "label": "mid", "file": _clean.name,
                     "timestamp_s": 2.0,
                     "frame_in_shot": 60}]}]}
    _pack_path = _td / "pack.json"
    _pack_path.write_text(json.dumps(_pack))
    _r, _rep = _run_scanner(_paths, _smap, [
        "--require-triage", "--triage", str(_triage),
        "--film-sha256", _sha,
        "--stills-pack", str(_pack_path)])
    check("forged pack with correct digest cannot "
          "certify (pack-only BLOCKS)",
          _r.returncode == 4
          and _rep["film_binding"]["verified"] is False
          and _rep["film_binding"]["method"]
          == "stills-pack-preflight"
          and "film_sha256" not in _rep
          and _rep.get("scan_status") == "blocked",
          _r.stdout[-300:] + str(_rep)[:300])
    _r, _rep = _run_scanner(_paths, _smap, [
        "--stills-pack", str(_pack_path)])
    check("pack-only diagnostic scan is preflight, "
          "no film hash recorded",
          _r.returncode == 0
          and _rep["film_binding"]["preflight_only"]
          is True
          and "film_sha256" not in _rep,
          _r.stdout[-300:] + str(_rep)[:300])
    _r, _rep = _run_scanner(_paths, _smap, [
        "--require-triage", "--triage", str(_triage),
        "--film", str(_film),
        "--stills-pack", str(_pack_path)])
    check("pack + film judges film frames at pack "
          "moment; film text flags",
          _r.returncode == 4
          and "FLAG S1: HOUSEKEEPING" in _r.stdout
          and _rep["film_binding"]["verified"] is True
          and _rep["film_binding"]["method"]
          == "film-extracted-frames"
          and _rep.get("ocr_frames_scanned") == 1
          and _rep["shots"]["S1"]["frames"][0][
              "source"] == "pack-probe-coordinates"
          and _rep["shots"]["S1"]["frames"][0][
              "timestamp_s"] == 2.0,
          _r.stdout[-300:] + str(_rep)[:300])

    # Incomplete scan artifact: one good still, one
    # corrupt still (diagnostic) — exit 3 and the
    # artifact records scan_status incomplete, so a
    # JSON consumer cannot read its flags as clean.
    _corrupt = _td / "corrupt.png"
    _corrupt.write_bytes(b"not a png")
    _paths2, _ = _plain_docs(_td)
    _man = json.loads(_paths2["manifest"].read_text())
    _man["shots"].append(
        {"shot_id": "S2", "template": "NumberCard",
         "elements": [{"id": "t", "kind": "text",
                       "text": "REGISTERED"}]})
    _paths2["manifest"].write_text(json.dumps(_man))
    _sl = json.loads(_paths2["shotlist"].read_text())
    _sl["shots"].append(
        {"shot_id": "S2", "template": "NumberCard",
         "asset_id": "a1", "start": 4.0, "end": 8.0,
         "duration_s": 4.0})
    _paths2["shotlist"].write_text(json.dumps(_sl))
    _smap.write_text(json.dumps(
        {"S1": [str(_clean)], "S2": [str(_corrupt)]}))
    _r, _rep = _run_scanner(_paths2, _smap, [])
    check("OCR failure records incomplete terminal "
          "outcome in artifact",
          _r.returncode == 3
          and _rep.get("scan_status") == "incomplete"
          and _rep.get("scan_complete") is False
          and _rep.get("incomplete_shots") == ["S2"]
          and "scan_incomplete" in _rep["shots"]["S2"],
          _r.stdout[-300:] + str(_rep)[:300])

    # Coordinate preservation: a transient overlay
    # readable only at t=1.0-1.4s. The supplied moment
    # (explicit timestamp) judges it; probe moments
    # (0.4 / 2.0 / 3.567) would miss it, and an
    # unlabelled still with no moment fails closed
    # instead of substituting them (below).
    _blank4 = _td / "blank4.png"
    _render_frame(_blank4, ["REGISTERED"])
    _over = _td / "over.png"
    _render_frame(_over, ["REGISTERED", "TRANSIENTWORD"])
    _segs = []
    for _i, (_still, _dur) in enumerate(
            ((_blank4, 1.0), (_over, 0.4),
             (_blank4, 2.6))):
        _seg = _td / f"seg{_i}.mp4"
        _encode(_still, _seg, seconds=_dur)
        _segs.append(_seg)
    _list = _td / "segs.txt"
    _list.write_text("".join(
        f"file '{s}'\n" for s in _segs))
    _tfilm = _td / "transient.mp4"
    _enc = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "concat",
         "-safe", "0", "-i", str(_list), "-c", "copy",
         str(_tfilm)], capture_output=True, text=True)
    assert _enc.returncode == 0, _enc.stderr[-300:]
    _tsha = hashlib.sha256(
        _tfilm.read_bytes()).hexdigest()
    _ttriage = _td / "ttriage.json"
    _ttriage.write_text(json.dumps(
        {"film_sha256": _tsha, "entries": []}))
    _smap.write_text(json.dumps({"S1": [{
        "path": str(_clean), "timestamp_s": 1.2}]}))
    _r, _rep = _run_scanner(_paths, _smap, [
        "--require-triage", "--triage", str(_ttriage),
        "--film", str(_tfilm)])
    check("supplied moment governs: transient overlay "
          "at supplied timestamp flags, 1 frame OCR'd",
          _r.returncode == 4
          and "FLAG S1: TRANSIENTWORD" in _r.stdout
          and _rep.get("ocr_frames_scanned") == 1
          and "OCR frames: 1" in _r.stdout
          and _rep["shots"]["S1"]["frames"][0][
              "source"]
          == "supplied-still-coordinates",
          _r.stdout[-300:] + str(_rep)[:300])
    _smap.write_text(json.dumps({"S1": [str(_clean)]}))
    _r, _rep = _run_scanner(_paths, _smap, [
        "--require-triage", "--triage", str(_ttriage),
        "--film", str(_tfilm)])
    # CR PR #8 review 6432180098: no supplied moment
    # fails closed INCOMPLETE naming the shot — the
    # selected moment was not inspected, so no clean
    # scan on substituted probes.
    check("no supplied moment: INCOMPLETE naming shot, "
          "no substituted probes",
          _r.returncode == 3
          and "SCAN INCOMPLETE" in _r.stdout
          and "S1" in _r.stdout
          and "no recognized moment" in _r.stdout
          and _rep.get("scan_status") == "incomplete"
          and _rep.get("scan_complete") is False,
          _r.stdout[-300:] + str(_rep)[:300])
    # Labelled still: only the mid moment is judged.
    _mid = _td / "S1__mid.png"
    _mid.write_bytes(_clean.read_bytes())
    _smap.write_text(json.dumps({"S1": [str(_mid)]}))
    _r, _rep = _run_scanner(_paths, _smap, [
        "--require-triage", "--triage", str(_ttriage),
        "--film", str(_tfilm)])
    check("labelled still judges only its labelled "
          "moment on the film",
          _r.returncode == 0
          and _rep.get("ocr_frames_scanned") == 1
          and _rep["shots"]["S1"]["frames"][0][
              "timestamp_s"] == 2.0,
          _r.stdout[-300:] + str(_rep)[:300])
    # CR PR #8 review 6429625073: a pack probe matching
    # the supplied still must not discard its explicit
    # timestamp — the transient overlay at 1.2 s is
    # judged beside the pack's 2.0 s probe.
    _tpack = {"tool": "build_stills_pack.py",
              "inputs": {
                  "film_sha256": _tsha,
                  "shotlist_sha256": _inputs(_paths)[
                      "shotlist_sha256"],
                  "manifest_sha256": _inputs(_paths)[
                      "manifest_sha256"]},
              "shots_detail": [{
                  "shot_id": "S1",
                  "stills": [_clean.name],
                  "stills_sha256": {
                      _clean.name: hashlib.sha256(
                          _clean.read_bytes())
                      .hexdigest()},
                  "probes": [{
                      "label": "mid",
                      "file": _clean.name,
                      "timestamp_s": 2.0,
                      "frame_in_shot": 60}]}]}
    _tpack_path = _td / "tpack.json"
    _tpack_path.write_text(json.dumps(_tpack))
    # The supplied still hashes to the pack still (same
    # bytes, other name) and carries the explicit moment.
    _supplied = _td / "supplied.png"
    _supplied.write_bytes(_clean.read_bytes())
    _smap.write_text(json.dumps({"S1": [{
        "path": str(_supplied), "timestamp_s": 1.2}]}))
    _r, _rep = _run_scanner(_paths, _smap, [
        "--require-triage", "--triage", str(_ttriage),
        "--film", str(_tfilm),
        "--stills-pack", str(_tpack_path)])
    check("explicit moment kept beside pack probe: "
          "transient overlay flags, both frames judged",
          _r.returncode == 4
          and "FLAG S1: TRANSIENTWORD" in _r.stdout
          and _rep.get("ocr_frames_scanned") == 2
          and sorted(fr["timestamp_s"] for fr in
                     _rep["shots"]["S1"]["frames"])
          == [1.2, 2.0],
          _r.stdout[-300:] + str(_rep)[:300])
    # CR PR #8 review 6430401364 (architecture minor):
    # the same explicit moment on a DIFFERENT file
    # whose name carries the pack probe's label
    # (S1__mid.png vs the pack's clean.png "mid") must
    # not drop the separately selected pack-bound
    # moment — label matching is only for unnamed
    # pack probes; explicit numeric coordinates
    # override their own matching still.
    _smap.write_text(json.dumps({"S1": [{
        "path": str(_mid), "timestamp_s": 1.2}]}))
    _r, _rep = _run_scanner(_paths, _smap, [
        "--require-triage", "--triage", str(_triage),
        "--film", str(_tfilm),
        "--stills-pack", str(_tpack_path)])
    check("named pack probe kept beside same-label "
          "explicit still of another file: both "
          "moments judged",
          _r.returncode == 4
          and "FLAG S1: TRANSIENTWORD" in _r.stdout
          and _rep.get("ocr_frames_scanned") == 2
          and sorted(fr["timestamp_s"] for fr in
                     _rep["shots"]["S1"]["frames"])
          == [1.2, 2.0],
          _r.stdout[-300:] + str(_rep)[:300])
    _merged = _uts._merge_coordinates(
        {"S1": [{"label": "mid", "file": None,
                 "timestamp_s": 2.0},
                {"label": "final",
                 "file": "pack-final.png",
                 "timestamp_s": 3.0}]},
        {"S1": [{"label": "mid", "file": "other.png",
                 "timestamp_s": 1.2},
                {"label": "final",
                 "file": "pack-final.png",
                 "timestamp_s": 2.8}]})
    check("merge: unnamed pack probe yields to "
          "same-label explicit, named pack probe "
          "yields only to its own file",
          sorted(e["timestamp_s"]
                 for e in _merged["S1"]) == [1.2, 2.8],
          str(_merged))
    # CR PR #8 review 6431424242 (architecture): a
    # label-only still-map entry for the SAME file must
    # not replace the pack's exact recorded coordinate —
    # the label can name a different moment than the
    # verified still, and dropping the pack probe left
    # that frame unchecked. Both moments survive (the
    # extractor deduplicates identical frames); only an
    # explicit numeric coordinate overrides its own file.
    _merged_label = _uts._merge_coordinates(
        {"S1": [{"label": "final",
                 "file": "pack-final.png",
                 "timestamp_s": 3.0}]},
        {"S1": [{"label": "mid",
                 "file": "pack-final.png",
                 "timestamp_s": None,
                 "frame_in_shot": None}]})
    check("merge: label-only same-file entry keeps the "
          "exact pack coordinate beside it",
          sorted(e["timestamp_s"]
                 for e in _merged_label["S1"]
                 if e.get("timestamp_s") is not None)
          == [3.0]
          and len(_merged_label["S1"]) == 2,
          str(_merged_label))
    # CR PR #8 review 6429625073: a supplied 1.99 s in a
    # 30 fps [0, 2) shot converts to the 2.0 s frame —
    # outside the shot, refused; the last frame 59/30
    # stays accepted.
    _shot2 = {"S1": {"shot_id": "S1", "start": 0.0,
                     "end": 2.0, "duration_s": 2.0}}
    _man2 = {"env": {"fps": 30, "width": 1280,
                     "height": 720}, "shots": []}
    try:
        _uts._extract_film_frames(
            _tfilm, _man2, _shot2, ["S1"], _td,
            coordinates={"S1": [{
                "label": "supplied",
                "timestamp_s": 1.99}]})
        _converted = "accepted"
    except ValueError as _exc:
        _converted = str(_exc)
    _last = _uts._extract_film_frames(
        _tfilm, _man2, _shot2, ["S1"], _td,
        coordinates={"S1": [{
            "label": "supplied",
            "timestamp_s": 59 / 30}]})
    check("converted coordinate outside shot refused, "
          "last frame accepted",
          "converts to frame 2.000s outside shot"
          in _converted
          and _last["S1"][0]["timestamp_s"] == 59 / 30
          and _last["S1"][0]["frame_in_shot"] == 59,
          _converted + str(_last))

# DocPage diagram rendered-evidence path: node regions
# OCR'd, archival body outside them never flagged;
# blank nodes stay unread however readable the body.
with tempfile.TemporaryDirectory() as _td:
    _td = _Path(_td)
    _doc_shot = {
        "shot_id": "D1", "template": "DocPage",
        "asset_id": "a1", "start": 0.0, "end": 2.0,
        "duration_s": 2.0,
        "narration": {"cue_ids": ["C1"]},
        "props": {"caption": {"text": "THE LEDGER"},
                  "diagram": {
                      "at": 0.1,
                      "nodes": [{"text": "ALPHA"},
                                {"text": "BETA"}],
                      "steps": [0.2, 0.6]}}}
    _elements = [
        {"id": "doc", "kind": "doc", "text": "",
         "bbox": {"x": 0, "y": 0, "w": 1280, "h": 720}},
        {"id": "D1:diagram-node-0",
         "kind": "diagram-node", "text": "ALPHA",
         "bbox": {"x": 80, "y": 80, "w": 420,
                  "h": 110}},
        {"id": "D1:diagram-node-1",
         "kind": "diagram-node", "text": "BETA",
         "bbox": {"x": 700, "y": 80, "w": 420,
                  "h": 110}},
        {"id": "cap", "kind": "text",
         "text": "THE LEDGER"}]
    _manifest = {"env": {"fps": 30, "width": 1280,
                         "height": 720},
                 "shots": [{"shot_id": "D1",
                            "template": "DocPage",
                            "elements": _elements}]}
    _pool = {"assets": {"a1": {
        "content_class": "document", "file": "a1.png",
        "identity_as_read": "", "credit": "",
        "narration_line": ""}}}
    _paths = _write_docs(
        _td, _manifest, {"shots": [_doc_shot]}, _pool)

    def _doc_frame(path, nodes):
        img = Image.new("RGB", (1280, 720),
                        (196, 188, 170))
        d = ImageDraw.Draw(img)
        if nodes:
            d.text((110, 95), "ALPHA", fill=(30, 28, 24),
                   font=_font(64))
            d.text((730, 95), "BETA", fill=(30, 28, 24),
                   font=_font(64))
        # Archival page body, outside the node regions.
        d.text((90, 520), "HOUSEKEEPING",
               fill=(30, 28, 24), font=_font(72))
        img.save(path)

    for _nodes, _want_read, _name in (
            (True, True, "DocPage diagram regions read, "
                         "archival body not flagged"),
            (False, False, "blank DocPage nodes unread "
                           "despite readable body")):
        _still = _td / f"doc-{_nodes}.png"
        _doc_frame(_still, _nodes)
        _film = _td / f"doc-{_nodes}.mp4"
        _sha = _encode(_still, _film)
        _triage = _td / "triage.json"
        _triage.write_text(json.dumps(
            {"film_sha256": _sha, "entries": []}))
        _smap = _td / "map.json"
        _smap.write_text(json.dumps(
            {"D1": [{"path": str(_still),
                     "timestamp_s": t}
                    for t in (0.4, 1.0, 1.567)]}))
        _r, _rep = _run_scanner(_paths, _smap, [
            "--require-triage", "--triage", str(_triage),
            "--film", str(_film)])
        _surfaces = _rep["shots"]["D1"][
            "diagram_surfaces"]
        # Blank nodes: the certifying scan itself is
        # INCOMPLETE (exit 3, review 6430044715), not a
        # complete scan the consumer must reject later.
        check(_name,
              _r.returncode == (0 if _want_read else 3)
              and _rep.get("scan_status") == (
                  "complete" if _want_read
                  else "incomplete")
              and "HOUSEKEEPING" not in _r.stdout
              and _rep["flags"] == []
              and all(s["read"] is _want_read
                      for s in _surfaces),
              _r.stdout[-300:] + str(_rep)[:400])
        _judged = json.loads(
            _paths["shotlist"].read_text())["shots"]
        r = tor.build_report(
            {"shots": _judged}, paper_cues, episode=22,
            film_sha256=_sha, inputs=_inputs(_paths),
            rendered_evidence=_rep)
        check(_name + " — consumer verdict",
              (r["verdict"] == "PASS") is _want_read
              and (r["stage"] == "final") is _want_read,
              str(r["rendered_evidence"]["problems"]))
    # CR PR #8 review 6429625073: DocPage node crops are
    # measured per node, never merged — BETA painted in
    # the archival body does not certify the blank BETA
    # node, while ALPHA in its own node reads.
    _still = _td / "doc-attribution.png"
    _img = Image.new("RGB", (1280, 720), (196, 188, 170))
    _d = ImageDraw.Draw(_img)
    _d.text((110, 95), "ALPHA", fill=(30, 28, 24),
            font=_font(64))
    _d.text((730, 520), "BETA", fill=(30, 28, 24),
            font=_font(64))
    _img.save(_still)
    _film = _td / "doc-attribution.mp4"
    _sha = _encode(_still, _film)
    _triage = _td / "triage.json"
    _triage.write_text(json.dumps(
        {"film_sha256": _sha, "entries": []}))
    _smap = _td / "map.json"
    _smap.write_text(json.dumps(
        {"D1": [{"path": str(_still),
                 "timestamp_s": t}
                for t in (0.4, 1.0, 1.567)]}))
    _r, _rep = _run_scanner(_paths, _smap, [
        "--require-triage", "--triage", str(_triage),
        "--film", str(_film)])
    _surfaces = {s["surface"]: s for s in
                 _rep["shots"]["D1"]["diagram_surfaces"]}
    check("DocPage BETA in body does not certify blank "
          "BETA node; ALPHA node reads",
          _r.returncode == 3
          and _rep.get("scan_status") == "incomplete"
          and _surfaces["diagram.nodes[0].text"]["read"]
          and _surfaces["diagram.nodes[1].text"]["read"]
          is False,
          _r.stdout[-300:] + str(_surfaces)[:400])

# CR PR #8 review 6430401364 (Major): a region-only
# OCR word must reach the flag set. FORGED is read
# inside the BANKS node region at certifying
# confidence but by no whole-frame pass; storing it
# only in surface_readings let a certifying scan
# return clean over a viewer-visible undeclared
# word. Injected at the OCR boundary (scan_still /
# scan_region_words) through the real _run flag loop.
with tempfile.TemporaryDirectory() as _td:
    _td = _Path(_td)
    _rg_shot = {
        "shot_id": "E22_01", "template": "KineticStatement",
        "asset_id": "a1", "start": 0.0, "end": 2.0,
        "duration_s": 2.0,
        "narration": {"cue_ids": ["C1"]},
        "props": {"diagram": {
            "layout": "chain", "title": "THE DEAL",
            "nodes": [{"text": "BANKS"}],
            "steps": [0.5]}}}
    _rg_manifest = {"env": {"fps": 30, "width": 1280,
                            "height": 720},
                    "shots": [{
                        "shot_id": "E22_01",
                        "template": "KineticStatement",
                        "elements": [
                            {"id": "E22_01:diagram-title",
                             "kind": "text",
                             "role": "diagram-title",
                             "text": "THE DEAL",
                             "bbox": {"x": 80, "y": 80,
                                      "w": 500,
                                      "h": 110}},
                            {"id": "E22_01:diagram-node-0-title",
                             "kind": "text",
                             "role": "diagram-node-title",
                             "parent":
                                 "E22_01:diagram-node-0",
                             "text": "BANKS",
                             "bbox": {"x": 80, "y": 210,
                                      "w": 600,
                                      "h": 110}}]}]}
    _rg_pool = {"assets": {"a1": {
        "content_class": "photograph", "file": "a1.png",
        "identity_as_read": "", "credit": "",
        "narration_line": ""}}}
    _rg_paths = _write_docs(
        _td, _rg_manifest, {"shots": [_rg_shot]},
        _rg_pool)
    _rg_still = _td / "still.png"
    _render_frame(_rg_still, ["THE DEAL", "BANKS"])
    _rg_map = _td / "map.json"
    _rg_map.write_text(json.dumps(
        {"E22_01": [str(_rg_still)]}))
    _rg_out = _td / "scan-out.json"
    import types as _types  # noqa: E402
    _rg_args = _types.SimpleNamespace(
        manifest=str(_rg_paths["manifest"]),
        shotlist=str(_rg_paths["shotlist"]),
        pool=str(_rg_paths["pool"]),
        stills_map=str(_rg_map), stills_dir=None,
        out=str(_rg_out), min_conf=40.0, min_len=4,
        triage=None, film_sha256=None, film=None,
        stills_pack=None, require_triage=False,
        assets_dir=None)
    _real_scan_still = _uts.scan_still
    _real_scan_region = _uts.scan_region_words
    try:
        _uts.scan_still = lambda path, min_conf=40.0: {
            "THE": 90.0, "DEAL": 90.0, "BANKS": 90.0}
        _uts.scan_region_words = (
            lambda path, bbox, env_size=None:
            {"BANKS": 90.0, "FORGED": 88.0}
            if bbox["y"] == 210 else
            {"THE": 90.0, "DEAL": 90.0})
        _rg_rc = _uts._run(_rg_args, _td)
    finally:
        _uts.scan_still = _real_scan_still
        _uts.scan_region_words = _real_scan_region
    _rg_rep = json.loads(_rg_out.read_text())
    check("region-only undeclared word FORGED is "
          "flagged for triage, not stored away",
          _rg_rc == 0
          and [f["word"] for f in _rg_rep["flags"]]
          == ["FORGED"]
          and any(r["word"] == "FORGED" for r in
                  _rg_rep["shots"]["E22_01"]
                  ["usable_readings"]),
          str(_rg_rep["flags"]) + str(
              _rg_rep["shots"]["E22_01"])[:300])

# Edge reads grouped by location (unit, injected OCR
# TSV at the ocr_words boundary): same spelling at two
# locations is two occurrences; repeated at one
# location is one occurrence with two crop sightings.
class _FakeRun:
    def __init__(self, stdout):
        self.returncode = 0
        self.stdout = stdout
        self.stderr = ""


def _tsv(word, left, top, conf):
    return ("level\tpage_num\tblock_num\tpar_num\t"
            "line_num\tword_num\tleft\ttop\twidth\t"
            "height\tconf\ttext\n"
            f"5\t1\t1\t1\t1\t1\t{left}\t{top}\t100\t30\t"
            f"{conf}\t{word}\n")


_real_run = _uts.subprocess.run
try:
    _img = Image.new("L", (640, 720))
    _edge = {}
    # Left occurrence, cut by the tile's right edge.
    _uts.subprocess.run = lambda *a, **k: _FakeRun(
        _tsv("HOUSE", 600, 80, 80))
    _uts.ocr_words(_img, region=(0, 0, 640, 720),
                   scale=1.0, frame=(1280, 720),
                   edge_words=_edge)
    # Right occurrence in another crop, weak read.
    _uts.subprocess.run = lambda *a, **k: _FakeRun(
        _tsv("HOUSE", 500, 600, 20))
    _uts.ocr_words(_img, region=(640, 0, 1240, 720),
                   scale=1.0, frame=(1280, 720),
                   edge_words=_edge)
    check("edge reads at different locations stay "
          "separate occurrences",
          len(_edge["HOUSE"]) == 2
          and sorted(o["conf"] for o in _edge["HOUSE"])
          == [20.0, 80.0]
          and all(len(o["regions"]) == 1
                  for o in _edge["HOUSE"]),
          str(_edge))
    # Same location again from a neighbouring crop:
    # one occurrence, two sightings, own confidence.
    _uts.subprocess.run = lambda *a, **k: _FakeRun(
        _tsv("HOUSE", 280, 80, 70))
    _uts.ocr_words(_img, region=(320, 0, 700, 720),
                   scale=1.0, frame=(1280, 720),
                   edge_words=_edge)
    check("edge read repeated at same location merges "
          "into one occurrence",
          len(_edge["HOUSE"]) == 2
          and any(len(o["regions"]) == 2
                  and o["conf"] == 80.0
                  for o in _edge["HOUSE"]),
          str(_edge))
finally:
    _uts.subprocess.run = _real_run

print(f"\ntext_overlap_negative_tests: "
      f"{'ALL PASS' if not FAIL else FAIL}")
sys.exit(1 if FAIL else 0)
