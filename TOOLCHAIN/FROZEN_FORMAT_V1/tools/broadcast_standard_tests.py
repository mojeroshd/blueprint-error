#!/usr/bin/env python3
"""FROZEN FORMAT — focused tests for the broadcast standard (owner
order 2026-12-31; every rule from Episode 10, E09 and earlier sealed).

  1. audio     voice lock (voice_dispatch + voice_hygiene), one VO
               chain, narration normalization before TTS (slash pairs,
               abbreviation table), music acts, SFX cue declarations.
  2. copy      authored QuoteCard copy (no narration sliced mid-phrase),
               dropped negations, status polarity, layout status marks
               and upright authored copy, the source-credit corner.
  3. charts    titled/labelled exact values, +N% drawn as 100 vs 100+N,
               stated count = bars drawn, orientation lock, hero anchors,
               the generic-metaphor table.
  4. review    cold-review SKILL.md carries the Tier-1 audit.

Every rule is also shown inert before Episode 10 (sealed episodes
never newly fail). Usage: python3 tools/broadcast_standard_tests.py
"""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
FF = HERE.parent
REPO = FF.parents[1]
SYSTEM_PY = REPO / "TOOLCHAIN" / "SYSTEM" / "scripts" / "python"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(SYSTEM_PY))

import validate_shotlist as vs  # noqa: E402
import music_bed  # noqa: E402
import voice_dispatch  # noqa: E402
import voice_hygiene  # noqa: E402
from audioflow import spoken  # noqa: E402


def findings(fn, *args, **kw):
    v = vs.Violations()
    fn(v, *args, **kw)
    return v.items


def shot(sid, template, narration, props, **extra):
    s = {"shot_id": sid, "template": template, "start": 0.0, "end": 4.0,
         "duration_s": 4.0, "narration": {"text": narration,
                                          "cue_ids": ["C1"]},
         "props": props}
    s.update(extra)
    return s


# ---------------------------------------------------------------- audio
class VoiceLockTests(unittest.TestCase):
    def spec(self, style2="Investigative, conversational", ep=10):
        d = "x" * 1200
        return {"episode": ep, "model": "gemini-3.8-flash-tts",
                "voice": "Charon", "max_characters_per_request": 5000,
                "parts": [{"part": 1, "delivery": d + "a", "chars": 1201,
                           "words": 200,
                           "style": "Investigative, conversational"},
                          {"part": 2, "delivery": d + "b", "chars": 1201,
                           "words": 200, "style": style2}]}

    def test_locked_plan_passes(self):
        self.assertIsNone(voice_dispatch.refusal(self.spec(), [], "main", 1))

    def test_segment_style_mismatch_refused(self):
        why = voice_dispatch.refusal(self.spec("Dramatic"), [], "main", 1)
        self.assertIn("voice lock", why or "")

    def test_part_voice_override_refused(self):
        sp = self.spec()
        sp["parts"][1]["voice"] = "Puck"
        self.assertIn("overrides voice", voice_dispatch.refusal(sp, [], "main", 2))

    def test_journal_mismatch_refused(self):
        rows = [{"status": "DISPATCH", "part": 1, "take": "main",
                 "voice": "Puck", "model": "gemini-3.8-flash-tts",
                 "style": "Investigative, conversational"}]
        self.assertIn("journal", voice_dispatch.refusal(self.spec(), rows, "main", 2))

    def test_sealed_episode_not_judged(self):
        self.assertIsNone(voice_dispatch.refusal(self.spec("Dramatic", ep=9), [], "main", 1))

    def test_hygiene_voice_lock(self):
        rows = [{"status": "DISPATCH", "part": 1, "voice": "Charon", "model": "m", "style": "s"},
                {"status": "OK", "part": 1},
                {"status": "DISPATCH", "part": 2, "voice": "Charon", "model": "m", "style": "s"}]
        self.assertEqual(voice_hygiene.journal_voice_lock(rows)["verdict"], "PASS")
        rows[2]["model"] = "other"
        rec = voice_hygiene.journal_voice_lock(rows)
        self.assertEqual(rec["verdict"], "FAIL")
        self.assertIn("model", rec["problems"][0])


class VoChainTests(unittest.TestCase):
    def test_one_chain_over_whole_vo(self):
        with tempfile.TemporaryDirectory() as td:
            src, out = Path(td) / "vo.wav", Path(td) / "vo.chain.wav"
            subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i",
                            "sine=f=220:d=3", "-ar", "48000", str(src)],
                           capture_output=True, check=True)
            rec = voice_hygiene.apply_vo_chain(src, out)
            self.assertTrue(out.is_file())
            self.assertEqual(rec["applied_to"], "whole-vo")
            self.assertEqual(voice_hygiene.check_vo_chain(rec), [])

    def test_per_segment_chain_refused(self):
        rec = {"chain": voice_hygiene.VO_CHAIN_ID, "applied_to": "segments",
               "segments": [{"part": 1}, {"part": 2}],
               "loudness_lufs": -18.0}
        problems = voice_hygiene.check_vo_chain(rec)
        self.assertEqual(len(problems), 3)


class NarrationNormalizeTests(unittest.TestCase):
    def test_slash_pair_spoken_as_hyphen_label(self):
        out = spoken.tts_delivery("The 11/12 node cracked.", {}, {})
        self.assertEqual(out["text"], "The eleven-twelve node cracked.")
        self.assertEqual(out["unknown"], [])

    def test_fraction_and_date_left_to_rules(self):
        out = spoken.tts_delivery("half, 1/2, on 3/15/2018", {}, {})
        self.assertEqual([u["original"].rstrip(",") for u in out["unknown"]], ["1/2", "3/15"])

    def test_abbreviation_table_expands(self):
        table = spoken.channel_abbreviations()
        self.assertEqual(table["PT"], "post-tensioning")
        out = spoken.tts_delivery("PT rods at 2 ft", {}, table)
        self.assertEqual(out["text"], "post-tensioning rods at two feet")
        self.assertIn("abbreviation", {r["kind"] for r in out["readings"]})

    def test_abbreviation_is_whole_token_case_sensitive(self):
        out = spoken.tts_delivery("a pt of OPT", {}, {"PT": "post-tensioning"})
        self.assertEqual(out["text"], "a pt of OPT")


class MusicActsTests(unittest.TestCase):
    def plan(self):
        return {"acts": [
            {"role": "hook", "start_s": 0, "end_s": 60},
            {"role": "build", "start_s": 60, "end_s": 300, "gain_db": -0.5},
            {"role": "tension", "start_s": 300, "end_s": 500, "gain_db": 0.5},
            {"role": "breath", "start_s": 500, "end_s": 580, "gain_db": -18}],
            "breaths": [{"start_s": 420, "end_s": 440, "silent": True}],
            "casualties": [[425, 438]]}

    def test_four_act_plan_passes(self):
        self.assertEqual(music_bed.check_acts(self.plan(), 580), [])

    def test_three_acts_allowed_two_refused(self):
        p = self.plan()
        p["acts"] = [p["acts"][0], dict(p["acts"][2], start_s=60), p["acts"][3]]
        self.assertEqual(music_bed.check_acts(p, 580), [])
        p["acts"] = p["acts"][1:]
        self.assertTrue(music_bed.check_acts(p, 580))

    def test_casualty_outside_breath_refused(self):
        p = self.plan()
        p["breaths"] = []
        self.assertTrue(any("casualty" in x for x in music_bed.check_acts(p, 580)))

    def test_loud_breath_and_drifting_act_refused(self):
        p = self.plan()
        p["acts"][3]["gain_db"] = -3
        p["acts"][1]["gain_db"] = -4
        out = " ".join(music_bed.check_acts(p, 580))
        self.assertIn("breath", out)
        self.assertIn("REL balance", out)

    def test_envelope_renders_breath_silent(self):
        plan = {"acts": [{"role": "hook", "start_s": 0, "end_s": 10},
                         {"role": "tension", "start_s": 10, "end_s": 20},
                         {"role": "breath", "start_s": 20, "end_s": 30, "silent": True}],
                "casualties": [[22, 25]]}
        filt, windows = music_bed.act_gain_filter(plan)
        self.assertIn([20.0, 30.0], windows)
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "t.wav"
            subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=f=440:d=30",
                            "-filter_complex", "[0:a]" + filt + "[o]", "-map", "[o]",
                            str(out)], capture_output=True, check=True)
            levels = []
            for st in (5, 25):
                r = subprocess.run(["ffmpeg", "-ss", str(st), "-t", "1", "-i", str(out),
                                    "-af", "volumedetect", "-f", "null", "-"],
                                   capture_output=True, text=True)
                line = [x for x in r.stderr.splitlines() if "mean_volume" in x][0]
                levels.append(float(line.split("mean_volume:")[1].split("dB")[0]))
            self.assertGreater(levels[0] - levels[1], 50)

    def test_episode_mix_requires_acts_from_e10(self):
        with self.assertRaises(music_bed.MusicBedError) as cm:
            music_bed.build_bed("E10", 120.0, "/nonexistent/bed.wav",
                                require_acts=True)
        self.assertIn("act plan", str(cm.exception))
        music_bed.require_act_plan("E09", None)   # sealed: no plan needed
        r = subprocess.run([sys.executable, str(HERE / "music_bed.py"), "--episode", "E10",
                            "--build-bed", "/nonexistent/bed.wav", "--duration", "120"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("act plan", r.stderr)


class SfxTests(unittest.TestCase):
    def test_motivated_subtle_cue_passes(self):
        cue = {"at_s": 40.0, "kind": "paper-turn", "motivation": "scene",
               "reason": "the report page turns on screen",
               "level_db_under_narration": 15}
        self.assertEqual(music_bed.check_sfx_cues([cue], chapter_cuts=[30.0]), [])

    def test_chapter_cut_slap_refused(self):
        cue = {"at_s": 30.1, "kind": "shutter-slap", "motivation": "ui",
               "reason": "chapter", "level_db_under_narration": 6}
        out = " ".join(music_bed.check_sfx_cues([cue], chapter_cuts=[30.0]))
        for needle in ("slap/shutter", "chapter cut", "subtle"):
            self.assertIn(needle, out)


# ---------------------------------------------------------------- copy
NAR = "For nineteen days the road underneath stayed open, and the span was one hundred seventy-four feet long."


class AuthoredCopyTests(unittest.TestCase):
    def qc(self, quote, **extra):
        return shot("E10_001", "QuoteCard", NAR, {"quote": quote, **extra})

    def test_callout_without_origin_refused(self):
        out = findings(vs.check_authored_copy, [self.qc({"text": "road underneath stayed open"})], 10)
        self.assertTrue(out and "no authored copy" in out[0])

    def test_mid_phrase_slice_refused(self):
        out = findings(vs.check_authored_copy, [self.qc({"text": "seventy-four feet", "origin": "authored"})], 10)
        self.assertTrue(out and "mid-phrase" in out[0])

    def test_written_copy_and_whole_phrase_pass(self):
        shots = [self.qc({"text": "ROAD STAYED OPEN", "origin": "authored"}),
                 self.qc({"text": "For nineteen days the road underneath stayed open",
                          "origin": "authored"})]
        self.assertEqual(findings(vs.check_authored_copy, shots, 10), [])

    def test_document_quote_needs_source_and_sync(self):
        out = findings(vs.check_authored_copy, [self.qc({"text": "stayed open", "origin": "document"})], 10)
        self.assertEqual(len(out), 2)
        ok = self.qc({"text": "stayed open", "origin": "document", "source_ref": "NTSB HAR-19/02 p.12",
                      "sync": {"cue": "C1", "word": "stayed"}})
        self.assertEqual(findings(vs.check_authored_copy, [ok], 10), [])

    def test_sealed_episode_not_judged(self):
        self.assertEqual(findings(vs.check_authored_copy, [self.qc({"text": "x y"})], 9), [])


class PolarityTests(unittest.TestCase):
    def test_dropped_negation_refused(self):
        s = shot("E10_002", "PhotoCard", "The review did not model the nodal regions.",
                 {"card": {"title": "NODAL REGIONS", "subline": "MODELED"}})
        out = findings(vs.check_copy_polarity, [s], 10)
        self.assertTrue(out and "drops the narration's negation" in out[0])

    def test_negation_kept_passes(self):
        s = shot("E10_002", "PhotoCard", "The review did not model the nodal regions.",
                 {"card": {"title": "NODAL REGIONS", "subline": "NOT MODELED"}})
        self.assertEqual(findings(vs.check_copy_polarity, [s], 10), [])

    def node_shot(self, nodes):
        return shot("E10_003", "PhotoCard", "Five parties reviewed the plans.",
                    {"diagram": {"layout": "chain", "nodes": nodes}})

    def test_status_polarity_mismatch_refused(self):
        out = findings(vs.check_copy_polarity, [self.node_shot(
            [{"text": "NOT QUALIFIED", "status": {"polarity": "positive", "mark": "check"}},
             {"text": "PEER REVIEW", "status": {"polarity": "negative", "mark": "stamp"}},
             {"text": "PLANS MISSING"}])], 10)
        self.assertEqual(len(out), 3)
        self.assertIn("polarity mismatch", out[0])
        self.assertIn("no negative words", out[1])
        self.assertIn("mark it status", out[2])

    def test_correct_marks_pass(self):
        out = findings(vs.check_copy_polarity, [self.node_shot(
            [{"text": "LOAD RATING", "sub": "VERIFIED", "status": {"polarity": "positive", "mark": "check"}},
             {"text": "NOT QUALIFIED", "status": {"polarity": "negative", "mark": "stamp"}},
             {"text": "FAILED TO CLOSE", "status": {"polarity": "negative", "mark": "cross"}}])], 10)
        self.assertEqual(out, [])


DIAGRAM_SHOT = {
    "shot_id": "E10_001", "start": 0.0, "end": 5.4, "duration_s": 5.4,
    "template": "KineticStatement",
    "narration": {"text": "For nineteen days, the cracks were photographed.", "cue_ids": ["E10_S001"]},
    "asset": None, "credit": None,
    "props": {"camera": {"name": "slow-push-in", "scaleFrom": 1.0, "scaleTo": 1.0,
                         "txFrom": 0, "txTo": 0, "tyFrom": 0, "tyTo": 0},
              "focal": {"x": 0.5, "y": 0.45},
              "statement": {"text": "NINETEEN DAYS. ROAD OPEN.", "headline": True,
                            "groups": [{"text": "NINETEEN", "at": 0.35}, {"text": "DAYS.", "at": 0.63},
                                       {"text": "ROAD", "at": 0.91}, {"text": "OPEN.", "at": 1.19}],
                            "reveal": [0.35, 1.47], "out": 5.15, "zone": "center"},
              "diagram": {"layout": "chain", "purpose": "flow", "title": "NINETEEN DAYS OF WARNING",
                          "titleAt": 0.1,
                          "nodes": [{"text": "NINETEEN DAYS", "sub": "CRACKS SEEN"},
                                    {"text": "PHOTOGRAPHED", "sub": "MEASURED"},
                                    {"text": "ROAD", "sub": "NOT CLOSED"}],
                          "edges": [{"from": 0, "to": 1, "at": 1.62}, {"from": 1, "to": 2, "at": 3.54}],
                          "steps": [0.12, 1.62, 3.54], "out": 5.38}}}

LAYOUT_JS = r"""
import { readFileSync } from 'node:fs';
const { layoutShot } = await import(process.argv[2]);
const shot = JSON.parse(readFileSync(process.argv[3], 'utf8'));
try {
  const out = layoutShot(shot, { width: 1920, height: 1080, fps: 30 });
  const els = out.elements || out;
  console.log(JSON.stringify({ ok: true, els: els.map((e) => ({ id: e.id, kind: e.kind, name: e.name, polarity: e.polarity, fontKey: e.fontKey, role: e.role })) }));
} catch (e) { console.log(JSON.stringify({ ok: false, error: e.message })); }
"""


def run_layout(shot_obj):
    with tempfile.TemporaryDirectory() as td:
        js = Path(td) / "lay.mjs"
        js.write_text(LAYOUT_JS)
        sp = Path(td) / "shot.json"
        sp.write_text(json.dumps(shot_obj))
        r = subprocess.run(["node", str(js), str(FF / "src" / "layout.mjs"), str(sp)],
                           capture_output=True, text=True)
        return json.loads(r.stdout.strip().splitlines()[-1])


class LayoutMarkTests(unittest.TestCase):
    def test_status_mark_carries_polarity(self):
        s = copy.deepcopy(DIAGRAM_SHOT)
        s["props"]["diagram"]["nodes"][2]["status"] = {"polarity": "negative", "mark": "stamp"}
        out = run_layout(s)
        self.assertTrue(out["ok"], out.get("error"))
        icons = [e for e in out["els"] if e["kind"] == "icon"]
        self.assertEqual([(i["name"], i["polarity"]) for i in icons], [("stamp", "negative")])

    def test_wrong_mark_for_polarity_refused(self):
        s = copy.deepcopy(DIAGRAM_SHOT)
        s["props"]["diagram"]["nodes"][2]["status"] = {"polarity": "negative", "mark": "check"}
        out = run_layout(s)
        self.assertFalse(out["ok"])
        self.assertIn("status must be", out["error"])

    def test_bare_status_glyph_refused(self):
        s = copy.deepcopy(DIAGRAM_SHOT)
        s["props"]["diagram"]["nodes"][0]["icon"] = "check"
        out = run_layout(s)
        self.assertFalse(out["ok"])
        self.assertIn("is a status mark", out["error"])

    def test_authored_quote_set_upright(self):
        golden = json.loads((FF / "goldens" / "golden-props.json").read_text())
        qc = next(g for g in golden["shots"] if g["template"] == "QuoteCard")
        base = run_layout(qc)
        self.assertEqual([e["fontKey"] for e in base["els"] if e.get("role") == "quote"], ["garamond400i"])
        qc = copy.deepcopy(qc)
        qc["props"]["quote"]["origin"] = "authored"
        out = run_layout(qc)
        self.assertTrue(out["ok"], out.get("error"))
        self.assertEqual([e["fontKey"] for e in out["els"] if e.get("role") == "quote"], ["garamond700"])


class CreditCornerTests(unittest.TestCase):
    def geometry(self, shotlist):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sl.json"
            p.write_text(json.dumps(shotlist))
            return subprocess.run(["node", str(HERE / "geometry_check.mjs"), str(p)],
                                  capture_output=True, text=True)

    def test_goldens_as_e10_pass_corner(self):
        g = json.loads((FF / "goldens" / "golden-props.json").read_text())
        g["episode"] = "e10-corner-test"
        g["shots"] = [s for s in g["shots"] if s["template"] != "EndCard"]
        r = self.geometry(g)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])

    def test_credit_on_endcard_refused_from_e10_only(self):
        g = json.loads((FF / "goldens" / "golden-props.json").read_text())
        end = next(s for s in g["shots"] if s["template"] == "EndCard")
        end = dict(end, credit="NTSB")
        sl = {"episode": "e10-corner-test", "shots": [end]}
        r = self.geometry(sl)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("credit corner", r.stderr)
        sl["episode"] = "e09-sealed"
        self.assertEqual(self.geometry(sl).returncode, 0)


# ---------------------------------------------------------------- charts
class ChartTests(unittest.TestCase):
    def test_plus25_as_25_of_100_refused(self):
        s = shot("E10_057", "UnitGrid2", "The demand was inflated by twenty-five percent.",
                 {"title": {"text": "DEMAND INFLATED"},
                  "chart": {"highlighted": 25, "total": 100, "countText": "25 OF 100",
                            "value": 25, "valueText": "25"}})
        out = findings(vs.check_chart_quantities, [s], 10)
        self.assertTrue(any("25 of 100" in x for x in out), out)

    def test_plus25_as_100_vs_125_passes(self):
        s = shot("E10_057", "AreaCompare", "The demand was overestimated by twenty-five percent.",
                 {"title": {"text": "DEMAND, KIPS"},
                  "chart": {"before": {"label": "ACTUAL", "value": 100, "valueText": "100"},
                            "after": {"label": "ESTIMATED", "value": 125, "valueText": "125"}}})
        self.assertEqual(findings(vs.check_chart_quantities, [s], 10), [])

    def test_count_must_equal_bars(self):
        segs = [{"label": f"S{i}", "value": i + 1, "valueText": str(i + 1)} for i in range(7)]
        s = shot("E10_060", "ShareDonut2", "The causes.", {"title": {"text": "8 CAUSES"}, "chart": {"segments": segs}})
        out = findings(vs.check_chart_quantities, [s], 10)
        self.assertTrue(any("states 8 causes" in x for x in out), out)
        segs.append({"label": "S7", "value": 1, "valueText": "1"})
        self.assertEqual(findings(vs.check_chart_quantities, [s], 10), [])

    def test_untitled_unlabelled_refused(self):
        s = shot("E10_061", "AreaCompare", "Two loads.",
                 {"chart": {"before": {"label": "A", "value": 1}, "after": {"value": 2, "valueText": "2"}}})
        out = findings(vs.check_chart_quantities, [s], 10)
        self.assertEqual(len(out), 3)

    def test_sealed_episode_not_judged(self):
        s = shot("E09_001", "AreaCompare", "x", {"chart": {}})
        self.assertEqual(findings(vs.check_chart_quantities, [s], 9), [])


def hero(sid, section, source=True, orientation=None):
    ch = {"kind": "cross_section", "section_id": section,
          "member": {"label": "NODE 11-12", "profile": "box"}}
    if source:
        ch["member"]["source"] = "NTSB HAR-19/02 fig. 12"
    if orientation:
        ch["orientation"] = orientation
    return shot(sid, "HeroObject", "The node.", {"chart": ch, "title": {"text": "NODE 11-12"}})


class OrientationAnchorTests(unittest.TestCase):
    def test_orientation_required_and_locked(self):
        shots = [hero("E10_1", "a", orientation={"left": "NORTH", "right": "SOUTH"}),
                 shot("E10_2", "PhotoCard", "x", {"diagram": {"nodes": [{"text": "NORTH END"}, {"text": "SOUTH END"}]}})]
        out = findings(vs.check_spatial_orientation, {}, shots, 10)
        self.assertIn("declares no shotlist orientation", out[0])
        out = findings(vs.check_spatial_orientation, {"orientation": {"left": "SOUTH", "right": "NORTH"}}, shots, 10)
        self.assertEqual(len(out), 2)
        self.assertIn("mirrors", out[0])
        self.assertIn("mirrored", out[1])

    def test_anchor_floor(self):
        pool = {"p.jpg": {"file": "p.jpg", "license": "Public domain"}}
        photo = shot("E10_3", "PhotoCard", "x", {}, asset={"file": "p.jpg"}, asset_id="p.jpg")
        doc = shot("E10_4", "QuoteCard", "we do not see this as a safety issue",
                   {"quote": {"text": "we do not see this as a safety issue", "origin": "document",
                              "source_ref": "NTSB", "sync": {"cue": "C1", "word": "we"}}})
        good = [hero("E10_1", "a"), hero("E10_2", "b"), photo, doc]
        self.assertEqual(findings(vs.check_hero_anchors, good, 10, pool_assets=pool), [])
        bad = [hero("E10_1", "a", source=False)]
        out = findings(vs.check_hero_anchors, bad, 10, pool_assets=pool)
        self.assertEqual(len(out), 4)


class GenericMetaphorTests(unittest.TestCase):
    def test_table_refuses_fallbacks(self):
        pool = {
            "w.jpg": {"file": "w.jpg", "license": "generated in-house", "subject": "bridge deck over waves"},
            "m.jpg": {"file": "m.jpg", "license": "generated in-house", "subject": "conference circle"},
            "e.jpg": {"file": "e.jpg", "license": "generated in-house", "subject": "envelope icon"},
            "s.jpg": {"file": "s.jpg", "license": "generated in-house", "subject": "scale metaphor"},
        }
        shots = [shot("E10_1", "QuoteCard", "the bridge span", {}, asset={"file": "w.jpg"}, asset_id="w.jpg"),
                 shot("E10_2", "QuoteCard", "they met", {}, asset={"file": "m.jpg"}, asset_id="m.jpg"),
                 shot("E10_3", "QuoteCard", "he left a voicemail", {}, asset={"file": "e.jpg"}, asset_id="e.jpg"),
                 shot("E10_4", "QuoteCard", "the factor", {}, asset={"file": "s.jpg"}, asset_id="s.jpg")]
        out = findings(vs.check_generic_metaphors, shots, 10, pool_assets=pool)
        ids = [x.split("[")[1].split("]")[0] for x in out]
        self.assertEqual(ids, ["water-waves-under-land", "empty-conference-circle",
                               "envelope-for-voicemail", "unlabelled-scale"])

    def test_archival_photo_not_judged_and_sealed_inert(self):
        pool = {"w.jpg": {"file": "w.jpg", "license": "Public domain", "subject": "waves"}}
        s = shot("E10_1", "PhotoCard", "the bridge", {}, asset={"file": "w.jpg"}, asset_id="w.jpg")
        self.assertEqual(findings(vs.check_generic_metaphors, [s], 10, pool_assets=pool), [])
        self.assertEqual(findings(vs.check_generic_metaphors, [s], 9, pool_assets={}), [])


# ---------------------------------------------------------------- review
class ColdReviewSkillTests(unittest.TestCase):
    def test_tier1_audit_documented(self):
        text = (REPO / "docs" / "skills" / "cold-review" / "SKILL.md").read_text()
        for needle in ("540p", "1080p", "PBS NOVA", "BBC Horizon", "HBO",
                       "Narrative pacing", "Visual / diagram integrity",
                       "Narration-to-screen factual and polarity sync",
                       "Voiceover continuity", "Sound design / mix",
                       "Immersion breakers", "P0", "P1", "P2"):
            self.assertIn(needle, text)


if __name__ == "__main__":
    unittest.main(verbosity=1)
