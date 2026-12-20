#!/usr/bin/env python3
"""verify-and-sign-run-record — the local bridge for
remote run records (programme item (b); synthesis
Addendum 3 / A9.2).

WHY THIS EXISTS. Render environments (the Boxes.dev
box, GitHub Actions) hold no HMAC seal key, so
render_chunks writes their run records UNSIGNED, and
the episode seal refuses unsigned records with no
unkeyed fallback. Until this bridge, that made the
sealed publication route unusable end to end: every
episode's record was signed (or its absence worked
around) by hand. The bridge is the one local command
that closes the gap:

  verify-and-sign-run-record --run-record RECORD
      --film FINAL.mp4 --packet PACKET_DIR
      [--episode-record EPISODE_STATE.json]

It verifies the remote record LOCALLY, against the
actual film, and only then signs it with the local
seal key. The verification is the seal's own, reused
from episode_state (never re-implemented here, so the
bridge cannot drift from the seal):

  1. an already-signed record is refused (nothing to
     bridge); a signature that does not verify is
     refused (the record was rewritten after signing);
  2. the record must be the recorder's shape
     (episode_state._run_record_errors);
  3. the film's SHA-256 must equal the final_gates
     entry's bound file hash — a tampered or swapped
     film refuses, by name;
  4. exactly one final_gates:final entry, outcome PASS
     (final_gates is unreleasable — a failing final
     gate refuses, it is never released here);
  5. no CORE sibling gate outcome in a blocking state
     (six-gate sibling filter: final_gates +
     check_render core sections B/C/F/G/H/I/J/K/None block;
     advisory siblings — join_proof, assembly,
     determinism, non-core check_render sections — are
     reported in the lines and never block signing);
     core ADJUDICATED siblings block like FAIL (item
     22); core released_by_ruling siblings must pass
     the seal's own released-outcome validation
     (_released_outcome_errors, with the episode
     record's path for the register binding — required
     when such core entries exist);
  6. the checker-identity entry binds the canonical
     check_render.py as it stands NOW and the film
     hash; the band-off reference map, when bound (or
     when highlight verdicts exist), resolves in the
     packet by hash;
  7. the final_gates entry's spec hash equals the
     in-force deliverable spec's hash;
  8. the bound preflight record is present in the
     packet by hash, its self-hash verifies, and it
     declares no FAIL verdict of its own;
  9. the film hash names a file present in the packet
     by hash (the seal's deliverable-presence rule).

Only when every check passes is the record signed —
in place, with render_chunks' own write discipline
(seal_key.sign_record, then the canonical bytes).
Every refusal names its reason and exits non-zero;
nothing is written on a refusal.
"""
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import episode_state as E  # noqa: E402


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _check_id_section(entry):
    """Section named by a check_render check_id
    (<section>:<shot>:<metric> or
    check_render:<section>:...), else None."""
    check_id = entry.get("check_id") \
        if isinstance(entry, dict) else None
    parts = (check_id.split(":")
             if isinstance(check_id, str) else [])
    if parts and len(parts[0]) == 1 \
            and parts[0].isalpha() and parts[0].isupper():
        return parts[0]
    if len(parts) > 1 and parts[0] == "check_render" \
            and len(parts[1]) == 1 \
            and parts[1].isalpha() \
            and parts[1].isupper():
        return parts[1]
    return None


def _sibling_outcome_is_core(entry):
    """Round 3 #22: explicit section vs check_id
    section disagreement is CORE (refuse) — trusting
    the explicit field alone let a core B failure
    labelled section A sign as advisory. Agreement
    (or one side absent) defers to the seal's own
    predicate."""
    if isinstance(entry, dict) \
            and entry.get("gate") == "check_render":
        explicit = entry.get("section")
        explicit = (explicit.strip().upper()
                    if isinstance(explicit, str)
                    and explicit.strip() else None)
        derived = _check_id_section(entry)
        if explicit is not None and derived is not None \
                and explicit != derived:
            return True
    return E._sibling_outcome_is_core(entry)


def verify_and_sign(run_record_path, film_path, packet,
                    episode_record_path=None):
    """Returns (ok, lines): the verification report.
    On ok=True the record on disk has been signed."""
    lines = []

    def refuse(reason):
        lines.append("REFUSED: " + reason)
        return False, lines

    run_record_path = Path(run_record_path)
    film_path = Path(film_path)
    packet = Path(packet)
    try:
        packet_root = packet.resolve()
        record_resolved = run_record_path.resolve()
    except OSError as exc:
        return refuse(f"a path cannot be resolved ({exc})")
    if not record_resolved.is_relative_to(packet_root):
        return refuse(
            "the run record is not inside the packet — "
            "the bridge signs one episode's packet record, "
            "bound to that packet's files")
    try:
        record = json.loads(
            run_record_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return refuse(f"the run record cannot be read "
                      f"({exc})")
    if not isinstance(record, dict):
        return refuse("the run record is not a JSON object")
    if not film_path.is_file():
        return refuse(f"the film {film_path} does not exist")

    seal_key = E._seal_key()
    if seal_key.load_key() is None:
        return refuse(
            "no seal HMAC key is available at "
            + str(seal_key.key_path()) + " — the bridge "
            "signs locally or not at all")

    # 1 — signature state: unsigned is the bridge's input;
    # signed-and-valid means there is nothing to bridge;
    # signed-and-invalid means the record was rewritten
    # after signing.
    if seal_key.FIELD in record:
        ok, why = seal_key.verify_record(record)
        if ok:
            return refuse(
                "the record is already signed and the "
                "signature verifies — there is nothing to "
                "bridge")
        return refuse(
            "the record carries a signature that does "
            f"not verify — {why}; a record rewritten "
            "after signing is never re-signed over")

    # 2 — the recorder's shape.
    shape = E._run_record_errors(record)
    if shape:
        return refuse("the record is not the recorder's "
                      "shape: " + "; ".join(shape))
    lines.append("shape: the record is the recorder's "
                 "shape (gate_outcomes + phases)")

    # 3/4 — the final_gates entry and the film hash.
    outcomes = record.get("gate_outcomes", [])
    fg = [e for e in outcomes if isinstance(e, dict)
          and e.get("gate") == "final_gates"
          and e.get("check_id") == "final_gates:final"]
    if len(fg) != 1:
        return refuse(
            f"the record carries {len(fg)} "
            "final_gates:final entries, not exactly one — "
            "the film hash a signature must bind cannot "
            "be read from it")
    fg = fg[0]
    want = fg.get("file_sha256")
    if not isinstance(want, str) \
            or len(want) != 64 \
            or any(c not in "0123456789abcdef"
                   for c in want):
        return refuse(
            "the final_gates entry binds no SHA-256 film "
            "hash — there is nothing verifiable to sign")
    film_sha = _sha256_file(film_path)
    if film_sha != want:
        return refuse(
            f"film hash mismatch: the film hashes to "
            f"{film_sha[:16]}…, the record's final_gates "
            f"entry binds {want[:16]}… — a tampered or "
            "swapped film is never signed for")
    lines.append(f"film: SHA-256 {film_sha[:16]}… matches "
                 "the final_gates binding")
    if fg.get("outcome") != "PASS":
        return refuse(
            f"the final_gates outcome is "
            f"{fg.get('outcome')!r}, not PASS — the "
            "deliverable gate's verdict travels with the "
            "signature, and final_gates can never be "
            "released by ruling")

    # 5 — siblings: no CORE outcome blocking; advisory
    # siblings are reported, never blocking (six-gate
    # sibling filter, the seal's own predicate); core
    # released entries pass the seal's own validation.
    for e in outcomes:
        if e is not fg and isinstance(e, dict) \
                and e.get("outcome") \
                in E._RUN_BLOCKING_OUTCOMES \
                and not _sibling_outcome_is_core(e):
            lines.append(
                "advisory: sibling "
                f"{e.get('gate')}:{e.get('check_id')}"
                f"={e.get('outcome')} (non-core gate "
                "outcome, reported only)")
    blocking = [e for e in outcomes if e is not fg
                and isinstance(e, dict)
                and e.get("outcome")
                in E._RUN_BLOCKING_OUTCOMES
                and _sibling_outcome_is_core(e)]
    if blocking:
        named = ", ".join(
            f"{e.get('gate')}:{e.get('check_id')}"
            f"={e.get('outcome')}" for e in blocking)
        return refuse(
            "core gate outcomes in a blocking state stand "
            f"beside the final_gates PASS ({named}) — a "
            "failing core gate outcome is never signed "
            "over")
    released = [e for e in outcomes if isinstance(e, dict)
                and e.get("outcome") in (
                    "released_by_ruling", "ADJUDICATED")
                and _sibling_outcome_is_core(e)]
    for e in outcomes:
        if isinstance(e, dict) and e.get("outcome") in (
                "released_by_ruling", "ADJUDICATED") \
                and not _sibling_outcome_is_core(e):
            lines.append(
                "advisory: released sibling "
                f"{e.get('gate')}:{e.get('check_id')}"
                f"={e.get('outcome')} (non-core gate "
                "outcome, reported only)")
    if released:
        if episode_record_path is None:
            return refuse(
                "the record carries released gate "
                "outcomes, whose register binding names "
                "the episode record — pass "
                "--episode-record so the releases can be "
                "verified, not trusted")
        rel_errors = E._released_outcome_errors(
            record, packet, want,
            {"date": date.today().isoformat()},
            Path(episode_record_path),
            run_sha256=_sha256_file(run_record_path))
        if rel_errors:
            return refuse(
                "the released gate outcomes do not "
                "verify: " + "; ".join(rel_errors))
        lines.append(
            f"gate outcomes: {len(released)} released "
            "entr(ies) verified through the seal's own "
            "released-outcome validation")
    lines.append("gate outcomes: no blocking core "
                 "sibling outcomes")

    # 6 — checker identity + band-off map (fix 9/12).
    cr_entries = [e for e in outcomes
                  if isinstance(e, dict)
                  and e.get("gate") == "check_render"]
    if not cr_entries:
        return refuse(
            "the record carries no check_render gate "
            "entry — check_render did not run on this "
            "film, and an unchecked film is not signed "
            "for (v2.12 item 6 hardening, fix 9)")
    identity = [e for e in cr_entries
                if e.get("check_id") == "check_render:checker"]
    if len(identity) != 1:
        return refuse(
            f"the record carries {len(identity)} "
            "check_render checker-identity entries, not "
            "exactly one — the checker that ran is not "
            "bound (fix 9)")
    identity = identity[0]
    try:
        canon_checker_sha = hashlib.sha256(
            (E._frozen_tools_dir()
             / "check_render.py").read_bytes()).hexdigest()
    except OSError:
        canon_checker_sha = None
    if canon_checker_sha is None \
            or identity.get("checker_sha256") \
            != canon_checker_sha:
        return refuse(
            "the checker-identity entry does not bind "
            "the canonical check_render.py as it stands "
            "now (fix 9)")
    if identity.get("film_sha256") != want:
        return refuse(
            "the checker-identity entry binds a "
            "different film hash — check_render did not "
            "judge this film (fix 9)")
    bo_sha = identity.get("band_off_sha256")
    has_highlight = any(
        isinstance(e, dict)
        and e.get("gate") == "check_render"
        and isinstance(e.get("check_id"), str)
        and e["check_id"].rsplit(":", 1)[-1] == "highlight"
        for e in outcomes)
    # Round 3 O4: section D is subordinate; band-off
    # map absence/mismatch is advisory, never refusal.
    bo_resolved = isinstance(bo_sha, str) and \
        E._find_packet_file_by_hash(packet, bo_sha) \
        is not None
    if bo_sha is not None:
        if not bo_resolved:
            lines.append("advisory: band-off reference "
                         "map not in packet (non-core "
                         "section D)")
    elif has_highlight:
        lines.append("advisory: highlight verdicts "
                     "carry no band-off reference map "
                     "(non-core section D)")
    lines.append("checker identity: canonical "
                 "check_render bound to this film"
                 + ("; band-off map resolves in the packet"
                    if bo_resolved else ""))

    # 7 — the spec binding.
    in_force = E._in_force_spec_sha256()
    if in_force is None \
            or fg.get("spec_sha256") != in_force:
        return refuse(
            "the final_gates entry names spec_sha256 "
            f"{str(fg.get('spec_sha256'))[:16]}…, not "
            "the in-force deliverable spec "
            f"({str(in_force)[:16]}…) — the gate must "
            "have judged against the spec in force")
    lines.append("spec: the final_gates entry binds the "
                 "in-force deliverable spec")

    # 8 — the preflight binding.
    pf_sha = fg.get("preflight_sha256")
    if isinstance(pf_sha, str) and pf_sha:
        pf_path = E._find_packet_file_by_hash(packet,
                                              pf_sha)
        if pf_path is None:
            return refuse(
                "the final_gates entry binds a preflight "
                f"record ({pf_sha[:16]}…) that is not "
                "present in the packet by hash — a "
                "mismatched preflight binding is never "
                "signed for")
        try:
            pf_doc = json.loads(pf_path.read_bytes())
        except ValueError:
            pf_doc = None
        if not isinstance(pf_doc, dict):
            return refuse(
                "the bound preflight record is not "
                "readable JSON in the packet")
        if not E._preflight_self_hash_ok(pf_doc):
            return refuse(
                "the bound preflight record's self-hash "
                "does not verify — the record the render "
                "consumed is not the record in the packet")
        pf_problems = E._bound_preflight_verdict_errors(
            pf_doc)
        if pf_problems:
            return refuse(
                "the preflight record the render consumed "
                "reports failure (" + "; ".join(pf_problems)
                + ") — a FAIL preflight cannot underlie a "
                "signed render")
        lines.append("preflight: the bound record is "
                     "present by hash, self-verifies, and "
                     "declares no FAIL verdict")

    # 9 — the deliverable itself is in the packet.
    if E._find_packet_file_by_hash(packet, want) is None:
        return refuse(
            "the film hash names no file present in the "
            "packet — the signature must bind a "
            "deliverable that exists in the packet")

    # Sign — render_chunks' own write discipline.
    seal_key.sign_record(record)
    run_record_path.write_bytes(
        (json.dumps(record, indent=1) + "\n").encode(
            "utf-8"))
    ok, why = seal_key.verify_record(record)
    if not ok:  # cannot happen with a loaded key; fail loud
        return refuse(f"the signed record does not "
                      f"verify ({why})")
    lines.append("SIGNED: the record now carries the "
                 "local seal signature and verifies")
    return True, lines


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(
        prog="verify-and-sign-run-record",
        description="Verify a remote (unsigned) run "
                    "record against its film locally and "
                    "sign it with the local seal key.")
    ap.add_argument("--run-record", required=True)
    ap.add_argument("--film", required=True)
    ap.add_argument("--packet", required=True)
    ap.add_argument("--episode-record",
                    help="the episode-state.json the "
                         "register rows name — required "
                         "when the record carries released "
                         "gate outcomes")
    args = ap.parse_args(argv)
    ok, lines = verify_and_sign(
        args.run_record, args.film, args.packet,
        args.episode_record)
    for line in lines:
        print(line)
    if not ok:
        return 1
    print("verify-and-sign: the run record is signed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
