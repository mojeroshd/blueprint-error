#!/usr/bin/env python3
"""FROZEN FORMAT — storytelling shot templates DossierCastGrid and
PrimaryArtifactCard (owner order 2027-01-01).

  registry   both names are registered everywhere a template is
             enumerated: contracts.json/.mjs, limits.json/.mjs,
             templates.tsx TEMPLATES, layout.mjs dispatch, the
             SCENE-AS-EVENT selection table, the golden props, the edge
             grid, the storytelling index; typed non-photo in the visual
             allowlist; counted as animated for template diversity (the
             artifact card, a document card, is not an opening template).
  theme      both components import the WARM UNIFIED tokens from
             ../../theme (through story-palette.ts) and carry no
             hard-coded hex / rgba / font family; the theme, the grade
             and the typography constants are untouched; no new npm
             dependency.
  validator  check_story_template mirrors layout: strict grammar, caps,
             frame cues inside the shot, spotlight order/index, the
             never-guessed highlight (exact substring, case-insensitive
             fallback, occurrence), no shot asset / free-text credit,
             bare pool file names for portraits.
  parity     the Python find_phrase_range == the JS findPhraseRange on the
             same cases; every golden laid out through the real layout
             (painted-text floors, registration) and the layout refusals.

Pixel and markup renders (multi-line highlight, spotlight frames, the
broken-portrait monogram, determinism) are in
tools/storytelling_templates_smoke.mjs (CI job storytelling-smoke).

Usage: python3 tools/storytelling_templates_tests.py
"""
import copy
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
FF = HERE.parent
REPO = FF.parents[1]
SRC = FF / "src"
ST = SRC / "templates" / "storytelling"
sys.path.insert(0, str(HERE))

import validate_shotlist as vs  # noqa: E402

GOLDEN = json.loads((FF / "goldens" / "golden-props.json").read_text())
CAST = next(s for s in GOLDEN["shots"] if s["template"] == "DossierCastGrid")
ART = next(s for s in GOLDEN["shots"] if s["template"] == "PrimaryArtifactCard")
NAMES = ("DossierCastGrid", "PrimaryArtifactCard")
LIM = json.loads((SRC / "limits.json").read_text())["templates"]


def story(shot, assets_dir=None):
    v = vs.Violations()
    vs.check_story_template(v, shot["shot_id"], shot, shot["template"],
                            shot.get("props") or {}, shot["duration_s"],
                            LIM[shot["template"]], assets_dir=assets_dir)
    return [f["text"] for f in v.findings]


def node(script, *args):
    r = subprocess.run(["node", "--input-type=module", "-e", script, *args],
                       capture_output=True, text=True)
    if r.returncode:
        raise AssertionError(r.stderr[-800:])
    return json.loads(r.stdout)


class Registry(unittest.TestCase):
    def test_every_enumeration_names_both(self):
        contracts = json.loads((SRC / "contracts.json").read_text())["templates"]
        tsx = (SRC / "templates.tsx").read_text()
        m = re.search(r"export const TEMPLATES[^=]*=\s*\{(.*?)\};", tsx, re.S)
        layout = (SRC / "layout.mjs").read_text()
        doc = (REPO / "docs" / "SCENE-AS-EVENT.md").read_text()
        grid = (HERE / "edge_grid.mjs").read_text()
        index = (ST / "index.ts").read_text()
        for n in NAMES:
            self.assertIn(n, contracts)
            self.assertIn(n, LIM)
            self.assertIn(n, m.group(1))
            self.assertIn(f"case '{n}':", layout)
            self.assertTrue(re.search(rf"^\| {n} \| kept-unused \|", doc, re.M), n)
            self.assertIn(f"add('{n}',", grid)
            self.assertTrue((ST / f"{n}.tsx").is_file())
            self.assertIn(f"export * from './{n}';", index)
        mjs = (SRC / "contracts.mjs").read_text()
        self.assertEqual(json.loads(mjs.split("export const CONTRACTS = ", 1)[1].rstrip().rstrip(";")),
                         json.loads((SRC / "contracts.json").read_text()))
        lmjs = (SRC / "limits.mjs").read_text()
        self.assertEqual(json.loads(lmjs.split("export const LIMITS = ", 1)[1].rstrip().rstrip(";")),
                         json.loads((SRC / "limits.json").read_text()))

    def test_validator_classification(self):
        for n in NAMES:
            self.assertIn(n, vs.STORY_TEMPLATES)
            self.assertIn(n, vs.VISUAL_NONPHOTO_TEMPLATES)
            self.assertNotIn(n, vs.VISUAL_PHOTO_TEMPLATES)
            self.assertNotIn(n, vs.PHOTO_CONTENT_TEMPLATES)
            self.assertNotIn(n, vs.CHART_TEMPLATES)
            self.assertNotIn(n, vs.QUANT_CHART_TEMPLATES)
            self.assertIn(n, vs.ANIMATED_TEMPLATES)
        self.assertIn("DossierCastGrid", vs.OPENING_ANIMATED_TEMPLATES)
        self.assertNotIn("PrimaryArtifactCard", vs.OPENING_ANIMATED_TEMPLATES)

    def test_visual_allowlist_admits_both_without_a_photo(self):
        shots = [{"shot_id": f"S{i}", "template": n, "start": 5.0 * i,
                  "end": 5.0 * i + 5.0, "props": {}}
                 for i, n in enumerate(NAMES)]
        v = vs.Violations()
        vs.check_visual_allowlist(v, shots, vs.VISUAL_ALLOWLIST_FROM_EPISODE,
                                  pool_assets={})
        self.assertEqual(v.findings, [])

    def test_gates_unchanged(self):
        # Non-retroactive: the era constants and thresholds the owner
        # pinned are untouched by this landing.
        self.assertEqual(vs.VISUAL_ALLOWLIST_FROM_EPISODE, 10)
        self.assertEqual(vs.MIN_DISTINCT_ANIMATED, 4)
        self.assertEqual(vs.MOTION_TEMPLATE_MAX_USES, 3)
        self.assertNotIn("DossierCastGrid", vs.MOTION_TEMPLATES)
        self.assertNotIn("PrimaryArtifactCard", vs.MOTION_TEMPLATES)


class Theme(unittest.TestCase):
    def test_components_use_theme_tokens_only(self):
        for n in NAMES:
            src = (ST / f"{n}.tsx").read_text()
            body = src.split("*/", 1)[1]
            self.assertIn("from './story-palette'", body)
            self.assertIn("from '../../theme'", body)
            self.assertEqual(re.findall(r"#[0-9a-fA-F]{3,8}\b", body), [], n)
            self.assertEqual(re.findall(r"rgba?\(", body), [], n)
            for fam in ("Inter", "Source Serif", "Helvetica", "Arial",
                        "Georgia", "Menlo", "Plex", "sans-serif"):
                self.assertNotIn(fam, body, f"{n}: {fam}")
            for k in ("GRADE_FILTER", "DOSSIER_THEME" if n == "DossierCastGrid" else "ARTIFACT_THEME"):
                self.assertIn(k, body)

    def test_palette_is_tokens_plus_alpha(self):
        pal = (ST / "story-palette.ts").read_text()
        self.assertIn("from '../../theme'", pal)
        self.assertEqual(re.findall(r"'#[0-9a-fA-F]{3,8}'", pal), [])
        theme = (SRC / "theme.ts").read_text()
        crimson = re.search(r"export const STORY_CRIMSON = (\w+);", pal).group(1)
        self.assertRegex(theme, rf"export const {crimson} = '#[0-9a-fA-F]{{6}}';")
        for line in ("export const GOLD = '#c9aa73';",
                     "export const GRADE_FILTER = 'contrast(1.02) brightness(0.97)';"):
            self.assertIn(line, theme)
        self.assertNotIn("&H0042C5F5", pal + "".join((ST / f"{n}.tsx").read_text() for n in NAMES))

    def test_no_new_dependency(self):
        pkg = json.loads((FF / "bootstrap" / "package.json").read_text())
        deps = pkg["dependencies"]
        self.assertEqual((deps["remotion"], deps["react"], deps["zod"]),
                         ("4.0.534", "19.2.4", "4.5.4"))
        allowed = {"react", "remotion", "zod"}
        for n in NAMES:
            src = (ST / f"{n}.tsx").read_text()
            pkgs = {m for m in re.findall(r"from '([^'.][^']*)'", src)}
            self.assertLessEqual(pkgs, allowed, n)

    def test_broken_image_fallback_is_wired(self):
        src = (ST / "DossierCastGrid.tsx").read_text()
        self.assertIn("maxRetries={0}", src)
        self.assertIn("onError={() => setFailed(true)}", src)
        self.assertNotIn("Math.random", src)
        self.assertNotIn("Date", re.sub(r"//.*|/\*[\s\S]*?\*/", "", src))
        geo = (ST / "story-geometry.mjs").read_text()
        self.assertNotIn("Math.random", geo)
        self.assertNotIn("Date.now", geo)


class Validator(unittest.TestCase):
    def test_goldens_pass(self):
        self.assertEqual(story(copy.deepcopy(CAST)), [])
        self.assertEqual(story(copy.deepcopy(ART)), [])

    def test_strict_grammar_and_caps(self):
        s = copy.deepcopy(CAST)
        s["props"]["colour"] = "red"
        s["props"]["members"][0]["age"] = 31
        s["props"]["members"][1]["status"]["tone"] = "blue"
        s["props"]["members"] = s["props"]["members"] + [copy.deepcopy(s["props"]["members"][0])] * 2
        out = story(s)
        self.assertTrue(any("undeclared prop 'colour'" in x for x in out))
        self.assertTrue(any("undeclared key 'age'" in x for x in out))
        self.assertTrue(any("status tone" in x for x in out))
        self.assertTrue(any("needs 2..5 members" in x for x in out))

    def test_spotlight_cues(self):
        s = copy.deepcopy(CAST)
        s["props"]["spotlight"] = [{"fromFrame": 0, "index": None},
                                   {"fromFrame": 0, "index": 1},
                                   {"fromFrame": 90, "index": 7},
                                   {"fromFrame": 400, "index": 0}]
        out = story(s)
        self.assertTrue(any("strictly increasing" in x for x in out))
        self.assertTrue(any("index 7 is not a member index" in x for x in out))
        self.assertTrue(any("spotlight[3].fromFrame=400" in x for x in out))

    def test_asset_credit_source(self):
        s = copy.deepcopy(ART)
        s["asset"] = {"file": "x.jpg"}
        s["credit"] = "Someone"
        s["props"]["source"] = "via fact-check"
        out = story(s)
        self.assertTrue(any("takes no shot asset" in x for x in out))
        self.assertTrue(any("no free-text credit" in x for x in out))
        self.assertTrue(any("names no source" in x for x in out))

    def test_portrait_file_names(self):
        s = copy.deepcopy(CAST)
        s["props"]["members"][0]["photoSrc"] = "https://example.com/p.jpg"
        s["props"]["members"][1]["photoSrc"] = "present.jpg"
        s["props"]["members"][2]["photoSrc"] = "absent.jpg"
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "present.jpg").write_bytes(b"x")
            out = story(s, assets_dir=td)
        self.assertTrue(any("bare pool file name" in x for x in out))
        self.assertTrue(any("absent.jpg" in x and "missing" in x for x in out))
        self.assertFalse(any("present.jpg" in x for x in out))

    def test_highlight_never_guessed(self):
        s = copy.deepcopy(ART)
        s["props"]["highlightPhrase"] = "Assets are solvent."
        self.assertTrue(any("never guessed" in x for x in story(s)))
        s["props"]["highlightPhrase"] = "assets ARE fine."
        self.assertEqual(story(s), [])
        s["props"]["highlightPhrase"] = "fine."
        s["props"]["highlightOccurrence"] = 1
        self.assertEqual(story(s), [])
        s["props"]["highlightOccurrence"] = 2
        self.assertTrue(any("occurrence 2" in x for x in story(s)))
        s = copy.deepcopy(ART)
        s["props"]["highlightStartFrame"] = 170
        self.assertTrue(any("after the shot" in x for x in story(s)))

    def test_short_shot_refuses(self):
        s = copy.deepcopy(ART)
        s["duration_s"] = 3.0
        self.assertTrue(any("must be readable" in x for x in story(s)))


PARITY_JS = r"""
const m = await import(process.argv[1]);
const cases = JSON.parse(process.argv[2]);
process.stdout.write(JSON.stringify(cases.map(([t, p, o]) => m.findPhraseRange(m.normalizeArtifactText(t), m.normalizeArtifactText(p), o))));
"""

LAYOUT_JS = r"""
const { layoutShot } = await import(process.argv[1]);
const shots = JSON.parse(process.argv[2]);
const env = { width: 1920, height: 1080, fps: 30 };
process.stdout.write(JSON.stringify(shots.map((s) => {
  try {
    const l = layoutShot(s, env);
    const el = l.elements.find((e) => e.kind === 'story');
    return { ok: true, n: l.elements.length, labels: el.geometry.labels.length,
      regLabels: l.registration.filter((r) => r.kind === 'story-label').length,
      minSize: Math.min(...el.geometry.labels.filter((x) => !x.attribution).map((x) => x.size)),
      attr: el.geometry.labels.filter((x) => x.attribution).map((x) => x.size) };
  } catch (e) { return { ok: false, error: String(e.message) }; }
})));
"""


class Parity(unittest.TestCase):
    def test_find_phrase_range_twins(self):
        cases = [["1) FTX is fine. Assets are fine.", "Assets are fine.", 0],
                 ["fine fine fine", "fine", 2],
                 ["fine fine fine", "fine", 3],
                 ["Hold the  release\n\nWe cannot", "release We", 0],
                 ["Hold the release\n\nWe cannot", "THE RELEASE", 0],
                 ["abc", "", 0]]
        js = node(PARITY_JS, str(ST / "story-geometry.mjs"), json.dumps(cases))
        py = [list(r) if r else None for r in
              (vs.find_phrase_range(vs.normalize_artifact_text(t),
                                    vs.normalize_artifact_text(p), o)
               for t, p, o in cases)]
        self.assertEqual(js, py)
        self.assertEqual(py[3], None)  # a paragraph break is not a space

    def test_goldens_lay_out_and_register(self):
        res = node(LAYOUT_JS, str(SRC / "layout.mjs"), json.dumps([CAST, ART]))
        for r in res:
            self.assertTrue(r["ok"], r)
            self.assertEqual(r["labels"], r["regLabels"])
            self.assertGreaterEqual(r["minSize"], 36)
            self.assertTrue(all(a >= 30 for a in r["attr"]))

    def test_layout_refusals(self):
        bad_phrase = copy.deepcopy(ART)
        bad_phrase["props"]["highlightPhrase"] = "solvent"
        asset = copy.deepcopy(CAST)
        asset["asset"] = {"file": "x.jpg"}
        events = copy.deepcopy(CAST)
        events["props"]["diagram"] = {"layout": "chain"}
        res = node(LAYOUT_JS, str(SRC / "layout.mjs"), json.dumps([bad_phrase, asset, events]))
        self.assertIn("never guessed", res[0]["error"])
        self.assertIn("takes no shot asset", res[1]["error"])
        self.assertIn("event layer", res[2]["error"])

    def test_spec_parity_judges_story_labels(self):
        import spec_parity_check as spc
        email = copy.deepcopy(ART)
        email["shot_id"] = "E15_01"
        email["props"] = {
            "variant": "email", "from": "J. Doe <jdoe@example-corp.com>",
            "to": "Finance Team <finance@example-corp.com>",
            "timestamp": "Tue, Aug 14, 2001, 9:12 AM",
            "subject": "Re: Q3 reserve adjustments",
            "text": "Please hold the reserve release until after the "
                    "analyst call.\n\nWe cannot let these numbers reach "
                    "the market before Thursday.",
            "highlightPhrase": "We cannot let these numbers reach the market",
            "highlightColor": "crimson", "exhibitLabel": "Exhibit 14",
            "source": "Source: Exhibit 14, trial record"}
        cast = copy.deepcopy(CAST)
        cast["shot_id"] = "E15_02"
        doc = {"shots": [email, cast]}
        with tempfile.TemporaryDirectory() as td:
            sl = Path(td) / "s.json"
            out = Path(td) / "m.json"
            sl.write_text(json.dumps(doc))
            r = subprocess.run(["node", str(HERE / "build_manifest.mjs"),
                                str(sl), str(out)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            man = json.loads(out.read_text())
        div, checked = spc.check(doc, man)
        self.assertEqual(div, [])
        self.assertGreater(checked, 20)
        bad = copy.deepcopy(doc)
        bad["shots"][0]["props"]["watermark"] = "DRAFT"
        bad["shots"][1]["props"]["members"][0]["nickname"] = "SBF"
        div, _ = spc.check(bad, man)
        self.assertTrue(any("props.watermark" in d for d in div), div)
        self.assertTrue(any("nickname" in d for d in div), div)
        drop = copy.deepcopy(man)
        for sh in drop["shots"]:
            for el in sh["elements"]:
                if el.get("kind") == "story":
                    el["geometry"]["labels"] = [lb for lb in el["geometry"]["labels"]
                                                if lb.get("role") != "subject"]
        div, _ = spc.check(doc, drop)
        self.assertTrue(any("props.subject" in d and "never draws" in d for d in div), div)


if __name__ == "__main__":
    r = unittest.main(exit=False, verbosity=1).result
    ok = r.wasSuccessful()
    print(f"\nstorytelling_templates_tests: {'ALL PASS' if ok else 'FAIL'} ({r.testsRun} tests)")
    raise SystemExit(0 if ok else 1)
