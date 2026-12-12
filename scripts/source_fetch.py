#!/usr/bin/env python3
"""Fetch a claim source and record its provenance (audit 2026-12-11).

X8 source evidence: a hand-placed snapshot file proved
nothing — a plausible invented URL plus a self-written
snapshot containing the pinpoint passed. The snapshot must
come from this tool: it fetches the URL, writes the response
bytes (or binds an existing excerpt snapshot derived from
that fetch) and writes a provenance record
{tool, url, final_url, http_status, response_sha256,
snapshot_sha256, fetched_at} that episode_state validates
against the bound snapshot. Re-fetching the URL and
comparing response_sha256 audits the record.
"""
import argparse
import hashlib
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = 'timeledger.source-provenance.v1'
TOOL = 'scripts/source_fetch.py'


def fetch(url, snapshot_out=None, excerpt=None):
    """Fetch url; return the provenance record.

    snapshot_out: write the exact response bytes there.
    excerpt: an existing excerpt snapshot file derived from
    this source; its sha256 is bound as snapshot_sha256
    (the response hash is recorded separately). Red-team
    2026-12-11: an invented excerpt bound to a real fetch
    passed, so the excerpt bytes must occur verbatim in
    the fetched response — otherwise this refuses and no
    provenance record is written. A derived text (OCR /
    PDF extraction) is not an excerpt: bind the full
    response as the snapshot and the derived text as the
    source's transcription instead.
    """
    req = urllib.request.Request(
        url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=60) as resp:
        raw = resp.read()
        status = resp.status
        final_url = resp.geturl()
    excerpt_offset = None
    if snapshot_out is not None:
        Path(snapshot_out).write_bytes(raw)
        snapshot_sha = hashlib.sha256(raw).hexdigest()
    elif excerpt is not None:
        excerpt_raw = Path(excerpt).read_bytes()
        excerpt_offset = raw.find(excerpt_raw)
        if excerpt_offset < 0:
            raise ValueError(
                'excerpt ' + str(excerpt) + ' does not '
                'occur verbatim in the fetched response '
                'from ' + url + ' — an invented excerpt '
                'bound to a real fetch proves nothing; '
                'bind the full response as snapshot and '
                'derived text as transcription')
        snapshot_sha = hashlib.sha256(
            excerpt_raw).hexdigest()
    else:
        snapshot_sha = hashlib.sha256(raw).hexdigest()
    return {
        'schema': SCHEMA,
        'tool': TOOL,
        'url': url,
        'final_url': final_url,
        'http_status': status,
        'response_sha256': hashlib.sha256(raw).hexdigest(),
        'response_bytes': len(raw),
        'snapshot_sha256': snapshot_sha,
        # Red-team 2026-12-11: the validator binds a
        # non-excerpt snapshot to the response itself;
        # an excerpt snapshot may differ, and says so.
        'excerpt': excerpt is not None,
        # Byte offset of the excerpt inside the response,
        # verified at fetch time above; the validator
        # requires it, and a re-fetch comparing
        # response_sha256 + this offset audits it.
        'excerpt_offset': excerpt_offset,
        'fetched_at': datetime.now(timezone.utc).isoformat(),
    }


def verify(record, snapshot_raw=None, fetch_raw=None):
    """Re-fetch audit (red-team round 2 residual).

    Offline hashes are unkeyed: a fully internally
    consistent fabrication passes every offline check.
    The authenticity check is this re-fetch: the live
    response must hash to response_sha256, and an
    excerpt snapshot must occur at excerpt_offset in
    that response. Returns a list of problems ([] =
    the record audits against the live source today;
    a changed page proves change, not original
    fabrication — recorded honestly in DECISIONS)."""
    problems = []
    if fetch_raw is None:
        req = urllib.request.Request(
            record['url'],
            headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(
                req, timeout=60) as resp:
            fetch_raw = resp.read()
            final_url = resp.geturl()
        if final_url != record.get('final_url'):
            problems.append(
                'final_url moved: record '
                + repr(record.get('final_url'))
                + ' live ' + repr(final_url))
    live_sha = hashlib.sha256(fetch_raw).hexdigest()
    if live_sha != record.get('response_sha256'):
        problems.append(
            'response_sha256 mismatch: record '
            + str(record.get('response_sha256'))
            + ' live ' + live_sha
            + ' — the claimed response is not what '
            'the URL serves')
    if record.get('excerpt') and snapshot_raw is not None:
        offset = record.get('excerpt_offset')
        if not isinstance(offset, int) or fetch_raw[
                offset:offset + len(snapshot_raw)] \
                != snapshot_raw:
            problems.append(
                'excerpt does not occur at recorded '
                'excerpt_offset ' + repr(offset)
                + ' in the live response')
    return problems



def _packaging_guard(path):
    import re as _re
    m=_re.search(r'e(\d+)-', str(path))
    if m and int(m.group(1))>=21:
        p=Path(path)
        cands=[p/'packaging.md',p.parent/'packaging.md'] if p.suffix=='' else [p.parent/'packaging.md']
        if not any(c.exists() for c in cands):
            raise SystemExit('packaging before research: packaging.md required from E21')

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--url')
    ap.add_argument('--provenance-out')
    ap.add_argument('--snapshot-out')
    ap.add_argument('--excerpt',
                    help='existing excerpt snapshot derived '
                         'from this source; bind its sha256')
    ap.add_argument('--verify',
                    help='provenance record JSON to audit '
                         'by live re-fetch (round 2 '
                         'residual); --snapshot names the '
                         'bound snapshot for excerpt checks')
    ap.add_argument('--snapshot')
    a = ap.parse_args()
    _packaging_guard(a.snapshot_out or a.provenance_out or '')
    if a.verify:
        record = json.loads(
            Path(a.verify).read_text(encoding='utf-8'))
        snapshot_raw = Path(a.snapshot).read_bytes() \
            if a.snapshot else None
        try:
            problems = verify(record, snapshot_raw)
        except Exception as exc:
            print(f'FAILED: verify {a.verify}: {exc}',
                  file=sys.stderr)
            return 1
        for problem in problems:
            print('VERIFY FAIL: ' + problem)
        if problems:
            return 1
        print('VERIFY OK: ' + str(record.get('url'))
              + ' response_sha256 and excerpt audit '
              'against the live source')
        return 0
    try:
        record = fetch(a.url, a.snapshot_out, a.excerpt)
    except Exception as exc:
        print(f'FAILED: fetch {a.url}: {exc}', file=sys.stderr)
        return 1
    Path(a.provenance_out).write_text(
        json.dumps(record, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(record, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
