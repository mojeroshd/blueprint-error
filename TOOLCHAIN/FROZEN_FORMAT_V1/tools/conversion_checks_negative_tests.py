#!/usr/bin/env python3
"""WS5 conversion checks — standing negative tests.

Each converted attestation rule (X5/X3/T5/V3/P2) must
FAIL on its defect class through the real check function,
read INCOMPLETE (never PASS) when its inputs are absent,
and PASS on the honest shape. The X5 cases pin the gap
the old corpus-wide normalised check left: a quote exact
somewhere else, or with altered case/punctuation, must
not bind its cited source.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import conversion_checks as cc  # noqa: E402
import lean_contract as lc  # noqa: E402

fails = []


def expect(label, got, want):
    ok = got == want
    print(("ok  - " if ok else "FAIL- ") + label
          + ("" if ok else f" got {got!r} want {want!r}"))
    if not ok:
        fails.append(label)


SRC = {"report": "The bank said: \"We cannot meet the "
                 "call within twenty-four hours.\" Then it "
                 "closed.",
       "brief": "A fabricated line lives here: we cannot "
                "meet the call within twenty-four hours"}

# X5
expect("x5 exact quote in cited source passes",
       cc.x5_exact_quote(
           [{"text": "We cannot meet the call within "
                     "twenty-four hours.",
             "source": "report"}], SRC)[0], "PASS")
expect("x5 quote exact only in ANOTHER source fails",
       cc.x5_exact_quote(
           [{"text": "we cannot meet the call within "
                     "twenty-four hours",
             "source": "report"}], SRC)[0], "FAIL")
expect("x5 altered punctuation fails",
       cc.x5_exact_quote(
           [{"text": "We cannot meet the call within "
                     "twenty-four hours!",
             "source": "report"}], SRC)[0], "FAIL")
expect("x5 fabricated quote fails",
       cc.x5_exact_quote(
           [{"text": "The bank promised payment in full.",
             "source": "report"}], SRC)[0], "FAIL")
expect("x5 missing cited source is INCOMPLETE",
       cc.x5_exact_quote(
           [{"text": "We cannot meet the call within "
                     "twenty-four hours.",
             "source": "nowhere"}], SRC)[0], "INCOMPLETE")
expect("x5 unnamed source is INCOMPLETE",
       cc.x5_exact_quote([{"text": "anything"}], SRC)[0],
       "INCOMPLETE")
expect("x5 empty plan is NOT_APPLICABLE",
       cc.x5_exact_quote([], SRC)[0], "NOT_APPLICABLE")
expect("x5 empty plan with on-screen QuoteCard fails",
       cc.x5_exact_quote(
           [], SRC,
           on_screen_quotes=["We cannot meet."])[0],
       "FAIL")
expect("x5 fragment against its own negation fails",
       cc.x5_exact_quote(
           [{"text": "we will", "source": "s"}],
           {"s": "we will not surrender"})[0], "FAIL")
expect("x5 undeclared on-screen quote fails",
       cc.x5_exact_quote(
           [{"text": "We cannot meet the call within "
                     "twenty-four hours.",
             "source": "report"}], SRC,
           on_screen_quotes=["A different line."])[0],
       "FAIL")
expect("x5 no plan is INCOMPLETE",
       cc.x5_exact_quote(None, SRC)[0], "INCOMPLETE")

# X3
LEDGER = [41340181, 503, 25.0]
expect("x3 bound figures pass (exact + scaled rounding)",
       cc.x3_narration_numbers(
           "The reserve held $41.3 million. In 1893, 503 "
           "banks suspended; 25% never reopened.",
           LEDGER)[0], "PASS")
expect("x3 unbound figure fails",
       cc.x3_narration_numbers(
           "The reserve held $99.9 million.", LEDGER)[0],
       "FAIL")
expect("x3 one-digit alteration fails",
       cc.x3_narration_numbers(
           "The reserve held $41,340,182.", LEDGER)[0],
       "FAIL")
expect("x3 declared rounding of a ledger value binds",
       cc.x3_narration_numbers(
           "About $41 million remained.", LEDGER,
           [{"exact": 41340181, "spoken": 41000000}])[0],
       "PASS")
expect("x3 rounding of an UNSOURCED exact does not bind",
       cc.x3_narration_numbers(
           "About $39 million remained.", LEDGER,
           [{"exact": 39414141, "spoken": 39000000}])[0],
       "FAIL")
expect("x3 missing ledger is INCOMPLETE",
       cc.x3_narration_numbers("503 banks.", None)[0],
       "INCOMPLETE")
expect("x3 identifiers and years are not figures",
       cc.x3_narration_numbers(
           "Episode E17 covers 1837 and claim C12.",
           LEDGER)[0], "PASS")
expect("x3 ledger csv designated values read",
       41340181.0 in cc.ledger_values_from_csv(
           "claim_id,claim,claim_value\n"
           "C1,Reserve fell,$41,340,181\n"), True)

# X3 prose corpus (red-team landed 1, executed): every
# sentence must FAIL against a ledger stating only 100 —
# the old scan skipped them all and read PASS.
for _sentence in (
        "Roosevelt took 5 million ounces",
        "lost 1,200 depositors",
        "paid 40% more",
        "About 1500 banks failed",
        "# Heading 9999 banks"):
    expect(f"x3 prose figure binds or fails: {_sentence}",
           cc.x3_narration_numbers(_sentence, [100])[0],
           "FAIL")
expect("x3 bare year in date position is not a figure",
       cc.x3_narration_numbers(
           "In 1933 banks closed.", [100])[0], "PASS")

# Verification round-2 Batch 2 item 4: spelled-out
# figures, comparisons, accounted years. The exact E18
# wrong line used to yield zero figures and PASS.
_E18_LEDGER = [63_000_000, 99_000_000]
expect("x3 E18 wrong line fails (comparison unaccounted)",
       cc.x3_narration_numbers(
           "Sixty-three million in 1778, and nearly as "
           "much again in 1779.", _E18_LEDGER,
           comparisons=[],
           accounted_years=[1778, 1779])[0], "FAIL")
expect("x3 corrected E18 line passes",
       cc.x3_narration_numbers(
           "Sixty-three million in 1778, and ninety-nine "
           "million in 1779.", _E18_LEDGER,
           comparisons=[],
           accounted_years=[1778, 1779])[0], "PASS")
expect("x3 spelled wrong figure fails",
       cc.x3_narration_numbers(
           "Seventy million in 1778.", _E18_LEDGER,
           comparisons=[], accounted_years=[1778])[0],
       "FAIL")
expect("x3 spelled units/teens/tens/hundred bind",
       cc.x3_narration_numbers(
           "Five banks, seventeen men, forty women and "
           "three hundred depositors.",
           [5, 17, 40, 300], comparisons=[],
           accounted_years=[])[0], "PASS")
expect("x3 bare unit pronoun is not a figure",
       cc.x3_narration_numbers(
           "One of them watched two of the men.",
           [100], comparisons=[],
           accounted_years=[])[0], "PASS")
expect("x3 unaccounted bare year fails when judged",
       cc.x3_narration_numbers(
           "Sixty-three million in 1778.", _E18_LEDGER,
           comparisons=[], accounted_years=[])[0], "FAIL")
expect("x3 spelled year accounted like a digit year",
       cc.x3_narration_numbers(
           "Sixty-three million in seventeen "
           "seventy-eight.", _E18_LEDGER, comparisons=[],
           accounted_years=[1778])[0], "PASS")
# Audit 2026-12-11 (ninth voice): bare "more" after a
# scaled figure is a relative comparison.
expect("x3 bare more comparison undeclared fails",
       cc.x3_narration_numbers(
           "Ninety-nine million more in 1779.", _E18_LEDGER,
           comparisons=[], accounted_years=[1779])[0],
       "FAIL")
expect("x3 bare more comparison declared passes",
       cc.x3_narration_numbers(
           "Ninety-nine million more in 1779.", _E18_LEDGER,
           comparisons=["million more"],
           accounted_years=[1779])[0], "PASS")
expect("x3 declared comparison accounted passes",
       cc.x3_narration_numbers(
           "Deposits doubled in 1779.", _E18_LEDGER,
           comparisons=["doubled"],
           accounted_years=[1779])[0], "PASS")
expect("x3 ledger claim in words designates its value",
       63_000_000.0 in cc.ledger_values_from_csv(
           "claim_id,claim\n"
           "C01,sixty-three million in 1778\n"), True)
expect("x3 ledger years exclude removed claims",
       cc.ledger_years_from_csv(
           "claim_id,claim,status\n"
           "C01,63 million in 1778,verified\n"
           "C02,99 million in 1779,removed\n"), [1778.0])

# Seeded known-FAIL canaries, one per conversion
# check: a check that cannot FAIL would make
# E18's agreement empty evidence.
expect("canary x5 known-FAIL fires",
       cc.x5_exact_quote(
           [{"text": "fabricated", "source": "report"}],
           SRC)[0], "FAIL")
expect("canary x3 known-FAIL fires",
       cc.x3_narration_numbers(
           "The vault held 777 ounces.", [100])[0], "FAIL")
expect("canary v3 known-FAIL fires",
       cc.v3_tts_route(
           [{"status": "DISPATCH", "model": "other-tts",
             "voice": "Puck", "style": "x"}])[0], "FAIL")
expect("canary t5 known-FAIL fires",
       cc.t5_catalogue(
           {"queue": [{"topic": "X"}], "published": []},
           "X")[0], "FAIL")
expect("canary p2 known-FAIL fires",
       cc.p2_channel_identity(["UCwrong"])[0], "FAIL")

# T5
CAT = {"queue": [{"topic": "Greenbacks, 1862"}],
       "published": [{"topic": "Panic of 1907",
                      "aliases": ["1907 Panic"]}]}
expect("t5 committed topic out of queue passes",
       cc.t5_catalogue(CAT, "The Continental Dollar")[0],
       "PASS")
expect("t5 committed topic still queued fails",
       cc.t5_catalogue(CAT, "Greenbacks, 1862")[0], "FAIL")
expect("t5 duplicate published topic fails",
       cc.t5_catalogue(CAT, "1907 Panic")[0], "FAIL")
expect("t5 published phase passes when listed",
       cc.t5_catalogue(CAT, "Panic of 1907",
                       "published")[0], "PASS")
expect("t5 malformed catalogue is INCOMPLETE",
       cc.t5_catalogue({}, "X")[0], "INCOMPLETE")

# V3
ROW = {"status": "DISPATCH", "model": "gemini-3.8-flash-tts",
       "voice": "Charon",
       "style": "Investigative, conversational"}
expect("v3 channel route passes",
       cc.v3_tts_route([ROW], "groq_whisper")[0], "PASS")
expect("v3 wrong voice fails",
       cc.v3_tts_route([dict(ROW, voice="Puck")])[0],
       "FAIL")
expect("v3 wrong model fails",
       cc.v3_tts_route([dict(ROW, model="other-tts")])[0],
       "FAIL")
expect("v3 wrong alignment fails",
       cc.v3_tts_route([ROW], "whisper_local")[0], "FAIL")
expect("v3 routeless rows are INCOMPLETE",
       cc.v3_tts_route([{"status": "DISPATCH"}])[0],
       "INCOMPLETE")
expect("v3 owner-manual with evidence is NA",
       cc.v3_tts_route(
           [], owner_manual=True,
           owner_manual_evidence={
               "by": "Saeed",
               "narration_sha256": "a" * 64})[0],
       "NOT_APPLICABLE")
expect("v3 owner-manual flag alone is INCOMPLETE",
       cc.v3_tts_route([], owner_manual=True)[0],
       "INCOMPLETE")
expect("v3 unrecorded alignment route is INCOMPLETE",
       cc.v3_tts_route([ROW])[0], "INCOMPLETE")
# Duck verdict: x3 bag-of-numbers + coarse rounding.
expect("x3 designated values only, no bag",
       cc.ledger_values_from_csv(
           "id,claim,claim_value\n"
           "C1,founded in 2000 with 500 men,42\n"),
       [42.0])
expect("x3 coarse rounding does not bind",
       cc.x3_narration_numbers(
           "It cost $2 billion.", [1.6e9])[0], "FAIL")
expect("x5 elided negation truncation fails",
       cc.x5_exact_quote(
           [{"text": "...approve the plan",
             "source": "report"}],
           {"report": "We did not approve the plan."})[0],
       "FAIL")
expect("t5 reworded duplicate fails",
       cc.t5_catalogue(
           {"queue": [], "published": [
               {"topic": "The Panic of 1837",
                "aliases": []}]},
           "Panic of 1837 revisited")[0], "FAIL")

# P2
expect("p2 exact channel passes",
       cc.p2_channel_identity(
           [cc.EXPECTED_CHANNEL_ID])[0], "PASS")
expect("p2 wrong channel fails",
       cc.p2_channel_identity(["UCwrong"])[0], "FAIL")
expect("p2 extra channel fails",
       cc.p2_channel_identity(
           [cc.EXPECTED_CHANNEL_ID, "UCother"])[0], "FAIL")
expect("p2 not run is INCOMPLETE",
       cc.p2_channel_identity(None)[0], "INCOMPLETE")

# Registry (six-gate rule): x5/x3 are CORE claim/source
# evidence — a FAIL decides claim_binding. v3 (TTS route)
# stays shadow/advisory: reported, never deciding.
for rid in (cc.X5_ID, cc.X3_ID):
    expect(f"registry {rid} is core",
           lc.CHECK_REGISTRY[rid]["role"], "core")
expect(f"registry {cc.V3_ID} is shadow",
       lc.CHECK_REGISTRY[cc.V3_ID]["role"], "shadow")
verdicts = {rid: "PASS" for rid in lc.CHECK_REGISTRY}
verdicts[cc.X5_ID] = "FAIL"
report = lc.category_report(verdicts, stage="final_package")
expect("x5 core FAIL decides claim_binding",
       report["categories"]["claim_binding"], "FAIL")
expect("x5 core FAIL is not an advisory finding",
       cc.X5_ID in report["advisory_findings"], False)
verdicts[cc.X5_ID] = "PASS"
verdicts[cc.V3_ID] = "FAIL"
report = lc.category_report(verdicts, stage="final_package")
expect("v3 shadow FAIL does not decide word_sync",
       report["categories"]["word_sync"], "PASS")
expect("v3 shadow FAIL is reported as a finding",
       cc.V3_ID in report["advisory_findings"], True)

# Neon verdict assertions.
expect("x3 unscaled token does not bind scaled value",
       cc.x3_narration_numbers(
           "It cost $2.5.", cc.ledger_values_from_csv(
               "id,claim,claim_value\n"
               "C1,cost,$2.5 billion\n"))[0], "FAIL")
expect("x3 sign binds",
       cc.x3_narration_numbers("-15% fell", [15])[0],
       "FAIL")
expect("x3 lowercase suffix binds",
       cc.x3_narration_numbers(
           "It cost $999b.", [999e9])[0], "PASS")
expect("x3 Kansas is not a scale suffix",
       cc._figures_in("$100 Kansas")[0][1], 100.0)
expect("x3 empty narration INCOMPLETE",
       cc.x3_narration_numbers("", [100])[0],
       "INCOMPLETE")
expect("t5 non-dict entry INCOMPLETE",
       cc.t5_catalogue(
           {"queue": ["x"], "published": []},
           "Topic")[0], "INCOMPLETE")
# _emit round-trip through the release loader, bound.
import io as _io
import contextlib as _ctx
import json as _json
_BINDING = {"episode": 18, "inputs_sha256": "a" * 64,
            "tool_commit": "c8de212"}
_buf = _io.StringIO()
with _ctx.redirect_stdout(_buf):
    cc._emit(cc.X3_ID, "FAIL", ["figure binds nothing"],
             binding=_BINDING)
_doc = lc.load_verdicts_doc(_buf.getvalue())
expect("conversion _emit round-trips load_verdicts_doc",
       _doc["verdicts"], {cc.X3_ID: "FAIL"})
expect("conversion _emit carries the packet binding",
       {k: _doc[k] for k in _BINDING}, _BINDING)
# Unbound / malformed-binding emission refuses.
for _bad in (None, {}, {**_BINDING, "episode": 0},
             {**_BINDING, "inputs_sha256": "xyz"},
             {**_BINDING, "tool_commit": " "}):
    try:
        with _ctx.redirect_stdout(_io.StringIO()):
            cc._emit(cc.X3_ID, "PASS", [], binding=_bad)
        expect(f"conversion _emit refuses binding {_bad!r}",
               "accepted", "refused")
    except ValueError:
        expect(f"conversion _emit refuses binding {_bad!r}",
               "refused", "refused")
# CLI: binding args are required and emitted.
import hashlib as _hashlib
import tempfile as _tf
from pathlib import Path as _P
with _tf.TemporaryDirectory() as _td:
    _resp = _P(_td) / "channels.json"
    _resp.write_text(_json.dumps(
        {"items": [{"id": cc.EXPECTED_CHANNEL_ID}]}))
    _buf = _io.StringIO()
    with _ctx.redirect_stdout(_buf):
        _rc = cc.main(["p2", "--channels-response",
                       str(_resp), "--episode", "18",
                       "--inputs-sha256", "a" * 64,
                       "--tool-commit", "c8de212"])
    _doc = _json.loads(_buf.getvalue())
    expect("conversion CLI carries evidence hash block "
           "(item 17)",
           _doc["evidence"]["judged_sha256"],
           cc._judged_sha256(
               [(str(_resp), _resp.read_bytes())]))
    # The evidence names each judged input by path + its
    # own hash so release_check can recompute the
    # aggregate from committed packet bytes.
    expect("conversion evidence names judged inputs",
           _doc["evidence"].get("judged_inputs"),
           [{"path": str(_resp),
             "sha256": _hashlib.sha256(
                 _resp.read_bytes()).hexdigest()}])
    expect("conversion CLI p2 bound PASS",
           (_rc, _doc["verdicts"],
            _doc["episode"], _doc["inputs_sha256"],
            _doc["tool_commit"]),
           (0, {cc.P2_ID: "PASS"}, 18, "a" * 64, "c8de212"))
    try:
        with _ctx.redirect_stderr(_io.StringIO()):
            cc.main(["p2", "--channels-response", str(_resp)])
        expect("conversion CLI without binding refuses",
               "accepted", "refused")
    except SystemExit:
        expect("conversion CLI without binding refuses",
               "refused", "refused")

print("conversion_checks_negative_tests: "
      + ("ALL PASS" if not fails else f"{len(fails)} FAIL"))
raise SystemExit(1 if fails else 0)
