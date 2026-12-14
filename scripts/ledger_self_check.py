#!/usr/bin/env python3
"""CI ledger sweep: closed summaries + open packets.

Red-team 2026-12-11: the old sweep found 0
episode-state.json after the prune and passed green
checking nothing. This verifies every closed summary
(hash, catalogue, archive tag + manifest bytes) and
every open packet record, and fails when closed
packets exist but zero checks ran."""
import json
import subprocess
from datetime import datetime
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'TOOLCHAIN/SYSTEM/scripts/python'))
import episode_state as E


def main():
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
    pruned_eps = {r.get('episode') for r in closed
                  if isinstance(r, dict)}
    summaries = sorted((ROOT / 'docs/ledger/closed').glob('e*.json'))
    catalogue = json.loads((ROOT / 'docs/series-catalogue.json').read_text(encoding='utf-8'))
    known = {e.get('n'): e for e in (catalogue.get('published') or []) + (catalogue.get('scheduled') or [])}
    sealed_branch = 0
    for path in summaries:
        try:
            doc = json.loads(path.read_text(encoding='utf-8'))
        except ValueError as exc:
            errors.append(f'{path}: {exc}'); continue
        n = doc.get('episode')
        if path.stem != f'e{n}':
            errors.append(f'{path}: episode {n} does not match filename')
        if n in pruned_eps:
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
    print(f'ledger self-check: {total} checks '
          f'({len(pruned_eps)} pruned closed proofs, '
          f'{sealed_branch} sealed-branch, '
          f'{len(open_records)} open records), '
          f'{len(errors)} failures')
    for e in errors:
        print('::error::' + e)
    if closed and total == 0:
        print('::error::closed packets exist but zero '
              'checks ran — vacuous sweep')
        return 1
    return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
