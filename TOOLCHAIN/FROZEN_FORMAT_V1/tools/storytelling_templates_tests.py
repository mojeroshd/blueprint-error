#!/usr/bin/env python3
"""FROZEN FORMAT — storytelling shot templates DossierCastGrid and
PrimaryArtifactCard (owner order 2027-01-01), and the second set
FlowNetworkDiagram, MapLocationZoom, CodeSpecTerminal (second owner
order 2027-01-01; the SecondSet* classes: registry, theme / no new
dependency / EB Garamond code face, strict validator incl. the RULES
S06 citation and the never-guessed code match, JS/Python codeRows
parity, golden layout + registration, spec parity).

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


# ---------------------------------------------------------------------
# Second storytelling set (owner order 2027-01-01): FlowNetworkDiagram,
# MapLocationZoom, CodeSpecTerminal — same route, same proofs.
# ---------------------------------------------------------------------
NAMES2 = ("FlowNetworkDiagram", "MapLocationZoom", "CodeSpecTerminal")
THEMES2 = {"FlowNetworkDiagram": "FLOW_THEME", "MapLocationZoom": "MAP_THEME",
           "CodeSpecTerminal": "CODE_THEME"}
G2 = {n: next(s for s in GOLDEN["shots"] if s["template"] == n) for n in NAMES2}


class SecondSetRegistry(unittest.TestCase):
    def test_every_enumeration_names_all_three(self):
        contracts = json.loads((SRC / "contracts.json").read_text())["templates"]
        tsx = (SRC / "templates.tsx").read_text()
        m = re.search(r"export const TEMPLATES[^=]*=\s*\{(.*?)\};", tsx, re.S)
        layout = (SRC / "layout.mjs").read_text()
        doc = (REPO / "docs" / "SCENE-AS-EVENT.md").read_text()
        grid = (HERE / "edge_grid.mjs").read_text()
        stage = (REPO / "docs" / "STAGE_RULES.md").read_text()
        for n in NAMES2:
            self.assertIn(n, contracts)
            self.assertIn(n, LIM)
            self.assertIn(n, m.group(1))
            self.assertIn(f"case '{n}':", layout)
            self.assertTrue(re.search(rf"^\| {n} \| kept-unused \|", doc, re.M), n)
            self.assertIn(f"add('{n}',", grid)
            self.assertTrue((ST / f"{n}.tsx").is_file())
            # Imported by file, never through the registry index.
            self.assertIn(f"from './templates/storytelling/{n}';", tsx)
            self.assertIn(n, stage)
            self.assertIn("source", contracts[n]["required_props"])

    def test_validator_classification(self):
        for n in NAMES2:
            self.assertIn(n, vs.STORY_TEMPLATES)
            self.assertIn(n, vs.STORY_TEMPLATES_2)
            self.assertIn(n, vs.VISUAL_NONPHOTO_TEMPLATES)
            self.assertNotIn(n, vs.VISUAL_PHOTO_TEMPLATES)
            self.assertNotIn(n, vs.CHART_TEMPLATES)
            self.assertIn(n, vs.ANIMATED_TEMPLATES)
            # Gates unchanged: not a motion/data-viz template.
            self.assertNotIn(n, vs.MOTION_TEMPLATES)

    def test_visual_allowlist_admits_all_three_without_a_photo(self):
        shots = [{"shot_id": f"S{i}", "template": n, "start": 5.0 * i,
                  "end": 5.0 * i + 5.0, "props": {}}
                 for i, n in enumerate(NAMES2)]
        v = vs.Violations()
        vs.check_visual_allowlist(v, shots, vs.VISUAL_ALLOWLIST_FROM_EPISODE,
                                  pool_assets={})
        self.assertEqual(v.findings, [])

    def test_mapshot_untouched_locatormap_absent(self):
        # MapShot stays registered (sealed episodes); MapLocationZoom is
        # the storytelling family's one map; no LocatorMap anywhere in
        # the library.
        contracts = json.loads((SRC / "contracts.json").read_text())["templates"]
        self.assertIn("MapShot", contracts)
        self.assertIn("MapShot", vs.VISUAL_NONPHOTO_TEMPLATES)
        self.assertFalse((ST / "LocatorMap.tsx").exists())
        for p in ST.iterdir():
            if p.is_file():
                self.assertNotIn("LocatorMap'", p.read_text(), p.name)
        self.assertNotIn("LocatorMap", (SRC / "templates.tsx").read_text())


class SecondSetTheme(unittest.TestCase):
    def test_components_use_theme_tokens_only(self):
        for n in NAMES2:
            src = (ST / f"{n}.tsx").read_text()
            body = src.split("*/", 1)[1]
            self.assertIn("from './story-palette'", body)
            self.assertIn("from '../../theme'", body)
            self.assertEqual(re.findall(r"#[0-9a-fA-F]{3,8}\b", body), [], n)
            self.assertEqual(re.findall(r"rgba?\(", body), [], n)
            for fam in ("Inter", "Source Serif", "Helvetica", "Arial",
                        "Georgia", "Menlo", "Plex", "JetBrains",
                        "Consolas", "monospace", "sans-serif"):
                self.assertNotIn(fam, body, f"{n}: {fam}")
            self.assertIn(f"export const {THEMES2[n]} = {{", body)
            self.assertNotIn("Math.random", body)
            self.assertNotIn("Date.now", body)

    def test_no_new_dependency(self):
        allowed = {"react", "remotion", "zod"}
        for n in NAMES2:
            src = (ST / f"{n}.tsx").read_text()
            pkgs = {m for m in re.findall(r"from '([^'.][^']*)'", src)}
            self.assertLessEqual(pkgs, allowed, n)
        mz = (ST / "MapLocationZoom.tsx").read_text()
        for dep in ("d3-geo", "topojson-client", "world-atlas"):
            self.assertNotIn(f"from '{dep}", mz)

    def test_palette_tone_helper(self):
        pal = (ST / "story-palette.ts").read_text()
        self.assertIn("export function storyTone(", pal)
        self.assertIn("if (tone === 'teal') return MUTED;", pal)

    def test_code_font_is_eb_garamond(self):
        fonts = json.loads((SRC / "fonts.json").read_text())
        self.assertFalse(re.search(r"mono", json.dumps(fonts), re.I))
        geo = (ST / "story-geometry.mjs").read_text()
        self.assertIn("measureText(r.text, 'garamond400', FS)", geo)


def story2(shot):
    return story(shot)


class SecondSetValidator(unittest.TestCase):
    def test_goldens_pass(self):
        for n in NAMES2:
            self.assertEqual(story2(copy.deepcopy(G2[n])), [], n)

    def test_source_is_mandatory(self):
        for n in NAMES2:
            s = copy.deepcopy(G2[n])
            s["props"]["source"] = "  "
            self.assertTrue(any("requires props.source" in x for x in story2(s)), n)

    def test_flow_grammar(self):
        s = copy.deepcopy(G2["FlowNetworkDiagram"])
        s["props"]["nodes"][0]["weight"] = 3
        s["props"]["edges"][0]["to"] = "nobody"
        s["props"]["edges"][1]["warning"] = "x"
        s["props"]["spotlight"] = [{"fromFrame": 10, "nodeId": "fiat"},
                                   {"fromFrame": 10, "nodeId": "ghost"}]
        out = story2(s)
        self.assertTrue(any("undeclared key 'weight'" in x for x in out))
        self.assertTrue(any("does not exist" in x for x in out))
        self.assertTrue(any("warning but is not broken" in x for x in out))
        self.assertTrue(any("strictly increasing" in x for x in out))
        self.assertTrue(any("'ghost' is not a node" in x for x in out))
        s = copy.deepcopy(G2["FlowNetworkDiagram"])
        s["duration_s"] = 5
        self.assertTrue(any("not inside the shot" in x for x in story2(s)))

    def test_map_grammar(self):
        s = copy.deepcopy(G2["MapLocationZoom"])
        s["props"]["stops"][0]["lat"] = 89
        s["props"]["stops"][1]["zoom"] = 0
        s["props"]["overlays"] = [{"kind": "canal", "points": [[0, 0]]}]
        out = story2(s)
        self.assertTrue(any("lat must be -84..84" in x for x in out))
        self.assertTrue(any("zoom must be in" in x for x in out))
        self.assertTrue(any("kind must be road" in x for x in out))
        self.assertTrue(any(">= 2 [lon, lat] points" in x for x in out))
        s = copy.deepcopy(G2["MapLocationZoom"])
        s["duration_s"] = 10
        self.assertTrue(any("after the shot" in x for x in story2(s)))

    def test_code_never_guessed_and_s06(self):
        s = copy.deepcopy(G2["CodeSpecTerminal"])
        s["props"]["highlights"][0]["match"] = "Payload"
        self.assertTrue(any("never guessed" in x for x in story2(s)))
        s = copy.deepcopy(G2["CodeSpecTerminal"])
        s["props"]["source"] = "Source: trial testimony (illustrative code)"
        self.assertTrue(any("declares the excerpt invented" in x for x in story2(s)))
        s = copy.deepcopy(G2["CodeSpecTerminal"])
        s["props"]["windowTitle"] = "risk/margin.rs (reconstruction)"
        self.assertTrue(any("declares the excerpt invented" in x for x in story2(s)))
        s = copy.deepcopy(G2["CodeSpecTerminal"])
        s["props"]["highlights"][0]["line"] = 9
        s["props"]["highlights"][1]["fromFrame"] = 10
        out = story2(s)
        self.assertTrue(any("is not a displayed line" in x for x in out))
        self.assertTrue(any("strictly increasing" in x for x in out))

    def test_asset_and_credit_refused(self):
        for n in NAMES2:
            s = copy.deepcopy(G2[n])
            s["asset"] = {"file": "x.jpg"}
            s["credit"] = "Someone"
            out = story2(s)
            self.assertTrue(any("takes no shot asset" in x for x in out), n)
            self.assertTrue(any("no free-text credit" in x for x in out), n)


CODE_JS = r"""
const m = await import(process.argv[1]);
const cases = JSON.parse(process.argv[2]);
process.stdout.write(JSON.stringify(cases.map((c) => m.codeRows(c).map((r) => [r.indent, r.text]))));
"""


class SecondSetParity(unittest.TestCase):
    def test_code_rows_twins(self):
        cases = ["\tif (x)\n\t\treturn 0;\r\n", "a  b\n\n  c   ", "x\n"]
        js = node(CODE_JS, str(ST / "story-geometry.mjs"), json.dumps(cases))
        py = [[list(r) for r in vs._code_rows(c)] for c in cases]
        self.assertEqual(js, py)

    def test_goldens_lay_out_and_register(self):
        res = node(LAYOUT_JS, str(SRC / "layout.mjs"),
                   json.dumps([G2[n] for n in NAMES2]))
        for n, r in zip(NAMES2, res):
            self.assertTrue(r["ok"], (n, r))
            self.assertEqual(r["labels"], r["regLabels"], n)
            self.assertGreaterEqual(r["minSize"], 36, n)
            self.assertTrue(all(a >= 30 for a in r["attr"]), n)

    def test_layout_refusals(self):
        nosrc = copy.deepcopy(G2["MapLocationZoom"])
        del nosrc["props"]["source"]
        wide = copy.deepcopy(G2["CodeSpecTerminal"])
        wide["props"]["code"] += "\n" + "W" * 90
        over = copy.deepcopy(G2["FlowNetworkDiagram"])
        over["props"]["edges"][3]["warning"] = " ".join(["Withdrawals"] * 14)
        res = node(LAYOUT_JS, str(SRC / "layout.mjs"), json.dumps([nosrc, wide, over]))
        self.assertIn("requires props.source", res[0]["error"])
        self.assertIn("wider than the", res[1]["error"])
        self.assertTrue("does not fit" in res[2]["error"] or "overlaps" in res[2]["error"], res[2])

    def test_spec_parity_judges_story_labels(self):
        import spec_parity_check as spc
        shots = []
        for i, n in enumerate(NAMES2):
            s = copy.deepcopy(G2[n])
            s["shot_id"] = f"E15_1{i}"
            shots.append(s)
        doc = {"shots": shots}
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
        self.assertGreater(checked, 40)
        bad = copy.deepcopy(doc)
        bad["shots"][0]["props"]["nodes"][0]["nickname"] = "x"
        bad["shots"][2]["props"]["highlights"][0]["annotation"]["footnote"] = "y"
        div, _ = spc.check(bad, man)
        self.assertTrue(any("nickname" in d for d in div), div)
        self.assertTrue(any("footnote" in d for d in div), div)
        drop = copy.deepcopy(man)
        for sh in drop["shots"]:
            for el in sh["elements"]:
                if el.get("kind") == "story":
                    el["geometry"]["labels"] = [lb for lb in el["geometry"]["labels"]
                                                if lb.get("role") != "caption"]
        div, _ = spc.check(doc, drop)
        self.assertTrue(any("caption" in d and "never draws" in d for d in div), div)

if __name__ == "__main__":
    r = unittest.main(exit=False, verbosity=1).result
    ok = r.wasSuccessful()
    print(f"\nstorytelling_templates_tests: {'ALL PASS' if ok else 'FAIL'} ({r.testsRun} tests)")
    raise SystemExit(0 if ok else 1)
