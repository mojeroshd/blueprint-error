#!/usr/bin/env python3
"""event_overlap.py — the scene-as-event no-overlap gate (motion prototype).

The render-time half of this rule lives in src/layout.mjs
(assertEventClearance + validateTransitions): a violating shot throws
LimitError and cannot render. This is the independent Python half, run on
a shotlist BEFORE render (the validate_shotlist / still_preflight stage):

  A. LAYOUT — every shot is laid out by the library itself (node + the
     real src/layout.mjs); a LimitError there is a FAIL carrying the
     library's own message (the render would refuse the shot).
  B. GEOMETRY — re-derived here, independently of the JS: every event
     element (icon, icon/compare plate, diagram node/edge, compare bar,
     compare/icon text) must lie inside the safe area, and must not
     overlap — in space AND time — any text, plate, credit or other event
     element, except a text/icon/bar contained in its own plate.
  C. FACES — protected faces on the photo backing: the raw-asset face
     boxes the shot declares (props.faces) or the pool records
     (--pool: entry.face), mapped through the shot's real camera (the
     face_overlap chain, extended for camera_path / parallax:
     face_overlap.event_photo_chain), plus — with --detect — the full
     face_overlap.check_shot raw-backing enumeration (YuNet, eye and area
     rules). Any text / plate / event element covering a face fails.
  D. TRANSITIONS — shot.transition_in: no incoming text / plate / event
     element may start inside the transition window (the E6 B2_C9
     cross-fade class), checked within each --sequence.

Usage:
  event_overlap.py SHOTLIST.json [--pool POOL.json] [--assets DIR]
                   [--detect] [--only-events] [--json OUT.json]
Exit 0 PASS, 1 FAIL, 2 INCOMPLETE (a face zone could not be mapped),
3 CANNOT RUN (no node / layout module).
"""
import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "src"
sys.path.insert(0, str(HERE))

LIMITS = json.loads((SRC / "limits.json").read_text())["global"]
EVENT_KEYS = ("icons", "diagram", "compare", "parallax", "camera_path", "faces")
EVENT_KINDS = {"icon", "diagram-node", "diagram-edge", "compare-bar"}
EVENT_TEXT_ROLES = {"icon-label", "compare-value", "compare-label", "compare-delta",
                    "diagram-title", "diagram-node-title", "diagram-node-sub",
                    "diagram-node-value"}
PARTY_KINDS = {"text", "plate", "credit"} | EVENT_KINDS

NODE_JS = r"""
const [src, file, W, H, fps] = process.argv.slice(1);
const { layoutShot, validateTransitions } = await import(src + '/layout.mjs');
const fs = await import('node:fs');
const d = JSON.parse(fs.readFileSync(file, 'utf8'));
const env = { width: +W, height: +H, fps: +fps };
const shots = {};
for (const s of d.shots) {
  try { shots[s.shot_id] = { ok: true, layout: layoutShot(s, env) }; }
  catch (e) { shots[s.shot_id] = { ok: false, error: String(e && e.message || e) }; }
}
const seqs = {};
const seqList = (d.sequences && d.sequences.length) ? d.sequences : [{ id: 'shotlist', shots: d.shots }];
for (const q of seqList) {
  try { validateTransitions(q.shots, env); seqs[q.id] = { ok: true }; }
  catch (e) { seqs[q.id] = { ok: false, error: String(e && e.message || e) }; }
}
process.stdout.write(JSON.stringify({ shots, seqs }));
"""


def has_events(shot):
    p = shot.get("props") or {}
    return any(p.get(k) is not None for k in EVENT_KEYS) or bool(shot.get("transition_in"))


def is_event(e):
    if e["kind"] in EVENT_KINDS:
        return True
    if e["kind"] == "text" and e.get("role") in EVENT_TEXT_ROLES:
        return True
    tail = e["id"].rsplit(":", 1)[-1]
    return e["kind"] == "plate" and (tail in ("compare-plate", "compare-delta-plate", "diagram-panel")
                                     or (tail.startswith("icon-") and tail.endswith("-plate")))


def safe_area(W, H):
    return (W * LIMITS["safe_margin_x_frac"], H * LIMITS["safe_margin_top_frac"],
            W * (1 - LIMITS["safe_margin_x_frac"]), H * (1 - LIMITS["safe_margin_bottom_frac"]))


def inside(b, area, tol=0.5):
    x0, y0, x1, y1 = area
    return (b["x"] >= x0 - tol and b["y"] >= y0 - tol
            and b["x"] + b["w"] <= x1 + tol and b["y"] + b["h"] <= y1 + tol)


def overlap(a, b):
    dx = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
    dy = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
    return (dx, dy) if dx > 0.01 and dy > 0.01 else None


def contains(outer, inner, tol=0.5):
    return (inner["x"] >= outer["x"] - tol and inner["y"] >= outer["y"] - tol
            and inner["x"] + inner["w"] <= outer["x"] + outer["w"] + tol
            and inner["y"] + inner["h"] <= outer["y"] + outer["h"] + tol)


def time_overlap(a, b):
    return not (a["frames"]["to"] <= b["frames"]["from"] or b["frames"]["to"] <= a["frames"]["from"])


def geometry_findings(sid, elements, W, H, extra_faces=()):
    """B + C(declared) — pure; the negative tests drive this directly."""
    out = []
    area = safe_area(W, H)
    party = [e for e in elements if e["kind"] in PARTY_KINDS]
    plates = [e for e in party if e["kind"] == "plate"]

    def own_plate(t):
        for p in plates:
            if contains(p["bbox"], t["bbox"]):
                return p
        return None
    for e in party:
        if is_event(e) and not inside(e["bbox"], area):
            out.append(f"{sid}: SAFE {e['id']} leaves the safe area")
    for i in range(len(party)):
        for j in range(i + 1, len(party)):
            a, b = party[i], party[j]
            if not (is_event(a) or is_event(b)) or not time_overlap(a, b):
                continue
            if "plate" in (a["kind"], b["kind"]):
                pl, other = (a, b) if a["kind"] == "plate" else (b, a)
                if contains(pl["bbox"], other["bbox"]):
                    if other["kind"] == "text" and own_plate(other) is pl:
                        continue
                    if other["kind"] in ("compare-bar", "icon"):
                        continue
                    # Hero diagram: panel-hosted elements are contained
                    # in the panel by construction (edges judged below).
                    if other.get("parent") == pl["id"] and other["kind"] != "diagram-edge":
                        continue
            # Hero node containment: its own icon/title/sub/value.
            if (a["kind"] == "diagram-node" and b.get("parent") == a["id"]) or \
               (b["kind"] == "diagram-node" and a.get("parent") == b["id"]):
                node, inner = (a, b) if a["kind"] == "diagram-node" else (b, a)
                if contains(node["bbox"], inner["bbox"]):
                    continue
            # Hero edges are curves: sampled-path assertion against
            # the other box, never rectangle overlap of the bbox.
            edge = a if a["kind"] == "diagram-edge" and a.get("pathPts") else \
                b if b["kind"] == "diagram-edge" and b.get("pathPts") else None
            if edge is not None:
                other = b if edge is a else a
                if other["kind"] == "diagram-edge":
                    continue
                if other["id"] in (edge.get("fromId"), edge.get("toId"), edge.get("parent")):
                    continue
                m = (edge.get("stroke") or 4) / 2 + 2
                ob = other["bbox"]
                if any(ob["x"] - m <= px <= ob["x"] + ob["w"] + m
                       and ob["y"] - m <= py <= ob["y"] + ob["h"] + m
                       for px, py in edge["pathPts"]):
                    out.append(f"{sid}: OVERLAP {edge['id']} sampled path crosses {other['id']}")
                continue
            od = overlap(a["bbox"], b["bbox"])
            if od:
                out.append(f"{sid}: OVERLAP {a['id']} x {b['id']} ({od[0]:.1f}x{od[1]:.1f} px)")
    for f in extra_faces:
        for e in party:
            if e["kind"] == "credit" or not time_overlap(e, f):
                continue
            if e["kind"] == "diagram-edge" and e.get("pathPts"):
                m = (e.get("stroke") or 4) / 2 + 2
                fb = f["bbox"]
                if any(fb["x"] - m <= px <= fb["x"] + fb["w"] + m
                       and fb["y"] - m <= py <= fb["y"] + fb["h"] + m
                       for px, py in e["pathPts"]):
                    out.append(f"{sid}: FACE {e['id']} sampled path crosses {f['id']}")
                continue
            od = overlap(e["bbox"], f["bbox"])
            if od:
                out.append(f"{sid}: FACE {e['id']} covers {f['id']} ({od[0]:.1f}x{od[1]:.1f} px)")
    return out


def photo_chain_for(fo, shot, photo, iw, ih, W, H):
    focal = photo.get("focal")
    if photo.get("parallax"):
        return fo.event_photo_chain(iw, ih, focal, photo["parallax"]["keys"], 1, W, H)
    if photo.get("campath"):
        return fo.event_photo_chain(iw, ih, focal, photo["campath"]["keys"], None, W, H)
    return fo.photo_chain(iw, ih, focal, photo.get("camera"), W, H)


def declared_faces(fo, shot, elements, W, H, fps, pool, assets):
    """Raw face boxes (props.faces or the pool record) mapped through the
    shot's real chain at every 3rd frame; the envelope is the zone."""
    photo = next((e for e in elements if e["kind"] == "photo"), None)
    if not photo:
        return []
    boxes, aspect = [], None
    pf = (shot.get("props") or {}).get("faces")
    if pf:
        boxes, aspect = pf["boxes"], pf["aspect"]
    elif pool and shot.get("asset_id") in pool and pool[shot["asset_id"]].get("face"):
        boxes = [pool[shot["asset_id"]]["face"]]
    if not boxes:
        return []
    if aspect is None:
        if not assets:
            return []
        from PIL import Image
        path = Path(assets) / shot["asset"]["file"]
        if not path.is_file():
            raise FileNotFoundError(str(path))
        with Image.open(path) as im:
            aspect = im.width / im.height
    iw, ih = 1000.0 * aspect, 1000.0
    chain = photo_chain_for(fo, shot, photo, iw, ih, W, H)
    nfr = max(1, round(shot["duration_s"] * fps))
    zones = []
    for k, b in enumerate(boxes):
        xs, ys = [], []
        for fr in range(0, nfr + 1, 3):
            ax, ay, bx, by = chain.at(fr, nfr, shot["duration_s"], fps)
            xs += [ax * b["x0"] * iw + bx, ax * b["x1"] * iw + bx]
            ys += [ay * b["y0"] * ih + by, ay * b["y1"] * ih + by]
        zones.append({"id": f"{shot['shot_id']}:face-{k}", "frames": photo["frames"],
                      "bbox": {"x": min(xs), "y": min(ys), "w": max(xs) - min(xs), "h": max(ys) - min(ys)}})
    return zones


def detected_faces(fo, shot, elements, W, H, fps, assets):
    """--detect: the full face_overlap.check_shot on the raw backing."""
    photo = next((e for e in elements if e["kind"] == "photo"), None)
    if not photo or not assets:
        return None
    path = Path(assets) / shot["asset"]["file"]
    from PIL import Image
    with Image.open(path) as im:
        iw, ih = im.size
    chain = photo_chain_for(fo, shot, photo, iw, ih, W, H)
    nfr = max(1, round(shot["duration_s"] * fps))
    occ = [{"id": e["id"], "bbox": e["bbox"], "frames": e["frames"], "space": "frame"}
           for e in elements if e["kind"] in PARTY_KINDS and e["kind"] != "credit"]
    spec = {"shot_id": shot["shot_id"], "frames": nfr, "duration_s": shot["duration_s"], "fps": fps,
            "env": {"width": W, "height": H},
            "carriers": [{"asset": str(path), "chain": chain, "kind": "photo", "bbox": None, "frames": photo["frames"]}],
            "occluders": occ}
    return fo.check_shot(spec)


def run(shotlist_path, pool_path=None, assets=None, detect=False, only_events=False, W=1920, H=1080, fps=30):
    if not shutil.which("node"):
        return 3, {"error": "node not found"}
    r = subprocess.run(["node", "--input-type=module", "-e", NODE_JS, str(SRC), str(shotlist_path), str(W), str(H), str(fps)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return 3, {"error": "layout bridge failed: " + (r.stderr or r.stdout)[-600:]}
    lay = json.loads(r.stdout)
    data = json.loads(Path(shotlist_path).read_text())
    pool = json.loads(Path(pool_path).read_text())["assets"] if pool_path else None
    import face_overlap as fo
    report = {"shots": {}, "sequences": {}, "findings": [], "incomplete": []}
    for shot in data["shots"]:
        sid = shot["shot_id"]
        ev = has_events(shot)
        if only_events and not ev:
            continue
        res = lay["shots"][sid]
        rec = {"events": ev, "findings": []}
        if not res["ok"]:
            rec["findings"].append(f"{sid}: LAYOUT {res['error']}")
        else:
            els = res["layout"]["elements"]
            try:
                faces = declared_faces(fo, shot, els, W, H, fps, pool, assets) if (ev or pool) else []
            except FileNotFoundError as e:
                faces = []
                rec["incomplete"] = f"{sid}: face zone not mapped — backing {Path(str(e)).name} not available (INCOMPLETE, never a pass)"
                report["incomplete"].append(rec["incomplete"])
            rec["faces"] = [f["bbox"] for f in faces]
            rec["findings"] += geometry_findings(sid, els, W, H, faces)
            if detect and ev:
                cs = detected_faces(fo, shot, els, W, H, fps, assets)
                if cs is not None:
                    rec["face_overlap_state"] = cs["state"]
                    for v in cs.get("violations", []):
                        rec["findings"].append(f"{sid}: FACE-GATE {v.get('rule', v)}")
        rec["verdict"] = "FAIL" if rec["findings"] else ("INCOMPLETE" if rec.get("incomplete") else "PASS")
        report["shots"][sid] = rec
        report["findings"] += rec["findings"]
    for qid, q in lay["seqs"].items():
        report["sequences"][qid] = q
        if not q["ok"]:
            report["findings"].append(f"{qid}: TRANSITION {q['error']}")
    report["verdict"] = "FAIL" if report["findings"] else ("INCOMPLETE" if report["incomplete"] else "PASS")
    return {"PASS": 0, "FAIL": 1, "INCOMPLETE": 2}[report["verdict"]], report


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("shotlist")
    ap.add_argument("--pool")
    ap.add_argument("--assets")
    ap.add_argument("--detect", action="store_true")
    ap.add_argument("--only-events", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    rc, rep = run(a.shotlist, a.pool, a.assets, a.detect, a.only_events)
    if a.json:
        Path(a.json).write_text(json.dumps(rep, indent=1))
    if rc == 3:
        print(f"event_overlap: CANNOT RUN — {rep['error']}")
        return 3
    n = len(rep["shots"])
    nev = sum(1 for s in rep["shots"].values() if s["events"])
    for f in rep["findings"]:
        print("  -", f)
    for f in rep["incomplete"]:
        print("  ~", f)
    print(f"event_overlap: {rep['verdict']} — {n} shots ({nev} with event props), "
          f"{len(rep['sequences'])} sequences, {len(rep['findings'])} findings")
    return rc


if __name__ == "__main__":
    sys.exit(main())
