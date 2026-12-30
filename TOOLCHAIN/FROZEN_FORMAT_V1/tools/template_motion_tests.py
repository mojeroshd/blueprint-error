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
slideshow; a two-box diagram, a dials diagram and an
under-connected diagram are slideshow, not motion; floating
icons NEVER qualify (deleted class, owner 2026-12-14); a
connected diagram / compare / parallax / camera_path exempt
the shot; and validate_shotlist.check_motion_mix BLOCKS an
Episode-21 (unpublished) shotlist over the 40% slideshow
cap while leaving closed episodes (<=E20) untouched. The
same suite carries the deliberate-violation proofs for the
painted-text law (64px margin, phone floors), the counter
law (no fake intermediates) and the empty-opening law.

Phase 2A half (2026-12-26, hard from Episode 3; E01-E02 sealed,
never re-judged): check_template_diversity blocks a photo share
over 70%, KineticStatement or TimelineChart2 over 3 uses,
back-to-back KineticStatement, and fewer than 4 distinct animated
templates; the animated set is registered in src/templates.tsx.
Every finding rides a CORE check id, so the run exits 1.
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


def _validator_refuses_icons_dials_2node():
    cases = [
        {"icons": [{"name": "bank", "at": 0.5}]},
        {"diagram": {"layout": "dials",
                     "nodes": [{"text": "A"}, {"text": "B"},
                               {"text": "C"}],
                     "edges": [], "steps": [0.5, 1.0, 1.5]}},
        {"diagram": {"layout": "chain",
                     "nodes": [{"text": "A"}, {"text": "B"}],
                     "edges": [[0, 1]], "steps": [0.5, 1.0]}},
    ]
    for props in cases:
        v = vs.Violations()
        vs.check_contract_fields(
            v, shot("KineticStatement", props), "S",
            "KineticStatement", props,
            {"templates": {"KineticStatement": {}}})
        if not v.findings:
            return False
    return True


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
check("motion: floating icons never qualify (deleted class)",
      am.is_slideshow(shot(
          "KineticStatement",
          {"icons": [{"name": "bank", "at": 0.5, "label": "FED"},
                     {"name": "dollar", "at": 1.5, "label": "$"}]}))
      and not am.has_qualifying_event(shot(
          "KineticStatement",
          {"icons": [{"name": "bank", "at": 0.5},
                     {"name": "dollar", "at": 1.5}]})))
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
check("motion: dials diagram is fake, never motion",
      am.diagram_quality(shot("KineticStatement", {
          "diagram": {"layout": "dials",
                      "nodes": [{"text": "A"}, {"text": "B"},
                                {"text": "C"}],
                      "edges": [], "steps": [0.5, 1.0, 1.5]}}))
      == "fake"
      and am.is_slideshow(shot("KineticStatement", {
          "diagram": {"layout": "dials",
                      "nodes": [{"text": "A"}, {"text": "B"},
                                {"text": "C"}],
                      "edges": [], "steps": [0.5, 1.0, 1.5]}})))
check("motion: edges clustered on a subset strand a node = fake",
      am.diagram_quality(shot("KineticStatement", {
          "diagram": {"layout": "web",
                      "nodes": [{"text": n} for n in "ABCD"],
                      "edges": [[0, 1], [1, 2], [0, 2]],
                      "steps": [0.5, 1.0, 1.5, 2.0]}})) == "fake")
check("motion: validator refuses props.icons / dials / 2-node",
      _validator_refuses_icons_dials_2node())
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

# Deliberate violation: a slideshow-heavy shotlist (the predecessor
# E19-E21 shape) must BLOCK from E2 (era skips removed 2026-12-25);
# the same list at E1 (closed) must not be re-judged; a compliant list
# must pass.
bad = [shot("KineticStatement", sid=f"K{i}") for i in range(6)] \
    + [shot("QuoteCard", diagram(2, 1), sid="Q0")] \
    + [shot("MapShot", sid="M0"), shot("AreaCompare", sid="A0"),
       shot("EndCard", sid="E0")]
mix = am.template_motion(bad)
check("motion: mix counts slideshow 7 of 9, fake diagram 1",
      mix["slideshow_shots"] == 7 and mix["shots"] == 9
      and mix["diagram_fake_shots"] == 1, str(mix))
for ep, want in ((1, 0), (2, 1), (21, 1)):
    v = vs.Violations()
    vs.check_motion_mix(v, bad, ep)
    check(f"motion: E{ep} slideshow-heavy list "
          f"{'blocks' if want else 'closed, not re-judged'}",
          (len(v.findings) >= want if want else not v.findings)
          and all(f["check_id"] == "validator.template_contracts"
                  for f in v.findings),
          str(v.findings))
good = [shot("KineticStatement", diagram(3, 2), sid="K0"),
        shot("KineticStatement", sid="K1"),
        shot("MapShot", sid="M0"), shot("MoneyFlow2", sid="F0"),
        shot("ShareDonut2", sid="D0"), shot("EndCard", sid="E0")]
v = vs.Violations()
vs.check_motion_mix(v, good, 21)
check("motion: compliant E21 list passes", not v.findings,
      str(v.findings))

# Owner viewing 2026-12-15 deliberate violations: transcript
# statement, centred quote over photo, diagram sync offset.
_ov = [
    shot("KineticStatement",
         {"statement": {"text": " ".join(["word"] * 20)}},
         sid="OV1"),
    shot("QuoteCard", {"quote": {"text": "q"}}, sid="OV2"),
    shot("PhotoFull",
         {"diagram": {"layout": "chain", "steps": [0.1, 1.1],
                      "step_anchors": [None,
                                       {"word": "household",
                                        "onset_s": 8.0}],
                      "nodes": [{"text": "A"}, {"text": "B"}]}},
         sid="OV3"),
]
_ov[1]["asset"] = {"file": "x.jpg"}
_vov = vs.Violations()
vs.check_owner_viewing(_vov, _ov, 21)
check("owner-viewing: transcript/centred-quote/sync-offset block",
      len(_vov.findings) >= 3, str(_vov.findings))
_vov2 = vs.Violations()
vs.check_owner_viewing(_vov2, _ov, 1)
check("owner-viewing: closed episode not re-judged",
      not _vov2.findings, str(_vov2.findings))

# --- QuoteCard zone (owner 2026-12-27): 'lower' seats the quote
# low only over a photo asset; an asset-less card (banked
# QUOTE_BACKDROPS, glowing horizon at ~0.68 H) always centres at
# 0.47 H, above the horizon line.
NODE_QZ = r"""
const [src, file] = process.argv.slice(1);
const { layoutShot } = await import(src + '/layout.mjs');
const fs = await import('node:fs');
const env = { width: 1920, height: 1080, fps: 30 };
const out = {};
for (const s of JSON.parse(fs.readFileSync(file, 'utf8'))) {
  const q = layoutShot(s, env).elements.find(
    (e) => e.kind === 'text' && e.role === 'quote');
  out[s.shot_id] = q ? q.bbox.y + q.bbox.h / 2 : null;
}
process.stdout.write(JSON.stringify(out));
"""
_qz = []
if base.get("QuoteCard") is not None:
    for _sid, _asset in (("QZ-bare", None), ("QZ-photo", {"file": "x.jpg"})):
        _s = copy.deepcopy(base["QuoteCard"])
        _s["shot_id"] = _sid
        _s["props"]["quote"]["zone"] = "lower"
        _s.pop("asset", None)
        if _asset:
            _s["asset"] = _asset
        _qz.append(_s)
with tempfile.NamedTemporaryFile(
        "w", suffix=".json", delete=False) as fh:
    json.dump(_qz, fh)
    _qz_tmp = fh.name
try:
    r = subprocess.run(["node", "--input-type=module", "-e", NODE_QZ,
                        str(ROOT / "src"), _qz_tmp],
                       capture_output=True, text=True)
finally:
    os.unlink(_qz_tmp)
_qy = json.loads(r.stdout) if r.returncode == 0 else {}
check("quote zone: lower with no asset centres above the 0.68 horizon",
      isinstance(_qy.get("QZ-bare"), (int, float))
      and _qy["QZ-bare"] < 1080 * 0.55, str(_qy) + r.stderr[-300:])
check("quote zone: lower with a photo asset still seats low (~0.68)",
      isinstance(_qy.get("QZ-photo"), (int, float))
      and 1080 * 0.58 < _qy["QZ-photo"] < 1080 * 0.75,
      str(_qy) + r.stderr[-300:])

# --- painted-text / counter / opening deliberate violations ---
NODE2 = r"""
const [src] = process.argv.slice(1);
const { layoutShot, assertPaintedText } = await import(src + '/layout.mjs');
const { anchoredCountValue } = await import(src + '/format.mjs');
const env = { width: 1920, height: 1080, fps: 30 };
const out = {};
const attempt = (name, fn) => {
  try { fn(); out[name] = 'laid-out'; }
  catch (e) { out[name] = String(e && e.message || e); }
};
// Margin: text flush to the frame edge must throw.
attempt('margin', () => assertPaintedText('T', [
  { id: 'T:x', kind: 'text', role: 'caption', text: 'X',
    fontSize: 40, bbox: { x: 10, y: 100, w: 200, h: 48 } }],
  { W: 1920, H: 1080, s: 1 }));
attempt('margin_ok', () => assertPaintedText('T', [
  { id: 'T:x', kind: 'text', role: 'caption', text: 'X',
    fontSize: 40, bbox: { x: 64, y: 64, w: 200, h: 48 } }],
  { W: 1920, H: 1080, s: 1 }));
// Phone floors: essential 28px and credit 26px must throw;
// attribution at 30px passes.
attempt('floor_essential', () => assertPaintedText('T', [
  { id: 'T:x', kind: 'text', role: 'caption', text: 'X',
    fontSize: 28, bbox: { x: 100, y: 100, w: 200, h: 34 } }],
  { W: 1920, H: 1080, s: 1 }));
attempt('floor_credit', () => assertPaintedText('T', [
  { id: 'T:c', kind: 'credit', text: 'X', fontSize: 26,
    bbox: { x: 64, y: 960, w: 300, h: 40 } }],
  { W: 1920, H: 1080, s: 1 }));
attempt('floor_attribution_ok', () => assertPaintedText('T', [
  { id: 'T:a', kind: 'text', role: 'attribution', text: 'X',
    fontSize: 30, bbox: { x: 100, y: 900, w: 200, h: 36 } }],
  { W: 1920, H: 1080, s: 1 }));
// Chart axis label (BEFORE) flush to the edge must throw.
attempt('margin_chart_label', () => assertPaintedText('T', [
  { id: 'T:chart', kind: 'chart', geometry: { labels: [
    { text: 'BEFORE', role: 'axis-label', size: 36,
      x: 20, y: 100, w: 140, h: 43 }] } }],
  { W: 1920, H: 1080, s: 1 }));
// Counter: anchored value steps only through real anchors.
const anchors = [{ value: 2.90, at: 0.5 }, { value: 11.65, at: 2.5 }];
out.counter_mid = anchoredCountValue(anchors, 1.5);
out.counter_at = anchoredCountValue(anchors, 2.5);
// Empty opening: diagram first node at 1.5s (no title) throws;
// compare first item at 1.5s throws; settled chart throws.
attempt('opening_diagram', () => layoutShot({
  shot_id: 'T-O', template: 'KineticStatement', duration_s: 8,
  asset: { file: 'x.jpg' },
  props: { statement: { text: 'A claim', reveal: [0.1, 0.6], out: 8 },
           diagram: { layout: 'chain',
             nodes: [{ text: 'A' }, { text: 'B' }, { text: 'C' }],
             edges: [{ from: 0, to: 1 }, { from: 1, to: 2 }],
             steps: [1.5, 2.5, 3.5], out: 8 } } }, env));
attempt('opening_compare', () => layoutShot({
  shot_id: 'T-C', template: 'NumberCard2', duration_s: 8,
  asset: { file: 'x.jpg' },
  props: { compare: { items: [
    { label: 'A', value: 1, text: '$1', at: 1.5 },
    { label: 'B', value: 2, text: '$2', at: 2.5 }] } } }, env));
process.stdout.write(JSON.stringify(out));
"""
r = subprocess.run(["node", "--input-type=module", "-e", NODE2,
                    str(ROOT / "src")],
                   capture_output=True, text=True)
res = json.loads(r.stdout) if r.returncode == 0 else {}
check("painted: text within 64px of edge blocks",
      "safe margin" in res.get("margin", ""), str(res))
check("painted: text at exactly 64px passes",
      res.get("margin_ok") == "laid-out", str(res))
check("painted: essential text under 36px blocks",
      "phone floor" in res.get("floor_essential", ""), str(res))
check("painted: credit under 30px blocks",
      "phone floor" in res.get("floor_credit", ""), str(res))
check("painted: attribution at 30px passes",
      res.get("floor_attribution_ok") == "laid-out", str(res))
check("painted: chart axis label flush to edge blocks",
      "safe margin" in res.get("margin_chart_label", ""), str(res))
check("counter: counts smoothly between anchors, lands exact",
      2.90 < res.get("counter_mid", 0) < 11.65
      and res.get("counter_at") == 11.65, str(res))
check("opening: diagram first node after 0.6s blocks",
      "empty opening" in res.get("opening_diagram", ""), str(res))
check("opening: compare first item after 0.6s blocks",
      "empty opening" in res.get("opening_compare", ""), str(res))

# --- addendum deliberate violations ---
# limits.json <-> limits.mjs parity: a silent merge breaking
# one twin (and the goldens) must redden here.
_limits_json = json.loads((ROOT / "src/limits.json").read_text())
_mjs = (ROOT / "src/limits.mjs").read_text()
_limits_mjs = json.loads(
    _mjs.split("export const LIMITS = ", 1)[1].rstrip().rstrip(";"))
check("limits: limits.json and limits.mjs are identical twins",
      _limits_json == _limits_mjs)
check("limits: phone floors never lowered",
      _limits_json["global"]["essential_text_min_px_at_1080"] >= 36
      and _limits_json["global"]["credit_text_min_px_at_1080"] >= 30
      and _limits_json["global"]["safe_margin_px_at_1080"] >= 64)
# First connector <=1.2s (validator half; layout in NODE2 kin).
_v = vs.Violations()
vs.check_motion_mix(_v, [
    shot("KineticStatement", {"diagram": {
        "layout": "chain",
        "nodes": [{"text": n} for n in "ABC"],
        "edges": [[0, 1], [1, 2]],
        "steps": [0.3, 0.9, 1.5]}}),
    shot("KineticStatement", {"diagram": {
        "layout": "chain",
        "nodes": [{"text": n} for n in "ABC"],
        "edges": [[0, 1], [1, 2]],
        "steps": [0.3, 0.9, 1.5]}}),
], 21)
check("motion: near-duplicate consecutive diagrams block",
      any("near-duplicates" in f["text"]
          for f in _v.findings),
      str(_v.findings))
_v2 = vs.Violations()
vs.check_motion_mix(_v2, [
    {"shot_id": f"S{i}", "template": "KineticStatement",
     "duration_s": 5, "props": {"diagram": {
         "layout": "chain",
         "nodes": [{"text": f"N{i}{j}"} for j in range(3)],
         "edges": [[0, 1], [1, 2]],
         "steps": [0.3, 0.9, 1.5]}}}
    for i in range(4)], 21)
check("motion: text-on-matte over cap blocks",
      any("text-on-matte" in f["text"]
          for f in _v2.findings),
      str(_v2.findings))
# Director gate deliberate violations.
_dir_shots = [
    {"shot_id": f"E21_{i:02d}", "template": tpl,
     "duration_s": 6, "asset": {"file": "x.jpg"}, "props": {}}
    for i, tpl in enumerate(
        ["PhotoFull", "MapShot", "PhotoCard",
         "MoneyFlow2", "DocPage", "AreaCompare",
         "PhotoFull", "TimelineChart2", "PhotoCard",
         "UnitGrid2", "LineChart"])]
_vd = vs.Violations()
vs.check_direction(_vd, _dir_shots, 21, None)
check("director: no director pass refuses",
      any("no chapter map" in f["text"] for f in _vd.findings),
      str(_vd.findings))
_vd2 = vs.Violations()
vs.check_direction(_vd2, _dir_shots, 21, {
    "chapters": [{"title": "A"}, {"title": "B"}],
    "seam": {"shot_id": "E21_02", "hold_s": 0.5}})
check("director: seam without chapter beat refuses",
      any("seam has no chapter beat" in f["text"]
          for f in _vd2.findings), str(_vd2.findings))
_vd3 = vs.Violations()
# The asset-backed >=55% floor binds before the positive visual
# spec era (owner 2026-12-30, VISUAL_SPEC_FROM_EPISODE): judged at
# the last episode before it.
vs.check_direction(_vd3, [
    {"shot_id": f"S{i}", "template": "KineticStatement",
     "duration_s": 6, "props": {}} for i in range(4)],
    vs.VISUAL_SPEC_FROM_EPISODE - 1, {
    "chapters": [{"title": "A"}, {"title": "B"}],
    "seam": {"shot_id": "S2", "hold_s": 1.5}})
check("director: matte >40% and asset-backed <55% refuse",
      any("text-on-matte" in f["text"] for f in _vd3.findings)
      and any("asset-backed" in f["text"]
              for f in _vd3.findings), str(_vd3.findings))
_vd4 = vs.Violations()
vs.check_direction(_vd4, _dir_shots, 21, {
    "chapters": [{"title": "A"}, {"title": "B"}],
    "seam": {"shot_id": "E21_02", "hold_s": 1.5}})
check("director: compliant pass seals", not _vd4.findings,
      str(_vd4.findings))
# D1-D11 style sequence gates.
def _dir_case(shots, director):
    v = vs.Violations()
    vs.check_direction(v, shots, 21, director)
    return [f["text"] for f in v.findings]
_good_dir = {"chapters": [{"title": "A"}, {"title": "B"}],
             "seam": {"shot_id": "E21_02", "hold_s": 1.6}}
check("D5 seam 5s dead air refuses",
      any("seam" in x for x in _dir_case(
          _dir_shots, {**_good_dir, "seam": {
              "shot_id": "E21_02", "hold_s": 5.0}})))
check("D6 diagrams over 12 refuse",
      any("diagram shots > 12" in x for x in _dir_case(
          [{"shot_id": f"S{i}", "template": "PhotoFull",
            "duration_s": 5, "asset": {"file": "x.jpg"},
            "props": {"diagram": {"layout": "chain",
                                  "purpose": "flow"}}}
           for i in range(13)], _good_dir)))
check("D7 diagram without purpose refuses",
      any("purpose" in x for x in _dir_case(
          [{**_dir_shots[0], "props": {"diagram": {
              "layout": "chain"}}}], _good_dir)))
check("D8 decorative transition refuses",
      any("transition" in x for x in _dir_case(
          [{**_dir_shots[0],
            "transition_in": {"kind": "spin"}}], _good_dir)))
check("D9 same-template run over 3 refuses",
      any("same-template" in x for x in _dir_case(
          [{"shot_id": f"S{i}", "template": "PhotoFull",
            "duration_s": 5, "asset": {"file": "x.jpg"},
            "props": {}} for i in range(4)], _good_dir)))
check("D10 floating-icon shot is bare matte, not backed",
      am.director_metrics([
          {"shot_id": "S", "template": "KineticStatement",
           "duration_s": 5, "asset": {"file": "x.jpg"},
           "props": {"icons": [{"name": "bank"}]}}])
      ["asset_backed_runtime_pct"] == 0.0)
# R0-R8 style: seam derived from voice record, pull list.
_seam_shots = [
    {"shot_id": "E21_01", "template": "PhotoFull",
     "start": 0, "end": 100, "duration_s": 100,
     "asset": {"file": "a.jpg"}, "props": {}},
    {"shot_id": "E21_02", "template": "PhotoCard",
     "start": 100, "end": 101.6, "duration_s": 1.6,
     "asset": {"file": "b.jpg"}, "props": {}},
    {"shot_id": "E21_03", "template": "DocPage",
     "start": 101.6, "end": 200, "duration_s": 98.4,
     "asset": {"file": "c.jpg"}, "props": {}}]
_voice = [{"part": 1, "status": "OK", "duration_s": 100.0},
          {"part": 2, "status": "OK", "duration_s": 90.0}]
check("R-seam derived split+breath from voice record",
      am.derive_seam(_voice, _seam_shots) == {
          "split_s": 100.0, "shot_id": "E21_02",
          "breath_s": 1.6, "asset_backed": True})
_vr = vs.Violations()
vs.check_direction(_vr, _seam_shots, 21, _good_dir,
                       voice_rows=_voice,
                       pool={"assets": {}})
check("R-seam derived chapter beat passes",
      not any("seam" in f["text"] for f in _vr.findings),
      str(_vr.findings))
_vr2 = vs.Violations()
vs.check_direction(
    _vr2, _seam_shots, 21,
    {**_good_dir, "images": ["missing.jpg"]},
    voice_rows=_voice, pool={"assets": {}})
check("R-pull-list image absent from pool refuses",
      any("pull-list" in f["text"] for f in _vr2.findings),
      str(_vr2.findings))
_vr3 = vs.Violations()
vs.check_direction(_vr3, _seam_shots, 21, _good_dir,
                       voice_rows=[], pool={"assets": {}})
check("R-no voice record fails closed",
      any("derived narration seam" in f["text"]
          for f in _vr3.findings), str(_vr3.findings))
check("D11 closed episode not re-judged",
      _dir_case(_dir_shots, None) != []
      and vs.check_direction(
          vs.Violations(), _dir_shots, 1, None) is None)
check("identity: packet path declares the episode",
      vs._packet_episode(
          "docs/ledger/task/e21-petrodollar/shotlist.json") == 21
      and vs._packet_episode("/tmp/lab/shotlist.json") is None)

# --- Phase 2A: template-diversity HARD gate (from E03) ---
# Deliberate violations, one rule each; the compliant list
# passes; sealed episodes (E01-E02) are never re-judged; every
# finding rides a CORE check id, so the run exits 1 (hard).
import inspect  # noqa: E402
import lean_contract as _lc  # noqa: E402

_DIV_EP = vs.TEMPLATE_DIVERSITY_FROM_EPISODE


def _dseq(tpls, start=0.0, dur=5.0):
    out, t = [], start
    for i, tpl in enumerate(tpls):
        out.append({"shot_id": f"E03_{i + 1:02d}", "template": tpl,
                    "start": round(t, 3), "end": round(t + dur, 3),
                    "duration_s": dur, "props": {},
                    "narration": ({"cue_ids": []} if tpl == "EndCard"
                                  else {"cue_id": f"E03_C{i + 1}"})})
        t += dur
    return out


def _div(shots, ep=_DIV_EP):
    v = vs.Violations()
    vs.check_template_diversity(v, shots, ep)
    return v


def _texts(v):
    return [f["text"] for f in v.findings]


_P, _K, _T = "PhotoCard", "KineticStatement", "TimelineChart2"
_div_good = _dseq([_P, _K, "PhotoFull", "NumberCard2", _P, "MapShot",
                   _P, _T, _P, "DocPage", _K, "MoneyFlow2", _P,
                   "QuoteCard", "ShareDonut2", _P, "EndCard"])
check("diversity: compliant E03 list passes",
      not _div(_div_good).findings, str(_texts(_div(_div_good))))
check("diversity: era constant is episode 3 (E01-E02 sealed)",
      _DIV_EP == 3)
check("diversity: owner thresholds (70% legacy, 3 uses, 4 distinct)",
      vs.PHOTO_SHARE_CAP_PCT_LEGACY == 70.0
      and vs.MOTION_TEMPLATE_MAX_USES == 3
      and vs.MIN_DISTINCT_ANIMATED == 4
      and tuple(vs.CAPPED_TEMPLATES) == (_K, _T))

_four = ["NumberCard2", "MapShot", "DocPage", "MoneyFlow2"]
# 1. photo share > 70%.
_v = _div(_dseq([_P] * 11 + _four + ["EndCard"]))
check("diversity: PhotoCard/PhotoFull over 70% blocks",
      len(_v.findings) == 1 and "over the 70% cap" in _texts(_v)[0]
      and "11 of 15" in _texts(_v)[0], str(_texts(_v)))
_v = _div(_dseq([_P] * 7 + _four))
check("diversity: photo share 7 of 11 (63.6%) passes",
      not _v.findings, str(_texts(_v)))

# 2. KineticStatement / TimelineChart2 over 3 uses.
for _tpl in (_K, _T):
    _seq = []
    for i in range(4):
        _seq += [_tpl, _four[i % 4]]
    _v = _div(_dseq(_seq))
    check(f"diversity: {_tpl} used 4 times blocks (3-use cap)",
          len(_v.findings) == 1
          and f"{_tpl} is used 4 times" in _texts(_v)[0],
          str(_texts(_v)))
    _v = _div(_dseq(_seq[:-2] + [_four[3]]))
    check(f"diversity: {_tpl} used 3 times passes",
          not _v.findings, str(_texts(_v)))
_v = _div(_dseq((["MapShot", "NumberCard2"] * 6) + _four))
check("diversity: other animated templates are not use-capped",
      not _v.findings, str(_texts(_v)))

# 3. back-to-back KineticStatement.
_v = _div(_dseq([_K, _K] + _four))
check("diversity: back-to-back KineticStatement blocks",
      len(_v.findings) == 1
      and "back-to-back KineticStatement shots E03_01 -> E03_02"
      in _texts(_v)[0], str(_texts(_v)))
_v = _div(_dseq([_K, "MapShot", _K, "DocPage", "MoneyFlow2",
                 "NumberCard2"]))
check("diversity: separated KineticStatements pass",
      not _v.findings, str(_texts(_v)))

# 4. fewer than 4 distinct animated templates.
_v = _div(_dseq([_P, "NumberCard2", _P, "MapShot", _P, "DocPage",
                 _K, _T, "EndCard"]))
check("diversity: 3 distinct animated templates blocks "
      "(KineticStatement/TimelineChart2 do not count)",
      len(_v.findings) == 1 and "uses 3 distinct" in _texts(_v)[0],
      str(_texts(_v)))

# 5. sealed episodes never re-judged; every finding is core.
_bad_all = _dseq([_P] * 12 + [_K, _K] + ["NumberCard2"] * 3)
check("diversity: sealed E01/E02 / no identity not re-judged",
      not _div(_bad_all, ep=1).findings
      and not _div(_bad_all, ep=2).findings
      and not _div(_bad_all, ep=None).findings)
_v = _div(_bad_all)
check("diversity: violations ride a CORE check id (hard fail)",
      _v.findings and all(
          f["check_id"] == "validator.template_contracts"
          and f["check_id"] in _lc.CORE_IDS for f in _v.findings),
      str(_v.findings))

# 6. the animated set is the real registry (templates.tsx).
check("diversity: animated set is registered in templates.tsx",
      vs.ANIMATED_TEMPLATES <= tsx_names,
      str(sorted(vs.ANIMATED_TEMPLATES - tsx_names)))
check("diversity: photo/EndCard/capped templates never count",
      not vs.ANIMATED_TEMPLATES & (vs.PHOTO_TEMPLATES
                                   | {"EndCard", _K, _T}))

# --- Phase 2B: silent EndCard HARD gate (from E03; E01-E02 sealed) ---
def _ec(shots, ep=_DIV_EP, alignment=None):
    v = vs.Violations()
    vs.check_silent_endcard(v, shots, ep, alignment)
    return v


def _align(last_end, tail_untimed=False):
    toks = [{"token": "the", "onset": last_end - 1.0,
             "end": last_end - 0.6},
            {"token": "camp", "onset": last_end - 0.5,
             "end": last_end}]
    if tail_untimed:
        toks.append({"token": "owed", "onset": None, "end": None})
    return {"tokens": toks,
            "atoms": [{"start": last_end - 0.5, "end": last_end}]}


_ec_shots = _dseq([_P, "MapShot", "EndCard"])  # EndCard at 10.0
check("endcard: silent EndCard 0.8 s after the last word passes",
      not _ec(_ec_shots, alignment=_align(9.2)).findings
      and not _ec(_ec_shots, alignment=_align(9.2)
                  ).incomplete_findings)
_v = _ec(_ec_shots, alignment=_align(9.6))
check("endcard: EndCard starting < last word end + 0.8 s blocks",
      len(_v.findings) == 1 and "starts at 10.0 s" in _texts(_v)[0]
      and "9.600" in _texts(_v)[0], str(_texts(_v)))
_v = _ec(_ec_shots, alignment=_align(10.38))
check("endcard: EndCard over the last word (E28 shape) blocks",
      len(_v.findings) == 1, str(_texts(_v)))
_cued = copy.deepcopy(_ec_shots)
_cued[-1]["narration"] = {"cue_ids": ["E03_C3"]}
_v = _ec(_cued, alignment=_align(9.0))
check("endcard: cue_ids on the EndCard block",
      len(_v.findings) == 1 and "carries cue_ids" in _texts(_v)[0],
      str(_texts(_v)))
_v = _ec(_dseq([_P, "MapShot"]), alignment=_align(5.0))
check("endcard: no closing EndCard blocks (silent EndCard mandatory)",
      len(_v.findings) == 1 and "not a silent EndCard"
      in _texts(_v)[0], str(_texts(_v)))
_mid = _dseq([_P, "EndCard", "MapShot"])
_mid[1]["narration"] = {"cue_id": "E03_C2"}
_v = _ec(_mid, alignment=_align(5.0))
check("endcard: a cued EndCard anywhere blocks, and so does no "
      "closing card",
      len(_v.findings) == 2, str(_texts(_v)))
_v = _ec(_ec_shots, alignment=_align(9.0, tail_untimed=True))
check("endcard: untimed final token is INCOMPLETE, never a pass",
      not _v.findings and _v.incomplete_findings
      and "untimed" in _v.incomplete_findings[0]["text"],
      str(_v.incomplete_findings))
_v = _ec(_ec_shots, alignment=None)
check("endcard: no alignment is INCOMPLETE, never a pass",
      not _v.findings and len(_v.incomplete_findings) == 1)
_v = _ec(_cued, alignment=_align(10.38))
check("endcard: violations ride a CORE check id (hard fail)",
      _v.findings and all(
          f["check_id"] == "validator.narration_coverage_tiling"
          and f["check_id"] in _lc.CORE_IDS for f in _v.findings),
      str(_v.findings))
check("endcard: sealed E01 / E02 / no identity not re-judged",
      not _ec(_cued, ep=1, alignment=_align(10.38)).findings
      and not _ec(_cued, ep=2, alignment=_align(10.38)).findings
      and not _ec(_cued, ep=None, alignment=None
                  ).incomplete_findings)

# --- E03 visual-defect gates (owner order 2026-12-26; from E03) ---
def _vd(shots, ep=vs.VISUAL_DEFECTS_FROM_EPISODE, pool=None,
        assets_dir=None):
    v = vs.Violations()
    vs.check_visual_defects(v, shots, ep, pool_assets=pool,
                            assets_dir=assets_dir)
    return v


def _photo(sid, f, caption=None, tpl="PhotoFull"):
    props = {"camera": {"name": "slow-push-in"}}
    if caption:
        props["caption"] = {"text": caption}
    return {"shot_id": sid, "template": tpl, "asset": {"file": f},
            "asset_id": f, "props": props}


def _map(sid, f, pts):
    s = _photo(sid, f, tpl="MapShot")
    s["props"]["path"] = {"points": pts}
    return s


def _area(sid, b, a, title="SPAN", source="NTSB report HAR-71-01"):
    return {"shot_id": sid, "template": "AreaCompare",
            "props": {"title": {"text": title}, "source": source,
                      "chart": {"before": {"label": "B", "value": b},
                                "after": {"label": "A", "value": a}}}}


_E3_DUMMY = [[0.2, 0.75], [0.5, 0.5], [0.8, 0.3]]
# 1. asset clones — the exact E3 pattern
_clones = [_photo("E03_001", "01-silver-bridge-postcard-dpla-a.jpg",
                  "SILVER BRIDGE — PRE-COLLAPSE"),
           _photo("E03_003", "01-silver-bridge-postcard-dpla-b.jpg"),
           _photo("E03_052", "26-ntsb-fig7-crack-eyebar-330-b.jpg",
                  "PRE-EXISTING CRACK, EYEBAR 330 — DETAIL"),
           _photo("E03_054", "26-ntsb-fig7-crack-eyebar-330_c.jpg",
                  "PRE-EXISTING CRACK, EYEBAR 330 — CLOSE-UP")]
_v = _vd(_clones)
check("visual: -a/-b and -b/_c asset clones block (E3 pattern)",
      sum("asset clones" in x for x in _texts(_v)) == 2
      and sum("DETAIL/CLOSE-UP" in x for x in _texts(_v)) == 2
      and all(f["check_id"] in _lc.CORE_IDS for f in _v.findings),
      str(_texts(_v)))
_clean = [_photo("E03_001", "01-silver-bridge-postcard.jpg",
                 "SILVER BRIDGE — PRE-COLLAPSE"),
          _photo("E03_002", "02-collapse-aerial.jpg"),
          _photo("E03_003", "03-eyebar-a-frame.jpg",
                 "EYEBAR — DETAIL")]
check("visual: distinct real assets (and a lone DETAIL caption) pass",
      not _vd(_clean).findings, str(_texts(_vd(_clean))))

# 2. 1-bit / xerox scans and blank white frames
try:
    from PIL import Image as _Img
    import random as _rnd
    _tmp = Path(tempfile.mkdtemp(prefix="vd-scan-"))
    _rnd.seed(7)
    _bin = _Img.new("L", (400, 300), 255)
    _px = _bin.load()
    for _y in range(300):
        for _x in range(400):
            if _rnd.random() < 0.35:
                _px[_x, _y] = 0
    _bin.convert("RGB").save(_tmp / "fax.png")
    _white = _Img.new("L", (400, 300), 250)
    for _x in range(40, 120):
        _white.putpixel((_x, 150), 0)
    _white.save(_tmp / "blank.png")
    _photo_img = _Img.new("L", (400, 300))
    _photo_img.putdata([int(30 + 190 * ((x / 400 + y / 300) / 2))
                        for y in range(300) for x in range(400)])
    _photo_img.save(_tmp / "archival.png")
    _card = _Img.new("RGB", (400, 300), (11, 25, 44))   # navy #0B192C
    for _x in range(60, 340):
        for _y in range(140, 160):
            _card.putpixel((_x, _y), (248, 250, 252))
    _card.save(_tmp / "card.png")
    _black_card = _Img.new("L", (400, 300), 5)
    for _x in range(60, 340):
        for _y in range(140, 200):
            _black_card.putpixel((_x, _y), 250)
    _black_card.save(_tmp / "gen.png")
    _pool = {"gen.png": {"license": "generated in-house",
                         "file": "gen.png"}}
    _v = _vd([_photo("E03_010", "fax.png"),
              _photo("E03_011", "blank.png")], assets_dir=_tmp)
    check("visual: 1-bit fax scan and blank white frame block",
          len(_v.findings) == 2
          and any("1-bit" in x for x in _texts(_v))
          and any("blank white" in x for x in _texts(_v)),
          str(_texts(_v)))
    _v = _vd([_photo("E03_012", "archival.png"),
              _photo("E03_013", "card.png"),
              _photo("E03_014", "gen.png")], pool=_pool,
             assets_dir=_tmp)
    check("visual: archival greyscale, navy card, generated card pass",
          not _v.findings and not _v.incomplete_findings,
          str(_texts(_v)))
    check("visual: no --assets-dir means no tone judgement",
          not _vd([_photo("E03_010", "fax.png")]).findings)
except ImportError:
    check("visual: Pillow present (suite prerequisite)", False)

# 3. dummy MapShot paths
_maps = [_map("E03_004", "13-confluence.jpg", _E3_DUMMY),
         _map("E03_010", "08-memorial-bridge.jpg", _E3_DUMMY)]
_v = _vd(_maps)
check("visual: copy-pasted MapShot path.points block (E3 dummy)",
      any("share the exact same" in x for x in _texts(_v))
      and sum("straight" in x for x in _texts(_v)) == 2,
      str(_texts(_v)))
_v = _vd([_map("E03_020", "x.jpg", [[0.1, 0.1], [0.5, 0.5],
                                     [0.9, 0.9]])])
check("visual: a strictly collinear diagonal blocks",
      len(_v.findings) == 1 and "straight" in _texts(_v)[0])
_v = _vd([_map("E03_021", "route1.jpg", [[0.12, 0.70], [0.35, 0.42],
                                         [0.52, 0.55], [0.81, 0.22]]),
          _map("E03_022", "route2.jpg", [[0.30, 0.20], [0.62, 0.35],
                                         [0.58, 0.71]])])
check("visual: distinct bent routes pass", not _v.findings,
      str(_texts(_v)))

# 4. internal credit leak, RECAP title, duplicate AreaCompare
_v = _vd([_area("E03_028", 105000, 26000,
                source="Design figures via fact-check"),
          _area("E03_104", 105000, 26000,
                title="RECAP: ULTIMATE VS WORKING STRESS")])
check("visual: fact-check credit, RECAP title, duplicate "
      "AreaCompare block (E3 pattern)",
      any("fact-check" in x for x in _texts(_v))
      and any("RECAP" in x for x in _texts(_v))
      and any("repeats (before 105000, after 26000)" in x
              for x in _texts(_v))
      and len(_v.findings) == 3, str(_texts(_v)))
_v = _vd([_photo("E03_030", "y.jpg", "SPAN — 1928")])
_v2 = _vd([dict(_photo("E03_031", "z.jpg"),
                credit="Columbus Metropolitan Library via fact-check")])
check("visual: a fact-check shot credit blocks; clean caption passes",
      not _v.findings and len(_v2.findings) == 1)
_v = _vd([_area("E03_040", 700, 380, title="CENTER SPAN VS SIDE SPAN",
                source="WVDOT bridge history"),
          _area("E03_041", 9, 2, title="BARS IN EVERY LINK",
                source="Structure Magazine")])
check("visual: distinct AreaCompares with real sources pass",
      not _v.findings, str(_texts(_v)))

# Sealed episodes are never re-judged.
_bad = _clones + _maps + [_area("E03_028", 1, 2, source="via fact-check"),
                          _area("E03_104", 1, 2, title="RECAP: X")]
check("visual: sealed E01 / E02 / no identity not re-judged",
      not _vd(_bad, ep=1).findings and not _vd(_bad, ep=2).findings
      and not _vd(_bad, ep=None).findings)

# Wiring: both gates run inside the validator's main path.
_src = inspect.getsource(vs._main_inner)
check("wiring: _main_inner runs the diversity, EndCard and visual-defect gates",
      "check_template_diversity(" in _src
      and "check_silent_endcard(v, shots, _ep_num, "
          "alignment=_alignment)" in _src
      and "check_visual_defects(v, shots, _ep_num," in _src)

# --- Cinematic floor (owner 2026-12-29, hard from E08) ---
# Photo cap 55%, >=4 transition_in (dissolve/push/wipe), >=2
# parallax/camera_path motion shots, >=1 banded DocPage when any
# DocPage exists. Closed/in-flight episodes (<E08) keep the old rules.
_CF = vs.CINEMATIC_FLOOR_FROM_EPISODE
_PAR = {"layers": [{"file": "bg.png", "depth": 0.2},
                   {"file": "fg.png", "depth": 1.0}]}
_CAM = {"keys": [{"t": 0, "scale": 1.0, "x": 0.5, "y": 0.5},
                 {"t": 1, "scale": 1.3, "x": 0.4, "y": 0.45}]}


def _cine():
    s = _dseq([_P, _K, "NumberCard2", _P, "MapShot", "DocPage",
               "TimelineChart2", _P, "QuoteCard", "MoneyFlow2", _P,
               "ShareDonut2", "EndCard"])
    for i, kind in ((1, "dissolve"), (4, "push"), (6, "wipe"),
                    (9, "dissolve")):
        s[i]["transition_in"] = {"kind": kind, "dur_s": 0.6}
    s[0]["props"] = {"parallax": copy.deepcopy(_PAR)}
    s[3]["props"] = {"camera_path": copy.deepcopy(_CAM)}
    s[5]["props"] = {"passage": {"lines": [2, 3]}}
    return s


def _cf(shots, ep=_CF):
    v = vs.Violations()
    vs.check_template_diversity(v, shots, ep, numeric_evidence=["x"])
    vs.check_cinematic_floor(v, shots, ep)
    return v


import copy  # noqa: E402
check("cinematic floor: constants (E08, 55%, 4 transitions, 2 motion)",
      _CF == 8 and vs.PHOTO_SHARE_CAP_PCT == 55.0
      and vs.PHOTO_SHARE_CAP_PCT_LEGACY == 70.0
      and vs.CINEMATIC_MIN_TRANSITIONS == 4
      and vs.CINEMATIC_MIN_MOTION_SHOTS == 2
      and vs.CINEMATIC_TRANSITION_KINDS
      == {"dissolve", "push", "wipe"})
check("cinematic floor: compliant E08 list passes",
      not _cf(_cine()).findings, str(_texts(_cf(_cine()))))

# 1. photo share 55% from E08 (70% before).
_ph = _dseq([_P] * 7 + ["SlopeChart2", "NumberCard2", "MapShot",
                         "UnitGrid2"])  # 7/11 = 63.6%
_v = vs.Violations()
vs.check_template_diversity(_v, _ph, _CF, numeric_evidence=["x"])
check("cinematic floor: photo 63.6% blocks at E08 (55% cap)",
      len(_v.findings) == 1 and "over the 55% cap" in _texts(_v)[0],
      str(_texts(_v)))
_v = vs.Violations()
vs.check_template_diversity(_v, _ph, _CF - 1, numeric_evidence=["x"])
check("cinematic floor: same 63.6% passes at E07 (legacy 70% cap)",
      not _v.findings, str(_texts(_v)))
_ph55 = _dseq([_P] * 6 + ["SlopeChart2", "NumberCard2", "MapShot",
                          "UnitGrid2", "QuoteCard"])  # 54.5%
_v = vs.Violations()
vs.check_template_diversity(_v, _ph55, _CF, numeric_evidence=["x"])
check("cinematic floor: photo 6 of 11 (54.5%) passes at E08",
      not _v.findings, str(_texts(_v)))

# 2. transitions: 3 blocks; cut / unknown kinds never count.
_s = _cine()
_s[9].pop("transition_in")
_v = _cf(_s)
check("cinematic floor: 3 transitions block (needs 4)",
      len(_v.findings) == 1 and "3 shot(s) carry a transition_in"
      in _texts(_v)[0], str(_texts(_v)))
_s[9]["transition_in"] = {"kind": "cut", "dur_s": 0.0}
check("cinematic floor: a 'cut' transition does not count",
      any("transition_in" in x for x in _texts(_cf(_s))))
_s = _cine()
for x in _s:
    x.pop("transition_in", None)
_v = _cf(_s)
check("cinematic floor: 0 transitions block",
      any("0 shot(s) carry a transition_in" in x for x in _texts(_v)),
      str(_texts(_v)))

# 3. motion: one motion shot blocks; stubs never count.
_s = _cine()
_s[3]["props"] = {}
_v = _cf(_s)
check("cinematic floor: 1 parallax/camera_path shot blocks (needs 2)",
      len(_v.findings) == 1 and "1 cinematic motion shot(s)"
      in _texts(_v)[0], str(_texts(_v)))
_s[3]["props"] = {"camera_path": {"keys": [
    {"scale": 1.0, "x": 0.5, "y": 0.5}]}}
check("cinematic floor: a one-key camera_path does not count",
      any("cinematic motion" in x for x in _texts(_cf(_s))))
_s[3]["props"] = {"parallax": {"layers": [{"file": "a.png",
                                           "depth": 1}]}}
check("cinematic floor: a one-layer parallax does not count",
      any("cinematic motion" in x for x in _texts(_cf(_s))))
_s = _cine()
_s[3]["props"] = {"parallax": copy.deepcopy(_PAR)}
check("cinematic floor: two parallax shots (no camera_path) pass",
      not _cf(_s).findings, str(_texts(_cf(_s))))

# 4. DocPage band: all band_none blocks; no DocPage needs none.
_s = _cine()
_s[5]["props"] = {"band_none": "page carries no quoted line",
                  "focus": {"x0": 0.1, "x1": 0.9, "y0": 0.1,
                            "y1": 0.5}}
_v = _cf(_s)
check("cinematic floor: every DocPage band_none blocks",
      len(_v.findings) == 1 and "band_none" in _texts(_v)[0]
      and "props.passage" in _texts(_v)[0], str(_texts(_v)))
_s[5]["props"] = {"band_derived": {"passage": [2, 3]}}
check("cinematic floor: a DocPage with band_derived passes",
      not _cf(_s).findings, str(_texts(_cf(_s))))
_s[5]["template"] = "UnitGrid2"
_s[5]["props"] = {}
check("cinematic floor: no DocPage in the episode -> no band rule",
      not _cf(_s).findings, str(_texts(_cf(_s))))

# Closed episodes are never re-judged: a flat E03-E07 list passes.
_flat = _dseq([_P, _K, "NumberCard2", _P, "MapShot", "DocPage",
               "TimelineChart2", _P, "QuoteCard", "MoneyFlow2", _P,
               "ShareDonut2", "EndCard"])
_flat[5]["props"] = {"band_none": "x"}
for _ep in (3, 6, 7):
    _v = vs.Violations()
    vs.check_cinematic_floor(_v, _flat, _ep)
    check(f"cinematic floor: E{_ep} (closed era) is never judged",
          not _v.findings, str(_texts(_v)))
_v = vs.Violations()
vs.check_cinematic_floor(_v, _flat, _CF)
check("cinematic floor: the same flat list at E08 trips all three "
      "floors", len(_v.findings) == 3, str(_texts(_v)))
_src_cf = inspect.getsource(vs)
check("cinematic floor: wired into the template_contracts core check",
      "check_cinematic_floor(v, shots, _ep_num)" in _src_cf
      and _src_cf.index("check_cinematic_floor(v, shots, _ep_num)")
      > _src_cf.index("with v.check('validator.template_contracts'):"))


# ---- Positive visual allowlist (owner 2026-12-30) ----
from PIL import Image as _Img  # noqa: E402
_VA = vs.VISUAL_ALLOWLIST_FROM_EPISODE
_va_dir = Path(tempfile.mkdtemp(prefix="visual-allowlist-"))


def _grad(name, w=1200, h=675, mode="L"):
    im = _Img.new("L", (w, h))
    im.putdata([(x * 255) // (w - 1) for _y in range(h)
                for x in range(w)])
    if mode == "RGB":
        im = _Img.merge("RGB", (im, im.transpose(
            _Img.FLIP_LEFT_RIGHT), im))
    im.save(_va_dir / name)
    return name


def _scan(name, w=1200, h=675):
    im = _Img.new("1", (w, h), 1)
    im.putdata([0 if ((x // 7) + (y // 5)) % 3 == 0 else 1
                for y in range(h) for x in range(w)])
    im.convert("L").save(_va_dir / name)
    return name


_grad("grey.png")
_grad("color.jpg", mode="RGB")
_grad("small.png", 800, 450)
_scan("scan.png")
(_va_dir / "diagram.svg").write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>')


def _vshot(tpl, sid, start, end, asset=None, **kw):
    s = {"shot_id": sid, "template": tpl, "start": start, "end": end,
         "props": {}}
    if asset:
        s["asset_id"] = sid
        s["asset"] = {"file": asset}
    s.update(kw)
    return s


def _va(shots, ep=None, pool=None, assets=_va_dir):
    v = vs.Violations()
    vs.check_visual_allowlist(v, shots, _VA if ep is None else ep,
                              pool_assets=pool or {},
                              assets_dir=assets)
    return v


def _paced(first_tpl="PhotoCard", first_asset="grey.png", n=15,
           dur=6.0, extra=None):
    out = [_vshot(first_tpl, "A1", 0.0, dur, first_asset)]
    for i in range(1, n):
        tpl = "NumberCard2" if i == 3 else "PhotoCard"
        out.append(_vshot(tpl, f"A{i + 1}", i * dur, (i + 1) * dur,
                          "grey.png" if tpl == "PhotoCard" else None))
    return out + (extra or [])


check("visual allowlist: constants (1000x540, 32 levels, 15% "
      "midtones 30-225, 7.0s over 90s)",
      vs.VISUAL_PHOTO_MIN_W == 1000 and vs.VISUAL_PHOTO_MIN_H == 540
      and vs.VISUAL_MIN_GREY_LEVELS == 32
      and vs.VISUAL_MIN_MIDTONE_SHARE == 0.15
      and (vs.VISUAL_MIDTONE_LO, vs.VISUAL_MIDTONE_HI) == (30, 225)
      and vs.VISUAL_OPENING_MAX_AVG_S == 7.0
      and vs.VISUAL_OPENING_WINDOW_S == 90.0)
check("visual allowlist: continuous-tone grayscale photo >=1000x540 "
      "passes", vs.photo_clarity_problem(_va_dir / "grey.png") is None)
check("visual allowlist: continuous-tone color photo passes",
      vs.photo_clarity_problem(_va_dir / "color.jpg") is None)
_why = vs.photo_clarity_problem(_va_dir / "scan.png") or ""
check("visual allowlist: 1-bit binarized scan fails with the "
      "continuous-tone message",
      "not continuous-tone" in _why
      and "continuous-tone requirement" in _why, _why)
_why = vs.photo_clarity_problem(_va_dir / "small.png") or ""
check("visual allowlist: 800x450 photo fails on resolution",
      "below the 1000x540 minimum" in _why, _why)
check("visual allowlist: compliant paced list passes",
      not _va(_paced()).findings and not _va(_paced()).incomplete,
      str(_texts(_va(_paced()))))
_v = _va(_paced(first_tpl="PhotoFull", first_asset="scan.png"))
check("visual allowlist: PhotoFull bound to a 1-bit scan blocks",
      len(_v.findings) == 1 and "A1" in _texts(_v)[0]
      and "continuous-tone requirement" in _texts(_v)[0],
      str(_texts(_v)))
_v = _va(_paced(first_tpl="QuoteCard", first_asset="scan.png"))
check("visual allowlist: a scan as a QuoteCard photo background "
      "blocks", len(_v.findings) == 1, str(_texts(_v)))
for _tpl, _asset in (("DocPage", "scan.png"), ("MapShot", "scan.png"),
                     ("KineticStatement", "diagram.svg"),
                     ("TimelineChart2", None), ("QuoteCard", None),
                     ("NumberCard2", None)):
    _v = _va(_paced(first_tpl=_tpl, first_asset=_asset))
    check(f"visual allowlist: explicit non-photo {_tpl}"
          f"{' + ' + _asset if _asset else ''} passes",
          not _v.findings and not _v.incomplete, str(_texts(_v)))
_s = _paced(first_tpl="NumberCard2", first_asset="scan.png")
_v = _va(_s, pool={"A1": {"file": "scan.png",
                          "visual_type": "diagram"}})
check("visual allowlist: pool visual_type diagram exempts a "
      "non-photo template's raster", not _v.findings, str(_texts(_v)))
_s = _paced(first_tpl="PhotoCard", first_asset="scan.png")
_v = _va(_s, pool={"A1": {"file": "scan.png",
                          "visual_type": "diagram"}})
check("visual allowlist: visual_type never exempts a PhotoCard",
      len(_v.findings) == 1, str(_texts(_v)))
_v = _va(_paced(extra=[_vshot("Mystery", "Z", 200.0, 205.0)]))
check("visual allowlist: an untyped template blocks",
      any("'Mystery' is not typed" in x for x in _texts(_v)),
      str(_texts(_v)))
_v = _va(_paced(), assets=None)
check("visual allowlist: no --assets-dir is INCOMPLETE, never a pass",
      not _v.findings and len(_v.incomplete) == 14, str(_v.incomplete))
# Opening 90 s pacing.
_v = _va(_paced(n=9, dur=10.0))
check("visual allowlist: opening averaging 10.00s blocks (cap 7.0s)",
      any("averages 10.00s per shot" in x for x in _texts(_v)),
      str(_texts(_v)))
_s = [_vshot("PhotoCard", f"P{i}", i * 7.5, (i + 1) * 7.5, "grey.png")
      for i in range(12)]
_s[2] = _vshot("AreaCompare", "P2", 15.0, 22.5)
check("visual allowlist: opening averaging exactly 7.0-ish (7.50) "
      "blocks", any("averages 7.50s" in x for x in _texts(_va(_s))))
_s = [_vshot("PhotoCard", f"P{i}", i * 6.0, (i + 1) * 6.0, "grey.png")
      for i in range(16)]
_v = _va(_s)
check("visual allowlist: an all-photo opening blocks (needs 1 "
      "non-photo)", len(_v.findings) == 1
      and "no non-photo visual" in _texts(_v)[0], str(_texts(_v)))
_s[10] = _vshot("DocPage", "P10", 60.0, 66.0, "scan.png")
check("visual allowlist: one DocPage in the opening satisfies it",
      not _va(_s).findings, str(_texts(_va(_s))))
_s = _paced() + [_vshot("PhotoCard", "LATE", 95.0, 140.0, "grey.png")]
check("visual allowlist: a long shot after 1:30 is not in the window",
      not _va(_s).findings, str(_texts(_va(_s))))
_s = _paced(n=9, dur=10.0, first_asset="scan.png")
_v = _va(_s, ep=_VA - 1)
check(f"visual allowlist: E{_VA - 1} (closed/in-flight era) is never "
      f"judged", not _v.findings and not _v.incomplete)
_src_va = (HERE / "validate_shotlist.py").read_text()
check("visual allowlist: wired into the validator main",
      "check_visual_allowlist(v, shots, _ep_num," in _src_va
      and "assets_dir=args.assets_dir)" in _src_va)


print(f"\ntemplate_motion_tests: "
      f"{'ALL PASS' if not FAILS else 'FAIL ' + str(FAILS)} "
      f"({RAN[0]} cases)")
raise SystemExit(1 if FAILS else 0)
