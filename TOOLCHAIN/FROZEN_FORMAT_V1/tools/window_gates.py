#!/usr/bin/env python3
"""FROZEN FORMAT — the limits.json WINDOW GATES, computed from
shotlist + manifest DATA (no pixels). Post-E8 fix build
(R5-#15/#16 + the shora addendum's corrected plate-lead logic).

The window gates exist in src/limits.json (gates.plate_max_lead_s,
gates.count_min_window_s, gates.first_reveal_max_offset_s,
gates.docpage_band_min_draw_s, and the D6 reading-time rule built
from global.hold_words_per_second / global.min_hold_s) but, before
this build, the only place any of them ran was check_render.py on
rendered pixels — and its plate-lead section paired each plate
with the MINIMUM onset of its backed elements, so E8_09's plate
passed (0.13 s lead vs its label) while leading its NUMBER by
3.77 s. This module is the shared data-level contract:
still_preflight.py embeds its output in the preflight record as
a layer, and the build's acceptance test runs this CLI directly
against a sealed manifest.

Gates (all times shot-relative seconds):

  plate_lead — PER ELEMENT, never by minimum onset. For every
    plate element (kind "plate", the chart scaffold's data panel
    excluded by id, as in check_render) and EVERY element it
    backs, lead = backed_onset - plate_full_opacity_time must be
    <= gates.plate_max_lead_s. A plate's backed elements are the
    union of the text elements geometrically contained in it and
    the text elements paired with it by id (X:value-plate backs
    X:value and X:value-*; X:statement-plate-0 backs
    X:statement-0). A plate backing nothing is an orphan-plate
    violation (check_render's early-detection rule, at data
    level). A statement element's onset is its first wordTime,
    not its frame start (layout derives the frame from it, but
    the wordTime is the record of when the words land).

    FULL-OPACITY CONVENTION (the E8_58 boundary case settles
    it): templates.tsx renders every plate through elOpacity
    with the default fadeIn of 5 frames, so a plate reaches full
    opacity at frames.from + 5, at the manifest env's fps.
    plate_full_opacity_time = (frames.from + 5) / fps.
    Evidence on E8's sealed manifest: E8_58's value lands at
    frame 15 against a plate from frame 5 — a RAW lead of
    0.33 s, over the 0.30 s limit, which would false-fail a
    plate the owner shipped; measured from full opacity the
    lead is 0.17 s and it passes. E8_09's value lands at frame
    118 against a plate from frame 5 — raw lead 3.77 s, lead
    from full opacity 3.60 s — a failure under either reading;
    both figures are reported per pair (lead_s is the gated
    figure, raw_lead_s the onset-minus-plate-start figure the
    addendum quotes).

  text_hold — the D6 reading-time rule for the text elements
    layout applies it to: an element whose shotlist prop carries
    a {reveal, out} window (layout's textWindow class) must hold
    out - reveal_end >= max(global.min_hold_s, words /
    global.hold_words_per_second). Words/groups-mode statement
    elements are NOT in that class by design (layout exempts
    them: the reading happens with the voice); their completed
    statement is instead checked against the tail rule layout
    enforces — it must rest fully visible for at least
    complexity.static_first_min_complete_s after the last word
    (+0.25 s reveal settle, layout's own formula). Anchored
    NumberCard values are judged by count_window, not here.
    Elements with no recorded window are VIOLATIONS (v2.7,
    harvest-5 F18/F19, harvest-6 RT-05/RT-06): "skipped" is
    reserved for elements another named gate judges (anchored
    counts), never for elements no gate could judge. Credit
    elements are D6-checked here against their on-screen span.
    The gate reports the minimum margin over the D6-class
    elements. WINDOW BINDING (v2.6, red-team
    A3): an element binds to its window by prop identity (the
    role/id names layout derives from the prop), never by text
    string alone; duplicate text on two props binds each element
    to its own prop's window, and when identity cannot be
    established the element is judged against the STRICTEST
    (shortest-hold) matching window — the v2.5 first-text-match
    binding credited a short-hold element with another prop's
    long window and passed a real D6 violation.

  band_draw — every DocPage highlight band (manifest element
    kind "band", its recorded draw {from, to}; a shotlist
    bandWindow is used when a shot carries one but the manifest
    records no band element for it): the draw window must be
    >= gates.docpage_band_min_draw_s and the draw end must not
    pass the band's out time.

  count_window — every count (shotlist props.value with
    anchors, or with count=true and a reveal window; manifest
    anchors are the fallback): the animation window (last
    anchor - first anchor, or reveal_end - reveal_start) must
    be >= gates.count_min_window_s, and the final value's hold
    — from the count's end to the earlier of the value's out
    and the shot end — must be >= its reading time, computed
    exactly as layout computes it: max(global.min_hold_s,
    value words, label words) / hold rate.

  first_reveal — a shot with no real-image element (kind
    photo / doc / map) must show its first text within
    gates.first_reveal_max_offset_s of its start.

Usage:
  python3 tools/window_gates.py --shotlist S --manifest M \
      [--limits L] [--out O]
Writes {"window_gates": {...}} (to --out, else stdout) and
exits 1 when any gate fails.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_LIMITS = HERE.parent / "src" / "limits.json"
DEFAULT_SPEC = HERE.parent / "src" / "deliverable-spec.json"


def _load_spec(path):
    """The ONE deliverable spec (v2.11 Batch 13, W5):
    plate_max_lead_s and first_reveal live there now.
    Fail closed — no built-in defaults."""
    sys.path.insert(0, str(Path(__file__).resolve()
                           .parent))
    import deliverable_spec
    return deliverable_spec.load_spec(path)

# v2.9 (harvest-7 audit-5 D-6): the JS \s set, exactly — the
# set layout.mjs wordCount splits on. Python's str.split()
# also splits U+0085 and U+001C–U+001F, which JS does not,
# so the Python copies tokenized differently from the
# layout engine they mirror.
_JS_WS_SPLIT = re.compile(
    "[\t\n\v\f\r \u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]+")

PLATE_FADE_FRAMES = 5  # templates.tsx elOpacity default fadeIn
EPS = 1e-6
REAL_IMAGE_KINDS = {"photo", "doc", "map"}
# Shotlist prop keys whose string value is a textWindow-class
# text carried by a {reveal, out} prop dict (layout builds the
# window from the container for card/endcard props). "kicker"
# joins the set in v2.7 (harvest-5 F18): the EndCard's fixed
# kicker rides the card's window in the manifest, and leaving it
# out of the window's texts made it the one real unbindable —
# hence unholdchecked — text in E9's sealed data.
TEXT_KEYS = ("text", "title", "subline", "quote", "attribution",
             "caption", "label", "kicker")


def word_count(text):
    # THE shared D6 word definition (v2.7; harvest-5 F3/F28,
    # harvest-6 RT-10/RT-12): identical to validate_shotlist.words()
    # and layout.mjs wordCount. U+FEFF is a separator; a token
    # with no letter or digit is punctuation, not a word;
    # slash-joined compounds price as their readable parts; each
    # part prices by length — ceil(chars / 12) units, minimum 1 —
    # so long tokens are not "one word" of reading time. Before
    # v2.6 (red-team G5) this counted whitespace tokens, so a
    # label like "WALL STREET — THE BROKERS' GROUND" needed
    # 2.40 s for its documented 2.00 s — a false FAIL that
    # manufactured violations (E9_50's recorded text_hold
    # violation was this bug's artifact).
    # v2.9 (D-6): tokenize on the JS \s set (not str.split(),
    # which also splits U+0085 / U+001C-U+001F), test letter/
    # digit by Unicode category (\p{L}\p{N}), and price length
    # in UTF-16 code units (JS .length) - the three points
    # where the Python copies diverged from layout.mjs.
    total = 0
    for tok in _JS_WS_SPLIT.split((text or "").replace(
            "\ufeff", " ")):
        for part in tok.split("/"):
            if any(unicodedata.category(c)[0] in "LN"
                   for c in part):
                units = len(part.encode(
                    "utf-16-le", "surrogatepass")) // 2
                total += max(1, -(-units // 12))
    return total


def _walk_props(o, path=()):
    if isinstance(o, dict):
        yield path, o
        for k, v in o.items():
            yield from _walk_props(v, path + (k,))
    elif isinstance(o, list):
        for v in o:
            yield from _walk_props(v, path)


def _window_claims(path, key):
    """The manifest element names (roles / id suffixes) a shotlist
    prop window may own, derived from where layout builds the
    element from the prop (src/layout.mjs textWindow call sites):
    a text-holder prop (props.caption {text,...}) yields the
    holder's own role, with the chart forms for title/caption and
    the NumberCard form for label; a container prop (props.card
    {title, subline, reveal, out}) yields <container>-<key>, plus
    the bare container for the title (the card/endcard window)."""
    holder = path[-1] if path else ""
    if key == "text":
        claims = {holder}
        if holder == "title":
            claims.add("chart-title")
        elif holder == "caption":
            claims.add("chart-caption")
        elif holder == "label":
            claims.add("value-label")
        return claims
    claims = {f"{holder}-{key}"}
    if key == "title":
        claims.add(holder)
    return claims


def _prop_windows(shot):
    """[{texts, entries, reveal, out}] from shotlist props.

    entries: [(key, text, claims)] — one per text the window
    carries, with the element names that text's prop may own
    (v2.6 red-team A3: gate_text_hold binds manifest elements to
    windows by this identity, never by text string alone)."""
    out = []
    for path, d in _walk_props(shot.get("props") or {}):
        rev = d.get("reveal")
        if (isinstance(rev, list) and len(rev) == 2
                and isinstance(d.get("out"), (int, float))):
            entries = [(k, d[k], _window_claims(path, k))
                       for k in TEXT_KEYS
                       if isinstance(d.get(k), str) and d[k].strip()]
            if entries:
                out.append({"texts": [t for _k, t, _c in entries],
                            "entries": entries, "reveal": rev,
                            "out": float(d["out"])})
    # Hero diagram node text (scene-as-event): each node's
    # window is its step beat to the diagram out; the title
    # paints at titleAt when recorded, else the first step.
    # A node sub with sub_at paints on its own spoken word
    # (layout.mjs sub window), so its hold window starts at
    # sub_at, not the node step — binding it to the step
    # judged its correct later presence as a manifest
    # mismatch (E21 visual round, 17 subs). Judged by the
    # same hold rule.
    dg = (shot.get("props") or {}).get("diagram") or {}
    if dg.get("layout") and isinstance(dg.get("out"), (int, float)):
        steps = dg.get("steps") or []
        if dg.get("title"):
            # Resolve titleAt as layout.mjs does
            # (resolveBeat(dg.titleAt ?? 0.1)): absent/null
            # paints at 0.1, {word: i} at that word's time,
            # a number is itself. Guessing the first step
            # judged the title's hold from the wrong onset.
            _ta = dg.get("titleAt")
            at = None
            if _ta is None:
                at = 0.1
            elif isinstance(_ta, dict) and isinstance(
                    _ta.get("word"), int) \
                    and not isinstance(_ta.get("word"), bool):
                _words = (shot.get("props") or {}).get(
                    "words") or ((shot.get("props") or {})
                                 .get("statement") or {}
                                 ).get("words") or []
                _i = _ta["word"]
                if 0 <= _i < len(_words) \
                        and isinstance(_words[_i], dict) \
                        and isinstance(_words[_i].get("at"),
                                       (int, float)) \
                        and not isinstance(
                            _words[_i].get("at"), bool):
                    at = float(_words[_i]["at"])
            elif isinstance(_ta, (int, float)) \
                    and not isinstance(_ta, bool):
                at = float(_ta)
            if at is None:
                # Unresolved beat: no invented onset. The
                # window carries the marker and gate_text_hold
                # fails it; 0.1 is only absent/null.
                out.append({"texts": [dg["title"]],
                            "entries": [("title", dg["title"],
                                         {"diagram-title"})],
                            "reveal": [0.0, 0.0],
                            "out": float(dg["out"]),
                            "unresolved_title_at": _ta})
                at = None
            if at is not None:
                out.append({"texts": [dg["title"]],
                            "entries": [("title", dg["title"],
                                         {"diagram-title"})],
                            "reveal": [at, at + 0.35],
                            "out": float(dg["out"])})
        for i, node in enumerate(dg.get("nodes") or []):
            at = float(steps[i]) if i < len(steps) else 0.0
            sub_at = node.get("sub_at")
            for k in ("text", "sub", "valueText"):
                if not (isinstance(node.get(k), str)
                        and node[k].strip()):
                    continue
                k_at = float(sub_at) if k == "sub" \
                    and isinstance(sub_at, (int, float)) \
                    and not isinstance(sub_at, bool) else at
                # Node+field identity (layout.mjs textEl id
                # <sid>:diagram-node-<i>-<title|sub|value>):
                # a node whose text == sub must not let the
                # title bind to the later sub window (CR20).
                role = {"text": "title", "sub": "sub",
                        "valueText": "value"}[k]
                out.append({"texts": [node[k]],
                            "entries": [(k, node[k],
                                         {f"diagram-node-{i}-{role}"})],
                            "reveal": [k_at, k_at + 0.35],
                            "out": float(dg["out"])})
    # Compare event: title/items/delta windows from their beats.
    cp = (shot.get("props") or {}).get("compare") or {}
    if cp and isinstance(cp.get("out"), (int, float)):
        if cp.get("title"):
            out.append({"texts": [cp["title"]],
                        "entries": [("title", cp["title"], set())],
                        "reveal": [0.35, 0.7], "out": float(cp["out"])})
        for it in cp.get("items") or []:
            at = float(it.get("at") or 0)
            texts = [it[k] for k in ("text", "label") if it.get(k)]
            out.append({"texts": texts,
                        "entries": [(k, it[k], set()) for k in ("text", "label") if it.get(k)],
                        "reveal": [at, at + 0.8], "out": float(cp["out"])})
        if (cp.get("delta") or {}).get("text"):
            at = float(cp["delta"].get("at") or 0)
            out.append({"texts": [cp["delta"]["text"]],
                        "entries": [("text", cp["delta"]["text"], set())],
                        "reveal": [at, at + 0.35], "out": float(cp["out"])})
    return out


def _bind_window(windows, element):
    """The shotlist window a manifest text element is judged
    against (v2.6 red-team A3).

    Candidates are the windows carrying the element's text. One
    candidate binds directly. With several (duplicate text in one
    shot — a repeated year, figure or short label on two props),
    the element binds by IDENTITY: the window whose prop claims
    the element's role / id suffix. When identity cannot be
    established, the element is judged against the STRICTEST
    (shortest-hold) candidate — the v2.5 form took the FIRST
    text match, so a short-hold element was silently credited
    with a longer window's hold and its D6 violation never
    evaluated."""
    text = element.get("text")
    cands = [w for w in windows if text in w["texts"]]
    if not cands:
        return None
    if len(cands) == 1:
        return cands[0]
    names = {element.get("role"),
             (element.get("id") or "").split(":", 1)[-1]}
    names.discard(None)
    claimed = [w for w in cands
               if any(text == t and claims & names
                      for _k, t, claims in w["entries"])]
    if len(claimed) == 1:
        return claimed[0]
    return min(cands, key=lambda w: w["out"] - w["reveal"][1])


def _shot_duration(shotlist_shot, manifest_shot, fps):
    if shotlist_shot and shotlist_shot.get("duration_s"):
        return float(shotlist_shot["duration_s"])
    if shotlist_shot and "end" in shotlist_shot and "start" in shotlist_shot:
        return float(shotlist_shot["end"]) - float(shotlist_shot["start"])
    frames = [e["frames"]["to"] for e in manifest_shot["elements"]]
    return (max(frames) + 1) / fps if frames else 0.0


def gate_plate_lead(mshots, max_lead, fps):
    max_lead = float(max_lead)
    violations = []
    worst = None
    checked = 0
    # A text that carries its OWN plate (an element
    # "<text-id>-plate" exists in the same shot) is backed by
    # that plate, never by another plate whose id it happens to
    # share a prefix with (v2.7, harvest-6 RT-07: the golden
    # NumberCard's value-plate was paired with value-label
    # although the label has its own plate, and the golden
    # false-failed plate_lead).
    own_plate = {}
    for shot in mshots:
        plate_ids = {e["id"] for e in shot["elements"]
                     if e["kind"] == "plate"}
        for e in shot["elements"]:
            if e["kind"] == "text" and e["id"] + "-plate" in plate_ids:
                own_plate[e["id"]] = e["id"] + "-plate"
    for shot in mshots:
        els = shot["elements"]
        texts = [e for e in els if e["kind"] in ("text", "icon")]  # icon plate backs its icon element (scene-as-event)
        for plate in (e for e in els if e["kind"] == "plate"):
            if plate["id"].endswith((":chart-plate", ":diagram-panel")):  # panel is the diagram stage, nodes land on their beats
                continue
            pb = plate["bbox"]
            kids = {}
            for t in texts:
                if own_plate.get(t["id"]) not in (None, plate["id"]):
                    continue  # backed by its own plate, not this one
                tb = t["bbox"]
                if (tb["x"] >= pb["x"] - 1 and tb["y"] >= pb["y"] - 1
                        and tb["x"] + tb["w"] <= pb["x"] + pb["w"] + 1
                        and tb["y"] + tb["h"] <= pb["y"] + pb["h"] + 1):
                    kids[t["id"]] = t
            base = plate["id"].replace("-plate", "", 1) \
                if "-plate" in plate["id"] else plate["id"]
            for t in texts:
                if own_plate.get(t["id"]) not in (None, plate["id"]):
                    continue  # backed by its own plate, not this one
                if t["id"] == base or t["id"].startswith(base + "-"):
                    kids[t["id"]] = t
            if not kids:
                violations.append({
                    "shot_id": shot["shot_id"], "plate": plate["id"],
                    "backed": None, "kind": "orphan_plate",
                    "lead_s": None, "raw_lead_s": None,
                    "limit_s": max_lead,
                    "detail": "plate carries no identifiable content — "
                              "no text element is contained in it or "
                              "paired with it by id"})
                continue
            full_op = (plate["frames"]["from"] + PLATE_FADE_FRAMES) / fps
            for t in kids.values():
                if t.get("wordTimes"):
                    onset = float(t["wordTimes"][0]["at"])
                else:
                    onset = t["frames"]["from"] / fps
                lead = onset - full_op
                raw = onset - plate["frames"]["from"] / fps
                checked += 1
                entry = {"shot_id": shot["shot_id"],
                         "plate": plate["id"], "backed": t["id"],
                         "lead_s": round(lead, 3),
                         "raw_lead_s": round(raw, 3),
                         "limit_s": max_lead}
                if worst is None or lead > worst["lead_s"]:
                    worst = entry
                if lead > max_lead + EPS:
                    violations.append({**entry, "kind": "plate_lead",
                                       "detail": f"plate reaches full "
                                       f"opacity {lead:.2f}s before "
                                       f"{t['id']} lands (raw lead "
                                       f"{raw:.2f}s)"})
                elif lead < -max_lead - EPS:
                    # Negative lead (v2.7, harvest-5 F17): the
                    # plate reaches full opacity AFTER its text
                    # has already landed — the text sat on
                    # nothing. The gate used to fail only
                    # lead > max_lead, so a plate 1.167 s late
                    # recorded no violation.
                    violations.append({**entry, "kind": "plate_lead",
                                       "detail": f"plate reaches full "
                                       f"opacity {-lead:.2f}s after "
                                       f"{t['id']} lands (raw lead "
                                       f"{raw:.2f}s) — the text lands "
                                       f"before its plate exists"})
    return {"status": "fail" if violations else "pass",
            "limit_s": max_lead, "checked_pairs": checked,
            "worst": worst, "violations": violations}


def gate_text_hold(mshots, sshots, limits, fps):
    g = limits.get("global") or {}
    wps = float(g.get("hold_words_per_second", 2.5))
    min_hold = float(g.get("min_hold_s", 1.2))
    static_min = float((limits.get("complexity") or {}).get(
        "static_first_min_complete_s", 0.3))
    violations = []
    skipped = []
    checked = 0
    min_margin = None

    def note_margin(margin):
        nonlocal min_margin
        if min_margin is None or margin < min_margin:
            min_margin = margin

    for shot in mshots:
        sid = shot["shot_id"]
        sshot = sshots.get(sid) or {}
        windows = _prop_windows(sshot)
        dur = _shot_duration(sshot, shot, fps)
        stmt_els = []
        for e in shot["elements"]:
            if e["kind"] == "credit":
                # Credits are D6-bearing text too (v2.7, harvest-6
                # RT-06): this gate used to filter kind != "text"
                # before any accounting, so a 12-word credit held
                # 2.33 s appeared in NEITHER the checked nor the
                # skipped list — contradicting this module's own
                # "listed as skipped, never silently passed" claim.
                # A credit's reading window is its on-screen span.
                checked += 1
                need = max(min_hold, word_count(e.get("text")) / wps)
                span = (e["frames"]["to"] - e["frames"]["from"]) / fps
                note_margin(span - need)
                if span < need - EPS:
                    violations.append({
                        "shot_id": sid, "element": e["id"],
                        "kind": "credit_hold",
                        "hold_s": round(span, 3),
                        "required_s": round(need, 3),
                        "detail": f"credit is on screen {span:.2f}s, "
                                  f"needs {need:.2f}s of reading time "
                                  f"for its {word_count(e.get('text'))} "
                                  f"words (D6 covers credits too)"})
                continue
            if e["kind"] != "text":
                continue
            if e.get("role") == "statement" or e.get("wordTimes"):
                stmt_els.append(e)
                continue
            if e.get("anchors"):
                skipped.append({"id": e["id"], "reason":
                                "anchored count — judged by count_window"})
                continue
            win = _bind_window(windows, e)
            if win is None and e.get("role") in ("attribution", "kicker"):
                # Layout's own construction, mirrored: an
                # attribution with no window of its own rides the
                # QUOTE's window (layout.mjs: attrWin = a.reveal
                # ? textWindow(attribution) : win), and the
                # EndCard's fixed "NEXT" kicker is part of the
                # CARD's window whether or not the data repeats
                # it. Those two elements bind to the window they
                # provably ride; every other unbindable text is
                # the violation below.
                want = "quote" if e.get("role") == "attribution" \
                    else None
                for w in windows:
                    claims = {c for _k, _t, cl in w["entries"]
                              for c in cl}
                    if want and want in claims:
                        win = w
                        break
                    if not want and claims & {"card", "endcard"}:
                        win = w
                        break
            if win is None:
                # An unbindable text is a VIOLATION, not a skip
                # (v2.7, harvest-5 F18 — the skip-branch family
                # F18/F19/F20, harvest-6 F-1/RT-05): candidates are
                # selected by text membership, so a one-character
                # drift between manifest and shotlist left zero
                # candidates and the element was silently passed.
                # Skipped means "judged by another named gate"
                # (the anchored-count branch above), never "no
                # gate could judge this".
                violations.append({
                    "shot_id": sid, "element": e["id"],
                    "kind": "text_hold_unbound",
                    "detail": "no {reveal, out} window recorded in the "
                              "shotlist props for this text — the "
                              "element binds to no window, so no gate "
                              "has measured its hold (skipped is not "
                              "passed)"})
                continue
            if win.get("unresolved_title_at") is not None \
                    or "unresolved_title_at" in win:
                violations.append({
                    "shot_id": sid, "element": e["id"],
                    "kind": "text_hold_unresolved_title_at",
                    "detail": f"diagram titleAt "
                              f"{win.get('unresolved_title_at')!r} "
                              f"does not resolve to a reveal "
                              f"time; no hold can be computed "
                              f"from an invented onset"})
                continue
            # Window sanity before any hold is computed (v2.7,
            # harvest-6 F-4): an inverted window (reveal [2.0, 1.5])
            # credited a fictional 8.367 s hold here while
            # validate_shotlist failed the same data, and an
            # out past the shot end passed all five window gates.
            # One window semantics, shared with the validator: the
            # window must be ordered and inside the shot.
            rs, re_ = win["reveal"]
            if not (0 - EPS <= rs <= re_ <= win["out"] <= dur + EPS):
                violations.append({
                    "shot_id": sid, "element": e["id"],
                    "kind": "window_bounds",
                    "detail": f"window reveal={win['reveal']} "
                              f"out={win['out']} is inverted or outside "
                              f"the shot duration {dur:.3f}s — no hold "
                              f"can be computed from it"})
                continue
            # Manifest cross-check (v2.9, harvest-7 audit-3
            # #9): the hold above comes from the SHOTLIST's
            # prop window alone — a quote element present for
            # 0.20 s in the manifest passed with a +3.9 s
            # margin because the rendered element's actual
            # presence was never compared. The element must
            # be present across the window it binds to (from
            # its full-reveal point to the window's out,
            # within a frame and a half), and the effective
            # hold is capped by its real presence.
            m_from = e["frames"]["from"] / fps
            m_to = e["frames"]["to"] / fps
            tol = 1.5 / fps
            if m_from > win["reveal"][1] + tol \
                    or m_to < win["out"] - tol:
                violations.append({
                    "shot_id": sid, "element": e["id"],
                    "kind": "text_hold_manifest_mismatch",
                    "detail": f"element is present in the "
                              f"manifest {m_from:.2f}s..{m_to:.2f}s "
                              f"but binds to the prop window "
                              f"reveal={win['reveal']} "
                              f"out={win['out']} — the rendered "
                              f"presence does not cover the "
                              f"window the hold was computed "
                              f"from (v2.9, harvest-7 audit-3 #9)"})
            checked += 1
            need = max(min_hold, word_count(e.get("text")) / wps)
            hold = min(win["out"], m_to) - win["reveal"][1]
            note_margin(hold - need)
            if hold < need - EPS:
                violations.append({
                    "shot_id": sid, "element": e["id"], "kind": "text_hold",
                    "hold_s": round(hold, 3), "required_s": round(need, 3),
                    "detail": f"text holds {hold:.2f}s after full reveal, "
                              f"needs {need:.2f}s of reading time"})
        if stmt_els:
            # Tail rule (layout, words/groups mode): the completed
            # statement rests fully visible >= static_min after the
            # last word's reveal settles (+0.25 s).
            last_at = max(float(wt["at"]) for e in stmt_els
                          for wt in (e.get("wordTimes") or [])) \
                if any(e.get("wordTimes") for e in stmt_els) else None
            if last_at is not None:
                checked += 1
                out_s = min(e["frames"]["to"] for e in stmt_els) / fps
                rest = out_s - (last_at + 0.25)
                note_margin(rest - static_min)
                if rest < static_min - EPS:
                    violations.append({
                        "shot_id": sid, "element": sid + ":statement",
                        "kind": "statement_tail",
                        "hold_s": round(rest, 3),
                        "required_s": static_min,
                        "detail": f"completed statement rests {rest:.2f}s, "
                                  f"needs {static_min:.2f}s (static-first "
                                  f"tail rule)"})
            else:
                # A words/groups-bearing statement element with NO
                # wordTimes anywhere in the shot has no reveal
                # record to measure — that is a violation, not a
                # skip (v2.7, harvest-5 F19).
                violations.append({
                    "shot_id": sid, "element": sid + ":statement",
                    "kind": "statement_no_wordtimes",
                    "detail": "statement element without wordTimes — "
                              "no reveal record to measure, so the "
                              "completed statement's rest is unproven "
                              "(skipped is not passed)"})
    return {"status": "fail" if violations else "pass",
            "checked": checked,
            "min_margin_s": (round(min_margin, 3)
                             if min_margin is not None else None),
            "skipped": skipped, "violations": violations}


def gate_band_draw(mshots, sshots, limits_gates, fps):
    min_draw = float(limits_gates.get("docpage_band_min_draw_s", 0.6))
    violations = []
    checked = 0
    min_seen = None
    for shot in mshots:
        sid = shot["shot_id"]
        bands = [e for e in shot["elements"] if e["kind"] == "band"]
        seen = False
        for b in bands:
            draw = b.get("draw")
            if not draw:
                violations.append({
                    "shot_id": sid, "element": b["id"], "kind": "band_draw",
                    "detail": "band element records no draw window"})
                continue
            seen = True
            checked += 1
            span = float(draw["to"]) - float(draw["from"])
            min_seen = span if min_seen is None else min(min_seen, span)
            out_s = b["frames"]["to"] / fps
            if float(draw["from"]) < 0 - EPS:
                # A draw starting before the shot exists (v2.7,
                # harvest-5 F21): the gate checked span and
                # draw.to only, so draw {from -1.0, to 0.5} passed.
                violations.append({
                    "shot_id": sid, "element": b["id"],
                    "kind": "band_draw_start",
                    "draw_from_s": round(float(draw["from"]), 3),
                    "detail": f"band draw starts at {draw['from']:.2f}s, "
                              f"before the shot begins"})
            if span < min_draw - EPS:
                violations.append({
                    "shot_id": sid, "element": b["id"], "kind": "band_draw",
                    "draw_s": round(span, 3), "required_s": min_draw,
                    "detail": f"band draws on in {span:.2f}s, below the "
                              f"{min_draw:.2f}s minimum"})
            if float(draw["to"]) > out_s + EPS:
                violations.append({
                    "shot_id": sid, "element": b["id"],
                    "kind": "band_draw_end",
                    "draw_end_s": round(float(draw["to"]), 3),
                    "out_s": round(out_s, 3),
                    "detail": f"band draw ends at {draw['to']:.2f}s, after "
                              f"the band leaves at {out_s:.2f}s"})
        if not seen:
            # v2.11 (Class I): the shotlist fallback is gone
            # with its input — props.bandWindow is deleted and
            # the draw window derives in layout, so the
            # manifest band element is the ONLY band timing
            # record. What remains is the v2.9 silent-skip
            # guard, re-keyed on the passage naming: a banded
            # DocPage (props.passage) whose manifest carries
            # no band element was judged by nothing at all.
            if (sshots.get(sid) or {}).get("template") \
                    == "DocPage" \
                    and ((sshots.get(sid) or {}).get("props")
                         or {}).get("passage"):
                violations.append({
                    "shot_id": sid, "element": sid + ":band",
                    "kind": "band_draw_missing",
                    "detail": "the shotlist names a highlight "
                              "passage but the manifest carries "
                              "no band element — the band's draw "
                              "was never rendered or never "
                              "recorded (skipped is not passed)"})
    return {"status": "fail" if violations else "pass",
            "checked": checked,
            "min_draw_s": (round(min_seen, 3)
                           if min_seen is not None else None),
            "violations": violations}


def gate_count_window(mshots, sshots, limits, fps):
    gates = limits.get("gates") or {}
    g = limits.get("global") or {}
    min_win = float(gates.get("count_min_window_s", 1.2))
    wps = float(g.get("hold_words_per_second", 2.5))
    min_hold = float(g.get("min_hold_s", 1.2))
    violations = []
    skipped = []
    checked = 0
    for shot in mshots:
        sid = shot["shot_id"]
        sshot = sshots.get(sid) or {}
        dur = _shot_duration(sshot, shot, fps)
        value = ((sshot.get("props") or {}).get("value") or {})
        anchors = value.get("anchors")
        window = end = None
        vtext = value.get("text")
        vout = value.get("out")
        if anchors:
            window = float(anchors[-1]["at"]) - float(anchors[0]["at"])
            end = float(anchors[-1]["at"])
        elif value.get("count") is not None \
                and value.get("count") is not False \
                and isinstance(value.get("reveal"), list):
            # v2.9 (harvest-7 audit-4): count == 0 is a real
            # counter (a count that starts at zero); the old
            # truthiness test treated it as "no counter" and
            # the value fell through to the static-value skip.
            window = float(value["reveal"][1]) - float(value["reveal"][0])
            end = float(value["reveal"][1])
        else:
            mel = next((e for e in shot["elements"]
                        if e.get("role") == "value" and e.get("anchors")),
                       None)
            if mel is not None:
                anchors = mel["anchors"]
                window = float(anchors[-1]["at"]) - float(anchors[0]["at"])
                end = float(anchors[-1]["at"])
                vtext = mel.get("text")
                vout = mel["frames"]["to"] / fps
        if window is None:
            # An unanchored count value is a violation, not a
            # silent pass (v2.7, harvest-5 F20): a shot carrying a
            # value text (in its props or as a manifest value
            # element) but no timing record anywhere — no anchors,
            # no count window, no reveal window — was silently
            # continued past, so no gate ever measured the count.
            # A value WITH a reveal window but no anchors/count is
            # a static display (E8_58's "0"), not a counter: it is
            # accounted as skipped, with the reason named.
            mel_any = next((e for e in shot["elements"]
                            if e.get("role") == "value"), None)
            if (vtext or mel_any is not None) \
                    and not isinstance(value.get("reveal"), list):
                violations.append({
                    "shot_id": sid, "element": sid + ":value",
                    "kind": "count_unanchored",
                    "detail": "count value carries no timing record "
                              "(no anchors, no count/reveal window) — "
                              "the count was never measured (skipped "
                              "is not passed)"})
            elif vtext or mel_any is not None:
                skipped.append({
                    "shot_id": sid, "element": sid + ":value",
                    "reason": "static value with a reveal window "
                              "but no count — not a counter, "
                              "nothing to measure"})
            continue
        checked += 1
        if window < min_win - EPS:
            violations.append({
                "shot_id": sid, "element": sid + ":value",
                "kind": "count_window", "window_s": round(window, 3),
                "required_s": min_win,
                "detail": f"count animates over {window:.2f}s, below the "
                          f"{min_win:.2f}s minimum (counter flicker rule)"})
        label_text = ((sshot.get("props") or {}).get("label") or {}).get(
            "text") or ""
        need = max(min_hold, word_count(vtext) / wps,
                   word_count(label_text) / wps if label_text else 0)
        out_s = min(float(vout) if vout is not None else dur, dur)
        hold = out_s - end
        if hold < need - EPS:
            violations.append({
                "shot_id": sid, "element": sid + ":value",
                "kind": "count_hold", "hold_s": round(hold, 3),
                "required_s": round(need, 3),
                "detail": f"final value holds {hold:.2f}s, needs "
                          f"{need:.2f}s of reading time"})
    return {"status": "fail" if violations else "pass",
            "checked": checked, "skipped": skipped,
            "violations": violations}


def gate_first_reveal(mshots, max_off, fps):
    max_off = float(max_off)
    violations = []
    checked = 0
    worst = None
    for shot in mshots:
        kinds = {e["kind"] for e in shot["elements"]}
        if kinds & REAL_IMAGE_KINDS:
            continue
        # The gate judges the shot's primary TEXT, not the
        # earliest element of any kind (v2.7, harvest-5 F22): a
        # credit sitting at frame 0 used to mask a main text
        # landing at 2.0 s, because the onset was the MIN over
        # text AND credit elements. Credits are provenance
        # furniture, not the shot's first content.
        texts = [e for e in shot["elements"] if e["kind"] == "text"]
        if not texts:
            continue
        checked += 1
        onset = min(
            float(e["wordTimes"][0]["at"]) if e.get("wordTimes")
            else e["frames"]["from"] / fps for e in texts)
        # Animated diagram/chart content is first visual
        # content too (claim-event scenes open with a node
        # landing before the first spoken word).
        visuals = [e for e in shot["elements"]
                   if e["kind"] in ("icon", "diagram-node", "chart")]
        if visuals:
            onset = min(onset, min(e["frames"]["from"] / fps
                                   for e in visuals))
        if worst is None or onset > worst:
            worst = onset
        if onset > max_off + EPS:
            violations.append({
                "shot_id": shot["shot_id"], "kind": "first_reveal",
                "first_text_s": round(onset, 3), "limit_s": max_off,
                "detail": f"shot has no real-image element and its first "
                          f"text lands at {onset:.2f}s, past the "
                          f"{max_off:.2f}s offset"})
    return {"status": "fail" if violations else "pass",
            "limit_s": max_off, "checked_shots": checked,
            "worst_offset_s": (round(worst, 3) if worst is not None
                               else None),
            "violations": violations}


def compute(shotlist, manifest, limits, spec=None):
    """The window-gates record: {"window_gates": {name: {...}}}."""
    if spec is None:
        spec = _load_spec(DEFAULT_SPEC)
    fps = float((manifest.get("env") or {}).get("fps") or 30)
    gates = limits.get("gates") or {}
    sshots = {s["shot_id"]: s for s in shotlist.get("shots", [])}
    mshots = manifest.get("shots", [])
    result = {
        "plate_lead": gate_plate_lead(
            mshots, spec["render_checks"]["plate_max_lead_s"],
            fps),
        "text_hold": gate_text_hold(mshots, sshots, limits, fps),
        "band_draw": gate_band_draw(mshots, sshots, gates, fps),
        "count_window": gate_count_window(mshots, sshots, limits, fps),
        "first_reveal": gate_first_reveal(
            mshots, spec["first_reveal"]["max_offset_s"],
            fps),
    }
    # v2.11 (Class M1, F-42): a gate whose measured set is
    # empty did not earn "pass". What it earns depends on
    # the stage data (the status model's one rule):
    #   * its SUBJECT exists in the data but nothing was
    #     measured -> INCOMPLETE (the check did not run);
    #   * its subject is absent from the data entirely (an
    #     episode with no bands has no band windows to judge)
    #     -> NOT_APPLICABLE, derived here from the data,
    #     never declared by the gate.
    # (The manifest-parity block below still overrides any
    # status to "fail": a mismatched pair is bad data, not
    # an unrun check.)
    _count_keys = {"plate_lead": "checked_pairs",
                   "text_hold": "checked",
                   "band_draw": "checked",
                   "count_window": "checked",
                   "first_reveal": "checked_shots"}
    _elements = [e for s in mshots for e in s.get("elements", [])]
    _subjects = {
        "plate_lead": any(
            e.get("kind") == "plate"
            and not str(e.get("id", "")).endswith(":chart-plate")
            for e in _elements),
        "text_hold": any(e.get("kind") in ("text", "credit")
                         for e in _elements)
            or any((s.get("props") or {}).get("statement")
                   for s in sshots.values()),
        "band_draw": any(e.get("kind") == "band" for e in _elements)
            or any((s.get("props") or {}).get("bandWindow")
                   or (s.get("props") or {}).get("band")
                   for s in sshots.values()),
        "count_window": any(
            ((s.get("props") or {}).get("value") or {}).get("anchors")
            or ((s.get("props") or {}).get("value") or {}).get(
                "count") is not None
            for s in sshots.values())
            or any(e.get("role") == "value" and e.get("anchors")
                   for e in _elements),
        # first_reveal's subject, by the gate's own skip
        # rules: a shot with NO real-image element (the
        # image would be its first content) but with text.
        "first_reveal": any(
            not ({e.get("kind") for e in s.get("elements", [])}
                 & REAL_IMAGE_KINDS)
            and any(e.get("kind") == "text"
                    for e in s.get("elements", []))
            for s in mshots),
    }
    for _name, _key in _count_keys.items():
        _g = result[_name]
        if _g["status"] == "pass" and not _g.get(_key):
            _g["status"] = ("incomplete" if _subjects[_name]
                            else "not_applicable")
    # Manifest parity (v2.9, harvest-7 audit-5 B-F7): the
    # gates judge the shots the MANIFEST carries — a shotlist
    # shot missing from the manifest silently narrowed the
    # judged set (E8's sealed data minus E8_09 flipped
    # plate_lead from FAIL to PASS), and an extra manifest
    # shot is just as unaccounted. A set mismatch fails
    # EVERY gate, in both directions, so no verdict from a
    # mismatched pair is ever a clean pass.
    s_ids = set(sshots)
    m_ids = {s["shot_id"] for s in mshots}
    if s_ids != m_ids:
        for sid in sorted(s_ids ^ m_ids):
            where = "shotlist" if sid in s_ids else "manifest"
            detail = (f"shot {sid} is in the {where} but not "
                      f"the other — the gates judge the "
                      f"manifest's shot set, so this shot's "
                      f"windows are unjudged (v2.9, harvest-7 "
                      f"audit-5 B-F7)")
            for g in result.values():
                g["violations"].append({
                    "shot_id": sid, "kind": "manifest_parity",
                    "detail": detail})
                g["status"] = "fail"
    # Scope stamp (CR PR #8): these verdicts derive from
    # authored windows and layout-manifest endpoints —
    # preflight data, not rendered-frame evidence. A PASS
    # here is planning validation; it must never be
    # consumed as final proof of readable on-screen
    # duration. Verdicts/statuses are unchanged.
    for g in result.values():
        g["scope"] = "preflight-data"
        g["evidence"] = "preflight-data"
    return {"window_gates": result,
            "scope": "preflight-data",
            "evidence": "preflight-data"}


def all_pass(record):
    return all(g.get("status") == "pass"
               for g in record["window_gates"].values())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shotlist", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--limits", default=str(DEFAULT_LIMITS))
    ap.add_argument("--spec", default=str(DEFAULT_SPEC))
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    shotlist = json.loads(Path(args.shotlist).read_text(encoding="utf-8"))
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    limits = json.loads(Path(args.limits).read_text(encoding="utf-8"))
    record = compute(shotlist, manifest, limits,
                     spec=_load_spec(args.spec))
    text = json.dumps(record, indent=1) + "\n"
    if args.out:
        # K2a (W-15): the record's bytes are its canonical
        # encoding on every OS — binary write, never a text
        # stream that could translate newlines.
        Path(args.out).write_bytes(text.encode("utf-8"))
    else:
        sys.stdout.write(text)
    for name, g in record["window_gates"].items():
        print(f"window gate {name}: {g['status'].upper()}"
              + (f" ({len(g['violations'])} violation(s))"
                 if g["violations"] else ""), file=sys.stderr)
        for v in g["violations"]:
            print(f"  - {v.get('shot_id')}: {v.get('detail')}",
                  file=sys.stderr)
    # v2.11 status model: FAIL exits 1; a run whose only
    # non-pass gates are INCOMPLETE exits 3 — and a run in
    # which NO gate measured anything (empty input: every
    # gate not_applicable) is INCOMPLETE as a whole, never
    # a vacuous exit 0.
    statuses = [g["status"] for g in record["window_gates"].values()]
    if "fail" in statuses:
        return 1
    if "incomplete" in statuses:
        return 3
    if all(s == "not_applicable" for s in statuses):
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
