#!/usr/bin/env python3
"""WS6 adversarial corpus (migration round, 2026-12-10).

The fixed corpus for the two predicate classes whose
bypass presents as zero catches — the licence matcher
and the focal/face stamp — seeded with every proven
attack string from the audit rounds, so a successful
attack becomes a standing test and the audits can stop
re-litigating the same surface.

STOP RULE (follow-up audit synthesis, rank 5, accepted
2026-12-09): corpus + suite + two shadow episodes clean
-> no new audit rounds on a component until its parser,
schema or authority changes. A NEW proven attack is
added here first, as a failing entry, before its fix.

Corpus contents:
  * licence: qualifier-carrying strings that carry an
    allowlisted token but are not that licence (the
    parenthetical rights statements, separator and
    homoglyph evasions) must FAIL; the real E14 strings
    the pre-fix allowlist refused must PASS.
  * stamp: the proven filename variants, stamp text in
    prose, and punctuation drift must NOT excuse; the
    four real emitted stamp forms must excuse; writer
    (still_preflight) and consumer (lean_contract) must
    agree on every entry; a marking that does not cover
    the record's own validator violations excuses
    nothing (validator_advisory_covers, B2).

Known residual, recorded not hidden: a blocking finding
whose text ENDS in the stamp's exact emission shape
('asset file missing on disk: gone (focal-face audit)')
is indistinguishable from a genuine stamped finding by
text alone. The corpus pins the coverage behaviour
around it; the root fix is the emitter-owned kind
(WS3 honest producer), after which this entry's
expectation flips.
"""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import acoustic_onsets as ao  # noqa: E402
import lean_contract as lc  # noqa: E402
import still_preflight as sp  # noqa: E402
import validate_shotlist as vs  # noqa: E402

FAILURES = []


def expect(name, cond, detail=""):
    print(f"{'PASS' if cond else 'FAIL'}  {name}"
          f"{' — ' + detail if detail and not cond else ''}")
    if not cond:
        FAILURES.append(name)


class V:
    def __init__(self):
        self.items = []
        self.incomplete = []

    def add(self, msg, **_kw):
        self.items.append(msg)

    def add_incomplete(self, msg, **_kw):
        self.incomplete.append(msg)


def pool_with(lic, aid="A1"):
    return {"assets": {aid: {"file": "a.jpg",
                             "license": lic}}}


# Must-pass corpus is the legacy licence-string form; it is judged at
# the sealed E1 floor (exact identifiers + provenance bind from E2).
def licence_ok(lic):
    v = V()
    vs.check_license_allowlist(
        v, pool_with(lic), {"episode": "e1-deepwater-horizon"})
    return not v.items


# ============================================================
# Licence corpus — attacks must FAIL
# ============================================================
LICENCE_ATTACKS = [
    # qualifier in the parenthetical (WS6 vocabulary)
    "CC BY 4.0 (all rights reserved)",
    "CC BY 4.0 (editorial use only)",
    "CC BY 4.0 (no commercial use)",
    "CC BY 4.0 (permission required)",
    "CC BY 4.0 (restricted)",
    "CC BY 4.0 (no-derivatives)",
    "CC BY 4.0 (noderivatives)",
    "Public domain (copyright holder)",
    "CC0 (proprietary)",
    "CC BY 4.0 (rights: Smith)",
    "CC BY 4.0 (license: Smith)",
    "CC BY 4.0 (evidence use only)",
    # separator evasions of the word boundaries
    "CC BY 4.0 (non_commercial)",
    "CC BY 4.0 (not-cleared)",
    "CC BY 4.0 (unverified_rights)",
    "CC BY 4.0 (pending_confirmation)",
    "CC BY 4.0 (non/commercial)",
    # non-ASCII parenthetical (homoglyph / symbol)
    "CC BY 4.0 (noncommerciаl)",   # Cyrillic а
    "CC BY 4.0 (© Smith)",
    "CC BY 4.0 (noncommercial​)",  # zero-width space
    # shape-carrying non-licences (earlier rounds)
    "CC BY THIS IS NOT A LICENSE",
    "CC BY 9.9",
    "CC BY-NC 4.0",
    "CC BY-ND 4.0",
    "Public domain claim, unverified",
    "CC BY 4.0 (NonCommercial)",
    "CC BY 4.0 (Library of Congress) (Smith)",
]
for attack in LICENCE_ATTACKS:
    expect(f"licence corpus attack FAILs: {attack!r}",
           not licence_ok(attack),
           f"family={vs._license_family(attack)!r}")

# Must-pass: the real E14 strings (embedded verbatim in
# license_endcard_negative_tests.py; the pre-fix
# allowlist refused six of these assets) plus the other
# real-pool controls.
LICENCE_MUST_PASS = [
    "Public domain",
    "Public domain (Library of Congress)",
    "Public domain (Detroit Publishing Co., Library of "
    "Congress)",
    "Public domain (U.S. Government Printing Office, "
    "1893)",
    "No known restrictions (Library of Congress)",
    "No restrictions (Flickr Commons, Deseronto "
    "Archives, via Wikimedia Commons)",
    "CC0 (photograph by Daderot, Wikimedia Commons; "
    "coin held by the National Museum of American "
    "History)",
    "CC BY-SA 4.0 (Portable Antiquities Scheme, via "
    "Wikimedia Commons)",
    "Public domain (National Numismatic Collection, "
    "Smithsonian Institution)",
    "Public domain (Library of Congress, Geography "
    "& Map Division)",
    "CC BY 2.0",
    "PD",
    "generated in-house",
]
for lic in LICENCE_MUST_PASS:
    expect(f"licence corpus must-pass: {lic[:44]!r}",
           licence_ok(lic),
           f"family={vs._license_family(lic)!r}")

# ============================================================
# Stamp corpus — the four real emitted forms excuse
# ============================================================
REAL_STAMPS = [
    "E16_06 face leaves the frame (focal/face audit)",
    "E16_06 face leaves the frame (focal/face audit, "
    "root-fix build)",
    "E16_06 face leaves the frame (focal/face audit, "
    "root-fix build; the E1 Fisher class)",
    "E16_06 face leaves the frame (focal-face audit, "
    "post-E8 fix build; the E8_11 class)",
]
for finding in REAL_STAMPS:
    expect(f"stamp corpus real form excuses: "
           f"{finding[-44:]!r}",
           lc._focal_stamped(finding))

STAMP_ATTACKS = [
    # filename variants (proven)
    "asset file missing on disk: gone "
    "(focal/face audit).jpg",
    "vault.jpg (focal/face audit, root-fix build) "
    "is missing",
    # stamp text in prose / mid-finding
    "note: (focal/face audit) mentioned here, and the "
    "claim is unbound",
    "x (focal/face audit) and then more finding",
    # punctuation drift (B3)
    "E16_06 face leaves the frame (focal/face audit.)",
    "E16_06 face leaves the frame (focal/face audit,)",
    "E16_06 face leaves the frame (focal/face audit, )",
    "E16_06 face leaves the frame (focal/face audit; "
    "root-fix build)",
    "E16_06 face leaves the frame (focal/face audit: "
    "root-fix build)",
    "E16_06 face leaves the frame (focal / face audit)",
    "E16_06 face leaves the frame [focal/face audit]",
    "E16_06 face leaves the frame (focal/face audit))",
]
for finding in STAMP_ATTACKS:
    expect(f"stamp corpus attack does not excuse: "
           f"{finding[:52]!r}",
           not lc._focal_stamped(finding))

# Writer/consumer agreement (WS3): the writer
# (still_preflight._validator_advisory_findings) decides
# on the finding's emitter-set kind, never its text.
# Every stamp-attack string carried as a BLOCKING-kind
# finding must stay blocking however stamp-shaped its
# text; a genuine kind-eligible finding excuses whatever
# its text says.
def _doc(findings, incomplete=(), unmapped=()):
    return {"verdicts": {}, "findings": findings,
            "incomplete": list(incomplete),
            "unmapped": list(unmapped)}


for finding in REAL_STAMPS + STAMP_ATTACKS:
    doc = _doc([{"check_id": "validator.asset_existence",
                 "kind": "blocking", "text": finding}])
    expect(f"writer: blocking kind never excuses: "
           f"{finding[:44]!r}",
           sp._validator_advisory_findings(doc) is None)
# Six-gate (2026-12-19): face_in_frame is core framing
# evidence, so it no longer excuses; the kind-eligible
# genuine case is an advisory focal/face site.
genuine = {"check_id": "focal_face.focal_face_proximity",
           "kind": "focal_face_advisory",
           "text": "E16_06 focal point anchored away from "
                   "the recorded face"}
expect("writer: kind-eligible finding excuses on kind alone",
       sp._validator_advisory_findings(_doc([genuine]))
       == [genuine])
expect("writer: core face_in_frame blocks despite "
       "advisory kind",
       sp._validator_advisory_findings(_doc(
           [{"check_id": "focal_face.face_in_frame",
             "kind": "focal_face_advisory",
             "text": "E16_06 face leaves the frame"}]))
       is None)
expect("writer: kind-eligible id with blocking kind blocks",
       sp._validator_advisory_findings(_doc(
           [{**genuine, "kind": "blocking"}])) is None)
expect("writer: advisory kind on a blocking id blocks",
       sp._validator_advisory_findings(_doc(
           [{**genuine,
             "check_id": "validator.claim_value_binding"}]))
       is None)
expect("writer: incomplete beside eligible blocks",
       sp._validator_advisory_findings(_doc(
           [genuine],
           incomplete=[{"check_id": None,
                        "kind": "incomplete",
                        "text": "did not run"}])) is None)
expect("writer: unmapped beside eligible blocks",
       sp._validator_advisory_findings(_doc(
           [genuine], unmapped=["mystery"])) is None)
expect("writer: missing document blocks",
       sp._validator_advisory_findings(None) is None)

# ============================================================
# validator_advisory_covers (B2) + excused_layers
# ============================================================
GENUINE = REAL_STAMPS[0]
BLOCKING = "claim C07 value $58.6M is not bound to the ledger"
SMUGGLED = ("asset file missing on disk: gone "
            "(focal-face audit)")


def record(violations, findings, with_section=True):
    rec = {"layers": {"validator": "FAIL"},
           "advisory": {
               "contract": lc.LEAN_RELEASE_CONTRACT,
               "layers": {"validator":
                          {"findings": findings}}}}
    if with_section:
        rec["validator"] = {"status": "FAIL",
                            "violations": violations}
    return rec


rec = record([GENUINE], [GENUINE])
expect("covers: marking == record violations excuses",
       lc.validator_advisory_covers(
           rec, lc.advisory_marking(rec, "validator"))
       and "validator" in lc.excused_layers(rec))

rec = record([GENUINE, BLOCKING], [GENUINE])
expect("covers: stamped subset of a record carrying an "
       "unstamped blocking violation excuses nothing",
       not lc.validator_advisory_covers(
           rec, lc.advisory_marking(rec, "validator"))
       and "validator" not in lc.excused_layers(rec))

rec = record([SMUGGLED, BLOCKING], [SMUGGLED])
expect("covers: extensionless-filename variant beside a "
       "blocking violation excuses nothing",
       "validator" not in lc.excused_layers(rec))

rec = record([GENUINE, GENUINE], [GENUINE])
expect("covers: duplicate violations need duplicate "
       "findings (multiset, not set)",
       "validator" not in lc.excused_layers(rec))

rec = record([GENUINE], [GENUINE, GENUINE])
expect("covers: findings beyond the record's violations "
       "excuse nothing",
       "validator" not in lc.excused_layers(rec))

rec = record(None, [GENUINE], with_section=False)
expect("covers: legacy record without a validator "
       "section keeps the marking-only excuse",
       "validator" in lc.excused_layers(rec))

rec = record([], [GENUINE])
expect("covers: an empty validator section excuses "
       "nothing",
       "validator" not in lc.excused_layers(rec))

# ============================================================
# Master locator (E15 gap): journal chain + hash search
# ============================================================
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    master = td / "runtime" / "voice" / "Master.Wav"
    master.parent.mkdir(parents=True)
    master.write_bytes(b"RIFF-master-bytes")
    digest = hashlib.sha256(b"RIFF-master-bytes").hexdigest()
    journal = ("\n".join(json.dumps(r) for r in [
        {"take": "r1", "status": "OK",
         "sha256": "b" * 64},
        {"take": "r2", "status": "OK", "sha256": digest},
        {"take": "r2", "status": "ACCEPTED"}])
        + "\n").encode()
    packet = td / "packet"
    packet.mkdir()
    (packet / "other.wav").write_bytes(b"not the master")
    expect("locator: master outside the packet is NOT "
           "found from the packet root alone (the E15 "
           "shape — INCOMPLETE, never a quiet pass)",
           ao.locate_master(journal, [packet]) is None)
    expect("locator: master found via the runtime root, "
           "mixed-case suffix and all",
           ao.locate_master(
               journal, [packet, td / "runtime"]) == master)
    link = td / "linkdir"
    try:
        link.symlink_to(td / "runtime",
                        target_is_directory=True)
        expect("locator: symlinked directory is followed",
               ao.locate_master(journal, [link]) is not None)
    except OSError:
        expect("locator: symlinked directory is followed",
               True, "symlink unsupported here; skipped")
    expect("locator: a journal naming no accepted master "
           "locates nothing",
           ao.locate_master(b"", [td]) is None)

print()
if FAILURES:
    print(f"adversarial_corpus_negative_tests: "
          f"{len(FAILURES)} FAILURE(S): {FAILURES}")
    sys.exit(1)
print("adversarial_corpus_negative_tests: ALL PASS")
