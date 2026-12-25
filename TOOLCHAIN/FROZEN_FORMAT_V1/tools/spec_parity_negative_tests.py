#!/usr/bin/env python3
"""Programme item (h) — spec <-> manifest parity tests.

The defect class (the NumberCard kicker): a shot's data
carries a display field the layout never draws, and
nothing compares the two lists. E14's six NumberCards
carried a props.kicker each; the layout consumes value +
label only, so the authored text silently vanished.
Pinned here:

  * E14's recorded shotlist + manifest: the check names
    EXACTLY the six kickers (E14_02/04/31/33/54/70) and
    nothing else, as findings (episode 14 predates the
    refusal era — no sealed verdict moves);
  * the same data declared as episode 15 REFUSES (the
    CLI exits 1);
  * the golden set (26 shots, 20 templates, manifest
    built fresh by the layout) is clean — every template
    the format ships passes its own parity check;
  * synthetic divergences in both directions refuse: a
    carried kicker on a PhotoCard (the re-attack shape),
    a rendered element no field declares, an unclassified
    carried field (the fail-closed classification), a
    carried EndCard kicker whose text differs from the
    drawn constant;
  * the EndCard kicker ELEMENT is waived (a format
    constant from limits) when the shot carries none.
"""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

FF = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import spec_parity_check as spc  # noqa: E402

FIX = HERE / "root_gates_fixtures"
E14_SHOTLIST = json.loads((FIX / "e14-shotlist.json")
                          .read_text())
E14_MANIFEST = json.loads((FIX / "e14-manifest.json")
                          .read_text())
KICKER_SHOTS = ("E14_02", "E14_04", "E14_31", "E14_33",
                "E14_54", "E14_70")

fails = []


def expect(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name +
          (f" — {detail}" if detail and not cond else ""))
    if not cond:
        fails.append(name)


# --- the E14 recorded finding -----------------------------
divergences, checked = spc.check(E14_SHOTLIST, E14_MANIFEST)
expect("E14's recorded data names exactly six divergences",
       len(divergences) == 6, f"got {len(divergences)}: "
       f"{divergences}")
expect("every divergence is a NumberCard kicker on one of "
       "the six recorded shots",
       all("props.kicker" in d and "NumberCard" in d
           and any(s in d for s in KICKER_SHOTS)
           for d in divergences),
       f"got {divergences}")
expect("the check judged hundreds of fields/elements "
       "(it measured, not skipped)",
       checked > 300, f"got {checked}")
expect("E14's episode keys to 14 (refused from E2; see the CLI case)",
       spc.episode_number(E14_SHOTLIST) == 14)

# --- the same data as episode 15 refuses -------------------
e15 = copy.deepcopy(E14_SHOTLIST)
e15["episode"] = "e15-bank-holiday"
div15, _ = spc.check(e15, E14_MANIFEST)
expect("the same divergences are computed under an "
       "episode-15 declaration",
       div15 == divergences, f"got {len(div15)}")
with tempfile.TemporaryDirectory() as td:
    sl_p = Path(td) / "sl.json"
    mf_p = Path(td) / "mf.json"
    sl_p.write_text(json.dumps(e15))
    mf_p.write_text(json.dumps(E14_MANIFEST))
    r = subprocess.run(
        [sys.executable, "-B", str(HERE / "spec_parity_check.py"),
         "--shotlist", str(sl_p), "--manifest", str(mf_p)],
        capture_output=True, text=True)
    expect("the CLI REFUSES the episode-15 kicker data "
           "(exit 1)", r.returncode == 1,
           f"rc={r.returncode} out={r.stdout[-200:]}")
    sl_p.write_text(json.dumps(E14_SHOTLIST))
    r = subprocess.run(
        [sys.executable, "-B", str(HERE / "spec_parity_check.py"),
         "--shotlist", str(sl_p), "--manifest", str(mf_p)],
        capture_output=True, text=True)
    expect("the CLI REFUSES the episode-14 data too (parity "
           "binds from E2; era skip removed 2026-12-25)",
           r.returncode == 1,
           f"rc={r.returncode} out={r.stdout[-200:]}")
    e1 = copy.deepcopy(E14_SHOTLIST)
    e1["episode"] = "e1-deepwater-horizon"
    sl_p.write_text(json.dumps(e1))
    r = subprocess.run(
        [sys.executable, "-B", str(HERE / "spec_parity_check.py"),
         "--shotlist", str(sl_p), "--manifest", str(mf_p)],
        capture_output=True, text=True)
    expect("the CLI records sealed-E1 data as "
           "findings (exit 0)", r.returncode == 0,
           f"rc={r.returncode} out={r.stdout[-200:]}")

# --- the golden set is clean -------------------------------
with tempfile.TemporaryDirectory() as td:
    out = Path(td) / "m.json"
    r = subprocess.run(
        ["node", "tools/build_manifest.mjs",
         "goldens/golden-props.json", str(out),
         "1920", "1080", "30"],
        cwd=FF, capture_output=True, text=True)
    expect("the golden shotlist builds a manifest",
           r.returncode == 0,
           (r.stderr + r.stdout).strip()[:200])
    if r.returncode == 0:
        gdiv, gchecked = spc.check(
            json.loads((FF / "goldens" / "golden-props.json")
                       .read_text()),
            json.loads(out.read_text()))
        expect("the golden set (26 shots, 20 templates) "
               "has NO parity divergence",
               gdiv == [], f"got {gdiv}")
        expect("the golden run judged its fields/elements",
               gchecked > 100, f"got {gchecked}")

# --- synthetic divergences, both directions ----------------
def shot_with(template, props, sid="E15_01", credit=None):
    s = {"shot_id": sid, "template": template,
         "props": props}
    if credit is not None:
        s["credit"] = credit
    return s


def manifest_for(sid, texts):
    return {"shots": [{"shot_id": sid, "elements": [
        {"kind": "text", "role": role, "text": text}
        for role, text in texts]}]}


# (a) PhotoCard card.kicker — carried, never rendered
# (the gate-repair re-attack shape).
sl = {"episode": "e15-bank-holiday", "shots": [
    shot_with("PhotoCard",
              {"card": {"title": "NINE BOXES",
                        "subline": "the teller said",
                        "kicker": "COMING NEXT"}})]}
mf = manifest_for("E15_01", [("card-title", "NINE BOXES"),
                             ("card-subline", "the teller said")])
div, _ = spc.check(sl, mf)
expect("a PhotoCard card.kicker the layout never draws "
       "is named",
       len(div) == 1 and "card.kicker" in div[0],
       f"got {div}")

# (b) rendered but undeclared: an element no field carries.
sl = {"episode": "e15-bank-holiday", "shots": [
    shot_with("NumberCard",
              {"value": {"text": "$5,000"},
               "label": {"text": "IN GOLD"}})]}
mf = manifest_for("E15_01", [("value", "$5,000"),
                             ("value-label", "IN GOLD"),
                             ("motto", "A DECLARED-NOWHERE "
                                       "MOTTO")])
div, _ = spc.check(sl, mf)
expect("a rendered element no carried field declares "
       "is named",
       len(div) == 1 and "rendered but undeclared" in div[0],
       f"got {div}")

# (c) an unclassified carried field fails closed, at
# classification time (no manifest needed).
leaves, unclassified = spc.classify_carried(
    shot_with("NumberCard",
              {"value": {"text": "$5,000"},
               "motto": "UNDECLARED FIELD"}))
expect("an unclassified carried field is named by the "
       "classification half",
       unclassified == ["props.motto"],
       f"got {unclassified}")

# (d) the EndCard kicker element is a waived constant
# when the shot carries no kicker...
sl = {"episode": "e15-bank-holiday", "shots": [
    shot_with("EndCard",
              {"card": {"title": "THE BANK HOLIDAY",
                        "subline": "next week"}})]}
mf = manifest_for("E15_01", [("kicker", "NEXT"),
                             ("endcard-title",
                              "THE BANK HOLIDAY"),
                             ("endcard-subline", "next week")])
div, _ = spc.check(sl, mf)
expect("the EndCard kicker element is waived when the "
       "shot carries none (format constant)",
       div == [], f"got {div}")
# ...but a carried kicker whose text is NOT the drawn
# constant is named on the carried side.
sl["shots"][0]["props"]["card"]["kicker"] = "COMING UP"
div, _ = spc.check(sl, mf)
expect("a carried EndCard kicker that differs from the "
       "drawn constant is named",
       len(div) == 1 and "card.kicker" in div[0],
       f"got {div}")

# (e) a shot with carried fields but no manifest entry
# cannot be measured — named, never silently passed.
sl = {"episode": "e15-bank-holiday", "shots": [
    shot_with("NumberCard", {"value": {"text": "$5,000"}})]}
div, _ = spc.check(sl, {"shots": []})
expect("a shot missing from the manifest is named",
       len(div) == 1 and "no manifest entry" in div[0],
       f"got {div}")

print()
if fails:
    print(f"spec_parity_negative_tests: "
          f"{len(fails)} FAILURE(S): {fails}")
    sys.exit(1)
print("spec_parity_negative_tests: ALL PASS")
