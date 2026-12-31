#!/usr/bin/env python3
"""visual_spec_negative_tests.py — the positive visual spec
(owner order 2026-12-30; docs/RULES.md S23 amendment + S24,
docs/STAGE_RULES.md "Positive visual spec"), hard pre-render
from Episode 10 (validate_shotlist.VISUAL_SPEC_FROM_EPISODE;
E09 West Gate is the latest episode, closed episodes are never
re-judged).

Planted defects must FAIL through the real consumers, and their
fixed twins must pass:
  * pacing — a 6.01 s gap between visual events fails, exactly
    6.0 s passes, an in-shot diagram/compare beat resets the gap,
    a camera_path key does not;
  * opening — a static 10 s PhotoFull opening (Ken Burns only)
    fails, a camera_path photo opening fails, a diagram-beat or
    animated-template opening passes;
  * photo cap — 31% photo-as-content shots fail at E10, 30%
    passes; E09 still runs under the old 55% cap and the old
    director asset-backed >=55% floor;
  * document format — a full-frame DocPage or a document used as
    a full-frame asset fails from E10 (not at E09); a QuoteCard
    with props.source_chip {file, citation} passes; a broken or
    misplaced chip fails; the layout paints the chip small;
  * hero photo quality — the ONE photo-quality check: a binarized
    photocopy blob fails, a 1000 px wide or 500 px tall gradient
    fails, a continuous 1600 px gradient passes; every photo-role
    raster is judged (PhotoSplit, raster backgrounds), never a
    source chip / .svg / MapShot; no --assets-dir is INCOMPLETE;
  * dedupe — one binarized 800 px scan is exactly one finding
    across the allowlist, E03 visual-defect and hero checks; one
    slow opening is exactly one finding across the allowlist and
    pacing checks; a DocPage is exactly one finding;
  * HeroObject (#27) — its cross_section stages and ledger entries
    are pacing events, it opens a film, and it is typed non-photo /
    animated in every list; a QuoteCard scan bound only as its
    source chip is not judged as a photo;
  * packaging (K24) — a 56-char title fails the proof, 55 passes;
    a title without its anchor or without a number/contrast
    fails; a focal box under 40% of the frame fails.
Wired in .github/workflows/ci.yml (frozen-format suite loop).
"""
import copy
import inspect
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "TOOLCHAIN/SYSTEM/scripts/python"))
import validate_shotlist as vs  # noqa: E402
import thumbnail_contract as tc  # noqa: E402

FAILS = []
RAN = [0]
N = vs.VISUAL_SPEC_FROM_EPISODE


def check(name, ok, detail=""):
    RAN[0] += 1
    print(("PASS  " if ok else "FAIL  ") + name
          + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def texts(v):
    return [f["text"] for f in v.findings]


def seq(specs):
    """[(template, duration, props?)] -> timed shots."""
    out, t = [], 0.0
    for i, spec in enumerate(specs):
        tpl, dur = spec[0], spec[1]
        props = copy.deepcopy(spec[2]) if len(spec) > 2 else {}
        out.append({"shot_id": f"E10_{i + 1:03d}", "template": tpl,
                    "start": round(t, 3), "end": round(t + dur, 3),
                    "duration_s": dur, "props": props})
        t += dur
    return out


def diagram(*beats):
    n = len(beats)
    return {"diagram": {
        "layout": "chain", "purpose": "flow",
        "nodes": [{"text": f"Node {k}"} for k in range(n)],
        "edges": [{"from": k, "to": k + 1} for k in range(n - 1)],
        "steps": list(beats)}}


def compare(*beats):
    return {"compare": {"items": [
        {"label": f"L{k}", "value": 10 * (k + 1), "text": str(k),
         "at": b} for k, b in enumerate(beats)]}}


CAM = {"camera_path": {"keys": [{"at": 0, "scale": 1.0, "x": 0, "y": 0},
                                {"at": 5, "scale": 1.2, "x": 2, "y": 0}]}}
OPEN = ("PhotoFull", 4.0, diagram(0.5, 1.5, 3.0))


def pacing(shots, ep=N):
    v = vs.Violations()
    vs.check_visual_pacing(v, shots, ep)
    return v


# ---------------------------------------------------------------- era
check("era: positive visual spec binds from Episode 10, caps as ordered",
      N == 10 and vs.PACING_MAX_GAP_S == 6.0
      and vs.OPENING_WINDOW_S == 5.0
      and vs.PHOTO_SHARE_CAP_PCT_V2 == 30.0
      and vs.PHOTO_SHARE_CAP_PCT == 55.0
      and vs.HERO_MIN_WIDTH_PX == 1200
      and vs.HERO_MIN_HEIGHT_PX == 540
      and vs.HERO_MIN_GRAY_LEVELS == 32
      and vs.HERO_MIN_MIDTONE_SHARE == 0.15)

# ------------------------------------------------------------- pacing
ok_list = seq([OPEN, ("NumberCard2", 6.0), ("MapShot", 5.0),
               ("EndCard", 12.0)])
check("pacing: compliant E10 list passes (12 s silent EndCard exempt)",
      not pacing(ok_list).findings, str(texts(pacing(ok_list))))
gap = seq([OPEN, ("NumberCard2", 6.01), ("MapShot", 5.0),
           ("EndCard", 5.0)])
v = pacing(gap)
check("pacing: a 6.01 s gap fails",
      len(v.findings) == 1 and "6.01 s with no new visual event"
      in texts(v)[0], str(texts(v)))
check("pacing: exactly 6.0 s passes",
      not pacing(seq([OPEN, ("NumberCard2", 6.0),
                      ("EndCard", 5.0)])).findings)
long_shot = seq([OPEN, ("KineticStatement", 10.0), ("EndCard", 5.0)])
check("pacing: a 10 s shot with no in-shot event fails",
      any("10.00 s with no new visual event" in x
          for x in texts(pacing(long_shot))), str(texts(pacing(long_shot))))
reset = seq([OPEN, ("KineticStatement", 10.0, diagram(1.0, 4.0, 7.0)),
             ("EndCard", 5.0)])
check("pacing: in-shot diagram beats reset the gap (10 s shot passes)",
      not pacing(reset).findings, str(texts(pacing(reset))))
reset_cmp = seq([OPEN, ("NumberCard2", 10.0, compare(2.0, 5.5)),
                 ("EndCard", 5.0)])
check("pacing: in-shot compare beats reset the gap",
      not pacing(reset_cmp).findings, str(texts(pacing(reset_cmp))))
words = seq([OPEN, ("KineticStatement", 10.0, dict(
    diagram({"word": 0}, {"word": 1}, {"word": 2}),
    words=[{"text": "a", "at": 1.0}, {"text": "b", "at": 4.5},
           {"text": "c", "at": 7.5}])), ("EndCard", 5.0)])
check("pacing: word-anchored beats ({word: i}) resolve and count",
      not pacing(words).findings, str(texts(pacing(words))))
cam = seq([OPEN, ("PhotoFull", 10.0, CAM), ("EndCard", 5.0)])
check("pacing: camera_path keys are not events (10 s photo still fails)",
      any("with no new visual event" in x for x in texts(pacing(cam))))
fake = seq([OPEN, ("KineticStatement", 10.0, {"diagram": {
    "layout": "chain", "nodes": [{"text": "A"}, {"text": "B"}],
    "edges": [{"from": 0, "to": 1}], "steps": [2.0, 6.0]}}),
    ("EndCard", 5.0)])
check("pacing: a two-box (fake) diagram's beats do not count",
      any("with no new visual event" in x for x in texts(pacing(fake))))
tail = seq([OPEN, ("NumberCard2", 5.0), ("MapShot", 7.0)])
check("pacing: the last narrated shot's tail counts (no EndCard)",
      any("7.00 s with no new visual event" in x
          for x in texts(pacing(tail))), str(texts(pacing(tail))))
check("pacing: E09 (closed era) is never judged",
      not pacing(long_shot, ep=N - 1).findings)

# ------------------------------------------------------------ opening
static = seq([("PhotoFull", 10.0, {"camera": {"name": "slow-push-in",
                                              "scaleFrom": 1.0,
                                              "scaleTo": 1.1}}),
              ("NumberCard2", 5.0), ("EndCard", 5.0)])
v = pacing(static)
check("opening: a static 10 s PhotoFull (Ken Burns only) fails",
      any("no animated outcome/tension event" in x for x in texts(v))
      and any("no visual event lands inside the opening" in x
              for x in texts(v))
      and any("10.00 s with no new visual event" in x for x in texts(v)),
      str(texts(v)))
campath = seq([("PhotoFull", 3.0, CAM), ("NumberCard2", 5.0),
               ("EndCard", 5.0)])
v = pacing(campath)
check("opening: a camera_path photo cannot open the film",
      len(v.findings) == 1
      and "no animated outcome/tension event" in texts(v)[0],
      str(texts(v)))
chart_open = seq([("SlopeChart2", 4.0), ("PhotoCard", 5.0),
                  ("EndCard", 5.0)])
check("opening: an animated data template opening passes",
      not pacing(chart_open).findings, str(texts(pacing(chart_open))))
late = seq([("PhotoFull", 5.5, diagram(5.2, 5.3, 5.4)),
            ("NumberCard2", 5.0), ("EndCard", 5.0)])
v = pacing(late)
check("opening: a diagram whose beats land after 5.0 s fails",
      any("no animated outcome/tension event" in x for x in texts(v)),
      str(texts(v)))
check("opening: E09 is never judged",
      not pacing(static, ep=N - 1).findings)


# ---------------------------------------------------------- photo cap
def photo_mix(n_photo, n_total):
    tpls = (["PhotoCard"] * n_photo
            + ["SlopeChart2", "NumberCard2", "MapShot", "UnitGrid2",
               "QuoteCard", "AreaCompare", "MoneyFlow2", "ShareDonut2",
               "WaterfallChart2", "DualLineChart2"]
            * ((n_total - n_photo) // 10 + 1))[:n_total]
    return seq([(t, 5.0) for t in tpls] + [("EndCard", 5.0)])


def cap(shots, ep):
    v = vs.Violations()
    vs.check_template_diversity(v, shots, ep, numeric_evidence=["x"])
    return [x for x in texts(v) if "% cap" in x]


check("photo cap: 31% photo shots fail at E10",
      any("over the 30% cap" in x for x in cap(photo_mix(31, 100), N)),
      str(cap(photo_mix(31, 100), N)))
check("photo cap: 30% photo shots pass at E10",
      not cap(photo_mix(30, 100), N), str(cap(photo_mix(30, 100), N)))
check("photo cap: E09 keeps the old 55% cap (31% passes, 56% fails)",
      not cap(photo_mix(31, 100), N - 1)
      and any("over the 55% cap" in x
              for x in cap(photo_mix(56, 100), N - 1)))
dp = photo_mix(30, 100)
dp[40]["template"] = "DocPage"
check("photo cap: DocPage counts as photo-as-content from E10",
      any("over the 30% cap" in x for x in cap(dp, N)))


def director(ep):
    v = vs.Violations()
    shots = seq([("SlopeChart2", 5.0), ("NumberCard2", 5.0),
                 ("MapShot", 5.0), ("EndCard", 5.0)])
    vs.check_direction(v, shots, ep, director={
        "chapters": [{"title": "a", "question": "q", "hero_shot": "x"},
                     {"title": "b", "question": "q", "hero_shot": "y"}],
        "seam": {"shot_id": "E10_002", "hold_s": 1.6}})
    return [x for x in texts(v) if "asset-backed runtime" in x]


check("archival floor: the >=55% asset-backed floor no longer binds E10",
      not director(N), str(director(N)))
check("archival floor: the old >=55% floor still binds E09",
      len(director(N - 1)) == 1, str(director(N - 1)))

# ---------------------------------------------------- document format
POOL = {"rc-p21.jpg": {"file": "rc-p21.jpg", "content_class": "document",
                       "license": "Public domain"},
        "bridge.jpg": {"file": "bridge.jpg",
                       "content_class": "photograph",
                       "license": "Public domain"}}


def docfmt(shots, ep=N):
    v = vs.Violations()
    vs.check_document_format(v, shots, ep, pool_assets=POOL)
    return texts(v)


doc_page = seq([("DocPage", 5.0, {"passage": {"lines": [1, 2]}})])
doc_page[0]["asset"] = {"file": "rc-p21.jpg"}
doc_page[0]["asset_id"] = "rc-p21.jpg"
check("document: a full-frame DocPage fails from E10",
      any("DocPage shows the document scan full-frame" in x
          for x in docfmt(doc_page)), str(docfmt(doc_page)))
check("document: the same DocPage is not re-judged at E09",
      not docfmt(doc_page, ep=N - 1))
flat = seq([("PhotoFull", 5.0)])
flat[0]["asset"] = {"file": "rc-p21.jpg"}
check("document: a document as a PhotoFull full-frame asset fails",
      any("full-frame" in x for x in docfmt(flat)), str(docfmt(flat)))
QUOTE = {"quote": {"text": "the girders were erected without checking",
                   "reveal": [0.3, 0.9], "out": 4.9},
         "source_chip": {"file": "rc-p21.jpg",
                         "citation": "Royal Commission Report 1971, p.21"}}
good_q = seq([("QuoteCard", 5.0, QUOTE)])
check("document: QuoteCard + source_chip {file, citation} passes",
      not docfmt(good_q), str(docfmt(good_q)))
bad_q = copy.deepcopy(good_q)
bad_q[0]["props"]["source_chip"]["citation"] = " "
check("document: a chip without a citation fails",
      any("{file, citation}" in x for x in docfmt(bad_q)))
missing = copy.deepcopy(good_q)
missing[0]["props"]["source_chip"]["file"] = "not-in-pool.jpg"
check("document: a chip whose scan is not in the pool fails",
      any("not in the pool" in x for x in docfmt(missing)))
on_photo = seq([("PhotoFull", 5.0, {"source_chip": QUOTE["source_chip"]})])
on_photo[0]["asset"] = {"file": "bridge.jpg"}
check("document: a chip on a non-QuoteCard template fails",
      any("rides only on a QuoteCard" in x for x in docfmt(on_photo)))
photo_ok = copy.deepcopy(on_photo)
photo_ok[0]["props"] = {}
check("document: a real photograph PhotoFull is untouched",
      not docfmt(photo_ok))

# Layout: the chip is painted small (provenance, not the reading)
# and a malformed chip refuses at layout.
_js = r"""
import { layoutShot } from %s;
const shot = %s;
const env = { width: 1920, height: 1080, fps: 30 };
const r = layoutShot(shot, env);
const chip = r.elements.find((e) => e.kind === 'chip');
const cite = r.elements.find((e) => e.role === 'chip-citation');
let refused = false;
const bad = JSON.parse(JSON.stringify(shot));
bad.props.source_chip = { file: 'rc-p21.jpg' };
try { layoutShot(bad, env); } catch (e) { refused = /source_chip/.test(e.message); }
console.log(JSON.stringify({ chip: chip && chip.bbox, cite: cite && cite.bbox,
  role: r.registration.find((x) => x.kind === 'chip')?.role, refused }));
"""
_shot = {"shot_id": "E10_050", "template": "QuoteCard", "duration_s": 5.0,
         "asset": None, "credit": "Royal Commission (1971)",
         "props": copy.deepcopy(QUOTE)}
with tempfile.TemporaryDirectory() as td:
    js = Path(td) / "chip.mjs"
    js.write_text(_js % (json.dumps((ROOT / "src/layout.mjs").as_uri()),
                         json.dumps(_shot)), encoding="utf-8")
    r = subprocess.run(["node", str(js)], capture_output=True, text=True)
try:
    out = json.loads(r.stdout.strip().splitlines()[-1])
except (ValueError, IndexError):
    out = {}
_c = out.get("chip") or {}
check("layout: QuoteCard paints the source chip small, top-right",
      _c and _c["w"] * _c["h"] <= 0.05 * 1920 * 1080
      and _c["x"] + _c["w"] <= 1920 - 64 + 0.5 and _c["y"] >= 64 - 0.5
      and out.get("cite") and out.get("role") == "occluder",
      r.stderr[-400:] + r.stdout[-300:])
check("layout: a chip without a citation refuses at layout",
      out.get("refused") is True, r.stderr[-300:])

# ------------------------------------------------ hero photo quality
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

with tempfile.TemporaryDirectory() as td:
    d = Path(td)
    ramp = np.tile(np.linspace(0, 255, 1600), (900, 1))
    Image.fromarray(ramp.astype("uint8"), "L").convert("RGB") \
        .save(d / "gradient.png")
    rng = np.random.default_rng(7)
    blob = np.where(rng.random((900, 1600)) < 0.3, 0, 255)
    Image.fromarray(blob.astype("uint8"), "L").save(d / "photocopy.png")
    Image.fromarray(np.tile(np.linspace(0, 255, 1000), (600, 1))
                    .astype("uint8"), "L").save(d / "narrow.png")
    check("hero: a continuous 1600 px gradient passes",
          vs.hero_photo_problems(d / "gradient.png") == [],
          str(vs.hero_photo_problems(d / "gradient.png")))
    _b = vs.hero_photo_problems(d / "photocopy.png")
    check("hero: a binarized photocopy blob fails (levels + midtones)",
          any("populated grey levels" in x for x in _b)
          and any("midtones" in x for x in _b), str(_b))
    _n = vs.hero_photo_problems(d / "narrow.png")
    check("hero: a 1000 px wide image fails the width floor",
          len(_n) == 1 and "1000 px wide" in _n[0], str(_n))
    shots = seq([("PhotoFull", 5.0), ("PhotoCard", 5.0),
                 ("KineticStatement", 5.0), ("EndCard", 5.0)])
    for s, f in zip(shots, ("photocopy.png", "gradient.png",
                            "photocopy.png")):
        s["asset"] = {"file": f}
    v = vs.Violations()
    vs.check_hero_photo_quality(v, shots, N, pool_assets={},
                                assets_dir=str(d))
    check("hero: one finding per bad file (the same scan as a "
          "KineticStatement background is not reported twice)",
          len(v.findings) == 1 and "E10_001" in texts(v)[0]
          and v.findings[0]["check_id"]
          == "validator.asset_binding_audit", str(texts(v)))
    shots[2]["asset"] = {"file": "narrow.png"}
    v = vs.Violations()
    vs.check_hero_photo_quality(v, shots, N, pool_assets={},
                                assets_dir=str(d))
    check("hero: a raster photo background on a non-photo template "
          "is judged too",
          len(v.findings) == 2 and "E10_003" in texts(v)[1]
          and "1000 px wide" in texts(v)[1], str(texts(v)))
    Image.fromarray(np.tile(np.linspace(0, 255, 1300), (500, 1))
                    .astype("uint8"), "L").save(d / "short.png")
    _h = vs.hero_photo_problems(d / "short.png")
    check("hero: a 500 px tall image fails the folded height floor",
          len(_h) == 1 and "500 px tall" in _h[0], str(_h))
    ex = seq([("PhotoSplit", 5.0), ("MapShot", 5.0),
              ("KineticStatement", 5.0), ("PhotoCard", 5.0),
              ("EndCard", 5.0)])
    for s_, f in zip(ex, ("photocopy.png", "photocopy.png",
                          "chart.svg", "photocopy.png")):
        s_["asset"] = {"file": f}
    ex[3]["asset_id"] = "gen"
    v = vs.Violations()
    vs.check_hero_photo_quality(v, ex, N, pool_assets={
        "gen": {"file": "photocopy.png",
                "license": "generated in-house"}}, assets_dir=str(d))
    check("hero: PhotoSplit judged; MapShot, .svg and generated "
          "in-house never judged",
          len(v.findings) == 1 and "E10_001" in texts(v)[0],
          str(texts(v)))
    v = vs.Violations()
    vs.check_hero_photo_quality(v, shots, N, pool_assets={},
                                assets_dir=None)
    check("hero: no --assets-dir is INCOMPLETE per file, never a pass",
          not v.findings and len(v.incomplete) == 3, str(v.incomplete))

    # ---- dedupe: each defect fires exactly once (owner 2026-12-30)
    Image.fromarray(np.where(rng.random((450, 800)) < 0.3, 0, 255)
                    .astype("uint8"), "L").save(d / "scan800.png")
    one = seq([("PhotoCard", 5.0), ("EndCard", 5.0)])
    one[0]["asset"] = {"file": "scan800.png"}
    v = vs.Violations()
    vs.check_visual_allowlist(v, one, N, pool_assets={})
    vs.check_visual_defects(v, one, N, pool_assets={},
                            assets_dir=str(d))
    vs.check_hero_photo_quality(v, one, N, pool_assets={},
                                assets_dir=str(d))
    check("dedupe: one binarized 800 px scan is exactly one finding "
          "(hero floor: width, height, levels, midtones)",
          len(v.findings) == 1 and "800 px wide" in texts(v)[0]
          and "450 px tall" in texts(v)[0]
          and "populated grey levels" in texts(v)[0], str(texts(v)))
    v = vs.Violations()
    vs.check_visual_defects(v, one, N - 1, pool_assets={},
                            assets_dir=str(d))
    check("dedupe: before E10 the E03 1-bit gate still reports the scan",
          len(v.findings) == 1 and "scan800.png" in texts(v)[0],
          str(texts(v)))
    v = vs.Violations()
    vs.check_hero_photo_quality(v, shots, N - 1, pool_assets={},
                                assets_dir=str(d))
    check("hero: E09 is never judged", not v.findings)

# ------------------------------------- dedupe: slow opening / DocPage
slow = seq([OPEN, ("PhotoCard", 40.0)] + [("NumberCard2", 5.0)] * 10
           + [("EndCard", 5.0)])
for s_ in slow[:2]:
    s_["asset"] = {"file": "hero.jpg"}
v = vs.Violations()
vs.check_visual_allowlist(v, slow, N, pool_assets={})
vs.check_visual_pacing(v, slow, N)
check("dedupe: one slow opening (a 40 s hold, 7.5 s/shot over 0:00-"
      "1:30) is exactly one pacing finding",
      len(v.findings) == 1 and "40.00 s with no new visual event"
      in texts(v)[0], str(texts(v)))
dp = seq([OPEN, ("DocPage", 5.0), ("EndCard", 5.0)])
dp[0]["asset"] = {"file": "hero.jpg"}
dp[1]["asset"] = {"file": "rc-p21.jpg"}
v = vs.Violations()
vs.check_visual_allowlist(v, dp, N, pool_assets=POOL)
vs.check_document_format(v, dp, N, pool_assets=POOL)
vs.check_hero_photo_quality(v, dp, N, pool_assets=POOL)
check("dedupe: a DocPage is exactly one finding (document format)",
      len(v.findings) == 1 and "DocPage shows the document scan"
      in texts(v)[0] and "rc-p21" not in str(v.incomplete),
      str(texts(v)) + str(v.incomplete))

# -------------------------------------------------- packaging (K24)
check("packaging: title cap is 55 characters",
      tc.TITLE_MAX_CHARS == 55)
t55 = "West Gate Bridge Fell in 1970 and Nobody Checked Twice"
t55 = t55 + "!" * (55 - len(t55))
check("packaging: a 55-char title passes",
      len(t55) == 55 and tc.story_title_problems(t55) == [])
check("packaging: a 56-char title fails",
      any("55-char" in x for x in tc.story_title_problems(t55 + "!")))
check("packaging: the title must carry its anchor",
      any("anchor" in x for x in tc.anchor_title_problems(
          t55, "Tacoma Narrows")))
check("packaging: anchor + digit passes",
      tc.anchor_title_problems(t55, "West Gate") == [])
check("packaging: no number or contrast fails",
      any("number or contrast" in x for x in tc.anchor_title_problems(
          "The West Gate Bridge Story", "West Gate")))
check("packaging: focal subject under 40% fails, 40% passes",
      tc.focal_bbox_problems("0.3,0.3,0.6,0.6")
      and tc.focal_bbox_problems("0,0,0.5,0.8") == [])

# ------------------------------------- HeroObject (#27) integration
_HCS = {"chart": {"kind": "cross_section", "reveal": [0.5, 9.0],
                  "out": 10.0, "member": {"label": "BOX GIRDER",
                                          "profile": "box"},
                  "stages": [{"phase": "load", "at": 1.0},
                             {"phase": "stress", "at": 4.0},
                             {"phase": "crack", "at": 6.5},
                             {"phase": "failure", "at": 8.0}]}}
hero = seq([OPEN, ("HeroObject", 10.0, _HCS), ("EndCard", 5.0)])
check("hero: cross_section stage beats are visual events (10 s passes)",
      not pacing(hero).findings, str(texts(pacing(hero))))
_hl = copy.deepcopy(_HCS)
_hl["chart"]["stages"] = [{"phase": "load", "at": 1.0},
                          {"phase": "failure", "at": 8.5}]
hero_gap = seq([OPEN, ("HeroObject", 10.0, _hl), ("EndCard", 5.0)])
check("hero: stage beats 7.5 s apart still fail the 6.0 s cap",
      any("7.50 s with no new visual event" in x
          for x in texts(pacing(hero_gap))), str(texts(pacing(hero_gap))))
_HLD = {"chart": {"kind": "ledger", "reveal": [0.5, 9.0], "out": 10.0,
                  "accounts": [{"label": "A"}, {"label": "B"}],
                  "entries": [{"at": 1.0, "from": 0, "to": 1},
                              {"at": 5.0, "from": 1, "to": 0},
                              {"at": 8.0, "from": 0, "to": 1}]}}
ledger = seq([OPEN, ("HeroObject", 10.0, _HLD), ("EndCard", 5.0)])
check("hero: ledger entries are visual events (10 s passes)",
      not pacing(ledger).findings, str(texts(pacing(ledger))))
hero_open = seq([("HeroObject", 6.0, _HCS), ("NumberCard2", 5.0),
                 ("EndCard", 5.0)])
check("hero: a HeroObject opens a film (animated, not refused)",
      not pacing(hero_open).findings, str(texts(pacing(hero_open))))
sys.path.insert(0, str(REPO / "TOOLCHAIN/SYSTEM/scripts/python"))
import episode_state as _es  # noqa: E402
check("hero: HeroObject is typed non-photo / animated in every list",
      "HeroObject" in vs.ANIMATED_TEMPLATES
      and "HeroObject" in vs.OPENING_ANIMATED_TEMPLATES
      and "HeroObject" in vs.VISUAL_NONPHOTO_TEMPLATES
      and "HeroObject" not in vs.VISUAL_PHOTO_TEMPLATES
      and "HeroObject" not in vs.PHOTO_CONTENT_TEMPLATES
      and "HeroObject" in vs.MOTION_TEMPLATES
      and "HeroObject" in _es.MOTION_TEMPLATES)
_va = vs.Violations()
vs.check_visual_allowlist(_va, hero, N)
check("hero: the visual allowlist admits HeroObject from E10",
      not any("HeroObject" in x for x in texts(_va)), str(texts(_va)))

# ------------------------- source chip vs #25 photo clarity (overlap)
_chip = copy.deepcopy(good_q)
_chip[0]["asset_id"] = "rc-p21.jpg"
check("chip: a QuoteCard scan bound only as its source chip is not "
      "judged as a photo",
      vs.visual_photo_role(_chip[0], POOL) is None)
_full = copy.deepcopy(_chip)
_full[0]["asset"] = {"file": "rc-p21.jpg"}
check("chip: the same scan as the QuoteCard's full-frame asset is "
      "still judged",
      vs.visual_photo_role(_full[0], POOL) == "photo")
_nochip = copy.deepcopy(_chip)
_nochip[0]["props"].pop("source_chip")
check("chip: a QuoteCard raster with no chip is still judged",
      vs.visual_photo_role(_nochip[0], POOL) == "photo")

# ------------------------------------------------------------- wiring
_src = inspect.getsource(vs._main_inner)
check("wiring: _main_inner runs the pacing, document and hero gates",
      "check_visual_pacing(v, shots, _ep_num)" in _src
      and "check_document_format(v, shots, _ep_num," in _src
      and "check_hero_photo_quality(v, shots, _ep_num," in _src)
_ci = (REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8")
check("wiring: CI runs this suite",
      "visual_spec_negative_tests" in _ci)

print(f"\nvisual_spec_negative_tests: {RAN[0] - len(FAILS)}/{RAN[0]} "
      f"passed")
if FAILS:
    print("FAILED: " + ", ".join(FAILS))
    sys.exit(1)
print("ALL PASS")
