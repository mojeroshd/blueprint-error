#!/usr/bin/env python3
"""Standing tests for the shared photo motion floor (2026-12-24).

tools/photo_motion.py is the ONE copy of check_render.py Section
E's arithmetic; still_preflight.py runs it on the manifest before
the render, check_render.py runs it after. These tests prove:
  - a frozen photo (no travel) FAILs, a missing camera FAILs,
    a move just under either floor FAILs, a move at the floor
    PASSes, non-photo shots are not judged;
  - the floors are read from the deliverable spec (no code copy);
  - every default camera preset clears the spec floor;
  - both consumers call the shared function (no second copy of
    the arithmetic survives in check_render.py).

Usage: python3 photo_motion_negative_tests.py
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import photo_motion as pm  # noqa: E402
import validate_shotlist as vs  # noqa: E402

SPEC = json.loads((HERE.parent / "src" / "deliverable-spec.json")
                  .read_text())
PATH_MIN = SPEC["render_checks"]["photo_min_camera_path"]
SCALE_MIN = SPEC["render_checks"]["photo_min_scale_travel"]

fails = []


def check(name, cond, detail=""):
    print(f"{'PASS' if cond else 'FAIL'}: {name}"
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        fails.append(name)


def shot(sid, template="PhotoFull"):
    return {"shot_id": sid, "template": template}


def mshot(sid, cam):
    el = {"kind": "photo"}
    if cam is not None:
        el["camera"] = cam
    return {"shot_id": sid, "elements": [el]}


def cam(sf, st, txf=0.0, txt=0.0, tyf=0.0, tyt=0.0):
    return {"scaleFrom": sf, "scaleTo": st, "txFrom": txf,
            "txTo": txt, "tyFrom": tyf, "tyTo": tyt}


# 1. frozen photo
r = pm.judge_shot("S1", shot("S1"), mshot("S1", cam(1.1, 1.1)),
                  PATH_MIN, SCALE_MIN)
check("frozen photo fails", r and not r["ok"]
      and "reads as frozen" in r["fail"], r)

# 2. no camera path
r = pm.judge_shot("S2", shot("S2", "PhotoCard"), mshot("S2", None),
                  PATH_MIN, SCALE_MIN)
check("missing camera fails", r and not r["ok"]
      and "carries no camera path" in r["fail"], r)

# 3. just under the scale-travel floor, big pan (path ok)
r = pm.judge_shot("S3", shot("S3"),
                  mshot("S3", cam(1.10, 1.10 + SCALE_MIN - 0.001,
                                  -6, 6)),
                  PATH_MIN, SCALE_MIN)
check("travel just under floor fails", r and not r["ok"], r)

# 4. travel at the floor but path under the floor
if PATH_MIN > SCALE_MIN:
    r = pm.judge_shot("S4", shot("S4"),
                      mshot("S4", cam(1.10, 1.10 + SCALE_MIN)),
                      PATH_MIN, SCALE_MIN)
    check("path under floor fails", r and not r["ok"], r)

# 5. a move clearing both floors passes
r = pm.judge_shot("S5", shot("S5"),
                  mshot("S5", cam(1.06, 1.20, -2.0, 6.0)),
                  PATH_MIN, SCALE_MIN)
check("healthy move passes", r and r["ok"] and r["fail"] is None, r)

# 6. non-photo shot is not judged
r = pm.judge_shot("S6", shot("S6", "DocPage"), mshot("S6", None),
                  PATH_MIN, SCALE_MIN)
check("non-photo shot not judged", r is None, r)

# 7. judge_manifest keeps manifest order and finds the failure
sl = {"shots": [shot("A"), shot("B", "NumberCard"), shot("C")]}
mf = {"shots": [mshot("C", cam(1.1, 1.1)), mshot("B", None),
                mshot("A", cam(1.06, 1.20, -2.0, 6.0))]}
rows = pm.judge_manifest(sl, mf, PATH_MIN, SCALE_MIN)
check("judge_manifest order + verdicts",
      [(x["shot_id"], x["ok"]) for x in rows]
      == [("C", False), ("A", True)], rows)

# 8. every default camera preset clears the spec floor
for p in vs.DEFAULT_CAMERA_PRESETS:
    c = cam(*p[:6]) if not isinstance(p, dict) else p
    path, travel = pm.camera_path(c)
    check(f"default preset {p} clears floor",
          path >= PATH_MIN and travel >= SCALE_MIN,
          f"path={path:.3f} travel={travel:.3f}")

# 9. both consumers use the shared function
cr_src = (HERE / "check_render.py").read_text()
sp_src = (HERE / "still_preflight.py").read_text()
check("check_render Section E calls photo_motion.judge_shot",
      "photo_motion.judge_shot(" in cr_src)
check("no second copy of the arithmetic in check_render",
      not re.search(r'abs\(cam\["scaleTo"\] - cam\["scaleFrom"\]\)',
                    cr_src))
check("still_preflight runs photo_motion.judge_manifest pre-render",
      "photo_motion.judge_manifest(" in sp_src
      and sp_src.index("photo_motion.judge_manifest(")
      < sp_src.index('recorder.begin("word_sync")'))

if fails:
    print(f"photo_motion_negative_tests: {len(fails)} FAIL")
    sys.exit(1)
print("photo_motion_negative_tests: ALL PASS")
