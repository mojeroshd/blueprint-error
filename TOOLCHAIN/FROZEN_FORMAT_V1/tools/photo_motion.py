"""Photo motion floor — ONE shared measurement (2026-12-24).

check_render.py Section E (iteration -05) judges every
PhotoFull/PhotoCard shot's recorded camera path against
render_checks.photo_min_camera_path and
render_checks.photo_min_scale_travel. The numbers it reads live
in the MANIFEST (the layout record), not in the pixels, so the
same verdict is available before a single frame is rendered.
still_preflight.py now runs this function on the manifest it
just built (geometry layer), so a frozen photo is refused
before a 50+ minute render instead of after it. check_render.py
Section E keeps running the same function after the render —
nothing is removed, the floor is enforced twice from one copy
of the arithmetic.

Pure stdlib; no I/O.
"""

PHOTO_TEMPLATES = ("PhotoFull", "PhotoCard")


def camera_path(cam):
    """(path, scale_travel) of a recorded camera move."""
    travel = abs(cam["scaleTo"] - cam["scaleFrom"])
    path = (travel
            + abs(cam["txTo"] - cam["txFrom"]) / 100.0
            + abs(cam.get("tyTo", 0) - cam.get("tyFrom", 0)) / 100.0)
    return path, travel


def judge_shot(sid, srec, mshot, path_min, scale_min):
    """Judge one shot. Returns None when the shot is not a photo
    shot (or has no shotlist/manifest record), else a dict:
    {"shot_id", "ok", "line" (the measurement line, or None),
     "fail" (the failure text, or None)}."""
    if not srec or not mshot or srec.get("template") not in PHOTO_TEMPLATES:
        return None
    photo = next((e for e in mshot["elements"] if e["kind"] == "photo"),
                 None)
    cam = (photo or {}).get("camera")
    if not cam:
        return {"shot_id": sid, "ok": False, "line": None,
                "fail": f"photo motion gate {sid}: photo element "
                        f"carries no camera path"}
    path, travel = camera_path(cam)
    line = (f"photo motion gate: {sid} path={path:.3f} "
            f"scale_travel={travel:.3f} "
            f"(needs path >= {path_min}, travel >= {scale_min})")
    if path < path_min or travel < scale_min:
        return {"shot_id": sid, "ok": False, "line": line,
                "fail": f"photo motion gate {sid}: camera path "
                        f"{path:.3f} / scale travel {travel:.3f} "
                        f"below the floor ({path_min} / {scale_min}) "
                        f"— the shot reads as frozen"}
    return {"shot_id": sid, "ok": True, "line": line, "fail": None}


def judge_manifest(shotlist, manifest, path_min, scale_min):
    """Every photo shot of the manifest, in manifest shot order."""
    by_id = {s["shot_id"]: s for s in shotlist["shots"]}
    out = []
    for mshot in manifest["shots"]:
        sid = mshot["shot_id"]
        r = judge_shot(sid, by_id.get(sid), mshot, path_min, scale_min)
        if r is not None:
            out.append(r)
    return out
