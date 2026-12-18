#!/usr/bin/env python3
"""Measured on-screen-text / narration overlap report.

Audit 2026-12-15: overlap was computed transiently in two
gates and discarded; no per-shot measurement artifact bound
to the film existed, and only props.statement was measured
(a narration sentence moved to caption escaped). This tool
is the single measurement home: every text surface is
measured against the shot's own narration cues, the report
is written as JSON bound to input hashes and, at final
stage, to the exact film SHA-256. Missing cues/alignment
is INCOMPLETE, never PASS.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import validate_shotlist as vs  # noqa: E402

SURFACES = ("statement", "caption", "label", "title",
            "attribution", "source")
STOP = vs._SYNC_STOPWORDS

# The on-screen-text classes (owner 2026-12-15, decision
# recorded audit 2026-12-15): headline / number / question
# are the statement classes; label is the document/name
# class (caption, label, title, attribution, source, card
# and diagram-element labels naming the document, person,
# place, date or source shown); quote is the one exempt
# class — measured and listed, never a transcript verdict.
# Every surface lands in exactly one class and the report
# counts every class explicitly (E21 measured 44 label +
# 1 quote beyond headline/number/question).
TEXT_CLASSES = {
    "headline": "statement: key claim, never transcript",
    "number": "statement/label: the important figure alone",
    "question": "statement/label: the important question",
    "label": "document/name/date/source label",
    "quote": "verbatim quote — exempt from the transcript "
             "verdict, still measured and listed",
}
_FIGURE_ONLY = re.compile(
    r"^\$?\s*[\d,]+(?:\.\d+)?\s*(?:[-–]\s*\$?\s*[\d,]+"
    r"(?:\.\d+)?\s*)?[%MkKBxX]?$")


def classify(surface, text):
    if surface == "quote":
        return "quote"
    if "?" in text:
        return "question"
    if _FIGURE_ONLY.match(text.strip()):
        return "number"
    if surface in ("statement", "diagram.title"):
        return "headline"
    return "label"


def measure(text, narration):
    a = re.findall(r"[a-z0-9']+", (text or "").lower())
    b = re.findall(r"[a-z0-9']+", (narration or "").lower())
    a_c = {w for w in a if len(w) >= 3 and w not in STOP}
    b_c = {w for w in b if len(w) >= 3 and w not in STOP}
    overlap = len(a_c & b_c) / len(a_c) if a_c else 0.0
    run = 0
    for i in range(len(a)):
        for j in range(len(b)):
            k = 0
            while i + k < len(a) and j + k < len(b) \
                    and a[i + k] == b[j + k]:
                k += 1
            run = max(run, k)
    transcript = bool(
        overlap >= vs.OVERLAP_CONTENT_FRAC and (
            len(a) >= vs.OVERLAP_TRANSCRIPT_MIN_WORDS
            or run >= vs.OVERLAP_VERBATIM_RUN_MIN))
    return {"words": len(a), "content_words": len(a_c),
            "overlap_share": round(overlap, 4),
            "verbatim_run": run, "transcript_run": transcript}


def surfaces_of(shot):
    props = shot.get("props") or {}
    out = []
    # A diagram layout removes the statement before paint
    # (layout.mjs heroDiagramElements); never judge it as
    # a painted surface.
    _dg = props.get("diagram") or {}
    _suppressed = _dg.get("layout") is not None
    if _suppressed and _dg.get("title"):
        # The painted headline is diagram.title; judge it
        # before dropping the suppressed statement.
        out.append(("diagram.title", _dg["title"]))
    if _suppressed:
        # Painted node text lives under diagram.nodes; a
        # titleless diagram must still leave judged
        # surfaces, never an empty (passing) shot.
        for el in _dg.get("nodes") or []:
            if isinstance(el, dict):
                for key in ("text", "sub", "valueText"):
                    if el.get(key):
                        out.append((f"diagram.nodes.{key}",
                                    el[key]))
    for name in SURFACES:
        if name == "statement" and _suppressed:
            continue
        v = props.get(name)
        if isinstance(v, dict) and v.get("text"):
            out.append((name, v["text"]))
        elif isinstance(v, str) and v.strip():
            out.append((name, v))
    card = props.get("card") or {}
    for name in ("title", "subline"):
        if isinstance(card, dict) and card.get(name):
            out.append((f"card.{name}", card[name]))
    quote = props.get("quote") or {}
    if isinstance(quote, dict) and quote.get("text"):
        out.append(("quote", quote["text"]))
    for key in ("steps", "nodes", "events", "milestones"):
        for el in props.get(key) or []:
            if isinstance(el, dict):
                for f in ("label", "title", "text"):
                    if el.get(f):
                        out.append((f"{key}.{f}", el[f]))
                        break
    return out


def build_report(shotlist, cues, *, episode=None,
                 film_sha256=None, inputs=None):
    shots = shotlist.get("shots") or []
    rows, incomplete = [], []
    for s in shots:
        cue_ids = vs._shot_cue_ids(s)
        narr = " ".join((cues or {}).get(c, {}).get("text", "")
                        for c in cue_ids)
        for surface, text in surfaces_of(s):
            if s.get("template") == "EndCard":
                continue
            if not narr.strip():
                incomplete.append(s.get("shot_id"))
                continue
            m = measure(text, narr)
            if surface not in ("statement", "diagram.title"):
                # Descriptive labels/titles legitimately reuse
                # narration words; only a verbatim run is a
                # transcript there. Statements keep the
                # validator's words-or-run rule.
                m["transcript_run"] = bool(
                    m["verbatim_run"] >=
                    vs.OVERLAP_VERBATIM_RUN_MIN)
            cls = classify(surface, text)
            # A headline/question whose every content word
            # is a >=4-word verbatim narration run is a
            # transcript, however short (E21_02 'NOW LOOK
            # AT THE PAPER'): the 6/7-word caps let 4-5
            # word 100%-verbatim headlines pass. Label
            # surfaces keep the >=6 run rule (document/
            # name labels legitimately reuse narration
            # words); closed episodes (<21) are never
            # re-judged, matching the validator's
            # owner-viewing gate scope.
            if cls in ("headline", "question") and (
                    episode is None or episode >= 21) \
                    and m["words"] >= 4 \
                    and (m["overlap_share"] == 1.0
                         or m["content_words"] == 0) \
                    and m["verbatim_run"] >= 4:
                m["transcript_run"] = True
            rows.append({
                "shot_id": s.get("shot_id"),
                "surface": surface, "class": cls,
                "class_basis": TEXT_CLASSES[cls],
                "exempt": cls == "quote",
                "text": text, **m,
                "verdict": "FAIL" if (
                    m["transcript_run"] and cls != "quote")
                else "PASS"})
    non_end = [s for s in shots
               if s.get("template") != "EndCard"]
    bad_shots = sorted({r["shot_id"] for r in rows
                        if r["verdict"] == "FAIL"})
    share = len(bad_shots) / len(non_end) if non_end else 0.0
    verdict = ("INCOMPLETE" if incomplete or not rows else
               "FAIL" if share > vs.OVERLAP_SHOT_SHARE_CAP
               or bad_shots else "PASS")
    class_counts = {cls: sum(1 for r in rows
                              if r["class"] == cls)
                    for cls in TEXT_CLASSES}
    return {
        "schema": "text-overlap/2", "episode": episode,
        "stage": "final" if film_sha256 else "preflight",
        "text_classes": TEXT_CLASSES,
        "inputs": inputs or {}, "film_sha256": film_sha256,
        "caps": {
            "overlap_frac": vs.OVERLAP_CONTENT_FRAC,
            "transcript_min_words":
                vs.OVERLAP_TRANSCRIPT_MIN_WORDS,
            "verbatim_run_min":
                vs.OVERLAP_VERBATIM_RUN_MIN,
            "verbatim_headline_run_min": 4,
            "transcript_shot_share_cap":
                vs.OVERLAP_SHOT_SHARE_CAP},
        "shots": rows,
        "film": {
            "surfaces_judged": len(rows),
            "class_counts": class_counts,
            "exempt_surfaces": class_counts["quote"],
            "transcript_run_shots": len(bad_shots),
            "transcript_share": round(share, 4),
            "max_verbatim_run": max(
                (r["verbatim_run"] for r in rows), default=0),
            "incomplete_shots": sorted(set(incomplete))},
        "verdict": verdict}


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shotlist", required=True)
    ap.add_argument("--cues", required=True)
    ap.add_argument("--episode", type=int)
    ap.add_argument("--film", help="final film file; its "
                    "bytes are hashed here, never declared")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    shotlist = json.loads(Path(a.shotlist).read_text())
    cues_doc = json.loads(Path(a.cues).read_text())
    cues = {}
    items = cues_doc if isinstance(cues_doc, list) else \
        cues_doc.get("cues") or cues_doc.get("spans") or []
    for c in items:
        if isinstance(c, dict) and c.get("id"):
            cues[c["id"]] = c
    if not cues and isinstance(cues_doc, dict):
        cues = {k: v for k, v in cues_doc.items()
                if isinstance(v, dict)}
    film_sha = _sha(a.film) if a.film else None
    report = build_report(
        shotlist, cues, episode=a.episode,
        film_sha256=film_sha,
        inputs={"shotlist_sha256": _sha(a.shotlist),
                "cues_sha256": _sha(a.cues),
                "tool_sha256": _sha(__file__)})
    Path(a.out).write_text(json.dumps(report, indent=1))
    print(f"text_overlap: {report['verdict']} "
          f"surfaces={report['film']['surfaces_judged']} "
          f"transcript_shots="
          f"{report['film']['transcript_run_shots']} "
          f"max_run={report['film']['max_verbatim_run']} "
          f"film_sha256={film_sha}")
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
