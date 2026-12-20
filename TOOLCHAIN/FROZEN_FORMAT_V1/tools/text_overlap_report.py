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
every diagram shot. That evidence must record a terminal
scan_status of "complete" under the fixed certification
detection policy, with frames extracted from the film
itself (pack records alone are preflight, never
certification), and OCR readings matching each diagram
title/node surface during its visible interval — a
readable caption is not evidence for the diagram, and an
incomplete scan is never clean however empty its flag
list. --film alone only hashes the film; it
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
# Fixed certification detection policy (CR PR #8 review
# 6426069946): a scan run with a custom --min-conf /
# --min-len is diagnostic only. Evidence whose producer
# discarded readings below a raised threshold can hide
# undeclared words from triage, so the consumer requires
# the scanner's recorded policy to be exactly this one,
# marked certifying.
OCR_CERT_MIN_LEN = 4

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
    elif shot.get("template") == "DocPage" and _dg:
        # DocPage diagram (layout.mjs diagramElements, no
        # diagram.layout): node text is painted over the
        # page; judge it like any other painted surface.
        # The archival page body is not a declared surface.
        for el in _dg.get("nodes") or []:
            if isinstance(el, dict) and el.get("text"):
                out.append(("diagram.nodes.text",
                            el["text"]))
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
    cover every one of them. A DocPage diagram without
    diagram.layout paints node text over the page
    (layout.mjs diagramElements), so it is included like
    a hero diagram; dropping it would exempt painted
    text from rendered evidence (CR PR #8)."""
    out = []
    for s in shots:
        dg = (s.get("props") or {}).get("diagram")
        if isinstance(dg, dict) and dg and \
                s.get("template") != "EndCard":
            out.append(s.get("shot_id"))
    return out


def _beat_s(shot, beat):
    """Shot-relative seconds for a diagram beat: a number,
    or {word: i} naming props.words[i] (layout.mjs
    resolveBeat). None when unresolvable — an unknown
    visible interval can never be certified."""
    if isinstance(beat, dict) and isinstance(
            beat.get("word"), int) \
            and not isinstance(beat.get("word"), bool):
        props = shot.get("props") or {}
        words = props.get("words") or (
            (props.get("statement") or {}).get("words")
            if isinstance(props.get("statement"), dict)
            else None)
        if isinstance(words, list) \
                and 0 <= beat["word"] < len(words) \
                and isinstance(words[beat["word"]], dict):
            beat = words[beat["word"]].get("at")
        else:
            return None
    if isinstance(beat, bool) \
            or not isinstance(beat, (int, float)):
        return None
    import math
    return float(beat) if math.isfinite(beat) else None


def _shot_start_s(shot):
    start = shot.get("start")
    if isinstance(start, (int, float)) \
            and not isinstance(start, bool):
        return float(start)
    return None


def _shot_duration_s(shot):
    dur = shot.get("duration_s")
    if isinstance(dur, (int, float)) \
            and not isinstance(dur, bool) and dur > 0:
        return float(dur)
    start, end = shot.get("start"), shot.get("end")
    if isinstance(start, (int, float)) \
            and isinstance(end, (int, float)) \
            and not isinstance(start, bool) \
            and not isinstance(end, bool) and end > start:
        return float(end) - float(start)
    return None


def diagram_surfaces(shot):
    """Painted diagram surfaces of one shot with their
    visible intervals in FILM seconds:
    [{surface, text, visible_from_s, visible_to_s}].
    Hero diagram (diagram.layout set): title from
    titleAt (default 0.1), each node's text/valueText
    from its step, sub from sub_at or its step, all
    until diagram.out or the shot end. DocPage diagram
    (no layout): node text from its step until out/end.
    An interval endpoint is None when the shotlist does
    not determine it; such a surface cannot be
    certified from rendered evidence. The scanner
    records the same derivation; the consumer re-derives
    it here from the shotlist it judged, never trusting
    the evidence's own interval alone."""
    dg = (shot.get("props") or {}).get("diagram")
    if not isinstance(dg, dict) or not dg:
        return []
    start = _shot_start_s(shot)
    duration = _shot_duration_s(shot)
    out_rel = _beat_s(shot, dg.get("out")) \
        if dg.get("out") is not None else duration
    steps = dg.get("steps") \
        if isinstance(dg.get("steps"), list) else []

    def film(rel):
        if rel is None or start is None:
            return None
        return start + rel

    surfaces = []
    hero = dg.get("layout") is not None
    if hero and dg.get("title"):
        # titleAt absent OR null paints at the
        # renderer default 0.1s (layout.mjs
        # dg.titleAt ?? 0.1); a {word: i} beat stays
        # _beat_s-resolved, unresolved stays None.
        surfaces.append({
            "surface": "diagram.title",
            "text": dg["title"],
            "visible_from_s": film(_beat_s(
                shot, dg.get("titleAt")
                if dg.get("titleAt") is not None
                else 0.1)),
            "visible_to_s": film(out_rel)})
    for i, node in enumerate(dg.get("nodes") or []):
        if not isinstance(node, dict):
            continue
        step = _beat_s(shot, steps[i]) \
            if i < len(steps) else None
        keys = ("text", "sub", "valueText") if hero \
            else ("text",)
        for key in keys:
            if not node.get(key):
                continue
            rel = step
            if key == "sub" and node.get("sub_at") \
                    is not None:
                rel = _beat_s(shot, node.get("sub_at"))
            surfaces.append({
                "surface": f"diagram.nodes[{i}].{key}",
                "text": node[key],
                "visible_from_s": film(rel),
                "visible_to_s": film(out_rel)})
    return surfaces


# Tokenisation mirrors unexpected_text_scan.tokens
# exactly, so a surface token is matchable iff the
# scanner can record it as a reading.
_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'’\-]*[A-Za-z]|[A-Za-z]")
_FIGURE_RE = re.compile(
    r"[A-Za-z0-9]+(?:\.[0-9]+[A-Za-z]*)?")


def _surface_tokens(text):
    """OCR-matchable tokens of a diagram surface,
    normalised as the scanner records its readings
    (CR PR #8 review 6430401364, Major):
    single-character figures/letters and
    magnitude/unit tokens are preserved — valueText
    "9" and the B in "$116.8B" used to tokenise
    away, so the consumer skipped the unread surface
    (or certified the wrong magnitude) while
    readable neighbours carried PASS. A non-empty
    text never tokenises to nothing."""
    text = str(text or "")
    out = []
    for raw in _WORD_RE.findall(text):
        tok = raw.upper().replace("’", "'").strip("'-")
        if tok and tok not in out:
            out.append(tok)
    for raw in _FIGURE_RE.findall(text):
        tok = raw.upper().strip(".")
        if not any(c.isdigit() for c in tok):
            continue
        for part in [tok] + re.findall(
                r"\d+(?:\.\d+)?|[A-Z]+", tok):
            if part not in out:
                out.append(part)
    for sym in "$£€¥%":
        if sym in text and sym not in out:
            out.append(sym)
    for sym in re.findall(r"([+\-])[$£€¥]?\d", text):
        if sym not in out:
            out.append(sym)
    if not out and text.strip():
        out.append(re.sub(r"\s+", "", text.strip())
                   .replace("—", "-")
                   .replace("–", "-").upper())
    return out


def _evidence_problems(evidence, *, film_sha256, inputs,
                       diagram_shots, shots=()):
    """Validate rendered evidence (an unexpected_text_scan
    report, optionally carrying its triage block) against
    this report's film/inputs. Returns (problems, summary).
    Canonical shape: {"film_sha256": ..., "inputs":
    {"shotlist_sha256": ..., "manifest_sha256": ...},
    "scan_status": "complete", "scan_complete": true,
    "detection_policy": {"min_conf": 40, "min_len": 4,
    "certifying": true}, "ocr_frames_scanned": N,
    "film_binding": {"verified": true,
    "method": "film-extracted-frames"},
    "shots": {shot_id: {"frames": [...],
    "diagram_surfaces": [...], ...}}, "flags": [...],
    "triage": {"status": "triaged", ...}}.
    A bare triage record (film hash + entries, no scan
    coverage) never suffices: entries are declarations,
    the scan's per-surface readings are the rendered
    proof. An incomplete scan is rejected before flags
    are even looked at: empty flags from a scan that did
    not finish are not a clean film (CR PR #8)."""
    summary = {"required": True, "valid": False,
               "problems": [], "film_sha256": None,
               "covered_diagram_shots": [],
               "triage_status": None,
               "scan_status": None}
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
    # Terminal scan outcome first (CR PR #8 review
    # 6426069946): the producer records scan_status /
    # scan_complete in the artifact because the JSON
    # consumer never sees the scanner's exit code. A
    # scan that failed on any shot, or that records no
    # terminal outcome at all, is INCOMPLETE — its
    # empty flag list is never read as clean.
    scan_status = evidence.get("scan_status")
    summary["scan_status"] = scan_status
    shots_ev = evidence.get("shots") \
        if isinstance(evidence.get("shots"), dict) else {}
    failed = sorted(
        sid for sid, rec in shots_ev.items()
        if isinstance(rec, dict)
        and rec.get("scan_incomplete"))
    incomplete_listed = evidence.get("incomplete_shots")
    if scan_status != "complete" \
            or evidence.get("scan_complete") is not True \
            or failed \
            or (isinstance(incomplete_listed, list)
                and incomplete_listed):
        problems.append(
            f"rendered evidence scan did not complete "
            f"(scan_status={scan_status!r}, "
            f"scan_complete="
            f"{evidence.get('scan_complete')!r}, "
            f"incomplete_shots="
            f"{incomplete_listed if isinstance(incomplete_listed, list) else failed!r})"
            f" — an incomplete OCR scan is not a clean "
            f"scan, however empty its flag list")
    # Fixed detection policy: custom thresholds are
    # diagnostic only; evidence produced under one may
    # have discarded undeclared words before triage.
    policy = evidence.get("detection_policy") \
        if isinstance(evidence.get("detection_policy"),
                      dict) else {}
    if policy.get("certifying") is not True \
            or policy.get("min_conf") != OCR_USABLE_MIN_CONF \
            or policy.get("min_len") != OCR_CERT_MIN_LEN:
        problems.append(
            f"rendered evidence detection_policy "
            f"{policy!r} is not the fixed certification "
            f"policy (min_conf={OCR_USABLE_MIN_CONF:g}, "
            f"min_len={OCR_CERT_MIN_LEN}, certifying) — "
            f"a custom-threshold scan is diagnostic "
            f"only and cannot certify the film")
    frames_scanned = evidence.get("ocr_frames_scanned")
    if not isinstance(frames_scanned, int) \
            or isinstance(frames_scanned, bool) \
            or frames_scanned <= 0:
        problems.append(
            f"rendered evidence ocr_frames_scanned "
            f"{frames_scanned!r} does not record frames "
            f"actually OCR'd — a scan that inspected "
            f"nothing certifies nothing")
    triage = evidence.get("triage") \
        if isinstance(evidence.get("triage"), dict) else {}
    ev_film = evidence.get("film_sha256") \
        or triage.get("film_sha256")
    summary["film_sha256"] = ev_film
    if not film_sha256 or ev_film != film_sha256:
        problems.append(
            f"rendered evidence film_sha256 {ev_film!r} "
            f"!= exact film hash {film_sha256!r}")
    # The judged images must be extracted from that film
    # by the scanner itself (CR PR #8): pack records
    # alone prove only that supplied stills match a
    # pack.json — a stale or forged pack carrying the
    # correct film digest and clean stills would
    # otherwise certify a film the scanner never saw.
    # Pack matching stays preflight; certification
    # extracts the judged frames from --film.
    binding = evidence.get("film_binding") \
        if isinstance(evidence.get("film_binding"), dict) \
        else {}
    if binding.get("verified") is not True \
            or binding.get("method") != \
            "film-extracted-frames":
        problems.append(
            f"rendered evidence film_binding "
            f"{binding!r} does not verify the judged "
            f"images were extracted from the film — "
            f"pack records or unverified stills cannot "
            f"certify it")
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
    # Per-surface diagram coverage (CR PR #8): every
    # diagram title/node surface must have OCR readings
    # matching its own tokens, at or above the fixed
    # confidence floor, timestamped inside its visible
    # interval, and present in the shot's per-frame
    # readings. Any usable word in the shot — a readable
    # caption beside a missing diagram — is not evidence
    # for the diagram. A required surface that was not
    # read keeps the verdict INCOMPLETE.
    by_id = {s.get("shot_id"): s for s in shots}
    covered = set()
    for sid in diagram_shots:
        shot = by_id.get(sid) or {}
        required = diagram_surfaces(shot)
        rec = shots_ev.get(sid)
        if not required:
            problems.append(
                f"diagram shot {sid} declares no "
                f"painted title/node surface the "
                f"evidence could cover — its diagram "
                f"text cannot be certified")
            continue
        if not isinstance(rec, dict) \
                or rec.get("skipped") \
                or rec.get("scan_incomplete"):
            problems.append(
                f"rendered evidence does not cover "
                f"diagram shot {sid} — its painted "
                f"title/node text was never read off "
                f"rendered frames")
            continue
        if rec.get("ocr_min_conf") is not None \
                and rec.get("ocr_min_conf") \
                != OCR_USABLE_MIN_CONF:
            problems.append(
                f"diagram shot {sid} was OCR'd at "
                f"min_conf {rec.get('ocr_min_conf')!r}, "
                f"not the fixed certification policy")
            continue
        # Per-frame SURFACE readings are the measured
        # record the surface claims must agree with (CR
        # PR #8 review 6429625073): only readings OCR'd
        # from a surface's own rendered region, carrying
        # its surface/element/region identity, count for
        # that surface. Full-frame usable_readings are
        # never consulted — a caption that says BANK
        # cannot certify a missing BANK node.
        def _region_key(region):
            if not isinstance(region, dict):
                return None
            vals = []
            for k in ("x", "y", "w", "h"):
                v = region.get(k)
                if not isinstance(v, (int, float)) \
                        or isinstance(v, bool):
                    return None
                vals.append(round(float(v), 3))
            return tuple(vals)

        frame_readings = set()
        frames = rec.get("frames")
        if isinstance(frames, list):
            for fr in frames:
                if not isinstance(fr, dict):
                    continue
                ts = fr.get("timestamp_s")
                for r in fr.get("surface_readings") or []:
                    if isinstance(r, dict) and r.get("word") \
                            and r.get("surface") \
                            and r.get("element_id") \
                            and _region_key(
                                r.get("region")) is not None:
                        frame_readings.add((
                            r["surface"],
                            r["element_id"],
                            _region_key(r.get("region")),
                            str(r["word"]).upper(),
                            round(ts, 3)
                            if isinstance(ts, (int, float))
                            and not isinstance(ts, bool)
                            else None))
        recorded = {}
        for entry in rec.get("diagram_surfaces") or []:
            if isinstance(entry, dict) \
                    and entry.get("surface"):
                recorded[entry["surface"]] = entry
        unread = []
        read_any = False
        for surf in required:
            tokens = _surface_tokens(surf["text"])
            # No empty-token exemption (CR PR #8 review
            # 6430401364): painted text tokenisation
            # discards is unread, never skipped — a
            # tokenless surface stays in `unread` below
            # (ok requires tokens) and blocks PASS.
            entry = recorded.get(surf["surface"])
            lo, hi = surf["visible_from_s"], \
                surf["visible_to_s"]
            ok = bool(tokens) \
                and entry is not None \
                and entry.get("text") == surf["text"] \
                and entry.get("element_id") \
                and _region_key(entry.get("region")) \
                is not None \
                and lo is not None and hi is not None \
                and hi > lo
            readings = entry.get("readings") \
                if ok and isinstance(
                    entry.get("readings"), list) else []
            for tok in tokens:
                hit = any(
                    isinstance(r, dict)
                    and str(r.get("word") or "").upper()
                    == tok
                    and r.get("surface") == surf["surface"]
                    and r.get("element_id")
                    == entry.get("element_id")
                    and _region_key(r.get("region"))
                    == _region_key(entry.get("region"))
                    and isinstance(r.get("conf"),
                                   (int, float))
                    and not isinstance(r.get("conf"), bool)
                    and r["conf"] >= OCR_USABLE_MIN_CONF
                    and isinstance(r.get("timestamp_s"),
                                   (int, float))
                    and not isinstance(
                        r.get("timestamp_s"), bool)
                    and lo is not None and hi is not None
                    and lo - 0.05 <= r["timestamp_s"]
                    <= hi + 0.05
                    and (surf["surface"],
                         entry.get("element_id"),
                         _region_key(entry.get("region")),
                         tok, round(r["timestamp_s"], 3))
                    in frame_readings
                    for r in readings)
                if not hit:
                    ok = False
                    break
            if ok:
                read_any = True
            else:
                unread.append(
                    f"{surf['surface']} {surf['text']!r}")
        if unread or not read_any:
            problems.append(
                f"rendered evidence did not read diagram "
                f"surface(s) {unread or [s['surface'] for s in required]} "
                f"of shot {sid} during their visible "
                f"interval — a caption or other shot text "
                f"is not evidence for the diagram")
        else:
            covered.add(sid)
    summary["covered_diagram_shots"] = sorted(
        set(diagram_shots) & covered)
    flags = evidence.get("flags")
    status = triage.get("status") \
        or evidence.get("triage_status") \
        or evidence.get("status") \
        or evidence.get("verdict")
    summary["triage_status"] = status
    # No empty-flags fallback: triage must be explicitly
    # recorded. Flags triaged period-signage under the
    # film hash read "triaged"; "clean" beside a
    # non-empty flag list is contradictory.
    if status in ("triaged", "PASS", "pass") \
            and isinstance(flags, list):
        pass
    elif status == "clean" and flags == []:
        pass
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
            inputs=inputs, diagram_shots=diagram_shots,
            shots=shots)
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
