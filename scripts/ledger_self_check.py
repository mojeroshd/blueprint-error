#!/usr/bin/env python3
"""CI ledger sweep: closed summaries + open packets.

Red-team 2026-12-11: the old sweep found 0
episode-state.json after the prune and passed green
checking nothing. This verifies every closed summary
(hash, catalogue, archive tag + manifest bytes) and
every open packet record, and fails when closed
packets exist but zero checks ran."""
import hashlib
import json
import re
import subprocess
from datetime import datetime
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'TOOLCHAIN/SYSTEM/scripts/python'))
import episode_state as E


# Local-only evidence: these exact failures mean the evidence
# binary/key lives on the owner's box, not in git, so CI cannot
# re-measure it. They are reported NOT_RUN with a visible
# notice — never PASS, never silently dropped. Every other
# failure (hash mismatch, tampered manifest, missing record
# field, deliberate local violation) still blocks.
_NOT_RUN_PATTERNS = (
    ('seal HMAC key absent',
     'no seal HMAC key is available'),
    ('samples binary absent',
     'the samples file the record names by SHA-256 is '
     'not present in the packet'),
    ('film deliverable binary absent',
     'is not a SHA-256 naming a file present in the '
     'packet'),
)


def classify_not_run(message):
    """Reason string if EVERY error segment is local-only
    evidence, else None (blocking). verify_stage joins a
    stage's errors with '; ' — classifying the joined string
    by substring masked any blocking error co-occurring with
    a local-only phrase (audit 2026-12-15). Per-segment:
    one blocking segment makes the whole stage blocking."""
    body = message
    marker = 'violates hard rules: '
    if marker in body:
        body = body.split(marker, 1)[1]
    segments = [seg for seg in body.split('; ') if seg.strip()]
    reasons = []
    for seg in segments:
        hit = next((r for r, phrase in _NOT_RUN_PATTERNS
                    if phrase in seg), None)
        if hit is None:
            return None
        reasons.append(hit)
    return reasons[0] if reasons else None


def is_stale_publish_at(message):
    """A stale catalogue publish_at (scheduled moment
    already past while the catalogue still lists the
    episode scheduled) is catalogue bookkeeping lag,
    not a film/ledger integrity failure: six-gate fix
    round 2, item 13 counts it a warning here and
    advisory in episode_state.stage_check_errors,
    never a failure blocking unrelated work. Narrow by
    construction — only the closed-proof stale-scheduled
    shape matches; a publish_at that does not parse or
    disagrees with publish_date still blocks."""
    # Round 3 #1: anchor the FULL stale shape with
    # parseable ISO moments. A malformed publish_at
    # whose own text echoes the stale substrings rides
    # in a 'does not parse' message and must block,
    # never warn.
    m = re.fullmatch(
        r"catalogue scheduled entry .+ publish_at "
        r"'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"
        r"(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2}))' "
        r"is already past \(now "
        r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"
        r"(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2}))\) "
        r"while still scheduled — a stale scheduled "
        r"entry proves no closure",
        message if isinstance(message, str) else '')
    if not m:
        return False
    try:
        moment = datetime.fromisoformat(
            m.group(1).replace('Z', '+00:00'))
        now = datetime.fromisoformat(
            m.group(2).replace('Z', '+00:00'))
    except ValueError:
        return False
    return moment <= now


def samples_manifest_receipt_errors(packet_dir):
    """Verify every samples-manifest.json receipt in a packet
    without the samples binary: readable JSON, known schema
    when declared, every sha256 field a real hex digest, and
    a self-hash field (when present) matching the canonical
    bytes without that field. Tampering blocks."""
    errors = []
    for path in sorted(Path(packet_dir).rglob(
            'samples-manifest.json')):
        try:
            raw = path.read_bytes()
            doc = json.loads(raw)
        except (OSError, ValueError) as exc:
            errors.append(f'{path}: samples manifest '
                          f'receipt unreadable: {exc}')
            continue
        if not isinstance(doc, dict):
            errors.append(f'{path}: samples manifest '
                          'receipt is not a JSON object')
            continue
        schema = doc.get('schema')
        if schema is not None and schema != (
                'timeledger.samples-completion-manifest.v1'):
            errors.append(f'{path}: samples manifest '
                          f'schema {schema!r} unknown')
        def walk(node, where):
            if isinstance(node, dict):
                for k, v in node.items():
                    if k in ('sha256', 'file_sha256',
                             'manifest_sha256') and not (
                            isinstance(v, str) and re.fullmatch(
                                r'[0-9a-f]{64}', v)):
                        errors.append(
                            f'{path}: {where}.{k} is not a '
                            'SHA-256 digest')
                    walk(v, f'{where}.{k}')
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, f'{where}[{i}]')
        walk(doc, '$')
        declared = doc.get('manifest_sha256')
        if isinstance(declared, str):
            body = {k: v for k, v in doc.items()
                    if k != 'manifest_sha256'}
            canon = json.dumps(body, sort_keys=True,
                               separators=(',', ':')).encode()
            if hashlib.sha256(canon).hexdigest() != declared:
                errors.append(f'{path}: manifest_sha256 '
                              'does not match the manifest '
                              'body — receipt tampered')
    return errors


def exit_code(blocking, not_run, strict=False):
    """NOT_RUN is never PASS. In strict (release-decision)
    mode it blocks: absence is failure (audit 2026-12-15).
    Public CI cannot hold the seal key or unreleased
    binaries, so CI reports NOT_RUN as RELEASE-BLOCKING and
    the strict local route (scripts/release_evidence_gate.py
    + this check --strict) must execute before release."""
    if blocking:
        return 1
    if strict and not_run:
        return 1
    return 0


def main(argv=None):
    strict = '--strict' in (argv if argv is not None
                            else sys.argv[1:])
    closed = json.loads(
        (ROOT / 'docs/ledger/closed-packets.json')
        .read_text(encoding='utf-8'))['closed']
    errors = E.closed_packet_proof_errors(closed, root=ROOT)
    total = len(closed)
    # Summaries already proven as pruned rows above are not
    # counted again. A summary with no pruned row (E19: sealed
    # packet at archive/e19-sealed, packet stays on its
    # branch; pruned-summary proof is refused from E19) must
    # prove itself separately: archive tag resolving in git
    # to the recorded seal commit, and video_id + scheduled
    # moment agreeing with the catalogue. It is reported as
    # sealed-branch, never folded into the pruned count
    # (audit 2026-12-12: 16 summaries != 16 archive proofs).
    # Channel split (2026-12-24): summaries of the
    # predecessor channel (Time And Ledger) live under
    # docs/ledger/predecessor/closed/ and prove against its
    # frozen catalogue; this channel's summaries stay under
    # docs/ledger/closed/ against docs/series-catalogue.json.
    pruned_eps = {r.get('episode') for r in closed
                  if isinstance(r, dict)}
    pruned_summaries = {r.get('summary') for r in closed
                        if isinstance(r, dict)}

    def _known(cat_rel):
        cat_path = ROOT / cat_rel
        if not cat_path.is_file():
            return {}
        cat = json.loads(cat_path.read_text(encoding='utf-8'))
        return {e.get('n'): e for e in (cat.get('published') or []) + (cat.get('scheduled') or [])}
    sweeps = []
    for sdir, cat_rel in (('docs/ledger/closed',
                           'docs/series-catalogue.json'),
                          ('docs/ledger/predecessor/closed',
                           'docs/ledger/predecessor/series-catalogue.json')):
        known_for = _known(cat_rel)
        for spath in sorted((ROOT / sdir).glob('e*.json')):
            sweeps.append((spath, known_for))
    sealed_branch = 0
    for path, known in sweeps:
        try:
            doc = json.loads(path.read_text(encoding='utf-8'))
        except ValueError as exc:
            errors.append(f'{path}: {exc}'); continue
        n = doc.get('episode')
        if path.stem != f'e{n}':
            errors.append(f'{path}: episode {n} does not match filename')
        if path.relative_to(ROOT).as_posix() in pruned_summaries:
            continue
        sealed_branch += 1
        total += 1
        entry = known.get(n) or {}
        if not doc.get('video_id') or \
                doc.get('video_id') != entry.get('video_id'):
            errors.append(f'{path}: video_id does not match catalogue')
        if doc.get('scheduled') and entry.get('publish_at'):
            try:
                same = (datetime.fromisoformat(doc['scheduled'])
                        == datetime.fromisoformat(
                            entry['publish_at'].replace('Z', '+00:00')))
            except ValueError:
                same = False
            if not same:
                errors.append(f'{path}: scheduled disagrees with catalogue')
        tag, seal = doc.get('archive_tag'), doc.get('seal_commit')
        if not tag or not seal:
            errors.append(f'{path}: sealed-branch summary names no '
                          'archive_tag/seal_commit')
            continue
        resolved = subprocess.run(
            ['git', '-C', str(ROOT), 'rev-parse', '--verify',
             f'{tag}^{{commit}}'], capture_output=True, text=True)
        if resolved.returncode != 0:
            errors.append(f'{path}: archive tag {tag} does not '
                          'exist in git')
        elif resolved.stdout.strip() != seal:
            errors.append(f'{path}: archive tag {tag} resolves to '
                          f'{resolved.stdout.strip()}, not the '
                          f'recorded seal_commit {seal}')
    open_records = sorted((ROOT / 'docs/ledger').rglob(
        'episode-state.json'))
    for rec in open_records:
        total += 1
        errors.extend(
            samples_manifest_receipt_errors(rec.parent))
    for rec in open_records:
        try:
            stages = json.loads(rec.read_text(
                encoding='utf-8')).get('stages') or {}
        except ValueError:
            stages = {}
        for stage in stages:
            total += 1
            try:
                E.verify_stage(rec, stage)
            except Exception as exc:  # noqa: BLE001
                errors.append(f'{rec} {stage}: {exc}')
    warnings = [e for e in errors
                if is_stale_publish_at(e)]
    errors = [e for e in errors
              if not is_stale_publish_at(e)]
    not_run = [(e, classify_not_run(e)) for e in errors]
    not_run = [(e, r) for e, r in not_run if r]
    blocking = [e for e in errors
                if classify_not_run(e) is None]
    print(f'ledger self-check: {total} checks '
          f'({len(pruned_eps)} pruned closed proofs, '
          f'{sealed_branch} sealed-branch, '
          f'{len(open_records)} open records), '
          f'{len(blocking)} failures, '
          f'{len(warnings)} warnings, '
          f'{len(not_run)} NOT_RUN (local-only evidence, '
          'not verified here — never PASS, '
          'RELEASE-BLOCKING until the strict local route '
          'executes)')
    for e in warnings:
        print('::warning::stale catalogue publish_at: '
              + e)
    for e, reason in not_run:
        print(f'::notice::NOT_RUN ({reason}): ' + e)
    for e in blocking:
        print('::error::' + e)
    if closed and total == 0:
        print('::error::closed packets exist but zero '
              'checks ran — vacuous sweep')
        return 1
    return exit_code(blocking, not_run, strict)


if __name__ == '__main__':
    raise SystemExit(main())
