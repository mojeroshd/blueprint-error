#!/usr/bin/env python3
"""Prep the E26 06_FROZEN_PILOT project: bake graded assets, data.json,
vendored library (the episode branch's lib-2.22 pin), node_modules
farm. Adapted from E15's prep_project.py. One chart shot (the specie line chart);
the library is vendored whole all the same."""
import json, shutil, subprocess, sys
from pathlib import Path

ROOT = Path.home() / "workspace/studio-work"
E15 = ROOT / "kit-wt-e26/runtime/e26"
SCENES = E15 / "scenes"
PACKET = ROOT / "kit-wt-e26/docs/ledger/task/e26-marshall-plan"
PILOT = ROOT / "front-projects/e26-marshall-plan/06_FROZEN_PILOT"
KIT = ROOT / "kit-wt-e26/TOOLCHAIN/FROZEN_FORMAT_V1"
E6PILOT = ROOT / "front-projects/e6-wildcat/06_FROZEN_PILOT"
FPS = 30

pool_src = {aid: {"asset_id": aid, "src": f"assets/{aid}.jpg",
                   "content_class": "photograph"}
            for aid in json.loads((PACKET / "build/pool-asset-assignment.json").read_text()).values()}
pool = json.loads((PACKET / "pool.json").read_text())["assets"]
shotlist = json.loads((PACKET / "shotlist.json").read_text())

# ---- stage + bake ----
stage = SCENES / "bake-src"
if stage.exists(): shutil.rmtree(stage)
stage.mkdir(parents=True)
classes = {}
for aid, e in pool_src.items():
    dst = stage / pool[aid]["file"]
    shutil.copy2(SCENES / e["src"], dst)
    classes[pool[aid]["file"]] = {"photograph": "photo", "coins": "coin"}.get(e["content_class"], e["content_class"])
img_out = PILOT / "public" / "img"
img_out.mkdir(parents=True, exist_ok=True)
(SCENES / "bake-classes.json").write_text(json.dumps(classes))
subprocess.run([sys.executable, str(KIT / "tools/bake_grade.py"),
                "--src", str(stage), "--dst", str(img_out),
                "--classes", str(SCENES / "bake-classes.json")], check=True)
shutil.copy2(E6PILOT / "public/img/grain.png", img_out / "grain.png")
print("baked:", len(list(img_out.iterdir())))

# ---- data.json (full-episode segments; boundaries at shot starts) ----
render_shots = shotlist["shots"]
starts = sorted({round(sh["start"], 3) for sh in shotlist["shots"]})
TOTAL = round(max(sh["end"] for sh in shotlist["shots"]), 3)
bounds = [0.0]
for k in range(1, 3):
    target = TOTAL * k / 3
    bounds.append(min(starts, key=lambda x: abs(x - target)))
bounds.append(TOTAL)
SEGMENTS = [(f"Seg{chr(65 + i)}", bounds[i], bounds[i + 1]) for i in range(3)]
print("segments bounds:", SEGMENTS)
goldens_doc = json.loads((KIT / "goldens/golden-props.json").read_text())
golden_list = [{"id": s["shot_id"], "shot": s} for s in goldens_doc["shots"]]
for g in golden_list:
    f = (g["shot"].get("asset") or {}).get("file")
    if f and not (img_out / f).exists():
        shutil.copy2(E6PILOT / "public/img" / f, img_out / f)
segs = []
for i, (seg_id, start, end) in enumerate(SEGMENTS):
    shots = []
    for sh in render_shots:
        if round(sh["start"] * FPS) >= round(start * FPS) - 1 and round(sh["end"] * FPS) <= round(end * FPS) + 1:
            frm = round((sh["start"] - start) * FPS)
            to = round((sh["end"] - start) * FPS)
            shots.append({"shot": sh, "from": frm, "durFrames": to - frm})
    assert shots, seg_id
    segs.append({"id": seg_id, "start": start, "end": end,
                 "frames": round((end - start) * FPS), "shots": shots,
                 "w": 1920, "h": 1080,
                 "fadeIn": i == 0})
data = {"fps": FPS, "goldens": golden_list, "segments": segs}
(PILOT / "src").mkdir(parents=True, exist_ok=True)
(PILOT / "src/data.json").write_text(json.dumps(data) + "\n")
print("segments:", [(s["id"], s["frames"], len(s["shots"])) for s in segs],
      "total frames:", sum(s["frames"] for s in segs))

# ---- project scaffolding ----
E1PKG = ROOT / "runtime/e1/frozen/pkg-project"
shutil.copy2(E1PKG / "src/index.tsx", PILOT / "src/index.tsx")
# Parallax layers (2.5D) for shots carrying props.parallax:
# GrabCut subject split from the baked asset, layers beside it.
import os
for sh in shotlist["shots"]:
    px = (sh.get("props") or {}).get("parallax")
    if not px: continue
    src = img_out / sh["asset"]["file"]
    stem = Path(sh["asset"]["file"]).stem
    if all((img_out / ly["file"]).exists() for ly in px["layers"]): continue
    env = dict(os.environ, PYTHONPATH=str(ROOT/"runtime/kitdeps313"))
    subprocess.run([str(ROOT/"runtime/python313/bin/python3"), "-B",
                    str(KIT/"tools/prep_parallax.py"), str(src),
                    "--out", str(img_out), "--rect", "0.18,0.12,0.85,0.98"],
                   check=True, env=env)
    # tool writes <stem>-l0.png/<stem>-l1.png; rename to shotlist names
    for ly in px["layers"]:
        made = img_out / f"{stem}.L{ly['depth']}.png"
        if made.exists() and made.name != ly["file"]:
            made.replace(img_out / ly["file"])
    print("parallax", sh["shot_id"], [ly["file"] for ly in px["layers"]])
# Pilot plays FrozenSequence so transition_in actually renders
# (red-team: FrozenSequence was referenced 0x in render entry).
(PILOT / "src/pilot.tsx").write_text("""import React from 'react';
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame } from 'remotion';
// @ts-ignore - vendored frozen library (synced from the kit)
import { FrozenSequence, FrozenShot } from './frozen/templates';
const Grade: React.FC<{ children: React.ReactNode; fadeIn?: boolean }> = ({ children, fadeIn = true }) => {
  const frame = useCurrentFrame();
  const fade = fadeIn ? interpolate(frame, [0, 10], [1, 0], { extrapolateRight: 'clamp' }) : 0;
  return (
    <AbsoluteFill style={{ background: '#0e0d0b' }}>
      {children}
      <AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 45%, transparent 55%, rgba(0,0,0,0.42) 100%)' }} />
      <Img src={staticFile('img/grain.png')} style={{ width: '100%', height: '100%', objectFit: 'cover', opacity: 0.05 }} />
      <AbsoluteFill style={{ background: '#000', opacity: fade }} />
    </AbsoluteFill>
  );
};
export const SegmentComp: React.FC<{ seg: any }> = ({ seg }) => (
  <Grade fadeIn={seg.fadeIn !== false}>
    <FrozenSequence shots={seg.shots.map((s: any, idx: number) => idx === 0 && s.shot?.transition_in ? { ...s.shot, transition_in: undefined } : s.shot)} />
  </Grade>
);
export const GoldenComp: React.FC<{ shot: any }> = ({ shot }) => (
  <Grade><FrozenShot shot={shot} /></Grade>
);
""")
pkg = json.loads((ROOT / "runtime/e6/renderspeed/sim/inputs/project/package.json").read_text())
pkg["name"] = "e26-frozen-pilot"
(PILOT / "package.json").write_text(json.dumps(pkg, indent=2) + "\n")
if (E6PILOT / "package-lock.json").exists():
    shutil.copy2(E6PILOT / "package-lock.json", PILOT / "package-lock.json")
subprocess.run([sys.executable, str(KIT / "tools/sync_library.py"),
                str(PILOT), str(KIT)], check=True)
nm = PILOT / "node_modules"
if not nm.exists():
    nm.symlink_to(E6PILOT / "node_modules")
print("project prepped at", PILOT)
