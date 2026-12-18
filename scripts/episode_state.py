#!/usr/bin/env python3
"""Episode state record CLI (owner decision, 2026-11-19).

Usage:
  episode_state.py record STATE STAGE ARTIFACT --by WHO [--date YYYY-MM-DD]
      [--synthesis-requests N] [--repair-requests N] [--repair-log REF]
      [--tts-journal FILE] [--narration-alignment FILE]
      [--listening-record FILE]
      [--attestations FILE] [--cold-review FILE] [--stills-review FILE]
      [--factual-review FILE] [--demand-evidence FILE]
      [--comparison-evidence FILE] [--claim-verification FILE]
      [--line-checklist FILE]
      [--byte-source FILE] [--evidence FILE] [--preflight FILE]
      [--backfill-register ROW] [--library-version TAG]
  episode_state.py verify STATE TRANSITION   (comparison|text_lock|voice|scene_sample|full_render|final_package)
  episode_state.py check STATE STAGE         (any stage; hard rules, docs/STAGE_RULES.md)
  episode_state.py status STATE
Core logic: TOOLCHAIN/SYSTEM/scripts/python/episode_state.py.

On a rules-bound record (created by this tooling), `record` fails
closed unless the stage's hard rules are satisfied: the voice
stage requires --synthesis-requests (the planned main takes:
2 planned parts from Episode 20, 1 legacy whole take
before E20 — up to 10 attempts per part, then rotate to
the next Gemini key; rule [K06]) and
--repair-requests (whole-part regenerations for
proven defects, counted separately from the cap; when above 0,
--repair-log must reference the repair log). Zero
attestation rules block (era deletion, 2026-12-11):
--attestations accepts only an empty JSON list; any
attestation line is refused. --tts-journal takes the TTS adapter's machine-written
journal file: the voice entry binds it as checks.tts_journal
{artifact, sha256} (the path is stored as given and resolved
relative to the record, like --preflight's binding), and the
gate validates the journal's contents against the recorded
counts (V1; the lab's F-VOICE-1: without this flag the
documented CLI path could not seal a voice stage at all).
--narration-alignment takes the sealed narration alignment
artifact (narration-alignment/1, built by
narration_alignment.py from the locked narration and the
ASR stream): the voice entry binds it as
checks.narration_alignment {artifact, sha256}, and the gate
verifies the artifact's internal consistency and its
narration linkage against the record's text_lock binding
(v2.11, Class F; required for every open voice entry).
A full_render stage additionally requires --cold-review, a JSON file holding the entry's
cold_review record {file_sha256, routes, triage_ref} (owner
decision, 2026-11-22; rules D13/F7); the triage_ref must
resolve to a real structured triage file and the record also
stores its SHA-256 as triage_sha256. A full_render stage additionally requires --stills-review, a JSON file holding the entry's
stills_review record {pack_ref, pack_sha256, routes,
triage_ref, muted_probe} (owner decision, 2026-11-23; rules
D14/F8): the cold review of the assembled stills pack that
ran before the video render, its pack hash bound to the pack
file and its muted-viewer probe carrying one reading per
key-frame question. The sample-stage web review is
REMOVED (programme item (m)): a scene_sample entry
refuses --cold-review and --stills-review outright — its
review is the deterministic
pre-cut checks, the D16 factual pass and the owner's viewing
of the finished film; web review is kept for the final film
only (F7/F8).
A scene_sample stage additionally requires --factual-review,
a JSON file holding the entry's factual_review record
{file_sha256, routes, triage_ref} (root-fix batch 2, 2026-12-04;
rule D16): the fresh-eyes factual viewer pass, hash-bound with
the triage-resolution mechanism (era deletion family 4:
every open entry).
Every open topic stage additionally requires
--demand-evidence, a JSON file holding the entry's
demand_evidence record {query, autocomplete, trends, outlier}
— each artifact {artifact, sha256} binding the dated, typed
Gate-1 script output for the exact target query (rule T6;
era deletion family 6), or an exceptions-register row
waiving T6 for the record. Every open comparison stage
requires --comparison-evidence {competitors: [...]} (M1
per-competitor floor) and every open text_lock stage
--claim-verification {artifact, sha256} (X8).
Every open stage additionally requires
--line-checklist, a JSON file holding the stage's ticked
production-line checklist {item: {status: done, evidence:
{artifact, sha256}} or {status: waived, register: ROW}}
(docs/PRODUCTION-LINE.md; era deletion family 6).
--byte-source
takes a JSON file {repo, tag, asset} naming where the sealed
bytes of a git-external artifact live; --evidence takes a JSON
file {name: packet-relative path, ..., reviewer: NAME} binding a
text_lock entry's evidence files by hash. --preflight takes the
path of the still-preflight record: the scene_sample entry binds
it as {artifact, sha256} and the D6/D15 machine rules read the
window-gate results and the asset mix from it (post-E8 fix
build). --backfill-register takes the id of an exceptions-
register row recording a backfilled declared date (declared date
more than 24 hours before the first seal; شورا decision,
2026-11-24). --library-version names the episode's pinned
library tag (e.g. lib-2.12; architecture migration step 6): it is
written at the record's top level at creation, is covered by the
state seal, and cannot change mid-episode — a later record
naming a different version is refused. Markerless open records are judged by the same
one ruleset; closed packets are hash-only.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]
                       / 'TOOLCHAIN/SYSTEM/scripts/python'))
import episode_state as E

REPO_ROOT = Path(__file__).resolve().parents[1]


def yield_ledger_due(state_path, stage, repo_root=REPO_ROOT):
    """Whether recording this stage is an EPISODE CLOSE that
    must rebuild the yield ledger first (verifier item 7,
    2026-12-10): the final_package record of a packet that
    lives in the repo's docs/ledger/task/ tree. Test
    packets in temp dirs are not episode closes and never
    rewrite the committed ledger."""
    if stage != 'final_package':
        return False
    try:
        Path(state_path).resolve().relative_to(
            (Path(repo_root) / 'docs' / 'ledger' / 'task')
            .resolve())
    except ValueError:
        return False
    return True


def rebuild_yield_ledger(packet_dir, repo_root=REPO_ROOT,
                         records=None, confirmations=None,
                         out=None, runner=None):
    """Rebuild docs/ledger/yield-ledger.md from the run
    records (the committed packets tree plus this packet,
    identical duplicates deduped by the builder) with the
    committed confirmations + historical-catches files.
    Raises ValueError on any failure — at episode close a
    ledger that cannot rebuild BLOCKS the final_package
    record, so the close cannot skip it."""
    repo_root = Path(repo_root)
    builder = (repo_root / 'TOOLCHAIN' / 'FROZEN_FORMAT_V1'
               / 'tools' / 'build_yield_ledger.py')
    record_paths = [str(p) for p in (records or [])]
    if not record_paths:
        # Closed packets were pruned to summaries
        # (2026-12-11); docs/ledger/task no longer exists
        # on main and must not block an episode close.
        # Records = this packet, plus the task tree only
        # when it actually exists (open packet home).
        record_paths = [str(packet_dir)]
        task_tree = repo_root / 'docs' / 'ledger' / 'task'
        if task_tree.is_dir():
            record_paths.insert(0, str(task_tree))
    conf = Path(confirmations) if confirmations else (
        repo_root / 'docs' / 'ledger'
        / 'yield-confirmations.json')
    if not conf.is_file():
        raise ValueError(
            'yield ledger: confirmations file missing: '
            f'{conf} — episode close refuses to rebuild '
            'the ledger without the human-judgement file '
            '(an empty JSON list is a valid, honest one)')
    cmd = [sys.executable, '-B', str(builder),
           '--records', *record_paths,
           '--confirmations', str(conf),
           '--out', str(out or (repo_root / 'docs' / 'ledger'
                                / 'yield-ledger.md'))]
    hist = (repo_root / 'docs' / 'ledger'
            / 'historical-catches.json')
    if hist.is_file():
        cmd += ['--historical-catches', str(hist)]
    # Sunset caller (red-team 2026-12-11): pass
    # closed-through from the catalogue so the E20
    # sunset can actually fire at episode close.
    try:
        cat = json.loads((repo_root / 'docs'
                          / 'series-catalogue.json')
                         .read_text(encoding='utf-8'))
        closed_ns = [e.get('n') for kind in
                     ('published', 'scheduled')
                     for e in (cat.get(kind) or [])
                     if isinstance(e, dict)
                     and isinstance(e.get('n'), int)]
        if closed_ns:
            cmd += ['--closed-through',
                    str(max(closed_ns))]
    except (OSError, ValueError):
        pass
    run = runner or (lambda c: subprocess.run(
        c, capture_output=True, text=True))
    r = run(cmd)
    if r.returncode != 0:
        raise ValueError(
            'yield ledger rebuild failed at episode close '
            f'(exit {r.returncode}): '
            + ((r.stdout or '') + (r.stderr or ''))[-500:])
    return (r.stdout or '').strip()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('record')
    r.add_argument('state')
    r.add_argument('stage', choices=E.STAGES)
    r.add_argument('artifact')
    r.add_argument('--by', required=True)
    r.add_argument('--date')
    r.add_argument('--synthesis-requests', type=int)
    r.add_argument('--repair-requests', type=int)
    r.add_argument('--repair-log')
    r.add_argument('--tts-journal')
    r.add_argument('--narration-alignment')
    r.add_argument('--listening-record')
    r.add_argument('--attestations')
    r.add_argument('--cold-review')
    r.add_argument('--stills-review')
    r.add_argument('--factual-review')
    r.add_argument('--demand-evidence')
    r.add_argument('--comparison-evidence')
    r.add_argument('--claim-verification')
    r.add_argument('--line-checklist')
    r.add_argument('--byte-source')
    r.add_argument('--evidence')
    r.add_argument('--preflight')
    r.add_argument('--backfill-register')
    r.add_argument('--library-version')
    r.add_argument('--catalogue-topic',
                   help="topic stage only: the episode's topic "
                        "exactly as the series catalogue's queue "
                        "names it — recording the topic stage "
                        "marks the episode in production in the "
                        "catalogue (round 4, E-F); required for "
                        "every topic stage")
    r.add_argument('--series-catalogue',
                   help='the series catalogue JSON to mark '
                        '(default: docs/series-catalogue.json at '
                        'the repository root)')
    r.add_argument('--yield-records', nargs='+',
                   help='final_package only: run-record files/'
                        'dirs for the episode-close yield-'
                        'ledger rebuild (default: docs/ledger/'
                        'task plus this packet); supplying it '
                        'forces the rebuild even for a packet '
                        'outside the repo tree')
    r.add_argument('--yield-confirmations',
                   help='final_package only: confirmations '
                        'JSON for the yield-ledger rebuild '
                        '(default: docs/ledger/'
                        'yield-confirmations.json)')
    r.add_argument('--yield-ledger-out',
                   help='final_package only: ledger output '
                        'path (default: docs/ledger/'
                        'yield-ledger.md)')
    v = sub.add_parser('verify')
    v.add_argument('state')
    v.add_argument('transition', choices=E.TRANSITIONS)
    c = sub.add_parser('check')
    c.add_argument('state')
    c.add_argument('stage', choices=E.STAGES)
    s = sub.add_parser('status')
    s.add_argument('state')
    o = sub.add_parser('override')
    o.add_argument('state')
    o.add_argument('--gate', default='D6')
    o.add_argument('--reason', required=True)
    o.add_argument('--by', required=True)
    o.add_argument('--date')
    o.add_argument('--excuses',
                   help='comma-separated BLOCKED reason keys this '
                        'override excuses (v2.9: inputs, '
                        'gate_sections, receipt_stripped, '
                        'dirty_tree, stale_tool, stale_config, '
                        'layers, exit_status, rederive_failed); '
                        'a row without excuses excuses nothing')
    a = parser.parse_args(argv)
    try:
        if a.cmd == 'record':
            provided = {}
            if a.synthesis_requests is not None:
                provided['synthesis_requests'] = a.synthesis_requests
            if a.repair_requests is not None:
                provided['repair_requests'] = a.repair_requests
            if a.repair_log is not None:
                # v2.12 item 6 (remainder): the repair log is a
                # HASH-BOUND binding for governed-era seals
                # (Decision 3) — the bare string this used to
                # pass made the documented CLI path unable to
                # seal a governed voice entry with repairs at
                # all (E13's voice entry was recorded through
                # the core API instead). Mirror --tts-journal /
                # --narration-alignment exactly.
                provided['repair_log'] = {
                    'artifact': a.repair_log,
                    'sha256': hashlib.sha256(
                        Path(a.repair_log).read_bytes()).hexdigest()}
            if a.tts_journal is not None:
                provided['tts_journal'] = {
                    'artifact': a.tts_journal,
                    'sha256': hashlib.sha256(
                        Path(a.tts_journal).read_bytes()).hexdigest()}
            if a.narration_alignment is not None:
                provided['narration_alignment'] = {
                    'artifact': a.narration_alignment,
                    'sha256': hashlib.sha256(
                        Path(a.narration_alignment)
                        .read_bytes()).hexdigest()}
            if a.listening_record is not None:
                provided['listening_record'] = {
                    'artifact': a.listening_record,
                    'sha256': hashlib.sha256(
                        Path(a.listening_record)
                        .read_bytes()).hexdigest()}
            checks = provided or None
            attestations = None
            if a.attestations is not None:
                attestations = json.loads(
                    Path(a.attestations).read_text(encoding='utf-8'))
            cold_review = None
            if a.cold_review is not None:
                cold_review = json.loads(
                    Path(a.cold_review).read_text(encoding='utf-8'))
            stills_review = None
            if a.stills_review is not None:
                stills_review = json.loads(
                    Path(a.stills_review).read_text(encoding='utf-8'))
            factual_review = None
            if a.factual_review is not None:
                factual_review = json.loads(
                    Path(a.factual_review).read_text(encoding='utf-8'))
            demand_evidence = None
            if a.demand_evidence is not None:
                demand_evidence = json.loads(
                    Path(a.demand_evidence).read_text(
                        encoding='utf-8'))
            comparison_evidence = None
            if a.comparison_evidence is not None:
                comparison_evidence = json.loads(
                    Path(a.comparison_evidence).read_text(
                        encoding='utf-8'))
            claim_verification = None
            if a.claim_verification is not None:
                # A bare artifact path binds {artifact, sha256}
                # packet-relative; a JSON file holding that
                # record is also accepted.
                raw = Path(a.claim_verification).read_text(
                    encoding='utf-8')
                try:
                    parsed = json.loads(raw)
                except ValueError:
                    parsed = None
                if isinstance(parsed, dict) and parsed.get(
                        'artifact'):
                    claim_verification = parsed
                else:
                    import hashlib as _hl
                    claim_verification = {
                        'artifact': a.claim_verification,
                        'sha256': _hl.sha256(
                            Path(a.claim_verification)
                            .read_bytes()).hexdigest()}
            line_checklist = None
            if a.line_checklist is not None:
                line_checklist = json.loads(
                    Path(a.line_checklist).read_text(
                        encoding='utf-8'))
            byte_source = None
            if a.byte_source is not None:
                byte_source = json.loads(
                    Path(a.byte_source).read_text(encoding='utf-8'))
            evidence = None
            if a.evidence is not None:
                evidence = json.loads(
                    Path(a.evidence).read_text(encoding='utf-8'))
            catalogue_path = a.series_catalogue
            if a.catalogue_topic is not None \
                    and catalogue_path is None:
                catalogue_path = str(
                    Path(__file__).resolve().parents[1]
                    / 'docs' / 'series-catalogue.json')
            # Episode close (verifier item 7): the yield
            # ledger rebuilds BEFORE the final_package
            # record is written, and a failed rebuild
            # blocks the record — the close cannot skip it.
            # (Rebuilding first is safe even if the record
            # then refuses on other grounds: the ledger is
            # an evidence aggregate, not a seal.)
            if a.stage == 'final_package' and (
                    a.yield_records
                    or yield_ledger_due(a.state, a.stage)):
                print(rebuild_yield_ledger(
                    Path(a.state).resolve().parent,
                    records=a.yield_records,
                    confirmations=a.yield_confirmations,
                    out=a.yield_ledger_out))
            rec = E.record_stage(a.state, a.stage, a.artifact, a.by, a.date,
                                 checks=checks, attestations=attestations,
                                 cold_review=cold_review,
                                 stills_review=stills_review,
                                 factual_review=factual_review,
                                 demand_evidence=demand_evidence,
                                 comparison_evidence=comparison_evidence,
                                 claim_verification=claim_verification,
                                 line_checklist=line_checklist,
                                 byte_source=byte_source, evidence=evidence,
                                 preflight=a.preflight,
                                 backfill_register=a.backfill_register,
                                 library_version=a.library_version,
                                 catalogue_topic=a.catalogue_topic,
                                 catalogue_path=catalogue_path)
            print('Recorded stage ' + a.stage + ': ' + rec['stages'][a.stage]['sha256'])
        elif a.cmd == 'verify':
            prev = E.verify_previous(a.state, a.transition)
            print('Stage gate OK: ' + a.transition + ' may run; previous stage ' +
                  prev + ' is recorded and intact.')
            for line in E.public_override_notes(
                    E.load(a.state), Path(a.state).parent):
                print(line)
        elif a.cmd == 'check':
            E.verify_stage(a.state, a.stage)
            print('Stage rules OK: ' + a.stage +
                  ' is recorded, intact and hard-rule clean.')
            for line in E.public_override_notes(
                    E.load(a.state), Path(a.state).parent):
                print(line)
            # v2.12 item 6 (Decision 1): a pass that stands on
            # the coded relocation exception says so, loudly —
            # WAIVED lines, counted separately by the ledger
            # self-check, never folded into a plain pass.
            for line in E.public_waiver_notes(
                    E.load(a.state), a.stage,
                    Path(a.state).parent, Path(a.state)):
                print(line)
        elif a.cmd == 'override':
            # H6 (v2.7 trust model): a hand-written correction
            # becomes a LOUD override — append-only, bound to
            # the episode + the exact preflight record hash (an
            # artifact change invalidates it), listed in the
            # seal diff. It excuses BLOCKED evidence gaps only;
            # it can never flip a failed mandatory check.
            state_path = Path(a.state)
            record = E.load(state_path)
            entry = (record.get('stages') or {}).get('scene_sample')
            binding = entry.get('preflight') if isinstance(
                entry, dict) else None
            if not isinstance(binding, dict) \
                    or not binding.get('sha256'):
                raise ValueError(
                    'no scene_sample preflight binding to bind '
                    'the override to — an override without an '
                    'artifact hash is not an override')
            row = {'gate': a.gate,
                   'preflight_sha256': binding['sha256'],
                   'episode': record.get('episode'),
                   'reason': a.reason, 'by': a.by,
                   'date': a.date or date.today().isoformat()}
            if a.excuses:
                row['excuses'] = [x.strip() for x in
                                  a.excuses.split(',')
                                  if x.strip()]
            packet = state_path.parent
            ov_path = packet / 'overrides.json'
            rows = []
            if ov_path.is_file():
                data = json.loads(ov_path.read_text(
                    encoding='utf-8'))
                rows = data.get('overrides') if isinstance(
                    data, dict) else data
                if not isinstance(rows, list):
                    raise ValueError('overrides.json is malformed')
            rows.append(row)
            # K2a (W-12): overrides.json is read back by the
            # seal — write its canonical bytes, never a text
            # stream that could translate them.
            ov_path.write_bytes((json.dumps(
                {'overrides': rows}, indent=1) + '\n'
                ).encode('utf-8'))
            # Cross-episode tracking (council reply 3): a
            # repeated override of the same gate is a pattern —
            # append to the kit ledger when the packet lives in
            # a repo that has one (best effort, never blocking).
            for parent in (packet, *packet.parents):
                ledger = parent / 'docs' / 'ledger' \
                    / 'override-ledger.jsonl'
                if ledger.parent.is_dir():
                    # K2a (W-13): newline='' — the ledger's
                    # bytes are appended exactly as encoded.
                    with ledger.open('a', encoding='utf-8',
                                     newline='') as fh:
                        fh.write(json.dumps(row) + '\n')
                    break
            print('Override recorded: ' + a.gate + ' bound to '
                  'preflight ' + binding['sha256'][:12] + '… — '
                  'it excuses BLOCKED evidence gaps only, never '
                  'a failed check.')
        else:
            for stage, state in E.status(a.state).items():
                print(stage + ': ' + state)
        return 0
    except ValueError as exc:
        print('BLOCKED: ' + str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
