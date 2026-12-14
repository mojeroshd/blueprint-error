#!/usr/bin/env python3
"""template_motion_tests.py — ready templates cannot be silently
sidelined, and slideshow cannot pass as motion (owner orders
2026-12-13, RULES S23/S24).

Inventory half: contracts.json, templates.tsx TEMPLATES and the
docs/SCENE-AS-EVENT.md inventory table name exactly the same
29 templates; classification is 20 kept (11 originals + 9
successors), 1 banned (BarChart, E13+), 8 superseded (E14+);
every kept template lays out a real golden sample through
src/layout.mjs (successors under their own name on their
original's golden props — the edge-grid contract), producing
elements. Removing a template, its golden or its selection row
fails here.

Motion half: asset_mix.template_motion counts
KineticStatement/QuoteCard without a qualifying event as
slideshow; a two-box diagram and an under-connected diagram
are slideshow, not motion; a qualified diagram / icons /
compare / parallax / camera_path exempt the shot; and
validate_shotlist.check_motion_mix BLOCKS an Episode-22
shotlist over the 40% slideshow cap while leaving E21 (open
packet) and earlier untouched.
"""
import copy
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parent.parent
sys.path.insert(0, str(HERE))
import asset_mix as am  # noqa: E402
import validate_shotlist as vs  # noqa: E402

FAILS = []
RAN = [0]


def check(name, ok, detail=""):
    RAN[0] += 1
    print(("PASS  " if ok else "FAIL  ") + name
          + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


# ---------------------------------------------------------- inventory
contracts = json.loads(
    (ROOT / "src" / "contracts.json").read_text(encoding="utf-8"))
contract_names = set(contracts["templates"])
tsx = (ROOT / "src" / "templates.tsx").read_text(encoding="utf-8")
m = re.search(r"export const TEMPLATES[^=]*=\s*\{(.*?)\};", tsx, re.S)
tsx_names = set(re.findall(r"[A-Za-z][A-Za-z0-9]*", m.group(1)))
doc = (REPO / "docs" / "SCENE-AS-EVENT.md").read_text(encoding="utf-8")
rows = re.findall(
    r"^\| ([A-Za-z][A-Za-z0-9]*) \| (kept-used|kept-unused|"
    r"successor-used|successor-unused|banned|superseded) \|",
    doc, re.M)
doc_names = [r[0] for r in rows]
classes = dict(rows)

check("inventory: contracts == templates.tsx == selection table",
      contract_names == tsx_names == set(doc_names)
      and len(doc_names) == len(set(doc_names)),
      f"contracts-only={sorted(contract_names - tsx_names)} "
      f"tsx-only={sorted(tsx_names - contract_names)} "
      f"doc-missing={sorted(contract_names - set(doc_names))} "
      f"doc-extra={sorted(set(doc_names) - contract_names)}")
kept = {n for n, c in classes.items()
        if c.startswith(("kept-", "successor-"))}
check("inventory: 29 total = 20 kept + 1 banned + 8 superseded",
      len(classes) == 29 and len(kept) == 20
      and classes.get("BarChart") == "banned"
      and sum(c == "superseded" for c in classes.values()) == 8
      and {n for n, c in classes.items() if c == "superseded"}
      == set(vs.SUPERSEDED_TEMPLATES),
      str(classes))
check("inventory: successors in table == validator successors",
      {n for n, c in classes.items() if c.startswith("successor-")}
      == vs.SUCCESSOR_TEMPLATES)

# ------------------------------------------- golden sample per kept
goldens = json.loads(
    (ROOT / "goldens" / "golden-props.json").read_text(encoding="utf-8"))
base = {}
for s in goldens["shots"]:
    base.setdefault(s["template"], s)
samples = []
for name in sorted(kept):
    src = base.get(name) or base.get(vs.SUCCESSOR_BASE.get(name, ""))
    check(f"sample exists: {name}", src is not None,
          "no golden props for kept template or its base")
    if src is not None:
        shot = copy.deepcopy(src)
        shot["template"] = name
        shot["shot_id"] = f"T-{name}"
        samples.append(shot)

NODE = r"""
const [src, file] = process.argv.slice(1);
const { layoutShot } = await import(src + '/layout.mjs');
const fs = await import('node:fs');
const shots = JSON.parse(fs.readFileSync(file, 'utf8'));
const env = { width: 1920, height: 1080, fps: 30 };
const out = shots.map((shot) => {
  try {
    const l = layoutShot(shot, env);
    return { template: shot.template, ok: true,
             elements: (l.elements || []).length };
  } catch (e) {
    return { template: shot.template, ok: false,
             error: String(e && e.message || e) };
  }
});
process.stdout.write(JSON.stringify(out));
"""
with tempfile.NamedTemporaryFile(
        "w", suffix=".json", delete=False) as fh:
    json.dump(samples, fh)
    tmp = fh.name
try:
    r = subprocess.run(
        ["node", "--input-type=module", "-e", NODE,
         str(ROOT / "src"), tmp],
        capture_output=True, text=True)
finally:
    os.unlink(tmp)
if r.returncode:
    check("golden layout bridge runs", False, r.stderr[-400:])
    laid = []
else:
    laid = json.loads(r.stdout)
for res in laid:
    check(f"sample lays out: {res['template']}",
          res["ok"] and res["elements"] > 0, str(res))
check("samples: every kept template laid out (20 of 20)",
      len(laid) == 20 and all(x["ok"] for x in laid),
      f"{sum(x['ok'] for x in laid)} of {len(laid)}")

# ------------------------------------------------------------- motion
def shot(tpl, props=None, sid="S"):
    return {"shot_id": sid, "template": tpl, "duration_s": 6.0,
            "props": props or {}}


def diagram(n, e):
    return {"diagram": {
        "nodes": [{"text": f"N{i}"} for i in range(n)],
        "edges": [[i, i + 1] for i in range(e)],
        "steps": [0.5 * (i + 1) for i in range(n)]}}


check("motion: bare Kinetic is slideshow",
      am.is_slideshow(shot("KineticStatement")))
check("motion: bare QuoteCard is slideshow",
      am.is_slideshow(shot("QuoteCard")))
check("motion: two-box diagram is slideshow, not motion",
      am.is_slideshow(shot("KineticStatement", diagram(2, 1)))
      and am.diagram_quality(shot("KineticStatement", diagram(2, 1)))
      == "fake")
check("motion: 3 nodes / 1 edge is under-connected fake",
      am.is_slideshow(shot("KineticStatement", diagram(3, 1))))
check("motion: 3 nodes / 2 edges / 3 steps qualifies",
      not am.is_slideshow(shot("KineticStatement", diagram(3, 2))))
check("motion: two icons qualify, one unlabelled does not",
      not am.is_slideshow(shot(
          "KineticStatement",
          {"icons": [{"name": "bank", "at": 0.5},
                     {"name": "dollar", "at": 1.5}]}))
      and am.is_slideshow(shot(
          "KineticStatement",
          {"icons": [{"name": "bank", "at": 0.5}]})))
check("motion: static NumberCard is slideshow, counting is not",
      am.is_slideshow(shot("NumberCard2",
                           {"value": {"text": "$35"}}))
      and not am.is_slideshow(shot(
          "NumberCard2",
          {"value": {"text": "$35", "count": True,
                     "anchors": [{"at": 1, "value": 100},
                                 {"at": 2, "value": 35}]}})))
check("motion: identical camera keys are not a move",
      am.is_slideshow(shot(
          "KineticStatement",
          {"camera_path": {"keys": [
              {"at": 0, "scale": 1.0, "x": 0, "y": 0},
              {"at": 3, "scale": 1.0, "x": 0, "y": 0}]}})))
check("motion: empty icons do not qualify",
      am.is_slideshow(shot("KineticStatement", {"icons": []})))
check("motion: compare qualifies",
      not am.is_slideshow(shot(
          "QuoteCard",
          {"compare": {"items": [{"label": "A", "value": 1},
                                 {"label": "B", "value": 2}]}})))
check("motion: faces alone do not qualify",
      am.is_slideshow(shot(
          "KineticStatement", {"faces": [{"x0": 0, "y0": 0,
                                           "x1": 1, "y1": 1}]})))
check("motion: chart/map/doc templates are not slideshow",
      not any(am.is_slideshow(shot(t)) for t in
              ("MapShot", "AreaCompare", "MoneyFlow2", "DocPage",
               "PhotoFull")))

# Deliberate violation: an E22 shotlist that is mostly slideshow
# (the E19-E21 shape) must BLOCK; the same list at E21 must not
# be re-judged; a compliant E22 list must pass.
bad = [shot("KineticStatement", sid=f"K{i}") for i in range(6)] \
    + [shot("QuoteCard", diagram(2, 1), sid="Q0")] \
    + [shot("MapShot", sid="M0"), shot("AreaCompare", sid="A0"),
       shot("EndCard", sid="E0")]
mix = am.template_motion(bad)
check("motion: mix counts slideshow 7 of 9, fake diagram 1",
      mix["slideshow_shots"] == 7 and mix["shots"] == 9
      and mix["diagram_fake_shots"] == 1, str(mix))
for ep, want in ((21, 0), (22, 1)):
    v = vs.Violations()
    vs.check_motion_mix(v, bad, ep)
    check(f"motion: E{ep} slideshow-heavy list "
          f"{'blocks' if want else 'not re-judged'}",
          len(v.findings) == want
          and all(f["check_id"] == "validator.template_contracts"
                  for f in v.findings),
          str(v.findings))
good = [shot("KineticStatement", diagram(3, 2), sid="K0"),
        shot("KineticStatement", sid="K1"),
        shot("MapShot", sid="M0"), shot("MoneyFlow2", sid="F0"),
        shot("ShareDonut2", sid="D0"), shot("EndCard", sid="E0")]
v = vs.Violations()
vs.check_motion_mix(v, good, 22)
check("motion: compliant E22 list passes", not v.findings,
      str(v.findings))

print(f"\ntemplate_motion_tests: "
      f"{'ALL PASS' if not FAILS else 'FAIL ' + str(FAILS)} "
      f"({RAN[0]} cases)")
raise SystemExit(1 if FAILS else 0)
