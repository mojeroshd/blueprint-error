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

The declaration comparison itself is PREFLIGHT evidence:
it reads shotlist fields, not rendered frames, so from
Episode 22 a final verdict additionally requires rendered
evidence (--rendered-evidence: the unexpected_text_scan
report, whose triage block binds it to the film) covering
every diagram shot. --film alone only hashes the film; it
never certifies which words the viewer sees. Episodes
<=21 are grandfathered (the sealed E21 report predates
the rendered-evidence field; closed episodes are never
re-judged), so their film-bound PASS stays final.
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
# Scanner confidence threshold for a usable OCR reading
# (unexpected_text_scan --min-conf default). Coverage
# requires a reading at or above this floor, whatever
# threshold a scan record declares for itself: a record
# that lowered its own threshold to 3 cannot certify
# diagram text read at confidence 3 (CR PR #8).
OCR_USABLE_MIN_CONF = 40.0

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


def _diagram_shot_ids(shots):
    """Shots whose painted diagram text (title/nodes) the
    declaration check judges — rendered evidence must
    cover every one of them."""
    out = []
    for s in shots:
        dg = (s.get("props") or {}).get("diagram")
        if isinstance(dg, dict) and dg and \
                s.get("template") != "EndCard":
            out.append(s.get("shot_id"))
    return out


def _evidence_problems(evidence, *, film_sha256, inputs,
                       diagram_shots):
    """Validate rendered evidence (an unexpected_text_scan
    report, optionally carrying its triage block) against
    this report's film/inputs. Returns (problems, summary).
    Canonical shape: {"film_sha256": ..., "inputs":
    {"shotlist_sha256": ..., "manifest_sha256": ...},
    "shots": {shot_id: {...}, ...}, "flags": [...],
    "triage": {"status": "triaged", "film_sha256": ...}}.
    A bare triage record (film hash + entries, no scan
    coverage) never suffices: entries are declarations,
    the scan's per-shot coverage is the rendered proof."""
    summary = {"required": True, "valid": False,
               "problems": [], "film_sha256": None,
               "covered_diagram_shots": [],
               "triage_status": None}
    problems = summary["problems"]
    if not isinstance(evidence, dict) or not evidence:
        problems.append("rendered evidence absent — a "
                        "declaration check plus a film hash "
                        "does not certify rendered diagram "
                        "text")
        return problems, summary
    if evidence.get("_unreadable"):
        problems.append("rendered evidence unreadable: "
                        f"{evidence['_unreadable']}")
        return problems, summary
    triage = evidence.get("triage") \
        if isinstance(evidence.get("triage"), dict) else {}
    ev_film = evidence.get("film_sha256") \
        or triage.get("film_sha256")
    summary["film_sha256"] = ev_film
    if not film_sha256 or ev_film != film_sha256:
        problems.append(
            f"rendered evidence film_sha256 {ev_film!r} "
            f"!= exact film hash {film_sha256!r}")
    # The judged images must be bound to that film by
    # the scanner itself (CR PR #8): frames extracted
    # from --film, or stills whose hashes verify against
    # a pack bound to the film. A scan of unverified
    # stills records no certifying binding; absence of
    # the binding is INCOMPLETE, never accepted.
    binding = evidence.get("film_binding") \
        if isinstance(evidence.get("film_binding"), dict) \
        else {}
    if binding.get("verified") is not True \
            or binding.get("method") not in (
                "film-extracted-frames", "stills-pack"):
        problems.append(
            f"rendered evidence film_binding "
            f"{binding!r} does not verify the judged "
            f"images against the film — unverified stills "
            f"cannot certify it")
    ev_inputs = evidence.get("inputs") \
        if isinstance(evidence.get("inputs"), dict) else {}
    for key in ("shotlist_sha256", "manifest_sha256"):
        ev_hash = ev_inputs.get(key) or evidence.get(key)
        # Both bindings are required (CR PR #8): a scan
        # that does not record which shotlist/manifest it
        # judged cannot certify this film — stale stills
        # with the same shot ids would pass. Absence is
        # INCOMPLETE, never accepted; the scanner records
        # both hashes in its report inputs.
        if not ev_hash or not (inputs or {}).get(key) \
                or ev_hash != (inputs or {}).get(key):
            problems.append(
                f"rendered evidence {key} {ev_hash!r} != "
                f"this report's {(inputs or {}).get(key)!r} "
                f"— evidence input binding missing or "
                f"judged other inputs")
    # Coverage is measured, not declared (CR PR #8): a
    # diagram shot counts covered only when its scan
    # record shows a successful OCR read with nonempty
    # text measurements (words_read > 0, flags list
    # present, not skipped/incomplete) AND at least one
    # usable reading — a recovered word at or above the
    # scanner confidence threshold, recorded in
    # usable_readings by the scanner. words_read alone
    # counts low-confidence tokens the scanner itself
    # discarded from flags, so a frame whose only token
    # read at confidence 3 (words_read=1, flags=[]) was
    # counted covered and could reach final PASS with
    # its diagram text unread. An empty or incomplete
    # record, a bare shot-id list, or a
    # covered_shot_ids-style alias carries no measurement
    # and never satisfies diagram coverage — unreadable
    # diagram text is INCOMPLETE, not clean.
    covered = set()
    shots_ev = evidence.get("shots")
    if isinstance(shots_ev, dict):
        for sid, rec in shots_ev.items():
            if not isinstance(rec, dict) \
                    or rec.get("skipped") \
                    or rec.get("scan_incomplete"):
                continue
            words = rec.get("words_read")
            readings = rec.get("usable_readings")
            usable = isinstance(readings, list) and any(
                isinstance(r, dict)
                and str(r.get("word") or "").strip()
                and isinstance(r.get("conf"), (int, float))
                and not isinstance(r.get("conf"), bool)
                and r["conf"] >= OCR_USABLE_MIN_CONF
                for r in readings)
            if isinstance(words, int) \
                    and not isinstance(words, bool) \
                    and words > 0 and usable \
                    and isinstance(rec.get("flags"), list):
                covered.add(sid)
    summary["covered_diagram_shots"] = sorted(
        set(diagram_shots) & covered)
    missing = [sid for sid in diagram_shots
               if sid not in covered]
    if missing:
        problems.append(
            f"rendered evidence does not cover diagram "
            f"shot(s) {missing} — their painted title/node "
            f"text was never read off rendered frames")
    flags = evidence.get("flags")
    status = triage.get("status") \
        or evidence.get("triage_status") \
        or evidence.get("status") \
        or evidence.get("verdict")
    summary["triage_status"] = status
    if status in ("triaged", "clean", "PASS", "pass"):
        pass
    elif flags == [] and covered:
        summary["triage_status"] = "clean"
    else:
        problems.append(
            f"rendered evidence triage verdict "
            f"{status!r} is not triaged/clean (flags="
            f"{len(flags) if isinstance(flags, list) else flags!r})"
            f" — untriaged rendered text cannot certify "
            f"the film")
    summary["valid"] = not problems
    return problems, summary


def build_report(shotlist, cues, *, episode=None,
                 film_sha256=None, inputs=None,
                 rendered_evidence=None):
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
    # Final-stage gate (CR PR #8 Major): the declaration
    # comparison is preflight evidence. From Episode 22
    # (unknown episode is not grandfathered either) a
    # film-bound report is final only with valid rendered
    # evidence; absent/invalid evidence is INCOMPLETE at
    # preflight stage, never a final PASS. Episodes <=21
    # are grandfathered: the sealed E21 report has no
    # rendered-evidence field and closed episodes are
    # never re-judged, so reseal must not break.
    diagram_shots = _diagram_shot_ids(shots)
    evidence_required = bool(film_sha256) and (
        episode is None or episode >= 22)
    if evidence_required:
        ev_problems, ev_summary = _evidence_problems(
            rendered_evidence, film_sha256=film_sha256,
            inputs=inputs, diagram_shots=diagram_shots)
        if ev_problems:
            verdict = "INCOMPLETE"
    elif film_sha256:
        ev_summary = {"required": False, "valid": None,
                      "problems": [],
                      "film_sha256": film_sha256,
                      "covered_diagram_shots": [],
                      "triage_status": None,
                      "grandfathered_episode": episode}
    else:
        ev_summary = {"required": False, "valid": None,
                      "problems": [], "film_sha256": None,
                      "covered_diagram_shots": [],
                      "triage_status": None}
    stage = ("final" if film_sha256 and (
        not evidence_required or ev_summary["valid"])
        else "preflight")
    class_counts = {cls: sum(1 for r in rows
                              if r["class"] == cls)
                    for cls in TEXT_CLASSES}
    return {
        "schema": "text-overlap/2", "episode": episode,
        "stage": stage,
        "rendered_evidence": ev_summary,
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
    ap.add_argument("--manifest",
                    help="layout manifest; hashed into "
                         "inputs so rendered evidence can "
                         "bind to it")
    ap.add_argument("--rendered-evidence",
                    help="unexpected_text_scan report JSON "
                         "(with triage block) covering "
                         "every diagram shot; required for "
                         "a final verdict from Episode 22")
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
    inputs = {"shotlist_sha256": _sha(a.shotlist),
              "cues_sha256": _sha(a.cues),
              "tool_sha256": _sha(__file__)}
    if a.manifest:
        inputs["manifest_sha256"] = _sha(a.manifest)
    evidence = None
    if a.rendered_evidence:
        inputs["rendered_evidence_sha256"] = _sha(
            a.rendered_evidence) \
            if Path(a.rendered_evidence).exists() else None
        try:
            evidence = json.loads(
                Path(a.rendered_evidence).read_text())
        except (OSError, ValueError) as e:
            evidence = {"_unreadable": str(e)}
    report = build_report(
        shotlist, cues, episode=a.episode,
        film_sha256=film_sha, inputs=inputs,
        rendered_evidence=evidence)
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
