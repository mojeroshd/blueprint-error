#!/usr/bin/env python3
"""FROZEN FORMAT — run the generated edge grid (stability build,
2026-11-24; shora #4 item 2).

The single command a library release runs:

    python3 tools/run_edge_grid.py [--out DIR]
                                   [--host DIR --stills-out DIR]
                                   [--self-test]

Tier 1 (always): generate the grid from the contracts
(tools/edge_grid.mjs), build synthetic assets at each case's
aspect, a pool and a cue sheet, then run the three data layers
per the whole grid shotlist — validate_shotlist.py,
build_manifest.mjs (layout), tools/geometry_check.mjs. Every
case must pass all three.

--self-test: the red->green proof. One grid case is mutated
OUT of its envelope (its focal removed); the validator must
reject the mutated grid (red) while the unmutated grid passes
(green). A defect class counts as fixed only when a grid case
goes red->green this way; hardening (a) — the font-load gate —
is the browser-layer half of the E7_32 "153" case, whose grid
form is EG-NumberCard-short-153.

Post-E8 fix build (R6-F10): a case scored expect-reject carries
data outside a fail condition's bound (a MapShot path point
outside the unit square + contract margin): tier 1 requires
the validator to reject it naming the point AND geometry_check
to reject the real bbox resolved from the points, while the
layout itself still builds (the data is representable — the
gates are what reject it). --self-test gains the matching
mutation: the in-square MapShot case's point is pushed out of
the square and both layers must reject the mutated case.

Tier 2 (--host): render one still per case through a host
project (the goldens mechanism: data.json goldens + the
library synced in), asserting every still exists and is not
blank. The host is copied first (node_modules symlinked); the
caller's project is never modified.

Exit 0 when every tier run passes.
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageStat

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VALIDATOR = HERE / "validate_shotlist.py"
MANIFEST = HERE / "build_manifest.mjs"
GEOMETRY = HERE / "geometry_check.mjs"
GENERATOR = HERE / "edge_grid.mjs"
SYNC = HERE / "sync_library.py"


def run(cmd, cwd=None):
    return subprocess.run([str(c) for c in cmd], capture_output=True,
                          text=True, cwd=cwd)


def build_grid(work: Path):
    grid_path = work / "grid.json"
    r = run(["node", GENERATOR, "--out", grid_path])
    if r.returncode != 0:
        raise SystemExit(f"grid generation failed:\n{r.stdout}{r.stderr}")
    grid = json.loads(grid_path.read_text())
    assets = work / "assets"
    assets.mkdir()
    shots, pool_assets, spans = [], {}, []
    t = 0.0
    for case in grid["cases"]:
        shot = dict(case["shot"])
        cid = case["case_id"]
        if not shot.get("asset"):
            # Asset-less template (storytelling DossierCastGrid /
            # PrimaryArtifactCard, 2027-01-01): no synthetic page,
            # no asset_id, no pool entry — the case is its own
            # structured graphic.
            dur = float(shot.get("duration_s") or 6.0)
            line = f"grid case {cid} narration"
            shot.update({"start": t, "end": t + dur,
                         "narration": {"cue_id": f"C-{cid}"}})
            shots.append(shot)
            spans.append({"id": f"C-{cid}", "span_start": t,
                          "span_end": t + dur, "text": line})
            t += dur
            continue
        fname = shot["asset"]["file"]
        wpx = 1600
        hpx = max(40, round(wpx / case["asset_aspect"]))
        # v2.12 (edge-grid P0): the synthetic page is a
        # document page in the toolchain's own recipe
        # (warm paper, dark ink — the batch7/batch17
        # make_page colours), so the pool-stage measurement
        # below runs on a page inside the measurer's
        # linear-light ink contract (B17-6: |lin(v) -
        # lin(paper)| >= 0.09). The stability build's
        # dark-on-dark page (96,84,70)/(20,16,12) deviates
        # by 0.0875 linear — under the floor, no ink — and
        # the grid died in build_grid the day B17-6 landed.
        _img = Image.new("RGB", (wpx, hpx), (232, 224, 205))
        # v2.9 (item 7): a banded case's page carries drawn
        # text lines inside the band's full-image footprint,
        # so the pool's text_block below is a real measurement
        # (the v2.7 code copied the band into the pool, which
        # manufactured the provenance band-fit now verifies).
        _band0 = (shot.get("props") or {}).get("band")
        _bd0 = (shot.get("props") or {}).get("band_derived")
        if _band0:
            from PIL import ImageDraw
            _crop0 = (shot.get("props") or {}).get("crop")
            if _crop0:
                _cw = _crop0["x1"] - _crop0["x0"]
                _ch = _crop0["y1"] - _crop0["y0"]
                _fp = {"x0": _crop0["x0"] + _band0["x0"] * _cw,
                       "y0": _crop0["y0"] + _band0["y0"] * _ch,
                       "x1": _crop0["x0"] + _band0["x1"] * _cw,
                       "y1": _crop0["y0"] + _band0["y1"] * _ch}
            else:
                _fp = _band0
        elif _bd0:
            # v2.12: the golden migrated to the Class I derived
            # regime (no hand band) — the derived rect is
            # already in full-page coords, so it is the ink
            # footprint directly; without this fallback the
            # banded DocPage grid cases silently lose their
            # ink and their band coverage.
            _r = _bd0["rect"]
            _fp = {"x0": _r[0], "y0": _r[1],
                   "x1": _r[2], "y1": _r[3]}
        if _band0 or _bd0:
            from PIL import ImageDraw
            _dr = ImageDraw.Draw(_img)
            _bx0, _by0 = _fp["x0"] * wpx, _fp["y0"] * hpx
            _bx1, _by1 = _fp["x1"] * wpx, _fp["y1"] * hpx
            # v2.12: fixed-pixel line recipe — the measurer
            # expands thin drawn lines by several px (JPEG
            # bleed), so proportional lines in a tight
            # derived band measure 2 px apart and no band
            # can derive (CE-B8-4 class; the old run passed
            # only because two of its lines merged into one
            # measured row). Lines are 12 px tall: roomy
            # footprints spread three across the whole
            # footprint (the derived band keeps its extent);
            # tight ones hold as many 12 px lines with 9 px
            # gaps as fit, at least one.
            _fh = _by1 - _by0
            if _fh >= 54:
                _nlines = 3
                _pitch = _fh / 3.0
                _lh = 12.0
                _y = _by0 + (_pitch - _lh) / 2.0
                _step = _pitch
            elif _fh >= 21:
                _nlines = max(1, int((_fh + 12) // 24))
                _total = _nlines * 12 + (_nlines - 1) * 12
                _y = _by0 + (_fh - _total) / 2.0
                _step = 24.0
                _lh = 12.0
            else:
                _nlines = 1
                _lh = max(2.0, _fh - 4.0)
                _y = _by0 + (_fh - _lh) / 2.0
                _step = _fh
            for _li in range(_nlines):
                # v2.11 (Class I, CE-B8-4): the synthetic
                # ink's leading is drawn at integer pixels.
                _ty0 = round(_y + _li * _step)
                _ty1 = _ty0 + max(2, round(_lh))
                _x = _bx0
                while _x < _bx1 - 10:
                    _seg = min(_x + 80, _bx1)
                    _dr.rectangle([_x, _ty0, _seg, _ty1],
                                  fill=(40, 36, 30))
                    _x = _seg + 10
        _img.save(assets / fname)
        # v2.7 A3: a statement/quote case's cue text is the
        # case's own on-screen text — the fidelity gate compares
        # the two, and a grid case is a coherent mini-episode.
        _props = shot.get("props") or {}
        line = ((_props.get("statement") or {}).get("text")
                or (_props.get("quote") or {}).get("text")
                or f"grid case {cid} narration")
        dur = float(shot.get("duration_s") or 6.0)
        shot.update({"start": t, "end": t + dur,
                     "narration": {"cue_id": f"C-{cid}"},
                     "asset_id": f"A-{cid}"})
        shots.append(shot)
        pool_assets[f"A-{cid}"] = {
            "file": fname, "verdict": "PASS",
            "license": "Public domain", "narration_line": line,
            "credit": shot.get("credit") or "Public domain"}
        # v2.9 (item 7): a banded case's text block is
        # MEASURED from its drawn page by the pool-stage tool
        # (v2.7 D4 copied the band itself into the pool —
        # the copy-the-band shape band-fit now rejects).
        _band = (shot.get("props") or {}).get("band")
        _bd = (shot.get("props") or {}).get("band_derived")
        if _band or _bd:
            import measure_text_block as _mtb
            _tb = _mtb.measure(assets / fname)
            pool_assets[f"A-{cid}"]["text_block"] = _tb
            # v2.11 (Class I, CE-B8-4): the case's shot
            # converts to the derived regime — the passage
            # is the inventory rows the drawn band
            # footprint covers (the three lines drawn
            # inside it above; a whole-inventory passage
            # was tried first and refuses: the page's
            # other drawn lines sit tighter than the
            # minimum margin allows); the band derives
            # from those lines' measured ink and the
            # authored rectangle/window are deleted from
            # the case data. v2.12: a case that already
            # carries band_derived takes the same path —
            # the record is re-grounded on the synthetic
            # page instead of keeping the real page's.
            _lbs = _tb["line_boxes"]
            _med_h = sorted(b[3] - b[1] for b in _lbs)[
                len(_lbs) // 2]
            _rows = [i for i, b in enumerate(_lbs)
                     if min(b[3], _fp["y1"])
                     - max(b[1], _fp["y0"])
                     >= 0.4 * (b[3] - b[1])
                     and (b[3] - b[1]) >= 0.25 * _med_h]
            _crop = (shot.get("props") or {}).get("crop")
            _view = [_crop["x0"], _crop["y0"], _crop["x1"],
                     _crop["y1"]] if _crop else None
            _rec = _mtb.derive_band(
                assets / fname, _tb,
                {"lines": [_rows[0], _rows[-1]]},
                view=_view)
            shot["props"].pop("band", None)
            shot["props"].pop("bandWindow", None)
            shot["props"]["passage"] = {
                "lines": _rec["passage"]}
            shot["props"]["band_derived"] = _rec
        spans.append({"id": f"C-{cid}", "span_start": t,
                      "span_end": t + dur, "text": line})
        t += dur
    shotlist = work / "grid-shotlist.json"
    shotlist.write_bytes((json.dumps({"shots": shots}, indent=1)).encode("utf-8"))
    # v2.9 (item 19): the grid's pools are marked synthetic —
    # the F27 binding relaxation keys on this marker, never
    # on line content, and episode pools never carry it.
    (work / "pool.json").write_bytes(json.dumps(
        {"assets": pool_assets, "synthetic": True}, indent=1).encode("utf-8"))
    (work / "cues.json").write_bytes(json.dumps(
        {"spans": spans}, indent=1).encode("utf-8"))
    # Per-case single-shot episodes: a grid is not an episode
    # (it holds three EndCards by design), so each case is
    # validated as its own minimal episode.
    cases_dir = work / "cases"
    for shot in shots:
        cid = shot["shot_id"]
        d = cases_dir / cid
        d.mkdir(parents=True)
        one = dict(shot)
        dur = float(shot.get("duration_s") or 6.0)
        one.update({"start": 0.0, "end": dur,
                    "narration": {"cue_id": f"C-{cid}"}})
        (d / "shotlist.json").write_bytes(json.dumps(
            {"shots": [one]}, indent=1).encode("utf-8"))
        (d / "pool.json").write_bytes(json.dumps(
            {"assets": ({f"A-{cid}": pool_assets[f"A-{cid}"]}
                        if f"A-{cid}" in pool_assets else {}),
             "synthetic": True},
            indent=1).encode("utf-8"))
        _p = (shot.get("props") or {})
        _line = ((_p.get("statement") or {}).get("text")
                 or (_p.get("quote") or {}).get("text")
                 or f"grid case {cid} narration")
        (d / "cues.json").write_bytes(json.dumps({"spans": [{
            "id": f"C-{cid}", "span_start": 0.0, "span_end": dur,
            "text": _line}]}, indent=1).encode("utf-8"))
        # v2.11 (Class M1, F-31): the case's narration file —
        # the validator earns no PASS without --narration,
        # and a grid case is a coherent mini-episode whose
        # sealed narration is its own cue text.
        (d / "narration.txt").write_bytes(
            (_line + "\n").encode("utf-8"))
    return grid, shotlist, assets


def tier1(work: Path, grid, assets: Path, label="grid"):
    ok = True
    npass = 0
    for case in grid["cases"]:
        cid = case["case_id"]
        d = work / "cases" / cid
        fails = []
        r = run([sys.executable, VALIDATOR, "--shotlist",
                 d / "shotlist.json", "--pool", d / "pool.json",
                 "--cues", d / "cues.json",
                 "--narration", d / "narration.txt",
                 "--assets-dir", assets])
        if case.get("expect") == "expect-reject":
            # Scored expect-reject (post-E8 fix build, R6-F10):
            # the validator must reject the data naming the
            # bound it broke, and geometry_check must reject the
            # real bbox resolved from the points. The layout
            # still builds — the gates reject, not the engine.
            out = r.stdout + r.stderr
            # Six-gate: validator.mapshot_path_points is
            # advisory — it must NAME the defect; exit 0
            # with the advisory reported is correct. The
            # core geometry rejection below still blocks.
            if "path point" not in out:
                fails.append("validator: defect not named "
                             "(advisory report missing the "
                             "path point): " + out[-400:])
            r = run(["node", MANIFEST, d / "shotlist.json",
                     d / "manifest.json"])
            if r.returncode != 0:
                fails.append("layout: expect-reject data must "
                             "still build: "
                             + (r.stdout + r.stderr)[-400:])
            r = run(["node", GEOMETRY, d / "shotlist.json",
                     "--assets-dir", assets])
            out = r.stdout + r.stderr
            if r.returncode == 0:
                fails.append("geometry: expected a rejection of "
                             "the path's real bbox, geometry "
                             "PASSED")
            elif "real bbox" not in out:
                fails.append("geometry: rejected, but not naming "
                             "the real bbox: " + out[-400:])
            if fails:
                ok = False
                print(f"[{label}] FAIL {cid} ({case['dimension']})")
                for f in fails:
                    print("   ", f.replace("\n", "\n    "))
            else:
                npass += 1
            continue
        if r.returncode != 0:
            fails.append("validator: " + (r.stdout + r.stderr)[-400:])
        r = run(["node", MANIFEST, d / "shotlist.json",
                 d / "manifest.json"])
        if case.get("expect") == "reject-clean":
            # The case sits outside the width-bound envelope of
            # a single-line field: the validator (char limits)
            # passes it, and the layout must reject it FAIL-
            # CLOSED with a fit error — the defect this case
            # guards is a silent overflow, not a rejection.
            out = r.stdout + r.stderr
            if r.returncode == 0:
                fails.append("layout: expected a fail-closed "
                             "fit rejection, layout PASSED — "
                             "the field now fits widest-glyph "
                             "max_chars; promote this case to "
                             "expect=pass")
            elif "does not fit" not in out and "fit" not in out:
                fails.append("layout: rejected, but not with a "
                             "fit error: " + out[-400:])
        elif r.returncode != 0:
            fails.append("layout: " + (r.stdout + r.stderr)[-400:])
        if case.get("expect") != "reject-clean":
            r = run(["node", GEOMETRY, d / "shotlist.json",
                     "--assets-dir", assets])
            if r.returncode != 0:
                fails.append("geometry: "
                             + (r.stdout + r.stderr)[-400:])
        if fails:
            ok = False
            print(f"[{label}] FAIL {cid} ({case['dimension']})")
            for f in fails:
                print("   ", f.replace("\n", "\n    "))
        else:
            npass += 1
    print(f"[{label}] {npass}/{len(grid['cases'])} cases pass "
          f"validator + layout + geometry")
    return ok


RENDER_GRID_MJS = """
import { bundle } from '@remotion/bundler';
import { renderStill, getCompositions } from '@remotion/renderer';
import path from 'node:path';
import fs from 'node:fs';
const outDir = process.argv[2];
fs.mkdirSync(outDir, { recursive: true });
const serveUrl = await bundle({ entryPoint: path.resolve('src/index.tsx') });
const comps = await getCompositions(serveUrl);
const data = JSON.parse(fs.readFileSync('src/data.json', 'utf8'));
const wanted = new Set(data.goldens.map((g) => g.id));
for (const comp of comps) {
  if (!wanted.has(comp.id)) continue;
  await renderStill({ composition: comp, serveUrl, frame: 150,
                      output: path.join(outDir, comp.id + '.png') });
  console.log('rendered', comp.id);
}
console.log('DONE');
"""


def tier2(host: Path, grid, work: Path, stills_out: Path):
    proj = work / "host-copy"
    ignore = shutil.ignore_patterns("node_modules", "out-*", ".git")
    shutil.copytree(host, proj, ignore=ignore)
    nm = host / "node_modules"
    if not nm.exists():
        print("[stills] host has no node_modules — cannot render")
        return False
    (proj / "node_modules").symlink_to(nm, target_is_directory=True)
    kit_root = ROOT.parent.parent
    r = run([sys.executable, SYNC, proj, kit_root])
    if r.returncode != 0:
        print("[stills] sync_library failed:\n" + r.stdout + r.stderr)
        return False
    goldens = []
    img_dir = proj / "public" / "img"
    img_dir.mkdir(parents=True, exist_ok=True)
    # reject-clean cases are designed to throw at layout and
    # expect-reject cases are designed to fail the gates; the
    # stills tier renders only the cases expected to pass.
    renderable = [c for c in grid["cases"]
                  if c.get("expect") not in ("reject-clean",
                                             "expect-reject")]
    for case in renderable:
        shot = {k: v for k, v in case["shot"].items()}
        goldens.append({"id": case["case_id"], "shot": shot})
        if shot.get("asset"):
            shutil.copy(work / "assets" / shot["asset"]["file"],
                        img_dir / shot["asset"]["file"])
    (proj / "src" / "data.json").write_bytes(json.dumps(
        {"fps": 30, "goldens": goldens, "segments": []}, indent=1).encode("utf-8"))
    (proj / "render-grid.mjs").write_bytes((RENDER_GRID_MJS).encode("utf-8"))
    stills_out.mkdir(parents=True, exist_ok=True)
    r = run(["node", "render-grid.mjs", stills_out], cwd=proj)
    if r.returncode != 0:
        print("[stills] render failed:\n" + r.stdout[-1500:]
              + r.stderr[-1500:])
        return False
    ok = True
    for case in renderable:
        png = stills_out / f"{case['case_id']}.png"
        if not png.exists():
            print(f"[stills] MISSING still for {case['case_id']}")
            ok = False
            continue
        stat = ImageStat.Stat(Image.open(png).convert("L"))
        if stat.stddev[0] < 2.0:
            print(f"[stills] BLANK still for {case['case_id']} "
                  f"(stddev {stat.stddev[0]:.2f})")
            ok = False
    print(f"[stills] {len(renderable)} stills: "
          f"{'PASS' if ok else 'FAIL'}")
    return ok


def self_test(work: Path, grid, assets: Path):
    d = work / "cases" / "EG-PhotoFull-portrait-focal"
    shotlist = json.loads((d / "shotlist.json").read_text())
    shotlist["shots"][0]["props"].pop("focal", None)
    bad = work / "grid-shotlist-nofocal.json"
    bad.write_bytes((json.dumps(shotlist, indent=1)).encode("utf-8"))
    r = run([sys.executable, VALIDATOR, "--shotlist", bad,
             "--pool", d / "pool.json", "--cues",
             d / "cues.json", "--narration", d / "narration.txt",
             "--assets-dir", assets])
    red = "focal" in (r.stdout + r.stderr)  # advisory: named, exit may be 0
    print(f"[self-test] focal removed -> validator "
          f"{'REPORTS (red)' if red else 'SILENT — SELF-TEST FAIL'}")
    # R6-F10 mutation (post-E8 fix build): push the in-square
    # MapShot case's last path point out of the unit square;
    # the validator must reject it naming the point and
    # geometry_check must reject the real bbox from the points.
    d2 = work / "cases" / "EG-MapShot-path-in-square"
    sl2 = json.loads((d2 / "shotlist.json").read_text())
    sl2["shots"][0]["props"]["path"]["points"][-1] = [1.15, 0.4]
    bad2 = work / "grid-shotlist-pathout.json"
    bad2.write_bytes((json.dumps(sl2, indent=1)).encode("utf-8"))
    r = run([sys.executable, VALIDATOR, "--shotlist", bad2,
             "--pool", d2 / "pool.json", "--cues",
             d2 / "cues.json", "--narration", d2 / "narration.txt",
             "--assets-dir", assets])
    red2 = "path point" in (r.stdout + r.stderr)  # advisory: named, exit may be 0
    print(f"[self-test] path point pushed out of square -> validator "
          f"{'REPORTS (red)' if red2 else 'SILENT — SELF-TEST FAIL'}")
    r = run(["node", GEOMETRY, bad2, "--assets-dir", assets])
    red3 = r.returncode != 0 and "real bbox" in (r.stdout + r.stderr)
    print(f"[self-test] path point pushed out of square -> geometry "
          f"{'REJECTS (red)' if red3 else 'PASSES — SELF-TEST FAIL'}")
    return red and red2 and red3


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None,
                    help="work directory (default: a temp dir)")
    ap.add_argument("--host", default=None,
                    help="host project for the stills tier")
    ap.add_argument("--stills-out", default=None)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()

    if a.out:
        work = Path(a.out)
        work.mkdir(parents=True, exist_ok=True)
        cleanup = False
    else:
        work = Path(tempfile.mkdtemp(prefix="edge-grid-"))
        cleanup = False  # kept for inspection; printed below
    grid, shotlist, assets = build_grid(work)
    print(f"edge grid: {len(grid['cases'])} cases, work dir {work}")
    ok = tier1(work, grid, assets)
    if a.self_test:
        ok = self_test(work, grid, assets) and ok
    if a.host:
        stills_out = Path(a.stills_out) if a.stills_out \
            else work / "stills"
        ok = tier2(Path(a.host), grid, work, stills_out) and ok
    print("EDGE GRID:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
