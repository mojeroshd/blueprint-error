#!/usr/bin/env python3
"""WS3 honest producer — negative tests (lean-contract
migration, 2026-12-10).

The producer contract: every registry id the validator
and still_preflight own gets a verdict, check_id attached
at the call site, never derived from message text; a
check that never ran reads INCOMPLETE; an unmapped
violation fails closed named; duplicate verdicts are
refused; advisory eligibility rides on the emitter-set
kind; shotlist self-waivers (asset_override,
props.fidelity_adjudications) do not waive blocking
verdicts; existence keeps INCOMPLETE protection; a
missing episode identity aborts.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import lean_contract as lc  # noqa: E402
import still_preflight as sp  # noqa: E402
import validate_shotlist as vs  # noqa: E402

FAILURES = []


def expect(name, cond, detail=""):
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          f"{' — ' + detail if detail and not cond else ''}")
    if not cond:
        FAILURES.append(name)


# --- count equality: emitted ids == owned registry ids ---
reg = set(lc.CHECK_REGISTRY)
expect("validator owned ids == registry validator/focal ids",
       set(vs.VALIDATOR_CHECK_IDS)
       == {i for i in reg
           if i.startswith(("validator.", "focal_face."))})
expect("preflight owned ids == registry preflight/layer ids",
       set(sp.OWNED_CHECK_IDS)
       == {i for i in reg
           if i.startswith(("preflight.", "layer."))})
expect("existence stays a registry member",
       "validator.asset_existence" in reg)

# --- verdict computation ---
v = vs.Violations()
d = v.verdicts()
expect("never-ran checks read INCOMPLETE, all owned emitted",
       len(d) == len(vs.VALIDATOR_CHECK_IDS)
       and set(d.values()) == {"INCOMPLETE"})
expect("existence never-ran reads INCOMPLETE (protection)",
       d["validator.asset_existence"] == "INCOMPLETE")

v = vs.Violations()
with v.check("validator.asset_existence"):
    pass
v.not_applicable("validator.claim_coverage")
v.add("boom", check_id="validator.credit_checks")
d = v.verdicts()
expect("ran clean reads PASS",
       d["validator.asset_existence"] == "PASS")
expect("marked inapplicable reads NOT_APPLICABLE",
       d["validator.claim_coverage"] == "NOT_APPLICABLE")
expect("finding reads FAIL",
       d["validator.credit_checks"] == "FAIL")

v = vs.Violations()
try:
    with v.check("validator.text_fidelity"):
        raise ValueError("crash inside check")
except ValueError:
    pass
expect("crashed check reads INCOMPLETE",
       v.verdicts()["validator.text_fidelity"]
       == "INCOMPLETE")

v = vs.Violations()
v.add("mystery violation with no call-site id")
doc = v.verdicts_doc()
expect("unmapped violation is named, fail-closed",
       doc["unmapped"]
       == ["mystery violation with no call-site id"])

# --- duplicate verdicts refused ---
try:
    lc.merge_check_verdicts(
        {"validator.credit_checks": "PASS"},
        {"validator.credit_checks": "FAIL"})
    expect("duplicate verdict refused (merge)", False)
except ValueError:
    expect("duplicate verdict refused (merge)", True)
try:
    lc.load_verdicts_doc(
        '{"verdicts": {"validator.credit_checks": "PASS",'
        ' "validator.credit_checks": "FAIL"},'
        ' "findings": [], "incomplete": [],'
        ' "unmapped": []}')
    expect("duplicate JSON keys refused (doc)", False)
except ValueError:
    expect("duplicate JSON keys refused (doc)", True)
try:
    lc.load_verdicts_doc(
        '{"verdicts": {"validator.nope": "PASS"},'
        ' "findings": [], "incomplete": [],'
        ' "unmapped": []}')
    expect("unknown registry id refused (doc)", False)
except ValueError:
    expect("unknown registry id refused (doc)", True)

# --- the three executed stamp-steering strings BLOCK ---
STEERING = [
    "E16_06: asset file missing on disk: gone "
    "(focal-face audit)",
    "E16_06: asset file missing on disk: vault.jpg "
    "(focal/face audit, root-fix build)",
    "[focal_face.face_in_frame] E16_06: asset file "
    "missing on disk: gone.jpg",
]
for text in STEERING:
    finding = {"check_id": "validator.asset_existence",
               "kind": "blocking", "text": text}
    doc = {"verdicts": {"validator.asset_existence":
                        "FAIL"},
           "findings": [finding], "incomplete": [],
           "unmapped": []}
    expect(f"stamp-steering blocks (writer): {text[:44]!r}",
           sp._validator_advisory_findings(doc) is None)
    rec = {"layers": {"validator": "FAIL"},
           "advisory": {
               "contract": lc.LEAN_RELEASE_CONTRACT,
               "layers": {"validator":
                          {"findings": [finding]}}},
           "validator": {"status": "FAIL",
                         "violations": [text],
                         "findings": [finding]}}
    expect(f"stamp-steering blocks (consumer): "
           f"{text[:44]!r}",
           "validator" not in lc.excused_layers(rec))

# kind-eligible genuine finding: advisory both sides.
# Six-gate (2026-12-19): face_in_frame is core framing
# evidence and blocks (asserted below); the genuine
# advisory case is an advisory focal/face site.
genuine = {"check_id": "focal_face.focal_face_proximity",
           "kind": "focal_face_advisory",
           "text": "E16_06 focal point anchored away from "
                   "the recorded face (focal-face audit)"}
doc = {"verdicts":
       {"focal_face.focal_face_proximity": "FAIL"},
       "findings": [genuine], "incomplete": [],
       "unmapped": []}
expect("kind-eligible finding advisory (writer)",
       sp._validator_advisory_findings(doc) == [genuine])
rec = {"layers": {"validator": "FAIL"},
       "advisory": {
           "contract": lc.LEAN_RELEASE_CONTRACT,
           "layers": {"validator":
                      {"findings": [genuine]}}},
       "validator": {"status": "FAIL",
                     "violations": [genuine["text"]],
                     "findings": [genuine]}}
expect("kind-eligible finding advisory (consumer)",
       "validator" in lc.excused_layers(rec))
# core face_in_frame: advisory kind never excuses, either side
core = {"check_id": "focal_face.face_in_frame",
        "kind": "focal_face_advisory",
        "text": "E16_06 face leaves the frame "
                "(focal/face audit)"}
expect("core face_in_frame blocks (writer)",
       sp._validator_advisory_findings(
           {"verdicts": {"focal_face.face_in_frame": "FAIL"},
            "findings": [core], "incomplete": [],
            "unmapped": []}) is None)
core_rec = {"layers": {"validator": "FAIL"},
            "advisory": {
                "contract": lc.LEAN_RELEASE_CONTRACT,
                "layers": {"validator":
                           {"findings": [core]}}},
            "validator": {"status": "FAIL",
                          "violations": [core["text"]],
                          "findings": [core]}}
expect("core face_in_frame blocks (consumer)",
       "validator" not in lc.excused_layers(core_rec))
# smuggled blocking finding beside genuine: count equality
rec["validator"]["findings"] = [genuine,
                                {"check_id":
                                 "validator.credit_checks",
                                 "kind": "blocking",
                                 "text": "credit mismatch"}]
expect("smuggled blocking finding defeats excuse "
       "(count equality)",
       "validator" not in lc.excused_layers(rec))

# --- self-waiver 1: asset_override does not waive ---
v = vs.Violations()
entry = {"narration_line":
         "X9 — the president closed the banks"}
cues = {"Y9": {"text": "gold reserves drained away"}}
vs.check_asset_binding(
    v, "S1", "PhotoCard",
    {"asset_override": "deliberate atmospheric reuse"},
    entry, ["Y9"], cues)
expect("asset_override defect now blocks",
       len(v.items) == 1
       and v.findings[0]["check_id"]
       == "validator.asset_binding_audit")

# --- self-waiver 2: props.fidelity_adjudications ---
cues = {"C1": {"text": "the vault held gold",
               "span_start": 0.0, "span_end": 6.0}}
shot = {"shot_id": "S1", "template": "QuoteCard",
        "start": 0.0, "end": 6.0,
        "narration": {"cue_id": "C1"},
        "props": {
            "quote": {"text": "the vault held Gold"},
            "fidelity_adjudications": [
                {"index": 3, "shown": "Gold",
                 "locked": "gold"}]}}
v = vs.Violations()
vs.check_text_fidelity(v, [shot], cues, {})
expect("props fidelity adjudication defect now blocks",
       any("differs from the locked" in t
           for t in v.items))
v = vs.Violations()
vs.check_text_fidelity(
    v, [shot], cues,
    {"S1": [{"index": 3, "shown": "Gold",
             "locked": "gold"}]})
expect("external adjudications file still adjudicates",
       not any("differs from the locked" in t
               for t in v.items))

# --- missing identity: licence completeness aborts ---
v = vs.Violations()
vs.check_license_allowlist(
    v, {"assets": {"A1": {"file": "a.jpg"}}},
    shotlist={"shots": []}, episode_num=None)
expect("identity missing + missing licence: INCOMPLETE "
       "naming identity",
       any("episode identity is missing" in t
           for t in v.incomplete))
v = vs.Violations()
vs.check_license_allowlist(
    v, {"synthetic": True,
        "assets": {"A1": {"file": "a.jpg"}}},
    shotlist={"shots": []}, episode_num=None)
expect("synthetic fixture pool: no identity abort",
       not v.incomplete)

# --- missing identity + claim-bound element: subprocess ---
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    shotlist = {"shots": [{
        "shot_id": "S1", "template": "NumberCard",
        "start": 0.0, "end": 6.0, "duration_s": 6.0,
        "narration": {"cue_id": "C1"},
        "props": {"value": {"value": 100,
                            "valueText": "$100",
                            "claim": "C01"},
                  "card": {"title": "VAULT",
                           "reveal": [0.4, 1.0],
                           "out": 5.8}}}]}
    (td / "shotlist.json").write_text(json.dumps(shotlist))
    (td / "pool.json").write_text(json.dumps(
        {"assets": {}}))
    (td / "cues.json").write_text(json.dumps(
        {"spans": [{"id": "C1", "span_start": 0.0,
                    "span_end": 6.0,
                    "text": "the vault held gold"}]}))
    (td / "narration.txt").write_text(
        "the vault held gold\n")
    (td / "claim-ledger.csv").write_text(
        "claim_id,claim,source,status,claim_value\n"
        "C01,the vault held $100,fixture,verified,100\n")
    r = subprocess.run(
        [sys.executable, str(HERE / "validate_shotlist.py"),
         "--shotlist", str(td / "shotlist.json"),
         "--pool", str(td / "pool.json"),
         "--cues", str(td / "cues.json"),
         "--narration", str(td / "narration.txt"),
         "--claims", str(td / "claim-ledger.csv"),
         "--verdicts-out", str(td / "verdicts.json")],
        capture_output=True, text=True)
    doc = lc.load_verdicts_doc(
        (td / "verdicts.json").read_text())
    expect("identity missing + claim-bound: run aborts "
           "INCOMPLETE naming identity",
           r.returncode != 0
           and doc["verdicts"]["validator.episode_identity"]
           == "INCOMPLETE"
           and any("episode identity is missing"
                   in f["text"]
                   for f in doc["incomplete"]),
           f"rc={r.returncode} "
           f"verdict={doc['verdicts'].get('validator.episode_identity')}")
    expect("verdicts doc emits every owned id "
           "(count equality)",
           set(doc["verdicts"])
           == set(vs.VALIDATOR_CHECK_IDS))
    expect("no unmapped findings on a real run",
           doc["unmapped"] == [], str(doc["unmapped"]))

# --- lab shape vs real packet without identity ---
# Edge-grid regression (CI 48556876301): the seventh
# verdict B tightening made lab fixtures INCOMPLETE.
# Lab shape = synthetic pool + no identity + no ledger:
# nothing episode-scoped exists, so identity and
# claim-value binding read NOT_APPLICABLE. The same
# shotlist on a real (non-synthetic) pool is a packet
# whose identity cannot be established: INCOMPLETE.
def _identity_shape_verdicts(pool_doc):
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        shotlist = {"shots": [{
            "shot_id": "S1", "template": "NumberCard",
            "start": 0.0, "end": 6.0, "duration_s": 6.0,
            "narration": {"cue_id": "C1"},
            "props": {"value": {"value": 100,
                                "valueText": "$100"},
                      "card": {"title": "VAULT",
                               "reveal": [0.4, 1.0],
                               "out": 5.8}}}]}
        (td / "shotlist.json").write_text(
            json.dumps(shotlist))
        (td / "pool.json").write_text(json.dumps(pool_doc))
        (td / "cues.json").write_text(json.dumps(
            {"spans": [{"id": "C1", "span_start": 0.0,
                        "span_end": 6.0,
                        "text": "the vault held gold"}]}))
        (td / "narration.txt").write_text(
            "the vault held gold\n")
        subprocess.run(
            [sys.executable,
             str(HERE / "validate_shotlist.py"),
             "--shotlist", str(td / "shotlist.json"),
             "--pool", str(td / "pool.json"),
             "--cues", str(td / "cues.json"),
             "--narration", str(td / "narration.txt"),
             "--verdicts-out", str(td / "verdicts.json")],
            capture_output=True, text=True)
        return lc.load_verdicts_doc(
            (td / "verdicts.json").read_text())["verdicts"]


_lab = _identity_shape_verdicts(
    {"assets": {}, "synthetic": True})
expect("lab shape: episode_identity NOT_APPLICABLE",
       _lab["validator.episode_identity"]
       == "NOT_APPLICABLE",
       _lab["validator.episode_identity"])
expect("lab shape: claim_value_binding NOT_APPLICABLE",
       _lab["validator.claim_value_binding"]
       == "NOT_APPLICABLE",
       _lab["validator.claim_value_binding"])
_real = _identity_shape_verdicts({"assets": {}})
expect("real packet, no identity: episode_identity "
       "INCOMPLETE",
       _real["validator.episode_identity"]
       == "INCOMPLETE",
       _real["validator.episode_identity"])
expect("real packet, no identity: claim_value_binding "
       "INCOMPLETE",
       _real["validator.claim_value_binding"]
       == "INCOMPLETE",
       _real["validator.claim_value_binding"])

print()
if FAILURES:
    print(f"honest_producer_negative_tests: "
          f"{len(FAILURES)} FAILURE(S): {FAILURES}")
    sys.exit(1)
print("honest_producer_negative_tests: ALL PASS")
