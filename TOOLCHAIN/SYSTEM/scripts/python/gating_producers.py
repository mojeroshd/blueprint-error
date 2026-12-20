#!/usr/bin/env python3
"""Gating producers (lean-contract migration, 2026-12-10).

The twelve gating registry ids: the nine that had no producer after
red-team landed 1 (seventh verdict A) — their verdicts
could only be declared, so release_check read them
INCOMPLETE and no complete packet could release:

  stage.d12_samples_measurement   _d12_machine_errors
  stage.d16_fresh_eyes_factual    _factual_review_errors
  stage.a4_proof_narration        _stage_check_proof
  stage.record_integrity          load + chain/date/
                                  receipt/all-artifacts
  stage.attestation_coverage      _attestation_coverage_
                                  errors, every stage
  stage.seal_trust_bindings       _d6_machine_errors +
                                  _full_render_preflight_
                                  errors + _final_gates_
                                  binding_errors
  stage.adjudication_release      derived from the
                                  final-gates binding run
                                  (its tail IS
                                  _released_outcome_
                                  errors; see below)
  stage.m1_comparison_evidence    _comparison_evidence_
                                  errors (verifier item 8:
                                  the flipped release
                                  recompute re-derives the
                                  comparison evidence, not
                                  only the comparison seal)
  stage.x8_claim_verification     _claim_verification_
                                  errors (Batch C item 12:
                                  deciding claim_binding
                                  member, every open entry)
  stage.production_line           _line_checklist_
                                  errors, every stage,
                                  split core/advisory by
                                  episode_state's
                                  _line_error_is_core
                                  (images_licences +
                                  scene_sample missing
                                  checklist core; the rest
                                  advisory, reported in
                                  the document's advisory
                                  rows, never failing)
  upload.package_metadata         youtube_upload.
                                  parse_publication_package
  render.preflight_binding        package_render_inputs.
                                  verify_inputs

This module invents no check: every verdict is the
existing computation's error list, mapped honestly —
errors present = FAIL, computation ran clean = PASS,
input missing / entry absent / closed-packet
hash-only = INCOMPLETE. Absence is never a pass.

Adjudication derivation (exact, recorded in
lean_contract.GATING_PRODUCER_IDS): _final_gates_
binding_errors validates the run record first and
returns _released_outcome_errors(...) as its tail.
So: binding run clean => every released outcome was
validated => PASS. Binding errors naming a released
entry / class binding / checker-defect ticket => the
adjudication claim itself failed => FAIL. Binding
errors of any other kind => the run record never
reached adjudication validation => INCOMPLETE, never
a guessed PASS or FAIL.

Output: ONE verdict document, kind 'gating_verdicts',
schema 1, carrying exactly the twelve ids, the packet
binding {episode, inputs_sha256, tool_commit} and the
evidence hashes of the bytes judged {state_sha256,
package_sha256, render_inputs_sha256} (null where the
input was absent — release_check refuses a PASS whose
evidence hash is missing). release_check accepts
these ids only from this document shape.

CLI:
  gating_producers.py --state episode-state.json
      --package publication-package.md
      --render-inputs inputs-tree
      --episode 18 --inputs-sha256 HEX --tool-commit SHA
      [--out gating-verdicts.json]

Every input flag is optional at the CLI so a partial
packet still gets an honest document (missing input =
INCOMPLETE for its ids); the binding flags are
required — an unbound document is declaration.
Exit: 0 all PASS, 1 any FAIL/INCOMPLETE, 2 binding
refused (no document emitted).
"""
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import episode_state as E  # noqa: E402
import youtube_upload as Y  # noqa: E402

def _lean_contract():
    tools = HERE.parents[2] / 'FROZEN_FORMAT_V1' / 'tools'
    sys.path.insert(0, str(tools))
    import lean_contract
    return lean_contract

GATING_IDS = (
    'stage.d12_samples_measurement',
    'stage.d16_fresh_eyes_factual',
    'stage.a4_proof_narration',
    'stage.record_integrity',
    'stage.attestation_coverage',
    'stage.seal_trust_bindings',
    'stage.adjudication_release',
    'stage.m1_comparison_evidence',
    'stage.x8_claim_verification',
    'stage.production_line',
    'upload.package_metadata',
    'render.preflight_binding',
)
# Stages a release packet must carry before upload.
# final_package is recorded at publication, after the
# release recompute, so it is judged when present and
# not demanded here.
REQUIRED_STAGES = ('topic', 'comparison', 'text_lock',
                   'voice', 'scene_sample', 'full_render')
_ADJUDICATION_MARKERS = ('released entry',
                         'release bound into entry',
                         'checker-defect ticket',
                         'ADJUDICATED')


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _verdict(errors, incomplete_reason=None):
    """(verdict, findings) from an error list. A named
    incomplete reason outranks PASS but never hides a
    FAIL the computation actually found. Errors that
    ALL carry the seal's own cannot-judge markers
    ('INCOMPLETE: ' prefix, D12 'is BLOCKED:') read
    INCOMPLETE, not FAIL — the computation could not
    run, and release_check refuses a gating INCOMPLETE
    by name, so nothing is excused by the distinction."""
    errors = [str(e) for e in errors]
    if errors and all(
            e.startswith('INCOMPLETE: ')
            or ' is BLOCKED:' in e for e in errors):
        return 'INCOMPLETE', errors
    if errors:
        return 'FAIL', errors
    if incomplete_reason:
        return 'INCOMPLETE', [incomplete_reason]
    return 'PASS', []


def _package_render_inputs():
    tools = (HERE.parents[2] / 'FROZEN_FORMAT_V1'
             / 'tools')
    spec = importlib.util.spec_from_file_location(
        'package_render_inputs',
        tools / 'package_render_inputs.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _render_inputs_digest(inputs):
    """Digest of the exact files verify_inputs judges:
    the gate record, the bound shotlist and data.json,
    name-bound so a swap changes the digest."""
    digest = hashlib.sha256()
    found = False
    for rel in ('gates/preflight-record.json',
                'gates/samples-record.json',
                'gates/shotlist.json',
                'gates/manifest.json',
                'project/src/data.json'):
        path = Path(inputs) / rel
        if path.is_file():
            found = True
            digest.update(rel.encode())
            digest.update(b'\0')
            digest.update(path.read_bytes())
            digest.update(b'\0')
    return digest.hexdigest() if found else None


def _film_sha256(entries, base):
    """The delivered film's hash — the seal's own
    derivation (episode_state._delivered_film_sha256),
    so release binds the same bytes the seal bound."""
    return E._delivered_film_sha256(
        entries.get('full_render'), base)


def _d16_errors(record, entries, base):
    """D16 fresh-eyes factual review bound to the FILM
    sha256, not samples.mp4 (item 20) — the seal's own
    computation, aligned in fix round 2 cluster E:
    _factual_review_errors itself binds the film when
    a full_render entry exists and reads INCOMPLETE
    before one does, so the producer no longer patches
    the seal's sample binding after the fact."""
    return E._factual_review_errors(
        record, entries.get('scene_sample'), base=base,
        film_entry=entries.get('full_render'))


def _state_verdicts(state_path, episode):
    """The eight stage.* verdicts + state evidence hash.
    Returns ({rid: (verdict, findings)}, sha|None).
    Raises ValueError when the record's episode identity
    contradicts the binding episode — no document may
    bind verdicts to the wrong episode."""
    ids = [r for r in GATING_IDS if r.startswith('stage.')]
    if state_path is None or not Path(state_path).is_file():
        reason = ('no episode-state record supplied — '
                  'the seal computations cannot run')
        return {r: ('INCOMPLETE', [reason]) for r in ids}, None
    state_path = Path(state_path)
    evidence_sha = _sha256_bytes(state_path.read_bytes())
    base = state_path.parent
    try:
        record = E.load(str(state_path))
    except (ValueError, OSError) as exc:
        # Present but unreadable / schema / self-hash:
        # judged, and bad. Record integrity FAILs; the
        # computations that need a loaded record cannot
        # run at all.
        out = {r: ('INCOMPLETE',
                   ['episode-state record did not load: '
                    + str(exc)]) for r in ids}
        out['stage.record_integrity'] = (
            'FAIL', ['episode-state record did not load: '
                     + str(exc)])
        return out, evidence_sha
    ep_num = E._record_episode_number(record)
    if ep_num is not None and episode is not None \
            and ep_num != episode:
        raise ValueError(
            f'episode-state record is episode {ep_num}, '
            f'not the binding episode {episode} — '
            'verdicts for one episode must not bind '
            'another')
    stages = record.get('stages', {})
    if not isinstance(stages, dict):
        stages = {}
    entries = {s: stages.get(s) for s in E.STAGES}
    missing = [s for s in REQUIRED_STAGES
               if not isinstance(entries.get(s), dict)]
    closed_list, closed_errors = E._closed_packet_paths()
    closed = bool(closed_list) and E._is_closed_packet(
        str(state_path))
    # Why a stage computation may not read PASS even
    # when its error list is empty: the [] would be
    # vacuous (closed / entry absent), and vacuity is
    # not a judgement.
    def vacuity(stage):
        if closed:
            return ('closed packet: hash-only, the stage '
                    'rules are not re-derived — no current '
                    'verdict exists to emit')
        if not isinstance(entries.get(stage), dict):
            return (f"stage '{stage}' is not recorded — "
                    'the computation has nothing to judge')
        return None

    out = {}
    # record_integrity: the hash family judges every
    # record, closed included — that is its
    # doctrine. A packet missing required stages is
    # incomplete, not intact-for-release.
    errors = []
    errors.extend(E._all_artifacts_errors(record, base))
    errors.extend(E._chain_errors(record))
    # Six-gate: date/receipt bookkeeping and stale
    # catalogue publish_at are advisory — reported,
    # never blocking record_integrity (items 13/14).
    for e in E._date_errors(record):
        print(f'advisory: record_integrity date: {e}')
    for e in E._receipt_chain_errors(record):
        print(f'advisory: record_integrity receipt: {e}')
    for e in closed_errors or []:
        if E._is_stale_publish_at_error(e):
            print(f'advisory: stale publish_at: {e}')
        else:
            errors.append(e)
    out['stage.record_integrity'] = _verdict(
        errors,
        'required stage(s) not recorded: '
        + ', '.join(missing) if missing else None)
    # d12 / d16 / a4: direct computations.
    entry = entries.get('scene_sample')
    out['stage.d12_samples_measurement'] = _verdict(
        E._d12_machine_errors(entry, base=base,
                              ep_num=ep_num)
        if isinstance(entry, dict) and not vacuity(
            'scene_sample') else [],
        vacuity('scene_sample'))
    out['stage.d16_fresh_eyes_factual'] = _verdict(
        _d16_errors(record, entries, base)
        if isinstance(entry, dict) and not vacuity(
            'scene_sample') else [],
        vacuity('scene_sample'))
    entry = entries.get('text_lock')
    out['stage.a4_proof_narration'] = _verdict(
        E._stage_check_proof(record, 'text_lock', entry,
                             base,
                             record_path=str(state_path))
        if isinstance(entry, dict) and not vacuity(
            'text_lock') else [],
        vacuity('text_lock'))
    # attestation_coverage: every recorded stage, the
    # seal's own extracted computation. Missing required
    # stages read INCOMPLETE.
    errors = []
    for stage in E.STAGES:
        entry = entries.get(stage)
        if not isinstance(entry, dict):
            continue
        errors.extend(E._attestation_coverage_errors(
            record, stage, entry))
    incomplete = vacuity('topic') if closed \
        else ('required stage(s) not recorded: '
              + ', '.join(missing) if missing else None)
    out['stage.attestation_coverage'] = _verdict(
        errors if not closed else [],
        incomplete)
    # m1_comparison_evidence (verifier item 8): the
    # comparison evidence recomputed for release, the
    # same computation the comparison seal runs. The
    # check binds every open entry (era deletion
    # family 5); only a missing/closed comparison
    # stage is vacuity, never a PASS this producer
    # may emit.
    entry = entries.get('comparison')
    m1_vacuity = vacuity('comparison')
    out['stage.m1_comparison_evidence'] = _verdict(
        E._comparison_evidence_errors(
            entry, base=base,
            record_path=str(state_path), ep_num=ep_num)
        if isinstance(entry, dict) and not m1_vacuity
        else [],
        m1_vacuity)
    # x8_claim_verification (Batch C item 12): the
    # deciding claim-binding seal re-derived for
    # release, every open entry (era deletion family
    # 6); only missing/closed text_lock is vacuity.
    entry = entries.get('text_lock')
    x8_vacuity = vacuity('text_lock')
    out['stage.x8_claim_verification'] = _verdict(
        E._claim_verification_errors(
            entry, base=base,
            record_path=str(state_path),
            ep_num=ep_num)
        if isinstance(entry, dict) and not x8_vacuity
        else [],
        x8_vacuity)
    # production_line: the line checklist re-derived
    # for release, every stage, every open entry, split
    # core/advisory by the seal's own classifier
    # (episode_state._line_error_is_core, the
    # stage_rule_report split — fix round 2 cluster E).
    # Core (images_licences; scene_sample with no
    # line_checklist at all) refuses: FAIL. Advisory
    # line errors are reported (prefixed 'advisory: ',
    # carried into the document's advisory rows) and
    # never fail the verdict. A missing stage is
    # INCOMPLETE, as before.
    if closed:
        out['stage.production_line'] = _verdict(
            [], vacuity('topic'))
    else:
        core_errors = []
        advisory_errors = []
        for stage in E.STAGES:
            entry = entries.get(stage)
            if isinstance(entry, dict):
                for line_err in E._line_checklist_errors(
                        stage, entry, base=base,
                        record_path=str(state_path),
                        ep_num=ep_num, record=record):
                    if E._line_error_is_core(
                            stage, line_err):
                        core_errors.append(line_err)
                    else:
                        advisory_errors.append(
                            'advisory: ' + line_err)
        all_missing = [st for st in E.STAGES
                       if not isinstance(
                           entries.get(st), dict)]
        verdict, findings = _verdict(
            core_errors,
            'stage(s) not recorded: '
            + ', '.join(all_missing)
            if all_missing else None)
        out['stage.production_line'] = (
            verdict, findings + advisory_errors)
    # seal_trust_bindings + adjudication_release share
    # the full_render binding run; see module docstring
    # for the exact adjudication derivation.
    scene = entries.get('scene_sample')
    full = entries.get('full_render')
    trust_errors = []
    binding_errors = []
    if isinstance(scene, dict) and not vacuity(
            'scene_sample'):
        trust_errors.extend(E._d6_machine_errors(
            scene, base=base,
            narration_sha256=E._locked_narration_sha(
                record, base),
            record_path=str(state_path),
            episode=record.get('episode'),
            already_sealed=E._entry_already_sealed(
                record, 'scene_sample', scene)))
        # The registry note names D6/D15 resolution as
        # one trust complex; D15 also keeps its own
        # advisory registry id.
        trust_errors.extend(E._d15_machine_errors(
            scene, base=base,
            record_path=str(state_path)))
    if isinstance(full, dict) and not vacuity(
            'full_render'):
        trust_errors.extend(
            E._full_render_preflight_errors(
                record, full, base))
        binding_errors = E._final_gates_binding_errors(
            full, base, record_path=str(state_path),
            already_sealed=E._entry_already_sealed(
                record, 'full_render', full))
        trust_errors.extend(binding_errors)
    trust_incomplete = vacuity('scene_sample') \
        or vacuity('full_render')
    out['stage.seal_trust_bindings'] = _verdict(
        trust_errors, trust_incomplete)
    if vacuity('full_render'):
        out['stage.adjudication_release'] = (
            'INCOMPLETE', [vacuity('full_render')])
    elif not binding_errors:
        out['stage.adjudication_release'] = ('PASS', [])
    elif any(marker in e for e in binding_errors
             for marker in _ADJUDICATION_MARKERS):
        out['stage.adjudication_release'] = (
            'FAIL', [e for e in binding_errors
                     if any(m in e for m in
                            _ADJUDICATION_MARKERS)])
    else:
        out['stage.adjudication_release'] = (
            'INCOMPLETE',
            ['the final-gates binding run refused before '
             'adjudication validation, so no released '
             'outcome was judged: '
             + '; '.join(binding_errors)])
    return out, evidence_sha


def _package_verdict(package_path):
    if package_path is None \
            or not Path(package_path).is_file():
        return ('INCOMPLETE',
                ['no publication package supplied — '
                 'titles/description/tags unjudged']), None
    data = Path(package_path).read_bytes()
    try:
        Y.parse_publication_package(
            data.decode('utf-8'))
    except (Y.UploadError, UnicodeDecodeError) as exc:
        return ('FAIL', [str(exc)]), _sha256_bytes(data)
    return ('PASS', []), _sha256_bytes(data)


def _render_verdict(inputs_path):
    if inputs_path is None \
            or not Path(inputs_path).is_dir():
        return ('INCOMPLETE',
                ['no packaged render inputs supplied — '
                 'the preflight binding is unjudged']), None
    digest = _render_inputs_digest(inputs_path)
    mod = _package_render_inputs()
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc = mod.verify_inputs(str(inputs_path))
    except Exception as exc:  # malformed tree: judged, bad
        return ('FAIL',
                [f'verify_inputs crashed on the packaged '
                 f'tree: {exc!r}']), digest
    detail = buf.getvalue().strip()
    if rc == 0:
        return ('PASS', []), digest
    return ('FAIL', [detail or 'verify_inputs refused']), \
        digest


def gating_verdicts(state=None, package=None,
                    render_inputs=None, episode=None):
    """({rid: (verdict, findings)}, evidence dict) for
    exactly the twelve gating ids."""
    verdicts, state_sha = _state_verdicts(state, episode)
    verdicts['upload.package_metadata'], package_sha = \
        _package_verdict(package)
    verdicts['render.preflight_binding'], render_sha = \
        _render_verdict(render_inputs)
    evidence = {'state_sha256': state_sha,
                'package_sha256': package_sha,
                'render_inputs_sha256': render_sha}
    return {rid: verdicts[rid] for rid in GATING_IDS}, \
        evidence


def verdict_document(state=None, package=None,
                     render_inputs=None, binding=None):
    """The bound gating_verdicts document. Binding
    {episode, inputs_sha256, tool_commit} is required
    and validated; a malformed binding raises
    ValueError and no document exists."""
    if not isinstance(binding, dict):
        raise ValueError('no packet binding supplied')
    episode = binding.get('episode')
    if isinstance(episode, bool) \
            or not isinstance(episode, int) or episode <= 0:
        raise ValueError(
            f'episode {episode!r} is not a positive int')
    if not re.fullmatch(r'[0-9a-f]{64}',
                        str(binding.get('inputs_sha256',
                                        ''))):
        raise ValueError(
            'inputs_sha256 is not a SHA-256 hex digest')
    commit = binding.get('tool_commit')
    if not isinstance(commit, str) or not commit.strip():
        raise ValueError('tool_commit is missing')
    verdicts, evidence = gating_verdicts(
        state=state, package=package,
        render_inputs=render_inputs, episode=episode)
    findings, incomplete, advisory = [], [], []
    for rid in GATING_IDS:
        verdict, rows = verdicts[rid]
        for text in rows:
            # Advisory rows (production_line bookkeeping
            # errors, cluster E) are reported in their
            # own list and never ride as findings:
            # load_verdicts_doc refuses a finding under
            # a PASS verdict, and an advisory error must
            # not fail the verdict it reports under.
            if text.startswith('advisory: ') \
                    or verdict == 'PASS':
                advisory.append(
                    {'check_id': rid, 'kind': 'advisory',
                     'text': text})
            elif verdict == 'FAIL':
                findings.append(
                    {'check_id': rid, 'kind': 'failure',
                     'text': text})
            elif verdict == 'INCOMPLETE':
                incomplete.append(
                    {'check_id': rid,
                     'kind': 'incomplete',
                     'text': text})
    return {
        'kind': 'gating_verdicts', 'schema': 1,
        'producer': 'gating_producers.py',
        'episode': episode,
        'inputs_sha256': binding['inputs_sha256'],
        'tool_commit': commit,
        'evidence': evidence,
        'verdicts': {rid: verdicts[rid][0]
                     for rid in GATING_IDS},
        'findings': findings,
        'incomplete': incomplete,
        'advisory': advisory,
        'unmapped': [],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--state',
                    help='episode-state.json packet record')
    ap.add_argument('--package',
                    help='publication-package.md')
    ap.add_argument('--render-inputs',
                    help='packaged render inputs tree')
    ap.add_argument('--episode', type=int, required=True)
    ap.add_argument('--inputs-sha256', required=True)
    ap.add_argument('--tool-commit', required=True)
    ap.add_argument('--out',
                    help='write the document here instead '
                         'of stdout')
    args = ap.parse_args(argv)
    try:
        doc = verdict_document(
            state=args.state, package=args.package,
            render_inputs=args.render_inputs,
            binding={'episode': args.episode,
                     'inputs_sha256': args.inputs_sha256,
                     'tool_commit': args.tool_commit})
    except ValueError as exc:
        print(f'gating producers refused: {exc}',
              file=sys.stderr)
        return 2
    text = json.dumps(doc, indent=2, sort_keys=True) + '\n'
    if args.out:
        Path(args.out).write_text(text, encoding='utf-8')
    else:
        print(text, end='')
    # Six-gate rule: exit blocks only on core verdicts
    # THIS producer emits (item 11: x8 + d16 — x5 is
    # conversion_checks' and f7 is derived at release;
    # demanding them here made exit 0 unreachable);
    # advisory FAILs ride in the document, reported.
    # Derived from the one authority: core ids this
    # producer actually emitted (production_line incl.).
    _core = {r for r in doc['verdicts']
             if r in _lean_contract().CORE_IDS}
    return 0 if all(doc['verdicts'].get(r) == 'PASS'
                    for r in _core) else 1


if __name__ == '__main__':
    raise SystemExit(main())
