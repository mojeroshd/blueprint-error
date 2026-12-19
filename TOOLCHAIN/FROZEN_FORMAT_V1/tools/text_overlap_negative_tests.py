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
_ev = {"film_sha256": _film,
       "inputs": dict(_inputs),
       "shots": {"E22_01": {"words_read": 5, "flags": []}},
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
         dict(_ev, shots=["E22_01"]))):
    r = tor.build_report({"shots": [_supp]}, paper_cues,
                         episode=22, film_sha256=_film,
                         inputs=_inputs,
                         rendered_evidence=_bad_ev)
    check(f"rendered evidence {_name} INCOMPLETE",
          r["verdict"] == "INCOMPLETE"
          and r["stage"] == "preflight"
          and not r["rendered_evidence"]["valid"], str(r))
# Episodes <=21 grandfathered: sealed E21 shape (film
# hash, no rendered-evidence field) stays final PASS.
r = tor.build_report(good, cues, episode=21,
                     film_sha256=_film)
check("ep21 film PASS grandfathered final, no evidence",
      r["verdict"] == "PASS" and r["stage"] == "final"
      and not r["rendered_evidence"]["required"], str(r))
# Rendered-media fixture (CR PR #8 additional minor):
# the shape cases above prove validation logic only.
# Here diagram title/node text is rendered into a real
# frame image (PIL), read back through the real
# unexpected_text_scan CLI (tesseract OCR + triage), and
# that scan report — input hashes recorded by the
# scanner itself — supplies the evidence for final
# PASS. The paired blank frame (diagram text missing /
# unreadable) scans clean of flags but measures zero
# words, so the verdict stays INCOMPLETE. Limit: this
# is a rendered still, not a film frame extracted from
# an encoded mp4; film binding is by the triage hash.
import hashlib  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path as _Path  # noqa: E402

from PIL import Image, ImageDraw, ImageFont  # noqa: E402


def _render_frame(path, lines):
    img = Image.new("RGB", (1280, 720), (196, 188, 170))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/"
            "DejaVuSans-Bold.ttf", 72)
    except OSError:
        font = ImageFont.load_default(size=72)
    y = 90
    for line in lines:
        d.text((90, y), line, fill=(30, 28, 24), font=font)
        y += 130
    img.save(path)


def _scan_evidence(td, still):
    manifest = {"shots": [{
        "shot_id": "E22_01", "template": "KineticStatement",
        "elements": [
            {"id": "t", "kind": "text", "text": "THE DEAL"},
            {"id": "n", "kind": "text",
             "text": "TREASURY BANKS COIN"}]}]}
    shotlist = {"episode": "E22", "shots": [{
        "shot_id": "E22_01",
        "template": "KineticStatement",
        "asset_id": "a1"}]}
    pool = {"assets": {"a1": {
        "content_class": "photograph", "file": "a1.png",
        "identity_as_read": "", "credit": "",
        "narration_line": ""}}}
    paths = {}
    for name, doc in (("manifest", manifest),
                      ("shotlist", shotlist),
                      ("pool", pool)):
        p = td / f"{name}.json"
        p.write_text(json.dumps(doc))
        paths[name] = p
    smap = td / "map.json"
    smap.write_text(json.dumps({"E22_01": [str(still)]}))
    triage = td / "triage.json"
    triage.write_text(json.dumps(
        {"film_sha256": _film, "entries": []}))
    out = td / "scan-report.json"
    r = subprocess.run(
        [sys.executable,
         str(_Path(__file__).resolve().parent
             / "unexpected_text_scan.py"),
         "--manifest", str(paths["manifest"]),
         "--shotlist", str(paths["shotlist"]),
         "--pool", str(paths["pool"]),
         "--stills-map", str(smap),
         "--require-triage", "--triage", str(triage),
         "--film-sha256", _film, "--out", str(out)],
        capture_output=True, text=True)
    evidence = json.loads(out.read_text()) \
        if out.exists() else {}
    inputs = {
        "shotlist_sha256": hashlib.sha256(
            paths["shotlist"].read_bytes()).hexdigest(),
        "manifest_sha256": hashlib.sha256(
            paths["manifest"].read_bytes()).hexdigest()}
    return r, evidence, inputs


with tempfile.TemporaryDirectory() as _td:
    _td = _Path(_td)
    _frame = _td / "frame.png"
    _render_frame(_frame, ["THE DEAL", "TREASURY",
                           "BANKS COIN"])
    _r, _evidence, _real_inputs = _scan_evidence(
        _td, _frame)
    check("rendered diagram frame scans triaged, words "
          "measured, input hashes recorded by scanner",
          _r.returncode == 0
          and _evidence.get("triage", {}).get("status")
          == "triaged"
          and _evidence["shots"]["E22_01"]["words_read"] > 0
          and _evidence["inputs"] == _real_inputs
          and _evidence.get("film_sha256") == _film,
          _r.stdout[-300:] + _r.stderr[-200:]
          + str(_evidence)[:300])
    r = tor.build_report({"shots": [_supp]}, paper_cues,
                         episode=22, film_sha256=_film,
                         inputs=_real_inputs,
                         rendered_evidence=_evidence)
    check("scan of rendered diagram frame earns final "
          "PASS (title/nodes visible and measured)",
          r["verdict"] == "PASS" and r["stage"] == "final"
          and r["rendered_evidence"]["valid"]
          and r["rendered_evidence"]
          ["covered_diagram_shots"] == ["E22_01"], str(r))
    _blank = _td / "blank.png"
    _render_frame(_blank, [])
    _r, _evidence, _real_inputs = _scan_evidence(
        _td, _blank)
    check("blank frame measures zero words, no flags",
          _evidence["shots"]["E22_01"]["words_read"] == 0
          and _evidence["flags"] == [],
          _r.stdout[-300:] + str(_evidence)[:300])
    r = tor.build_report({"shots": [_supp]}, paper_cues,
                         episode=22, film_sha256=_film,
                         inputs=_real_inputs,
                         rendered_evidence=_evidence)
    check("missing/unreadable diagram text INCOMPLETE, "
          "never final PASS",
          r["verdict"] == "INCOMPLETE"
          and r["stage"] == "preflight"
          and not r["rendered_evidence"]["valid"], str(r))

print(f"\ntext_overlap_negative_tests: "
      f"{'ALL PASS' if not FAIL else FAIL}")
sys.exit(1 if FAIL else 0)
