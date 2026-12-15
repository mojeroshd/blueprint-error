#!/usr/bin/env python3
"""FROZEN FORMAT — the ASSET MIX of an episode, computed from
shotlist + pool DATA (no pixels). Post-E8 fix build, workstream
W2 (owner catch, measured 2026-11-24).

The owner, watching E7/E8, caught what no gate measured: the
newspaper page had become the episode's default wallpaper. On
E8's sealed data the mix is 45 of 66 shots / 66.5% of runtime
TEXT PAGES (44 of them newspaper), used mostly as FLAT BACKING
under statements/cards/charts; only 1 shot is a true DocPage
subject treatment; text-page flat backing is 64.7% of runtime;
non-text imagery is 24.2% (7 portraits, 6 place engravings,
2 maps); graphics-only is 9.3%. This module is the shared
data-level contract for that measurement: still_preflight.py
embeds its output in the preflight record as a sibling section
next to window_gates, and the episode-state gate (D15) reads
text_flat_pct back from that bound record.

Buckets (every shot lands in exactly one; counted by shots AND
by runtime seconds, with pct of total runtime):

  TEXT_PAGES_SUBJECT — a pool document (content_class
    "document", a text page) under the DocPage template: the
    page IS the subject of the shot.
  TEXT_PAGES_FLAT — a pool document under any other template:
    the page is flat backing under a statement/card/chart.
  PEOPLE — a pool photograph the identity audit read as a
    portrait of a person (the prose test below).
  MAPS — a pool map (content_class "map"), or a MapShot shot.
  OBJECTS_PLACES — any other pool photograph: objects, places,
    buildings, streets, engravings of scenes.
  GRAPHICS_ONLY — no pool asset at all: the shot is pure
    motion graphics / typography.

Classification: a shot's pool entry resolves via asset_id ->
pool entry, falling back to the shot's asset.file matched
against the pool entries' files. A resolved entry's
content_class decides, with the template breaking the
document tie (DocPage = subject) and naming maps. When a shot
resolves by asset_id and also records its own asset.file, the
two files must agree — a mismatch is a hard data failure
(v2.6, red-team F2), never a silent reclassification.

PEOPLE prose test: the SAME test as workstream F's
is_photo_subject in tools/validate_shotlist.py — a photograph
whose identity_as_read matches
/portrait|miniature|bust|head[- ]and[- ]shoulders/i. The audit
prose is the reading of record, so the seam is the same too:
an audit that describes a portrait without the scope words
lands in OBJECTS_PLACES.

This module only MEASURES. The 40% flat-backing cap is the
episode-state gate's (docs/STAGE_RULES.md, D15); the CLI exit
code reflects computation only (0 on success).

It also measures the TEMPLATE/MOTION mix (owner orders
2026-12-13, RULES S23/S24; E19-E21 evidence: Kinetic+Quote
were 53/85, 56/92 and 56/80 non-EndCard shots, and most E21
"diagrams" were two/three boxes with too few edges to show a
mechanism): per-template shot counts, the slideshow share
(KineticStatement/QuoteCard shots carrying no qualifying
event), and diagram quality. A qualifying event is a
CONNECTED diagram with >=3 nodes, one step per node and
edges that actually connect every node into one component,
or a >=2-item compare, or >=2 parallax layers, or a
>=2-key camera_path. Floating icons are DELETED (owner
2026-12-14) and never count as motion; a two-box diagram, a
'dials' diagram, a diagram whose edges do not connect its
nodes, faces alone and a transition alone are NOT motion.
This module is the ONE motion definition; the blocking cap
lives in validate_shotlist.check_motion_mix (from Episode
21, unpublished — E21 is judged, closed episodes never are);
this
record is what the scene station reads (still_preflight embeds
it, so the production-line scenes_built tick carries it).

Usage:
  python3 tools/asset_mix.py --shotlist S --pool P [--out O]
Writes {"asset_mix": {...}} (to --out, else stdout).
"""
from __future__ import annotations

import argparse
import json
import re as _re
import sys
from pathlib import Path

BUCKETS = ("TEXT_PAGES_SUBJECT", "TEXT_PAGES_FLAT", "PEOPLE",
           "MAPS", "OBJECTS_PLACES", "GRAPHICS_ONLY")

# The portrait prose test — identical scope words to
# validate_shotlist.is_photo_subject (workstream F): the pool
# identity audit's identity_as_read names the likeness a
# portrait / miniature / bust / head-and-shoulders.
_PORTRAIT_WORDS = _re.compile(
    r"portrait|miniature|bust|head[- ]and[- ]shoulders", _re.I)


def is_person(entry) -> bool:
    """True when a pool photograph's identity audit read it as
    a portrait of a person (validate_shotlist.is_photo_subject,
    same test, same seam)."""
    if not entry or entry.get("content_class") != "photograph":
        return False
    return bool(_PORTRAIT_WORDS.search(entry.get("identity_as_read") or ""))


def _pool_assets(pool):
    """The pool's {id: entry} map (pool.json wraps it in
    "assets"; a bare map is accepted too)."""
    if isinstance(pool, dict) and isinstance(pool.get("assets"), dict):
        return pool["assets"]
    return pool if isinstance(pool, dict) else {}


def _resolve(shot, assets, by_file):
    """The shot's pool entry: asset_id first, then the shot's
    recorded asset.file matched against pool files.

    IDENTITY CHECK (v2.6, red-team F2): when the shot resolves
    by asset_id AND names its own asset.file, the two must
    agree. Before v2.6 the entry's file was never compared, so
    a text-page file wearing a photograph's asset_id classified
    as OBJECTS_PLACES — the D15 flat-backing cap was defeated
    by relabelling alone (fixture: text_flat_pct 50.0 -> 0.0).
    A mismatch is a hard data failure naming the shot, never a
    silent reclassification."""
    aid = shot.get("asset_id")
    if isinstance(aid, str) and aid in assets:
        entry = assets[aid]
        asset = shot.get("asset")
        shot_file = asset.get("file") if isinstance(asset, dict) \
            else None
        if shot_file is not None and entry.get("file") != shot_file:
            raise ValueError(
                f"asset identity mismatch on shot "
                f"{shot.get('shot_id')}: asset_id {aid!r} resolves "
                f"to pool file {entry.get('file')!r} but the shot "
                f"records asset.file {shot_file!r} — the pool "
                f"entry and the shot disagree about which file "
                f"the shot shows; refusing to classify")
        return entry
    asset = shot.get("asset")
    if isinstance(asset, dict):
        entry = by_file.get(asset.get("file"))
        if entry is not None:
            return entry
    return None


def classify_shot(shot, assets, by_file) -> str:
    """One shot -> one bucket (see the module docstring)."""
    entry = _resolve(shot, assets, by_file)
    if entry is None:
        return "GRAPHICS_ONLY"
    cc = entry.get("content_class")
    template = shot.get("template")
    if cc == "document":
        return ("TEXT_PAGES_SUBJECT" if template == "DocPage"
                else "TEXT_PAGES_FLAT")
    if cc == "map" or template == "MapShot":
        return "MAPS"
    if cc == "photograph":
        return "PEOPLE" if is_person(entry) else "OBJECTS_PLACES"
    # An entry whose content_class is none of the pool schema's
    # three classes carries no readable image the mix can name;
    # it counts with the graphics-only shots rather than being
    # silently dropped.
    return "GRAPHICS_ONLY"


def _duration(shot) -> float:
    dur = shot.get("duration_s")
    if isinstance(dur, (int, float)) and not isinstance(dur, bool):
        return float(dur)
    return float(shot["end"]) - float(shot["start"])


SLIDESHOW_TEMPLATES = ("KineticStatement", "QuoteCard")


def diagram_quality(shot) -> str | None:
    """None: no diagram. 'qualified': >=3 nodes, one step per
    node, and edges that CONNECT every node into one
    component (a connected mechanism, not two boxes with an
    arrow, and not >=nodes-1 edges clustered on a subset
    leaving a node stranded). 'dials' layout and 2-node
    chains are fake by construction (deleted classes).
    'fake': a diagram is declared but does not meet that —
    it counts as slideshow, never as motion."""
    props = shot.get("props") if isinstance(shot, dict) else None
    dg = props.get("diagram") if isinstance(props, dict) else None
    if dg is None:
        return None
    if not isinstance(dg, dict):
        return "fake"
    nodes = dg.get("nodes")
    edges = dg.get("edges")
    steps = dg.get("steps")
    n = len(nodes) if isinstance(nodes, list) else 0
    e = len(edges) if isinstance(edges, list) else 0
    texts = [str(x.get("text", "")).strip().lower()
             for x in nodes if isinstance(x, dict)] \
        if isinstance(nodes, list) else []
    if dg.get("layout") == "dials":
        return "fake"
    # Edge endpoints: {from,to} dicts or [from,to] pairs.
    pairs = []
    if isinstance(edges, list):
        for ed in edges:
            if isinstance(ed, dict):
                a, b = ed.get("from"), ed.get("to")
            elif isinstance(ed, (list, tuple)) and len(ed) == 2:
                a, b = ed
            else:
                continue
            if isinstance(a, int) and isinstance(b, int) \
                    and 0 <= a < n and 0 <= b < n and a != b:
                pairs.append((a, b))
    # Connectivity: union-find over the declared edges; every
    # node must land in ONE component. Edge COUNT alone is
    # not connection (3 edges among nodes 0-2 strand node 3).
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in pairs:
        parent[find(a)] = find(b)
    connected = n >= 3 and len({find(i) for i in range(n)}) == 1
    if connected and e >= n - 1 and isinstance(steps, list) \
            and len(steps) == n and len(texts) == n \
            and all(texts) and len(set(texts)) == n:
        return "qualified"
    return "fake"


def has_qualifying_event(shot) -> bool:
    """True when the shot carries a real scene-as-event layer
    (see module docstring). Declared-but-empty props, faces
    alone and transitions alone do not qualify."""
    props = shot.get("props") if isinstance(shot, dict) else None
    if not isinstance(props, dict):
        return False
    if diagram_quality(shot) == "qualified":
        return True
    compare = props.get("compare")
    if isinstance(compare, dict) and isinstance(
            compare.get("items"), list) \
            and len(compare["items"]) >= 2:
        values = [i.get("value") for i in compare["items"]
                  if isinstance(i, dict)]
        if len(set(values)) >= 2:
            return True
    parallax = props.get("parallax")
    if isinstance(parallax, dict) and isinstance(
            parallax.get("layers"), list) \
            and len(parallax["layers"]) >= 2:
        files = {layer.get("file") for layer in parallax["layers"]
                 if isinstance(layer, dict)}
        depths = {layer.get("depth") for layer in parallax["layers"]
                  if isinstance(layer, dict)}
        if len(files) >= 2 and len(depths) >= 2:
            return True
    camera = props.get("camera_path")
    if isinstance(camera, dict) and isinstance(
            camera.get("keys"), list) and len(camera["keys"]) >= 2:
        poses = {(k.get("scale"), k.get("x"), k.get("y"))
                 for k in camera["keys"] if isinstance(k, dict)}
        if len(poses) >= 2:
            return True
    return False


def is_slideshow(shot) -> bool:
    """A Kinetic/Quote shot with no qualifying event: text over
    a backing, however nice the backing. A NumberCard/2 that
    neither counts (value.count with >=2 anchors) nor carries a
    qualifying event is the same slide with a digit on it.
    Every other template (chart, map, document, photo) is an
    event template by construction."""
    if has_qualifying_event(shot):
        return False
    if shot.get("template") in SLIDESHOW_TEMPLATES:
        return True
    if shot.get("template") in ("NumberCard", "NumberCard2"):
        props = shot.get("props") or {}
        value = props.get("value") or {}
        anchors = value.get("anchors") if isinstance(value, dict) \
            else None
        counting = isinstance(value, dict) and value.get("count") \
            and isinstance(anchors, list) and len(anchors) >= 2
        # Owner 2026-12-15: a final number revealed exactly
        # when spoken over a real photo is an event, not a
        # slide (fabricated-zero counting is banned).
        reveal_event = bool(shot.get("asset")) and \
            isinstance(value, dict) and bool(value.get("reveal"))
        return not (counting or reveal_event)
    return False


def _diagram_signature(shot):
    dg = (shot.get("props") or {}).get("diagram") or {}
    if not isinstance(dg, dict) or not dg.get("layout"):
        return None
    nodes = dg.get("nodes") or []
    texts = frozenset(
        str(n.get("text", "")).strip().lower()
        for n in nodes if isinstance(n, dict))
    return dg.get("layout"), texts


def near_duplicate_diagram_pairs(shots) -> list:
    """Consecutive diagram shots that are near-duplicates:
    same layout and >=2/3 shared node texts — the same boxes
    again, not a new event."""
    pairs = []
    body = [s for s in shots
            if s.get("template") != "EndCard"]
    for a, b in zip(body, body[1:]):
        sa, sb = _diagram_signature(a), _diagram_signature(b)
        if not sa or not sb or sa[0] != sb[0]:
            continue
        shared = len(sa[1] & sb[1])
        denom = max(len(sa[1]), len(sb[1]), 1)
        if shared / denom >= 2 / 3:
            pairs.append((a.get("shot_id"), b.get("shot_id")))
    return pairs


def text_on_matte_shots(shots) -> list:
    """Text templates with no real asset behind them: words
    on a matte, however animated the text."""
    out = []
    for s in shots:
        if s.get("template") in SLIDESHOW_TEMPLATES:
            asset = s.get("asset") or {}
            # Floating-icon loophole closed: an icon shot is
            # bare text-on-matte even over an asset file —
            # icons are deleted decoration, never backing.
            if (s.get("props") or {}).get("icons") or not (
                    isinstance(asset, dict)
                    and asset.get("file")):
                out.append(s)
    return out


DIAGRAM_PURPOSES = frozenset(
    ("number", "flow", "time", "place"))
TRANSITION_KINDS = frozenset(("cut", "dissolve", "wipe"))


def director_metrics(shots) -> dict:
    """Scene-director gate metrics (owner 2026-12-14, one
    definition here): asset-backed runtime share, text-on-
    matte share, same-template runs, diagram purposes,
    transition vocabulary."""
    body = [s for s in shots
            if s.get("template") != "EndCard"]
    total = sum(_duration(s) for s in body)
    backed = sum(_duration(s) for s in body
                 if isinstance(s.get("asset"), dict)
                 and s["asset"].get("file")
                 and not (s.get("props") or {}).get("icons"))
    run = best = 0
    prev = None
    for s in body:
        run = run + 1 if s.get("template") == prev else 1
        prev = s.get("template")
        best = max(best, run)
    bad_purpose = []
    bad_transition = []
    for s in body:
        dg = (s.get("props") or {}).get("diagram") or {}
        if isinstance(dg, dict) and dg.get("layout") and \
                dg.get("purpose") not in DIAGRAM_PURPOSES:
            bad_purpose.append(s.get("shot_id"))
        tr = s.get("transition_in") or {}
        if isinstance(tr, dict) and tr.get("kind") and \
                tr["kind"] not in TRANSITION_KINDS:
            bad_transition.append(s.get("shot_id"))
    matte = text_on_matte_shots(body)
    return {
        "asset_backed_runtime_pct": round(
            100.0 * backed / total, 3) if total else 0.0,
        "text_on_matte_pct": round(
            100.0 * len(matte) / len(body), 3) if body else 0.0,
        "max_same_template_run": best,
        "diagram_purpose_violations": bad_purpose,
        "transition_violations": bad_transition,
        "diagram_shots": sum(
            1 for s in body
            if ((s.get("props") or {}).get("diagram")
                or {}).get("layout")),
    }


def derive_seam(voice_rows, shots):
    """Derive the narration seam from the voice record,
    never from declaration: split time = part 1's measured
    duration_s in the tts journal; seam shot = the shot
    containing the split; measured breath = seconds from
    the split to that shot's end. Returns dict or None."""
    part1 = [r for r in (voice_rows or [])
             if isinstance(r, dict) and r.get("part") == 1
             and r.get("status") == "OK"
             and isinstance(r.get("duration_s"), (int, float))]
    if not part1:
        return None
    split = float(part1[-1]["duration_s"])
    t = 0.0
    for s in shots:
        start = s.get("start")
        start = float(start) if isinstance(
            start, (int, float)) else t
        end = s.get("end")
        end = float(end) if isinstance(
            end, (int, float)) else start + _duration(s)
        if start <= split < end:
            return {"split_s": split,
                    "shot_id": s.get("shot_id"),
                    "breath_s": round(end - split, 3),
                    "asset_backed": bool(
                        isinstance(s.get("asset"), dict)
                        and s["asset"].get("file"))}
        t = end
    return {"split_s": split, "shot_id": None,
            "breath_s": 0.0, "asset_backed": False}


def template_motion(shots) -> dict:
    """The template/motion mix over non-EndCard shots."""
    body = [s for s in shots if s.get("template") != "EndCard"]
    counts = {}
    for s in body:
        counts[s.get("template")] = counts.get(s.get("template"), 0) + 1
    slide = [s for s in body if is_slideshow(s)]
    slide_s = sum(_duration(s) for s in slide)
    total_s = sum(_duration(s) for s in body)
    return {
        "shots": len(body),
        "templates": dict(sorted(counts.items())),
        "slideshow_shots": len(slide),
        "slideshow_pct": round(100.0 * len(slide) / len(body), 3)
        if body else 0.0,
        "slideshow_seconds_pct": round(100.0 * slide_s / total_s, 3)
        if total_s else 0.0,
        "event_qualified_shots": sum(
            1 for s in body if has_qualifying_event(s)),
        "diagram_qualified_shots": sum(
            1 for s in body if diagram_quality(s) == "qualified"),
        "diagram_fake_shots": sum(
            1 for s in body if diagram_quality(s) == "fake"),
        "near_duplicate_diagram_pairs":
            near_duplicate_diagram_pairs(body),
        "text_on_matte_shots": len(text_on_matte_shots(body)),
        "text_on_matte_pct": round(
            100.0 * len(text_on_matte_shots(body)) / len(body), 3)
        if body else 0.0,
    }


def compute_mix(shotlist, pool) -> dict:
    """The asset-mix record: {"asset_mix": {bucket: {shots,
    seconds, pct}, ..., "text_flat_pct", "text_subject_pct",
    "total_seconds"}}. Seconds/pcts rounded to 3 decimals."""
    assets = _pool_assets(pool)
    by_file = {}
    for entry in assets.values():
        if isinstance(entry, dict) and entry.get("file"):
            by_file.setdefault(entry["file"], entry)
    counts = {b: 0 for b in BUCKETS}
    seconds = {b: 0.0 for b in BUCKETS}
    total = 0.0
    for shot in shotlist.get("shots", []):
        bucket = classify_shot(shot, assets, by_file)
        dur = _duration(shot)
        counts[bucket] += 1
        seconds[bucket] += dur
        total += dur
    mix = {}
    for b in BUCKETS:
        mix[b] = {"shots": counts[b],
                  "seconds": round(seconds[b], 3),
                  "pct": round(100.0 * seconds[b] / total, 3)
                  if total else 0.0}
    mix["text_flat_pct"] = mix["TEXT_PAGES_FLAT"]["pct"]
    mix["text_subject_pct"] = mix["TEXT_PAGES_SUBJECT"]["pct"]
    mix["total_seconds"] = round(total, 3)
    mix["template_motion"] = template_motion(shotlist.get("shots", []))
    return {"asset_mix": mix}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shotlist", required=True)
    ap.add_argument("--pool", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    shotlist = json.loads(Path(args.shotlist).read_text(encoding="utf-8"))
    pool = json.loads(Path(args.pool).read_text(encoding="utf-8"))
    try:
        record = compute_mix(shotlist, pool)
    except ValueError as exc:
        print(f"asset_mix FAIL: {exc}", file=sys.stderr)
        return 1
    text = json.dumps(record, indent=1) + "\n"
    if args.out:
        Path(args.out).write_bytes((text).encode("utf-8"))
    else:
        sys.stdout.write(text)
    mix = record["asset_mix"]
    for b in BUCKETS:
        print(f"asset mix {b}: {mix[b]['shots']} shots, "
              f"{mix[b]['pct']:.1f}% of runtime", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
