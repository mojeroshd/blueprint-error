#!/usr/bin/env python3
"""FROZEN FORMAT — spec <-> manifest parity check
(programme item (h); the NumberCard kicker class).

THE DEFECT THIS CLOSES: a shot's data can carry a field
that the layout never draws, and nothing notices. E14's
six NumberCards (E14_02/04/31/33/54/70) each carried a
props.kicker ("THE CONTRACT · FEBRUARY 8, 1895", ...) —
the NumberCard layout consumes value + label only, so the
kicker text the author wrote to be seen was silently
dropped: no element in the manifest carries it, no gate
compared the two lists. The same shape recurred in the
re-attack rounds (a PhotoCard card.kicker the template
never renders). A carried-but-never-rendered field is a
lie in the spec: the packet says the shot contains
something the film does not show.

WHAT THIS CHECK JUDGES, per shot, over a (shotlist,
manifest) pair — the two artefacts still_preflight already
holds before any render:

  * CARRIED -> RENDERED: every display-text field the
    shot data carries (props.kicker, props.source,
    value/label/title/caption .text, card.title/subline/
    kicker, quote.text, attribution.text, statement.text,
    and the shot-level credit) must appear in the shot's
    manifest elements — exactly, or as the whole from
    which the layout's wrapped/split line elements are
    cut. A carried field that appears in NO element is
    named: carried but never rendered.
  * RENDERED -> DECLARED: every text element the layout
    emitted must trace to a carried field, or be a waived
    format constant (the EndCard kicker: layout draws the
    format's fixed NEXT from limits, not from shot data —
    waived on THIS side only; a carried card.kicker is
    still judged on the carried side, where a text that
    differs from the drawn constant is named).
  * CLASSIFICATION (fail-closed): every leaf under props
    must be either a display field above or a declared
    non-display field (chart/flow data subtrees,
    band_derived measurement records, the band_none
    declaration, timing/config subkeys of the display
    containers). An unclassified carried field is named —
    a future field cannot ride along unjudged the way the
    kicker did; it must be classified here, as display
    (and then parity-judged) or as data (with its reason
    recorded below).

SCOPE (deliberate): chart-internal data labels (points,
segments, events inside the chart element's geometry)
are data consumed by the chart builders and judged by
the chart checks; this check judges the authored display
fields that map to manifest text elements. The chart's
own title (title.text) and source (props.source -> the
credit element) ARE in scope.

ERA: refusals bind for episodes >= PARITY_FROM_EPISODE
(15) — the episode-number keying the claim-binding and
coverage rules already use. Earlier packets (E14's
included) are reported as findings, never re-judged: the
check names E14's six kickers as a recorded finding and
changes no sealed verdict.

Used by still_preflight (spec-parity layer),
design_precheck (the classification half, at authoring
time) and tools/spec_parity_negative_tests.py.
Pure stdlib.
"""
import argparse
import json
import re
import sys
from pathlib import Path

PARITY_FROM_EPISODE = 2  # era skip removed 2026-12-25: binds from E2

# Display containers: prop objects whose named subkeys are
# authored display text. Every OTHER subkey of these
# containers is timing/config data (reveal windows, count
# anchors, zones, word/group decompositions) — consumed by
# the layout as instructions, never drawn as text.
_DISPLAY_SUBKEYS = {
    "value": {"text"},
    "label": {"text"},
    "title": {"text"},
    "caption": {"text"},
    "card": {"title", "subline", "kicker"},
    "quote": {"text"},
    "attribution": {"text"},
    "statement": {"text"},
}

# Top-level props keys that are themselves display text.
_DISPLAY_SCALARS = {"kicker", "source"}

# Top-level props keys whose whole subtree is data or a
# declaration, never display text. Each carries its reason:
_DATA_SUBTREES = {
    "chart": "chart data (series/points/segments/events) — "
             "consumed by the chart builders, judged by "
             "the chart checks",
    "flow": "MoneyFlow flow data — consumed by the chart "
            "builders, judged by the chart checks",
    "band_derived": "the pool stage's measured band record "
                    "(provenance + geometry), not display "
                    "text",
    "crop": "DocPage excerpt geometry",
    "passage": "DocPage passage selection (line range)",
    "path": "MapShot route path (unit-square points) — "
            "drawn as the route line inside the map "
            "element's geometry, judged by the geometry "
            "checks",
    "icons": "DELETED floating-icon declarations — layout "
             "rejects props.icons; a shotlist carrying it "
             "fails the validator/layout, never paints",
    "diagram": "scene-as-event diagram (DocPage legacy or "
               "hero loop/chain/web) — "
               "node text is layout text, judged by the "
               "event-overlap gate",
    "compare": "scene-as-event NumberCard comparison — "
               "values/labels/delta are layout text, "
               "judged by the event-overlap gate",
    "parallax": "scene-as-event parallax layer files/depths",
    "camera_path": "scene-as-event keyed camera path",
    "faces": "declared face boxes guarding event elements",
    "words": "narration word beats for event timing",
}
_DATA_SCALARS = {
    "band_none": "declaration, not a visual prop "
                 "(contracts.json, friction 258)",
    "camera_move": "DocPage camera-move enum",
    "camera": "the backdrop camera spec — layout's "
              "cameraFor reads it into the photo element's "
              "camera, geometry not text",
    "focal": "the focal point {x, y} — layout's focalFor "
             "reads it into the photo element, geometry "
             "not text",
    "focus": "DocPage focus geometry (the point/region "
             "the camera move follows)",
    "docAspect": "the document page's measured aspect "
                 "(w/h) the DocPage layout requires",
    "pathWindow": "MapShot route draw window (reveal/out "
                  "timing for props.path)",
}

# Elements the layout emits from format constants rather
# than shot data: (template, role) -> reason. A carried
# field of the same name is still judged on the carried
# side; this waiver covers only the emitted side.
WAIVED_ELEMENTS = {
    ("EndCard", "kicker"):
        "the EndCard kicker is the format's fixed NEXT "
        "(limits templates.EndCard kicker_text), drawn "
        "whether or not the shot data carries one",
}

# Storytelling shot templates (owner 2027-01-01): their display
# text is painted from the story element's geometry labels, one label
# per authored field (wrapped lines keep the field's whole text).
STORY_DISPLAY = {
    "DossierCastGrid": {"scalars": {"title", "kicker", "source"},
                        "member": {"name", "role", "keyFact"}},
    "PrimaryArtifactCard": {"scalars": {
        "text", "authorName", "authorHandle", "timestamp",
        "exhibitLabel", "from", "to", "cc", "subject", "publication",
        "section", "dek", "byline", "court", "caseCaption",
        "caseNumber", "documentTitle", "filedDate", "pageLabel",
        "source"}},
    # Second storytelling set (owner 2027-01-01): list items carry
    # (display keys, data keys); a highlight's annotation is display.
    "FlowNetworkDiagram": {"scalars": {"kicker", "title", "source"},
                           "lists": {
                               "nodes": ({"label", "role"},
                                         {"id", "icon", "tone", "x", "y"}),
                               "edges": ({"label", "value", "warning"},
                                         {"from", "to", "broken", "curve",
                                          "tone"})}},
    "MapLocationZoom": {"scalars": {"kicker", "source"},
                        "lists": {
                            "stops": ({"name", "date", "caption"},
                                      {"lon", "lat", "zoom", "holdFrames",
                                       "pinTone"}),
                            "overlays": ({"label"}, {"kind", "points"})}},
    "CodeSpecTerminal": {"scalars": {"kicker", "windowTitle", "source"},
                         "lists": {
                             "highlights": (set(),
                                            {"line", "fromFrame", "toFrame",
                                             "match", "tone"})}},
}
STORY_DATA = {
    "layout": "DossierCastGrid layout enum (grid | sequential)",
    "activeIndex": "DossierCastGrid static spotlight index",
    "spotlight": "DossierCastGrid timed spotlight cues (frames)",
    "holdFrames": "DossierCastGrid sequential hold (frames)",
    "revealDelay": "DossierCastGrid reveal timing (frames)",
    "staggerFrames": "DossierCastGrid reveal stagger (frames)",
    "grainOpacity": "storytelling film-grain opacity",
    "variant": "PrimaryArtifactCard variant enum",
    "highlightPhrase": "a substring of props.text (the highlight "
                       "selection, painted inside the body label; "
                       "layout refuses a phrase not in the text)",
    "highlightOccurrence": "which repeat of the phrase",
    "highlightColor": "highlight marker token (gold | crimson)",
    "highlightStartFrame": "highlight timing (frames)",
    "highlightDurationFrames": "highlight timing (frames)",
    "avatarSrc": "tweet avatar pool file (image, not text)",
    "verified": "tweet verified badge flag (a glyph, not text)",
    "metrics": "tweet metrics — painted as '<value> <Label>' "
               "metric labels from the story geometry",
    "driftIntensity": "PrimaryArtifactCard 3D drift amount",
    "startFrame": "storytelling timing (frames)",
    "stepFrames": "FlowNetworkDiagram edge cadence (frames)",
    "drawFrames": "FlowNetworkDiagram edge draw time (frames)",
    "edgeStarts": "FlowNetworkDiagram beat-timed edge starts (frames)",
    "arriveFrames": "MapLocationZoom beat-pinned stop arrivals (frames)",
    "revealNodes": "FlowNetworkDiagram node reveal enum",
    "flowParticles": "FlowNetworkDiagram particle flag",
    "introFrames": "MapLocationZoom timing (frames)",
    "travelFrames": "MapLocationZoom timing (frames)",
    "showRoutes": "MapLocationZoom route flag",
    "showBorders": "MapLocationZoom border flag",
    "language": "CodeSpecTerminal tokenizer enum (the badge word)",
    "code": "CodeSpecTerminal excerpt — painted row by row from "
            "props.code verbatim (rows scroll; each row's fit is "
            "judged by layout)",
    "firstLineNumber": "CodeSpecTerminal gutter start (format)",
    "reveal": "CodeSpecTerminal reveal enum",
    "lineRevealFrames": "CodeSpecTerminal reveal cadence (frames)",
    "maxVisibleLines": "CodeSpecTerminal window rows",
}
# Storytelling labels drawn from format constants or derived from
# a carried field rather than copied from one (emitted side only).
STORY_WAIVED_ROLES = {
    "index": "card number / 'NN / NN' counter (format)",
    "monogram": "initials derived from the member name",
    "avatar-initials": "initials derived from props.authorName",
    "roster": "last name derived from the member name",
    "line-number": "filing line numbers (format)",
    "field-label": "email row labels From/To/Cc/Sent/Subject (format)",
    "kicker": "the 'Email message' header (format); the cast kicker "
              "is still judged on the carried side",
    "stamp": "the FILED stamp word (format); filedDate / "
             "exhibitLabel are judged on the carried side",
    "metric": "'<value> <Label>' built from props.metrics",
    "status": "the member status label, upper-cased",
    "coords": "the stop's coordinate line, derived from lon/lat",
    "badge": "the code window's language / tty badge (enum)",
    "spec-label": "the 'Specification' title-bar word (format)",
    "code": "a row of props.code (verbatim, indent as a column stop)",
    "warning-head": "the broken edge's label, or the format's "
                    "'Broken link'",
}

_MIN_SUBSTRING = 12


def _norm(text):
    return re.sub(r"\s+", " ", str(text)).strip().casefold()


def classify_carried(shot):
    """Split one shot's carried fields into display leaves
    and unclassified paths.

    Returns (leaves, unclassified): leaves is a list of
    (path, text) display-text fields the parity check must
    find in the manifest; unclassified is a list of prop
    paths that are neither display fields nor declared
    non-display data — the fail-closed half of the check,
    usable without a manifest (design time)."""
    leaves = []
    unclassified = []
    props = shot.get("props") or {}
    if not isinstance(props, dict):
        return leaves, ["props (not an object)"]
    story = STORY_DISPLAY.get(shot.get("template"))
    if story is not None:
        for key, value in props.items():
            path = f"props.{key}"
            if key in story["scalars"]:
                if isinstance(value, str):
                    leaves.append((path, value))
                else:
                    unclassified.append(f"{path} (a display field "
                                        f"carrying a "
                                        f"{type(value).__name__}, "
                                        f"not text)")
            elif key == "members" and "member" in story \
                    and isinstance(value, list):
                for i, m in enumerate(value):
                    if not isinstance(m, dict):
                        unclassified.append(f"{path}[{i}]")
                        continue
                    for sub, sv in m.items():
                        if sub in story["member"] and isinstance(sv, str):
                            leaves.append((f"{path}[{i}].{sub}", sv))
                        elif sub == "status" and isinstance(sv, dict) \
                                and isinstance(sv.get("label"), str):
                            leaves.append((f"{path}[{i}].status.label",
                                           sv["label"]))
                        elif sub == "photoSrc":
                            continue  # portrait pool file (image)
                        elif sub not in story["member"]:
                            unclassified.append(f"{path}[{i}].{sub}")
            elif key in story.get("lists", {}) and isinstance(value, list):
                disp, data = story["lists"][key]
                for i, it in enumerate(value):
                    if not isinstance(it, dict):
                        unclassified.append(f"{path}[{i}]")
                        continue
                    for sub, sv in it.items():
                        if sub in disp and isinstance(sv, str):
                            leaves.append((f"{path}[{i}].{sub}", sv))
                        elif sub in data:
                            continue
                        elif sub == "annotation" and key == "highlights" \
                                and isinstance(sv, dict):
                            for ak, av in sv.items():
                                if ak in ("label", "title", "body") \
                                        and isinstance(av, str):
                                    leaves.append(
                                        (f"{path}[{i}].annotation.{ak}", av))
                                else:
                                    unclassified.append(
                                        f"{path}[{i}].annotation.{ak}")
                        else:
                            unclassified.append(f"{path}[{i}].{sub}")
            elif key in STORY_DATA:
                continue
            else:
                unclassified.append(path)
        credit = shot.get("credit")
        if credit is not None:
            leaves.append(("credit", credit))
        return leaves, unclassified

    def leaf(path, value):
        if isinstance(value, str):
            leaves.append((path, value))
        else:
            unclassified.append(
                f"{path} (a display field carrying a "
                f"{type(value).__name__}, not text)")

    for key, value in props.items():
        path = f"props.{key}"
        if key in _DISPLAY_SCALARS:
            leaf(path, value)
        elif key in _DISPLAY_SUBKEYS:
            # Hero-diagram host: statement/quote/attribution bars
            # are suppressed by design (owner 2026-12-14, one
            # headline + diagram); the prop remains narration
            # timing/fidelity data, not display text.
            if key in ("statement", "quote", "attribution") \
                    and ((props.get("diagram") or {}).get("layout")):
                continue
            if not isinstance(value, dict):
                unclassified.append(
                    f"{path} (a display container carrying "
                    f"a {type(value).__name__}, not an "
                    f"object)")
                continue
            for sub, subval in value.items():
                if sub in _DISPLAY_SUBKEYS[key]:
                    leaf(f"{path}.{sub}", subval)
                # every other subkey is timing/config data
                # of the container (see _DISPLAY_SUBKEYS).
        elif key in ("diagram", "compare"):
            # Scene-as-event display text lives inside these
            # subtrees: diagram title + node text/sub/valueText,
            # compare item label/text + delta.
            # Everything else there is timing/geometry data.
            if key == "diagram" and isinstance(value, dict):
                if isinstance(value.get("title"), str):
                    leaf(f"{path}.title", value["title"])
                for i, nd in enumerate(value.get("nodes") or []):
                    if isinstance(nd, dict):
                        for sub in ("text", "sub", "valueText"):
                            if isinstance(nd.get(sub), str):
                                leaf(f"{path}.nodes[{i}].{sub}", nd[sub])
            elif key == "compare" and isinstance(value, dict):
                if isinstance(value.get("title"), str):
                    leaf(f"{path}.title", value["title"])
                for i, it in enumerate(value.get("items") or []):
                    if isinstance(it, dict):
                        for sub in ("label", "text"):
                            if isinstance(it.get(sub), str):
                                leaf(f"{path}.items[{i}].{sub}", it[sub])
                delta = value.get("delta")
                if isinstance(delta, dict) and isinstance(delta.get("text"), str):
                    leaf(f"{path}.delta.text", delta["text"])
        elif key in _DATA_SUBTREES or key in _DATA_SCALARS:
            continue
        else:
            unclassified.append(path)
    credit = shot.get("credit")
    if credit is not None:
        leaf("credit", credit)
    return leaves, unclassified


def _matches(leaf_norm, element_norms, joined_norm):
    if leaf_norm in element_norms:
        return True
    if len(leaf_norm) >= _MIN_SUBSTRING \
            and leaf_norm in joined_norm:
        return True
    return any(len(e) >= _MIN_SUBSTRING and e in leaf_norm
               for e in element_norms)


def _element_matches(enorm, leaf_norms, leaf_joined):
    """The emitted side: an element's text traces to a
    carried field when it is equal to one, or is a
    constituent of one — the layout cuts a statement or
    quote into line elements, and a short closing line
    ('he asked.') is a substring of the shot's own
    statement text. The 6-char floor keeps a stray short
    word from tracing to an unrelated long field."""
    if enorm in leaf_norms:
        return True
    if len(enorm) >= _MIN_SUBSTRING and enorm in leaf_joined:
        return True
    if len(enorm) >= 6 and enorm in leaf_joined:
        return True
    return any(len(lf) >= _MIN_SUBSTRING and lf in enorm
               for lf in leaf_norms)


def check(shotlist_doc, manifest_doc):
    """(divergences, items_checked) over a (shotlist,
    manifest) pair. Every divergence names the shot, its
    template, and the field or element that diverges."""
    divergences = []
    checked = 0
    manifest_shots = {s.get("shot_id"): s
                      for s in manifest_doc.get("shots", [])}
    for shot in shotlist_doc.get("shots", []):
        sid = shot.get("shot_id") or "shot"
        tpl = shot.get("template") or "?"
        leaves, unclassified = classify_carried(shot)
        for path in unclassified:
            divergences.append(
                f"{sid} ({tpl}): carried field {path} is "
                f"neither a declared display field nor "
                f"declared non-display data for this format "
                f"— the layout's consumption of it is "
                f"unproven (spec parity, programme item (h))")
            checked += 1
        mshot = manifest_shots.get(sid)
        if mshot is None:
            if leaves:
                divergences.append(
                    f"{sid} ({tpl}): the shot carries "
                    f"{len(leaves)} display field(s) but "
                    f"has no manifest entry — parity cannot "
                    f"be measured")
            continue
        elements = [el for el in mshot.get("elements", [])
                    if isinstance(el.get("text"), str)
                    and el.get("text").strip()]
        # Storytelling element: its painted labels are its text
        # elements (story geometry, one label per field).
        for el in mshot.get("elements", []):
            if el.get("kind") == "story":
                for lb in (el.get("geometry") or {}).get("labels") or []:
                    if isinstance(lb.get("text"), str) and lb["text"].strip():
                        elements.append({"kind": "story-label",
                                         "role": lb.get("role"),
                                         "text": lb["text"]})
        element_norms = [_norm(el["text"]) for el in elements]
        joined = " ".join(element_norms)
        for path, text in leaves:
            checked += 1
            if not _matches(_norm(text), element_norms,
                            joined):
                divergences.append(
                    f"{sid} ({tpl}): carried field {path} "
                    f"({text!r}) appears in no manifest "
                    f"element — the shot data says the "
                    f"shot contains it and the layout "
                    f"never draws it (spec parity, "
                    f"programme item (h))")
        leaf_norms = [_norm(t) for _, t in leaves]
        leaf_joined = " ".join(leaf_norms)
        for el in elements:
            checked += 1
            role = el.get("role")
            if (tpl, role) in WAIVED_ELEMENTS:
                continue
            if el.get("kind") == "story-label" \
                    and role in STORY_WAIVED_ROLES:
                continue
            enorm = _norm(el["text"])
            if not _element_matches(enorm, leaf_norms,
                                    leaf_joined):
                divergences.append(
                    f"{sid} ({tpl}): manifest element "
                    f"(kind {el.get('kind')!r}, role "
                    f"{role!r}) carries text "
                    f"{el['text']!r} that no carried "
                    f"display field declares — rendered "
                    f"but undeclared (spec parity, "
                    f"programme item (h))")
    return divergences, checked


def episode_number(shotlist_doc):
    """The episode number the parity era keys on: the
    shotlist's declared episode slug ('e14-panic-1893' ->
    14), else the consistent E## prefix of its shot ids,
    else None. Mirrors validate_shotlist._episode_number /
    _shot_id_episode."""
    ep = (shotlist_doc or {}).get("episode")
    if isinstance(ep, str):
        m = re.match(r"e(\d+)\b", ep.strip().lower())
        if m:
            return int(m.group(1))
    nums = set()
    for s in (shotlist_doc or {}).get("shots") or []:
        sid = s.get("shot_id") if isinstance(s, dict) else None
        if isinstance(sid, str):
            m = re.match(r"E(\d+)[_-]", sid)
            if m:
                nums.add(int(m.group(1)))
    return nums.pop() if len(nums) == 1 else None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shotlist", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--report-only", action="store_true",
                    help="print divergences as findings and "
                         "exit 0 (the pre-era mode: named, "
                         "never a refusal)")
    args = ap.parse_args(argv)
    shotlist_doc = json.loads(Path(args.shotlist).read_text())
    manifest_doc = json.loads(Path(args.manifest).read_text())
    divergences, checked = check(shotlist_doc, manifest_doc)
    ep = episode_number(shotlist_doc)
    for d in divergences:
        print(f"{'FINDING' if args.report_only else 'FAIL'} {d}")
    print(f"spec parity: {checked} field(s)/element(s) "
          f"judged, {len(divergences)} divergence(s), "
          f"episode {ep if ep is not None else 'undeclared'} "
          f"(refusals bind from episode "
          f"{PARITY_FROM_EPISODE})")
    if args.report_only:
        return 0
    if divergences and (ep is None
                        or ep >= PARITY_FROM_EPISODE):
        return 1
    if divergences:
        print("spec parity: divergences predate the "
              "episode-15 era — recorded as findings, not "
              "a refusal (re-run with --report-only to "
              "list them without the era note)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
