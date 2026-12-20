#!/usr/bin/env python3
"""Episode state record + hard transition gates (owner decision, 2026-11-19).

Covers: record order enforcement, seal tampering, per-transition
blocked-when-missing / blocked-when-changed / passes-when-valid,
and the live wiring at Text Lock (script_locks.text_lock) and at
the final package step (scripts/publication_step.py).
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / 'TOOLCHAIN/SYSTEM/scripts/python'
sys.path.insert(0, str(NATIVE))
import episode_state as E  # the native core module, not scripts/episode_state.py (CLI)


def closed_summary(n):
    # Pruned closed packets (2026-12-11): main keeps the compact
    # evidence summary; full bytes live at the archive tag.
    return json.loads((ROOT / 'docs/ledger/closed'
                       / f'e{n}.json').read_text(encoding='utf-8'))


@contextmanager
def pinned_clock(iso='2026-12-04T23:59:59+00:00'):
    """Pin the episode-state module clock around a block
    (the _set_clock_for_tests mechanism, v2.12 item 2).

    Fixture-repair note (root-fix round 3, 2026-12-05):
    the gate repair made the zoom-framing / EndCard
    bindings MANDATORY for scene_sample entries dated
    on/after ROOTFIX_BINDING_FROM (2026-12-05), judged on
    the entry's first seal — the module clock. Fixture
    chains authored in the pre-binding era (their shared
    preflight record is the v2.2 writer's shape, which
    predates those layers) sealed clean every day until
    the boundary date arrived, then failed on the
    calendar alone — the wall-clock bomb the injectable
    clock exists to defuse. Tests whose subject is
    ANOTHER gate pin their scene_sample seals to the
    last moment of the era their fixtures were authored
    in (governed — after GOVERNANCE_CUTOFF — and before
    ROOTFIX_BINDING_FROM). The binding machinery's own
    era tests (RootFixEraBindings) drive the check
    directly on explicit dates and stay unpinned."""
    from datetime import datetime
    moment = datetime.fromisoformat(iso)
    prev = E._set_clock_for_tests(lambda: moment)
    try:
        yield
    finally:
        E._set_clock_for_tests(prev)


def attest(stage, episode=None, **overrides):
    """The attestation block for `stage` in the one
    E19+ ruleset (era deletion, 2026-12-11): zero
    attestation rules block, so the only accepted
    form is the empty list. Overrides are accepted
    for call-site compatibility and ignored — a test
    that needs a refused attestation line builds it
    explicitly."""
    return []

def typed_line_checklist(packet, stage, entry,
                         episode=19, create_derived=True,
                         day='2026-12-10'):
    """A fully ticked production-line checklist for
    `stage` (Batch 3): each item binds its producer /
    read-back artifact written into `packet` (no
    agent-authored line receipt exists), derived items
    bind the entry's own T6/M1/X8/D12/D16/F7 record
    (created here when create_derived and absent).
    One generic file for every item ticks nothing."""
    packet = Path(packet)
    entry_sha = entry.get('sha256') or 'a' * 64

    def write(name, doc):
        raw = doc if isinstance(doc, bytes) else (
            json.dumps(doc) + '\n').encode()
        path = packet / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return {'status': 'done',
                'evidence': {
                    'artifact': name,
                    'sha256': hashlib.sha256(
                        raw).hexdigest()}}

    def png(width=1280, height=720, tag=b''):
        import struct, zlib
        def chunk(kind, data):
            return (struct.pack('>I', len(data)) + kind + data
                    + struct.pack('>I', zlib.crc32(kind + data)
                                  & 0xffffffff))
        ihdr = struct.pack('>IIBBBBB', width, height,
                           8, 2, 0, 0, 0)
        raw = b''.join(b'\x00' + b'\x10\x20\x30' * width
                       for _ in range(height))
        return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
                + chunk(b'IDAT', zlib.compress(raw))
                + chunk(b'IEND', b''))

    def binding_tick(binding):
        return {'status': 'done', 'evidence': binding}

    ticks = {}
    for item in E.line_items_for(stage, episode):
        if item == 'packaging':
            ticks[item] = write(
                'packaging.md',
                b'Title: "What Were Greenbacks?"\n'
                b'Thumbnail: YouTube Thumbnail, '
                b'greenback close-up, 18% text\n'
                b'Hook: So who paid for the other '
                b'sixty-five dollars?\n')
        elif item == 'previous_distribution':
            ticks[item] = write(
                'distribution-48h.json',
                {'schema':
                 'timeledger.distribution-48h.v1',
                 'previous_episode': episode - 1,
                 'measured_at': day,
                 'metrics': {'impressions': 1000,
                             'ctr': 4.2,
                             'views': 42, 'subs': 1},
                 'shorts': ['short e%d-a' % (episode - 1)],
                 'seeding': ['reddit r/EconomicHistory']})
        elif item == 'demand_evidence':
            evidence = entry.get('demand_evidence')
            if not isinstance(evidence, dict) \
                    and create_derived:
                evidence = {'query': 'what were greenbacks'}
                for kind, schema, field in (
                        ('autocomplete',
                         'timeledger.gate1-autocomplete.v1',
                         'suggestions'),
                        ('trends',
                         'timeledger.gate1-trends.v1',
                         'values'),
                        ('outlier',
                         'timeledger.gate1-outlier.v1',
                         'videos')):
                    doc_query = ('what were'
                                 if kind == 'autocomplete'
                                 else 'what were greenbacks')
                    inputs = {'query': doc_query}
                    doc = {'schema': schema, 'date': day,
                           'query': doc_query,
                           field: (['what were greenbacks']
                                   if kind == 'autocomplete'
                                   else [])}
                    if kind == 'trends':
                        doc['direction'] = 'flat'
                    if kind == 'outlier':
                        doc['videos'] = [{
                            'video_id': 'aaaaaaaaaaa', 'title': 'What were greenbacks explained',
                            'views': 500000,
                            'subscribers': 10000,
                            'views_per_subscriber': 50.0,
                            'small_channel': True}]
                        doc['small_channel_outliers'] = doc['videos']
                    doc['producer'] = {
                        'tool': 'scripts/gate1_'
                                + kind + '.py',
                        'version': '1',
                        'inputs': inputs,
                        'inputs_sha256':
                            hashlib.sha256(json.dumps(
                                inputs, sort_keys=True)
                                .encode()).hexdigest(),
                        'payload_sha256':
                            hashlib.sha256(json.dumps(
                                doc, sort_keys=True)
                                .encode()).hexdigest(),
                        'produced_at':
                            day + 'T09:00:00Z'}
                    tick = write('line-demand-' + kind
                                 + '.json', doc)
                    evidence[kind] = tick['evidence']
                entry['demand_evidence'] = evidence
            bound = None
            if isinstance(evidence, dict):
                for kind in ('outlier', 'trends',
                             'autocomplete'):
                    if isinstance(evidence.get(kind), dict):
                        bound = evidence[kind]
                        break
            ticks[item] = binding_tick(bound) if bound \
                else write('line-demand-unbound.json',
                           {'schema':
                            'timeledger.gate1-outlier.v1',
                            'date': day, 'query': 'x',
                            'direction': 'flat',
                            'values': []})
        elif item == 'competitor_transcripts_comments':
            bound = None
            evidence = entry.get('comparison_evidence')
            if isinstance(evidence, dict):
                for row in evidence.get('competitors') or []:
                    if isinstance(row, dict):
                        for kind in ('comments',
                                     'transcript'):
                            if isinstance(row.get(kind),
                                          dict):
                                bound = row[kind]
                                break
                    if bound:
                        break
            if bound is None and create_derived:
                transcript = write(
                    'line-transcripts/competitor1.txt',
                    b'transcript of competitor1\n')
                comments = write(
                    'line-comments/competitor1.json',
                    {'schema': 'timeledger.comments.v1',
                     'date': day,
                     'video_id': 'competitor1',
                     'source': 'YouTube Data API v3 '
                               'commentThreads.list '
                               'order=relevance',
                     'comments': [{'text': 'why?'}]})
                entry['comparison_evidence'] = {
                    'competitors': [{
                        'video_id': 'competitor1', 'role': 'relevant',
                        'transcript': dict(
                            transcript['evidence'],
                            origin='agent_fetched',
                            method='yt-dlp captions',
                            date=day),
                        'comments': dict(
                            comments['evidence'], count=1,
                            route='commentThreads.list '
                                  '(scripts/'
                                  'comment_mining.py)')}]}
                bound = comments['evidence']
            ticks[item] = binding_tick(bound) if bound \
                else write('line-comments-unbound.json',
                           {'schema':
                            'timeledger.comments.v1',
                            'date': day,
                            'video_id': 'competitor1',
                            'comments': []})
        elif item == 'content_gap':
            ticks[item] = write(
                'content-gap.md',
                b'# Content gap\n\n'
                b'| covered | missed | angle |\n'
                b'|---|---|---|\n'
                b'| dates | who paid | follow the money |\n'
                b'| names | documents | primary source |\n')
        elif item == 'angle_hook':
            ticks[item] = write(
                'angle-hook.md',
                b'# Angle and hook\n\n'
                b'Angle: follow one hundred dollars through '
                b'four hands in July 1864.\n'
                b'Hook: So who paid for the other '
                b'sixty-five?\n')
        elif item == 'claims_verified':
            binding = entry.get('claim_verification')
            if not isinstance(binding, dict) \
                    and create_derived:
                ledger_raw = (
                    'claim_id,claim,source,status\n'
                    'C01,"63 million in 1778",'
                    '"https://www.loc.gov/item/123/",'
                    'verified\n').encode()
                ledger_tick = write('line-claim-ledger.csv',
                                    ledger_raw)
                snapshot_tick = write(
                    'line-source-loc.txt',
                    b'The emissions reached sixty-three '
                    b'million dollars in the year 1778, '
                    b'as the account book records.\n')
                prov_tick = write(
                    'line-source-loc.provenance.json', {
                        'schema':
                            'timeledger.source-provenance.v1',
                        'tool': 'scripts/source_fetch.py',
                        'url':
                            'https://www.loc.gov/item/123/',
                        'final_url':
                            'https://www.loc.gov/item/123/',
                        'http_status': 200,
                        'response_sha256':
                            snapshot_tick['evidence']['sha256'],
                        'snapshot_sha256':
                            snapshot_tick['evidence']['sha256'],
                        'excerpt': False,
                        'excerpt_offset': None,
                        'fetched_at':
                            day + 'T09:00:00+00:00'})
                tick = write('line-claim-verification.json', {
                    'schema':
                        'timeledger.claim-verification.v1',
                    'date': day,
                    'narration_sha256': entry_sha,
                    'claim_ledger':
                        ledger_tick['evidence'],
                    'sources': [{
                        'id': 'S1',
                        'locator':
                            'https://www.loc.gov/item/123/',
                        'snapshot':
                            snapshot_tick['evidence'],
                        'provenance':
                            prov_tick['evidence'],
                        'pinpoint':
                            'emissions reached sixty-three '
                            'million dollars in the year '
                            '1778'}],
                    'claims': [{
                        'id': 'C01', 'verdict': 'supported',
                        'source':
                            'https://www.loc.gov/item/123/',
                        'source_evidence': 'S1'}],
                    'unresolved': []})
                entry['claim_verification'] = \
                    tick['evidence']
                binding = tick['evidence']
            ticks[item] = binding_tick(binding) if binding \
                else write('line-claims-unbound.json',
                           {'schema': 'timeledger.'
                            'claim-verification.v1'})
        elif item == 'sample_built':
            tick = write('line-samples-manifest.json', {
                'schema': 'timeledger.samples-completion-'
                          'manifest.v1',
                'windows': [{'label': 'beginning',
                             'start_s': 0, 'end_s': 20}],
                'outputs': {'samples': {
                    'file': 'samples.mp4',
                    'sha256': entry_sha}}})
            if create_derived:
                entry.setdefault('deliverable', {})[
                    'completion_manifest'] = {
                        'file': 'line-samples-manifest.json',
                        'sha256':
                            tick['evidence']['sha256']}
            ticks[item] = tick
        elif item in ('factual_pass', 'cold_review'):
            key = 'factual_review' \
                if item == 'factual_pass' else 'cold_review'
            tick = write('line-' + item + '-triage.md',
                         ('# triage\n- ACCEPTED: none\n'
                          '- REJECTED: none\n').encode())
            if create_derived:
                entry[key] = {
                    'file_sha256': entry_sha,
                    'routes': ['test-route'],
                    'triage_ref':
                        tick['evidence']['artifact'],
                    'triage_sha256':
                        tick['evidence']['sha256']}
            ticks[item] = tick
        elif item == 'catalogue_updated':
            ticks[item] = write(
                'line-catalogue-snapshot.json', {
                    'record': 'series-catalogue',
                    'in_production': {
                        'n': episode,
                        'topic': 'greenbacks'},
                    'queue': [{
                        'topic': 'panic of 1873',
                        'card_title': 'Panic of 1873'}],
                    'published': [], 'scheduled': []})
        elif item == 'title':
            ticks[item] = write(
                'line-titles.md',
                '1. "What Were Greenbacks?"\n'.encode())
        elif item == 'thumbnail':
            ticks[item] = write(
                'line-thumbnail.png', png())
        elif item == 'quotes_verified':
            tick = write('line-quotes-plan.json', [])
            if create_derived:
                entry.setdefault('evidence', {}) \
                    .setdefault('files', {})[
                        'quotes_plan'] = tick['evidence']
            ticks[item] = tick
        elif item == 'narration_two_part':
            rows = [
                {'take': 'main', 'part': 1,
                 'status': 'DISPATCH',
                 'model': 'gemini-3.8-flash-tts',
                 'voice': 'Charon',
                 'style': 'Investigative, '
                          'conversational'},
                {'take': 'main', 'part': 1,
                 'status': 'OK'}]
            tick = write(
                'line-tts-journal.jsonl',
                ''.join(json.dumps(r) + '\n'
                        for r in rows).encode())
            if create_derived:
                entry.setdefault('checks', {})[
                    'tts_journal'] = tick['evidence']
            ticks[item] = tick
        elif item == 'alignment_checked':
            tick = write(
                'line-narration-alignment.json', {
                    'schema': 'narration-alignment/1',
                    'narration_sha256': entry_sha,
                    'words': []})
            if create_derived:
                entry.setdefault('checks', {})[
                    'narration_alignment'] = \
                    tick['evidence']
            ticks[item] = tick
        elif item == 'images_licences':
            # E21+ image enforcement (round 2): the fixture
            # asset carries the full identity/period record
            # a real pool asset must carry — identity read
            # from the image, audit PASS, the line it serves,
            # the named subject, depicted period covering
            # the line year, and the source-page citation.
            tick = write('line-pool.json', {
                'assets': {'doc1': {
                    'license': 'PD',
                    'license_provenance':
                        'https://www.loc.gov/item/456/',
                    'source_page_url':
                        'https://www.loc.gov/item/456/',
                    'identity_as_read':
                        'A Treasury bond certificate dated '
                        '1910, printed seal at lower left',
                    'audit_verdict': 'PASS',
                    'narration_line':
                        'The Treasury sold bonds to fund '
                        'the war in nineteen ten.',
                    'subject': 'Treasury bond certificate',
                    'depicted_period': [1910, 1910],
                    'line_year': 1910,
                    'source_year': 1910,
                    'source_date_text': 'Date: 1910'}},
                'arkivism_searched': 'Y'})
            entry['_pool_sha256'] = \
                tick['evidence']['sha256']
            ticks[item] = tick
        elif item == 'scenes_built':
            doc = {'tool': 'still_preflight.py',
                   'layers': {'validator': 'PASS',
                              'endcard': 'PASS'},
                   'shotlist_sha256': 'd' * 64,
                   'pool_sha256': entry.get(
                       '_pool_sha256', 'e' * 64),
                   'cues_sha256': 'f' * 64}
            canon = (json.dumps(
                doc, sort_keys=True,
                ensure_ascii=False, indent=2,
                allow_nan=False) + '\n').encode()
            doc['record_sha256'] = hashlib.sha256(
                canon).hexdigest()
            tick = write('line-preflight-record.json',
                         doc)
            if create_derived:
                entry['preflight'] = tick['evidence']
            ticks[item] = tick
        elif item == 'motion_checklist':
            # 40 shots: 10 motion (25%), 10 Kinetic
            # (25%), max Kinetic run 1 — floors pass.
            tpl = (['TimelineChart2', 'KineticStatement',
                    'PhotoCard', 'NumberCard2'] * 10)
            tick = write('shotlist.json', {
                'episode': 'E21', 'shots': [
                    {'shot_id': 'E21_%02d' % (i + 1),
                     'template': x}
                    for i, x in enumerate(tpl)]})
            ticks[item] = tick
            # The bound preflight must name this exact
            # shotlist: rewrite it with the real hash.
            if 'scenes_built' in ticks:
                doc = {'tool': 'still_preflight.py',
                       'layers': {'validator': 'PASS',
                                  'endcard': 'PASS'},
                       'shotlist_sha256':
                           tick['evidence']['sha256'],
                       'pool_sha256': entry.get(
                           '_pool_sha256', 'e' * 64),
                       'cues_sha256': 'f' * 64}
                canon = (json.dumps(
                    doc, sort_keys=True,
                    ensure_ascii=False, indent=2,
                    allow_nan=False) + '\n').encode()
                doc['record_sha256'] = hashlib.sha256(
                    canon).hexdigest()
                pre = write('line-preflight-record.json',
                            doc)
                ticks['scenes_built'] = pre
                if create_derived:
                    entry['preflight'] = pre['evidence']
        elif item == 'director_pass':
            ticks[item] = write('line-direction.json', {
                'episode': 'E%d' % episode,
                'chapters': [
                    {'title': 'The Paper',
                     'question': 'What was agreed?',
                     'hero_shot': 'S6'},
                    {'title': 'The Bill',
                     'question': 'Who paid?',
                     'hero_shot': 'S31'}],
                'seam': {'shot_id': 'E%d_31' % episode,
                         'hold_s': 1.6},
                'hero_holds': ['S6 price compare',
                               'S31 chapter beat']})
        elif item == 'render_complete':
            run = write('line-run-record.json', {
                'gate_outcomes': [{
                    'gate': 'final_gates',
                    'check_id': 'final_gates:final',
                    'outcome': 'PASS',
                    'file_sha256': entry_sha}]})
            entry['_run_record'] = run['evidence']
            tick = write('line-full-render.json', {
                'deliverable': {'sha256': entry_sha},
                'run_record': run['evidence']})
            if create_derived:
                # The stage entry binds the full-render
                # record itself; film hash stays the
                # deliverable hash inside it. Keep the
                # entry artifact/sha pointing at the
                # record, as production does.
                entry['artifact'] = \
                    tick['evidence']['artifact']
                entry['sha256'] = \
                    tick['evidence']['sha256']
                entry['_film_sha256'] = entry_sha
            ticks[item] = tick
        elif item == 'final_checks':
            bound = entry.get('_run_record')
            if bound is not None:
                ticks[item] = binding_tick(bound)
            else:
                ticks[item] = write(
                    'line-run-record.json', {
                        'gate_outcomes': [{
                            'gate': 'final_gates',
                            'check_id':
                                'final_gates:final',
                            'outcome': 'PASS',
                            'file_sha256': entry_sha}]})
        elif item == 'owner_viewing_approval':
            ticks[item] = write(
                'line-owner-approval.json', {
                    'schema':
                        'timeledger.owner-approval.v1',
                    'episode': episode,
                    'owner_message':
                        'تاییده، اسکجول کن',
                    'date': day,
                    'film_sha256': entry_sha,
                    'defects': []})
        elif item == 'publish_scheduled':
            ticks[item] = write(
                'line-upload-record.json', {
                    'kind': 'youtube_upload_record',
                    'video_id': 'vid12345678',
                    'video_sha256': entry_sha,
                    'checked_sha256': entry_sha,
                    'privacyStatus': 'private',
                    'captions_sha256': '9' * 64})
        elif item == 'studio_order':
            ticks[item] = write(
                'line-studio-readback.json', {
                    'kind': 'youtube_studio_readback',
                    'video_id': 'vid12345678',
                    'title': 'What Were Greenbacks?',
                    'channel_id':
                        'UC60bHFNe0g4hlUEC1dyTdog',
                    'duration_seconds': 600,
                    'privacyStatus': 'private',
                    'thumbnails': {
                        'default': {'url': 'https://'
                                    'i.ytimg.com/x.jpg'}},
                    'captions': [{
                        'id': 'cap1', 'language': 'en',
                        'trackKind': 'standard',
                        'isDraft': False}]})
        else:  # pragma: no cover - table drift guard
            raise AssertionError('no typed fixture for '
                                 + item)
    return ticks




def topic_current_kwargs(packet, day='2026-12-06'):
    # Family 6 current shape for standalone topic
    # fixtures: line ticks + T6 demand evidence.
    packet = Path(packet)
    if hasattr(day, 'isoformat'):
        day = day.isoformat()
    stub = {'artifact': 'plan.md',
            'sha256': hashlib.sha256(
                (packet / 'plan.md').read_bytes()
            ).hexdigest(),
            'date': day}
    m = re.match(r'e(\d+)(?:-|_)', packet.name)
    ticks = typed_line_checklist(
        packet, 'topic', stub,
        episode=int(m.group(1)) if m else 19, day=day)
    return {'line_checklist': ticks,
            'demand_evidence': stub['demand_evidence']}


def register_row(rid, rule='X2', path='fixture text_lock record',
                 reason='fixture reason', owner='Nikita',
                 expires='2999-01-01'):
    # The row SHAPE mirrors the shipped register's; the
    # horizon does not: fixture records are sealed against
    # the real wall clock and rows are judged on the seal
    # date, so a shipped-style 2027 horizon would make every
    # fixture chain a calendar bomb. Shipped rows keep their
    # real horizons and are judged on stored historical seals.
    return {'id': rid, 'rule': rule, 'path': path, 'reason': reason,
            'owner': owner, 'expires': expires}


class EpisodeStateFixture(unittest.TestCase):
    def setUp(self):
        # v2.9 (C-F7): fixture registers are selected through
        # EPISODE_STATE_EXCEPTIONS_REGISTER, which the gate
        # honours only with the test sentinel set — set it for
        # every fixture test and restore it afterwards.
        self._old_sentinel = os.environ.get(E.TEST_SENTINEL_ENV)
        os.environ[E.TEST_SENTINEL_ENV] = '1'
        self.addCleanup(self._restore_sentinel)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name) / 'e19-fixture'
        self.dir.mkdir()
        # v2.11 Batch 15 migration (CE-B15-B1): record_stage
        # seals with the real clock, so the fixtures'
        # historical declared dates are backfills unless
        # they name a register row — the production
        # mechanism, exercised here through a fixture
        # register carrying every real row (waivers cited
        # against shipped records keep resolving) plus one
        # BACKFILL row, W-BF, which historical-chain setups
        # name. Classes with their own registers replace
        # this env in their own setUp, as before.
        self._old_register_env = os.environ.get(E.REGISTER_ENV)
        real_rows = json.loads(
            (ROOT / 'docs/exceptions-register.json')
            .read_text(encoding='utf-8'))['exceptions']
        self.register_path = self.dir / 'exceptions-register.json'
        # v2.11 Batch 17 migration (B17-2): register rows are
        # record-scoped for every consumer now, so the W-BF
        # row names this fixture record by its true
        # register-relative path (the Waivers class pattern).
        record_rel = (self.dir / 'episode-state.json').resolve(
            ).relative_to(
                self.register_path.resolve().parents[1]).as_posix()
        self.register_path.write_text(json.dumps(
            {'version': 1,
             'exceptions': real_rows + [register_row(
                 'W-BF', rule='BACKFILL', path=record_rel)]}),
            encoding='utf-8')
        os.environ[E.REGISTER_ENV] = str(self.register_path)
        self.addCleanup(self._restore_register_env)
        # Hermetic catalogue (audit fix 2026-12-10): the round-8
        # era check reads the canonical catalogue; fixtures must
        # not inherit the real production marking (E18 in
        # production broke 12 tests). Classes modelling a marked
        # production override _canonical_catalogue_path themselves.
        self._fixture_catalogue = self.dir / 'series-catalogue.json'
        # Era deletion family 4: every topic recording marks
        # production, and the rootfix binding hashes the
        # canonical catalogue — the fixture catalogue stands
        # in its marked form (record_topic resets + re-marks
        # to the identical bytes).
        self._write_catalogue(marked=True)
        self._orig_canon_fixture = E._canonical_catalogue_path
        E._canonical_catalogue_path = \
            lambda: self._fixture_catalogue
        self._old_catalogue_env = os.environ.get(E.CATALOGUE_ENV)
        os.environ[E.CATALOGUE_ENV] = str(self._fixture_catalogue)
        self.addCleanup(self._restore_canon_fixture)
        self.state = self.dir / 'episode-state.json'
        for name in ('plan.md', 'comparison.md', 'lock.json', 'voice.mp3',
                     'package.zip'):
            (self.dir / name).write_bytes((name + '-bytes').encode())
        # CR PR #8 6f5: the fixture media are REAL encoded
        # videos carrying the checked statement text
        # ('Gold held fast', T_01) — the D6 rendered-hold
        # gate measures visibility from frames, so the
        # stage binding and the hold evidence derive from
        # the same encoded sample. sample.mp4 IS the D12
        # samples file (60 s; text in the first excerpt);
        # full.mp4 is the 8 s full film, text throughout.
        (self.dir / 'sample.mp4').write_bytes(
            self._fixture_video('samples'))
        (self.dir / 'full.mp4').write_bytes(
            self._fixture_video('full'))
        # Governed-chain kits (Batch 15 migration): a record
        # sealed by the current tooling is governed at the
        # seal, so a stepping-stone record must carry what a
        # production record carries. The text_lock artifact
        # is the narration the A4 proof reads — clean prose,
        # not the generic byte blob.
        (self.dir / 'lock.json').write_text(
            'The bank organized the silver pool. '
            'The window stayed shut.\n', encoding='utf-8')
        (self.dir / 'claim-ledger.csv').write_text(
            'id,claim\nC1,The bank organized the silver '
            'pool.\n', encoding='utf-8')
        (self.dir / 'review.md').write_text(
            'Review verdicts\nX1 PASS\nX2 PASS\n',
            encoding='utf-8')
        (self.dir / 'quotes-plan.json').write_text('[]')
        (self.dir / 'tts-journal.jsonl').write_text(
            json.dumps({'part': 1, 'take': 'main',
                        'status': 'OK'}) + '\n')
        self._write_alignment()
        # Era deletion family 4: the fixture preflight is a
        # current-writer (receipt + face era) record, so its
        # bound inputs are a real one-shot pair whose window
        # gates re-derive clean (the test_trust_model tiny
        # inputs shape).
        shotlist = {'fps': 30, 'shots': [{
            'shot_id': 'T_01', 'template': 'KineticStatement',
            'start_s': 0.0, 'end_s': 8.0,
            'start': 0.0, 'end': 8.0,
            'props': {'mode': 'words', 'cues': ['c1']},
            'words': [{'text': 'Gold', 'at': 0.5},
                      {'text': 'held', 'at': 1.0},
                      {'text': 'fast', 'at': 1.5}]}]}
        manifest = {'env': {'fps': 30, 'width': 1920,
                            'height': 1080},
                    'shots': [{
            'shot_id': 'T_01', 'template': 'KineticStatement',
            'frames': {'from': 0, 'to': 240},
            'elements': [{
                'kind': 'text', 'role': 'statement',
                'id': 't1', 'text': 'Gold held fast',
                'wordTimes': [{'w': 'Gold', 'at': 0.5},
                              {'w': 'held', 'at': 1.0},
                              {'w': 'fast', 'at': 1.5}],
                'frames': {'from': 15, 'to': 240},
                'revealStart': 15, 'revealEnd': 45,
                'holdTo': 240, 'wordCount': 3,
                'geometry': {'x': 100, 'y': 100, 'w': 800,
                             'h': 60, 'fontSize': 40},
                'bbox': {'x': 300, 'y': 420, 'w': 1320,
                         'h': 240},
                'window': {'reveal': [0.5, 1.5],
                           'out': 8.0}}]}]}
        sl = json.dumps(shotlist).encode()
        mf = json.dumps(manifest).encode()
        pool = json.dumps({'assets': {'doc1': {
            'license': 'PD',
            'license_provenance':
                'https://www.loc.gov/item/456/'}},
            'arkivism_searched': 'Y'}).encode()
        (self.dir / 'shotlist.json').write_bytes(sl)
        (self.dir / 'manifest.json').write_bytes(mf)
        (self.dir / 'pool.json').write_bytes(pool)
        sys.path.insert(0, str(E._frozen_tools_dir()))
        import window_gates as _wg
        _limits = json.loads(
            (E._frozen_src_dir() / 'limits.json')
            .read_text(encoding='utf-8'))
        _gates = _wg.compute(shotlist, manifest,
                             _limits)['window_gates']
        # Batch 16 era evidence: _pre_receipt_evidenced
        # requires the v2.2 writer's FULL characteristic
        # shape (every key, correctly typed) — the bare
        # version stamp this fixture once carried no
        # longer proves the era. Only the hashes the
        # binding legs resolve are real; the rest are
        # inert 64-hex values the legs never open.
        pf = {'version': '2.2', 'tool': 'still_preflight.py',
              'created': '2026-11-19T00:00:00+00:00', 'fps': 30,
              'pack_dir': 'stills-pack', 'stills_dir': 'stills',
              'shotlist_sha256': hashlib.sha256(sl).hexdigest(),
              'manifest_sha256': hashlib.sha256(mf).hexdigest(),
              'pool_sha256': hashlib.sha256(pool).hexdigest(),
              'adjudications_sha256': '0' * 64,
              'asr_words_sha256': '0' * 64,
              'cues_sha256': '0' * 64,
              'pack_sha256': '0' * 64,
              'probes': [], 'stills': {},
              # Era deletion family 4: rootfix + audio
              # bindings mandatory for every open entry —
              # the fixture preflight carries the current
              # writer's layers/sections/receipt.
              'layers': {name: 'PASS' for name in (
                  'geometry', 'layout', 'stills_pack',
                  'validator', 'window_gates', 'word_sync',
                  'assembly', 'band_fit', 'zoom_framing',
                  'endcard', 'audio_denylist',
                  'face_overlap')},
              'face_check': {'status': 'PASS', 'shots': []},
              'manifest_540p_sha256': hashlib.sha256(
                  mf).hexdigest(),
              'narration_sha256': hashlib.sha256(
                  (self.dir / 'lock.json')
                  .read_bytes()).hexdigest(),
              'zoom_framing': {'status': 'PASS',
                               'shots': [{'state': 'PASS'}]},
              'endcard': {'status': 'PASS',
                          'cards': [{'state': 'PASS'}],
                          'catalogue_sha256': hashlib.sha256(
                              self._fixture_catalogue
                              .read_bytes()).hexdigest()},
              'receipt': {
                  'exit_status': 'complete',
                  'git': {'dirty': False},
                  'config_sha256': hashlib.sha256(
                      (ROOT / 'TOOLCHAIN/FROZEN_FORMAT_V1'
                       / 'src/limits.json')
                      .read_bytes()).hexdigest(),
                  'tools': {
                      name: hashlib.sha256(
                          E._resolve_receipt_tool(
                              E._frozen_tools_dir(),
                              E._frozen_src_dir(), name)
                          .read_bytes()).hexdigest()
                      for name in
                      E.D6_GATE_MANIFEST['receipt_tools']
                      + ('face_overlap.py',)
                      + tuple(t for _, t in
                              E.ROOTFIX_LAYER_TOOLS)}},
              'window_gates': _gates,
              # D6 evidence scope (CR PR #8): measured
              # rendered-frame hold interval for the one
              # checked statement text — data-only PASS is
              # not hold evidence.
              'rendered_hold': {
                  'evidence': 'rendered-frames',
                  'film_sha256': self._sha('sample.mp4'),
                  'intervals': [{
                      'shot_id': 'T_01',
                      'element': 'T_01:statement',
                      'from_s': 1.75, 'to_s': 8.0,
                      'required_s': 0.3}]},
              'asset_mix': {'text_flat_pct': 0.0}}
        canon = (json.dumps(pf, sort_keys=True,
                            ensure_ascii=False, indent=2,
                            allow_nan=False) + '\n').encode()
        pf['record_sha256'] = hashlib.sha256(canon).hexdigest()
        (self.dir / 'preflight-record.json').write_text(
            json.dumps(pf), encoding='utf-8')
        (self.dir / 'triage.md').write_text(
            '# triage\n- Q route reads fine — ACCEPTED.\n',
            encoding='utf-8')
        # Era deletion family 5: the comparison seal
        # machine-checks typed transcript + comments
        # artifacts for every open entry — the fixture
        # packet carries the current writer's shape.
        (self.dir / 'transcripts').mkdir(exist_ok=True)
        _tr = b'competitor transcript text\n'
        (self.dir / 'transcripts' / 'competitor1.txt'
         ).write_bytes(_tr)
        (self.dir / 'transcripts' / 'manifest.json'
         ).write_text(json.dumps({'items': [{
             'type': 'transcript',
             'file': 'competitor1.txt',
             'origin': 'agent_fetched',
             'method': 'yt-dlp captions',
             'date': '2026-11-19',
             'sha256': hashlib.sha256(
                 _tr).hexdigest()}]}),
            encoding='utf-8')
        (self.dir / 'comments.json').write_text(
            json.dumps({'comments': [
                {'text': 'why did the bank close?'}]}),
            encoding='utf-8')
        _qtext = json.dumps({'questions': [
            {'qid': 'Q-G5'}, {'qid': 'Q-G4'}]})
        (self.dir / 'questions.json').write_text(
            _qtext, encoding='utf-8')
        (self.dir / 'stills-pack.json').write_text(
            json.dumps({
                'sheets': [{'file': 'sheet-00.jpg',
                            'sha256': hashlib.sha256(
                                b'sheet-bytes').hexdigest()}],
                'questions': 2,
                'questions_file': 'questions.json',
                'questions_sha256': hashlib.sha256(
                    _qtext.encode()).hexdigest()}),
            encoding='utf-8')
        (self.dir / 'sheet-00.jpg').write_bytes(b'sheet-bytes')
        # Era deletion family 6: the current writer's
        # shape for every open entry — record_stage
        # calls in fixtures carry the production-line
        # checklist + T6/M1/X8 bindings unless the test
        # supplies its own (gate classes judge refusals
        # through stage_rule_errors directly).
        self._orig_record_stage = E.record_stage
        E.record_stage = self._record_stage_current
        self.addCleanup(setattr, E, 'record_stage',
                        self._orig_record_stage)

    def _record_stage_current(self, path, stage, artifact,
                              recorded_by, on=None, **kw):
        packet = Path(path).parent
        if (packet == self.dir or self.dir in packet.parents) and \
                stage in E.LINE_CHECKLIST_ITEMS and \
                'line_checklist' not in kw:
            art_path = packet / artifact
            stub = {'artifact': artifact,
                    'sha256': hashlib.sha256(
                        art_path.read_bytes()).hexdigest()
                    if art_path.is_file() else 'a' * 64,
                    'date': on or '2026-11-19'}
            ep = None
            if Path(path).is_file():
                try:
                    ep = E._record_episode_number(
                        E.load(path))
                except Exception:
                    ep = None
            if ep is None:
                m = re.match(r'e(\d+)(?:-|$)', packet.name)
                ep = int(m.group(1)) if m else None
            ticks = typed_line_checklist(
                packet, stage, stub,
                episode=ep or 19,
                day=on or '2026-11-19')
            def bind(name):
                return {'status': 'done', 'evidence': {
                    'artifact': name,
                    'sha256': hashlib.sha256(
                        (packet / name).read_bytes()
                    ).hexdigest()}}
            for item, key in (('factual_pass',
                               'factual_review'),
                              ('cold_review',
                               'cold_review')):
                review = kw.get(key)
                if item in ticks and isinstance(
                        review, dict) and review.get(
                        'triage_ref') and (
                        packet / review['triage_ref']
                        ).is_file():
                    ticks[item] = bind(
                        review['triage_ref'])
            checks = kw.get('checks')
            if stage == 'voice' and isinstance(
                    checks, dict):
                journal = checks.get('tts_journal')
                if isinstance(journal, dict) and \
                        journal.get('artifact'):
                    jpath = packet / journal['artifact']
                    if jpath.is_file():
                        rows = [json.loads(line) for line
                                in jpath.read_text()
                                .splitlines()
                                if line.strip()]
                        dispatch = [r for r in rows
                                    if r.get('status') ==
                                    'DISPATCH']
                        if not dispatch:
                            rows.insert(0, {
                                'take': 'main', 'part': 1,
                                'status': 'DISPATCH',
                                'model':
                                    'gemini-3.8-flash-tts',
                                'voice': 'Charon',
                                'style': 'Investigative, '
                                         'conversational'})
                        else:
                            for r in dispatch:
                                r.setdefault(
                                    'model',
                                    'gemini-3.8-flash-tts')
                                r.setdefault('voice',
                                             'Charon')
                                r.setdefault(
                                    'style',
                                    'Investigative, '
                                    'conversational')
                        jpath.write_text(''.join(
                            json.dumps(r) + '\n'
                            for r in rows))
                        journal['sha256'] = hashlib.sha256(
                            jpath.read_bytes()).hexdigest()
                    if jpath.is_file():
                        ticks['narration_two_part'] = bind(
                            journal['artifact'])
                align = checks.get(
                    'narration_alignment')
                if isinstance(align, dict) and \
                        align.get('artifact') and (
                        packet / align['artifact']
                        ).is_file():
                    ticks['alignment_checked'] = bind(
                        align['artifact'])
            evidence = kw.get('evidence')
            if stage == 'text_lock' and isinstance(
                    evidence, dict) and evidence.get(
                    'quotes_plan') and (
                    packet / evidence['quotes_plan']
                    ).is_file():
                ticks['quotes_verified'] = bind(
                    evidence['quotes_plan'])
            if stage == 'scene_sample':
                if (packet / 'pool.json').is_file():
                    ticks['images_licences'] = bind(
                        'pool.json')
                preflight = kw.get('preflight') or \
                    'preflight-record.json'
                if (packet / preflight).is_file():
                    ticks['scenes_built'] = bind(preflight)
                if (packet / 'samples-manifest.json'
                        ).is_file():
                    ticks['sample_built'] = bind(
                        'samples-manifest.json')
            if stage == 'full_render' and art_path.is_file():
                ticks['render_complete'] = bind(artifact)
                try:
                    doc = json.loads(
                        art_path.read_text())
                except Exception:
                    doc = None
                run = (doc or {}).get('run_record') \
                    if isinstance(doc, dict) else None
                if isinstance(run, dict) and run.get(
                        'artifact') and (
                        packet / run['artifact']).is_file():
                    ticks['final_checks'] = bind(
                        run['artifact'])
            kw['line_checklist'] = ticks
            if stage == 'topic' and \
                    'demand_evidence' not in kw:
                kw['demand_evidence'] = stub.get(
                    'demand_evidence')
            if stage == 'comparison' and \
                    'comparison_evidence' not in kw:
                kw['comparison_evidence'] = stub.get(
                    'comparison_evidence')
            if stage == 'text_lock' and \
                    'claim_verification' not in kw:
                kw['claim_verification'] = stub.get(
                    'claim_verification')
        return self._orig_record_stage(
            path, stage, artifact, recorded_by, on, **kw)

    def cli_line_args(self, stage, artifact,
                      day='2026-11-22'):
        # Family 6 CLI shape: --line-checklist plus the
        # T6/M1/X8 binding file for the stage.
        if stage == 'voice':
            jpath = self.dir / 'tts-journal.jsonl'
            if jpath.is_file():
                rows = [json.loads(line) for line in
                        jpath.read_text().splitlines()
                        if line.strip()]
                if not any(r.get('take') == 'main' and
                           r.get('status') == 'DISPATCH'
                           for r in rows):
                    rows.insert(0, {
                        'part': 1, 'take': 'main',
                        'status': 'DISPATCH',
                        'model': 'gemini-3.8-flash-tts',
                        'voice': 'Charon',
                        'style': 'Investigative, '
                                 'conversational'})
                for r in rows:
                    if r.get('status') == 'DISPATCH':
                        r.setdefault(
                            'model',
                            'gemini-3.8-flash-tts')
                        r.setdefault('voice', 'Charon')
                        r.setdefault(
                            'style',
                            'Investigative, '
                            'conversational')
                jpath.write_text(''.join(
                    json.dumps(r) + '\n' for r in rows))
        stub = {'artifact': artifact,
                'sha256': self._sha(artifact)
                if (self.dir / artifact).is_file()
                else 'a' * 64,
                'date': day}
        ticks = typed_line_checklist(
            self.dir, stage, stub, day=day)
        def bind(name):
            return {'status': 'done', 'evidence': {
                'artifact': name,
                'sha256': self._sha(name)}}
        if stage == 'voice':
            ticks['narration_two_part'] = bind(
                'tts-journal.jsonl')
            ticks['alignment_checked'] = bind(
                'alignment.json')
        if stage == 'text_lock' and (
                self.dir / 'quotes-plan.json').is_file():
            ticks['quotes_verified'] = bind(
                'quotes-plan.json')
        line_file = self.dir / (
            'line-checklist-' + stage + '.json')
        line_file.write_text(json.dumps(ticks))
        args = ('--line-checklist', str(line_file))
        for key, flag in (
                ('demand_evidence', '--demand-evidence'),
                ('comparison_evidence',
                 '--comparison-evidence'),
                ('claim_verification',
                 '--claim-verification')):
            if stub.get(key) is not None:
                f = self.dir / (key + '.json')
                f.write_text(json.dumps(stub[key]))
                args += (flag, str(f))
        return args

    def _write_alignment(self):
        """A real narration-alignment/1 artifact over the
        fixture narration, built by the alignment module
        itself (the voice kit's sealed-alignment binding)."""
        import importlib.util
        tool = ROOT / 'TOOLCHAIN' / 'FROZEN_FORMAT_V1' \
            / 'tools' / 'narration_alignment.py'
        spec = importlib.util.spec_from_file_location(
            'narration_alignment_fixture', tool)
        na = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(na)
        narr = (self.dir / 'lock.json').read_bytes()
        words = narr.decode().replace('.', ' ').split()
        asr = {'words': [{'word': w, 'start': i * 0.4,
                          'end': i * 0.4 + 0.35}
                         for i, w in enumerate(words)]}
        art = na.seal(na.build_alignment(
            narr, json.dumps(asr).encode()))
        (self.dir / 'alignment.json').write_text(
            json.dumps(art), encoding='utf-8')

    _FIXTURE_VIDEOS = {}

    @classmethod
    def _fixture_video(cls, kind):
        # Encoded once per process: 960x540/30fps black
        # with 'Gold held fast' drawn large — OCR-readable
        # in every frame it is enabled in.
        if kind not in cls._FIXTURE_VIDEOS:
            dur, enable = (60, ":enable='lt(t,20)'") \
                if kind == 'samples' else (8, '')
            draw = ("drawtext=fontfile=/usr/share/fonts/"
                    "truetype/dejavu/DejaVuSans-Bold.ttf"
                    ":text='Gold held fast':fontsize=72"
                    ":fontcolor=white:x=(w-text_w)/2"
                    ":y=(h-text_h)/2" + enable)
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / (kind + '.mp4')
                subprocess.run(
                    ['ffmpeg', '-y', '-v', 'error', '-f',
                     'lavfi', '-i',
                     'color=c=black:s=960x540:r=30:d=%d'
                     % dur, '-vf', draw, '-c:v', 'libx264',
                     '-preset', 'ultrafast', '-crf', '18',
                     '-pix_fmt', 'yuv420p', str(out)],
                    check=True)
                cls._FIXTURE_VIDEOS[kind] = out.read_bytes()
        return cls._FIXTURE_VIDEOS[kind]

    def _sha(self, name):
        return hashlib.sha256(
            (self.dir / name).read_bytes()).hexdigest()

    def pin_clock(self, iso='2026-12-04T23:59:59+00:00'):
        """Pin the module clock for the whole test (see
        pinned_clock's fixture-repair note). The pin must
        cover the test's WHOLE chain: first seals are
        non-decreasing along the stage chain, so pinning
        one stage's seal below its predecessors' breaks
        the chain order (v2.11, Class DATE)."""
        from datetime import datetime
        moment = datetime.fromisoformat(iso)
        E._set_clock_for_tests(lambda: moment)
        self.addCleanup(E._set_clock_for_tests, None)

    def evidence_kit(self):
        """The governed text_lock evidence binding."""
        return {'claim_ledger': 'claim-ledger.csv',
                'independent_review': 'review.md',
                'quotes_plan': 'quotes-plan.json',
                'reviewer': 'test'}

    def voice_checks(self, count=1, repairs=0, log=None):
        """Governed voice checks: the counts plus the V1
        journal binding (a journal written for exactly
        `count` takes, so the counts and the journal agree)
        and the Class F sealed-alignment binding. The default
        count is 1: a fixture sealed by the current tooling is
        governed and, from SINGLE_TAKE_FROM (era-rule شورا
        decision, 2026-12-02), carries exactly one planned
        main; multi-take shapes belong to hand-built legacy
        entries of their era."""
        (self.dir / 'tts-journal.jsonl').write_text(
            ''.join(json.dumps({'part': i + 1, 'take': 'main',
                                'status': 'OK'}) + '\n'
                    for i in range(count))
            + ''.join(json.dumps({'part': 1,
                                  'take': f'r{i + 1}',
                                  'status': 'OK'}) + '\n'
                      for i in range(repairs)))
        checks = {'synthesis_requests': count,
                  'repair_requests': repairs,
                  'tts_journal': {
                      'artifact': 'tts-journal.jsonl',
                      'sha256': self._sha('tts-journal.jsonl')},
                  'narration_alignment': {
                      'artifact': 'alignment.json',
                      'sha256': self._sha('alignment.json')}}
        if log is not None:
            checks['repair_log'] = log
        return checks

    def repair_evidence(self, repairs=1):
        """A Decision-3-compliant governed voice evidence kit
        (v2.12 item 6): a journal whose repair takes stand on
        DEFECTIVE-DISCARDED adjudication rows for the takes
        they replace, with the final take ACCEPTED, and a
        hash-bound repair log holding exactly one Repair
        section per repair, each carrying its defect proof
        and post-repair verification."""
        rows = [{'part': 1, 'take': 'main', 'status': 'DISPATCH'},
                {'part': 1, 'take': 'main', 'status': 'OK'}]
        for k in range(1, repairs + 1):
            rows.append({'part': 1, 'take': f'r{k}',
                         'status': 'DISPATCH'})
            rows.append({'part': 1, 'take': f'r{k}',
                         'status': 'OK'})
        for take in ['main'] + [f'r{k}'
                                for k in range(1, repairs)]:
            rows.append({'part': 1, 'take': take,
                         'status': 'DEFECTIVE-DISCARDED'})
        if repairs:
            rows.append({'part': 1, 'take': f'r{repairs}',
                         'status': 'ACCEPTED'})
        (self.dir / 'tts-journal.jsonl').write_text(
            ''.join(json.dumps(r) + '\n' for r in rows),
            encoding='utf-8')
        sections = ['# Voice record\n']
        for k in range(1, repairs + 1):
            sections.append(
                f'\n### Repair {k} — whole-take regeneration\n\n'
                f'**Defect proof.** Proven defect {k}: the take '
                'misread a locked word, proven by two '
                'independent ASR passes.\n\n'
                '**Post-repair verification.** Replacement take '
                f'r{k} was adjudicated end to end with zero '
                'genuine deviations.\n')
        (self.dir / 'voice.md').write_text(''.join(sections),
                                           encoding='utf-8')
        return {'synthesis_requests': 1,
                'repair_requests': repairs,
                'tts_journal': {
                    'artifact': 'tts-journal.jsonl',
                    'sha256': self._sha('tts-journal.jsonl')},
                'narration_alignment': {
                    'artifact': 'alignment.json',
                    'sha256': self._sha('alignment.json')},
                'repair_log': {
                    'artifact': 'voice.md',
                    'sha256': self._sha('voice.md')}}

    def cold_kit(self, artifact):
        return {'file_sha256': self._sha(artifact),
                'routes': ['gemini-web'],
                'triage_ref': 'triage.md',
                'triage_sha256': self._sha('triage.md')}

    def stills_kit(self):
        return {'pack_ref': 'stills-pack.json',
                'pack_sha256': self._sha('stills-pack.json'),
                'routes': ['gemini-web'],
                'triage_ref': 'triage.md',
                'triage_sha256': self._sha('triage.md'),
                'muted_probe': {'questions': 2, 'results': [
                    {'qid': 'Q-G5', 'verdict': 'match'},
                    {'qid': 'Q-G4', 'verdict': 'mismatch',
                     'note': 'triage note'}]}}

    def factual_kit(self):
        # Era deletion family 4: D16 binds every open
        # scene_sample entry.
        return {'file_sha256': self.samples_sha(),
                'routes': ['fresh-eyes-agent'],
                'triage_ref': 'triage.md',
                'triage_sha256': self._sha('triage.md')}

    _D12_SAMPLES_BYTES = None

    def d12_artifact(self):
        """A D12-measurable scene-sample record in the
        fixture packet (era deletion family 3: D12 is
        measured for every open entry, so a scene_sample
        fixture must bind real samples). Encodes the
        960x540/30fps/60s samples once per process, writes
        samples.mp4 + the completion manifest + the
        scene-sample record naming them, and returns the
        record's artifact name. The manifest cues hash
        matches the fixture preflight record's."""
        # The same encoded sample the stage binding and
        # the rendered_hold evidence name (CR PR #8 6f5).
        raw = self._fixture_video('samples')
        (self.dir / 'samples.mp4').write_bytes(raw)
        sha = hashlib.sha256(raw).hexdigest()
        windows = [{'label': 'beginning', 'start_s': 0.0,
                    'end_s': 20.0},
                   {'label': 'middle', 'start_s': 288.81,
                    'end_s': 308.81},
                   {'label': 'end', 'start_s': 577.62,
                    'end_s': 597.62}]
        manifest = {
            'schema': 'timeledger.samples-completion-'
                      'manifest.v1',
            'episode_duration_s': 597.62,
            'inputs': {'cues': {
                'sha256': '0' * 64,
                'spans': [
                    {'span_start': 0.0, 'span_end': 100.0},
                    {'span_start': 100.0,
                     'span_end': 288.81},
                    {'span_start': 288.81,
                     'span_end': 308.81},
                    {'span_start': 308.81,
                     'span_end': 597.62}]}},
            'windows': windows,
            'outputs': {'samples': {'sha256': sha}}}
        mraw = json.dumps(manifest).encode()
        (self.dir / 'samples-manifest.json').write_bytes(mraw)
        doc = {'deliverable': {
            'file': 'samples.mp4', 'sha256': sha,
            'resolution': '960x540', 'fps': 30,
            'frames': 1800, 'duration_s': 60.0,
            'episode_duration_s': 597.62,
            'excerpts': [{'start_s': w['start_s'],
                          'end_s': w['end_s']}
                         for w in windows],
            'completion_manifest': {
                'file': 'samples-manifest.json',
                'sha256': hashlib.sha256(
                    mraw).hexdigest()}}}
        (self.dir / 'scene-sample-record.json').write_text(
            json.dumps(doc), encoding='utf-8')
        return 'scene-sample-record.json'

    def samples_sha(self):
        self.d12_artifact()
        return self._sha('samples.mp4')

    def _restore_sentinel(self):
        if self._old_sentinel is None:
            os.environ.pop(E.TEST_SENTINEL_ENV, None)
        else:
            os.environ[E.TEST_SENTINEL_ENV] = self._old_sentinel

    def _restore_register_env(self):
        if self._old_register_env is None:
            os.environ.pop(E.REGISTER_ENV, None)
        else:
            os.environ[E.REGISTER_ENV] = self._old_register_env

    def _restore_canon_fixture(self):
        E._canonical_catalogue_path = self._orig_canon_fixture
        if self._old_catalogue_env is None:
            os.environ.pop(E.CATALOGUE_ENV, None)
        else:
            os.environ[E.CATALOGUE_ENV] = self._old_catalogue_env

    def _write_catalogue(self, marked=False):
        doc = {'published': [], 'queue': [
            {'topic': 'Fixture Topic',
             'card_title': 'FIXTURE'}]}
        if marked:
            doc = E._catalogue_check().start_production(
                doc, 'Fixture Topic')
        self._fixture_catalogue.write_text(
            json.dumps(doc, indent=1, ensure_ascii=False)
            + '\n', encoding='utf-8')

    def record_topic(self, date='2026-11-19', **kw):
        # Era deletion family 4: the catalogue pair is
        # mandatory; reset the fixture catalogue to its
        # queue form so the marking lands on the identical
        # marked bytes the preflight hash binds.
        self._write_catalogue(marked=False)
        kw.setdefault('attestations', attest('topic'))
        kw.setdefault('backfill_register', 'W-BF')
        return E.record_stage(
            self.state, 'topic', 'plan.md', 'test', date,
            catalogue_topic='Fixture Topic',
            catalogue_path=str(self._fixture_catalogue),
            **kw)

    def record_all(self):
        self.record_topic()
        E.record_stage(self.state, 'comparison', 'comparison.md', 'test', '2026-11-19',
                       attestations=attest('comparison'),
                       backfill_register='W-BF')


class RecordAndVerify(EpisodeStateFixture):
    def test_record_order_enforced(self):
        with self.assertRaisesRegex(ValueError, "previous stage 'topic'"):
            E.record_stage(self.state, 'comparison', 'comparison.md', 'test')
        self.record_all()
        rec = E.load(self.state)
        self.assertEqual(rec['stages']['topic']['recorded_by'], 'test')
        self.assertEqual(rec['stages']['comparison']['date'], '2026-11-19')

    def test_verify_missing_stage_blocks(self):
        # Date pinned (date-bomb repair, 2026-12-06): an
        # undated topic record inherits the run date, and
        # from 2026-12-06 the catalogue-pair mandate (round
        # 4, E-F) fires on it before the leg under test.
        # The fixture models a pre-mandate record, so it
        # carries its date explicitly, like record_all.
        self.record_topic('2026-11-19')
        with self.assertRaisesRegex(ValueError, "'comparison' is not recorded"):
            E.verify_previous(self.state, 'text_lock')

    def test_verify_changed_artifact_blocks(self):
        self.record_all()
        (self.dir / 'comparison.md').write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
            E.verify_previous(self.state, 'text_lock')

    def test_verify_missing_artifact_blocks(self):
        self.record_all()
        (self.dir / 'comparison.md').unlink()
        with self.assertRaisesRegex(ValueError, 'artifact is missing'):
            E.verify_previous(self.state, 'text_lock')

    def test_verify_valid_passes(self):
        self.record_all()
        self.assertEqual(E.verify_previous(self.state, 'text_lock'), 'comparison')

    def test_tampered_record_blocks(self):
        self.record_all()
        text = self.state.read_text()
        self.state.write_text(text.replace('plan.md', 'forged.md'))
        with self.assertRaisesRegex(ValueError, 'altered since it was sealed'):
            E.load(self.state)

    def test_status_reports_stale(self):
        self.record_all()
        (self.dir / 'plan.md').write_bytes(b'changed')
        st = E.status(self.state)
        self.assertEqual(st['topic'], 'STALE')
        self.assertEqual(st['comparison'], 'recorded')
        self.assertEqual(st['voice'], 'missing')

    def test_enforce_near_legacy_is_inactive(self):
        # Only an explicit legacy marker keeps a record-less
        # episode's gates inactive (audit 2026-11-22, finding 2).
        (self.dir / E.LEGACY_MARKER).write_text(
            '{"episode": "legacy", "reason": "predates the record system"}',
            encoding='utf-8')
        self.assertIsNone(E.enforce_near([self.dir], 'voice'))

    def test_enforce_near_without_record_or_marker_fails_closed(self):
        with self.assertRaisesRegex(ValueError, 'fails closed'):
            E.enforce_near([self.dir], 'voice')

    def test_enforce_near_malformed_marker_fails_closed(self):
        (self.dir / E.LEGACY_MARKER).write_text('{}', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'malformed'):
            E.enforce_near([self.dir], 'voice')


class LibraryPin(EpisodeStateFixture):
    """Architecture migration step 6 (synthesis §5/§10): an
    episode's record names its pinned library version at the
    top level; the pin is set at creation, preserved by
    later records, covered by the seal, and immutable —
    re-pinning mid-episode is refused."""

    def test_pin_recorded_preserved_and_checkable(self):
        self.record_topic('2026-11-19', library_version='lib-2.12')
        rec = E.load(self.state)
        self.assertEqual(rec['library_version'], 'lib-2.12')
        E.record_stage(self.state, 'comparison', 'comparison.md',
                       'test', '2026-11-19',
                       attestations=attest('comparison'),
                       backfill_register='W-BF')
        rec = E.load(self.state)
        self.assertEqual(rec['library_version'], 'lib-2.12')
        E.verify_stage(self.state, 'comparison')

    def test_pin_immutable_mid_episode(self):
        self.record_topic('2026-11-19', library_version='lib-2.12')
        with self.assertRaisesRegex(ValueError, 'pinned to library'):
            E.record_stage(self.state, 'comparison',
                           'comparison.md', 'test', '2026-11-19',
                           attestations=attest('comparison'),
                           backfill_register='W-BF',
                           library_version='lib-2.13')

    def test_pin_tamper_breaks_the_seal(self):
        self.record_topic('2026-11-19', library_version='lib-2.12')
        text = self.state.read_text()
        self.state.write_text(text.replace('lib-2.12', 'lib-9.99'))
        with self.assertRaisesRegex(ValueError, 'altered since it was sealed'):
            E.load(self.state)

    def test_no_pin_stays_absent(self):
        # Date pinned (date-bomb repair, 2026-12-06): see
        # test_verify_missing_stage_blocks — a pre-mandate
        # fixture carries its date explicitly.
        self.record_topic('2026-11-19')
        rec = E.load(self.state)
        self.assertNotIn('library_version', rec)


class TextLockWiring(EpisodeStateFixture):
    def test_text_lock_blocked_without_comparison(self):
        from script_locks import text_lock
        script = self.dir / 'script.md'
        script.write_text('Narration words here.\n')
        # Date pinned (date-bomb repair, 2026-12-06): see
        # test_verify_missing_stage_blocks.
        self.record_topic('2026-11-19')
        with self.assertRaisesRegex(ValueError, "'comparison' is not recorded"):
            text_lock(script, 'a' * 64)

    def test_text_lock_blocked_on_changed_comparison(self):
        from script_locks import text_lock
        script = self.dir / 'script.md'
        script.write_text('Narration words here.\n')
        self.record_all()
        (self.dir / 'comparison.md').write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
            text_lock(script, 'a' * 64)

    def test_text_lock_gate_passes_with_valid_comparison(self):
        from script_locks import text_lock
        script = self.dir / 'script.md'
        script.write_text('Narration words here.\n')
        self.record_all()
        # The gate passes; the lock itself then fails for its own reasons
        # (no front lock/audit fixtures here) with a non-stage-gate error.
        with self.assertRaises(Exception) as ctx:
            text_lock(script, 'a' * 64)
        self.assertNotIn('Stage gate', str(ctx.exception))


class VoiceWiring(unittest.TestCase):
    def test_audioflow_run_enforces_voice_gate(self):
        source = (NATIVE / 'audioflow/workflow.py').read_text()
        self.assertIn("enforce_near([project['root']],'voice')", source)


class TtsJournalCli(EpisodeStateFixture):
    """v2.10 (lab F-VOICE-1): the CLI wrapper gains
    --tts-journal. A governed voice entry must bind
    checks.tts_journal {artifact, sha256}; before this flag
    the wrapper could not set it, so the documented CLI
    path could not seal a voice stage at all (the lab
    sealed through the core API instead)."""

    def _setup_through_text_lock(self):
        self.record_all()
        E.record_stage(self.state, 'text_lock', 'lock.json',
                       'test', '2026-11-19',
                       attestations=attest('text_lock'),
                       evidence=self.evidence_kit(),
                       backfill_register='W-BF')
        (self.dir / 'voice.mp3').write_bytes(b'voice-bytes')
        journal = (self.dir / 'tts-journal.jsonl')
        journal.write_text(
            json.dumps({'part': 1, 'take': 'main',
                        'status': 'OK'}) + '\n')
        att = self.dir / 'voice-attestations.json'
        att.write_text(json.dumps(attest('voice')))
        return journal, att

    def _run_cli(self, *extra):
        # Batch 15 migration: the CLI seals with the real
        # clock — the declared date names the fixture
        # backfill row, and a governed voice entry also
        # binds the sealed alignment (Class F), which the
        # base setUp built over the fixture narration.
        return subprocess.run(
            [sys.executable, '-B',
             str(ROOT / 'scripts/episode_state.py'),
             'record', str(self.state), 'voice', 'voice.mp3',
             '--by', 'test', '--date', '2026-11-25',
             '--backfill-register', 'W-BF',
             '--narration-alignment', 'alignment.json',
             '--synthesis-requests', '1',
             '--repair-requests', '0',
             *self.cli_line_args('voice', 'voice.mp3',
                                 '2026-11-25'),
             *extra],
            capture_output=True, text=True, cwd=self.dir)

    def test_cli_binds_tts_journal_and_seals(self):
        journal, att = self._setup_through_text_lock()
        r = self._run_cli('--tts-journal', 'tts-journal.jsonl',
                          '--attestations', str(att))
        self.assertEqual(r.returncode, 0, r.stderr)
        entry = E.load(self.state)['stages']['voice']
        self.assertEqual(
            entry['checks']['tts_journal'],
            {'artifact': 'tts-journal.jsonl',
             'sha256': hashlib.sha256(
                 journal.read_bytes()).hexdigest()})
        # v2.11 (Class M1, F-21): without the record's
        # directory the TTS-journal check cannot run and says
        # so; with it, the CLI-sealed entry verifies clean.
        errs = E.stage_rule_errors(E.load(self.state), 'voice')
        self.assertTrue(
            any(e.startswith('INCOMPLETE: ') for e in errs),
            errs)
        # v2.11 Batch 17 migration (B17-2): the clean verify
        # also passes the record's path, as production does.
        self.assertEqual(
            E.stage_rule_errors(E.load(self.state), 'voice',
                                base=self.dir,
                                record_path=self.state),
            [])

    def test_cli_without_tts_journal_cannot_seal_voice(self):
        _journal, att = self._setup_through_text_lock()
        r = self._run_cli('--attestations', str(att))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('tts_journal', r.stderr + r.stdout)


class RepairLogCli(EpisodeStateFixture):
    """v2.12 item 6 (remainder): the CLI wrapper gains the
    hash-bound --repair-log. Decision 3 made checks.repair_log
    a {artifact, sha256} binding for governed-era seals; the
    wrapper passed the bare string, so the documented CLI
    path could not seal a governed voice entry WITH repairs
    at all — E13's voice entry was recorded through the core
    API instead. These tests record a governed voice entry
    with one proven-defect repair through the CLI, exactly
    the shape that used to be impossible."""

    def _setup_with_repair(self):
        self.record_all()
        E.record_stage(self.state, 'text_lock', 'lock.json',
                       'test', '2026-11-19',
                       attestations=attest('text_lock'),
                       evidence=self.evidence_kit(),
                       backfill_register='W-BF')
        (self.dir / 'voice.mp3').write_bytes(b'voice-bytes')
        # The Decision-3 evidence kit: a journal whose repair
        # take stands on a DEFECTIVE-DISCARDED row for the main
        # it replaces with the final take ACCEPTED, and a
        # repair log with one Repair section carrying its
        # defect proof + post-repair verification.
        self.repair_evidence(1)
        att = self.dir / 'voice-attestations.json'
        att.write_text(json.dumps(attest('voice')))
        return att

    def _run_cli(self, *extra):
        return subprocess.run(
            [sys.executable, '-B',
             str(ROOT / 'scripts/episode_state.py'),
             'record', str(self.state), 'voice', 'voice.mp3',
             '--by', 'test', '--date', '2026-11-25',
             '--backfill-register', 'W-BF',
             '--narration-alignment', 'alignment.json',
             '--synthesis-requests', '1',
             '--repair-requests', '1',
             *self.cli_line_args('voice', 'voice.mp3',
                                 '2026-11-25'),
             *extra],
            capture_output=True, text=True, cwd=self.dir)

    def test_cli_binds_repair_log_and_seals(self):
        att = self._setup_with_repair()
        r = self._run_cli('--tts-journal', 'tts-journal.jsonl',
                          '--repair-log', 'voice.md',
                          '--attestations', str(att))
        self.assertEqual(r.returncode, 0, r.stderr)
        entry = E.load(self.state)['stages']['voice']
        self.assertEqual(
            entry['checks']['repair_log'],
            {'artifact': 'voice.md',
             'sha256': hashlib.sha256(
                 (self.dir / 'voice.md').read_bytes()).hexdigest()})
        self.assertEqual(
            E.stage_rule_errors(E.load(self.state), 'voice',
                                base=self.dir,
                                record_path=self.state),
            [])

    def test_cli_repairs_without_repair_log_advisory(self):
        # Family 5: repair-log presence was the V1
        # count block, now advisory at the seal; the
        # adjudicated journal rows still bind.
        att = self._setup_with_repair()
        r = self._run_cli('--tts-journal', 'tts-journal.jsonl',
                          '--attestations', str(att))
        self.assertEqual(r.returncode, 0, r.stderr)


class PublicationWiring(EpisodeStateFixture):
    def run_step(self):
        return subprocess.run(
            [sys.executable, '-B', str(ROOT / 'scripts/publication_step.py'),
             '--handoff', str(self.dir / 'handoff.json'), '--ledger', str(self.dir / 'ledger.json'),
             '--authored-json', str(self.dir / 'authored.json'), '--srt', str(self.dir / 'captions.srt'),
             '--srt-sha256', 'a' * 64, '--studio-release', 'fixture',
             '--studio-checksums', str(self.dir / 'SHA256SUMS'), '--checksums-sha256', 'b' * 64,
             '--fixture', '--out', str(self.dir / 'out')],
            capture_output=True, text=True)

    def test_publication_blocked_without_full_render(self):
        self.record_all()
        result = self.run_step()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("'full_render' is not recorded", result.stderr + result.stdout)

    def test_publication_gate_fails_closed_without_record(self):
        # Audit 2026-11-22, finding 2: a missing record used to
        # disable this gate silently; it now blocks, by design.
        result = self.run_step()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('no episode state record found',
                      result.stderr + result.stdout)


class StageRules(EpisodeStateFixture):
    """Stage hard rules (owner decision, 2026-11-20; docs/STAGE_RULES.md)."""

    def record_through_text_lock(self):
        self.record_all()
        E.record_stage(self.state, 'text_lock', 'lock.json', 'test', '2026-11-19',
                       attestations=attest('text_lock'),
                       evidence=self.evidence_kit(),
                       backfill_register='W-BF')

    def record_voice(self, count=1, repairs=0, log=None):
        # 2026-11-21: the first date the [K06] machine check binds
        # (MACHINE_RULE_EFFECTIVE_DATES); earlier entries predate it.
        E.record_stage(self.state, 'voice', 'voice.mp3', 'test', '2026-11-21',
                       checks=self.voice_checks(count, repairs, log),
                       attestations=attest('voice'),
                       backfill_register='W-BF')

    def test_new_record_is_rules_bound(self):
        self.record_all()
        self.assertEqual(E.load(self.state)['stage_rules'], E.RULES_MARKER)

    def test_record_without_attestations_seals(self):
        # Era deletion (2026-12-11): zero attestation
        # rules block in the one E19+ ruleset, so a
        # topic entry with no attestations field seals
        # (the fixture's pre-line declared date keeps
        # the line/demand legs out of this assertion).
        self.record_topic('2026-11-19', attestations=None)
        self.assertEqual(
            E.load(self.state)['stages']['topic']['artifact'],
            'plan.md')

    def test_attestation_line_is_refused(self):
        # Any attestation line — done, na or waived —
        # is refused: the rule is machine-enforced,
        # line-covered or advisory, never declared.
        for item in ({'rule': 'T1', 'status': 'done'},
                     {'rule': 'T2', 'status': 'done'},
                     {'rule': 'T1', 'status': 'na',
                      'reason': 'r'},
                     {'rule': 'T1', 'status': 'waived',
                      'waiver': 'W-OK'}):
            with self.assertRaisesRegex(
                    ValueError, 'attestation '
                    + item['rule'] + ' is not accepted'):
                self.record_topic('2026-11-19',
                                  attestations=[item])




    def test_voice_record_requires_journal_binding(self):
        # Family 5: the count is advisory; the journal
        # binding blocks a voice entry with no checks.
        self.record_through_text_lock()
        with self.assertRaisesRegex(ValueError, 'tts_journal'):
            E.record_stage(self.state, 'voice', 'voice.mp3', 'test',
                           attestations=attest('voice'))

    def test_voice_record_over_cap_advisory_at_seal(self):
        # Families 5+6: V1 count advisory, but the
        # production line's narration_two_part item decides
        # every open seal — six mains refuse.
        self.record_through_text_lock()
        with self.assertRaisesRegex(
                ValueError, 'narration_two_part'):
            self.record_voice(count=6)

    def test_voice_record_within_cap_passes_and_verifies(self):
        self.record_through_text_lock()
        self.record_voice(count=1)
        self.assertEqual(E.verify_stage(self.state, 'voice'), 'voice')
        self.assertEqual(E.verify_previous(self.state, 'scene_sample'), 'voice')

    def test_voice_mains_and_repairs_with_log_pass(self):
        # Owner counting ruling, 2026-11-20: the [K06] cap counts the
        # planned main takes; proven-defect repairs count separately
        # when the repair log is referenced. Under the single-take
        # tier the one planned main plus seven repairs still passes —
        # with the repairs standing on the Decision-3 evidence
        # (adjudicated journal rows, hash-bound repair log) the
        # fixture builds (v2.12 item 6).
        self.record_through_text_lock()
        E.record_stage(self.state, 'voice', 'voice.mp3', 'test',
                       '2026-11-21',
                       checks=self.repair_evidence(7),
                       attestations=attest('voice'),
                       backfill_register='W-BF')
        self.assertEqual(E.verify_stage(self.state, 'voice'), 'voice')
        self.assertEqual(E.verify_previous(self.state, 'scene_sample'), 'voice')

    def test_voice_bare_repair_log_reference_blocks(self):
        # A bare repair-log reference fails closed
        # (hash-bound binding, Decision 3) whatever
        # the advisory counts say.
        self.record_through_text_lock()
        with self.assertRaisesRegex(
                ValueError, 'checks.repair_log'):
            self.record_voice(count=6, repairs=7, log='voice.md')

    def test_voice_repairs_without_log_adjudication_blocks(self):
        # Repairs without the adjudicated journal rows
        # block on the repair binding.
        self.record_through_text_lock()
        with self.assertRaisesRegex(
                ValueError, 'DEFECTIVE-DISCARDED|ACCEPTED'):
            self.record_voice(count=1, repairs=3)

    def test_voice_missing_journal_binding_blocks(self):
        self.record_through_text_lock()
        with self.assertRaisesRegex(ValueError, 'tts_journal'):
            E.record_stage(self.state, 'voice', 'voice.mp3', 'test', '2026-11-21',
                           checks={'synthesis_requests': 1},
                           attestations=attest('voice'),
                       backfill_register='W-BF')

    def test_verify_blocks_a_resealed_rule_violation(self):
        self.record_through_text_lock()
        self.record_voice(count=1)
        record = E.load(self.state)
        record['stages']['voice']['checks']['synthesis_requests'] = 6
        record['state_sha256'] = E._seal(record)
        self.state.write_bytes(E._encode(record))
        with self.assertRaisesRegex(ValueError, 'violates hard rules'):
            E.verify_previous(self.state, 'scene_sample')
        with self.assertRaisesRegex(ValueError, 'violates hard rules'):
            E.verify_stage(self.state, 'voice')

    def test_comparison_and_scene_sample_are_transitions(self):
        # Scatter-audit Batch B: every stage with a
        # previous stage is an explicit transition target,
        # so verify_previous can gate starting comparison
        # (previous: topic) and scene_sample (previous:
        # voice) — and a missing/failed previous stage
        # blocks each.
        self.assertEqual(
            E.TRANSITIONS,
            ('comparison', 'text_lock', 'voice',
             'scene_sample', 'full_render',
             'final_package'))
        # No topic recorded yet: comparison may not start.
        record = {'schema': E.SCHEMA, 'episode': 'e19-fixture',
                  'stage_rules': E.RULES_MARKER,
                  'stages': {}}
        record['state_sha256'] = E._seal(record)
        self.state.write_bytes(E._encode(record))
        with self.assertRaisesRegex(
                ValueError, "previous stage 'topic'"):
            E.verify_previous(self.state, 'comparison')
        with self.assertRaisesRegex(
                ValueError, "previous stage 'voice'"):
            E.verify_previous(self.state, 'scene_sample')
        # A recorded-but-violating previous stage blocks
        # scene_sample too (voice resealed with a count
        # over the cap), not only a missing one.
        self.record_through_text_lock()
        self.record_voice(count=1)
        record = E.load(self.state)
        record['stages']['voice']['checks'][
            'synthesis_requests'] = 6
        record['state_sha256'] = E._seal(record)
        self.state.write_bytes(E._encode(record))
        with self.assertRaisesRegex(
                ValueError, 'violates hard rules'):
            E.verify_previous(self.state, 'scene_sample')
        # And a clean previous stage lets each transition
        # through the CLI's own choice list.
        result = subprocess.run(
            [sys.executable, '-B',
             str(ROOT / 'scripts/episode_state.py'),
             'verify', str(self.state), 'comparison'],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 0,
                         result.stderr)

    def test_markerless_record_is_judged_by_one_ruleset(self):
        # Era deletion: no marker, no grandfather exit.
        # Record topic+comparison, strip the marker,
        # and the open record still verifies under the
        # rules; recording the next stage re-stamps it.
        self.record_all()
        record = E.load(self.state)
        del record['stage_rules']
        record['state_sha256'] = E._seal(record)
        self.state.write_bytes(E._encode(record))
        self.assertEqual(E.verify_previous(self.state, 'text_lock'),
                         'comparison')
        E.record_stage(self.state, 'text_lock', 'lock.json', 'test',
                       '2026-11-19', evidence=self.evidence_kit(),
                       backfill_register='W-BF')
        self.assertEqual(E.load(self.state)['stage_rules'],
                         E.RULES_MARKER)


    def test_real_legacy_episode_records_still_verify(self):
        # E3/E4/E5 are pruned closed packets: summary on main,
        # packet bytes at the archive tag, never re-judged.
        self._restore_register_env()
        for n in (3, 4, 5):
            with self.subTest(episode=n):
                summary = closed_summary(n)
                self.assertEqual(summary['episode'], n)
                self.assertTrue(summary['archive_tag'])
                self.assertIn(summary['record'],
                              summary['manifest'])
                self.assertFalse(
                    (ROOT / summary['record']).exists())
                self.assertTrue(E._is_closed_packet(
                    ROOT / summary['record']))

    def test_stage_rules_doc_matches_code_tables(self):
        import re
        text = (ROOT / 'docs/STAGE_RULES.md').read_text(encoding='utf-8')
        doc = {}
        stage = None
        for line in text.splitlines():
            head = re.match(r'^## .*\(state stage: (\w+)\)', line)
            if head:
                stage = head.group(1)
                doc[stage] = {'machine': [], 'attestation': [],
                              'line': [], 'advisory': []}
                continue
            rule = re.match(r'^- ([A-Z]\d+) — .*\[(machine|attestation|line|advisory)\]', line)
            if rule and stage:
                doc[stage][rule.group(2)].append(rule.group(1))
        self.assertEqual(sorted(doc), sorted(E.STAGES))
        for stage in E.STAGES:
            with self.subTest(stage=stage):
                converted = set(
                    E.CONVERTED_ATTESTATION_RULES.get(
                        stage, ()))
                line_covered = set(
                    E.LINE_COVERED_ATTESTATION_RULES.get(
                        stage, ()))
                self.assertEqual(
                    set(doc[stage]['machine']),
                    set(E.MACHINE_RULES.get(stage, ()))
                    | converted)
                self.assertEqual(set(doc[stage]['line']),
                                 line_covered)
                self.assertEqual(
                    set(doc[stage]['attestation']), set())
                self.assertEqual(
                    set(doc[stage]['advisory']),
                    set(E.ADVISORY_ATTESTATION_RULES.get(
                        stage, ())))
        # Batch 3: converted / line-covered / advisory
        # partition the attestation table exactly,
        # every advisory rule named with its reason;
        # zero [attestation] blocking at E19+.
        att = {r for v in E.ATTESTATION_RULES.values()
               for r in v}
        conv = {r for v in
                E.CONVERTED_ATTESTATION_RULES.values()
                for r in v}
        line_cov = {r for v in
                    E.LINE_COVERED_ATTESTATION_RULES.values()
                    for r in v}
        kept = set(E.ADVISORY_ATTESTATION_REASONS)
        self.assertEqual(att, conv | line_cov | kept)
        self.assertFalse(conv & line_cov)
        self.assertFalse(conv & kept)
        self.assertFalse(line_cov & kept)
        self.assertTrue(all(
            reason.strip() for reason in
            E.ADVISORY_ATTESTATION_REASONS.values()))

    def test_cli_record_and_check(self):
        import json
        for stage in ('topic', 'comparison', 'text_lock'):
            att = self.dir / ('att-' + stage + '.json')
            att.write_text(json.dumps(attest(stage)), encoding='utf-8')
        def run(*args):
            return subprocess.run(
                [sys.executable, '-B', str(ROOT / 'scripts/episode_state.py'), *args],
                capture_output=True, text=True, cwd=str(self.dir))
        art = {'topic': 'plan.md', 'comparison': 'comparison.md',
               'text_lock': 'lock.json'}
        # Pin the entry date: 2026-11-22 is on/after the voice count
        # check's binding date (2026-11-21, so the blocked attempt
        # below still fails on synthesis_requests) and before
        # EVIDENCE_FROM (2026-11-23), so this happy-path fixture does
        # not fall under the text-lock evidence-binding rule, which
        # has its own dedicated tests. An unpinned 'today' made the
        # test calendar-bound: it started failing on 2026-11-23.
        # Batch 15 migration (CE-B15-B1): the CLI seals with
        # the real clock, so the pinned 2026-11-22 declared
        # date is a backfill and names the fixture register's
        # BACKFILL row (the base setUp's register env reaches
        # the subprocess by inheritance). A governed
        # text_lock binds its evidence and a governed voice
        # its journal + alignment — the base setUp's kit
        # files, passed here through the CLI's own flags.
        ev_file = self.dir / 'evidence.json'
        ev_file.write_text(json.dumps(self.evidence_kit()),
                           encoding='utf-8')
        self._write_catalogue(marked=False)
        for stage in ('topic', 'comparison', 'text_lock'):
            extra = ('--evidence', str(ev_file)) \
                if stage == 'text_lock' else (
                    '--catalogue-topic', 'Fixture Topic',
                    '--series-catalogue',
                    str(self._fixture_catalogue)) \
                if stage == 'topic' else ()
            result = run('record', str(self.state), stage, art[stage],
                         '--by', 'test', '--date', '2026-11-22',
                         '--backfill-register', 'W-BF', *extra,
                         *self.cli_line_args(stage, art[stage]),
                         '--attestations',
                         str(self.dir / ('att-' + stage + '.json')))
            self.assertEqual(result.returncode, 0, result.stderr)
        att = self.dir / 'att-voice.json'
        att.write_text(json.dumps(attest('voice')), encoding='utf-8')
        blocked = run('record', str(self.state), 'voice', 'voice.mp3',
                      '--by', 'test', '--date', '2026-11-22',
                      '--backfill-register', 'W-BF',
                      '--attestations', str(att))
        self.assertEqual(blocked.returncode, 2)
        self.assertIn('tts_journal', blocked.stderr)
        ok = run('record', str(self.state), 'voice', 'voice.mp3', '--by', 'test',
                 '--date', '2026-11-22',
                 '--backfill-register', 'W-BF',
                 '--synthesis-requests', '1', '--repair-requests', '0',
                 '--tts-journal', 'tts-journal.jsonl',
                 '--narration-alignment', 'alignment.json',
                 *self.cli_line_args('voice', 'voice.mp3'),
                 '--attestations', str(att))
        self.assertEqual(ok.returncode, 0, ok.stderr)
        checked = run('check', str(self.state), 'voice')
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertIn('Stage rules OK', checked.stdout)


class EraVoiceCeiling(EpisodeStateFixture):
    """Era deletion family 5: the V1 take count is
    advisory at the seal for every open entry (flip
    form); the counts still bind against the TTS
    journal and the repair log, and the production
    line's narration_two_part item decides at E19+."""

    def era_entry(self, declared, sealed_on, checks):
        """stage_rule_errors for a hand-built voice entry."""
        entry = {'artifact': 'voice.mp3',
                 'sha256': self._sha('voice.mp3'),
                 'date': declared, 'recorded_by': 'test',
                 'sealed_on': sealed_on,
                 'checks': checks,
                 'attestations': attest('voice')}
        record = {'schema': E.SCHEMA, 'episode': 'e19-fixture',
                  'stage_rules': E.RULES_MARKER, 'stages': {}}
        return E.stage_rule_errors(record, 'voice', entry,
                                   base=self.dir)

    def plain_checks(self, count, repairs=0, log=None):
        checks = {'synthesis_requests': count,
                  'repair_requests': repairs}
        if log is not None:
            checks['repair_log'] = log
        return checks

    def journal_checks(self, count, repairs=0):
        return self.voice_checks(count, repairs)

    def test_legacy_five_main_shape_is_advisory_at_seal(self):
        # Era deletion family 5: the count itself no
        # longer blocks the seal; journal/count
        # agreement still binds.
        errs = self.era_entry('2026-11-25', '2026-11-25',
                              self.journal_checks(5))
        self.assertFalse(any('single-take rule allows'
                             in e for e in errs), errs)

    def test_legacy_four_main_shape_is_advisory_at_seal(self):
        errs = self.era_entry('2026-11-25', '2026-11-25',
                              self.journal_checks(4))
        self.assertFalse(any('single-take rule allows'
                             in e for e in errs), errs)

    def test_over_one_main_advisory_at_every_date(self):
        errs = self.era_entry('2026-11-21', '2026-11-23',
                              self.plain_checks(6))
        self.assertFalse(any('single-take rule allows'
                             in e for e in errs), errs)
        # The journal binding still blocks: no journal
        # is bound for the claimed counts.
        self.assertTrue(any('tts_journal' in e
                            for e in errs), errs)

    def record_through_text_lock(self):
        self.record_all()
        E.record_stage(self.state, 'text_lock', 'lock.json', 'test',
                       '2026-11-19',
                       attestations=attest('text_lock'),
                       evidence=self.evidence_kit(),
                       backfill_register='W-BF')

    def record_governed_voice(self, count, repairs=0, log=None):
        E.record_stage(self.state, 'voice', 'voice.mp3', 'test',
                       '2026-11-21',
                       checks=self.voice_checks(count, repairs, log),
                       attestations=attest('voice'),
                       backfill_register='W-BF')

    def test_governed_entry_with_two_mains_advisory(self):
        # Families 5+6: count advisory, line decides —
        # two mains refuse at the seal.
        self.record_through_text_lock()
        with self.assertRaisesRegex(
                ValueError, 'narration_two_part'):
            self.record_governed_voice(2)

    def test_governed_entry_with_zero_mains_advisory(self):
        # Families 5+6: zero mains refuses via the
        # line's narration_two_part item.
        self.record_through_text_lock()
        with self.assertRaisesRegex(
                ValueError, 'narration_two_part'):
            self.record_governed_voice(0)

    def test_governed_entry_one_main_one_repair_passes(self):
        # E11's shape under the current evidence rules: one
        # planned main plus one proven-defect whole-take
        # repair, counted separately — the repair standing on
        # the adjudicated journal and the hash-bound repair
        # log (v2.12 item 6, Decision 3).
        self.record_through_text_lock()
        E.record_stage(self.state, 'voice', 'voice.mp3', 'test',
                       '2026-11-21',
                       checks=self.repair_evidence(1),
                       attestations=attest('voice'),
                       backfill_register='W-BF')
        self.assertEqual(E.verify_stage(self.state, 'voice'),
                         'voice')


    def test_closed_records_verify_hash_only(self):
        # E7/E8 are pruned: proof is summary hash + catalogue,
        # exercised end-to-end by _closed_packet_paths.
        self._restore_register_env()
        closed, errors = E._closed_packet_paths()
        self.assertEqual(errors, [])
        for n in (7, 8):
            self.assertIn(closed_summary(n)['record'], closed)

    def duplicate_main_detected(self, date):
        """Whether a journal with two OK 'main' rows for part 1
        is caught against a record claiming one planned main —
        at record time or at check time, either is detection."""
        self.record_through_text_lock()
        (self.dir / 'tts-journal.jsonl').write_text(
            json.dumps({'part': 1, 'take': 'main',
                        'status': 'OK'}) + '\n'
            + json.dumps({'part': 1, 'take': 'main',
                          'status': 'OK'}) + '\n')
        checks = {'synthesis_requests': 1, 'repair_requests': 0,
                  'tts_journal': {
                      'artifact': 'tts-journal.jsonl',
                      'sha256': self._sha('tts-journal.jsonl')},
                  'narration_alignment': {
                      'artifact': 'alignment.json',
                      'sha256': self._sha('alignment.json')}}
        try:
            E.record_stage(self.state, 'voice', 'voice.mp3',
                           'test', date, checks=checks,
                           attestations=attest('voice'),
                           backfill_register='W-BF')
        except ValueError as exc:
            return 'tts_journal' in str(exc)
        record = E.load(self.state)
        errs = E.stage_rule_errors(record, 'voice',
                                   base=self.dir,
                                   record_path=self.state)
        return any('tts_journal' in e for e in errs)

    def test_journal_duplicate_main_rows_are_detected(self):
        # FINDING (Notion's audit point, era draft 2026-12-02),
        # FIXED in v2.12 item 6 (Decision 2): _tts_journal_errors
        # used to collect completed main parts into a SET, so
        # two OK 'main' rows for part 1 collapsed into {1} and
        # verified against a record claiming one planned main.
        # The checker now counts rows: exactly one completed
        # main per part. This control was committed as an
        # expected failure while the hole stood; the marker
        # came off in the same commit as the fix.
        self.assertTrue(self.duplicate_main_detected('2026-11-25'))

    def test_journal_duplicate_main_rows_detected_narration_two_part(self):
        # The same duplicate-main journal at a later date
        # is detected too (one tier, every date).
        self.assertTrue(self.duplicate_main_detected('2026-11-30'))


class Waivers(EpisodeStateFixture):
    """Structured waivers (owner decision, 2026-11-22): an attestation
    answered 'waived' stands only on a matching exceptions-register row."""

    def setUp(self):
        super().setUp()
        self.register = self.dir / 'exceptions-register.json'
        self._old_env = os.environ.get(E.REGISTER_ENV)
        os.environ[E.REGISTER_ENV] = str(self.register)
        self.addCleanup(self._restore_env)
        # v2.6 (red-team C4): waiver scoping no longer skips
        # fixture registers, so fixture rows must name the
        # fixture record by its true register-relative path —
        # the same computation the gate itself performs.
        self.record_rel = self.state.resolve().relative_to(
            self.register.resolve().parents[1]).as_posix()
        self.write_register([
            register_row('W-OK'),
            register_row('W-OLD', expires='2026-11-01'),
            register_row('W-WRONGRULE', rule='X3'),
            # Batch 15 migration (CE-B15-B1): the setup
            # chains are historical; they name this row
            # as their backfill row.
            register_row('W-BF', rule='BACKFILL'),
        ])

    def _restore_env(self):
        if self._old_env is None:
            os.environ.pop(E.REGISTER_ENV, None)
        else:
            os.environ[E.REGISTER_ENV] = self._old_env

    def write_register(self, rows):
        import json
        rows = [dict(r, path=self.record_rel) for r in rows]
        self.register.write_text(
            json.dumps({'version': 1, 'exceptions': rows}),
            encoding='utf-8')

    def record_text_lock(self, x2):
        self.record_all()
        E.record_stage(self.state, 'text_lock', 'lock.json', 'test',
                       '2026-11-19',
                       attestations=[dict(rule='X2', **x2)],
                       evidence=self.evidence_kit(),
                       backfill_register='W-BF')

    def test_waived_attestation_line_is_refused(self):
        # Era deletion: a 'waived' attestation line is
        # refused even when its register row stands —
        # the attestation form itself is gone. Register
        # rows still excuse the checks that name them
        # (line items, T6/X8, D6/D15, backfill).
        with self.assertRaisesRegex(
                ValueError, 'attestation X2 is not accepted'):
            self.record_text_lock(
                {'status': 'waived', 'waiver': 'W-OK'})






    def test_ownerless_register_row_blocks(self):
        self.write_register([register_row('W-OK'),
                             register_row('W-NOOWNER', owner='')])
        with self.assertRaisesRegex(ValueError, 'empty owner'):
            self.record_text_lock({'status': 'waived', 'waiver': 'W-OK'})

    def test_one_renewal_row_is_allowed(self):
        # Restored 2026-12-11 (audit minor): era deletion
        # removed this positive guard; two rows for the same
        # rule+path (original + one renewal) load clean,
        # a third blocks (next test).
        self.write_register([register_row('W-A'),
                             register_row('W-B')])
        _by_id, errors = E._load_register()
        self.assertEqual(errors, [])

    def test_third_row_for_same_rule_and_path_blocks(self):
        self.write_register([register_row('W-A'), register_row('W-B'),
                             register_row('W-C')])
        with self.assertRaisesRegex(ValueError, 'at most one renewal row'):
            self.record_text_lock({'status': 'waived', 'waiver': 'W-A'})

    def test_unreadable_register_blocks(self):
        os.environ[E.REGISTER_ENV] = str(self.dir / 'missing-register.json')
        with self.assertRaisesRegex(ValueError,
                                    'exceptions register is unreadable'):
            self.record_text_lock({'status': 'waived', 'waiver': 'W-OK'})

    def markerless_record(self, day):
        return {'schema': E.SCHEMA, 'episode': 'e19-handmade', 'stages': {
            'topic': {'date': day, 'attestations': []},
            'text_lock': {'date': day, 'attestations': [
                {'rule': 'X2', 'status': 'waived',
                 'waiver': 'W-OK'}]}}}




class ExceptionsRegisterDocs(unittest.TestCase):
    """docs/exceptions-register.json is the single source
    (Batch A, 2026-12-10): STAGE_RULES.md carries a pointer,
    not a markdown copy of the rows."""

    def test_register_json_is_single_source(self):
        old = os.environ.pop(E.REGISTER_ENV, None)
        try:
            by_id, errors = E._load_register()
        finally:
            if old is not None:
                os.environ[E.REGISTER_ENV] = old
        self.assertEqual(errors, [])
        # W1-W4 dead rows deleted simplify round 3;
        # the register may legitimately be empty.
        self.assertIsInstance(by_id, dict)
        text = (ROOT / 'docs/STAGE_RULES.md').read_text(encoding='utf-8')
        section = text.split('## Exceptions register', 1)[1]
        self.assertIn('docs/exceptions-register.json', section)
        self.assertIn('single source', section)
        rows = [line for line in section.splitlines()
                if line.startswith('| W')]
        self.assertEqual([], rows)


class ClosedPacketsHashOnly(EpisodeStateFixture):
    """Closed packets (architecture-audit synthesis, 2026-12-03;
    migration step 2): a published episode's packet is verified
    by its recorded artifact hashes ONLY — never re-judged
    against the gate code on disk today. These tests are the
    standing form of the D6 attack that broke CI: edit a gate
    tool and every sealed packet re-opens. Against a closed
    packet that attack must change nothing."""

    def setUp(self):
        super().setUp()
        # Judged against the REAL closed list and the REAL
        # register anchoring (the record paths are
        # repository-relative; a fixture register would
        # re-anchor them out of the repository).
        self._restore_register_env()
        old = os.environ.pop(E.CLOSED_PACKETS_ENV, None)
        if old is not None:
            self.addCleanup(
                lambda: os.environ.__setitem__(
                    E.CLOSED_PACKETS_ENV, old))


    def test_closed_list_names_real_records(self):
        # Absence is never a pass: the list must be non-empty,
        # structurally clean, and every pruned entry must name
        # a real summary whose hash matches the list.
        closed, errors = E._closed_packet_paths()
        self.assertEqual(errors, [])
        self.assertTrue(closed)
        rows = json.loads(
            (ROOT / 'docs/ledger/closed-packets.json')
            .read_text(encoding='utf-8'))['closed']
        for row in rows:
            self.assertTrue(row['pruned'], row)
            raw = (ROOT / row['summary']).read_bytes()
            self.assertEqual(
                hashlib.sha256(raw).hexdigest(),
                row['summary_sha256'], row)
            self.assertFalse((ROOT / row['record']).exists(),
                             row)
            self.assertTrue(E._is_closed_packet(
                ROOT / row['record']), row)


    def test_every_closed_packet_verifies_hash_only(self):
        # Pruned proof for every entry: summary hash +
        # catalogue publication, no gate-code re-judging.
        rows = json.loads(
            (ROOT / 'docs/ledger/closed-packets.json')
            .read_text(encoding='utf-8'))['closed']
        self.assertEqual(
            E.closed_packet_proof_errors(rows, root=ROOT), [])
        self.assertEqual(len(rows), 15)


    def test_closed_verdict_never_consults_the_rule_set(self):
        # With rule re-derivation rigged to explode, a closed
        # packet copy still verifies hash-only.
        def boom(*args, **kwargs):
            raise AssertionError(
                'gate code consulted for a closed packet')
        original = E.stage_rule_errors
        E.stage_rule_errors = boom
        self.addCleanup(setattr, E, 'stage_rule_errors',
                        original)
        state = self._copied_e17_packet(closed=True)
        self.assertEqual(
            E.verify_stage(state, 'scene_sample'),
            'scene_sample')
        self.assertEqual(E.verify_stage(state, 'voice'),
                         'voice')


    def test_hash_only_still_catches_tampering(self):
        state = self._copied_e17_packet(closed=True)
        record = E.load(state)
        record['stages']['voice']['sha256'] = '0' * 64
        errors = E._all_artifacts_errors(record, state.parent)
        self.assertTrue(
            any("stage 'voice'" in e and 'changed' in e
                for e in errors), errors)
        self.assertTrue(E._chain_errors(record))


    def test_recording_into_a_closed_packet_is_refused(self):
        state = self._copied_e17_packet(closed=True)
        before = state.read_bytes()
        record = E.load(state)
        artifact = record['stages']['scene_sample']['artifact']
        with self.assertRaisesRegex(ValueError, 'is closed'):
            E.record_stage(state, 'full_render', artifact,
                           'test', '2026-12-11')
        self.assertEqual(state.read_bytes(), before)

    def _copied_e17_packet(self, closed):
        # Batch D2 lifecycle proof on a byte-copy of the real
        # frozen E17 packet: the SAME bytes judged closed
        # (listed in the closed-packets override) vs open
        # (not listed). The fixture register anchors the
        # record's repository-relative path inside the tmp
        # tree; the closed override is honoured only with
        # the test sentinel the fixture already sets.
        import shutil
        src = (ROOT / 'scripts/fixtures/closed-packets/e17')
        dst = self.dir / 'e17copy'
        shutil.copytree(src, dst)
        closed_list = self.dir / 'closed-packets.json'
        rel = (dst / 'episode-state.json').resolve().relative_to(
            self.register_path.resolve().parents[1]).as_posix()
        closed_list.write_text(json.dumps({'version': 1, 'closed': (
            [rel] if closed else [])}), encoding='utf-8')
        for env, value in (
                (E.REGISTER_ENV, str(self.register_path)),
                (E.CLOSED_PACKETS_ENV, str(closed_list))):
            old = os.environ.get(env)
            os.environ[env] = value
            self.addCleanup(
                lambda env=env, old=old: os.environ.pop(env, None)
                if old is None else os.environ.__setitem__(env, old))
        return dst / 'episode-state.json'

    def test_closed_copy_verifies_then_corruption_fails(self):
        # Hash-only is still a check, end to end through
        # verify_stage: the listed copy passes every stage,
        # one corrupted artifact byte fails it.
        state = self._copied_e17_packet(closed=True)
        self.assertTrue(E._is_closed_packet(state))
        for stage in E.load(state)['stages']:
            self.assertEqual(E.verify_stage(state, stage), stage)
        artifact = state.parent / 'narration.md'
        artifact.write_bytes(artifact.read_bytes() + b'tampered')
        with self.assertRaisesRegex(ValueError, 'changed|missing'):
            E.verify_stage(state, 'text_lock')

    def test_same_packet_open_is_judged_by_current_rules(self):
        # The lifecycle boundary itself: unlisted, the same
        # frozen bytes are an OPEN record and today's rules
        # judge them — E17's text_lock evidence files live
        # outside the frozen packet, so it blocks. Closed
        # membership, and only that, selects hash-only.
        state = self._copied_e17_packet(closed=False)
        self.assertFalse(E._is_closed_packet(state))
        with self.assertRaisesRegex(ValueError, 'violates hard rules'):
            E.verify_stage(state, 'text_lock')

    def test_closed_list_requires_proof_not_hand_edit(self):
        # Batch 4: appending a path to closed-packets.json
        # closes nothing by itself — the real list must prove
        # seal chain + publication record on every read.
        import json as _json
        rows = _json.loads(
            (ROOT / 'docs/ledger/closed-packets.json')
            .read_text(encoding='utf-8'))['closed']
        self.assertEqual(
            E.closed_packet_proof_errors(rows, root=ROOT), [])
        # The next episode beyond the catalogue cannot be
        # closed by hand-edit. (Red-team 2026-12-11: this
        # hard-coded E19, which would trip legitimate E19
        # scheduling/closure; derive the number from the
        # catalogue instead — it is always the first
        # episode with no publication record.)
        catalogue = _json.loads(
            (ROOT / 'docs/series-catalogue.json')
            .read_text(encoding='utf-8'))
        next_n = 1 + max(
            [e.get('n') or 0 for e in
             (catalogue.get('published') or [])
             + (catalogue.get('scheduled') or [])] or [0])
        errs = E.closed_packet_proof_errors(
            rows + [f'docs/ledger/task/e{next_n}-not-yet/'
                    'episode-state.json'], root=ROOT)
        self.assertTrue(any('no publication record' in e
                            for e in errs), errs)
        # A foreign path and a fabricated episode refuse.
        for bad in ('scripts/episode_state.py',
                    'docs/ledger/task/e99-fake/episode-state.json'):
            self.assertTrue(
                E.closed_packet_proof_errors([bad], root=ROOT),
                bad)

    def test_hand_closed_fake_episode_refuses(self):
        # Audit 2026-12-11 (2 voices): adding
        # {"n":20,"publish_date":...} to scheduled plus the
        # path to closed-packets.json made a fake E19/E20
        # hash-only with dummy stages and no line ticks.
        # Both audited shapes must refuse now: publish_date
        # alone, and video_id+publish_at with dummy stages.
        import json as _json, shutil
        for n, scheduled in (
                (19, {'n': 19, 'publish_date': '2026-12-19'}),
                (20, {'n': 20, 'publish_date': '2026-12-22'}),
                (20, {'n': 20, 'publish_date': '2026-12-22',
                      'video_id': 'dQw4w9WgXcQ',
                      'publish_at': '2026-12-22T21:00:00Z'})):
            root = self.dir / f'fakeroot{n}-{len(scheduled)}'
            dst = (root / 'docs/ledger/task'
                   / f'e{n}-fake')
            dst.mkdir(parents=True)
            (dst / 'dummy.json').write_text('{}', encoding='utf-8')
            import hashlib as _h
            sha = _h.sha256(b'{}').hexdigest()
            record = {'schema': E.SCHEMA,
                      'episode': f'e{n}-fake', 'stages': {
                stage: {'artifact': 'dummy.json',
                        'sha256': sha, 'date': '2026-12-11'}
                for stage in E.STAGES}}
            record['state_sha256'] = E._seal(record)
            (dst / 'episode-state.json').write_text(
                _json.dumps(record), encoding='utf-8')
            (root / 'docs/series-catalogue.json').write_text(
                _json.dumps({'published': [],
                             'scheduled': [scheduled]}),
                encoding='utf-8')
            row = (f'docs/ledger/task/e{n}-fake/'
                   'episode-state.json')
            errs = E.closed_packet_proof_errors([row], root=root)
            self.assertTrue(errs, (n, scheduled))
            self.assertTrue(
                any('no publication record' in e
                    or 'final_package' in e for e in errs),
                (n, scheduled, errs))

    def test_closed_proof_rejects_tampered_seal(self):
        # Same packet bytes, one stage entry altered after
        # sealing: the record seal no longer verifies, so
        # the packet cannot be listed closed.
        import json as _json, shutil
        src = (ROOT / 'scripts/fixtures/closed-packets/e17')
        root = self.dir / 'proofroot'
        dst = root / 'docs/ledger/task/e17-panic-1837'
        dst.parent.mkdir(parents=True)
        shutil.copytree(src, dst)
        # E17 published 2026-12-15: the fixture catalogue
        # carries it as published, not scheduled — a
        # scheduled publish_at in the past is stale by
        # design and made this test date-dependent.
        (root / 'docs/series-catalogue.json').write_text(
            _json.dumps({'published': [
                {'n': 17, 'topic': 'Panic of 1837',
                 'aliases': [],
                 'video_id': 'jcZus1fYLZM'}],
                'scheduled': []}),
            encoding='utf-8')
        row = ('docs/ledger/task/e17-panic-1837/'
               'episode-state.json')
        self.assertEqual(
            E.closed_packet_proof_errors([row], root=root), [])
        state = dst / 'episode-state.json'
        record = _json.loads(state.read_text(encoding='utf-8'))
        record['stages']['topic']['date'] = '2026-01-01'
        state.write_text(_json.dumps(record), encoding='utf-8')
        errs = E.closed_packet_proof_errors([row], root=root)
        self.assertTrue(any('seal does not verify' in e
                            for e in errs), errs)

    def test_fixture_records_are_never_closed(self):
        # The carve-out is keyed to the listed repository
        # paths only: an unlisted record (every fixture, every
        # open packet) keeps the full check set.
        self.assertFalse(E._is_closed_packet(self.state))
        self.assertFalse(E._is_closed_packet(None))


class RealRecordsUnchanged(EpisodeStateFixture):
    """Existing sealed records verify exactly as before the waiver
    mechanics landed (baseline captured 2026-11-22, pre-change)."""

    def setUp(self):
        super().setUp()
        # These tests judge REAL records against the REAL
        # register (its rows are path-scoped to the repo);
        # the base fixture register would re-scope them.
        self._restore_register_env()

    def test_real_rules_bound_e1_record_unchanged(self):
        summary = closed_summary(1)
        self.assertTrue(E._is_closed_packet(
            ROOT / summary['record']))
        self.assertTrue(summary['film_sha256'])
        self.assertEqual(summary['video_id'], 'QAsjhzQA2xg')


    def test_real_e6_record_current_baseline(self):
        summary = closed_summary(6)
        self.assertTrue(E._is_closed_packet(
            ROOT / summary['record']))
        self.assertTrue(summary['stages'])

class ColdReviewGate(EpisodeStateFixture):
    """Cold-review gate (owner decision, 2026-11-22; rule F7):
    a full_render entry must carry a cold_review record of
    the exact delivered file; the scene_sample web review
    is removed (era deletion family 4)."""

    TRIAGE_TEXT = ('# Cold-review triage (fixture)\n\n'
                   '- 00:01 caption clipped — ACCEPTED: fixed in the '
                   'template.\n'
                   '- 00:07 claimed seam — REJECTED: frame evidence '
                   'shows a designed cut.\n')

    def setUp(self):
        super().setUp()
        # This class's subject is the cold-review gate,
        # not the root-fix bindings: its chains seal in
        # the pre-binding era (see pinned_clock).
        self.pin_clock()
        (self.dir / 'cold-review-triage.md').write_text(
            self.TRIAGE_TEXT, encoding='utf-8')

    def record_through_voice(self):
        self.record_all()
        E.record_stage(self.state, 'text_lock', 'lock.json', 'test',
                       '2026-11-19', attestations=attest('text_lock'),
                       evidence=self.evidence_kit(),
                       backfill_register='W-BF')
        E.record_stage(self.state, 'voice', 'voice.mp3', 'test',
                       '2026-11-19',
                       checks=self.voice_checks(),
                       attestations=attest('voice'),
                       backfill_register='W-BF')

    def review(self, name, routes=('gemini-web', 'chatgpt-web')):
        import hashlib
        # The scene_sample media is the D12 samples file
        # (family 3); other stages keep the blob hash.
        sha = (self.samples_sha() if name == 'sample.mp4'
               else self._sha(name))
        # Era deletion family 5: structured triage
        # binds every open entry.
        triage = {'schema': 1, 'film_sha256': sha,
                  'findings': [{
                      'id': 'F1', 'disposition': 'REJECTED',
                      'evidence': 'frame evidence'}]}
        raw = (json.dumps(triage) + '\n').encode()
        (self.dir / 'cold-review-triage.json').write_bytes(raw)
        return {'file_sha256': sha,
                'routes': list(routes),
                'triage_ref': 'cold-review-triage.json',
                'triage_sha256': hashlib.sha256(
                    raw).hexdigest()}

    def record_sample(self, day='2026-11-22', **kw):
        kw.setdefault('factual_review', self.factual_kit())
        kw.setdefault('preflight', 'preflight-record.json')
        # Governed entries cannot attest the D6 machine
        # rule (the attest() helper carries the legacy
        # line; governed fixtures strip it, per its note).
        atts = [a for a in attest('scene_sample')
                if a['rule'] != 'D6']
        E.record_stage(self.state, 'scene_sample',
                       self.d12_artifact(), 'test',
                       day, attestations=atts, backfill_register='W-BF', **kw)

    def test_sample_needs_no_cold_review(self):
        self.record_through_voice()
        self.record_sample()
        self.assertEqual(E.verify_stage(self.state, 'scene_sample'),
                         'scene_sample')
        self.assertEqual(E.verify_previous(self.state, 'full_render'),
                         'scene_sample')

    def test_sample_with_cold_review_refused(self):
        self.record_through_voice()
        with self.assertRaisesRegex(ValueError,
                                    'removed, not made optional'):
            self.record_sample(cold_review=self.review('sample.mp4'))

    def _full_entry(self, review):
        import hashlib
        return {'artifact': 'full.mp4',
                'sha256': self._sha('full.mp4'),
                'cold_review': review}

    def test_cold_review_hash_mismatch_blocks(self):
        bad = self.review('full.mp4')
        bad['file_sha256'] = '0' * 64
        errs = E._cold_review_errors(
            'full_render', self._full_entry(bad), base=self.dir)
        self.assertTrue(any('does not match' in e for e in errs),
                        errs)

    def test_cold_review_any_independent_route_passes(self):
        # Era deletion family 5: no mandatory route at
        # any episode number.
        errs = E._cold_review_errors(
            'full_render',
            self._full_entry(self.review(
                'full.mp4', routes=('chatgpt-web',))),
            base=self.dir, ep_num=17)
        self.assertEqual(errs, [])

    def test_cold_review_without_triage_ref_blocks(self):
        bad = self.review('full.mp4')
        del bad['triage_ref']
        errs = E._cold_review_errors(
            'full_render', self._full_entry(bad), base=self.dir)
        self.assertTrue(any('triage_ref' in e for e in errs), errs)

    def write_render_chain(self):
        """The Batch 15–17 full-render chain, minted the
        only legitimate way: the real recorder
        (render_chunks) signs a run record with a
        throwaway key (INV-3), and the render record
        binds it by hash — the shape the final_gates
        binding demands of a governed full_render entry
        (a bare 'full.mp4' artifact is not a readable
        render record and refuses at item A before the
        cold-review check this class exists to test)."""
        import hashlib
        import importlib.util
        key = self.dir / 'throwaway-seal-key.txt'
        key.write_text('episode-state-fixture-key\n',
                       encoding='utf-8')
        old = os.environ.get('TAL_SEAL_HMAC_KEY_FILE')
        os.environ['TAL_SEAL_HMAC_KEY_FILE'] = str(key)
        self.addCleanup(self._restore_seal_env, old)
        tools = ROOT / 'TOOLCHAIN' / 'FROZEN_FORMAT_V1' / 'tools'
        spec = importlib.util.spec_from_file_location(
            'render_chunks', tools / 'render_chunks.py')
        rc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rc)
        film_sha = self._sha('full.mp4')
        checker_sha = hashlib.sha256(
            (tools / 'check_render.py').read_bytes()).hexdigest()
        rc.record_gate_outcomes(self.dir / 'run-record.json', [{
            'gate': 'final_gates',
            'check_id': 'final_gates:final', 'section': '',
            'outcome': 'PASS', 'file_sha256': film_sha,
            'spec_sha256': E._in_force_spec_sha256()}, {
            'gate': 'check_render',
            'check_id': 'check_render:checker', 'section': '',
            'outcome': 'PASS', 'checker_sha256': checker_sha,
            'film_sha256': film_sha,
            'detail': 'checker identity bound by the driver '
                      '(fixture, v2.12 hardening fix 9)'}])
        run_raw = (self.dir / 'run-record.json').read_bytes()
        (self.dir / 'full-render-record.json').write_text(
            json.dumps({'deliverable': {'file': 'full.mp4',
                                         'sha256': film_sha},
                        'gate_outcomes': [{
                            'gate': 'determinism_check',
                            'check_id': 'spot-check',
                            'outcome': 'PASS',
                            'probes_compared': 3}],
                        'run_record': {
                            'artifact': 'run-record.json',
                            'sha256': hashlib.sha256(
                                run_raw).hexdigest()}}),
            encoding='utf-8')

    @staticmethod
    def _restore_seal_env(old):
        if old is None:
            os.environ.pop('TAL_SEAL_HMAC_KEY_FILE', None)
        else:
            os.environ['TAL_SEAL_HMAC_KEY_FILE'] = old

    def test_full_render_without_cold_review_blocks(self):
        self.record_through_voice()
        self.record_sample()
        self.write_render_chain()
        with self.assertRaisesRegex(ValueError, 'cold_review record'):
            E.record_stage(self.state, 'full_render',
                           'full-render-record.json', 'test',
                           '2026-11-22',
                           attestations=attest('full_render'),
                       backfill_register='W-BF')
        E.record_stage(self.state, 'full_render',
                       'full-render-record.json', 'test',
                       '2026-11-22', attestations=attest('full_render'),
                       cold_review=self.review('full.mp4'),
                       stills_review=self.stills_kit(),
                       preflight='preflight-record.json',
                       backfill_register='W-BF')
        self.assertEqual(E.verify_stage(self.state, 'full_render'),
                         'full_render')
        self.assertEqual(E.verify_previous(self.state, 'final_package'),
                         'full_render')

    def test_sample_cold_review_exempt_at_every_date(self):
        # Era deletion family 4: the sample-stage web
        # review is removed at every date; the gate owes
        # no cold_review at scene_sample.
        import hashlib
        entry = {'artifact': 'sample.mp4',
                 'sha256': self._sha('sample.mp4'),
                 'date': '2026-11-21', 'recorded_by': 'test',
                 'sealed_on': '2026-11-21',
                 'attestations': attest('scene_sample')}
        record = {'schema': E.SCHEMA, 'episode': 'e19-fixture',
                  'stage_rules': E.RULES_MARKER, 'stages': {}}
        errs = E.stage_rule_errors(record, 'scene_sample', entry,
                                   base=self.dir)
        self.assertFalse(any('cold_review record' in e
                             for e in errs), errs)

    def test_markerless_record_faces_machine_rules(self):
        # Era deletion: markerless is not an exemption;
        # an open markerless scene_sample entry with no
        # preflight binding BLOCKS on D6/D15 like any
        # other open entry.
        import hashlib
        record = {'schema': E.SCHEMA, 'episode': 'e19-legacy', 'stages': {}}
        record['stages']['scene_sample'] = {
            'artifact': 'sample.mp4',
            'sha256': hashlib.sha256(
                (self.dir / 'sample.mp4').read_bytes()).hexdigest(),
            'date': '2026-11-19', 'recorded_by': 'test',
            'sealed_on': '2026-11-19T09:00:00+00:00'}
        errs = E.stage_rule_errors(record, 'scene_sample',
                                   base=self.dir)
        self.assertTrue(any('D6 is BLOCKED' in e for e in errs),
                        errs)


class FactualReviewGate(EpisodeStateFixture):
    """Factual-review gate (root-fix batch 2, 2026-12-04; rule
    D16): a scene_sample entry of an episode whose TOPIC entry
    is dated on or after 2026-12-05 must carry a factual_review
    record — the fresh-eyes factual viewer pass, hash-bound
    with the cold review's mechanism. Episodes begun before
    the date (E14, topic 2026-12-04) are never retro-blocked.

    The post-effective cases cannot be minted through
    record_stage today (a declared date in the future is
    refused — postdating is closed), so they drive the rule
    leg directly: a real sealed chain whose topic date is
    moved in memory to the post-effective era, judged by
    stage_rule_errors. The pre-effective case runs the full
    record path."""

    TRIAGE_TEXT = ('# Factual-pass triage (fixture)\n\n'
                   '- Reserve figure on the chart — ACCEPTED: '
                   'matches the claim ledger at the displayed '
                   'precision.\n'
                   '- EndCard promise — REJECTED as a finding: '
                   'the card names the queue head.\n')

    def setUp(self):
        super().setUp()
        # This class's subject is the D16 factual-review
        # gate (keyed to the TOPIC date, moved in memory
        # by the tests), not the root-fix bindings: its
        # chains seal in the pre-binding era (see
        # pinned_clock).
        self.pin_clock()
        (self.dir / 'factual-triage.md').write_text(
            self.TRIAGE_TEXT, encoding='utf-8')
        (self.dir / 'cold-triage.md').write_text(
            self.TRIAGE_TEXT, encoding='utf-8')

    def record_chain(self):
        self.record_all()
        E.record_stage(self.state, 'text_lock', 'lock.json',
                       'test', '2026-11-19',
                       attestations=attest('text_lock'),
                       evidence=self.evidence_kit(),
                       backfill_register='W-BF')
        E.record_stage(self.state, 'voice', 'voice.mp3', 'test',
                       '2026-11-19',
                       checks=self.voice_checks(),
                       attestations=attest('voice'),
                       backfill_register='W-BF')

    def factual(self, sha=None):
        import hashlib
        return {'file_sha256': sha or self.samples_sha(),
                'routes': ['fresh-eyes-agent'],
                'triage_ref': 'factual-triage.md',
                'triage_sha256': hashlib.sha256(
                    self.TRIAGE_TEXT.encode()).hexdigest()}

    def record_sample(self, **kw):
        kw.setdefault('preflight', 'preflight-record.json')
        atts = [a for a in attest('scene_sample')
                if a['rule'] != 'D6']
        E.record_stage(self.state, 'scene_sample',
                       self.d12_artifact(),
                       'test', '2026-11-22', attestations=atts,
                       backfill_register='W-BF', **kw)

    def post_effective_errors(self):
        record = E.load(self.state)
        record['stages']['topic']['date'] = '2026-12-05'
        entry = record['stages']['scene_sample']
        errors = E.stage_rule_errors(
            record, 'scene_sample', entry, base=self.dir,
            record_path=self.state)
        return [e for e in errors if 'factual' in e]

    def test_without_factual_review_blocks(self):
        # Era deletion family 4: D16 binds every open
        # entry, whatever the topic date.
        self.record_chain()
        with self.assertRaisesRegex(ValueError,
                                    'factual_review record'):
            self.record_sample()

    def test_with_factual_review_passes(self):
        self.record_chain()
        self.record_sample(factual_review=self.factual())
        self.assertEqual(self.post_effective_errors(), [])
        self.assertEqual(E.verify_stage(self.state,
                                        'scene_sample'),
                         'scene_sample')

    def test_factual_review_hash_mismatch_blocks(self):
        self.record_chain()
        with self.assertRaisesRegex(
                ValueError, 'factual_review.file_sha256'):
            self.record_sample(
                factual_review=self.factual(sha='0' * 64))


class StillsReviewGate(EpisodeStateFixture):
    """Stills review (owner decision, 2026-11-23; rules
    D14/F8; era deletion family 5): F8 is advisory at
    the seal for every open entry — the producer check
    (_stills_review_errors) still measures a bound
    stills_review record (pack hash, any independent
    route, triage, muted probe), and a stills_review
    bound at scene_sample is refused (D14 removal)."""

    TRIAGE_TEXT = ('# Stills-review triage (fixture)\n\n'
                   '- E7_13 route reads as overland — ACCEPTED: '
                   'route redrawn along the coast.\n'
                   '- E7_02 plate texture — REJECTED: period '
                   'engraving, frame evidence.\n')
    # The pack names its verified questions file (CR
    # PR #8 6f5): questions.json in the fixture packet
    # holds Q-G5/Q-G4, written by the shared setUp.
    _QUESTIONS_TEXT = json.dumps({'questions': [
        {'qid': 'Q-G5'}, {'qid': 'Q-G4'}]})
    PACK_TEXT = json.dumps({
        'sheets': [{'file': 'sheet-00.jpg',
                    'sha256': hashlib.sha256(
                        b'sheet-bytes').hexdigest()}],
        'questions': 2,
        'questions_file': 'questions.json',
        'questions_sha256': hashlib.sha256(
            _QUESTIONS_TEXT.encode()).hexdigest()}) + '\n'

    def setUp(self):
        super().setUp()
        (self.dir / 'stills-triage.md').write_text(
            self.TRIAGE_TEXT, encoding='utf-8')
        (self.dir / 'stills-pack.json').write_text(
            self.PACK_TEXT, encoding='utf-8')

    def stills(self, **overrides):
        import hashlib
        rec = {'pack_ref': 'stills-pack.json',
               'pack_sha256': hashlib.sha256(
                   self.PACK_TEXT.encode()).hexdigest(),
               'routes': ['gemini-web'],
               'triage_ref': 'stills-triage.md',
               'triage_sha256': hashlib.sha256(
                   self.TRIAGE_TEXT.encode()).hexdigest(),
               'muted_probe': {
                   'questions': 2,
                   'results': [
                       {'qid': 'Q-G5', 'verdict': 'match'},
                       {'qid': 'Q-G4', 'verdict': 'mismatch',
                        'note': 'route redrawn; re-probe recorded '
                                'in the triage'}]}}
        rec.update(overrides)
        return rec

    def entry(self, stage, day='2026-11-24', **kw):
        import hashlib
        name = 'sample.mp4' if stage == 'scene_sample' else 'full.mp4'
        e = {'artifact': name,
             'sha256': self._sha(name),
             'date': day, 'recorded_by': 'test', 'sealed_on': day,
             'attestations': attest(stage),
             'cold_review': {
                 'file_sha256': self._sha(name),
                 'routes': ['gemini-web'],
                 'triage_ref': 'stills-triage.md',
                 'triage_sha256': hashlib.sha256(
                     self.TRIAGE_TEXT.encode()).hexdigest()}}
        e.update(kw)
        return e

    def errors(self, stage, entry):
        if stage == 'full_render':
            # F8 advisory at the seal (family 5): judge
            # the producer check directly.
            return E._stills_review_errors(
                stage, entry, base=self.dir)
        record = {'schema': E.SCHEMA, 'episode': 'e19-fixture',
                  'stage_rules': E.RULES_MARKER, 'stages': {}}
        return E.stage_rule_errors(record, stage, entry, base=self.dir)

    def test_full_render_without_stills_advisory_at_seal(self):
        record = {'schema': E.SCHEMA, 'episode': 'e19-fixture',
                  'stage_rules': E.RULES_MARKER, 'stages': {}}
        errs = E.stage_rule_errors(
            record, 'full_render', self.entry('full_render'),
            base=self.dir)
        self.assertFalse(any('stills_review record' in e
                             for e in errs), errs)

    def test_sample_needs_no_stills(self):
        # Era deletion family 4: sample-stage stills web
        # review removed; F8 binds full_render only.
        errs = self.errors('scene_sample', self.entry('scene_sample'))
        self.assertFalse(any('stills_review record' in e
                             for e in errs), errs)

    def test_sample_with_stills_refused(self):
        e = self.entry('scene_sample',
                       stills_review=self.stills())
        # entry() also carries a cold_review; both
        # removals fire.
        errs = self.errors('scene_sample', e)
        self.assertTrue(any('D14' in x for x in errs), errs)

    def test_full_render_without_stills_blocks(self):
        errs = self.errors('full_render', self.entry('full_render'))
        self.assertTrue(any('stills_review record' in e for e in errs),
                        errs)

    def test_full_render_with_valid_stills_passes(self):
        e = self.entry('full_render', stills_review=self.stills())
        errs = self.errors('full_render', e)
        self.assertFalse(any('stills' in x for x in errs), errs)

    def test_pack_hash_mismatch_blocks(self):
        e = self.entry('full_render',
                       stills_review=self.stills(pack_sha256='0' * 64))
        errs = self.errors('full_render', e)
        self.assertTrue(any('pack_sha256' in e for e in errs), errs)

    def test_pack_ref_unresolvable_blocks(self):
        e = self.entry('full_render',
                       stills_review=self.stills(
                           pack_ref='no-such-pack.json'))
        errs = self.errors('full_render', e)
        self.assertTrue(any('pack_ref' in e for e in errs), errs)

    def test_routes_any_independent_route_passes(self):
        # Family 5: no mandatory route.
        e = self.entry('full_render',
                       stills_review=self.stills(routes=['chatgpt-web']))
        errs = self.errors('full_render', e)
        self.assertFalse(any('routes' in e for e in errs), errs)

    def test_probe_reading_count_mismatch_blocks(self):
        probe = {'questions': 2,
                 'results': [{'qid': 'Q-G5', 'verdict': 'match'}]}
        e = self.entry('full_render',
                       stills_review=self.stills(muted_probe=probe))
        errs = self.errors('full_render', e)
        self.assertTrue(any('muted_probe' in e for e in errs), errs)

    def test_probe_mismatch_without_note_blocks(self):
        probe = {'questions': 1,
                 'results': [{'qid': 'Q-G4', 'verdict': 'mismatch'}]}
        e = self.entry('full_render',
                       stills_review=self.stills(muted_probe=probe))
        errs = self.errors('full_render', e)
        self.assertTrue(any('triage note' in e for e in errs), errs)

    def test_stills_binds_at_every_date(self):
        # Era deletion family 3: the stills cutoff is
        # gone; a 2026-11-23 sample entry is judged by
        # D6/D15/D14 like any open entry.
        e = self.entry('scene_sample', day='2026-11-23')
        errs = self.errors('scene_sample', e)
        self.assertTrue(any('D6 is BLOCKED' in x for x in errs),
                        errs)

    def test_record_with_stills_refused_at_sample(self):
        # Era deletion family 4: the recorder refuses a
        # stills_review at scene_sample at every date.
        with pinned_clock():
            self.record_all()
            E.record_stage(self.state, 'text_lock', 'lock.json',
                           'test', '2026-11-19',
                           attestations=attest('text_lock'),
                           evidence=self.evidence_kit(),
                           backfill_register='W-BF')
            E.record_stage(self.state, 'voice', 'voice.mp3',
                           'test', '2026-11-19',
                           checks=self.voice_checks(),
                           attestations=attest('voice'),
                           backfill_register='W-BF')
            atts = [a for a in attest('scene_sample')
                    if a['rule'] != 'D6']
            with self.assertRaisesRegex(
                    ValueError, 'removed, not made optional'):
                E.record_stage(
                    self.state, 'scene_sample',
                    self.d12_artifact(), 'test', '2026-11-23',
                    attestations=atts,
                    factual_review=self.factual_kit(),
                    stills_review=self.stills(),
                    preflight='preflight-record.json',
                    backfill_register='W-BF')


class AuditFixes(EpisodeStateFixture):
    """Audit 2026-11-22 fixes: chain digests, date monotonicity,
    the shared previous-stage validation (item G), the triage
    receipt (item H), waiver path matching, the na ban for
    numeric rules (item M), the rules-vacuous status (item N),
    byte_source, and text-lock evidence binding."""

    def record_through_voice(self, voice_day='2026-11-19'):
        self.record_all()
        E.record_stage(self.state, 'text_lock', 'lock.json', 'test',
                       '2026-11-19', attestations=attest('text_lock'),
                       evidence=self.evidence_kit(),
                       backfill_register='W-BF')
        E.record_stage(self.state, 'voice', 'voice.mp3', 'test',
                       voice_day,
                       checks=self.voice_checks(),
                       attestations=attest('voice'),
                       backfill_register='W-BF')

    def test_record_seals_chain_and_sealed_on(self):
        self.record_through_voice()
        record = E.load(self.state)
        topic = record['stages']['topic']
        # First-seal governance (2026-11-24): the seal is a full
        # timestamp. v2.11 Batch 15 (CE-B15-B1, Hark C2): the
        # seal is the REAL clock, never the declared production
        # date — the declared date (2026-11-19, named as a
        # backfill through W-BF) survives only as entry['date'],
        # and the git cross-check polices the claim at verify
        # time.
        from datetime import datetime, timezone
        today = datetime.now(timezone.utc).date().isoformat()
        self.assertTrue(topic['sealed_on'].startswith(today + 'T'),
                        topic['sealed_on'])
        self.assertEqual(topic['date'], '2026-11-19')
        self.assertIsNone(topic['prev_digest'])
        self.assertEqual(record['stages']['comparison']['prev_digest'],
                         E._entry_digest(topic))
        # Tampering with an early entry (re-sealed) breaks the chain.
        record['stages']['topic']['recorded_by'] = 'forged'
        record['state_sha256'] = E._seal(record)
        self.state.write_bytes(E._encode(record))
        with self.assertRaisesRegex(ValueError, 'breaks the record chain'):
            E.verify_previous(self.state, 'text_lock')

    def forge_stage_date(self, stage, new_date):
        """Hand-edit a sealed entry's date and re-seal the record, so
        only the verify-side date discipline can catch it."""
        record = E.load(self.state)
        record['stages'][stage]['date'] = new_date
        record['state_sha256'] = E._seal(record)
        self.state.write_bytes(E._encode(record))

    def test_verify_rejects_forged_future_stage_date(self):
        # Round-1 finding 5 closed future dates on the write path;
        # the verify path must refuse them too (audit round 2, 7b).
        self.record_all()
        self.forge_stage_date('comparison', '2999-01-01')
        # The fixture record is identity-less, so the forged
        # line-era date also trips the production-line
        # fail-closed check (Batch B), which surfaces first;
        # either refusal proves the verify path rejects it.
        with self.assertRaisesRegex(
                ValueError, 'in the future|production line'):
            E.verify_previous(self.state, 'text_lock')

    def test_verify_rejects_forged_non_monotone_stage_date(self):
        self.record_all()
        self.forge_stage_date('comparison', '2026-11-18')
        with self.assertRaisesRegex(ValueError, 'precedes the previous'):
            E.verify_previous(self.state, 'text_lock')

    def test_record_rejects_backdated_and_future_stage_dates(self):
        self.record_all()
        with self.assertRaisesRegex(ValueError, 'precedes the previous stage'):
            E.record_stage(self.state, 'text_lock', 'lock.json', 'test',
                           '2026-11-18', attestations=attest('text_lock'))
        with self.assertRaisesRegex(ValueError, 'in the future'):
            E.record_stage(self.state, 'text_lock', 'lock.json', 'test',
                           '2999-01-01', attestations=attest('text_lock'))

    def test_record_rejects_rule_violating_previous_stage(self):
        # Item G: recording used to check only the previous stage's
        # hash; a rule-violating (but hash-intact) previous entry
        # must block the next record exactly as it blocks the gate.
        self.record_through_voice()
        record = E.load(self.state)
        record['stages']['text_lock']['attestations'] = [
            {'rule': 'X1', 'status': 'done'}]
        record['state_sha256'] = E._seal(record)
        self.state.write_bytes(E._encode(record))
        with self.assertRaisesRegex(ValueError, "previous stage 'text_lock'"):
            E.record_stage(self.state, 'voice', 'voice.mp3', 'test',
                           '2026-11-19',
                           checks={'synthesis_requests': 2,
                                   'repair_requests': 0},
                           attestations=attest('voice'),
                       backfill_register='W-BF')

    def _fixture_w1_register(self):
        # W1-W4 shipped rows deleted (simplify round 3,
        # closed episodes); scoping is judged on a
        # fixture row of the same shape.
        e1 = self.dir / 'e1-1929' / 'episode-state.json'
        e1.parent.mkdir(parents=True, exist_ok=True)
        rel = e1.resolve().relative_to(
            self.register_path.resolve().parents[1]
            ).as_posix()
        rows = json.loads(
            self.register_path.read_text(
                encoding='utf-8'))['exceptions']
        rows.append(register_row(
            'W1', rule='X2',
            path=rel + ' (text_lock stage only)'))
        self.register_path.write_text(json.dumps(
            {'version': 1, 'exceptions': rows}),
            encoding='utf-8')
        os.environ[E.REGISTER_ENV] = str(self.register_path)
        return e1

    def test_waiver_path_must_match_the_record(self):
        e1 = self._fixture_w1_register()
        e6 = self.dir / 'e6-wildcat' / 'episode-state.json'
        entry = {'date': '2026-11-20'}
        errors = E._waiver_errors(
            'text_lock', 'X2', {'waiver': 'W1'}, entry,
            record_path=e6)
        self.assertTrue(any('not this record' in e for e in errors),
                        errors)
        # W1 is E1's own row: on E1's path the waiver stands.
        self.assertEqual(
            E._waiver_errors('text_lock', 'X2',
                             {'waiver': 'W1'}, entry,
                             record_path=e1), [])

    def test_waiver_scoping_survives_the_register_env_override(self):
        # v2.6 (red-team C4): with EPISODE_STATE_EXCEPTIONS_REGISTER
        # set — even pointing at the REAL register — waiver
        # scoping used to vanish entirely: W1 (E1's row, text_lock
        # stage only) validated for any record at any stage.
        # Scoping must be identical with and without the override.
        entry = {'date': '2026-11-20'}
        e1 = self._fixture_w1_register()
        e9 = self.dir / 'e9-1971' / 'episode-state.json'
        old = os.environ.get(E.REGISTER_ENV)
        try:
            # (1) e9 citing W1 at text_lock -> BLOCKED (wrong record)
            errors = E._waiver_errors(
                'text_lock', 'X2', {'waiver': 'W1'}, entry,
                record_path=e9)
            self.assertTrue(any('not this record' in e
                                for e in errors), errors)
            # (2) W1 claimed at final_package -> BLOCKED (stage
            # scope), judged at the waiver check itself.
            errs = E._waiver_errors(
                'final_package', 'X2', {'waiver': 'W1'},
                {'date': '2026-11-20'}, record_path=e1)
            self.assertTrue(any('scoped to the text_lock stage only'
                                in e for e in errs), errs)
            # (3) the legitimate citation is unchanged: E1's own
            # record, text_lock, W1 stands — override or not.
            self.assertEqual(
                E._waiver_errors('text_lock', 'X2',
                                 {'waiver': 'W1'}, entry,
                                 record_path=e1), [])
            # (4) no record path -> the claim fails closed.
            errs = E._waiver_errors(
                'text_lock', 'X2', {'waiver': 'W1'},
                {'date': '2026-11-20'}, record_path=None)
            self.assertTrue(any('fails closed' in e for e in errs),
                            errs)
        finally:
            if old is None:
                os.environ.pop(E.REGISTER_ENV, None)
            else:
                os.environ[E.REGISTER_ENV] = old


    def test_status_names_recorded_and_release_states(self):
        import hashlib
        record = {'schema': E.SCHEMA, 'episode': 'e19-legacy', 'stages': {
            'topic': {'artifact': 'plan.md',
                      'sha256': hashlib.sha256(
                          b'plan.md-bytes').hexdigest(),
                      'date': '2026-11-19', 'recorded_by': 'test',
                      'sealed_on': '2026-11-19',
                      'prev_digest': None}}}
        record['state_sha256'] = E._seal(record)
        self.state.write_bytes(E._encode(record))
        # Era deletion family 6: markerless open record
        # judged by the one ruleset — a topic entry with
        # no demand evidence / line ticks is blocked.
        self.assertEqual(E.status(self.state)['topic'],
                         'blocked: T6')
        self.record_all()
        E.record_stage(self.state, 'text_lock', 'lock.json', 'test',
                       '2026-11-19', attestations=attest('text_lock'),
                       evidence=self.evidence_kit(),
                       byte_source={'repo': 'mojeroshd/Studio',
                                    'tag': 'test-fixture-01',
                                    'asset': 'lock.json'},
                       backfill_register='W-BF')
        (self.dir / 'lock.json').unlink()
        self.assertEqual(E.status(self.state)['text_lock'],
                         'in-release')
        # In-release defers the INTEGRITY question, not the
        # content checks: the artifact is absent but its
        # byte_source names where the sealed bytes live, and
        # the gate's boundary (R5-#5, post-E8 fix build)
        # verifies those bytes at the publication boundary
        # instead of raising 'missing or has changed' here —
        # the same treatment _all_artifacts_errors gives
        # every stage. Batch 15 migration (CE-B15-B1): the
        # entry is governed, so the narration proof and
        # quotes_plan checks bind, and per verify_stage's own
        # contract they BLOCK as INCOMPLETE when the bytes
        # they must read are absent — never as an integrity
        # failure.
        with self.assertRaisesRegex(ValueError, 'INCOMPLETE'):
            E.verify_stage(self.state, 'text_lock')
        try:
            E.verify_stage(self.state, 'text_lock')
        except ValueError as exc:
            self.assertNotIn('missing or has changed', str(exc))

    def test_absent_artifact_without_byte_source_fails_closed(self):
        # The in-release boundary is not a hole: an absent
        # artifact with NO byte_source still fails verify.
        self.record_all()
        E.record_stage(self.state, 'text_lock', 'lock.json', 'test',
                       '2026-11-19', attestations=attest('text_lock'),
                       evidence=self.evidence_kit(),
                       backfill_register='W-BF')
        (self.dir / 'lock.json').unlink()
        with self.assertRaisesRegex(ValueError, 'missing or '
                                    'has changed'):
            E.verify_stage(self.state, 'text_lock')

    def test_changed_artifact_with_byte_source_still_fails(self):
        # A PRESENT artifact whose bytes changed fails even
        # when a byte_source is recorded — the boundary covers
        # absence, never alteration.
        self.record_all()
        E.record_stage(self.state, 'text_lock', 'lock.json', 'test',
                       '2026-11-19', attestations=attest('text_lock'),
                       evidence=self.evidence_kit(),
                       byte_source={'repo': 'mojeroshd/Studio',
                                    'tag': 'test-fixture-01',
                                    'asset': 'lock.json'},
                       backfill_register='W-BF')
        (self.dir / 'lock.json').write_bytes(b'tampered-bytes')
        with self.assertRaisesRegex(ValueError, 'missing or '
                                    'has changed'):
            E.verify_stage(self.state, 'text_lock')

    def test_triage_receipt_must_resolve_and_match(self):
        # Pinned seals: the chain is authored in the
        # pre-rootfix-binding era — see pinned_clock's
        # fixture-repair note. (This class also carries
        # the real-clock seal test, so the pin is scoped
        # to this test only.)
        with pinned_clock():
            self._triage_receipt_must_resolve_and_match()

    def _triage_receipt_must_resolve_and_match(self):
        (self.dir / 'cold-review-triage.md').write_text(
            ColdReviewGate.TRIAGE_TEXT, encoding='utf-8')
        self.record_through_voice()
        import hashlib
        good = {'file_sha256': self.samples_sha(),
                'routes': ['gemini-web'],
                'triage_ref': 'cold-review-triage.md',
                'triage_sha256': hashlib.sha256(
                    ColdReviewGate.TRIAGE_TEXT.encode()).hexdigest()}
        atts = [a for a in attest('scene_sample')
                if a['rule'] != 'D6']
        E.record_stage(self.state, 'scene_sample',
                       self.d12_artifact(),
                       'test', '2026-11-22',
                       attestations=atts,
                       factual_review=good,
                       preflight='preflight-record.json',
                       backfill_register='W-BF')
        bad = dict(good, triage_sha256='0' * 64)
        with self.assertRaisesRegex(ValueError, 'triage_sha256'):
            E.record_stage(self.state, 'scene_sample',
                           self.d12_artifact(),
                           'test', '2026-11-22',
                           attestations=atts,
                           factual_review=bad,
                           preflight='preflight-record.json',
                       backfill_register='W-BF')
        missing = dict(good, triage_ref='no-such-triage.md')
        with self.assertRaisesRegex(ValueError, 'does not resolve'):
            E.record_stage(self.state, 'scene_sample',
                           self.d12_artifact(),
                           'test', '2026-11-22',
                           attestations=atts,
                           factual_review=missing,
                           preflight='preflight-record.json',
                       backfill_register='W-BF')

    def test_text_lock_evidence_binding(self):
        # Evidence keys are ROLE names (the production shape,
        # per EVIDENCE_ROLE_SCHEMAS); the artifact field names
        # the file. v2.11: the role-keyed shape also exercises
        # the content schemas the filename-keyed shape never
        # reached.
        (self.dir / 'review.md').write_text('review sheet\nPASS\n')
        (self.dir / 'ledger.csv').write_text('claim,status\nC01,SUPPORTED\n')
        self.record_all()
        import hashlib
        files = {role: {'artifact': name,
                        'sha256': hashlib.sha256(
                            (self.dir / name).read_bytes()).hexdigest()}
                 for role, name in (('independent_review', 'review.md'),
                                    ('claim_ledger', 'ledger.csv'))}
        entry = {'artifact': 'lock.json',
                 'sha256': hashlib.sha256(
                     b'lock.json-bytes').hexdigest(),
                 'date': '2026-11-23', 'recorded_by': 'test',
                 'attestations': attest('text_lock'),
                 'evidence': {'files': files,
                              'reviewer': 'Fixture Reviewer'}}
        record = {'schema': E.SCHEMA, 'episode': 'e19-fixture',
                  'stage_rules': E.RULES_MARKER,
                  'stages': {'text_lock': entry}}
        self.assertEqual(
            E._evidence_errors(self.dir, 'text_lock', entry), [])
        (self.dir / 'ledger.csv').write_text('claim,status\nC01,WRONG\n')
        errors = E._evidence_errors(self.dir, 'text_lock', entry)
        self.assertTrue(any('evidence' in e for e in errors), errors)
        no_evidence = dict(entry)
        del no_evidence['evidence']
        errors = E._evidence_errors(self.dir, 'text_lock', no_evidence)
        self.assertTrue(any('must bind its evidence' in e
                            for e in errors), errors)
        # v2.11 (Class M1, F-18): a role with no registered
        # content schema is INCOMPLETE, not silently unchecked.
        (self.dir / 'ledger.csv').write_text(
            'claim,status\nC01,SUPPORTED\n')
        mystery = dict(entry)
        mystery['evidence'] = {'files': {
            'unregistered_role': files['claim_ledger']},
            'reviewer': 'Fixture Reviewer'}
        errors = E._evidence_errors(self.dir, 'text_lock', mystery)
        self.assertTrue(any(e.startswith('INCOMPLETE: ')
                            for e in errors), errors)


class DateGovernance(EpisodeStateFixture):
    """Date governance (شورا decision, 2026-11-24; R5-#12/#29):
    applicability keys to the FIRST seal; a declared date more
    than 24 hours earlier than the first seal is refused without
    a register row; re-recording preserves the first seal;
    pre-cutoff entries keep the practice of their date."""

    def governed_entry(self, stage='topic', day='2026-11-25',
                       seal='2026-11-25T09:00:00+00:00', **kw):
        import hashlib
        name = 'plan.md'
        e = {'artifact': name,
             'sha256': hashlib.sha256(
                 (name + '-bytes').encode()).hexdigest(),
             'date': day, 'recorded_by': 'test', 'sealed_on': seal,
             'attestations': attest(stage)}
        e.update(kw)
        return e

    def errors(self, stage, entry):
        record = {'schema': E.SCHEMA, 'episode': 'e19-fixture',
                  'stage_rules': E.RULES_MARKER, 'stages': {}}
        # v2.11 Batch 17 migration (B17-2): production callers
        # always pass the record's path (register rows are
        # record-scoped for the backfill check now too).
        return E.stage_rule_errors(record, stage, entry,
                                   base=self.dir,
                                   record_path=self.state)

    def test_rerecord_preserves_first_seal(self):
        self.record_topic('2026-11-24')
        first = E.load(self.state)['stages']['topic']['sealed_on']
        self.assertIn('T', first)
        self.record_topic('2026-11-24')
        self.assertEqual(
            E.load(self.state)['stages']['topic']['sealed_on'], first)

    def test_backfilled_date_refused_for_governed_entry(self):
        e = self.governed_entry(day='2026-11-20')
        errs = self.errors('topic', e)
        self.assertTrue(any('more than 24 hours earlier' in x
                            for x in errs), errs)

    def test_backfill_with_register_row_passes(self):
        register = self.dir / 'exceptions-register.json'
        import json
        # v2.11 Batch 17 migration (B17-2): the row names this
        # record by its true register-relative path.
        record_rel = self.state.resolve().relative_to(
            register.resolve().parents[1]).as_posix()
        register.write_text(json.dumps({'version': 1, 'exceptions': [
            register_row('W-BF', rule='BACKFILL', path=record_rel,
                         expires='2027-02-20')]}), encoding='utf-8')
        old = os.environ.get(E.REGISTER_ENV)
        os.environ[E.REGISTER_ENV] = str(register)
        try:
            e = self.governed_entry(day='2026-11-20',
                                    backfill_register='W-BF')
            self.assertFalse(any('more than 24 hours' in x
                                 for x in self.errors('topic', e)))
            e2 = self.governed_entry(day='2026-11-20',
                                     backfill_register='W-NOPE')
            self.assertTrue(any('does not exist' in x
                                for x in self.errors('topic', e2)))
        finally:
            if old is None:
                os.environ.pop(E.REGISTER_ENV, None)
            else:
                os.environ[E.REGISTER_ENV] = old

    def test_within_24h_of_seal_passes(self):
        e = self.governed_entry(day='2026-11-24')
        self.assertFalse(any('more than 24 hours' in x
                             for x in self.errors('topic', e)))

    def test_old_shape_entry_keys_to_first_seal(self):
        # Era deletion: applicability keys to the first
        # seal at every date, and the backfill refusal
        # binds the old shape too (declared 2026-11-20,
        # sealed 2026-11-23, no register row named).
        e = self.governed_entry(day='2026-11-20', seal='2026-11-23')
        self.assertTrue(any('more than 24 hours' in x
                            for x in self.errors('topic', e)),
                        self.errors('topic', e))
        self.assertEqual(E._applicability_date(e).isoformat(),
                         '2026-11-23')


    def test_governed_applicability_keys_to_first_seal(self):
        e = self.governed_entry(day='2026-11-25',
                                seal='2026-11-26T09:00:00+00:00',
                                backfill_register='W-BF')
        self.assertEqual(E._applicability_date(e).isoformat(),
                         '2026-11-26')




class D6Machine(EpisodeStateFixture):
    """D6 machine rule (شورا decision, 2026-11-24; R5-#8):
    governed scene_sample entries read the hold verdict from
    the bound preflight record's window_gates.text_hold;
    grandfathered entries keep the D6 attestation."""

    def setUp(self):
        super().setUp()
        (self.dir / 'stills-triage.md').write_text(
            StillsReviewGate.TRIAGE_TEXT, encoding='utf-8')
        (self.dir / 'stills-pack.json').write_text(
            StillsReviewGate.PACK_TEXT, encoding='utf-8')

    def write_preflight(self, gates_marker='pass'):
        import hashlib, json
        if gates_marker == 'pass':
            # Era deletion family 4: a passing record is
            # the fixture's current-writer preflight
            # (receipt + face + rootfix + audio), already
            # written by setUp.
            raw = (self.dir / 'preflight-record.json') \
                .read_bytes()
            return {'artifact': 'preflight-record.json',
                    'sha256': hashlib.sha256(raw).hexdigest()}
        elif gates_marker == 'fail':
            data = {'window_gates': {'text_hold': {
                'status': 'fail', 'min_margin_s': -0.3,
                'violations': ['E9_01 hold 0.9s < 1.2s']}}}
        else:
            data = {'tool': 'still_preflight.py'}
        text = json.dumps(data)
        (self.dir / 'preflight-record.json').write_text(
            text, encoding='utf-8')
        return {'artifact': 'preflight-record.json',
                'sha256': hashlib.sha256(text.encode()).hexdigest()}

    def entry(self, day='2026-11-25', seal='2026-11-25T09:00:00+00:00',
              with_d6_line=False, **kw):
        import hashlib
        atts = [a for a in attest('scene_sample') if a['rule'] != 'D6']
        if with_d6_line:
            atts.insert(5, {'rule': 'D6', 'status': 'done'})
        e = {'artifact': 'sample.mp4',
             'sha256': self._sha('sample.mp4'),
             'date': day, 'recorded_by': 'test', 'sealed_on': seal,
             'attestations': atts,
             'cold_review': {
                 'file_sha256': self._sha('sample.mp4'),
                 'routes': ['gemini-web'],
                 'triage_ref': 'stills-triage.md',
                 'triage_sha256': hashlib.sha256(
                     StillsReviewGate.TRIAGE_TEXT.encode()).hexdigest()},
             'stills_review': {
                 'pack_ref': 'stills-pack.json',
                 'pack_sha256': hashlib.sha256(
                     StillsReviewGate.PACK_TEXT.encode()).hexdigest(),
                 'routes': ['gemini-web'],
                 'triage_ref': 'stills-triage.md',
                 'triage_sha256': hashlib.sha256(
                     StillsReviewGate.TRIAGE_TEXT.encode()).hexdigest(),
                 'muted_probe': {
                     'questions': 2,
                     'results': [
                         {'qid': 'Q-G5', 'verdict': 'match'},
                         {'qid': 'Q-G4', 'verdict': 'mismatch',
                          'note': 'triage note'}]}}}
        e.update(kw)
        return e

    def errors(self, entry):
        record = {'schema': E.SCHEMA, 'episode': 'e19-fixture',
                  'stage_rules': E.RULES_MARKER, 'stages': {}}
        return E.stage_rule_errors(record, 'scene_sample', entry,
                                   base=self.dir)

    def test_governed_without_preflight_binding_blocked(self):
        errs = self.errors(self.entry())
        self.assertTrue(any('D6 is BLOCKED' in x for x in errs), errs)

    def test_governed_preflight_without_window_gates_blocked(self):
        e = self.entry(preflight=self.write_preflight('none'))
        errs = self.errors(e)
        self.assertTrue(any('no window_gates.text_hold' in x
                            for x in errs), errs)

    def test_governed_preflight_pass_passes(self):
        e = self.entry(preflight=self.write_preflight('pass'))
        self.assertFalse(any('D6' in x for x in self.errors(e)),
                         self.errors(e))

    def test_data_only_pass_without_rendered_hold_incomplete(self):
        # CR PR #8 bad case: strip the rendered-frame hold
        # evidence, leaving the data-only window_gates PASS —
        # D6 must report INCOMPLETE, never accept it.
        import hashlib, json
        binding = self.write_preflight('pass')
        pf = json.loads((self.dir / 'preflight-record.json')
                        .read_text(encoding='utf-8'))
        del pf['rendered_hold']
        pf.pop('record_sha256', None)
        canon = (json.dumps(pf, sort_keys=True,
                            ensure_ascii=False, indent=2,
                            allow_nan=False) + '\n').encode()
        pf['record_sha256'] = hashlib.sha256(canon).hexdigest()
        text = json.dumps(pf)
        (self.dir / 'preflight-record.json').write_text(
            text, encoding='utf-8')
        binding['sha256'] = hashlib.sha256(
            text.encode()).hexdigest()
        errs = self.errors(self.entry(preflight=binding))
        self.assertTrue(
            any('INCOMPLETE' in x and 'rendered' in x
                for x in errs), errs)

    def rendered_hold_errors(self, mutate, **entry_kw):
        # Rebind the fixture preflight with a mutated
        # rendered_hold section (self-hash recomputed, as
        # the writer would), then read the D6 verdict.
        import hashlib, json
        binding = self.write_preflight('pass')
        pf = json.loads((self.dir / 'preflight-record.json')
                        .read_text(encoding='utf-8'))
        mutate(pf['rendered_hold'])
        pf.pop('record_sha256', None)
        canon = (json.dumps(pf, sort_keys=True,
                            ensure_ascii=False, indent=2,
                            allow_nan=False) + '\n').encode()
        pf['record_sha256'] = hashlib.sha256(canon).hexdigest()
        text = json.dumps(pf)
        (self.dir / 'preflight-record.json').write_text(
            text, encoding='utf-8')
        binding['sha256'] = hashlib.sha256(
            text.encode()).hexdigest()
        return self.errors(self.entry(preflight=binding,
                                      **entry_kw))

    def assert_rendered_incomplete(self, errs, needle):
        self.assertTrue(
            any('INCOMPLETE' in x and 'rendered' in x
                and needle in x for x in errs), errs)

    def test_rendered_hold_wrong_film_hash_incomplete(self):
        # CR PR #8 bad case: sufficient intervals measured
        # on another film — the hash must match the bound
        # scene-sample deliverable's measured hash.
        import hashlib
        errs = self.rendered_hold_errors(
            lambda rh: rh.update(film_sha256=hashlib.sha256(
                b'another-film').hexdigest()))
        self.assert_rendered_incomplete(
            errs, 'does not match the bound scene-sample '
                  'deliverable')

    def test_rendered_hold_unresolvable_deliverable(self):
        # CR PR #8 bad case: the bound deliverable is not
        # in the packet, so no measured hash exists to
        # join the intervals to — fail closed.
        import hashlib
        errs = self.rendered_hold_errors(
            lambda rh: None, artifact='missing-sample.mp4',
            sha256=hashlib.sha256(
                b'bytes not in packet').hexdigest())
        self.assert_rendered_incomplete(
            errs, 'cannot be resolved')

    def test_rendered_hold_unrelated_interval_incomplete(self):
        # CR PR #8 bad case: checked=1 satisfied by an
        # interval for NOT_A_SHOT/NOT_AN_ELEMENT while the
        # checked statement has no measured interval.
        errs = self.rendered_hold_errors(
            lambda rh: rh.update(intervals=[{
                'shot_id': 'NOT_A_SHOT',
                'element': 'NOT_AN_ELEMENT',
                'from_s': 0.0, 'to_s': 9.0,
                'required_s': 0.3}]))
        self.assert_rendered_incomplete(
            errs, 'names no text D6 checked')

    def test_rendered_hold_extra_interval_incomplete(self):
        # Coverage is exact: an unrelated interval beside
        # the checked text's own is still INCOMPLETE.
        def add_unrelated(rh):
            rh['intervals'].append({
                'shot_id': 'T_01', 'element': 'unrelated',
                'from_s': 0.0, 'to_s': 9.0,
                'required_s': 0.3})
        errs = self.rendered_hold_errors(add_unrelated)
        self.assert_rendered_incomplete(
            errs, 'names no text D6 checked')

    def test_rendered_hold_missing_interval_incomplete(self):
        errs = self.rendered_hold_errors(
            lambda rh: rh.update(intervals=[]))
        self.assert_rendered_incomplete(
            errs, 'no measured interval for checked text')

    def test_rendered_hold_understated_required_s(self):
        # CR PR #8 bad case: a two-word credit requires
        # 1.2 s under the limits; an interval of 0.3 s
        # declaring required_s=0.3 must not lower its own
        # threshold — the requirement derives from the
        # matched credit text.
        import hashlib, json
        shotlist = {'shots': [{
            'shot_id': 'S1', 'start': 0.0, 'end': 8.0,
            'props': {}}]}
        manifest = {'env': {'fps': 30}, 'shots': [{
            'shot_id': 'S1', 'elements': [{
                'kind': 'credit', 'id': 'cred',
                'text': 'Photo credit',
                'frames': {'from': 0, 'to': 90}}]}]}
        sl = json.dumps(shotlist).encode()
        mf = json.dumps(manifest).encode()
        (self.dir / 'credit-shotlist.json').write_bytes(sl)
        (self.dir / 'credit-manifest.json').write_bytes(mf)
        pf = {'shotlist_sha256': hashlib.sha256(
                  sl).hexdigest(),
              'manifest_sha256': hashlib.sha256(
                  mf).hexdigest(),
              'window_gates': {'text_hold': {
                  'status': 'PASS', 'checked': 1}},
              'rendered_hold': {
                  'evidence': 'rendered-frames',
                  'film_sha256': self._sha('sample.mp4'),
                  'intervals': [{
                      'shot_id': 'S1', 'element': 'cred',
                      'from_s': 0.0, 'to_s': 0.3,
                      'required_s': 0.3}]}}
        text = json.dumps(pf)
        (self.dir / 'preflight-record.json').write_text(
            text, encoding='utf-8')
        entry = self.entry(preflight={
            'artifact': 'preflight-record.json',
            'sha256': hashlib.sha256(
                text.encode()).hexdigest()})
        errs = E._d6_machine_errors(entry, base=self.dir)
        self.assert_rendered_incomplete(errs, '1.200s')

    def test_d6_checked_texts_derives_subjects_and_needs(self):
        # The subject set mirrors gate_text_hold: a credit
        # (two words -> the 1.2 s floor) and a window-bound
        # caption (four words -> 1.6 s), each with the
        # reading time derived from its matched text.
        import hashlib, json
        shotlist = {'shots': [{
            'shot_id': 'S1', 'start': 0.0, 'end': 8.0,
            'props': {'caption': {
                'text': 'Gold held fast now',
                'reveal': [0.0, 0.5], 'out': 8.0}}}]}
        manifest = {'env': {'fps': 30}, 'shots': [{
            'shot_id': 'S1', 'elements': [
                {'kind': 'credit', 'id': 'cred',
                 'text': 'Photo credit',
                 'frames': {'from': 0, 'to': 90}},
                {'kind': 'text', 'role': 'caption',
                 'id': 'cap', 'text': 'Gold held fast now',
                 'frames': {'from': 0, 'to': 240}}]}]}
        sl = json.dumps(shotlist).encode()
        mf = json.dumps(manifest).encode()
        (self.dir / 'subjects-shotlist.json').write_bytes(sl)
        (self.dir / 'subjects-manifest.json').write_bytes(mf)
        subjects, problem = E._d6_checked_texts(
            {'shotlist_sha256': hashlib.sha256(
                 sl).hexdigest(),
             'manifest_sha256': hashlib.sha256(
                 mf).hexdigest()}, self.dir)
        self.assertIsNone(problem)
        self.assertEqual(subjects, {('S1', 'cred'): 1.2,
                                    ('S1', 'cap'): 1.6})

    def test_rendered_hold_malformed_fields_incomplete(self):
        # CR PR #8 6f5 bad cases: a list-valued element
        # and an endpoint too large for a float must
        # return INCOMPLETE, never raise.
        errs = self.rendered_hold_errors(
            lambda rh: rh['intervals'][0].update(
                element=['T_01:statement']))
        self.assert_rendered_incomplete(errs, 'non-string')

    def test_rendered_hold_huge_endpoint_incomplete(self):
        errs = self.rendered_hold_errors(
            lambda rh: rh['intervals'][0].update(
                to_s=10 ** 400))
        self.assert_rendered_incomplete(errs, 'malformed')

    def test_rendered_hold_interval_outside_media(self):
        # A declared 61-63 s interval on the 60 s sample:
        # no frames exist there, however correct the
        # film hash is.
        errs = self.rendered_hold_errors(
            lambda rh: rh['intervals'][0].update(
                from_s=61.0, to_s=63.0))
        self.assert_rendered_incomplete(
            errs, 'past the bound media duration')

    def test_rendered_hold_declared_where_text_absent(self):
        # Inside the media but where the frames show no
        # such text (the fixture text ends at 20 s):
        # declared endpoints are not hold evidence.
        errs = self.rendered_hold_errors(
            lambda rh: rh['intervals'][0].update(
                from_s=30.0, to_s=32.0))
        self.assert_rendered_incomplete(
            errs, 'continuously')

    def test_fixture_hold_bound_to_recorded_sample(self):
        # CR PR #8 6f5: one encoded sample is the source
        # of the stage binding and the hold evidence.
        self.assertEqual(self.samples_sha(),
                         self._sha('sample.mp4'))
        pf = json.loads((self.dir / 'preflight-record.json')
                        .read_text(encoding='utf-8'))
        self.assertEqual(pf['rendered_hold']['film_sha256'],
                         self.samples_sha())

    def test_producer_measures_hold_from_frames(self):
        # The production path: record_stage's producer
        # measures the interval from the sample frames;
        # the verifier re-measures and accepts it.
        binding = self.write_preflight('pass')
        pf = json.loads((self.dir / 'preflight-record.json')
                        .read_text(encoding='utf-8'))
        entry = {'artifact': self.d12_artifact(),
                 'sha256': self._sha('scene-sample-record.json'),
                 'preflight': binding}
        section = E._produce_rendered_hold(
            entry, self.dir, pf, 'sample')
        self.assertIsNotNone(section)
        self.assertEqual(section['film_sha256'],
                         self.samples_sha())
        self.assertEqual(
            [(i['shot_id'], i['element'])
             for i in section['intervals']],
            [('T_01', 'T_01:statement')])
        self.assertIsNone(E._verify_rendered_hold(
            section, entry, self.dir, pf, 'sample'))

    def _two_subject_pf(self):
        # Two checked credits: one inside the first D12
        # excerpt, one between excerpts (no sample frame
        # of it exists).
        shotlist = {'shots': [
            {'shot_id': 'S1', 'start': 0.0, 'end': 8.0,
             'props': {}},
            {'shot_id': 'S2', 'start': 100.0, 'end': 108.0,
             'props': {}}]}
        manifest = {'env': {'fps': 30, 'width': 1920,
                            'height': 1080},
                    'shots': [
            {'shot_id': 'S1', 'elements': [{
                'kind': 'credit', 'id': 'cred',
                'text': 'Gold held fast',
                'bbox': {'x': 300, 'y': 420, 'w': 1320,
                         'h': 240},
                'frames': {'from': 30, 'to': 120}}]},
            {'shot_id': 'S2', 'elements': [{
                'kind': 'credit', 'id': 'cred',
                'text': 'Silver pool',
                'bbox': {'x': 300, 'y': 420, 'w': 1320,
                         'h': 240},
                'frames': {'from': 0, 'to': 90}}]}]}
        sl = json.dumps(shotlist).encode()
        mf = json.dumps(manifest).encode()
        (self.dir / 'two-shotlist.json').write_bytes(sl)
        (self.dir / 'two-manifest.json').write_bytes(mf)
        return {
            'shotlist_sha256': hashlib.sha256(sl).hexdigest(),
            'manifest_sha256': hashlib.sha256(mf).hexdigest(),
            'window_gates': {'text_hold': {
                'status': 'PASS', 'checked': 2}},
            'layers': {'audio_denylist': 'PASS'}}

    def test_sample_coverage_scoped_to_excerpts(self):
        # Sample time requires only the subjects in the
        # measured excerpts; the between-excerpts credit
        # cannot be evidenced by the sample.
        pf = self._two_subject_pf()
        entry = {'artifact': self.d12_artifact(),
                 'sha256': self._sha('scene-sample-record.json')}
        section = E._produce_rendered_hold(
            entry, self.dir, pf, 'sample')
        self.assertIsNotNone(section)
        self.assertEqual(
            [i['shot_id'] for i in section['intervals']],
            ['S1'])
        self.assertIsNone(E._verify_rendered_hold(
            section, entry, self.dir, pf, 'sample'))

    def test_full_coverage_requires_every_subject(self):
        # The full-render gate requires complete coverage
        # against the full film: the sample-scoped
        # section (S1 only) is INCOMPLETE there.
        pf = self._two_subject_pf()
        pf_text = json.dumps(pf)
        (self.dir / 'two-preflight.json').write_text(
            pf_text, encoding='utf-8')
        entry = {'artifact': 'full.mp4',
                 'sha256': self._sha('full.mp4'),
                 'preflight': {
                     'artifact': 'two-preflight.json',
                     'sha256': hashlib.sha256(
                         pf_text.encode()).hexdigest()},
                 'rendered_hold_full': {
                     'evidence': 'rendered-frames',
                     'film_sha256': self._sha('full.mp4'),
                     'intervals': [{
                         'shot_id': 'S1', 'element': 'cred',
                         'from_s': 1.0, 'to_s': 4.0}]}}
        errs = E._full_render_preflight_errors(
            {'episode': 'e19-fixture', 'stages': {}},
            entry, self.dir)
        self.assertTrue(any('INCOMPLETE' in x
                            and 'S2' in x for x in errs),
                        errs)

    def _credit_pf(self, credits, checked=None,
                   frames_to=120, frames_from=0):
        # credits: [(shot_id, text, bbox)] one shot each,
        # frames frames_from-frames_to (0-4 s at 30 fps
        # default).
        shotlist = {'shots': [
            {'shot_id': sid, 'start': 0.0, 'end': 8.0,
             'props': {}} for sid, _t, _b in credits]}
        manifest = {'env': {'fps': 30, 'width': 1920,
                            'height': 1080},
                    'shots': [
            {'shot_id': sid, 'elements': [{
                'kind': 'credit', 'id': 'cred',
                'text': text, 'bbox': bbox,
                'frames': {'from': frames_from,
                           'to': frames_to}}]}
            for sid, text, bbox in credits]}
        sl = json.dumps(shotlist).encode()
        mf = json.dumps(manifest).encode()
        (self.dir / 'region-shotlist.json').write_bytes(sl)
        (self.dir / 'region-manifest.json').write_bytes(mf)
        return {
            'shotlist_sha256': hashlib.sha256(sl).hexdigest(),
            'manifest_sha256': hashlib.sha256(mf).hexdigest(),
            'window_gates': {'text_hold': {
                'status': 'PASS',
                'checked': checked or len(credits)}},
            'layers': {'audio_denylist': 'PASS'}}

    def test_same_text_other_region_does_not_certify(self):
        # CR PR #8 review 6429625073: the same text in
        # two elements — whole-frame tokens certified
        # both. The film shows 'Gold held fast' centred;
        # the second credit's region is an empty corner,
        # so only the centred element may measure.
        centre = {'x': 300, 'y': 420, 'w': 1320, 'h': 240}
        corner = {'x': 0, 'y': 0, 'w': 480, 'h': 200}
        pf = self._credit_pf([
            ('S1', 'Gold held fast', centre),
            ('S2', 'Gold held fast', corner)])
        entry = {'artifact': 'full.mp4',
                 'sha256': self._sha('full.mp4')}
        section = E._produce_rendered_hold(
            entry, self.dir, pf, 'full')
        self.assertIsNotNone(section)
        self.assertEqual(
            [i['shot_id'] for i in section['intervals']],
            ['S1'], section)
        # Declaring both intervals is refused: the
        # frames do not show S2 in its region.
        forged = dict(section)
        forged['intervals'] = section['intervals'] + [{
            'shot_id': 'S2', 'element': 'cred',
            'from_s': 0.0, 'to_s': 4.0, 'required_s': 1.2}]
        problem = E._verify_rendered_hold(
            forged, entry, self.dir, pf, 'full')
        self.assertIsNotNone(problem)
        self.assertIn('S2', problem)

    def test_hold_tokens_preserve_marks_and_letters(self):
        # CR PR #8 review 6432180098: '-9%' tokenised to
        # ['9'], so a frame showing bare '9' credited
        # the checked '-9%'. Signs, currency, percent
        # and single-letter words are content on BOTH
        # sides (one shared tokeniser); missing content
        # stays unmatched (incomplete), never a pass.
        self.assertEqual(E._hold_tokens('-9%'), ['-9%'])
        self.assertEqual(E._hold_tokens('−9 %'), ['-9%'])
        self.assertEqual(E._hold_tokens('$5'), ['$5'])
        self.assertEqual(E._hold_tokens('5%'), ['5%'])
        self.assertEqual(E._hold_tokens('+9'), ['+9'])
        self.assertEqual(E._hold_tokens('A gold I'),
                         ['a', 'gold', 'i'])
        for checked, shown in (('-9%', '9'), ('$5', '5'),
                               ('5%', '5'), ('+9', '9'),
                               ('A GOLD', 'GOLD')):
            self.assertFalse(
                set(E._hold_tokens(checked))
                <= set(E._hold_tokens(shown)),
                (checked, shown))
            self.assertTrue(
                set(E._hold_tokens(checked))
                <= set(E._hold_tokens(checked)))

    def test_hold_words_in_padding_do_not_credit(self):
        # CR PR #8 review 6432180098 (architecture
        # Major): the same words inside the padded crop
        # but with word-box centres OUTSIDE the
        # element's own unpadded bbox (another surface /
        # underlying imagery) must not credit the
        # element; centres inside must. Deterministic
        # tesseract TSV through the real crop geometry:
        # env=frame 960x540, bbox y 278..338, padded
        # crop y 266..350 upscaled x(240/84), so the
        # unpadded rect starts at crop y ~34 — word
        # boxes at y 0..30 sit in the padding, boxes at
        # y 80..120 sit inside.
        from PIL import Image
        from types import SimpleNamespace
        from unittest import mock
        frame = self.dir / 'pad-frame.png'
        Image.new('L', (960, 540), 0).save(frame)
        bbox = {'x': 280, 'y': 278, 'w': 420, 'h': 60}
        env = {'width': 960, 'height': 540, 'fps': 30}

        def tsv(top, words=('Gold', 'held', 'fast')):
            rows = ['level\tpage_num\tblock_num\t'
                    'par_num\tline_num\tword_num\tleft\t'
                    'top\twidth\theight\tconf\ttext']
            for i, w in enumerate(words):
                rows.append(
                    '5\t1\t1\t1\t1\t%d\t%d\t%d\t120\t%d'
                    '\t95\t%s'
                    % (i + 1, 60 + i * 300, top,
                       30 if top == 0 else 40, w))
            return '\n'.join(rows) + '\n'

        def region(top, words=('Gold', 'held', 'fast')):
            fake = SimpleNamespace(
                returncode=0, stdout=tsv(top, words))
            with mock.patch.object(
                    E.subprocess, 'run',
                    return_value=fake):
                return E._ocr_region_tokens(
                    frame, bbox, env, self.dir,
                    'pad%d' % top)

        want = set(E._hold_tokens('Gold held fast'))
        self.assertEqual(region(0), set())
        self.assertFalse(want <= region(0))
        self.assertTrue(want <= region(80))
        # Missing mark inside the bbox stays unmatched:
        # '-9%' checked, bare '9' measured.
        self.assertFalse(
            set(E._hold_tokens('-9%'))
            <= region(80, words=('9',)))
        self.assertTrue(
            set(E._hold_tokens('-9%'))
            <= region(80, words=('-9%',)))

    def _timed_text_film(self, name, until_s):
        import subprocess
        out = self.dir / name
        vf = ("drawtext=fontfile=/usr/share/fonts/"
              "truetype/dejavu/DejaVuSans-Bold.ttf"
              ":text='Gold held fast':fontsize=72"
              ":fontcolor=white:x=(w-text_w)/2"
              ":y=(h-text_h)/2:enable='lt(t,%.2f)'"
              % until_s)
        r = subprocess.run(
            ['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi',
             '-i', 'color=c=black:s=960x540:r=30:d=4',
             '-vf', vf, '-c:v', 'libx264', '-pix_fmt',
             'yuv420p', str(out)],
            capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        return out

    def test_hold_not_extended_past_last_frame(self):
        # CR PR #8 review 6429625073: text gone at
        # 1.1 s, hits at 0/0.5/1.0 — the old code
        # recorded a 1.5 s hold and cleared the 1.2 s
        # requirement. The measured run must end at the
        # last verified frame (boundary-refined), below
        # 1.2 s; an honest 1.3 s hold still clears it.
        centre = {'x': 300, 'y': 420, 'w': 1320, 'h': 240}
        pf = self._credit_pf(
            [('S1', 'Gold held fast', centre)])
        for name, until, clears in (
                ('gone11.mp4', 1.1, False),
                ('gone13.mp4', 1.3, True)):
            film = self._timed_text_film(name, until)
            entry = {'artifact': name,
                     'sha256': hashlib.sha256(
                         film.read_bytes()).hexdigest()}
            section = E._produce_rendered_hold(
                entry, self.dir, pf, 'full')
            self.assertIsNotNone(section, name)
            self.assertEqual(len(section['intervals']), 1,
                             section)
            iv = section['intervals'][0]
            held = iv['to_s'] - iv['from_s']
            if clears:
                self.assertGreaterEqual(held, 1.2, iv)
                self.assertIsNone(E._verify_rendered_hold(
                    section, entry, self.dir, pf, 'full'))
            else:
                self.assertLess(held, 1.2, iv)
                self.assertIsNotNone(
                    E._verify_rendered_hold(
                        section, entry, self.dir, pf,
                        'full'))

    def test_not_applicable_must_derive_no_subjects(self):
        # CR PR #8 review 6429625073: a self-declared
        # NOT_APPLICABLE with checked=1 sealed without
        # deriving subjects or measuring media.
        pf = self._credit_pf([(
            'S1', 'Gold held fast',
            {'x': 300, 'y': 420, 'w': 1320, 'h': 240})])
        pf['window_gates']['text_hold'] = {
            'status': 'NOT_APPLICABLE', 'checked': 1}
        text = json.dumps(pf)
        (self.dir / 'na-preflight.json').write_text(
            text, encoding='utf-8')
        entry = {'artifact': 'full.mp4',
                 'sha256': self._sha('full.mp4'),
                 'preflight': {
                     'artifact': 'na-preflight.json',
                     'sha256': hashlib.sha256(
                         text.encode()).hexdigest()}}
        errs = E._full_render_preflight_errors(
            {'episode': 'e19-fixture', 'stages': {}},
            entry, self.dir)
        self.assertTrue(any('INCOMPLETE' in x
                            and 'NOT_APPLICABLE' in x
                            for x in errs), errs)
        # No bound inputs at all: also INCOMPLETE.
        pf2 = {'window_gates': {'text_hold': {
                   'status': 'NOT_APPLICABLE',
                   'checked': 1}},
               'layers': {'audio_denylist': 'PASS'}}
        text2 = json.dumps(pf2)
        (self.dir / 'na2-preflight.json').write_text(
            text2, encoding='utf-8')
        entry['preflight'] = {
            'artifact': 'na2-preflight.json',
            'sha256': hashlib.sha256(
                text2.encode()).hexdigest()}
        errs = E._full_render_preflight_errors(
            {'episode': 'e19-fixture', 'stages': {}},
            entry, self.dir)
        self.assertTrue(any('INCOMPLETE' in x
                            for x in errs), errs)

    def test_not_applicable_unbound_text_refused(self):
        # CR PR #8 review 6430044715: ordinary manifest
        # text with no matching prop window counts zero
        # subjects but records text_hold_unbound — an
        # empty counted set is not proof no text exists,
        # so NOT_APPLICABLE must not seal at either
        # stage. A genuinely subject-free pair still
        # derives NOT_APPLICABLE cleanly.
        shotlist = {'shots': [{
            'shot_id': 'S1', 'start': 0.0, 'end': 8.0,
            'props': {}}]}
        manifest = {'env': {'fps': 30, 'width': 960,
                            'height': 540},
                    'shots': [{'shot_id': 'S1',
                               'elements': [{
                                   'kind': 'text',
                                   'id': 'cap',
                                   'role': 'caption',
                                   'text': 'Gold held',
                                   'frames': {'from': 0,
                                              'to': 120}}]}]}
        sl = json.dumps(shotlist).encode()
        mf = json.dumps(manifest).encode()
        (self.dir / 'unbound-shotlist.json').write_bytes(sl)
        (self.dir / 'unbound-manifest.json').write_bytes(mf)
        pf = {'shotlist_sha256': hashlib.sha256(
                  sl).hexdigest(),
              'manifest_sha256': hashlib.sha256(
                  mf).hexdigest(),
              'window_gates': {'text_hold': {
                  'status': 'NOT_APPLICABLE',
                  'checked': 0, 'violations': []}},
              'layers': {'audio_denylist': 'PASS'}}
        subjects, problem = E._d6_subjects(pf, self.dir)
        self.assertIsNone(subjects)
        self.assertIn('text_hold_unbound', problem)
        text = json.dumps(pf)
        (self.dir / 'unbound-preflight.json').write_text(
            text, encoding='utf-8')
        entry = {'artifact': 'full.mp4',
                 'sha256': self._sha('full.mp4'),
                 'preflight': {
                     'artifact': 'unbound-preflight.json',
                     'sha256': hashlib.sha256(
                         text.encode()).hexdigest()}}
        errs = E._full_render_preflight_errors(
            {'episode': 'e19-fixture', 'stages': {}},
            entry, self.dir)
        self.assertTrue(any('INCOMPLETE' in x
                            and 'NOT_APPLICABLE' in x
                            for x in errs), errs)
        errs = E._d6_machine_errors(
            entry, base=self.dir)
        self.assertTrue(any('INCOMPLETE' in x
                            and 'NOT_APPLICABLE' in x
                            for x in errs), errs)
        empty_sl = json.dumps({'shots': []}).encode()
        empty_mf = json.dumps(
            {'env': {'fps': 30}, 'shots': []}).encode()
        (self.dir / 'empty-shotlist.json').write_bytes(
            empty_sl)
        (self.dir / 'empty-manifest.json').write_bytes(
            empty_mf)
        subjects, problem = E._d6_subjects(
            {'shotlist_sha256': hashlib.sha256(
                 empty_sl).hexdigest(),
             'manifest_sha256': hashlib.sha256(
                 empty_mf).hexdigest()}, self.dir)
        self.assertIsNone(problem)
        self.assertEqual(subjects, {})

    def test_hold_occluded_between_probes_refused(self):
        # CR PR #8 review 6430044715 (architecture
        # Major): text visible at every coarse probe
        # (0/0.5/1.0/1.5 s) but occluded 0.55-0.95 s
        # between probes — no continuous 1.2 s stretch
        # exists (0.55 s + 0.85 s), yet joining coarse
        # hits credited a 1.53 s hold. Frame-by-frame
        # verification of the passing interval refuses
        # it; an honest continuous hold still clears,
        # including a declared interval longer than the
        # required stretch it contains.
        import subprocess
        centre = {'x': 300, 'y': 420, 'w': 1320,
                  'h': 240}
        pf = self._credit_pf(
            [('S1', 'Gold held fast', centre)])
        out = self.dir / 'occluded.mp4'
        vf = ("drawtext=fontfile=/usr/share/fonts/"
              "truetype/dejavu/DejaVuSans-Bold.ttf"
              ":text='Gold held fast':fontsize=72"
              ":fontcolor=white:x=(w-text_w)/2"
              ":y=(h-text_h)/2"
              ":enable='lt(t,0.55)+gte(t,0.95)*lt(t,1.8)'")
        r = subprocess.run(
            ['ffmpeg', '-y', '-v', 'error', '-f',
             'lavfi', '-i',
             'color=c=black:s=960x540:r=30:d=4',
             '-vf', vf, '-c:v', 'libx264', '-pix_fmt',
             'yuv420p', str(out)],
            capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        entry = {'artifact': 'occluded.mp4',
                 'sha256': hashlib.sha256(
                     out.read_bytes()).hexdigest()}
        section = E._produce_rendered_hold(
            entry, self.dir, pf, 'full')
        self.assertIsNotNone(section)
        self.assertEqual(len(section['intervals']), 1,
                         section)
        iv = section['intervals'][0]
        self.assertLess(iv['to_s'] - iv['from_s'], 1.2,
                        iv)
        forged = {'evidence': 'rendered-frames',
                  'film_sha256': entry['sha256'],
                  'intervals': [{
                      'shot_id': 'S1', 'element': 'cred',
                      'from_s': 0.0, 'to_s': 1.8,
                      'required_s': 1.2}]}
        problem = E._verify_rendered_hold(
            forged, entry, self.dir, pf, 'full')
        self.assertIsNotNone(problem)
        self.assertIn('continuously', problem)
        honest = self._timed_text_film('honest13.mp4',
                                       1.3)
        entry = {'artifact': 'honest13.mp4',
                 'sha256': hashlib.sha256(
                     honest.read_bytes()).hexdigest()}
        declared = {'evidence': 'rendered-frames',
                    'film_sha256': entry['sha256'],
                    'intervals': [{
                        'shot_id': 'S1',
                        'element': 'cred',
                        'from_s': 0.0, 'to_s': 1.3,
                        'required_s': 1.2}]}
        self.assertIsNone(E._verify_rendered_hold(
            declared, entry, self.dir, pf, 'full'))

    def test_producer_searches_beyond_longest_coarse_run(self):
        # CR PR #8 review 6430401364 (Major): 30 fps,
        # 1.2 s required, 5.5 s window; text visible
        # frames 0-63 except 16-28 and 31-43, then
        # 90-129. Coarse probes make frames 0-60 the
        # longest apparent candidate, but frame checks
        # split it into stretches under 1.2 s; the
        # valid 40-frame hold at 90-129 is a later,
        # shorter coarse candidate. Searching only the
        # longest candidate emitted a short interval
        # and verification rejected a sufficient hold.
        import subprocess
        centre = {'x': 300, 'y': 420, 'w': 1320,
                  'h': 240}
        pf = self._credit_pf(
            [('S1', 'Gold held fast', centre)],
            frames_to=165)
        out = self.dir / 'later-hold.mp4'
        vf = ("drawtext=fontfile=/usr/share/fonts/"
              "truetype/dejavu/DejaVuSans-Bold.ttf"
              ":text='Gold held fast':fontsize=72"
              ":fontcolor=white:x=(w-text_w)/2"
              ":y=(h-text_h)/2"
              ":enable='between(n,0,15)"
              "+between(n,29,30)+between(n,44,63)"
              "+between(n,90,129)'")
        r = subprocess.run(
            ['ffmpeg', '-y', '-v', 'error', '-f',
             'lavfi', '-i',
             'color=c=black:s=960x540:r=30:d=5.5',
             '-vf', vf, '-c:v', 'libx264', '-pix_fmt',
             'yuv420p', str(out)],
            capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        entry = {'artifact': 'later-hold.mp4',
                 'sha256': hashlib.sha256(
                     out.read_bytes()).hexdigest()}
        section = E._produce_rendered_hold(
            entry, self.dir, pf, 'full')
        self.assertIsNotNone(section)
        self.assertEqual(len(section['intervals']), 1,
                         section)
        iv = section['intervals'][0]
        self.assertGreaterEqual(
            iv['to_s'] - iv['from_s'], 1.2, iv)
        self.assertGreaterEqual(iv['from_s'], 2.5, iv)
        self.assertIsNone(E._verify_rendered_hold(
            section, entry, self.dir, pf, 'full'))

    def test_hold_exact_window_one_frame_in_verifies(self):
        # CR PR #8 review 6431004957 (architecture): at
        # 30 fps an exactly-1.2 s subject window starting
        # one frame in ends at 1.233333 s. The producer
        # serialized it rounded to 0.033-1.233; the
        # verifier clipped the start back to the subject
        # boundary but could not recover the rounded-down
        # end, so the verified span fell under 1.2 s and
        # a qualifying hold was refused. Frame boundaries
        # must survive the handoff, and a legacy
        # millisecond-rounded interval naming the same
        # verified frames must still verify.
        import subprocess
        centre = {'x': 300, 'y': 420, 'w': 1320,
                  'h': 240}
        pf = self._credit_pf(
            [('S1', 'Gold held fast', centre)],
            frames_from=1, frames_to=37)
        out = self.dir / 'one-frame-in.mp4'
        vf = ("drawtext=fontfile=/usr/share/fonts/"
              "truetype/dejavu/DejaVuSans-Bold.ttf"
              ":text='Gold held fast':fontsize=72"
              ":fontcolor=white:x=(w-text_w)/2"
              ":y=(h-text_h)/2"
              ":enable='between(n,1,36)'")
        r = subprocess.run(
            ['ffmpeg', '-y', '-v', 'error', '-f',
             'lavfi', '-i',
             'color=c=black:s=960x540:r=30:d=2',
             '-vf', vf, '-c:v', 'libx264', '-pix_fmt',
             'yuv420p', str(out)],
            capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        entry = {'artifact': 'one-frame-in.mp4',
                 'sha256': hashlib.sha256(
                     out.read_bytes()).hexdigest()}
        section = E._produce_rendered_hold(
            entry, self.dir, pf, 'full')
        self.assertIsNotNone(section)
        self.assertEqual(len(section['intervals']), 1,
                         section)
        iv = section['intervals'][0]
        self.assertGreaterEqual(
            iv['to_s'] - iv['from_s'], 1.2 - 1e-6, iv)
        self.assertIsNone(E._verify_rendered_hold(
            section, entry, self.dir, pf, 'full'))
        legacy = {'evidence': 'rendered-frames',
                  'film_sha256': entry['sha256'],
                  'intervals': [{
                      'shot_id': 'S1', 'element': 'cred',
                      'from_s': 0.033, 'to_s': 1.233,
                      'required_s': 1.2}]}
        self.assertIsNone(E._verify_rendered_hold(
            legacy, entry, self.dir, pf, 'full'))

    def test_hold_film_fps_mismatch_refused(self):
        # CR PR #8 review 6431004957: the continuity
        # grid came from manifest env.fps (30), never
        # compared with the bound film's measured fps.
        # A 60 fps film with a one-frame occlusion on an
        # odd 1/60 s frame was never sampled, so the
        # stretch credited that frame as held. A fps
        # mismatch fails closed in producer and verifier.
        import subprocess
        centre = {'x': 300, 'y': 420, 'w': 1320,
                  'h': 240}
        pf = self._credit_pf(
            [('S1', 'Gold held fast', centre)])
        out = self.dir / 'sixty-fps.mp4'
        vf = ("drawtext=fontfile=/usr/share/fonts/"
              "truetype/dejavu/DejaVuSans-Bold.ttf"
              ":text='Gold held fast':fontsize=72"
              ":fontcolor=white:x=(w-text_w)/2"
              ":y=(h-text_h)/2"
              ":enable='lt(n,31)+gt(n,31)'")
        r = subprocess.run(
            ['ffmpeg', '-y', '-v', 'error', '-f',
             'lavfi', '-i',
             'color=c=black:s=960x540:r=60:d=4',
             '-vf', vf, '-c:v', 'libx264', '-pix_fmt',
             'yuv420p', str(out)],
            capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        entry = {'artifact': 'sixty-fps.mp4',
                 'sha256': hashlib.sha256(
                     out.read_bytes()).hexdigest()}
        self.assertIsNone(E._produce_rendered_hold(
            entry, self.dir, pf, 'full'))
        declared = {'evidence': 'rendered-frames',
                    'film_sha256': entry['sha256'],
                    'intervals': [{
                        'shot_id': 'S1', 'element': 'cred',
                        'from_s': 0.0, 'to_s': 4.0,
                        'required_s': 1.2}]}
        problem = E._verify_rendered_hold(
            declared, entry, self.dir, pf, 'full')
        self.assertIsNotNone(problem)
        self.assertIn('fps', problem)

    def test_hold_offgrid_anchor_samples_every_frame(self):
        # CR 6431424242 additional, verified: declared
        # interval anchored at 0.0005 s probed 0.0672 s,
        # whose floored seek extracts frame 3, so an
        # occluded frame 2 was credited unmeasured and
        # a 1.2 s hold certified. Frame-aligned probes
        # sample frame 2 and refuse.
        import subprocess
        centre = {'x': 300, 'y': 420, 'w': 1320,
                  'h': 240}
        pf = self._credit_pf(
            [('S1', 'Gold held fast', centre)])
        out = self.dir / 'offgrid.mp4'
        vf = ("drawtext=fontfile=/usr/share/fonts/"
              "truetype/dejavu/DejaVuSans-Bold.ttf"
              ":text='Gold held fast':fontsize=72"
              ":fontcolor=white:x=(w-text_w)/2"
              ":y=(h-text_h)/2"
              ":enable='lt(n,2)+gt(n,2)'")
        r = subprocess.run(
            ['ffmpeg', '-y', '-v', 'error', '-f',
             'lavfi', '-i',
             'color=c=black:s=960x540:r=30:d=4',
             '-vf', vf, '-c:v', 'libx264', '-pix_fmt',
             'yuv420p', str(out)],
            capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        entry = {'artifact': 'offgrid.mp4',
                 'sha256': hashlib.sha256(
                     out.read_bytes()).hexdigest()}
        declared = {'evidence': 'rendered-frames',
                    'film_sha256': entry['sha256'],
                    'intervals': [{
                        'shot_id': 'S1', 'element': 'cred',
                        'from_s': 0.0005, 'to_s': 1.2005,
                        'required_s': 1.2}]}
        self.assertIsNotNone(E._verify_rendered_hold(
            declared, entry, self.dir, pf, 'full'))

    def test_e21_sealed_full_render_exempt(self):
        # CR PR #8 review 6429625073: the exact sealed
        # E21 full-render entry predates
        # rendered_hold_full like its scene_sample
        # entry; only that packet/seal/digest, already
        # sealed, is exempt.
        packet = ROOT / 'docs/ledger/task/e21-petrodollar'
        record = json.loads(
            (packet / 'episode-state.json').read_text(
                encoding='utf-8'))
        entry = record['stages']['full_render']
        errs = E._full_render_preflight_errors(
            record, entry, packet, already_sealed=True)
        self.assertFalse(any('rendered' in x
                             and 'INCOMPLETE' in x
                             for x in errs), errs)
        errs = E._full_render_preflight_errors(
            record, entry, packet, already_sealed=False)
        self.assertTrue(any('INCOMPLETE' in x
                            for x in errs), errs)

    def test_inputs_binding_produces_full_evidence(self):
        # CR PR #8 review 6429625073: the artifact's
        # inputs.preflight_record_sha256 binding is a
        # supported verifier form; the producer must
        # resolve it too, or measurement is skipped and
        # the verifier rejects the missing section.
        pf = json.loads((self.dir / 'preflight-record.json')
                        .read_text(encoding='utf-8'))
        record_doc = {
            'deliverable': {
                'file': 'full.mp4',
                'sha256': self._sha('full.mp4')},
            'inputs': {
                'preflight_record_sha256':
                    pf['record_sha256']}}
        raw = json.dumps(record_doc).encode()
        (self.dir / 'full-render-record.json') \
            .write_bytes(raw)
        entry = {'artifact': 'full-render-record.json',
                 'sha256': hashlib.sha256(raw).hexdigest()}
        resolved, errors = \
            E._resolve_full_render_preflight(
                entry, self.dir)
        self.assertEqual(errors, [])
        self.assertEqual(resolved['record_sha256'],
                         pf['record_sha256'])
        section = E._produce_rendered_hold(
            entry, self.dir, resolved, 'full')
        self.assertIsNotNone(section)
        self.assertTrue(section['intervals'], section)
        entry['rendered_hold_full'] = section
        errs = E._full_render_preflight_errors(
            {'episode': 'e19-fixture', 'stages': {}},
            entry, self.dir)
        self.assertFalse(any('D6' in x for x in errs),
                         errs)

    def test_e21_exact_sealed_packet_exempt(self):
        # The exact sealed E21 packet (entry + preflight
        # digests) keeps its D6 verification although its
        # preflight predates rendered_hold.
        packet = ROOT / 'docs/ledger/task/e21-petrodollar'
        record = json.loads(
            (packet / 'episode-state.json').read_text(
                encoding='utf-8'))
        entry = record['stages']['scene_sample']
        errs = E._d6_machine_errors(
            entry, base=packet, episode='e21-petrodollar',
            already_sealed=True)
        self.assertFalse(any('rendered' in x
                             and 'INCOMPLETE' in x
                             for x in errs), errs)

    def test_e21_exemption_survives_later_stage(self):
        # CR PR #8 review 6430044715 (Major): recording
        # final_package recalculates the whole-record
        # state_sha256 although scene_sample, full_render,
        # their preflight and the film are unchanged —
        # both exemptions must survive, bound to the exact
        # unchanged stage entries. A changed earlier entry
        # (media binding) loses the exemption.
        import copy
        packet = ROOT / 'docs/ledger/task/e21-petrodollar'
        # CR PR #8 review 6430401364: build the
        # pre-final-package state in the fixture, not
        # from the live packet's current stage — when
        # E21 commits final_package (the documented
        # workflow), asserting its absence from the
        # live record fails before either compatibility
        # check runs. The exact sealed entries the
        # exemptions bind to come from the packet; the
        # baseline strips final_package and re-seals.
        record = json.loads(
            (packet / 'episode-state.json').read_text(
                encoding='utf-8'))
        record['stages'].pop('final_package', None)
        record['state_sha256'] = E._seal(record)
        self.assertNotIn('final_package',
                         record['stages'])
        later = copy.deepcopy(record)
        later['stages']['final_package'] = {
            'artifact': 'build/final-package.json',
            'sha256': 'a' * 64, 'date': '2026-12-20',
            'recorded_by': 'test',
            'prev_digest': E._entry_digest(
                later['stages']['full_render'])}
        later['state_sha256'] = E._seal(later)
        self.assertNotEqual(later['state_sha256'],
                            record['state_sha256'])
        errs = E._d6_machine_errors(
            later['stages']['scene_sample'], base=packet,
            episode='e21-petrodollar',
            already_sealed=True)
        self.assertFalse(any('rendered' in x
                             and 'INCOMPLETE' in x
                             for x in errs), errs)
        errs = E._full_render_preflight_errors(
            later, later['stages']['full_render'],
            packet, already_sealed=True)
        self.assertFalse(any('rendered' in x
                             and 'INCOMPLETE' in x
                             for x in errs), errs)
        changed = copy.deepcopy(later)
        changed['stages']['full_render']['sha256'] = \
            'b' * 64
        errs = E._full_render_preflight_errors(
            changed, changed['stages']['full_render'],
            packet, already_sealed=True)
        self.assertTrue(any('INCOMPLETE' in x
                            for x in errs), errs)
        changed_sample = copy.deepcopy(
            later['stages']['scene_sample'])
        changed_sample['sha256'] = 'c' * 64
        errs = E._d6_machine_errors(
            changed_sample, base=packet,
            episode='e21-petrodollar',
            already_sealed=True)
        self.assertTrue(any('INCOMPLETE' in x
                            and 'rendered' in x
                            for x in errs), errs)

    def test_e21_exemption_bound_to_exact_packet(self):
        # A changed preflight digest, a later episode, or
        # an unsealed entry all face the requirement.
        binding = self.write_preflight('pass')
        pf = json.loads((self.dir / 'preflight-record.json')
                        .read_text(encoding='utf-8'))
        del pf['rendered_hold']
        pf.pop('record_sha256', None)
        canon = (json.dumps(pf, sort_keys=True,
                            ensure_ascii=False, indent=2,
                            allow_nan=False) + '\n').encode()
        pf['record_sha256'] = hashlib.sha256(canon).hexdigest()
        text = json.dumps(pf)
        (self.dir / 'preflight-record.json').write_text(
            text, encoding='utf-8')
        binding['sha256'] = hashlib.sha256(
            text.encode()).hexdigest()
        entry = self.entry(preflight=binding)
        for episode, sealed in (('e21-petrodollar', True),
                                ('e22-fixture', True),
                                ('e21-petrodollar', False)):
            errs = E._d6_machine_errors(
                entry, base=self.dir, episode=episode,
                already_sealed=sealed)
            self.assertTrue(
                any('INCOMPLETE' in x and 'rendered' in x
                    for x in errs), (episode, sealed, errs))

    def test_governed_preflight_fail_blocks(self):
        e = self.entry(preflight=self.write_preflight('fail'))
        errs = self.errors(e)
        self.assertTrue(any('text_hold gate reports fail' in x
                            for x in errs), errs)

    def test_governed_d6_attestation_line_rejected(self):
        e = self.entry(preflight=self.write_preflight('pass'),
                       with_d6_line=True)
        errs = self.errors(e)
        self.assertTrue(any('attestation D6 is not accepted' in x
                            for x in errs), errs)

    def test_preflight_hash_mismatch_blocks(self):
        binding = self.write_preflight('pass')
        binding['sha256'] = '0' * 64
        errs = self.errors(self.entry(preflight=binding))
        self.assertTrue(any('changed since it was bound' in x
                            for x in errs), errs)

    def test_d6_attestation_line_is_refused(self):
        # Era deletion: D6 is a machine rule; its
        # attestation line is refused at every date,
        # grandfathered shapes included (closed packets
        # are hash-only and never reach this check).
        e = self.entry(day='2026-11-23', seal='2026-11-23',
                       with_d6_line=True)
        self.assertTrue(any('attestation D6 is not accepted'
                            in x for x in self.errors(e)),
                        self.errors(e))

    def test_d6_machine_binds_at_every_date(self):
        # Era deletion: D6 is a machine rule at every
        # date — no attestation line, and a missing
        # preflight binding BLOCKS.
        e = self.entry(day='2026-11-19', seal='2026-11-19')
        self.assertTrue(any('D6 is BLOCKED' in x
                            for x in self.errors(e)),
                        self.errors(e))


class D15Machine(EpisodeStateFixture):
    """D15 (owner ruling, 2026-11-24; W2; era deletion
    family 5): advisory at the seal for every open
    entry; the producer check (_d15_machine_errors,
    run by gating_producers) still reads text_flat_pct
    from the bound preflight record's asset_mix and
    reports over-40% unless a valid register row
    waives D15."""

    def setUp(self):
        super().setUp()
        (self.dir / 'stills-triage.md').write_text(
            StillsReviewGate.TRIAGE_TEXT, encoding='utf-8')
        (self.dir / 'stills-pack.json').write_text(
            StillsReviewGate.PACK_TEXT, encoding='utf-8')
        self.register = self.dir / 'exceptions-register.json'
        self._old_env = os.environ.get(E.REGISTER_ENV)
        os.environ[E.REGISTER_ENV] = str(self.register)
        self.addCleanup(self._restore_env)
        # v2.6 (red-team C4): waiver scoping no longer skips
        # fixture registers or pathless checks, so the fixture
        # rows name the fixture record by its true
        # register-relative path and errors() passes the record
        # path, exactly as the production verify flow does.
        self.record_rel = self.state.resolve().relative_to(
            self.register.resolve().parents[1]).as_posix()
        self.write_register([register_row('W-OTHER')])

    def _restore_env(self):
        if self._old_env is None:
            os.environ.pop(E.REGISTER_ENV, None)
        else:
            os.environ[E.REGISTER_ENV] = self._old_env

    def write_register(self, rows):
        import json
        rows = [dict(r, path=self.record_rel) for r in rows]
        self.register.write_text(
            json.dumps({'version': 1, 'exceptions': rows}),
            encoding='utf-8')

    def write_preflight(self, flat='pass'):
        import hashlib, json
        data = {'window_gates': {'text_hold': {
            'status': 'PASS', 'min_margin_s': 0.42,
            'violations': []}}}
        if flat == 'pass':
            flat = 12.5
        if flat != 'none':
            # v2.9 (item 12): D15 re-derives the mix from the
            # bound shotlist + pool, so the fixture binds REAL
            # inputs whose derived text_flat_pct is exactly the
            # stored one: a document page under a non-DocPage
            # template (TEXT_PAGES_FLAT) for `flat` seconds
            # against a graphics-only statement for the rest.
            pct = float(flat)
            sl = json.dumps({'shots': [
                {'shot_id': 'F1', 'template': 'PhotoCard',
                 'asset_id': 'doc1', 'duration_s': pct},
                {'shot_id': 'G1', 'template': 'KineticStatement',
                 'duration_s': 100.0 - pct}]}).encode()
            pool = json.dumps({'assets': {'doc1': {
                'file': 'doc.jpg',
                'content_class': 'document'}}}).encode()
            (self.dir / 'shotlist.json').write_bytes(sl)
            (self.dir / 'pool.json').write_bytes(pool)
            data['shotlist_sha256'] = hashlib.sha256(
                sl).hexdigest()
            data['pool_sha256'] = hashlib.sha256(
                pool).hexdigest()
            data['asset_mix'] = {'text_flat_pct': pct,
                                 'text_subject_pct': 0.0,
                                 'total_seconds': 100.0}
        text = json.dumps(data)
        (self.dir / 'preflight-record.json').write_text(
            text, encoding='utf-8')
        return {'artifact': 'preflight-record.json',
                'sha256': hashlib.sha256(text.encode()).hexdigest()}

    def entry(self, day='2026-11-25',
              seal='2026-11-25T09:00:00+00:00', **kw):
        import hashlib
        atts = [a for a in attest('scene_sample') if a['rule'] != 'D6']
        if day < '2026-11-24':
            atts.insert(5, {'rule': 'D6', 'status': 'done'})
        e = {'artifact': 'sample.mp4',
             'sha256': self._sha('sample.mp4'),
             'date': day, 'recorded_by': 'test', 'sealed_on': seal,
             'attestations': atts,
             'cold_review': {
                 'file_sha256': self._sha('sample.mp4'),
                 'routes': ['gemini-web'],
                 'triage_ref': 'stills-triage.md',
                 'triage_sha256': hashlib.sha256(
                     StillsReviewGate.TRIAGE_TEXT.encode()).hexdigest()},
             'stills_review': {
                 'pack_ref': 'stills-pack.json',
                 'pack_sha256': hashlib.sha256(
                     StillsReviewGate.PACK_TEXT.encode()).hexdigest(),
                 'routes': ['gemini-web'],
                 'triage_ref': 'stills-triage.md',
                 'triage_sha256': hashlib.sha256(
                     StillsReviewGate.TRIAGE_TEXT.encode()).hexdigest(),
                 'muted_probe': {
                     'questions': 2,
                     'results': [
                         {'qid': 'Q-G5', 'verdict': 'match'},
                         {'qid': 'Q-G4', 'verdict': 'mismatch',
                          'note': 'triage note'}]}}}
        e.update(kw)
        return e

    def errors(self, entry):
        return E._d15_machine_errors(
            entry, base=self.dir, record_path=self.state)

    def test_d15_advisory_at_seal(self):
        e = self.entry(preflight=self.write_preflight(90.0))
        record = {'schema': E.SCHEMA, 'episode': 'e19-fixture',
                  'stage_rules': E.RULES_MARKER, 'stages': {}}
        errs = E.stage_rule_errors(
            record, 'scene_sample', e, base=self.dir,
            record_path=self.state)
        self.assertFalse(any('D15' in x for x in errs), errs)

    def test_governed_flat_41_without_waiver_fails(self):
        e = self.entry(preflight=self.write_preflight(41.0))
        errs = self.errors(e)
        self.assertTrue(any('D15:' in x and '41%' in x
                            for x in errs), errs)

    def test_governed_flat_41_with_valid_register_row_passes(self):
        self.write_register([
            register_row('W-D15', rule='D15',
                         path='fixture scene_sample record')])
        e = self.entry(preflight=self.write_preflight(41.0))
        self.assertFalse(any('D15' in x for x in self.errors(e)),
                         self.errors(e))

    def test_governed_flat_41_with_named_waiver_passes(self):
        self.write_register([
            register_row('W-D15', rule='D15',
                         path='fixture scene_sample record')])
        e = self.entry(preflight=self.write_preflight(41.0),
                       d15_waiver='W-D15')
        self.assertFalse(any('D15' in x for x in self.errors(e)),
                         self.errors(e))

    def test_governed_flat_41_with_expired_row_fails(self):
        self.write_register([
            register_row('W-D15OLD', rule='D15',
                         path='fixture scene_sample record',
                         expires='2026-11-01')])
        e = self.entry(preflight=self.write_preflight(41.0),
                       d15_waiver='W-D15OLD')
        errs = self.errors(e)
        self.assertTrue(any('D15:' in x for x in errs), errs)

    def test_governed_flat_39_passes(self):
        e = self.entry(preflight=self.write_preflight(39.0))
        self.assertFalse(any('D15' in x for x in self.errors(e)),
                         self.errors(e))

    def test_governed_without_preflight_binding_blocked(self):
        errs = self.errors(self.entry())
        self.assertTrue(any('D15 is BLOCKED' in x for x in errs),
                        errs)

    def test_governed_preflight_without_asset_mix_blocked(self):
        e = self.entry(preflight=self.write_preflight('none'))
        errs = self.errors(e)
        self.assertTrue(any('D15 is BLOCKED' in x
                            and 'asset_mix' in x for x in errs), errs)

    def test_flat_90_blocks_at_every_date(self):
        e = self.entry(day='2026-11-23', seal='2026-11-23',
                       preflight=self.write_preflight(90.0))
        self.assertTrue(any('D15' in x for x in self.errors(e)),
                        self.errors(e))

    def test_e8_real_mix_fails_unwaivered_passes_waivered(self):
        # The regression pair on E8's REAL mix: computed from
        # the sealed packet shotlist+pool by tools/asset_mix.py
        # and carried by a GOVERNED synthetic entry (E8's own
        # sealed record is grandfathered and is not modified).
        import importlib.util, json
        spec = importlib.util.spec_from_file_location(
            'asset_mix', ROOT / 'TOOLCHAIN/FROZEN_FORMAT_V1/tools'
            / 'asset_mix.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        packet = ROOT / 'scripts/fixtures/closed-packets'
        mix = mod.compute_mix(
            json.loads((packet / 'e8-shotlist.json').read_text()),
            json.loads((packet / 'e8-pool.json').read_text()))['asset_mix']
        self.assertTrue(61.7 <= mix['text_flat_pct'] <= 67.7,
                        mix['text_flat_pct'])
        import hashlib
        # v2.9 (item 12): the record must bind the inputs the
        # mix is re-derived from — copy E8's real shotlist +
        # pool into the fixture packet and name their hashes.
        sl_b = (packet / 'e8-shotlist.json').read_bytes()
        pool_b = (packet / 'e8-pool.json').read_bytes()
        (self.dir / 'shotlist.json').write_bytes(sl_b)
        (self.dir / 'pool.json').write_bytes(pool_b)
        data = {'window_gates': {'text_hold': {
                    'status': 'PASS', 'min_margin_s': 0.42,
                    'violations': []}},
                'shotlist_sha256': hashlib.sha256(
                    sl_b).hexdigest(),
                'pool_sha256': hashlib.sha256(
                    pool_b).hexdigest(),
                'asset_mix': mix}
        text = json.dumps(data)
        (self.dir / 'preflight-record.json').write_text(
            text, encoding='utf-8')
        binding = {'artifact': 'preflight-record.json',
                   'sha256': hashlib.sha256(
                       text.encode()).hexdigest()}
        errs = self.errors(self.entry(preflight=binding))
        self.assertTrue(any('D15:' in x for x in errs), errs)
        self.write_register([
            register_row('W-D15', rule='D15',
                         path='fixture scene_sample record')])
        self.assertFalse(
            any('D15' in x
                for x in self.errors(self.entry(preflight=binding))),
            self.errors(self.entry(preflight=binding)))


class X5Repair(EpisodeStateFixture):
    """X5 repair (R5-#7/#28): real quotation parsing and a
    case-insensitive corpus. The E8 false positives were
    narration prose captured between short quoted terms.

    v2.11 (Class C, CE-7C-3/4): X5 no longer discovers
    quotations by pairing punctuation — the quotations of
    a text lock are the passages its quotes_plan declares.
    The two fixtures below were re-shaped to declare their
    quotation in a bound plan; their assertions (a
    fabricated declared quotation fails, a real one in a
    lowercase-named corpus passes) are unchanged."""

    def packet(self, narration, corpus_files):
        (self.dir / 'narration.md').write_text(narration,
                                              encoding='utf-8')
        for name, text in corpus_files.items():
            (self.dir / name).write_text(text, encoding='utf-8')
        return {'artifact': 'narration.md'}

    def declared(self, plan_texts):
        import json as _json
        (self.dir / 'quotes-plan.json').write_text(
            _json.dumps([{'text': t, 'source': 'fixture'}
                         for t in plan_texts]),
            encoding='utf-8')
        return {'artifact': 'narration.md', 'date': '2026-11-27',
                'evidence': {'reviewer': 'test', 'files': {
                    'quotes_plan': {
                        'artifact': 'quotes-plan.json',
                        'sha256': 'x'}}}}

    def test_prose_between_quoted_terms_is_not_a_quotation(self):
        entry = self.packet(
            'The workhorse issue was the "sixes": bonds paying six '
            'percent interest. Beside them sat the "threes," at '
            'three percent, and the "deferreds," which would not '
            'pay interest until 1801.\n',
            {'source-map.md': 'no quotations here\n'})
        self.assertEqual(E._quote_errors(self.dir, entry), [])

    def test_fabricated_quotation_still_fails(self):
        self.packet(
            'He wrote: "this sentence was never written by anyone '
            'in the sources" and moved on.\n',
            {'source-map.md': 'unrelated source text\n'})
        entry = self.declared(
            ['this sentence was never written by anyone '
             'in the sources'])
        errs = E._quote_errors(self.dir, entry)
        self.assertEqual(len(errs), 1)
        self.assertIn('never written by anyone', errs[0])

    def test_real_quotation_in_lowercase_named_corpus_passes(self):
        # The corpus file is the research brief under its
        # real lowercase name (R5-#7/#28: the case-sensitive
        # glob used to drop it silently).
        quote = 'I am now secure from my enemies and I defy the world'
        self.packet(
            'He wrote: "' + quote + '". The next day came.\n',
            {'research-brief.md': 'He wrote: "' + quote + '"\n'})
        entry = self.declared([quote])
        self.assertEqual(E._quote_errors(self.dir, entry), [])

    def test_quotation_only_in_claim_ledger_fails(self):
        # v2.11 Batch 15 (CE-B15-B5): X5's corpus excludes
        # the claim ledger — the author's own claim is not
        # a source. A quote whose ONLY corpus occurrence
        # is the ledger is unverified and fails.
        quote = 'I am now secure from my enemies and I defy the world'
        self.packet(
            'He wrote: "' + quote + '". The next day came.\n',
            {'claim-ledger.csv': 'id,text\nC1,"' + quote + '"\n',
             'research-brief.md': 'brief\n'})
        entry = self.declared([quote])
        errs = E._quote_errors(self.dir, entry)
        self.assertEqual(len(errs), 1)
        self.assertIn('not found verbatim', errs[0])

    def test_quotation_in_research_sources_snapshot_passes(self):
        # E19: the preserved primary-source snapshots X8
        # binds live under research/sources/; X5's corpus
        # reads that folder too, so a declared quotation
        # whose only preserved copy sits there verifies.
        quote = 'tender in payment of all debts, public and private'
        self.packet(
            'The act made the notes "' + quote + '".\n',
            {'research-brief.md': 'brief\n'})
        folder = self.dir / 'research' / 'sources'
        folder.mkdir(parents=True)
        (folder / 'legal-tender-act-1862--c04.md').write_text(
            'lawful money and a legal ' + quote + ', within '
            'the United States\n', encoding='utf-8')
        entry = self.declared([quote])
        self.assertEqual(E._quote_errors(self.dir, entry), [])

    def test_quotation_absent_from_research_sources_still_fails(self):
        # Widening the corpus to research/sources/ does not
        # weaken absence: a fabricated quotation with the
        # folder present but not containing it still fails.
        self.packet(
            'He wrote: "this sentence was never written by '
            'anyone in the sources" and moved on.\n',
            {'research-brief.md': 'brief\n'})
        folder = self.dir / 'research' / 'sources'
        folder.mkdir(parents=True)
        (folder / 'snapshot.md').write_text(
            'unrelated source text\n', encoding='utf-8')
        entry = self.declared(
            ['this sentence was never written by anyone '
             'in the sources'])
        errs = E._quote_errors(self.dir, entry)
        self.assertEqual(len(errs), 1)
        self.assertIn('not found verbatim', errs[0])

    def test_claim_ledger_under_research_sources_is_not_corpus(self):
        # The B17-11 content exclusion follows the widened
        # corpus: a claim-ledger-signature file filed under
        # research/sources/ never verifies its own quote.
        quote = 'I am now secure from my enemies and I defy the world'
        self.packet(
            'He wrote: "' + quote + '". The next day came.\n',
            {'research-brief.md': 'brief\n'})
        folder = self.dir / 'research' / 'sources'
        folder.mkdir(parents=True)
        (folder / 'ledger.csv').write_text(
            'id,claim\nC1,"' + quote + '"\n', encoding='utf-8')
        entry = self.declared([quote])
        errs = E._quote_errors(self.dir, entry)
        self.assertEqual(len(errs), 1)
        self.assertIn('not found verbatim', errs[0])


    def test_e8_sealed_text_lock_x5_is_clean(self):
        # E8 pruned: its claim ledger hash is in the summary
        # manifest; full bytes at the archive tag.
        summary = closed_summary(8)
        self.assertIn(
            'docs/ledger/task/e8-panic-1792/claim-ledger.csv',
            summary['manifest'])
        self.assertTrue(summary['claim_sources'])

class A4ProofWiring(EpisodeStateFixture):
    """Item 17 (v2.9; audit-3 #12): the A4 proof runs in the
    seal path for text_lock entries dated on/after
    PROOF_FROM; earlier entries verify exactly as before."""

    def packet(self, narration, date='2026-11-27', allow=None):
        import json as _json
        (self.dir / 'narration.md').write_text(narration,
                                              encoding='utf-8')
        entry = {'artifact': 'narration.md', 'date': date}
        if allow is not None:
            (self.dir / 'allow.json').write_text(
                _json.dumps(allow), encoding='utf-8')
            entry['evidence'] = {'reviewer': 'test', 'files': {
                'proof_allowlist': {'artifact': 'allow.json',
                                    'sha256': 'x'}}}
        return entry

    def test_typo_fails_a_current_text_lock(self):
        entry = self.packet('The bank recieved the gold.\n')
        errs = E._proof_errors(self.dir, entry)
        self.assertTrue(any('recieved' in e for e in errs), errs)

    def test_clean_narration_passes(self):
        entry = self.packet('The bank received the gold.\n')
        self.assertEqual(E._proof_errors(self.dir, entry), [])

    def test_allowlist_carries_proper_nouns(self):
        entry = self.packet('Duer held the gold.\n',
                            allow=['duer'])
        self.assertEqual(E._proof_errors(self.dir, entry), [])

    def test_pre_cutoff_entry_is_proofed_too(self):
        # Era deletion family 4: no proof era.
        entry = self.packet('The bank recieved the gold.\n',
                            date='2026-11-24')
        errs = E._proof_errors(self.dir, entry)
        self.assertTrue(any('recieved' in e for e in errs), errs)

    def _record_with_allowlist(self, allowlist_text):
        """A governed text_lock recording whose evidence binds
        a proof_allowlist file with the given content."""
        self.record_all()
        (self.dir / 'proof-allowlist.txt').write_text(
            allowlist_text, encoding='utf-8')
        ev = self.evidence_kit()
        ev['proof_allowlist'] = 'proof-allowlist.txt'
        return E.record_stage(self.state, 'text_lock',
                              'lock.json', 'test', '2026-11-19',
                              attestations=attest('text_lock'),
                              evidence=ev,
                              backfill_register='W-BF')

    def test_bound_allowlist_records_clean(self):
        # Post-freeze repair, 2026-11-29 (E11, the first v2.11
        # text lock): _proof_errors reads the allowlist from
        # the evidence role 'proof_allowlist', but the role had
        # no EVIDENCE_ROLE_SCHEMAS entry, so F-18 marked every
        # governed lock that bound it INCOMPLETE while omitting
        # it failed the A4 proof — the seal path was
        # unsatisfiable. Registered as 'word-list', an honest
        # word list now records and verifies clean.
        self._record_with_allowlist("syndicate's\n"
                                    'participations\n')
        E.verify_stage(self.state, 'text_lock')

    def test_prose_allowlist_fails_content_check(self):
        # The registered schema has teeth: a prose file bound
        # under the allowlist role fails its content check
        # (R5-#14), it does not merely record INCOMPLETE.
        with self.assertRaises(Exception) as ctx:
            self._record_with_allowlist(
                'this is a prose file, not a word list\n')
        self.assertIn('word list', str(ctx.exception))


class QuotePlanWiring(EpisodeStateFixture):
    """v2.10 (lab F-QUOTE-1): X7 + its mechanical half. A
    planned QuoteCard whose text is not a contiguous passage
    of the locked narration fails at TEXT LOCK — the lab's
    designed quotes failed A3 only at scene stage, after
    text_lock and voice were already sealed."""

    NARRATION = ('The committee wrote the sentence into the '
                 'report. Not one American bank failed that '
                 'year. The window stayed shut.\\n')

    def packet(self, plan, date='2026-11-27', raw=None,
               narration=None):
        import json as _json
        (self.dir / 'narration.md').write_text(
            self.NARRATION if narration is None else narration,
            encoding='utf-8')
        (self.dir / 'quotes-plan.json').write_text(
            raw if raw is not None else _json.dumps(plan),
            encoding='utf-8')
        return {'artifact': 'narration.md', 'date': date,
                'evidence': {'reviewer': 'test', 'files': {
                    'quotes_plan': {
                        'artifact': 'quotes-plan.json',
                        'sha256': 'x'}}}}

    def test_passage_quote_passes(self):
        entry = self.packet([{
            'text': 'Not one American bank failed that year.',
            'source': 'committee report'}])
        self.assertEqual(E._quote_plan_errors(self.dir, entry),
                         [])

    def test_quote_the_narration_never_speaks_fails_here(self):
        entry = self.packet([{
            'text': 'The Treasury will reopen the window '
                    'on Monday.',
            'source': 'committee report'}])
        errs = E._quote_plan_errors(self.dir, entry)
        self.assertTrue(
            any('not a contiguous passage' in e for e in errs),
            errs)

    def test_negation_dropping_quote_fails(self):
        entry = self.packet([{
            'text': 'one American bank failed',
            'source': 'committee report'}])
        errs = E._quote_plan_errors(self.dir, entry)
        self.assertTrue(
            any('negation' in e for e in errs), errs)

    def test_other_clause_negation_passes(self):
        # v2.12 (X7-A3 narrowing): the E10 shape — the
        # negation belongs to the main clause, the planned
        # quote sits in a subordinate reason phrase the
        # comma closes, so the negation does not govern the
        # quote (adjudicated a checker false positive in the
        # 2026-12-02 verification round, DECISIONS).
        narration = ('The Treasury said that, because of '
                     '"administrative problems," it could not '
                     'meet the call within twenty-four hours. '
                     'The window stayed shut.\n')
        entry = self.packet([{
            'text': 'administrative problems',
            'source': 'committee report'}],
            narration=narration)
        self.assertEqual(E._quote_plan_errors(self.dir, entry),
                         [])

    def test_malformed_plan_fails_closed(self):
        entry = self.packet(None, raw='{"not": "a list"}')
        errs = E._quote_plan_errors(self.dir, entry)
        self.assertTrue(any('malformed' in e for e in errs),
                        errs)

    def test_unreadable_plan_fails_closed(self):
        entry = self.packet(None, raw='not json')
        errs = E._quote_plan_errors(self.dir, entry)
        self.assertTrue(any('cannot be read' in e
                            for e in errs), errs)

    def test_no_plan_bound_is_incomplete(self):
        # v2.11 (Class M1, F-28): inside the governed era, no
        # bound plan means the machine half of X7 did not run
        # — INCOMPLETE, not the v2.10 silent no-error.
        entry = {'artifact': 'narration.md',
                 'date': '2026-11-27'}
        (self.dir / 'narration.md').write_text(self.NARRATION,
                                              encoding='utf-8')
        errs = E._quote_plan_errors(self.dir, entry)
        self.assertEqual(len(errs), 1, errs)
        self.assertTrue(errs[0].startswith('INCOMPLETE: '),
                        errs)

    def test_quote_plan_binds_at_every_date(self):
        # Era deletion: X7 binds every open text_lock;
        # a declared plan is checked whenever sealed.
        entry = self.packet([{
            'text': 'Not one American bank failed that year.',
            'source': 'committee report'}],
            date='2026-11-24')
        self.assertEqual(E._quote_plan_errors(self.dir, entry),
                         [])
        entry = self.packet([{
            'text': 'The Treasury will reopen the window '
                    'on Monday.',
            'source': 'committee report'}],
            date='2026-11-24')
        errs = E._quote_plan_errors(self.dir, entry)
        self.assertTrue(
            any('not a contiguous passage' in e for e in errs),
            errs)

    def _entry(self, atts, date):
        return {'artifact': 'lock.json', 'sha256': 'x' * 64,
                'date': date, 'attestations': atts,
                'recorded_by': 'test'}




class TtsJournalBinding(EpisodeStateFixture):
    """V1 evidence binding (R3-(c)/R4-G/R5-#1+#2): an open
    voice entry's counts stand on the TTS journal's
    contents (era deletion family 3: one single-take tier,
    alignment and hash-bound repair log at every date)."""

    JOURNAL = (
        '{"ts": "2026-11-25T09:00:00Z", "part": 1, "take": "main", '
        '"status": "OK", "sha256": "a"}\n'
        '{"ts": "2026-11-25T09:02:00Z", "part": 1, "take": "main", '
        '"status": "DEFECTIVE-DISCARDED", "defect": "misread"}\n'
        '{"ts": "2026-11-25T09:03:00Z", "part": 1, "take": "r1", '
        '"status": "OK", "sha256": "c"}\n'
        '{"ts": "2026-11-25T09:04:00Z", "part": 1, "take": "r1", '
        '"status": "ACCEPTED", "adjudication": "fixed"}\n')

    def setUp(self):
        super().setUp()
        (self.dir / 'tts-journal.jsonl').write_text(
            self.JOURNAL, encoding='utf-8')

    def entry(self, mains=1, repairs=1, journal=True, sha=None):
        import hashlib
        sections = ['# Voice record\n']
        for k in range(1, repairs + 1):
            sections.append(
                f'\n### Repair {k} — whole-take regeneration\n\n'
                f'**Defect proof.** Proven defect {k}.\n\n'
                '**Post-repair verification.** Replacement '
                f'take r{k} verified.\n')
        (self.dir / 'voice.md').write_text(
            ''.join(sections), encoding='utf-8')
        checks = {'synthesis_requests': mains,
                  'repair_requests': repairs,
                  'narration_alignment': {
                      'artifact': 'alignment.json',
                      'sha256': self._sha('alignment.json')},
                  'repair_log': {
                      'artifact': 'voice.md',
                      'sha256': self._sha('voice.md')}}
        if journal:
            checks['tts_journal'] = {
                'artifact': 'tts-journal.jsonl',
                'sha256': sha or hashlib.sha256(
                    self.JOURNAL.encode()).hexdigest()}
        return {'artifact': 'voice.mp3',
                'sha256': hashlib.sha256(
                    b'voice.mp3-bytes').hexdigest(),
                'date': '2026-11-25', 'recorded_by': 'test',
                'sealed_on': '2026-11-25T09:30:00+00:00',
                'checks': checks,
                'attestations': attest('voice')}

    def errors(self, entry):
        # The alignment binding recomputes the locked
        # narration digest from the record's text_lock
        # artifact, so the fixture record carries it.
        record = {'schema': E.SCHEMA, 'episode': 'e19-fixture',
                  'stage_rules': E.RULES_MARKER,
                  'stages': {'text_lock': {
                      'artifact': 'lock.json',
                      'sha256': self._sha('lock.json')}}}
        return [e for e in E.stage_rule_errors(
            record, 'voice', entry, base=self.dir)
            if 'production line' not in e]

    def test_matching_journal_passes(self):
        self.assertEqual(self.errors(self.entry()), [])

    def test_missing_journal_binding_blocks(self):
        errs = self.errors(self.entry(journal=False))
        self.assertTrue(any('tts_journal' in x for x in errs), errs)

    def test_recorded_zero_repairs_but_journal_shows_one_blocks(self):
        errs = self.errors(self.entry(repairs=0))
        self.assertTrue(any('repair' in x and 'journal shows 1' in x
                            for x in errs), errs)

    def test_incomplete_journal_blocks(self):
        # Claims 3 mains; the journal covers only parts 1-2.
        errs = self.errors(self.entry(mains=3))
        self.assertTrue(any('must cover every synthesized piece' in x
                            for x in errs), errs)

    def test_journal_hash_mismatch_blocks(self):
        errs = self.errors(self.entry(sha='0' * 64))
        self.assertTrue(any('changed since it was bound' in x
                            for x in errs), errs)

    def test_voice_needs_journal_at_every_date(self):
        e = self.entry(journal=False)
        e['date'] = '2026-11-23'
        e['sealed_on'] = '2026-11-23'
        self.assertTrue(any('tts_journal' in x
                            for x in self.errors(e)),
                        self.errors(e))

    # v2.12 item 6 (Decision 2): row-level counting and the
    # closed take vocabulary.

    def custom_errors(self, journal_text, mains=1, repairs=0):
        import hashlib
        (self.dir / 'tts-journal.jsonl').write_text(
            journal_text, encoding='utf-8')
        entry = self.entry(
            mains=mains, repairs=repairs,
            sha=hashlib.sha256(
                journal_text.encode()).hexdigest())
        return self.errors(entry)

    @staticmethod
    def row(part, take, status):
        return json.dumps({'part': part, 'take': take,
                           'status': status}) + '\n'

    def test_unknown_take_value_blocks(self):
        errs = self.custom_errors(
            self.row(1, 'main', 'OK') + self.row(1, 'mani', 'OK'),
            repairs=1)
        self.assertTrue(any('closed take vocabulary' in x
                            for x in errs), errs)

    def test_alias_takes_are_not_repairs(self):
        journal = (self.row(1, 'main', 'OK')
                   + self.row(1, 'alias1', 'OK')
                   + self.row(1, 'alias2', 'OK'))
        self.assertEqual(self.custom_errors(journal, repairs=0),
                         [])
        errs = self.custom_errors(journal, repairs=1)
        self.assertTrue(any('journal shows 0' in x for x in errs),
                        errs)

    def test_repair_spellings_count_as_repairs(self):
        journal = (self.row(1, 'main', 'OK')
                   + self.row(1, 'main', 'DEFECTIVE-DISCARDED')
                   + self.row(1, 'repair1', 'OK')
                   + self.row(1, 'repair1', 'ACCEPTED'))
        self.assertEqual(self.custom_errors(journal, repairs=1),
                         [])

    def test_second_main_dispatch_blocks(self):
        journal = (self.row(1, 'main', 'DISPATCH')
                   + self.row(1, 'main', 'DISPATCH')
                   + self.row(1, 'main', 'OK'))
        errs = self.custom_errors(journal)
        self.assertTrue(any('dispatches take' in x for x in errs),
                        errs)

    def test_dispatch_without_ok_counts_as_nothing(self):
        # A refused/failed attempt is logged as DISPATCH (and
        # FAIL) rows with no OK: an attempt, not a synthesis.
        journal = (self.row(1, 'main', 'DISPATCH')
                   + self.row(1, 'main', 'OK')
                   + self.row(1, 'r1', 'DISPATCH')
                   + self.row(1, 'r1', 'FAIL'))
        self.assertEqual(self.custom_errors(journal, repairs=0),
                         [])


class AbsoluteBindingRefusal(EpisodeStateFixture):
    """v2.12 item 6, root fix (شورا Decision 1, 2026-12-02):
    _artifact_path used to resolve (base / rel) and test
    containment, so an ABSOLUTE binding whose path happened
    to sit inside the sealing machine's base passed there and
    failed on every other machine (the E12 voice defect).
    Absolute bindings are now refused outright — by the
    checker at verify time and by the recorder at record
    time, across all bound fields."""

    def governed_entry(self, artifact):
        return {'artifact': 'voice.mp3',
                'sha256': self._sha('voice.mp3'),
                'date': '2026-11-25', 'recorded_by': 'test',
                'sealed_on': '2026-11-25T09:30:00+00:00',
                'checks': {'synthesis_requests': 1,
                           'repair_requests': 0,
                           'tts_journal': {
                               'artifact': artifact,
                               'sha256': self._sha(
                                   'tts-journal.jsonl')}},
                'attestations': attest('voice')}

    def test_absolute_binding_inside_the_base_is_refused(self):
        # The sealing-machine case: the absolute path EXISTS
        # and sits inside the record's own directory, so the
        # old containment test passed it. It must now fail.
        record = {'schema': E.SCHEMA, 'episode': 'e19-fixture',
                  'stage_rules': E.RULES_MARKER, 'stages': {}}
        entry = self.governed_entry(
            str(self.dir / 'tts-journal.jsonl'))
        errs = E.stage_rule_errors(record, 'voice', entry,
                                   base=self.dir)
        self.assertTrue(
            any('tts_journal' in x and 'escapes' in x
                for x in errs), errs)

    def test_recorder_refuses_absolute_binding(self):
        self.record_all()
        E.record_stage(self.state, 'text_lock', 'lock.json',
                       'test', '2026-11-19',
                       attestations=attest('text_lock'),
                       evidence=self.evidence_kit(),
                       backfill_register='W-BF')
        checks = self.voice_checks(1)
        checks['tts_journal'] = {
            'artifact': str(self.dir / 'tts-journal.jsonl'),
            'sha256': self._sha('tts-journal.jsonl')}
        with self.assertRaisesRegex(
                ValueError, 'absolute binding path'):
            E.record_stage(self.state, 'voice', 'voice.mp3',
                           'test', '2026-11-21', checks=checks,
                           attestations=attest('voice'),
                           backfill_register='W-BF')


class VoiceRelocation(EpisodeStateFixture):
    """v2.12 item 6, Decision 1: the coded relocation exception.
    A voice entry first sealed before the root fix, whose two
    bindings were sealed as absolute paths, verifies when a
    register row scoped to this exact record + voice stage
    names both bindings with their recorded hashes and the
    packet-relative replacements — resolution inside the
    packet is by hash, and every other shape stays blocked."""

    def setUp(self):
        super().setUp()
        self.register = self.dir / 'exceptions-register.json'
        self.record_rel = self.state.resolve().relative_to(
            self.register.resolve().parents[1]).as_posix()
        self.journal_abs = str(self.dir / 'tts-journal.jsonl')
        self.alignment_abs = str(self.dir / 'alignment.json')
        self.write_register([self.bf_row(), self.relocation_row()])

    def bf_row(self):
        return register_row('W-BF', rule='BACKFILL',
                            path=self.record_rel)

    def relocation_row(self, **overrides):
        # Verifier item 6: the register names bindings by
        # repository-relative artifact path (a whole-component
        # suffix of the sealed absolute string), never by one
        # machine's absolute path, and carries a real expiry.
        row = {'id': 'W-REL', 'rule': 'RELOCATION',
               'path': self.record_rel + ' (voice stage only)',
               'reason': 'fixture relocation reason',
               'owner': 'Nikita', 'expires': '2027-03-02',
               'bindings': [
                   {'field': 'tts_journal',
                    'artifact': '/'.join(
                        Path(self.journal_abs).parts[-2:]),
                    'sha256': self._sha('tts-journal.jsonl'),
                    'path': 'tts-journal.jsonl'},
                   {'field': 'narration_alignment',
                    'artifact': '/'.join(
                        Path(self.alignment_abs).parts[-2:]),
                    'sha256': self._sha('alignment.json'),
                    'path': 'alignment.json'}]}
        row.update(overrides)
        return row

    def write_register(self, rows):
        self.register.write_text(json.dumps(
            {'version': 1, 'exceptions': rows}),
            encoding='utf-8')

    def entry(self, **check_overrides):
        checks = {'synthesis_requests': 1, 'repair_requests': 0,
                  'tts_journal': {
                      'artifact': self.journal_abs,
                      'sha256': self._sha('tts-journal.jsonl')},
                  'narration_alignment': {
                      'artifact': self.alignment_abs,
                      'sha256': self._sha('alignment.json')}}
        checks.update(check_overrides)
        return {'artifact': 'voice.mp3',
                'sha256': self._sha('voice.mp3'),
                'date': '2026-11-30', 'recorded_by': 'test',
                'sealed_on': '2026-11-30T22:15:32+00:00',
                'checks': checks,
                'attestations': attest('voice')}

    def errors(self, entry):
        self.record_all()
        E.record_stage(self.state, 'text_lock', 'lock.json',
                       'test', '2026-11-19',
                       attestations=attest('text_lock'),
                       evidence=self.evidence_kit(),
                       backfill_register='W-BF')
        record = E.load(self.state)
        return [e for e in E.stage_rule_errors(
            record, 'voice', entry, base=self.dir,
            record_path=self.state)
            if 'production line' not in e]

    def test_relocation_row_confers_nothing(self):
        # Era deletion family 4: the relocation exception
        # is deleted — a register row naming the bindings
        # confers nothing; absolute paths escape, and no
        # WAIVED notes stand for voice.
        entry = self.entry()
        errs = self.errors(entry)
        self.assertTrue(any('tts_journal' in x and 'escapes' in x
                            for x in errs), errs)
        self.assertTrue(any('narration_alignment' in x
                            and 'escapes' in x for x in errs), errs)
        record = E.load(self.state)
        record['stages']['voice'] = entry
        self.assertEqual(
            E.public_waiver_notes(record, 'voice', self.dir,
                                  self.state), [])

    def test_no_row_stays_blocked(self):
        self.write_register([self.bf_row()])
        errs = self.errors(self.entry())
        self.assertTrue(any('tts_journal' in x and 'escapes' in x
                            for x in errs), errs)
        self.assertTrue(any('narration_alignment' in x
                            and 'escapes' in x for x in errs), errs)

    def test_wrong_hash_in_row_stays_blocked(self):
        row = self.relocation_row()
        row['bindings'][0]['sha256'] = '0' * 64
        self.write_register([self.bf_row(), row])
        errs = self.errors(self.entry())
        self.assertTrue(any('tts_journal' in x and 'escapes' in x
                            for x in errs), errs)

    def test_unnamed_field_gets_no_exception(self):
        row = self.relocation_row()
        row['bindings'] = row['bindings'][:1]
        self.write_register([self.bf_row(), row])
        errs = self.errors(self.entry())
        self.assertTrue(any('tts_journal' in x and 'escapes' in x
                            for x in errs), errs)
        self.assertTrue(any('narration_alignment' in x
                            and 'escapes' in x for x in errs), errs)

    def test_wrong_stage_scope_stays_blocked(self):
        self.write_register([self.bf_row(), self.relocation_row(
            path=self.record_rel + ' (scene_sample stage only)')])
        errs = self.errors(self.entry())
        self.assertTrue(any('tts_journal' in x and 'escapes' in x
                            for x in errs), errs)

    def test_wrong_record_path_stays_blocked(self):
        self.write_register([self.bf_row(), self.relocation_row(
            path='docs/ledger/task/other/episode-state.json '
                 '(voice stage only)')])
        errs = self.errors(self.entry())
        self.assertTrue(any('tts_journal' in x and 'escapes' in x
                            for x in errs), errs)

    def test_missing_replacement_file_stays_blocked(self):
        entry = self.entry()
        (self.dir / 'tts-journal.jsonl').unlink()
        errs = self.errors(entry)
        self.assertTrue(any('tts_journal' in x for x in errs),
                        errs)

    def test_symlink_escape_stays_blocked(self):
        import tempfile
        entry = self.entry()
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        outside = Path(td.name) / 'journal.jsonl'
        outside.write_bytes(
            (self.dir / 'tts-journal.jsonl').read_bytes())
        (self.dir / 'tts-journal.jsonl').unlink()
        (self.dir / 'tts-journal.jsonl').symlink_to(outside)
        errs = self.errors(entry)
        self.assertTrue(any('tts_journal' in x and 'escapes' in x
                            for x in errs), errs)

    def test_post_fix_seal_gets_no_exception(self):
        entry = self.entry()
        entry['sealed_on'] = '2026-12-05T10:00:00+00:00'
        errs = self.errors(entry)
        self.assertTrue(any('tts_journal' in x and 'escapes' in x
                            for x in errs), errs)

    def test_wrong_relative_artifact_stays_blocked(self):
        # A relative artifact that is not a whole-component
        # suffix of the sealed absolute string names a
        # different file and confers no exception.
        row = self.relocation_row()
        row['bindings'][0]['artifact'] = (
            'other-episode/tts-journal.jsonl')
        self.write_register([self.bf_row(), row])
        errs = self.errors(self.entry())
        self.assertTrue(any('tts_journal' in x and 'escapes' in x
                            for x in errs), errs)

    def test_duplicate_field_binding_gets_no_exception(self):
        # H1 (migration step 4): the row's bindings list is
        # a binding list — a row naming the same field twice
        # is malformed and confers no exception, even when
        # the duplicate is byte-identical (pre-fix the first
        # matching entry won and the exception stood).
        row = self.relocation_row()
        row['bindings'].append(dict(row['bindings'][0]))
        self.write_register([self.bf_row(), row])
        errs = self.errors(self.entry())
        self.assertTrue(any('tts_journal' in x and 'escapes' in x
                            for x in errs), errs)


class D6StalenessWaiver(unittest.TestCase):
    """W7 (v2.12 chart re-landing; شورا ruling 2026-12-03,
    remedy (a)): the D6 register-waiver path. A rule-D6 row
    waives a record's receipt staleness only when it binds the
    FULL four-file staleness surface (validate_shotlist.py,
    limits.json, build_stills_pack.py, layout.mjs) and every
    bound identity re-verifies at check time — the records and
    their sealed preflight bindings, the causing commits, the
    receipts' recorded before-hashes, the on-disk after-hashes,
    no other staleness anywhere in the receipt's surface, and
    the evidence bundle at its registered digest. A row
    binding only a subset is inert, exactly as if absent."""

    PRE = 'f' * 64
    # Never-expiring (date-bomb repair, 2026-12-06): the
    # staleness waiver is judged against date.today() at
    # check time (_d6_staleness_waiver_row), so the
    # shipped W7 row's 2027-03-03 horizon this fixture
    # once mirrored became a fuse — every no-`today`
    # test in this class died the day the calendar
    # crossed it. The boundary tests below pass their
    # own `today`, derived from this constant.
    # Round 8: the fixture's expiry is NEAR-TERM
    # (2026-12-31, inside WAIVER_HORIZON of the class's
    # today, 2026-12-03). It was '2999-01-01' — an
    # eternal expiry, which is exactly the G-NEW shape
    # the horizon now makes inert.
    EXPIRES = '2026-12-31'
    RECORD_REL = 'docs/ledger/task/fx-ep/episode-state.json'
    BUNDLE_REL = 'docs/ledger/waivers/W7'

    def setUp(self):
        self._old_sentinel = os.environ.get(E.TEST_SENTINEL_ENV)
        os.environ[E.TEST_SENTINEL_ENV] = '1'
        self.addCleanup(self._restore, E.TEST_SENTINEL_ENV,
                        self._old_sentinel)
        self._old_register = os.environ.get(E.REGISTER_ENV)
        self.addCleanup(self._restore, E.REGISTER_ENV,
                        self._old_register)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self._build_tree()
        self._build_receipt()
        self._build_bundle()
        self.record_path = self.root / self.RECORD_REL
        self.record_path.parent.mkdir(parents=True, exist_ok=True)
        self.record_path.write_text('{}', encoding='utf-8')
        self.entry = {'preflight': {'artifact': 'preflight.json',
                                    'sha256': self.PRE}}
        self.register = self.root / 'docs' / 'exceptions-register.json'
        os.environ[E.REGISTER_ENV] = str(self.register)
        self.write_register([self.row()])

    def _restore(self, name, value):
        if value is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = value

    # -- fixture construction ------------------------------------
    def _disk(self, rel):
        return (self.root / rel).read_bytes()

    def _build_tree(self):
        tools = self.root / 'TOOLCHAIN/FROZEN_FORMAT_V1/tools'
        src = self.root / 'TOOLCHAIN/FROZEN_FORMAT_V1/src'
        tools.mkdir(parents=True)
        src.mkdir(parents=True)
        self.after = {}
        for name in E.D6_GATE_MANIFEST['receipt_tools']:
            d = src if name.endswith('.mjs') else tools
            (d / name).write_bytes((name + ' after').encode())
            self.after[name] = self._sha_bytes(
                (name + ' after').encode())
        (src / 'limits.json').write_bytes(b'limits after')
        self.after['limits.json'] = self._sha_bytes(b'limits after')
        (src / 'deliverable-spec.json').write_bytes(b'spec after')
        self.after['deliverable-spec.json'] = self._sha_bytes(
            b'spec after')
        (tools / 'face_overlap.py').write_bytes(b'face after')
        self.after['face_overlap.py'] = self._sha_bytes(b'face after')
        (tools / 'deliverable_spec.py').write_bytes(b'dspec after')
        self.after['deliverable_spec.py'] = self._sha_bytes(
            b'dspec after')
        self.before = {}
        for path, name in list(E.D6_STALENESS_TOOL_NAMES.items()) + [
                (E.D6_STALENESS_CONFIG_PATH, 'limits.json')]:
            self.before[path] = self._sha_bytes(
                (name + ' before').encode())

    @staticmethod
    def _sha_bytes(b):
        return hashlib.sha256(b).hexdigest()

    def _build_receipt(self):
        tools = {}
        for name in E.D6_GATE_MANIFEST['receipt_tools']:
            tools[name] = self.after[name]
        for path, name in E.D6_STALENESS_TOOL_NAMES.items():
            tools[name] = self.before[path]
        tools['deliverable_spec.py'] = self.after[
            'deliverable_spec.py']
        tools['face_overlap.py'] = self.after['face_overlap.py']
        self.receipt = {
            'tools': tools,
            'config_sha256': self.before[
                E.D6_STALENESS_CONFIG_PATH],
            'spec_sha256': self.after['deliverable-spec.json'],
            'exit_status': 'complete', 'git': {'dirty': False}}

    def _build_bundle(self):
        bundle = self.root / self.BUNDLE_REL
        bundle.mkdir(parents=True)
        (bundle / 'README.md').write_bytes(b'fixture bundle')
        (bundle / 'revisions.json').write_bytes(b'{}')
        self.bundle_digest = E._bundle_digest(bundle)

    def row(self, **overrides):
        files = [{'path': p,
                  'before_sha256': self.before[p],
                  'after_sha256': self._after_for(p)}
                 for p in sorted(E.D6_STALENESS_FILE_PATHS)]
        row = {'id': 'W7', 'rule': 'D6',
               'path': self.RECORD_REL + ' (scene_sample stage only)',
               'reason': 'fixture W7 reason', 'owner': 'Nikita',
               'expires': self.EXPIRES,
               'd6_staleness': {
                   'records': [{'state_record': self.RECORD_REL,
                                'stage': 'scene_sample',
                                'episode': 'fx-ep',
                                'preflight_sha256': self.PRE}],
                   'causing_commits': ['a' * 40, 'b' * 40],
                   'files': files,
                   'evidence_bundle': self.BUNDLE_REL,
                   'evidence_digest': self.bundle_digest}}
        row.update(overrides)
        return row

    def _after_for(self, path):
        if path == E.D6_STALENESS_CONFIG_PATH:
            return self.after['limits.json']
        return self.after[E.D6_STALENESS_TOOL_NAMES[path]]

    def write_register(self, rows):
        self.register.write_text(json.dumps(
            {'version': 1, 'exceptions': rows}), encoding='utf-8')

    # -- the calls under test --------------------------------------
    def waive(self, **kw):
        import datetime
        kw.setdefault('episode', 'fx-ep')
        kw.setdefault('today', datetime.date(2026, 12, 3))
        return E._d6_register_waiver(self.entry, self.receipt,
                                     self.record_path, **kw)

    def blocked_pairs(self):
        return [('stale_tool', 'gate code changed since the '
                 'preflight ran (validate_shotlist.py) — the '
                 'receipt is stale'),
                ('stale_config', 'the gate config (limits.json) '
                 'changed since the preflight ran — the receipt '
                 'is stale')]

    def waive_blocked(self, blocked):
        return E._d6_waive_staleness(
            blocked, self.entry, {'receipt': self.receipt},
            self.record_path, 'fx-ep')

    # -- positive ---------------------------------------------------
    def test_full_binding_waives(self):
        found = self.waive()
        self.assertIsNotNone(found)
        row, match = found
        self.assertEqual(row['id'], 'W7')
        self.assertEqual(match['episode'], 'fx-ep')
        kept, note = self.waive_blocked(self.blocked_pairs())
        self.assertEqual(kept, [])
        self.assertIn('W7', note)
        self.assertIn('stale, not fresh', note)

    def test_expiry_day_itself_still_waives(self):
        import datetime
        self.assertIsNotNone(self.waive(
            today=datetime.date.fromisoformat(self.EXPIRES)))

    def test_far_future_expiry_is_inert(self):
        # Round 8 (re-attack 4, G-NEW): the report's
        # exact shape — a fully-bound row expiring
        # 2027-06-01 waiving a stale_config block in
        # December 2026. Beyond WAIVER_HORIZON the row
        # is inert: the waiver does not fire and both
        # blocked pairs stand.
        self.write_register([self.row(expires='2027-06-01')])
        self.assertIsNone(self.waive())
        kept, note = self.waive_blocked(self.blocked_pairs())
        self.assertEqual(kept, self.blocked_pairs())
        self.assertIsNone(note)

    def test_non_target_blocked_items_stand(self):
        pairs = self.blocked_pairs() + [
            ('layers', 'the bound preflight record carries no '
             'layers section')]
        kept, note = self.waive_blocked(pairs)
        self.assertEqual(kept, [pairs[2]])
        self.assertIsNotNone(note)

    def test_stale_tool_for_unbound_tool_stands(self):
        pairs = [('stale_tool', 'gate code changed since the '
                  'preflight ran (window_gates.py) — the '
                  'receipt is stale')]
        kept, note = self.waive_blocked(pairs)
        self.assertEqual(kept, pairs)
        self.assertIsNone(note)

    # -- negatives: the binding itself ------------------------------
    def test_subset_binding_is_inert(self):
        row = self.row()
        row['d6_staleness']['files'] = \
            row['d6_staleness']['files'][:2]
        self.assertIsNone(E._d6_staleness_binding(row))
        self.write_register([row])
        self.assertIsNone(self.waive())
        kept, note = self.waive_blocked(self.blocked_pairs())
        self.assertEqual(kept, self.blocked_pairs())
        self.assertIsNone(note)

    def test_foreign_path_in_binding_is_inert(self):
        row = self.row()
        row['d6_staleness']['files'].append({
            'path': 'TOOLCHAIN/FROZEN_FORMAT_V1/src/other.json',
            'before_sha256': '0' * 64, 'after_sha256': '1' * 64})
        self.assertIsNone(E._d6_staleness_binding(row))

    def test_missing_binding_is_inert(self):
        row = self.row()
        del row['d6_staleness']
        self.write_register([row])
        self.assertIsNone(self.waive())

    # -- negatives: verification legs --------------------------------
    def test_tampered_bundle_byte_no_waive(self):
        bundle = self.root / self.BUNDLE_REL
        (bundle / 'README.md').write_bytes(b'fixture bundle!')
        self.assertIsNone(self.waive())

    def test_wrong_after_hash_no_waive(self):
        row = self.row()
        row['d6_staleness']['files'][0]['after_sha256'] = '0' * 64
        self.write_register([row])
        self.assertIsNone(self.waive())

    def test_wrong_before_hash_no_waive(self):
        row = self.row()
        row['d6_staleness']['files'][0]['before_sha256'] = '0' * 64
        self.write_register([row])
        self.assertIsNone(self.waive())

    def test_expired_no_waive(self):
        import datetime
        self.assertIsNone(self.waive(
            today=datetime.date.fromisoformat(self.EXPIRES)
            + datetime.timedelta(days=1)))

    def test_wrong_episode_scope_no_waive(self):
        row = self.row()
        row['d6_staleness']['records'][0]['episode'] = 'other-ep'
        self.write_register([row])
        self.assertIsNone(self.waive())

    def test_wrong_record_path_no_waive(self):
        row = self.row()
        row['d6_staleness']['records'][0]['state_record'] = \
            'docs/ledger/task/other/episode-state.json'
        self.write_register([row])
        self.assertIsNone(self.waive())

    def test_wrong_preflight_binding_no_waive(self):
        row = self.row()
        row['d6_staleness']['records'][0]['preflight_sha256'] = \
            'e' * 64
        self.write_register([row])
        self.assertIsNone(self.waive())

    def test_extra_staleness_beyond_bound_set_no_waive(self):
        p = (self.root / 'TOOLCHAIN/FROZEN_FORMAT_V1/tools'
             / 'window_gates.py')
        p.write_bytes(b'window_gates.py edited later')
        self.assertIsNone(self.waive())

    def test_entry_removed_blocked_returns(self):
        self.write_register([])
        self.assertIsNone(self.waive())
        kept, note = self.waive_blocked(self.blocked_pairs())
        self.assertEqual(kept, self.blocked_pairs())
        self.assertIsNone(note)


class BindingListHardening(D6StalenessWaiver):
    """Migration step 4 (architecture-audit synthesis §2
    and §10 step 4; شورا decision 2026-12-03): hardenings
    H1/H2 as PERMANENT regression tests, generalised
    beyond the D6 waiver surface to every binding list
    episode_state.py maintains. H1: a binding list rejects
    duplicate path entries — the list is never collapsed
    through a set/dict that silently keeps one of two
    contradictory entries. H2: waiver validation and the
    trust loop resolve every bound tool through ONE
    canonical resolver (tools-dir-first); a resolved path
    that differs from the registered path BLOCKS. Both
    constructions are the Codex attack-check's, reproduced
    against the pre-fix code (the constructions WAIVED
    there): runtime/lab-fix-2026-12/d6-codex-answer.md."""

    # -- H1: the duplicate-path construction ----------------
    def test_duplicate_file_entry_with_wrong_hash_is_inert(self):
        # Codex construction 1: prepend a duplicate of a
        # bound file carrying after_sha256 = '0'*64, leaving
        # the correct entry later. Pre-fix, the binding
        # validator's set and the surface check's dict each
        # kept only the correct entry and the row waived.
        row = self.row()
        dup = dict(row['d6_staleness']['files'][0])
        dup['after_sha256'] = '0' * 64
        row['d6_staleness']['files'] = \
            [dup] + row['d6_staleness']['files']
        self.assertIsNone(E._d6_staleness_binding(row))
        self.write_register([row])
        self.assertIsNone(self.waive())
        kept, note = self.waive_blocked(self.blocked_pairs())
        self.assertEqual(kept, self.blocked_pairs())
        self.assertIsNone(note)

    def test_duplicate_file_entry_identical_is_inert(self):
        # Even a byte-identical duplicate is rejected: the
        # binding list names each bound path exactly once.
        row = self.row()
        row['d6_staleness']['files'].append(
            dict(row['d6_staleness']['files'][0]))
        self.assertIsNone(E._d6_staleness_binding(row))

    def test_duplicate_record_entry_is_inert(self):
        row = self.row()
        row['d6_staleness']['records'].append(
            dict(row['d6_staleness']['records'][0]))
        self.assertIsNone(E._d6_staleness_binding(row))
        self.write_register([row])
        self.assertIsNone(self.waive())

    def test_duplicate_register_id_fails_closed(self):
        # The register's own binding list (rows by id) has
        # always rejected duplicates structurally; pin it —
        # a duplicated id is an error and waives nothing.
        self.write_register([self.row(), self.row()])
        _by_id, errors = E._load_register()
        self.assertTrue(any('duplicated' in e for e in errors),
                        errors)
        self.assertIsNone(self.waive())

    # -- H2: the shadow-file construction -------------------
    def test_tools_shadow_of_bound_src_tool_no_waive(self):
        # Codex construction 2: plant tools/layout.mjs. The
        # trust loop resolves tools-dir-first and hashes the
        # shadow; pre-fix the surface check hashed the
        # registered src/layout.mjs and skipped the name in
        # its every-other-tool loop, so the shadow escaped
        # and the row waived. Post-fix the surface check
        # resolves the bound name canonically and requires
        # the resolved path to BE the registered path.
        shadow = (self.root / 'TOOLCHAIN/FROZEN_FORMAT_V1'
                  / 'tools' / 'layout.mjs')
        shadow.write_bytes(b'layout.mjs shadow')
        self.assertIsNone(self.waive())
        kept, note = self.waive_blocked(self.blocked_pairs())
        self.assertEqual(kept, self.blocked_pairs())
        self.assertIsNone(note)

    def test_canonical_resolver_prefers_tools_dir(self):
        tools = self.root / 'TOOLCHAIN/FROZEN_FORMAT_V1/tools'
        src = self.root / 'TOOLCHAIN/FROZEN_FORMAT_V1/src'
        # The fixture tree: validate_shotlist.py only in
        # tools/, layout.mjs only in src/.
        self.assertEqual(
            E._resolve_receipt_tool(tools, src,
                                    'validate_shotlist.py'),
            tools / 'validate_shotlist.py')
        self.assertEqual(
            E._resolve_receipt_tool(tools, src, 'layout.mjs'),
            src / 'layout.mjs')
        # A planted shadow wins the resolution — for EVERY
        # consumer, which is exactly why the surface check
        # can require resolved == registered.
        (tools / 'layout.mjs').write_bytes(b'shadow')
        self.assertEqual(
            E._resolve_receipt_tool(tools, src, 'layout.mjs'),
            tools / 'layout.mjs')
        self.assertIsNone(E._resolve_receipt_tool(
            tools, src, 'no_such_tool.py'))


class RepairLogBinding(EpisodeStateFixture):
    """v2.12 item 6, Decision 3: the repair log is hash-bound
    for new seals and verified structurally — journal
    adjudications plus one Repair section per counted repair,
    each with a defect-proof and a post-repair-verification
    block. E11's sealed narrative form passes the compatible
    verification against its real record; E12 (0 repairs)
    passes on count only."""

    JOURNAL = (
        '{"part": 1, "take": "main", "status": "DISPATCH"}\n'
        '{"part": 1, "take": "main", "status": "OK"}\n'
        '{"part": 1, "take": "main", '
        '"status": "DEFECTIVE-DISCARDED"}\n'
        '{"part": 1, "take": "r1", "status": "DISPATCH"}\n'
        '{"part": 1, "take": "r1", "status": "OK"}\n'
        '{"part": 1, "take": "r1", "status": "ACCEPTED"}\n')

    LOG = (
        '# Voice record\n\n'
        '### Repair 1 — whole-take regeneration\n\n'
        '**Defect proof.** The take misread a locked word, '
        'proven by two independent ASR passes.\n\n'
        '**Post-repair verification.** The replacement take '
        'was adjudicated end to end: zero genuine '
        'deviations.\n')

    def new_seal_entry(self, journal=None, log=None, repairs=1,
                       log_shape='bound', log_sha=None):
        (self.dir / 'tts-journal.jsonl').write_text(
            self.JOURNAL if journal is None else journal,
            encoding='utf-8')
        checks = {'synthesis_requests': 1,
                  'repair_requests': repairs,
                  'tts_journal': {
                      'artifact': 'tts-journal.jsonl',
                      'sha256': self._sha('tts-journal.jsonl')},
                  'narration_alignment': {
                      'artifact': 'alignment.json',
                      'sha256': self._sha('alignment.json')}}
        if log_shape != 'absent':
            (self.dir / 'voice.md').write_text(
                self.LOG if log is None else log,
                encoding='utf-8')
            if log_shape == 'bound':
                checks['repair_log'] = {
                    'artifact': 'voice.md',
                    'sha256': log_sha or self._sha('voice.md')}
            else:
                checks['repair_log'] = 'voice.md'
        return {'artifact': 'voice.mp3',
                'sha256': self._sha('voice.mp3'),
                'date': '2026-11-30', 'recorded_by': 'test',
                'sealed_on': '2026-12-05T10:00:00+00:00',
                'checks': checks,
                'attestations': attest('voice'),
                'backfill_register': 'W-BF'}

    def errors(self, entry):
        self.record_all()
        E.record_stage(self.state, 'text_lock', 'lock.json',
                       'test', '2026-11-19',
                       attestations=attest('text_lock'),
                       evidence=self.evidence_kit(),
                       backfill_register='W-BF')
        record = E.load(self.state)
        return [e for e in E.stage_rule_errors(
            record, 'voice', entry, base=self.dir,
            record_path=self.state)
            if 'production line' not in e]

    def test_new_seal_bound_log_passes(self):
        self.assertEqual(self.errors(self.new_seal_entry()), [])

    def test_new_seal_bare_string_fails_closed(self):
        errs = self.errors(self.new_seal_entry(log_shape='bare'))
        self.assertTrue(any('hash-bound binding' in x
                            for x in errs), errs)

    def test_new_seal_tampered_log_fails(self):
        errs = self.errors(self.new_seal_entry(log_sha='0' * 64))
        self.assertTrue(any('repair_log has changed' in x
                            for x in errs), errs)

    def test_new_seal_missing_section_fails(self):
        errs = self.errors(self.new_seal_entry(
            log='# Voice record\n\nNo repairs logged.\n'))
        self.assertTrue(any('Repair sections' in x for x in errs),
                        errs)

    def test_new_seal_section_without_proof_fails(self):
        log = ('# Voice record\n\n'
               '### Repair 1 — whole-take regeneration\n\n'
               '**Post-repair verification.** Verified.\n')
        errs = self.errors(self.new_seal_entry(log=log))
        self.assertTrue(any('no defect-proof block' in x
                            for x in errs), errs)

    def test_sections_with_zero_repairs_fail(self):
        journal = ('{"part": 1, "take": "main", '
                   '"status": "OK"}\n')
        errs = self.errors(self.new_seal_entry(
            journal=journal, repairs=0))
        self.assertTrue(any('Repair sections' in x for x in errs),
                        errs)

    def test_repair_without_discard_row_fails(self):
        journal = self.JOURNAL.replace(
            '{"part": 1, "take": "main", '
            '"status": "DEFECTIVE-DISCARDED"}\n', '')
        errs = self.errors(self.new_seal_entry(journal=journal))
        self.assertTrue(any('DEFECTIVE-DISCARDED' in x
                            for x in errs), errs)

    def test_repair_without_accepted_row_fails(self):
        journal = self.JOURNAL.replace(
            '{"part": 1, "take": "r1", "status": "ACCEPTED"}\n',
            '')
        errs = self.errors(self.new_seal_entry(journal=journal))
        self.assertTrue(any('no ACCEPTED' in x for x in errs),
                        errs)


    def test_e11_real_record_passes_compatible_verification(self):
        self._restore_register_env()
        summary = closed_summary(11)
        self.assertTrue(E._is_closed_packet(
            ROOT / summary['record']))
        self.assertTrue(summary['licences'])


    def test_e12_real_record_passes_on_count_only(self):
        self._restore_register_env()
        summary = closed_summary(12)
        self.assertTrue(E._is_closed_packet(
            ROOT / summary['record']))
        self.assertTrue(summary['licences'])

class StillsPackContainment(EpisodeStateFixture):
    """R6-F19 + R4-A: pack-internal hashes re-verified, probe
    cross-checked against the pack's own questions."""

    PACK = {'sheets': [], 'questions_file': 'questions.json',
            'questions': 2}
    QUESTIONS = {'questions': [{'qid': 'Q-A'}, {'qid': 'Q-B'}]}

    def setUp(self):
        super().setUp()
        import hashlib, json
        (self.dir / 'sheet-00.jpg').write_bytes(b'sheet-bytes')
        self.pack = dict(self.PACK)
        self.pack['sheets'] = [{
            'file': 'sheet-00.jpg',
            'sha256': hashlib.sha256(b'sheet-bytes').hexdigest()}]
        qtext = json.dumps(self.QUESTIONS)
        (self.dir / 'questions.json').write_text(qtext,
                                                 encoding='utf-8')
        self.pack['questions_sha256'] = hashlib.sha256(
            qtext.encode()).hexdigest()
        self.pack_text = json.dumps(self.pack)
        (self.dir / 'stills-pack.json').write_text(
            self.pack_text, encoding='utf-8')
        (self.dir / 'stills-triage.md').write_text(
            StillsReviewGate.TRIAGE_TEXT, encoding='utf-8')

    def entry(self, probe_results=None, probe_count=2):
        import hashlib
        if probe_results is None:
            probe_results = [{'qid': 'Q-A', 'verdict': 'match'},
                             {'qid': 'Q-B', 'verdict': 'match'}]
        return {'artifact': 'full.mp4',
                'sha256': self._sha('full.mp4'),
                'date': '2026-11-23', 'recorded_by': 'test',
                'sealed_on': '2026-11-23',
                'attestations': attest('full_render'),
                'cold_review': {
                    'file_sha256': self._sha('full.mp4'),
                    'routes': ['gemini-web'],
                    'triage_ref': 'stills-triage.md',
                    'triage_sha256': hashlib.sha256(
                        StillsReviewGate.TRIAGE_TEXT
                        .encode()).hexdigest()},
                'stills_review': {
                    'pack_ref': 'stills-pack.json',
                    'pack_sha256': hashlib.sha256(
                        self.pack_text.encode()).hexdigest(),
                    'routes': ['gemini-web'],
                    'triage_ref': 'stills-triage.md',
                    'triage_sha256': hashlib.sha256(
                        StillsReviewGate.TRIAGE_TEXT
                        .encode()).hexdigest(),
                    'muted_probe': {'questions': probe_count,
                                    'results': probe_results}}}

    def errors(self, entry):
        # F8 advisory at the seal (family 5): the
        # containment producer check directly.
        return E._stills_review_errors(
            'full_render', entry, base=self.dir)

    def test_valid_pack_and_probe_pass(self):
        # Dated 2026-11-23: stills gate applies from its own
        # cutoff only at verify of >= 2026-11-24 entries... the
        # entry carries the review voluntarily; use the full
        # render date path instead: errors must be empty apart
        # from the stills-cutoff exemption — assert containment
        # specifically by checking a tampered variant below and
        # the clean variant here via a 2026-11-24 date-only seal
        # (grandfathered for D6, stills-bound).
        e = self.entry()
        e['date'] = '2026-11-24'
        e['sealed_on'] = '2026-11-24'
        errs = self.errors(e)
        self.assertFalse(any('stills' in x or 'probe' in x
                             for x in errs), errs)

    def test_probe_result_not_in_pack_blocks(self):
        e = self.entry(probe_results=[
            {'qid': 'Q-A', 'verdict': 'match'},
            {'qid': 'Q-FORGED', 'verdict': 'match'}])
        e['date'] = '2026-11-24'
        e['sealed_on'] = '2026-11-24'
        errs = self.errors(e)
        self.assertTrue(any('not a question in the pack' in x
                            for x in errs), errs)

    def test_probe_count_disagreeing_with_pack_blocks(self):
        e = self.entry(probe_count=3, probe_results=[
            {'qid': 'Q-A', 'verdict': 'match'},
            {'qid': 'Q-B', 'verdict': 'match'},
            {'qid': 'Q-B', 'verdict': 'match'}])
        e['date'] = '2026-11-24'
        e['sealed_on'] = '2026-11-24'
        errs = self.errors(e)
        self.assertTrue(any("pack itself holds 2" in x for x in errs),
                        errs)

    def test_tampered_sheet_blocks(self):
        (self.dir / 'sheet-00.jpg').write_bytes(b'other-bytes')
        e = self.entry()
        e['date'] = '2026-11-24'
        e['sealed_on'] = '2026-11-24'
        errs = self.errors(e)
        self.assertTrue(any('sheets[].sha256' in x for x in errs),
                        errs)

    def test_missing_questions_file_blocks(self):
        (self.dir / 'questions.json').unlink()
        e = self.entry()
        e['date'] = '2026-11-24'
        e['sealed_on'] = '2026-11-24'
        errs = self.errors(e)
        self.assertTrue(any('questions file' in x
                            and 'missing' in x
                            for x in errs), errs)

    def _rebind_pack(self, pack):
        import hashlib, json
        text = json.dumps(pack)
        (self.dir / 'stills-pack.json').write_text(
            text, encoding='utf-8')
        e = self.entry()
        e['date'] = '2026-11-24'
        e['sealed_on'] = '2026-11-24'
        e['stills_review']['pack_sha256'] = hashlib.sha256(
            text.encode()).hexdigest()
        return e

    def test_no_questions_file_blocks(self):
        # CR PR #8 6f5: a numeric count plus an inline
        # list never substitutes for the verified file.
        pack = dict(self.pack)
        del pack['questions_file']
        del pack['questions_sha256']
        pack['questions'] = [{'qid': 'Q-A'}, {'qid': 'Q-B'}]
        errs = self.errors(self._rebind_pack(pack))
        self.assertTrue(any('no questions_file' in x
                            for x in errs), errs)

    def test_inline_ids_never_override_questions_file(self):
        # Inline IDs naming other questions are ignored:
        # the file's Q-A/Q-B are the only cross-check
        # source, so the honest probe passes and a probe
        # answering an inline-only ID blocks.
        pack = dict(self.pack)
        pack['questions'] = [{'qid': 'Q-INLINE'}]
        e = self._rebind_pack(pack)
        errs = self.errors(e)
        self.assertFalse(any('stills' in x or 'probe' in x
                             for x in errs), errs)
        pack2 = dict(self.pack)
        pack2['questions'] = [{'qid': 'Q-INLINE'},
                              {'qid': 'Q-OTHER'}]
        e2 = self._rebind_pack(pack2)
        e2['stills_review']['muted_probe'] = {
            'questions': 2,
            'results': [{'qid': 'Q-INLINE',
                         'verdict': 'match'},
                        {'qid': 'Q-OTHER',
                         'verdict': 'match'}]}
        errs = self.errors(e2)
        self.assertTrue(any('not a question in the pack'
                            in x for x in errs), errs)

    def test_tampered_questions_file_blocks(self):
        (self.dir / 'questions.json').write_text(
            '{"questions": []}', encoding='utf-8')
        e = self.entry()
        e['date'] = '2026-11-24'
        e['sealed_on'] = '2026-11-24'
        errs = self.errors(e)
        self.assertTrue(any('questions_sha256' in x for x in errs),
                        errs)


class EvidenceRoleSchemas(EpisodeStateFixture):
    """R5-#14: a file bound under a schema'd evidence role must
    carry that role's content."""

    def entry(self, files_content):
        import hashlib
        files = {}
        for name, (rel, text) in files_content.items():
            (self.dir / rel).write_text(text, encoding='utf-8')
            files[name] = {'artifact': rel,
                           'sha256': hashlib.sha256(
                               text.encode()).hexdigest()}
        return {'artifact': 'lock.json',
                'sha256': hashlib.sha256(
                    b'lock.json-bytes').hexdigest(),
                'date': '2026-11-23', 'recorded_by': 'test',
                'attestations': attest('text_lock'),
                'evidence': {'files': files,
                             'reviewer': 'Fixture Reviewer'}}

    def test_matching_roles_pass(self):
        e = self.entry({
            'claim_ledger': ('ledger.csv',
                             'claim_id,claim\nC1,text\n'),
            'independent_review': ('review.md',
                                   'Item 1: PASS\n')})
        self.assertEqual(
            E._evidence_errors(self.dir, 'text_lock', e), [])

    def test_mislabelled_role_blocks(self):
        # A review-shaped file bound as the claim ledger.
        e = self.entry({
            'claim_ledger': ('ledger.csv',
                             '# Review\nItem 1: PASS\n')})
        errs = E._evidence_errors(self.dir, 'text_lock', e)
        self.assertTrue(any('bound as a claim ledger' in x
                            for x in errs), errs)

    def test_verdictless_review_blocks(self):
        e = self.entry({
            'independent_review': ('review.md',
                                   'looks fine overall\n')})
        errs = E._evidence_errors(self.dir, 'text_lock', e)
        self.assertTrue(any('no PASS/FAIL verdicts' in x
                            for x in errs), errs)


class RecursiveRehashAndStatus(EpisodeStateFixture):
    """R4-F + R5-#11 + R5-#5: verify re-hashes every stage;
    status reports rule-cleanliness; locally present
    byte_source bytes are hash-checked."""

    def test_verify_stage_rehashes_earlier_stages(self):
        self.record_all()
        E.record_stage(self.state, 'text_lock', 'lock.json', 'test',
                       '2026-11-19', attestations=attest('text_lock'),
                       evidence=self.evidence_kit(),
                       backfill_register='W-BF')
        (self.dir / 'plan.md').write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError, "stage 'topic'"):
            E.verify_stage(self.state, 'text_lock')
        with self.assertRaisesRegex(ValueError, "stage 'topic'"):
            E.verify_previous(self.state, 'voice')

    def test_record_refuses_over_tampered_earlier_artifact(self):
        self.record_all()
        (self.dir / 'plan.md').write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError, 'integrity scan'):
            E.record_stage(self.state, 'text_lock', 'lock.json',
                           'test', '2026-11-19',
                           attestations=attest('text_lock'),
                           evidence=self.evidence_kit(),
                       backfill_register='W-BF')

    def test_status_names_blocked_stage_and_rules(self):
        self.record_all()
        record = E.load(self.state)
        record['stages']['comparison']['attestations'] = [
            {'rule': 'M2', 'status': 'done'}]
        record['state_sha256'] = E._seal(record)
        self.state.write_bytes(E._encode(record))
        st = E.status(self.state)
        self.assertTrue(st['comparison'].startswith('blocked'),
                        st)
        self.assertIn('M2', st['comparison'])
        self.assertEqual(st['topic'], 'recorded')

    def legacy_package_record(self, source_bytes):
        import hashlib
        (self.dir / 'source.bin').write_bytes(source_bytes)
        pkg_sha = hashlib.sha256(
            b'package.zip-bytes').hexdigest()
        # Era deletion family 5: F7 binds every open
        # final_package seal.
        triage = {'schema': 1, 'film_sha256': pkg_sha,
                  'findings': [{'id': 'F1',
                              'disposition': 'REJECTED',
                              'evidence': 'checked'}]}
        raw = (json.dumps(triage) + '\n').encode()
        (self.dir / 'triage.json').write_bytes(raw)
        stub = {'artifact': 'package.zip',
                'sha256': pkg_sha, 'date': '2026-11-19'}
        ticks = typed_line_checklist(
            self.dir, 'final_package', stub,
            day='2026-11-19')
        record = {'schema': E.SCHEMA, 'episode': 'e19-legacy',
                  'stages': {'final_package': {
                      'line_checklist': ticks,
                      'artifact': 'package.zip',
                      'sha256': pkg_sha,
                      'date': '2026-11-19', 'recorded_by': 'test',
                      'sealed_on': '2026-11-19T09:00:00+00:00',
                      'cold_review': {
                          'file_sha256': pkg_sha,
                          'routes': ['test-route'],
                          'triage_ref': 'triage.json',
                          'triage_sha256': hashlib.sha256(
                              raw).hexdigest()},
                      'byte_source': {
                          'repo': 'fixture/releases', 'tag': 'v1',
                          'asset': 'package.zip',
                          'local_path': 'source.bin'}}}}
        record['state_sha256'] = E._seal(record)
        self.state.write_bytes(E._encode(record))

    def test_byte_source_local_bytes_mismatch_blocks(self):
        self.legacy_package_record(b'not-the-sealed-bytes')
        with self.assertRaisesRegex(ValueError, 'byte_source bytes'):
            E.verify_stage(self.state, 'final_package')

    def test_byte_source_local_bytes_match_passes(self):
        self.legacy_package_record(b'package.zip-bytes')
        self.assertEqual(E.verify_stage(self.state, 'final_package'),
                         'final_package')


class RootFixBindings(unittest.TestCase):
    """2026-12-04 root fix: _d6_rootfix_errors enforces the
    zoom-framing / EndCard bindings present-only (H9
    pattern). Pre-fix records (neither half of a pair) are
    tolerated; a stripped half is BLOCKED; a present pair
    is value-checked (verdict PASS, tool hash current)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.tools = Path(self.tmp.name)
        self.hashes = {}
        for _, name in E.ROOTFIX_LAYER_TOOLS:
            data = (name + ' gate bytes').encode()
            (self.tools / name).write_bytes(data)
            self.hashes[name] = hashlib.sha256(data).hexdigest()

    def _preflight(self, layers=None, tools=None):
        return {'layers': layers or {},
                'receipt': {'tools': tools or {}}}

    def _full(self, verdict='PASS'):
        layers = {ln: verdict for ln, _ in E.ROOTFIX_LAYER_TOOLS}
        return self._preflight(layers, dict(self.hashes))

    def test_pre_fix_shape_tolerated(self):
        blocked, fails = E._d6_rootfix_errors(
            self._preflight(), {}, self.tools)
        self.assertEqual((blocked, fails), ([], []))

    def test_full_binding_clean(self):
        pf = self._full()
        blocked, fails = E._d6_rootfix_errors(
            pf, pf['receipt']['tools'], self.tools)
        self.assertEqual((blocked, fails), ([], []))

    def test_layer_fail_is_a_fail(self):
        pf = self._full(verdict='FAIL')
        blocked, fails = E._d6_rootfix_errors(
            pf, pf['receipt']['tools'], self.tools)
        self.assertEqual(blocked, [])
        self.assertEqual(len(fails), 2)

    def test_stale_tool_blocked(self):
        pf = self._full()
        tools = dict(self.hashes)
        tools['zoom_framing_check.py'] = '0' * 64
        blocked, fails = E._d6_rootfix_errors(
            pf, tools, self.tools)
        self.assertEqual(len(blocked), 1)
        # Round 6: the root-fix tools' staleness carries
        # its own non-excusable key.
        self.assertEqual(blocked[0][0], 'rootfix_stale_tool')
        self.assertIn('zoom_framing_check.py', blocked[0][1])

    def test_stripped_tool_key_blocked(self):
        pf = self._full()
        tools = dict(self.hashes)
        del tools['endcard_check.py']
        blocked, _ = E._d6_rootfix_errors(pf, tools, self.tools)
        self.assertEqual(len(blocked), 1)
        self.assertIn('endcard', blocked[0][1])

    def test_stripped_layer_blocked(self):
        pf = self._full()
        layers = dict(pf['layers'])
        del layers['zoom_framing']
        pf = self._preflight(layers, dict(self.hashes))
        blocked, _ = E._d6_rootfix_errors(
            pf, pf['receipt']['tools'], self.tools)
        self.assertEqual(len(blocked), 1)
        self.assertIn('zoom_framing', blocked[0][1])


class RootFixEraBindings(unittest.TestCase):
    """Gate repair E6/E3 + supplement S1 (2026-12-04):
    _d6_rootfix_mandatory_errors makes the root-fix bindings
    MANDATORY for scene_sample entries dated on/after
    ROOTFIX_BINDING_FROM — the present-only check passed
    a record with both halves stripped, so neither gate
    was ever mandatory at seal time. Pre-effective
    entries keep the present-only behaviour."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.tools = Path(self.tmp.name)
        self.hashes = {}
        for _, name in E.ROOTFIX_LAYER_TOOLS:
            data = (name + ' gate bytes').encode()
            (self.tools / name).write_bytes(data)
            self.hashes[name] = hashlib.sha256(data).hexdigest()
        cat = b'{"published": [], "queue": []}'
        self.catalogue = Path(self.tmp.name) / 'catalogue.json'
        self.catalogue.write_bytes(cat)
        self.cat_hash = hashlib.sha256(cat).hexdigest()

    def _entry(self, date):
        return {'date': date}

    def _full(self, verdict='PASS', cat_hash=None):
        # Round 8 repair (re-attack 3, NV-8): the fixture
        # once modelled a "full" preflight as layer
        # verdicts + a hash-only endcard section and NO
        # zoom section at all — the exact absence shape
        # NV-8 attacks. A real preflight writer records
        # full sections; the fixture now does too.
        layers = {ln: verdict for ln, _ in E.ROOTFIX_LAYER_TOOLS}
        return {'layers': layers,
                'zoom_framing': {'status': verdict,
                                 'shots': [{'state': verdict}]},
                'endcard': {'catalogue_sha256':
                            self.cat_hash if cat_hash is None
                            else cat_hash,
                            'status': verdict,
                            'cards': [{'state': verdict}]}}

    def _era(self, entry, pf, tools):
        return E._d6_rootfix_mandatory_errors(
            entry, pf, tools, self.tools,
            catalogue_path=self.catalogue)

    def test_post_effective_stripped_record_refused(self):
        # S1's exact attack: both layer verdicts AND both
        # receipt tools absent (and no catalogue binding).
        blocked, fails = self._era(
            self._entry('2026-12-06'),
            {'layers': {}}, {})
        self.assertEqual(fails, [])
        keys = [k for k, _ in blocked]
        self.assertEqual(keys.count('rootfix_binding'), 5)

    def test_pre_effective_stripped_record_refused_too(self):
        # Era deletion family 4: no binding era — a
        # pre-2026-12-05-dated open entry is refused too.
        blocked, fails = self._era(
            self._entry('2026-12-04'),
            {'layers': {}}, {})
        self.assertEqual(fails, [])
        self.assertEqual(
            [k for k, _ in blocked].count('rootfix_binding'), 5)

    def test_post_effective_full_binding_clean(self):
        blocked, fails = self._era(
            self._entry('2026-12-06'), self._full(),
            dict(self.hashes))
        self.assertEqual((blocked, fails), ([], []))

    def test_post_effective_recorded_fail_still_fails(self):
        blocked, fails = self._era(
            self._entry('2026-12-06'),
            self._full(verdict='FAIL'), dict(self.hashes))
        self.assertEqual(blocked, [])
        self.assertEqual(len(fails), 2)

    def test_post_effective_stale_tool_blocked(self):
        tools = dict(self.hashes)
        tools['endcard_check.py'] = '0' * 64
        blocked, _ = self._era(
            self._entry('2026-12-06'), self._full(), tools)
        self.assertEqual(len(blocked), 1)
        self.assertEqual(blocked[0][0], 'rootfix_stale_tool')

    def test_post_effective_wrong_catalogue_blocked(self):
        # E3 at seal time: the preflight read a catalogue
        # that is not the canonical one.
        blocked, _ = self._era(
            self._entry('2026-12-06'),
            self._full(cat_hash='0' * 64), dict(self.hashes))
        self.assertEqual(len(blocked), 1)
        self.assertEqual(blocked[0][0], 'stale_catalogue')

    def test_post_effective_missing_catalogue_hash_blocked(self):
        pf = self._full()
        pf['endcard'] = {}
        blocked, _ = self._era(
            self._entry('2026-12-06'), pf, dict(self.hashes))
        self.assertEqual(len(blocked), 1)
        self.assertEqual(blocked[0][0], 'rootfix_binding')

    def test_layer_verdict_contradicting_its_section_fails(self):
        # Round 4, V1: the forged-PASS shape — layers
        # claim PASS while the record's own endcard
        # section reports FAIL (self-hash recomputed;
        # the seal reads the record's content, and the
        # content contradicts itself).
        pf = self._full()
        pf['endcard'] = {'catalogue_sha256': self.cat_hash,
                         'status': 'FAIL',
                         'cards': [{'state': 'FAIL'}]}
        blocked, fails = self._era(
            self._entry('2026-12-06'), pf, dict(self.hashes))
        self.assertEqual(blocked, [])
        self.assertTrue(any('endcard' in f and 'section' in f
                            for f in fails), str(fails))

    def test_section_status_contradicting_its_cards_fails(self):
        # The other direction: the section claims PASS
        # over cards that derive FAIL.
        pf = self._full()
        pf['endcard'] = {'catalogue_sha256': self.cat_hash,
                         'status': 'PASS',
                         'cards': [{'state': 'PASS'},
                                   {'state': 'FAIL'}]}
        _blocked, fails = self._era(
            self._entry('2026-12-06'), pf, dict(self.hashes))
        self.assertTrue(any('derive' in f for f in fails),
                        str(fails))

    def test_consistent_sections_stay_clean(self):
        pf = self._full()
        pf['endcard'] = {'catalogue_sha256': self.cat_hash,
                         'status': 'PASS',
                         'cards': [{'state': 'PASS'}]}
        pf['zoom_framing'] = {'status': 'PASS',
                              'shots': [{'state': 'PASS'},
                                        {'state':
                                         'OUT_OF_SCOPE'}]}
        blocked, fails = self._era(
            self._entry('2026-12-06'), pf, dict(self.hashes))
        self.assertEqual((blocked, fails), ([], []))


class OverrideCannotExcuseRootfixBindings(unittest.TestCase):
    """Round 4, V1 (second half): one unsigned
    overrides.json row naming every excuse key cleared
    all five rootfix_binding refusals of a stripped
    post-cutoff record — the keys were excusable, so the
    mandatory bindings were optional in disguise. The
    keys are now NON-EXCUSABLE (missing substance, like
    inputs/layers): the five refusals stand whatever the
    row names."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def test_stripped_record_refusals_stand_over_override(self):
        import hashlib as _hl
        pre = 'f' * 64
        preflight = {
            'shotlist_sha256': 'a' * 64,
            'manifest_sha256': 'b' * 64,
            'layers': {},
            'receipt': {'exit_status': 'complete',
                        'git': {'dirty': False},
                        'tools': {},
                        'config_sha256': 'c' * 64},
            'endcard': {}}
        body = {k: v for k, v in preflight.items()}
        preflight['record_sha256'] = _hl.sha256(
            (json.dumps(body, sort_keys=True,
                        ensure_ascii=False, indent=2,
                        allow_nan=False) + '\n'
             ).encode()).hexdigest()
        row = {'gate': 'D6', 'preflight_sha256': pre,
               'by': 'red-team', 'date': '2026-12-05',
               # Round 6: the row BINDS (episode named,
               # live expiry) so the refusals below stand
               # on the NON_EXCUSABLE keys themselves,
               # not on the row being inert.
               'episode': 'e15-bank-holiday',
               'expires': '2027-01-01',
               'reason': 'excuse everything',
               'excuses': ['rootfix_binding', 'stale_tool',
                           'rootfix_stale_tool',
                           'stale_catalogue', 'stale_config',
                           'dirty_tree', 'exit_status',
                           'receipt_stripped', 'inputs',
                           'gate_sections', 'layers',
                           'narration_unbound']}
        ov_bytes = (json.dumps({'overrides': [row]},
                               indent=1) + '\n').encode()
        (self.base / 'overrides.json').write_bytes(ov_bytes)
        entry = {'date': '2026-12-06',
                 'preflight': {'artifact': 'preflight.json',
                               'sha256': pre},
                 'overrides_sha256':
                     _hl.sha256(ov_bytes).hexdigest()}
        blocked, _fails, _notes = E._d6_trust_errors(
            entry, self.base, preflight,
            episode='e15-bank-holiday')
        era_blocked = [m for m in blocked
                       if 'mandatory' in m]
        self.assertEqual(len(era_blocked), 5, str(blocked))


class ProductionCatalogueMarking(unittest.TestCase):
    """Round 4, E-F: recording a topic stage marks the
    episode in production in the series catalogue — the
    writer `in_production` never had. Era-gated to topic
    stages dated on/after PRODUCTION_CATALOGUE_FROM
    (2026-12-06); earlier topic stages record as before."""

    CAT = {"published": [],
           "queue": [{"topic": "The Bank Holiday, 1933",
                      "card_title": "THE BANK HOLIDAY"},
                     {"topic": "Black Friday, 1869",
                      "card_title": "THE BLACK FRIDAY"}],
           "in_production": None}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name) / 'e19-fixture'
        self.dir.mkdir()
        (self.dir / 'plan.md').write_text('topic plan')
        self.state = self.dir / 'episode-state.json'
        self.catalogue = self.dir / 'series-catalogue.json'
        self.catalogue.write_text(json.dumps(self.CAT))
        # Round 6: in the marking era record_stage binds
        # the CANONICAL catalogue path. This fixture's
        # catalogue plays the canonical role in its
        # world, so the seam is pointed at it — the
        # non-canonical refusal itself is proven in
        # RecordStageCatalogueBindingRound6 below.
        self._orig_canon = E._canonical_catalogue_path
        E._canonical_catalogue_path = lambda: self.catalogue
        self.addCleanup(self._restore_canon)

    def _restore_canon(self):
        E._canonical_catalogue_path = self._orig_canon

    def _record(self, date, **kw):
        kw = {**topic_current_kwargs(self.dir, date), **kw}
        return E.record_stage(
            self.state, 'topic', 'plan.md', 'test', date,
            attestations=attest('topic'), **kw)

    def test_post_cutoff_topic_without_catalogue_refused(self):
        with pinned_clock('2026-12-06T10:00:00+00:00'):
            with self.assertRaises(ValueError) as cm:
                self._record('2026-12-06')
        self.assertIn('in production', str(cm.exception))
        self.assertFalse(self.state.exists())

    def test_post_cutoff_topic_marks_production(self):
        with pinned_clock('2026-12-06T10:00:00+00:00'):
            self._record(
                '2026-12-06',
                catalogue_topic='The Bank Holiday, 1933',
                catalogue_path=str(self.catalogue))
        doc = json.loads(self.catalogue.read_text())
        self.assertEqual(
            doc['in_production'],
            {'topic': 'The Bank Holiday, 1933',
             'card_title': 'THE BANK HOLIDAY',
             'aliases': []})
        self.assertEqual([q['topic'] for q in doc['queue']],
                         ['Black Friday, 1869'])
        record = E.load(self.state)
        self.assertIn('topic', record['stages'])

    def test_pre_cutoff_topic_refused_without_pair(self):
        # Era deletion family 4: no catalogue era.
        with pinned_clock('2026-12-05T10:00:00+00:00'):
            with self.assertRaises(ValueError) as cm:
                self._record('2026-12-05')
        self.assertIn('in production', str(cm.exception))

    def test_catalogue_args_on_another_stage_refused(self):
        with pinned_clock('2026-12-05T10:00:00+00:00'):
            self._record(
                '2026-12-05',
                catalogue_topic='The Bank Holiday, 1933',
                catalogue_path=str(self.catalogue))
        with pinned_clock('2026-12-06T10:00:00+00:00'):
            with self.assertRaises(ValueError) as cm:
                stub = {'artifact': 'plan.md',
                        'sha256': hashlib.sha256(
                            (self.dir / 'plan.md')
                            .read_bytes()).hexdigest(),
                        'date': '2026-12-06'}
                ticks = typed_line_checklist(
                    self.dir, 'comparison', stub,
                    day='2026-12-06')
                E.record_stage(
                    self.state, 'comparison', 'plan.md',
                    'test', '2026-12-06',
                    attestations=attest('comparison'),
                    line_checklist=ticks,
                    comparison_evidence=stub[
                        'comparison_evidence'],
                    catalogue_topic='The Bank Holiday, 1933',
                    catalogue_path=str(self.catalogue))
        self.assertIn('topic stage only', str(cm.exception))


class RealRecordFixtures(unittest.TestCase):
    """R5-#13: the E7 and E8 records are test fixtures; under
    the grandfathering rules they verify clean (E8's text_lock
    included, after the X5 repair)."""

    FIXTURES = {'e7-central-america': 'e7-central-america.json',
                'e8-panic-1792': 'e8-panic-1792.json'}


    def test_fixtures_match_the_sealed_records(self):
        import json
        for packet, fixture in self.FIXTURES.items():
            n = int(packet.split('-')[0][1:])
            copy = (ROOT / 'scripts/fixtures/episode-state'
                    / fixture)
            record = json.loads(copy.read_text())
            self.assertEqual(
                record['state_sha256'],
                closed_summary(n)['record_state_sha256'],
                packet)


    def test_fixture_records_verify_clean(self):
        # E7/E8 pruned closed: the closed carve-out empties
        # the shared check set for their record paths.
        old = os.environ.pop(E.REGISTER_ENV, None)
        self.addCleanup(
            lambda: os.environ.__setitem__(E.REGISTER_ENV, old)
            if old is not None else None)
        for packet, fixture in self.FIXTURES.items():
            n = int(packet.split('-')[0][1:])
            summary = closed_summary(n)
            state = ROOT / summary['record']
            record = json.loads(
                (ROOT / 'scripts/fixtures/episode-state'
                 / fixture).read_text())
            with self.subTest(packet=packet):
                self.assertTrue(E._is_closed_packet(state))
                for stage in record['stages']:
                    self.assertEqual(
                        E.stage_check_errors(
                            record, stage,
                            record['stages'][stage],
                            base=state.parent,
                            record_path=state), [], stage)

class EnforcementDrift(unittest.TestCase):
    """R6-F1 (test half): the hand-coded enforcement covers
    EXACTLY the MACHINE_RULES inventory per stage, and the
    attestation / na inventories match STAGE_RULES.md's text."""

    def test_machine_inventory_matches_stage_rules_doc(self):
        import re
        text = (ROOT / 'docs/STAGE_RULES.md').read_text(
            encoding='utf-8')
        doc = {}
        stage = None
        for line in text.splitlines():
            head = re.match(r'^## .*\(state stage: (\w+)\)', line)
            if head:
                stage = head.group(1)
                doc[stage] = {'machine': [], 'attestation': [],
                              'line': [], 'advisory': []}
                continue
            rule = re.match(
                r'^- ([A-Z]\d+) — .*\[(machine|attestation|line|advisory)\]', line)
            if rule and stage:
                doc[stage][rule.group(2)].append(rule.group(1))
        for st in E.STAGES:
            with self.subTest(stage=st):
                converted = set(
                    E.CONVERTED_ATTESTATION_RULES.get(st, ()))
                line_covered = set(
                    E.LINE_COVERED_ATTESTATION_RULES.get(
                        st, ()))
                self.assertEqual(
                    set(doc[st]['machine']),
                    set(E.MACHINE_RULES.get(st, ()))
                    | converted)
                self.assertEqual(set(doc[st]['line']),
                                 line_covered)
                self.assertEqual(
                    set(doc[st]['attestation']), set())
                self.assertEqual(
                    set(doc[st]['advisory']),
                    set(E.ATTESTATION_RULES[st])
                    - converted - line_covered)


    def test_every_machine_rule_actually_fires(self):
        # Behavioural half: for each machine rule, a minimal
        # violating entry produces an error for that rule's
        # check. If a rule is inventoried but not enforced (or
        # enforced but not inventoried), this fails.
        import hashlib
        base = Path(tempfile.mkdtemp())
        (base / 'triage.md').write_text(
            ColdReviewGate.TRIAGE_TEXT, encoding='utf-8')
        triage_sha = hashlib.sha256(
            ColdReviewGate.TRIAGE_TEXT.encode()).hexdigest()

        def entry(stage, name, day, seal, **kw):
            e = {'artifact': name,
                 'sha256': hashlib.sha256(
                     (name + '-bytes').encode()).hexdigest(),
                 'date': day, 'recorded_by': 'test',
                 'sealed_on': seal,
                 'attestations': attest(stage)}
            e.update(kw)
            return e

        def errs(stage, e):
            record = {'schema': E.SCHEMA, 'episode': 'e19-fixture',
                      'stage_rules': E.RULES_MARKER, 'stages': {}}
            return E.stage_rule_errors(record, stage, e, base=base)

        fired = {}
        # T6: topic entry of episode 19 with no demand
        # evidence bound (verifier item 4).
        record19 = {'schema': E.SCHEMA,
                    'episode': 'e19-fixture',
                    'stage_rules': E.RULES_MARKER, 'stages': {}}
        fired[('topic', 'T6')] = any(
            'T6 demand evidence' in x for x in
            E.stage_rule_errors(
                record19, 'topic',
                entry('topic', 'topic.md', '2026-12-10',
                      '2026-12-10T09:00:00+00:00'),
                base=base))
        # X8: text_lock entry of episode 19 with no claim
        # verification bound (E18 B-3).
        fired[('text_lock', 'X8')] = any(
            'X8 claim verification' in x for x in
            E.stage_rule_errors(
                record19, 'text_lock',
                entry('text_lock', 'narration.txt',
                      '2026-12-10',
                      '2026-12-10T09:00:00+00:00'),
                base=base))
        # V1: advisory count (family 5); the journal
        # binding fires on a voice entry with no checks.
        fired[('voice', 'V1')] = any(
            'tts_journal' in x for x in errs(
                'voice', entry('voice', 'voice.mp3', '2026-11-21',
                               '2026-11-21')))
        # D6: governed scene_sample with no preflight binding.
        fired[('scene_sample', 'D6')] = any(
            'D6 is BLOCKED' in x for x in errs(
                'scene_sample',
                entry('scene_sample', 'sample.mp4', '2026-11-25',
                      '2026-11-25T09:00:00+00:00')))
        # D15: advisory at the seal (family 5); the
        # producer check fires on no preflight binding.
        fired[('scene_sample', 'D15')] = any(
            'D15 is BLOCKED' in x for x in
            E._d15_machine_errors(
                entry('scene_sample', 'sample.mp4', '2026-11-25',
                      '2026-11-25T09:00:00+00:00'),
                base=base))
        # D12: a governed entry first sealed in the
        # measurement era (2026-12-04) whose artifact is
        # not a readable scene-sample record.
        fired[('scene_sample', 'D12')] = any(
            'D12 is BLOCKED' in x for x in errs(
                'scene_sample',
                entry('scene_sample', 'sample.mp4', '2026-12-04',
                      '2026-12-04T09:00:00+00:00')))
        # D13: a cold_review bound at scene_sample is
        # refused (removal, era deletion family 4).
        e = entry('scene_sample', 'sample.mp4', '2026-11-22',
                  '2026-11-22', cold_review={'routes': []})
        fired[('scene_sample', 'D13')] = any(
            'D13' in x for x in errs('scene_sample', e))
        # D14: stills-bound entry with a valid cold review, none.
        # EnforcementDrift is not an EpisodeStateFixture:
        # it has no fixture media or _sha. The cold-review
        # binding names the same synthetic artifact hash
        # entry() seals for sample.mp4/full.mp4 (CR PR #8
        # review 6429625073).
        cold = {'file_sha256': hashlib.sha256(
                    b'sample.mp4-bytes').hexdigest(),
                'routes': ['gemini-web'], 'triage_ref': 'triage.md',
                'triage_sha256': triage_sha}
        e = entry('scene_sample', 'sample.mp4', '2026-11-24',
                  '2026-11-24', stills_review={'routes': []})
        fired[('scene_sample', 'D14')] = any(
            'D14' in x for x in errs('scene_sample', e))
        # D16: a scene_sample entry of an episode whose
        # topic is dated in the factual-review era, with no
        # factual_review block.
        record16 = {'schema': E.SCHEMA, 'episode': 'e19-fixture',
                    'stage_rules': E.RULES_MARKER,
                    'stages': {'topic': {
                        'artifact': 'plan.md',
                        'date': '2026-12-05',
                        'recorded_by': 'test'}}}
        e = entry('scene_sample', 'sample.mp4', '2026-12-05',
                  '2026-12-05')
        fired[('scene_sample', 'D16')] = any(
            'factual_review record' in x for x in
            E.stage_rule_errors(record16, 'scene_sample', e,
                                base=base))
        # F7 / F8 on full_render.
        e = entry('full_render', 'full.mp4', '2026-11-22',
                  '2026-11-22')
        fired[('full_render', 'F7')] = any(
            'cold_review record' in x for x in errs('full_render', e))
        cold_full = dict(cold, file_sha256=hashlib.sha256(
            b'full.mp4-bytes').hexdigest())
        e = entry('full_render', 'full.mp4', '2026-11-24',
                  '2026-11-24', cold_review=cold_full)
        # F8 advisory at the seal (family 5): producer.
        fired[('full_render', 'F8')] = any(
            'stills_review record' in x
            for x in E._stills_review_errors(
                'full_render', e, base=base))
        # F9 advisory at the seal (family 5); the join
        # spot-check blocks in render_chunks — assert
        # the seal carries no F9 error and the join
        # code still names the blocking spot-check.
        e = entry('full_render', 'full.mp4', '2026-12-07',
                  '2026-12-07')
        join_src = (ROOT / 'TOOLCHAIN/FROZEN_FORMAT_V1'
                    / 'tools/render_chunks.py').read_text(
                        encoding='utf-8')
        fired[('full_render', 'F9')] = (
            not any('(F9)' in x
                    for x in errs('full_render', e))
            and 'determinism spot-check' in join_src)
        want = {(stage, rule) for stage, rules
                in E.MACHINE_RULES.items() for rule in rules}
        self.assertEqual(set(fired), want)
        self.assertTrue(all(fired.values()), fired)


class D12Measurement(unittest.TestCase):
    """v2.12 item 6 (remainder): D12 is measured, not
    declared. The gate probes the samples file the
    scene-sample record binds by hash — 960x540, 30 fps,
    three 20-second windows at the beginning, middle and
    end — and fails on any disagreement between the
    record's declaration and the probe (the E12 shape:
    declared 1920x1080, marked done). Entries first
    sealed before 2026-12-04 keep the attestation form."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.samples = self.base / 'samples.mp4'
        self._encode(self.samples, '960x540', 60)
        self.samples_sha = hashlib.sha256(
            self.samples.read_bytes()).hexdigest()
        self.episode_s = 597.62

    @staticmethod
    def _encode(path, size, seconds):
        import subprocess
        subprocess.run(
            ['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi',
             '-i', f'color=c=black:s={size}:r=30:d={seconds}',
             '-c:v', 'libx264', '-preset', 'ultrafast',
             '-crf', '51', '-pix_fmt', 'yuv420p', str(path)],
            check=True)

    def _deliverable(self, **overrides):
        # Era deletion family 4: the completion manifest
        # binds every open entry.
        windows = [{'label': 'beginning', 'start_s': 0.0,
                    'end_s': 20.0},
                   {'label': 'middle', 'start_s': 288.81,
                    'end_s': 308.81},
                   {'label': 'end', 'start_s': 577.62,
                    'end_s': 597.62}]
        manifest = {
            'schema': 'timeledger.samples-completion-'
                      'manifest.v1',
            'episode_duration_s': self.episode_s,
            'inputs': {'cues': {
                'sha256': '0' * 64,
                'spans': [
                    {'span_start': 0.0, 'span_end': 100.0},
                    {'span_start': 100.0,
                     'span_end': 288.81},
                    {'span_start': 288.81,
                     'span_end': 308.81},
                    {'span_start': 308.81,
                     'span_end': 597.62}]}},
            'windows': windows,
            'outputs': {'samples': {
                'sha256': overrides.get(
                    'sha256', self.samples_sha)}}}
        mraw = json.dumps(manifest).encode()
        (self.base / 'samples-manifest.json').write_bytes(mraw)
        d = {'file': 'samples.mp4', 'sha256': self.samples_sha,
             'resolution': '960x540', 'fps': 30, 'frames': 1800,
             'duration_s': 60.0,
             'episode_duration_s': self.episode_s,
             'excerpts': [
                 {'start_s': w['start_s'],
                  'end_s': w['end_s']} for w in windows],
             'completion_manifest': {
                 'file': 'samples-manifest.json',
                 'sha256': hashlib.sha256(
                     mraw).hexdigest()}}
        d.update(overrides)
        return d

    def _entry(self, deliverable=None, sealed='2026-12-04',
               attestations=None):
        doc = {'deliverable': deliverable
               if deliverable is not None
               else self._deliverable()}
        raw = json.dumps(doc).encode()
        (self.base / 'scene-sample-record.json').write_bytes(raw)
        if attestations is None:
            # Measurement-era entries carry no D12
            # attestation (the helper adds the legacy
            # line; strip it, as governed D6 fixtures do).
            attestations = [a for a in attest('scene_sample')
                            if a['rule'] != 'D12']
        return {'artifact': 'scene-sample-record.json',
                'sha256': hashlib.sha256(raw).hexdigest(),
                'date': sealed, 'recorded_by': 'test',
                'sealed_on': sealed + 'T09:00:00+00:00',
                'attestations': attestations}

    def _d12_errors(self, entry):
        record = {'schema': E.SCHEMA, 'episode': 'e19-fixture',
                  'stage_rules': E.RULES_MARKER, 'stages': {}}
        errors = E.stage_rule_errors(
            record, 'scene_sample', entry, base=self.base)
        return [e for e in errors
                if e.startswith("stage 'scene_sample' D12")]

    def test_compliant_samples_measure_clean(self):
        self.assertEqual(self._d12_errors(self._entry()), [])

    def test_declared_1080p_against_540p_file_fails(self):
        entry = self._entry(self._deliverable(
            resolution='1920x1080'))
        errors = self._d12_errors(entry)
        self.assertTrue(any('declares resolution' in e
                            for e in errors), errors)

    def test_real_1080p_file_fails_the_rule(self):
        big = self.base / 'samples-1080.mp4'
        self._encode(big, '1920x1080', 2)
        sha = hashlib.sha256(big.read_bytes()).hexdigest()
        entry = self._entry(self._deliverable(
            file='samples-1080.mp4', sha256=sha,
            resolution='1920x1080', frames=60, duration_s=2.0))
        errors = self._d12_errors(entry)
        self.assertTrue(any('measure 1920x1080, not the '
                            '960x540' in e for e in errors),
                        errors)

    def test_missing_samples_file_is_blocked(self):
        entry = self._entry(self._deliverable(
            sha256='0' * 64))
        errors = self._d12_errors(entry)
        self.assertTrue(any('D12 is BLOCKED' in e
                            for e in errors), errors)

    def test_two_excerpt_windows_fail(self):
        entry = self._entry(self._deliverable(excerpts=[
            {'start_s': 0.0, 'end_s': 20.0},
            {'start_s': 577.62, 'end_s': 597.62}]))
        errors = self._d12_errors(entry)
        self.assertTrue(any('exactly three' in e
                            for e in errors), errors)

    def test_middle_window_off_centre_fails(self):
        entry = self._entry(self._deliverable(excerpts=[
            {'start_s': 0.0, 'end_s': 20.0},
            {'start_s': 100.0, 'end_s': 120.0},
            {'start_s': 577.62, 'end_s': 597.62}]))
        errors = self._d12_errors(entry)
        self.assertTrue(any('middle' in e for e in errors),
                        errors)

    def test_pre_era_entry_measured_too(self):
        entry = self._entry(sealed='2026-12-03',
                            attestations=attest('scene_sample'))
        self.assertEqual(E._d12_machine_errors(
            entry, base=self.base), [])
        self.assertEqual(self._d12_errors(entry), [])
        # Without the manifest it blocks at that date too.
        bare = self._deliverable()
        del bare['completion_manifest']
        entry = self._entry(bare, sealed='2026-12-03')
        self.assertTrue(any(
            'completion manifest' in e
            for e in self._d12_errors(entry)))


class SampleWebReviewRemoval(EpisodeStateFixture):
    """Programme item (m) (2026-12-05): the sample-stage
    web review is REMOVED for scene_sample entries dated
    on or after SAMPLE_WEB_REVIEW_REMOVED_FROM — the
    gates no longer require cold_review / stills_review
    at this stage and the recorder refuses them outright
    (the step is gone, not optional). Entries before the
    era verify exactly as before, and the full_render
    gates (F7/F8) are untouched at every date."""

    TRIAGE_TEXT = ('# Cold-review triage (fixture)\n\n'
                   '- 00:01 caption clipped — ACCEPTED: fixed '
                   'in the template.\n')

    def setUp(self):
        super().setUp()
        self.pin_clock('2026-12-06T12:00:00+00:00')
        (self.dir / 'cold-review-triage.md').write_text(
            self.TRIAGE_TEXT, encoding='utf-8')

    def record_through_voice(self):
        self.record_all()
        E.record_stage(self.state, 'text_lock', 'lock.json',
                       'test', '2026-11-19',
                       attestations=attest('text_lock'),
                       evidence=self.evidence_kit(),
                       backfill_register='W-BF')
        E.record_stage(self.state, 'voice', 'voice.mp3',
                       'test', '2026-11-19',
                       checks=self.voice_checks(),
                       attestations=attest('voice'),
                       backfill_register='W-BF')

    def review(self, name):
        return {'file_sha256': self.samples_sha(),
                'routes': ['gemini-web', 'chatgpt-web'],
                'triage_ref': 'cold-review-triage.md',
                'triage_sha256': hashlib.sha256(
                    self.TRIAGE_TEXT.encode()).hexdigest()}

    def record_sample(self, day, **kw):
        kw.setdefault('factual_review', self.factual_kit())
        kw.setdefault('preflight', 'preflight-record.json')
        atts = [a for a in attest('scene_sample')
                if a['rule'] != 'D6']
        E.record_stage(self.state, 'scene_sample',
                       self.d12_artifact(), 'test', day,
                       attestations=atts,
                       backfill_register='W-BF', **kw)

    def test_gate_new_era_scene_sample_needs_no_web_review(self):
        entry = {'date': '2026-12-06'}
        self.assertEqual(
            E._cold_review_errors('scene_sample', entry), [])
        self.assertEqual(
            E._stills_review_errors('scene_sample', entry), [])

    def test_gate_pre_era_scene_sample_also_exempt(self):
        # Era deletion family 4: no sample-path era — a
        # pre-removal-dated open entry owes no web review
        # either (closed packets hash-only).
        entry = {'date': '2026-12-05'}
        self.assertEqual(
            E._cold_review_errors('scene_sample', entry), [])
        self.assertEqual(
            E._stills_review_errors('scene_sample', entry), [])

    def test_gate_undated_scene_sample_also_exempt(self):
        self.assertEqual(
            E._cold_review_errors('scene_sample', {}), [])
        self.assertEqual(
            E._stills_review_errors('scene_sample', {}), [])

    def test_gate_full_render_untouched_in_the_new_era(self):
        entry = {'date': '2026-12-06'}
        cold = E._cold_review_errors('full_render', entry)
        stills = E._stills_review_errors('full_render', entry)
        self.assertTrue(any('F7' in e for e in cold), cold)
        self.assertTrue(any('F8' in e for e in stills), stills)

    def test_recorder_refuses_cold_review_in_the_new_era(self):
        self.record_through_voice()
        with self.assertRaisesRegex(
                ValueError, 'removed, not made optional'):
            self.record_sample(
                '2026-12-06',
                cold_review=self.review('sample.mp4'),
                stills_review=self.stills_kit())

    def test_recorder_refuses_stills_review_in_the_new_era(self):
        self.record_through_voice()
        with self.assertRaisesRegex(
                ValueError, 'removed, not made optional'):
            self.record_sample(
                '2026-12-06',
                stills_review=self.stills_kit())

    def test_recorder_refuses_reviews_at_every_date(self):
        self.pin_clock('2026-12-04T23:59:59+00:00')
        self.record_through_voice()
        with self.assertRaisesRegex(
                ValueError, 'removed, not made optional'):
            self.record_sample(
                '2026-11-22',
                cold_review=self.review('sample.mp4'),
                stills_review=self.stills_kit())
        # And the one sample path records clean.
        self.record_sample('2026-11-22')
        self.assertEqual(
            E.verify_stage(self.state, 'scene_sample'),
            'scene_sample')


class D12CompletionManifest(unittest.TestCase):
    """Programme item (e) (2026-12-05): for scene_sample
    entries dated on or after SAMPLE_MANIFEST_FROM the
    D12 seal consumes the sample build's ONE completion
    manifest — it recomputes the windows from the cue
    spans the manifest records (the shared
    sample_windows implementation), binds the manifest's
    measured output hash to the deliverable block, and
    cross-checks the manifest's cues hash against the
    bound preflight record's. Pre-era entries seal
    exactly as before."""

    SPANS = [{'span_start': 0.0, 'span_end': 100.0},
             {'span_start': 100.0, 'span_end': 288.81},
             {'span_start': 288.81, 'span_end': 308.81},
             {'span_start': 308.81, 'span_end': 597.62}]
    WINDOWS = [{'label': 'beginning', 'start_s': 0.0,
                'end_s': 20.0},
               {'label': 'middle', 'start_s': 288.81,
                'end_s': 308.81},
               {'label': 'end', 'start_s': 577.62,
                'end_s': 597.62}]

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.samples = self.base / 'samples.mp4'
        D12Measurement._encode(self.samples, '960x540', 60)
        self.samples_sha = hashlib.sha256(
            self.samples.read_bytes()).hexdigest()
        self.episode_s = 597.62
        self.cues_sha = 'c' * 64

    def _manifest(self, windows=None, out_sha=None,
                  cues_sha=None):
        manifest = {
            'schema': 'timeledger.samples-completion-'
                      'manifest.v1',
            'episode_duration_s': self.episode_s,
            'inputs': {'cues': {
                'sha256': self.cues_sha if cues_sha is None
                else cues_sha,
                'spans': self.SPANS}},
            'windows': self.WINDOWS if windows is None
            else windows,
            'outputs': {'samples': {
                'sha256': self.samples_sha if out_sha is None
                else out_sha}}}
        raw = json.dumps(manifest).encode()
        (self.base / 'samples-manifest.json').write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()

    def _deliverable(self, manifest_sha=None, **overrides):
        d = {'file': 'samples.mp4', 'sha256': self.samples_sha,
             'resolution': '960x540', 'fps': 30, 'frames': 1800,
             'duration_s': 60.0,
             'episode_duration_s': self.episode_s,
             'excerpts': [
                 {'start_s': w['start_s'], 'end_s': w['end_s']}
                 for w in self.WINDOWS]}
        if manifest_sha is not None:
            d['completion_manifest'] = {
                'file': 'samples-manifest.json',
                'sha256': manifest_sha}
        d.update(overrides)
        return d

    def _entry(self, deliverable, sealed='2026-12-06',
               **extra):
        doc = {'deliverable': deliverable}
        raw = json.dumps(doc).encode()
        (self.base / 'scene-sample-record.json').write_bytes(raw)
        attestations = [a for a in attest('scene_sample')
                        if a['rule'] != 'D12']
        entry = {'artifact': 'scene-sample-record.json',
                 'sha256': hashlib.sha256(raw).hexdigest(),
                 'date': sealed, 'recorded_by': 'test',
                 'sealed_on': sealed + 'T09:00:00+00:00',
                 'attestations': attestations}
        entry.update(extra)
        return entry

    def _d12_errors(self, entry):
        record = {'schema': E.SCHEMA, 'episode': 'e19-fixture',
                  'stage_rules': E.RULES_MARKER, 'stages': {}}
        errors = E.stage_rule_errors(
            record, 'scene_sample', entry, base=self.base)
        return [e for e in errors
                if e.startswith("stage 'scene_sample' D12")]

    def test_valid_manifest_measures_clean(self):
        entry = self._entry(
            self._deliverable(manifest_sha=self._manifest()))
        self.assertEqual(self._d12_errors(entry), [])

    def test_missing_completion_manifest_is_blocked(self):
        entry = self._entry(self._deliverable())
        errors = self._d12_errors(entry)
        self.assertTrue(any('BLOCKED' in e
                            and 'completion manifest' in e
                            for e in errors), errors)

    def test_manifest_absent_from_packet_is_blocked(self):
        entry = self._entry(
            self._deliverable(manifest_sha='0' * 64))
        errors = self._d12_errors(entry)
        self.assertTrue(any('BLOCKED' in e
                            and 'not present in the packet' in e
                            for e in errors), errors)

    def test_tampered_manifest_windows_fail(self):
        windows = [dict(w) for w in self.WINDOWS]
        windows[1] = {'label': 'middle', 'start_s': 200.0,
                      'end_s': 220.0}
        entry = self._entry(self._deliverable(
            manifest_sha=self._manifest(windows=windows)))
        errors = self._d12_errors(entry)
        self.assertTrue(any('completion manifest' in e
                            and 'BLOCKED' not in e
                            for e in errors), errors)

    def test_manifest_output_hash_mismatch_fails(self):
        entry = self._entry(self._deliverable(
            manifest_sha=self._manifest(out_sha='0' * 64)))
        errors = self._d12_errors(entry)
        self.assertTrue(any('measured samples SHA-256' in e
                            for e in errors), errors)

    def test_declared_excerpts_diverging_from_manifest_fail(self):
        excerpts = [{'start_s': 0.0, 'end_s': 20.0},
                    {'start_s': 290.81, 'end_s': 310.81},
                    {'start_s': 577.62, 'end_s': 597.62}]
        entry = self._entry(self._deliverable(
            manifest_sha=self._manifest(), excerpts=excerpts))
        errors = self._d12_errors(entry)
        self.assertTrue(any('does not match the completion '
                            'manifest' in e for e in errors),
                        errors)

    def test_manifest_cues_hash_checked_against_preflight(self):
        pf = {'cues_sha256': 'd' * 64}
        raw = json.dumps(pf).encode()
        (self.base / 'preflight-record.json').write_bytes(raw)
        entry = self._entry(
            self._deliverable(manifest_sha=self._manifest()),
            preflight={'artifact': 'preflight-record.json',
                       'sha256': hashlib.sha256(
                           raw).hexdigest()})
        errors = self._d12_errors(entry)
        self.assertTrue(any('cues SHA-256' in e
                            for e in errors), errors)

    def test_pre_manifest_era_entry_needs_manifest_too(self):
        entry = self._entry(self._deliverable(),
                            sealed='2026-12-05')
        errors = self._d12_errors(entry)
        self.assertTrue(any('completion manifest' in e
                            for e in errors), errors)

    def test_e15_long_middle_window_measures_clean(self):
        # The E15 shape (2026-12-06): one unbroken cue of
        # ~9.6 s straddles the middle window's target end,
        # so the builder's cue snap makes the middle window
        # 28.71 s and the samples file 68.71 s. The seal
        # judges the windows against compute_windows over
        # the manifest's cue spans and the total follows
        # from the windows — the set measures clean. Before
        # the fix the seal demanded exactly 20 s per excerpt
        # and 60 s in total and refused the builder's own
        # sanctioned output.
        spans = [{'span_start': a, 'span_end': b}
                 for a, b in [(0.0, 100.0), (100.0, 200.0),
                              (200.0, 285.8869),
                              (285.8869, 296.0),
                              (296.0, 304.9559),
                              (304.9559, 314.5959),
                              (314.5959, 450.0),
                              (450.0, 593.38)]]
        windows = [{'label': 'beginning', 'start_s': 0.0,
                    'end_s': 20.0},
                   {'label': 'middle', 'start_s': 285.8869,
                    'end_s': 314.5959},
                   {'label': 'end', 'start_s': 573.38,
                    'end_s': 593.38}]
        samples = self.base / 'samples-long.mp4'
        D12Measurement._encode(samples, '960x540', 68.71)
        samples_sha = hashlib.sha256(
            samples.read_bytes()).hexdigest()
        manifest = {
            'schema': 'timeledger.samples-completion-'
                      'manifest.v1',
            'episode_duration_s': 593.38,
            'inputs': {'cues': {'sha256': self.cues_sha,
                                'spans': spans}},
            'windows': windows,
            'outputs': {'samples': {'sha256': samples_sha}}}
        raw = json.dumps(manifest).encode()
        (self.base / 'samples-manifest.json').write_bytes(raw)
        manifest_sha = hashlib.sha256(raw).hexdigest()
        d = {'file': 'samples-long.mp4',
             'sha256': samples_sha,
             'resolution': '960x540', 'fps': 30,
             'frames': 2061, 'duration_s': 68.71,
             'episode_duration_s': 593.38,
             'excerpts': [
                 {'start_s': w['start_s'],
                  'end_s': w['end_s']} for w in windows],
             'completion_manifest': {
                 'file': 'samples-manifest.json',
                 'sha256': manifest_sha}}
        entry = self._entry(d)
        self.assertEqual(self._d12_errors(entry), [])


class AdjudicationPath(unittest.TestCase):
    """v2.12 item 6 (remainder): the named-FAIL adjudication
    path at the seal. A run-record entry released by ruling
    seals only when every part of the release verifies —
    the shared module's shape rules, the evidence by hash,
    the standing register row, the ticket binding — and an
    open checker-defect ticket from another episode blocks
    the seal (the fix is owed before the next episode)."""

    EP_RECORD = 'docs/ledger/task/e99-test/episode-state.json'

    def setUp(self):
        self._old_sentinel = os.environ.get(E.TEST_SENTINEL_ENV)
        os.environ[E.TEST_SENTINEL_ENV] = '1'
        self.addCleanup(self._restore_env, E.TEST_SENTINEL_ENV,
                        self._old_sentinel)
        self._old_register = os.environ.get(E.REGISTER_ENV)
        self.addCleanup(self._restore_env, E.REGISTER_ENV,
                        self._old_register)
        self._old_key = os.environ.get('TAL_SEAL_HMAC_KEY_FILE')
        self.addCleanup(self._restore_env,
                        'TAL_SEAL_HMAC_KEY_FILE', self._old_key)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.base = (self.root / 'docs' / 'ledger' / 'task'
                     / 'e99-test')
        self.base.mkdir(parents=True)
        self.record_path = self.root / self.EP_RECORD
        self.record_path.write_text('{}', encoding='utf-8')
        self.register_path = (self.root / 'docs'
                              / 'exceptions-register.json')
        os.environ[E.REGISTER_ENV] = str(self.register_path)
        key = self.root / 'throwaway-seal-key.txt'
        key.write_text('adjudication-fixture-key\n',
                       encoding='utf-8')
        os.environ['TAL_SEAL_HMAC_KEY_FILE'] = str(key)
        self.film_sha = hashlib.sha256(
            b'full.mp4-bytes').hexdigest()
        (self.base / 'full.mp4').write_bytes(b'full.mp4-bytes')
        # Hardened fixture (v2.12 hardening): the evidence
        # is a checker-produced frame capture named for
        # the shot; the regression case is a named test in
        # a repo file (at the fixture repo root, where the
        # seal resolves it); a closed ticket binds its fix
        # by hash to a repo file.
        self.ev_sha = hashlib.sha256(
            b'evidence-frame-bytes').hexdigest()
        (self.base / 'T1_01-frame.png').write_bytes(
            b'evidence-frame-bytes')
        reg_text = ('def test_highlight_oracle_regression():\n'
                    '    pass\n')
        (self.root / 'regression_tests.py').write_text(
            reg_text, encoding='utf-8')
        self.reg_sha = hashlib.sha256(
            reg_text.encode('utf-8')).hexdigest()
        tools = ROOT / 'TOOLCHAIN' / 'FROZEN_FORMAT_V1' / 'tools'
        self.checker_sha = hashlib.sha256(
            (tools / 'check_render.py').read_bytes()).hexdigest()
        self.bo_sha = hashlib.sha256(
            b'band-off-map-bytes').hexdigest()
        (self.base / 'band-off-segments.json').write_bytes(
            b'band-off-map-bytes')
        # Fixes 14/15: the seal resolves the checker and
        # the roster from the record's git commit — the
        # fixture root is a git repo whose history carries
        # byte-identical copies at the toolchain paths,
        # plus the episode record itself.
        fixture_tools = (self.root / 'TOOLCHAIN'
                         / 'FROZEN_FORMAT_V1' / 'tools')
        fixture_tools.mkdir(parents=True)
        (fixture_tools / 'check_render.py').write_bytes(
            (tools / 'check_render.py').read_bytes())
        (fixture_tools / 'council_roster.json').write_bytes(
            (tools / 'council_roster.json').read_bytes())
        def _git(*a):
            subprocess.run(['git', '-C', str(self.root), *a],
                           check=True, capture_output=True)
        _git('init', '-q')
        _git('add', '-A')
        _git('-c', 'user.email=fixture@test', '-c',
             'user.name=fixture', 'commit', '-qm', 'fixture')
        self.detail = ('highlight proof T1_01: band '
                       'measurement incomplete')
        self.detail_sha = hashlib.sha256(
            self.detail.encode('utf-8')).hexdigest()
        self.ticket_dir = (self.root / 'docs' / 'ledger'
                           / 'checker-defects')
        self.ticket_dir.mkdir(parents=True)

    @staticmethod
    def _restore_env(name, old):
        if old is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = old

    def _ticket_bytes(self, tid='E99-CD1', episode_record=None,
                      status='open'):
        doc = {'id': tid, 'episode': 'E99',
               'episode_record': episode_record or self.EP_RECORD,
               'check': 'check_render:D:T1_01:highlight',
               'checker': {'tool': 'check_render.py',
                           'sha256': 'a' * 64},
               'root_cause': 'fixture root cause',
               'regression_case': {
                   'artifact': 'regression_tests.py::'
                               'test_highlight_oracle_regression',
                   'sha256': self.reg_sha},
               'register_id': 'E99-ADJ1', 'status': status,
               'opened_on': '2026-12-04'}
        if status != 'open':
            # Fix 16: closure binds a NAMED regression
            # test in the tree, not any file.
            doc['fix'] = {
                'artifact': 'regression_tests.py::'
                            'test_highlight_oracle_regression',
                'sha256': self.reg_sha}
        return (json.dumps(doc, indent=1, sort_keys=True)
                + '\n').encode('utf-8')

    def _release(self, **overrides):
        ticket = self._ticket_bytes()
        (self.ticket_dir / 'E99-CD1.json').write_bytes(ticket)
        seats = E._adjudication().load_roster()['seats']
        release = {
            'gate': 'check_render',
            'check_id': 'D:T1_01:highlight',
            'checker': {'tool': 'check_render.py',
                        'sha256': self.checker_sha},
            'film_sha256': self.film_sha,
            'shot_id': 'T1_01',
            'evidence': [{'artifact': 'T1_01-frame.png',
                          'sha256': self.ev_sha}],
            'root_cause': 'the oracle borrowed the next '
                          "shot's first frame",
            'regression_case': {
                'artifact': 'regression_tests.py::'
                            'test_highlight_oracle_regression',
                'sha256': self.reg_sha},
            'seated_voices': list(seats),
            'sign_off': {'owner': 'ACCEPT',
                         'voices': {s: 'ACCEPT' for s in seats}},
            'recorded_on': '2026-12-04',
            'expires': '2027-03-04',
            'detail_sha256': self.detail_sha,
            'register_id': 'E99-ADJ1',
            'checker_defect_ticket': {
                'id': 'E99-CD1',
                'artifact': 'docs/ledger/checker-defects/'
                            'E99-CD1.json',
                'sha256': hashlib.sha256(ticket).hexdigest()}}
        release.update(overrides)
        return release

    def _build(self, release=None, rows='default',
               entry_extra=None, identity=True,
               with_release=True, band_off='bound',
               record_extra=None):
        if rows == 'default':
            rows = [{'id': 'E99-ADJ1',
                     'rule': 'check_render:D:T1_01:highlight',
                     'path': self.EP_RECORD,
                     'reason': 'fixture release row',
                     'owner': 'Nikita',
                     'expires': '2027-03-04'}]
        self.register_path.write_text(json.dumps(
            {'version': 1, 'exceptions': rows}),
            encoding='utf-8')
        import importlib.util
        tools = ROOT / 'TOOLCHAIN' / 'FROZEN_FORMAT_V1' / 'tools'
        spec = importlib.util.spec_from_file_location(
            'render_chunks', tools / 'render_chunks.py')
        rc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rc)
        outcomes = [{
            'gate': 'final_gates',
            'check_id': 'final_gates:final', 'section': '',
            'outcome': 'PASS', 'file_sha256': self.film_sha,
            'spec_sha256': E._in_force_spec_sha256()}]
        if identity:
            if band_off == 'swapped':
                (self.base
                 / 'band-off-segments.json').write_bytes(
                    b'swapped-map-bytes')
            outcomes.append({
                'gate': 'check_render',
                'check_id': 'check_render:checker', 'section': '',
                'outcome': 'PASS',
                'checker_sha256': self.checker_sha,
                'film_sha256': self.film_sha,
                'band_off_sha256': self.bo_sha,
                'detail': 'checker identity bound by the '
                          'driver (fixture, v2.12 hardening '
                          'fixes 9/12)'})
        if release is not None:
            entry = {'gate': 'check_render',
                     'check_id': 'D:T1_01:highlight',
                     'section': 'D',
                     'outcome': 'released_by_ruling',
                     'original_outcome': 'FAIL',
                     'detail': self.detail}
            if with_release:
                entry['release'] = release
            if entry_extra:
                entry.update(entry_extra)
            outcomes.append(entry)
        rr_path = self.base / 'run-record.json'
        if rr_path.exists():
            rr_path.unlink()
        rc.record_gate_outcomes(rr_path, outcomes)
        if record_extra:
            doc = json.loads(rr_path.read_text(
                encoding='utf-8'))
            doc.update(record_extra)
            rc._write_run_record(rr_path, doc)
        run_raw = rr_path.read_bytes()
        (self.base / 'full-render-record.json').write_text(
            json.dumps({'deliverable': {
                            'file': 'full.mp4',
                            'sha256': self.film_sha},
                        'run_record': {
                            'artifact': 'run-record.json',
                            'sha256': hashlib.sha256(
                                run_raw).hexdigest()}}),
            encoding='utf-8')
        return {'artifact': 'full-render-record.json',
                'sha256': hashlib.sha256(
                    (self.base
                     / 'full-render-record.json').read_bytes()
                ).hexdigest(),
                'date': '2026-12-04',
                'sealed_on': '2026-12-04T10:00:00+00:00',
                'recorded_by': 'test'}

    def _errors(self, **kw):
        entry = self._build(**kw)
        return E._final_gates_binding_errors(
            entry, self.base, record_path=self.record_path)

    def test_valid_release_seals_clean(self):
        self.assertEqual(self._errors(release=self._release()),
                         [])

    # Programme item (b) — gate_outcomes classes at the
    # seal: a class-carrying release stands only with the
    # record's own class table entry, hash recomputed.
    def _class_release(self, **overrides):
        adj = E._adjudication()
        release = self._release()
        release['checker_run'] = {
            'shotlist': 'cr-shotlist.json',
            'manifest': 'cr-manifest.json'}
        release['class_key'] = ('check_render:highlight:'
                                'oracle-borrowed-frame')
        release['class_covers'] = ['D:T1_01:highlight']
        release.update(overrides)
        release['class_sha256'] = adj.class_sha256(release)
        return release

    def _class_table(self, release, **row_overrides):
        row = {'class_key': release['class_key'],
               'gate': 'check_render', 'metric': 'highlight',
               'covers': ['D:T1_01:highlight'],
               'root_cause': release['root_cause'],
               'register_ids': ['E99-ADJ1'],
               'class_sha256': release['class_sha256']}
        row.update(row_overrides)
        return {'gate_outcome_classes': [row]}

    def test_class_release_seals_clean(self):
        release = self._class_release()
        errors = self._errors(
            release=release,
            record_extra=self._class_table(release))
        self.assertEqual(errors, [])

    def test_class_release_without_table_blocks(self):
        errors = self._errors(release=self._class_release())
        self.assertTrue(any('gate_outcome_classes' in e
                            for e in errors), errors)

    def test_class_hash_mismatch_blocks(self):
        release = self._class_release()
        errors = self._errors(
            release=release,
            record_extra=self._class_table(
                release, class_sha256='0' * 64))
        self.assertTrue(any('class' in e for e in errors),
                        errors)

    def test_class_cover_omitting_the_check_blocks(self):
        release = self._class_release(
            class_covers=['D:T1_02:highlight'])
        errors = self._errors(
            release=release,
            record_extra=self._class_table(release))
        self.assertTrue(any('class' in e for e in errors),
                        errors)

    def test_tampered_sign_off_blocks(self):
        release = self._release()
        release['sign_off'] = {
            'owner': 'ABSTAIN',
            'voices': {'Xingchi': 'ACCEPT', 'Duck': 'ACCEPT'}}
        errors = self._errors(release=release)
        self.assertTrue(any('sign-off' in e for e in errors),
                        errors)

    def test_removed_register_row_blocks(self):
        errors = self._errors(release=self._release(), rows=[])
        self.assertTrue(any('does not stand' in e
                            for e in errors), errors)

    def test_release_naming_another_check_blocks(self):
        release = self._release(check_id='D:T1_02:highlight')
        errors = self._errors(release=release)
        self.assertTrue(any('different check' in e
                            for e in errors), errors)

    def test_controlled_release_without_ticket_blocks(self):
        release = self._release(checker_defect_ticket=None)
        errors = self._errors(release=release)
        self.assertTrue(any('checker-defect ticket' in e
                            for e in errors), errors)

    def test_missing_evidence_file_blocks(self):
        errors = self._errors(release=self._release())
        self.assertEqual(errors, [])
        (self.base / 'T1_01-frame.png').unlink()
        errors = self._errors(release=self._release())
        self.assertTrue(any('not present in the packet by '
                            'hash' in e for e in errors), errors)

    def test_hidden_original_fail_blocks(self):
        errors = self._errors(
            release=self._release(),
            entry_extra={'original_outcome': 'PASS'})
        self.assertTrue(any('original FAIL' in e
                            for e in errors), errors)

    def test_open_ticket_from_another_episode_blocks(self):
        self.assertEqual(self._errors(release=self._release()),
                         [])
        other = self._ticket_bytes(
            tid='E98-CD1',
            episode_record='docs/ledger/task/e98-other/'
                           'episode-state.json')
        (self.ticket_dir / 'E98-CD1.json').write_bytes(other)
        errors = self._errors(release=self._release())
        self.assertTrue(any('still open' in e for e in errors),
                        errors)

    def test_fixed_ticket_from_another_episode_passes(self):
        fixed = self._ticket_bytes(
            tid='E98-CD1',
            episode_record='docs/ledger/task/e98-other/'
                           'episode-state.json',
            status='fixed')
        (self.ticket_dir / 'E98-CD1.json').write_bytes(fixed)
        self.assertEqual(self._errors(release=self._release()),
                         [])

    def test_hash_gate_is_unreleasable_in_the_module(self):
        adj = E._adjudication()
        release = self._release(gate='final_gates',
                                check_id='final_gates:final')
        problems = adj.validate_release(
            release, film_sha256=self.film_sha,
            require_bindings=True)
        self.assertTrue(any('allowlist' in p
                            for p in problems), problems)

    # ---- hardening (2026-12-03 red-team constructions) ----

    def test_fabricated_release_for_genuine_fail_blocks(self):
        """Construction 1 verbatim in spirit: shot_id of a
        different shot, the film itself as evidence and
        regression, one invented voice, 2099 expiry — every
        lie must refuse (it applied and sealed pre-fix)."""
        release = self._release(
            shot_id='T1_99',
            evidence=[{'artifact': 'full.mp4',
                       'sha256': self.film_sha}],
            regression_case={'artifact': 'full.mp4',
                             'sha256': self.film_sha},
            seated_voices=['A'],
            sign_off={'owner': 'ACCEPT',
                      'voices': {'A': 'ACCEPT'}},
            expires='2099-12-31')
        errors = self._errors(release=release)
        self.assertTrue(errors)
        self.assertTrue(any('shot' in e for e in errors),
                        errors)
        self.assertTrue(any('sign-off' in e or 'roster' in e
                            for e in errors), errors)
        self.assertTrue(any('90 days' in e or 'evidence' in e
                            for e in errors), errors)

    def test_join_proof_packet_identity_is_unreleasable(self):
        """Construction 1b: an integrity FAIL whose id has
        no denylist token was releasable pre-fix."""
        adj = E._adjudication()
        release = self._release(gate='join_proof',
                                check_id='SegA:packet-identity')
        problems = adj.validate_release(
            release, film_sha256=self.film_sha,
            require_bindings=True)
        self.assertTrue(any('allowlist' in p
                            for p in problems), problems)

    def test_wrong_checker_tool_blocks(self):
        """Construction 1c: checker = seal_key.py with its
        real hash passed pre-fix."""
        import hashlib as _h
        tools = ROOT / 'TOOLCHAIN' / 'FROZEN_FORMAT_V1' / 'tools'
        seal_sha = _h.sha256(
            (tools / 'seal_key.py').read_bytes()).hexdigest()
        release = self._release(checker={
            'tool': 'seal_key.py', 'sha256': seal_sha})
        errors = self._errors(release=release)
        self.assertTrue(any('check_render.py' in e
                            for e in errors), errors)

    def test_seal_without_check_render_blocks(self):
        """Construction 2a: no check_render entry at all
        sealed clean pre-fix."""
        errors = self._errors(release=None, identity=False)
        self.assertTrue(any('no check_render gate entry' in e
                            for e in errors), errors)

    def test_detail_edited_after_release_blocks(self):
        """Fix 10: the release binds the detail's hash; an
        edited detail (record re-signed over it) breaks."""
        errors = self._errors(
            release=self._release(),
            entry_extra={'detail': 'rewritten detail'})
        self.assertTrue(any('detail_sha256' in e
                            for e in errors), errors)

    def test_ticket_status_flip_without_fix_blocks(self):
        """Construction 4b: a bare status flip closed the
        ticket pre-fix; now a non-open ticket needs a
        hash-linked fix binding."""
        self.assertEqual(self._errors(release=self._release()),
                         [])
        doc = json.loads(self._ticket_bytes(
            tid='E98-CD1',
            episode_record='docs/ledger/task/e98-other/'
                           'episode-state.json',
            status='fixed'))
        del doc['fix']
        raw = (json.dumps(doc, indent=1, sort_keys=True)
               + '\n').encode('utf-8')
        (self.ticket_dir / 'E98-CD1.json').write_bytes(raw)
        errors = self._errors(release=self._release())
        self.assertTrue(any('closure does not stand' in e
                            for e in errors), errors)

    def test_legacy_adjudicated_entry_blocks(self):
        """Construction 5: an ADJUDICATED entry with no
        hardened release sealed clean pre-fix."""
        errors = self._errors(
            release=self._release(), with_release=False,
            entry_extra={'outcome': 'ADJUDICATED'})
        self.assertTrue(any('ADJUDICATED' in e
                            for e in errors), errors)

    def test_swapped_band_off_map_blocks(self):
        """Fix 12: the identity entry binds the band-off
        map's hash; a swapped map in the packet (different
        bytes) fails the seal."""
        self.assertEqual(self._errors(release=self._release()),
                         [])
        errors = self._errors(release=self._release(),
                              band_off='swapped')
        self.assertTrue(any('band-off' in e for e in errors),
                        errors)

    def test_ticket_fix_must_name_a_test(self):
        """Fix 16: a ticket closed by a binding to a plain
        file (no named test) does not stand."""
        doc = json.loads(self._ticket_bytes(
            tid='E98-CD1',
            episode_record='docs/ledger/task/e98-other/'
                           'episode-state.json',
            status='fixed'))
        doc['fix'] = {'artifact': 'regression_tests.py',
                      'sha256': self.reg_sha}
        raw = (json.dumps(doc, indent=1, sort_keys=True)
               + '\n').encode('utf-8')
        (self.ticket_dir / 'E98-CD1.json').write_bytes(raw)
        errors = self._errors(release=self._release())
        self.assertTrue(any('closure does not stand' in e
                            for e in errors), errors)

    def test_deleted_bound_ticket_blocks(self):
        """Fix 7: deleting the ticket a release binds
        fails the seal (the binding no longer resolves)."""
        release = self._release()
        self.assertEqual(self._errors(release=release), [])
        (self.ticket_dir / 'E99-CD1.json').unlink()
        errors = self._errors(release=release)
        self.assertTrue(any('ticket' in e for e in errors),
                        errors)


class VerifyAndSignBridge(unittest.TestCase):
    """Programme item (b) — the verify-and-sign bridge:
    a remote (unsigned) run record is signed locally
    only after the seal's own verification passes
    against the actual film. A tampered film, a
    mismatched preflight binding, or a failing gate
    outcome refuses, with the reason named."""

    def setUp(self):
        self._old_key = os.environ.get('TAL_SEAL_HMAC_KEY_FILE')
        self.addCleanup(self._restore_env,
                        'TAL_SEAL_HMAC_KEY_FILE', self._old_key)
        self._old_register = os.environ.get(E.REGISTER_ENV)
        self.addCleanup(self._restore_env, E.REGISTER_ENV,
                        self._old_register)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.packet = (self.root / 'docs' / 'ledger' / 'task'
                       / 'e99-test')
        self.packet.mkdir(parents=True)
        key = self.root / 'throwaway-seal-key.txt'
        key.write_text('bridge-fixture-key\n', encoding='utf-8')
        os.environ['TAL_SEAL_HMAC_KEY_FILE'] = str(key)
        register = (self.root / 'docs'
                    / 'exceptions-register.json')
        register.write_text(json.dumps(
            {'version': 1, 'exceptions': []}), encoding='utf-8')
        os.environ[E.REGISTER_ENV] = str(register)
        self.film_bytes = b'bridge-film-bytes'
        self.film_sha = hashlib.sha256(
            self.film_bytes).hexdigest()
        self.film_path = self.packet / 'final.mp4'
        self.film_path.write_bytes(self.film_bytes)
        tools = ROOT / 'TOOLCHAIN' / 'FROZEN_FORMAT_V1' / 'tools'
        self.checker_sha = hashlib.sha256(
            (tools / 'check_render.py').read_bytes()).hexdigest()
        self.bo_sha = hashlib.sha256(
            b'bridge-band-off-map').hexdigest()
        (self.packet / 'band-off-segments.json').write_bytes(
            b'bridge-band-off-map')
        pf = {'layers': {'stills': 'PASS'}}
        canon = (json.dumps(pf, sort_keys=True,
                            ensure_ascii=False, indent=2,
                            allow_nan=False)
                 + '\n').encode('utf-8')
        pf['record_sha256'] = hashlib.sha256(
            canon).hexdigest()
        pf_bytes = (json.dumps(pf, indent=1)
                    + '\n').encode('utf-8')
        (self.packet / 'preflight-record.json').write_bytes(
            pf_bytes)
        self.pf_sha = hashlib.sha256(pf_bytes).hexdigest()

    @staticmethod
    def _restore_env(name, old):
        if old is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = old

    def _record(self, mutate=None):
        record = {'gate_outcomes': [
            {'gate': 'check_render',
             'check_id': 'check_render:checker',
             'outcome': 'PASS',
             'checker_sha256': self.checker_sha,
             'film_sha256': self.film_sha,
             'band_off_sha256': self.bo_sha},
            {'gate': 'check_render',
             'check_id': 'D:T1_01:highlight',
             'outcome': 'PASS'},
            {'gate': 'final_gates',
             'check_id': 'final_gates:final',
             'outcome': 'PASS',
             'file_sha256': self.film_sha,
             'spec_sha256': E._in_force_spec_sha256(),
             'preflight_sha256': self.pf_sha}],
            'phases': []}
        if mutate:
            mutate(record)
        path = self.packet / 'run-record.json'
        path.write_text(json.dumps(record, indent=1) + '\n',
                        encoding='utf-8')
        return path

    def _bridge(self, record_path, film_path=None):
        import verify_and_sign_run_record as B
        return B.verify_and_sign(
            record_path, film_path or self.film_path,
            self.packet)

    def test_verified_record_is_signed_and_seals(self):
        path = self._record()
        ok, lines = self._bridge(path)
        self.assertTrue(ok, lines)
        doc = json.loads(path.read_text(encoding='utf-8'))
        verified, why = E._seal_key().verify_record(doc)
        self.assertTrue(verified, why)
        # Seal consumption: the full_render binding checks
        # accept the bridge-signed record end to end.
        (self.packet / 'full-render-record.json').write_text(
            json.dumps({'deliverable': {
                            'file': 'final.mp4',
                            'sha256': self.film_sha},
                        'run_record': {
                            'artifact': 'run-record.json',
                            'sha256': hashlib.sha256(
                                path.read_bytes()).hexdigest()}}),
            encoding='utf-8')
        entry = {'artifact': 'full-render-record.json',
                 'sha256': hashlib.sha256(
                     (self.packet
                      / 'full-render-record.json').read_bytes()
                 ).hexdigest(),
                 'date': '2026-12-05',
                 'sealed_on': '2026-12-05T10:00:00+00:00',
                 'recorded_by': 'test'}
        record_path = (self.root / 'docs' / 'ledger' / 'task'
                       / 'e99-test' / 'episode-state.json')
        record_path.write_text('{}', encoding='utf-8')
        errors = E._final_gates_binding_errors(
            entry, self.packet, record_path=record_path)
        self.assertEqual(errors, [])

    def test_tampered_film_refuses(self):
        path = self._record()
        self.film_path.write_bytes(b'tampered-film-bytes')
        ok, lines = self._bridge(path)
        self.assertFalse(ok)
        self.assertTrue(any('film hash mismatch' in line
                            for line in lines), lines)
        doc = json.loads(path.read_text(encoding='utf-8'))
        self.assertNotIn('record_hmac', doc)

    def test_mismatched_preflight_binding_refuses(self):
        def mutate(record):
            for e in record['gate_outcomes']:
                if e['check_id'] == 'final_gates:final':
                    e['preflight_sha256'] = \
                        hashlib.sha256(b'other').hexdigest()
        path = self._record(mutate)
        ok, lines = self._bridge(path)
        self.assertFalse(ok)
        self.assertTrue(any('preflight' in line
                            for line in lines), lines)

    def test_failing_gate_outcome_refuses(self):
        def mutate(record):
            record['gate_outcomes'].append(
                {'gate': 'check_render',
                 'check_id': 'A:T1_01:doc_zoom_centre',
                 'outcome': 'FAIL',
                 'detail': 'a genuine failure'})
        path = self._record(mutate)
        ok, lines = self._bridge(path)
        self.assertFalse(ok)
        self.assertTrue(any('blocking state' in line
                            for line in lines), lines)

    def test_failing_final_gates_refuses(self):
        def mutate(record):
            for e in record['gate_outcomes']:
                if e['check_id'] == 'final_gates:final':
                    e['outcome'] = 'FAIL'
        path = self._record(mutate)
        ok, lines = self._bridge(path)
        self.assertFalse(ok)
        self.assertTrue(any('final_gates outcome' in line
                            for line in lines), lines)

    def test_already_signed_record_refuses(self):
        path = self._record()
        ok, _lines = self._bridge(path)
        self.assertTrue(ok)
        ok, lines = self._bridge(path)
        self.assertFalse(ok)
        self.assertTrue(any('already signed' in line
                            for line in lines), lines)

    def test_forged_signature_refuses(self):
        def mutate(record):
            record['record_hmac'] = '0' * 64
        path = self._record(mutate)
        ok, lines = self._bridge(path)
        self.assertFalse(ok)
        self.assertTrue(any('does not verify' in line
                            for line in lines), lines)

    def test_film_outside_the_packet_refuses(self):
        path = self._record()
        outside = self.root / 'elsewhere.mp4'
        outside.write_bytes(self.film_bytes)
        (self.packet / 'final.mp4').unlink()
        ok, lines = self._bridge(path, film_path=outside)
        self.assertFalse(ok)
        self.assertTrue(any('no file present in the packet'
                            in line for line in lines), lines)


class FinalGatesReceiptBinding(unittest.TestCase):
    """Receipt binding (audit fix, 2026-12-16): when the
    run record's final_gates entry binds receipt_sha256 +
    checker_sha256, the seal requires the receipt file
    present in the packet by hash, its checker hashes
    matching the entry and the canonical checker files,
    and its exit/film/spec/verdicts agreeing with the
    PASS. A tampered or deleted receipt blocks; an old
    record binding no receipt seals as before."""

    def setUp(self):
        self._old_key = os.environ.get('TAL_SEAL_HMAC_KEY_FILE')
        self.addCleanup(self._restore_env,
                        'TAL_SEAL_HMAC_KEY_FILE', self._old_key)
        self._old_register = os.environ.get(E.REGISTER_ENV)
        self.addCleanup(self._restore_env, E.REGISTER_ENV,
                        self._old_register)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.packet = (self.root / 'docs' / 'ledger' / 'task'
                       / 'e99-test')
        self.packet.mkdir(parents=True)
        key = self.root / 'throwaway-seal-key.txt'
        key.write_text('receipt-fixture-key\n',
                       encoding='utf-8')
        os.environ['TAL_SEAL_HMAC_KEY_FILE'] = str(key)
        register = (self.root / 'docs'
                    / 'exceptions-register.json')
        register.write_text(json.dumps(
            {'version': 1, 'exceptions': []}), encoding='utf-8')
        os.environ[E.REGISTER_ENV] = str(register)
        self.film_sha = hashlib.sha256(
            b'receipt-film-bytes').hexdigest()
        (self.packet / 'final.mp4').write_bytes(
            b'receipt-film-bytes')
        tools = ROOT / 'TOOLCHAIN' / 'FROZEN_FORMAT_V1' / 'tools'
        self.tools = tools
        self.checker_sha = hashlib.sha256(
            (tools / 'check_render.py').read_bytes()).hexdigest()
        self.bo_sha = hashlib.sha256(
            b'receipt-band-off-map').hexdigest()
        (self.packet / 'band-off-segments.json').write_bytes(
            b'receipt-band-off-map')
        self.spec_sha = E._in_force_spec_sha256()

    @staticmethod
    def _restore_env(name, old):
        if old is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = old

    def _checker_hashes(self, **overrides):
        hashes = {
            name: hashlib.sha256(
                (self.tools / fname).read_bytes()).hexdigest()
            for name, fname in (
                ('final_gates', 'final_gates.py'),
                ('counter_film_check',
                 'counter_film_check.py'),
                ('unexpected_text_scan',
                 'unexpected_text_scan.py'))}
        hashes.update(overrides)
        return hashes

    def _receipt_bytes(self, checker=None, **overrides):
        receipt = {
            'receipt_version': 1, 'tool': 'final_gates',
            'verdicts': {cid: 'PASS' for cid in (
                'frame_count', 'av_parity', 'silence',
                'black', 'loudness', 'media', 'sync_offset',
                'eye_framing', 'counter_film',
                'small_speaker_check',
                'unexpected_text_scan')},
            'fails': [], 'exit_code': 0,
            'film_sha256': self.film_sha,
            'spec_sha256': self.spec_sha,
            'checker_sha256': checker
            or self._checker_hashes(),
            'argv': ['final_gates.py', 'final.mp4',
                     '--plan-frames', '100',
                     '--receipt-out',
                     'final-gates-receipt.json'],
            'plan_frames': 100}
        receipt.update(overrides)
        return (json.dumps(receipt, indent=1, sort_keys=True)
                + '\n').encode('utf-8')

    def _errors(self, fg_extra=None, receipt_raw=None):
        fg = {'gate': 'final_gates',
              'check_id': 'final_gates:final', 'section': '',
              'outcome': 'PASS',
              'file_sha256': self.film_sha,
              'spec_sha256': self.spec_sha}
        if fg_extra:
            fg.update(fg_extra)
        outcomes = [
            {'gate': 'check_render',
             'check_id': 'check_render:checker', 'section': '',
             'outcome': 'PASS',
             'checker_sha256': self.checker_sha,
             'film_sha256': self.film_sha,
             'band_off_sha256': self.bo_sha},
            fg]
        if receipt_raw is not None:
            (self.packet
             / 'final-gates-receipt.json').write_bytes(
                 receipt_raw)
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            'render_chunks', self.tools / 'render_chunks.py')
        rc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rc)
        rr_path = self.packet / 'run-record.json'
        if rr_path.exists():
            rr_path.unlink()
        rc.record_gate_outcomes(rr_path, outcomes)
        (self.packet / 'full-render-record.json').write_text(
            json.dumps({'deliverable': {
                            'file': 'final.mp4',
                            'sha256': self.film_sha},
                        'run_record': {
                            'artifact': 'run-record.json',
                            'sha256': hashlib.sha256(
                                rr_path.read_bytes()
                            ).hexdigest()}}),
            encoding='utf-8')
        entry = {'artifact': 'full-render-record.json',
                 'sha256': hashlib.sha256(
                     (self.packet
                      / 'full-render-record.json').read_bytes()
                 ).hexdigest(),
                 'date': '2026-12-16',
                 'sealed_on': '2026-12-16T10:00:00+00:00',
                 'recorded_by': 'test'}
        record_path = self.packet / 'episode-state.json'
        record_path.write_text('{}', encoding='utf-8')
        return E._final_gates_binding_errors(
            entry, self.packet, record_path=record_path)

    def _bound(self, checker=None, **receipt_overrides):
        raw = self._receipt_bytes(checker=checker,
                                  **receipt_overrides)
        extra = {
            'receipt_sha256': hashlib.sha256(raw).hexdigest(),
            'checker_sha256': checker
            or self._checker_hashes()}
        return extra, raw

    def test_old_record_without_receipt_seals(self):
        # Backward compatibility: no receipt bound, the
        # pre-receipt binding stands unchanged.
        self.assertEqual(self._errors(), [])

    def test_bound_honest_receipt_seals(self):
        extra, raw = self._bound()
        self.assertEqual(
            self._errors(fg_extra=extra, receipt_raw=raw), [])

    def test_tampered_receipt_file_blocks(self):
        # Deliberate tamper: the receipt in the packet no
        # longer hashes to the bound receipt_sha256.
        extra, raw = self._bound()
        self.assertEqual(
            self._errors(fg_extra=extra, receipt_raw=raw), [])
        tampered = raw.replace(b'"exit_code": 0',
                               b'"exit_code": 1')
        self.assertNotEqual(tampered, raw)
        errors = self._errors(fg_extra=extra,
                              receipt_raw=tampered)
        self.assertTrue(any('receipt' in e for e in errors),
                        errors)

    def test_missing_receipt_file_blocks(self):
        extra, _raw = self._bound()
        errors = self._errors(fg_extra=extra,
                              receipt_raw=None)
        self.assertTrue(any('receipt' in e for e in errors),
                        errors)

    def test_wrong_checker_hash_blocks(self):
        # Receipt and entry agree with each other but bind
        # a final_gates.py that is not the canonical one.
        checker = self._checker_hashes(
            final_gates='0' * 64)
        extra, raw = self._bound(checker=checker)
        errors = self._errors(fg_extra=extra, receipt_raw=raw)
        self.assertTrue(any('checker' in e for e in errors),
                        errors)

    def test_entry_checker_mismatch_blocks(self):
        extra, raw = self._bound()
        extra['checker_sha256'] = self._checker_hashes(
            counter_film_check='0' * 64)
        errors = self._errors(fg_extra=extra, receipt_raw=raw)
        self.assertTrue(any('checker' in e for e in errors),
                        errors)

    def test_partial_receipt_binding_blocks(self):
        extra, raw = self._bound()
        del extra['checker_sha256']
        errors = self._errors(fg_extra=extra, receipt_raw=raw)
        self.assertTrue(any('receipt' in e for e in errors),
                        errors)


class AudioSealEraTests(unittest.TestCase):
    """Verification round 2, item 10: from episode 15 the
    full_render seal requires the audio-denylist scan's
    verdict over the packet's audio, read from the bound
    preflight record's layers. Absence (NO_AUDIO or no
    audio layer) is INCOMPLETE, never a silent skip;
    FAIL refuses; E14 is grandfathered by the era key."""

    def _errors(self, episode, audio_state):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            # NOT_APPLICABLE derives from bound inputs
            # with no text subjects (CR PR #8 review
            # 6429625073) — bind a zero-subject pair.
            sl = json.dumps({'shots': []}).encode()
            mf = json.dumps({'env': {'fps': 30},
                             'shots': []}).encode()
            (base / 'shotlist.json').write_bytes(sl)
            (base / 'manifest.json').write_bytes(mf)
            pf = {'shotlist_sha256': hashlib.sha256(
                      sl).hexdigest(),
                  'manifest_sha256': hashlib.sha256(
                      mf).hexdigest(),
                  'window_gates': {'text_hold': {
                      'status': 'NOT_APPLICABLE',
                      'checked': 0}},
                  'layers': {}}
            if audio_state is not None:
                pf['layers']['audio_denylist'] = audio_state
            data = json.dumps(pf).encode()
            (base / 'preflight-record.json').write_bytes(data)
            entry = {'date': '2026-12-10',
                     'preflight': {
                         'artifact': 'preflight-record.json',
                         'sha256': hashlib.sha256(
                             data).hexdigest()}}
            record = {'episode': episode, 'stages': {}}
            return E._full_render_preflight_errors(
                record, entry, base)

    def test_e15_audio_pass_seals(self):
        self.assertEqual(
            self._errors('e15-bank-holiday', 'PASS'), [])

    def test_e15_audio_no_audio_is_incomplete(self):
        errs = self._errors('e15-bank-holiday', 'NO_AUDIO')
        self.assertEqual(len(errs), 1)
        self.assertTrue(
            E._check_runner().is_incomplete_marker(errs[0]),
            errs)

    def test_e15_audio_layer_missing_is_incomplete(self):
        errs = self._errors('e15-bank-holiday', None)
        self.assertEqual(len(errs), 1)
        self.assertTrue(
            E._check_runner().is_incomplete_marker(errs[0]),
            errs)

    def test_e15_audio_fail_refuses(self):
        errs = self._errors('e15-bank-holiday', 'FAIL')
        self.assertEqual(len(errs), 1)
        self.assertIn('audio-denylist', errs[0])
        self.assertFalse(
            E._check_runner().is_incomplete_marker(errs[0]),
            errs)

    def test_e14_no_audio_is_incomplete_too(self):
        # Era deletion family 4: no audio-seal era.
        errs = self._errors('e14-panic-1893', 'NO_AUDIO')
        self.assertEqual(len(errs), 1)
        self.assertTrue(
            E._check_runner().is_incomplete_marker(errs[0]),
            errs)


class DeterminismGateF9(unittest.TestCase):
    """Era deletion family 5: F9 is advisory at the
    seal for every open entry — a render record with
    a FAIL/missing determinism spot-check outcome
    carries no F9 seal error. The spot-check itself
    blocks at the join in render_chunks (family 4)."""

    def _seal_errors(self, outcomes):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / 'render-record.json').write_text(
                json.dumps({'gate_outcomes': outcomes}))
            entry = {'artifact': 'render-record.json',
                     'sha256': hashlib.sha256(
                         (base / 'render-record.json')
                         .read_bytes()).hexdigest(),
                     'date': '2026-12-07',
                     'sealed_on': '2026-12-07',
                     'attestations': []}
            record = {'schema': E.SCHEMA,
                      'episode': 'e19-fixture',
                      'stage_rules': E.RULES_MARKER,
                      'stages': {}}
            return E.stage_rule_errors(
                record, 'full_render', entry, base=base)

    @staticmethod
    def _det(outcome, compared=None):
        e = {'gate': 'determinism_check',
             'check_id': 'spot-check', 'section': '',
             'outcome': outcome, 'detail': ''}
        if compared is not None:
            e['probes_compared'] = compared
        return e

    def test_fail_outcome_advisory_at_seal(self):
        errs = self._seal_errors([self._det('FAIL', 76)])
        self.assertFalse(any('F9' in x for x in errs), errs)

    def test_missing_outcome_advisory_at_seal(self):
        errs = self._seal_errors([])
        self.assertFalse(any('F9' in x for x in errs), errs)

    def test_no_f9_seal_function_remains(self):
        self.assertFalse(
            hasattr(E, '_f9_determinism_errors'))

class EraRekeyDualKey(unittest.TestCase):
    """Programme item (k): era activations are keyed on the
    EPISODE NUMBER wherever the record carries an episode
    identity; the calendar date survives only as the
    fallback for identity-less records, with each
    mechanism's existing fail-closed polarity. These tests
    hold the dates BEFORE every threshold, so only the
    episode key can fire — a rule activated by episode
    number fires at its episode and not before, and an
    episode key also overrides a post-threshold date in
    the other direction (the episode decides, both ways).
    """

    PRE_ERA = '2026-11-20'  # before every converted date

    def _entry(self, **overrides):
        entry = {'date': self.PRE_ERA,
                 'sealed_on': self.PRE_ERA + 'T09:00:00+00:00'}
        entry.update(overrides)
        return entry

    def test_f9_advisory_at_every_episode_and_date(self):
        # Era deletion family 5: no F9 seal error at
        # any episode number or date.
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / 'render-record.json').write_text(
                json.dumps({'gate_outcomes': [
                    {'gate': 'determinism_check',
                     'check_id': 'spot-check', 'section': '',
                     'outcome': 'FAIL', 'detail': '',
                     'probes_compared': 76}]}))
            entry = {'artifact': 'render-record.json',
                     'sha256': hashlib.sha256(
                         (base / 'render-record.json')
                         .read_bytes()).hexdigest(),
                     'date': '2026-12-05',
                     'sealed_on': '2026-12-05',
                     'attestations': []}
            for episode in ('e15-fixture', 'e14-fixture',
                            'fixture'):
                record = {'schema': E.SCHEMA,
                          'episode': episode,
                          'stage_rules': E.RULES_MARKER,
                          'stages': {}}
                errors = E.stage_rule_errors(
                    record, 'full_render', entry, base=base)
                self.assertFalse(
                    any('F9' in x for x in errors),
                    (episode, errors))

    def test_stage_level_d12_measured_at_every_episode(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            raw = json.dumps({'deliverable': {}}).encode()
            (base / 'scene-sample-record.json').write_bytes(raw)
            entry = self._entry(
                artifact='scene-sample-record.json',
                sha256=hashlib.sha256(raw).hexdigest(),
                recorded_by='test',
                attestations=attest('scene_sample'))

            def d12_lines(episode):
                record = {'schema': E.SCHEMA,
                          'episode': episode,
                          'stage_rules': E.RULES_MARKER,
                          'stages': {}}
                errors = E.stage_rule_errors(
                    record, 'scene_sample', entry, base=base)
                return [e for e in errors if e.startswith(
                    "stage 'scene_sample' D12")]

            # Era deletion family 3: D12 is measured for
            # every open entry at every episode number and
            # date (BLOCKED here — no measurable samples);
            # closed E13/E15 packets stay hash-only.
            self.assertTrue(d12_lines('e15-bank-holiday'))
            self.assertTrue(d12_lines('e13-eo-6102'))


class AudioSealAbsentIdentityRound6(unittest.TestCase):
    """Round 6 (re-attack A classes 3+4): the audio
    seal keys on the era helper. Before this round the
    requirement read `ep_num is not None and
    ep_num >= 15`, so a record named 'ep15-bank-holiday'
    or 'e15_bank_holiday' (no e(\\d+) match) skipped it
    entirely. Now the episode number decides when the
    record carries one; an identity-less record falls
    back to its entry date — a current-era production
    is dated in the era whatever its directory is
    named — and a pre-era identity-less record keeps
    its grandfathering."""

    def _errors(self, episode, audio_state,
                date='2026-12-10'):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            # NOT_APPLICABLE derives from bound inputs
            # with no text subjects (CR PR #8 review
            # 6429625073) — bind a zero-subject pair.
            sl = json.dumps({'shots': []}).encode()
            mf = json.dumps({'env': {'fps': 30},
                             'shots': []}).encode()
            (base / 'shotlist.json').write_bytes(sl)
            (base / 'manifest.json').write_bytes(mf)
            pf = {'shotlist_sha256': hashlib.sha256(
                      sl).hexdigest(),
                  'manifest_sha256': hashlib.sha256(
                      mf).hexdigest(),
                  'window_gates': {'text_hold': {
                      'status': 'NOT_APPLICABLE',
                      'checked': 0}},
                  'layers': {}}
            if audio_state is not None:
                pf['layers']['audio_denylist'] = audio_state
            data = json.dumps(pf).encode()
            (base / 'preflight-record.json').write_bytes(data)
            entry = {'date': date,
                     'preflight': {
                         'artifact': 'preflight-record.json',
                         'sha256': hashlib.sha256(
                             data).hexdigest()}}
            record = {'episode': episode, 'stages': {}}
            return E._full_render_preflight_errors(
                record, entry, base)

    def test_unparseable_slugs_take_the_strict_rule(self):
        for slug in ('ep15-bank-holiday', 'e15_bank_holiday',
                     'e15bank', '', None):
            errs = self._errors(slug, None)
            self.assertEqual(len(errs), 1, slug)
            self.assertTrue(
                E._check_runner().is_incomplete_marker(
                    errs[0]),
                (slug, errs))

    def test_unparseable_slug_with_audio_pass_seals(self):
        self.assertEqual(
            self._errors('ep15-bank-holiday', 'PASS'), [])

    def test_e14_slug_not_grandfathered(self):
        errs = self._errors('e14-panic-1893', None)
        self.assertEqual(len(errs), 1, errs)

    def test_pre_era_identity_less_record_judged_too(self):
        errs = self._errors(None, None, date='2026-11-22')
        self.assertEqual(len(errs), 1, errs)


class D6OverrideBindingRound6(unittest.TestCase):
    """Round 6 (re-attack A classes 6+7): D6 override
    rows bind to episode + expiry, and the root-fix
    tools' staleness is not excusable. Before this
    round one unsigned row excusing 'stale_tool'
    removed the root-fix gates' staleness refusals
    (silently un-applying later gate fixes), and rows
    excused regardless of expiry, episode or date.
    """

    EP = 'e15-bank-holiday'

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        tools_dir, src_dir = (E._frozen_tools_dir(),
                              E._frozen_src_dir())
        self.real_tools = {}
        names = list(E.D6_GATE_MANIFEST['receipt_tools']) \
            + [n for _, n in E.ROOTFIX_LAYER_TOOLS] \
            + ['face_overlap.py']
        for name in names:
            p = E._resolve_receipt_tool(tools_dir, src_dir,
                                        name)
            if p is not None:
                self.real_tools[name] = hashlib.sha256(
                    p.read_bytes()).hexdigest()
        self.real_config = hashlib.sha256(
            (src_dir / 'limits.json').read_bytes()
        ).hexdigest()
        canon = (Path(E.__file__).resolve().parents[4]
                 / 'docs' / 'series-catalogue.json')
        self.canon_hash = hashlib.sha256(
            canon.read_bytes()).hexdigest()

    def _run(self, rows, stale=(), config='ok',
             already_sealed=False):
        tools = dict(self.real_tools)
        for name in stale:
            tools[name] = '0' * 64
        pf = {'shotlist_sha256': 'a' * 64,
              'manifest_sha256': 'b' * 64,
              'layers': {'zoom_framing': 'PASS',
                         'endcard': 'PASS',
                         'validator': 'PASS'},
              'receipt': {'exit_status': 'complete',
                          'git': {'dirty': False},
                          'tools': tools,
                          'config_sha256':
                              self.real_config
                              if config == 'ok' else '0' * 64},
              'zoom_framing': {'status': 'PASS',
                               'shots': [{'state': 'PASS'}]},
              'endcard': {'status': 'PASS',
                          'cards': [{'state': 'PASS',
                                     'violations': []}],
                          'catalogue_sha256': self.canon_hash}}
        body = dict(pf)
        pf['record_sha256'] = hashlib.sha256(
            (json.dumps(body, sort_keys=True,
                        ensure_ascii=False, indent=2,
                        allow_nan=False) + '\n'
             ).encode()).hexdigest()
        pre = 'f' * 64
        entry = {'date': '2026-12-06',
                 'preflight': {'artifact': 'preflight.json',
                               'sha256': pre}}
        if rows is not None:
            ov = (json.dumps({'overrides': rows}, indent=1)
                  + '\n').encode()
            (self.base / 'overrides.json').write_bytes(ov)
            entry['overrides_sha256'] = hashlib.sha256(
                ov).hexdigest()
        blocked, _fails, notes = E._d6_trust_errors(
            entry, self.base, pf, episode=self.EP,
            already_sealed=already_sealed)
        return blocked, notes

    def _row(self, excuses, **kw):
        row = {'gate': 'D6', 'preflight_sha256': 'f' * 64,
               'by': 'round-6-test', 'date': '2026-12-05',
               'episode': self.EP, 'expires': '2027-01-01',
               'reason': 'round 6 fixture',
               'excuses': excuses}
        row.update(kw)
        return row

    STALE3 = ('zoom_framing_check.py', 'endcard_check.py',
              'still_preflight.py')

    def test_no_row_all_staleness_stands(self):
        blocked, _ = self._run(None, stale=self.STALE3)
        self.assertTrue(any('zoom_framing_check.py' in m
                            for m in blocked), blocked)
        self.assertTrue(any('still_preflight.py' in m
                            for m in blocked), blocked)

    def test_sealed_entry_staleness_does_not_invalidate(self):
        # Verification round-2 Batch 1: receipt
        # staleness (gate code edited after the seal)
        # does not invalidate an already-sealed
        # scene_sample; root-fix staleness still stands,
        # and an unsealed entry still blocks.
        blocked, notes = self._run(
            None, stale=('still_preflight.py',),
            config='bad', already_sealed=True)
        self.assertFalse(
            any('receipt is stale' in m
                or 'gate config' in m for m in blocked),
            blocked)
        self.assertTrue(
            any('already-sealed' in n for n in notes),
            notes)
        blocked, _ = self._run(
            None, stale=self.STALE3, already_sealed=True)
        self.assertTrue(
            any('zoom_framing_check.py' in m
                for m in blocked), blocked)
        blocked, _ = self._run(
            None, stale=('still_preflight.py',))
        self.assertTrue(
            any('still_preflight.py' in m
                for m in blocked), blocked)

    def test_entry_already_sealed_boundary(self):
        entry = {'artifact': 'a.md', 'sha256': '0' * 64}
        record = {'schema': E.SCHEMA, 'episode': 'e18-x',
                  'stages': {'scene_sample': entry}}
        record['state_sha256'] = E._seal(record)
        self.assertTrue(E._entry_already_sealed(
            record, 'scene_sample', entry))
        # A changed entry (re-record) is not sealed.
        self.assertFalse(E._entry_already_sealed(
            record, 'scene_sample',
            dict(entry, sha256='1' * 64)))
        # A tampered record seal is not sealed.
        record['episode'] = 'e19-x'
        self.assertFalse(E._entry_already_sealed(
            record, 'scene_sample', entry))

    def test_binding_row_cannot_excuse_rootfix_stale(self):
        row = self._row(['stale_tool', 'rootfix_stale_tool'])
        blocked, _ = self._run([row], stale=self.STALE3)
        self.assertTrue(
            any('zoom_framing_check.py' in m
                for m in blocked),
            'root-fix staleness excused: ' + str(blocked))
        self.assertTrue(
            any('endcard_check.py' in m for m in blocked),
            blocked)
        # The receipt tools' staleness IS the override's
        # legitimate domain: a binding row still excuses
        # it.
        self.assertFalse(
            any('still_preflight.py' in m
                and 'receipt is stale' in m
                for m in blocked),
            'receipt staleness no longer excusable: '
            + str(blocked))

    def test_expired_row_is_inert(self):
        row = self._row(['stale_config'],
                        expires='2026-11-01')
        blocked, notes = self._run([row], config='bad')
        self.assertTrue(any('gate config' in m
                            for m in blocked), blocked)
        self.assertTrue(any('inert' in n for n in notes),
                        notes)

    def test_wrong_episode_row_is_inert(self):
        row = self._row(['stale_config'],
                        episode='e09-other')
        blocked, notes = self._run([row], config='bad')
        self.assertTrue(any('gate config' in m
                            for m in blocked), blocked)
        self.assertTrue(any('inert' in n for n in notes),
                        notes)

    def test_no_expiry_row_is_inert(self):
        row = self._row(['stale_config'])
        del row['expires']
        blocked, notes = self._run([row], config='bad')
        self.assertTrue(any('gate config' in m
                            for m in blocked), blocked)
        self.assertTrue(any('inert' in n for n in notes),
                        notes)

    def test_binding_row_excuses_stale_config(self):
        row = self._row(['stale_config'])
        blocked, _ = self._run([row], config='bad')
        self.assertFalse(any('gate config' in m
                             for m in blocked), blocked)


class RootfixSectionAgreementRound6(unittest.TestCase):
    """Round 6 (re-attack A class 5): the round-4 V1
    layer/section agreement engaged only on the
    writer's exact shapes. Six executed variants of a
    layer PASS stamped over a failing endcard section
    passed the seal; all six now FAIL, and the
    consistent record stays clean."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.tools = Path(self.tmp.name)
        self.hashes = {}
        for _, name in E.ROOTFIX_LAYER_TOOLS:
            data = (name + ' gate bytes').encode()
            (self.tools / name).write_bytes(data)
            self.hashes[name] = hashlib.sha256(
                data).hexdigest()
        cat = b'{"published": [], "queue": []}'
        self.catalogue = Path(self.tmp.name) / 'catalogue.json'
        self.catalogue.write_bytes(cat)
        self.cat_hash = hashlib.sha256(cat).hexdigest()

    def _era(self, endcard_section):
        pf = {'layers': {'zoom_framing': 'PASS',
                         'endcard': 'PASS'},
              'zoom_framing': {'status': 'PASS',
                               'shots': [{'state': 'PASS'}]},
              'endcard': endcard_section}
        return E._d6_rootfix_mandatory_errors(
            {'date': '2026-12-06'}, pf, dict(self.hashes),
            self.tools, catalogue_path=self.catalogue)

    def _section(self, **kw):
        sec = {'catalogue_sha256': self.cat_hash,
               'status': 'PASS',
               'cards': [{'state': 'PASS',
                          'violations': []}]}
        sec.update(kw)
        return sec

    def test_status_deleted(self):
        sec = self._section(
            cards=[{'state': 'FAIL', 'violations': []}])
        del sec['status']
        _b, fails = self._era(sec)
        self.assertTrue(fails)

    def test_status_not_a_string(self):
        _b, fails = self._era(self._section(status=['FAIL']))
        self.assertTrue(fails)

    def test_card_state_pass_violations_kept(self):
        sec = self._section(cards=[{
            'state': 'PASS',
            'violations': ['ALREADY_PUBLISHED']}])
        _b, fails = self._era(sec)
        self.assertTrue(fails)

    def test_cards_key_renamed(self):
        sec = self._section()
        sec['cardz'] = sec.pop('cards')
        _b, fails = self._era(sec)
        self.assertTrue(fails)

    def test_empty_cards_with_untitled(self):
        sec = self._section(cards=[], untitled_endcards=1)
        _b, fails = self._era(sec)
        self.assertTrue(fails)

    def test_card_state_failed_word(self):
        sec = self._section(
            cards=[{'state': 'FAILED', 'violations': []}])
        _b, fails = self._era(sec)
        self.assertTrue(fails)

    def test_consistent_record_stays_clean(self):
        blocked, fails = self._era(self._section())
        self.assertEqual((blocked, fails), ([], []))

    def test_hash_only_section_stays_clean(self):
        # Round 8 SUPERSESSION (re-attack 3, NV-8): this
        # test asserted the attack shape as legitimate —
        # a stamped layer PASS over an endcard section
        # reduced to its catalogue hash sealed clean.
        # Absence is never a pass: the shape now FAILs.
        _b, fails = self._era(
            {'catalogue_sha256': self.cat_hash})
        self.assertTrue(fails)

    def test_section_deleted_entirely_fails(self):
        # Round 8 (NV-8, second shape): no endcard
        # section at all under a stamped layer verdict.
        pf = {'layers': {'zoom_framing': 'PASS',
                         'endcard': 'PASS'},
              'zoom_framing': {'status': 'PASS',
                               'shots': [{'state': 'PASS'}]}}
        _b, fails = E._d6_rootfix_mandatory_errors(
            {'date': '2026-12-06'}, pf, dict(self.hashes),
            self.tools, catalogue_path=self.catalogue)
        self.assertTrue(fails)


class RecordStageCatalogueBindingRound6(unittest.TestCase):
    """Round 6 (re-attack A item 5 remainders): in the
    marking era a topic stage binds the CANONICAL
    catalogue and a topic belonging to this record —
    a scratch catalogue file and a wrong queued topic
    both recorded cleanly before this round."""

    CAT = {"published": [],
           "queue": [{"topic": "The Bank Holiday, 1933",
                      "card_title": "THE BANK HOLIDAY"},
                     {"topic": "Black Friday, 1869",
                      "card_title": "THE BLACK FRIDAY"}],
           "in_production": None}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name) / 'e15-bank-holiday'
        self.dir.mkdir()
        (self.dir / 'plan.md').write_text('topic plan')
        self.state = self.dir / 'episode-state.json'
        self.catalogue = (Path(self.tmp.name)
                          / 'series-catalogue.json')
        self.catalogue.write_text(json.dumps(self.CAT))
        self._orig_canon = E._canonical_catalogue_path
        E._canonical_catalogue_path = lambda: self.catalogue
        self.addCleanup(self._restore_canon)

    def _restore_canon(self):
        E._canonical_catalogue_path = self._orig_canon

    def _record(self, topic, path=None):
        with pinned_clock('2026-12-06T10:00:00+00:00'):
            return E.record_stage(
                self.state, 'topic', 'plan.md', 'test',
                '2026-12-06', attestations=attest('topic'),
                **topic_current_kwargs(self.dir),
                catalogue_topic=topic,
                catalogue_path=str(path or self.catalogue))

    def test_canonical_marking_records(self):
        self._record('The Bank Holiday, 1933')
        doc = json.loads(self.catalogue.read_text())
        self.assertEqual(doc['in_production']['topic'],
                         'The Bank Holiday, 1933')

    def test_scratch_catalogue_refused(self):
        scratch = Path(self.tmp.name) / 'scratch.json'
        scratch.write_text(json.dumps(self.CAT))
        with self.assertRaises(ValueError) as cm:
            self._record('The Bank Holiday, 1933',
                         path=scratch)
        self.assertTrue('canonical' in str(cm.exception) or 'episode number unknown' in str(cm.exception))
        doc = json.loads(scratch.read_text())
        self.assertIsNone(doc['in_production'])

    def test_wrong_topic_for_the_record_refused(self):
        with self.assertRaises(ValueError) as cm:
            self._record('Black Friday, 1869')
        self.assertIn('distinguishing',
                      str(cm.exception))
        doc = json.loads(self.catalogue.read_text())
        self.assertIsNone(doc['in_production'])


class RecordStageMarkingEraRound7(unittest.TestCase):
    """Round 7 (re-attack NV-1/NV-2): the round-6
    marking checks keyed their era on
    `_parse_date(date)` — the bare name `date`, the
    module's imported datetime.date CLASS — so the
    era was detected only when the record's slug
    yielded an episode number. A record whose slug
    is mangled (e15_bank_holiday, ep15-bank-holiday)
    or absent ('') marked `in_production` into a
    SCRATCH catalogue and sealed, the canonical-path
    and slug/topic checks skipped. The era now
    judges the entry's own declared date (a date /
    datetime instance handed by the caller is that
    day, normalised to its ISO string), and an era
    that cannot be determined at all takes the
    strictest treatment — the round-6 publication /
    seal polarity."""

    CAT = RecordStageCatalogueBindingRound6.CAT

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.canon = self.base / 'series-catalogue.json'
        self.canon.write_text(json.dumps(self.CAT))
        self.scratch = self.base / 'scratch.json'
        self.scratch.write_text(json.dumps(self.CAT))
        self._orig_canon = E._canonical_catalogue_path
        E._canonical_catalogue_path = lambda: self.canon
        self.addCleanup(self._restore_canon)

    def _restore_canon(self):
        E._canonical_catalogue_path = self._orig_canon

    def _packet(self, slug):
        pdir = self.base / slug
        pdir.mkdir()
        (pdir / 'plan.md').write_text('topic plan')
        return pdir / 'episode-state.json'

    def _crafted_empty_slug_state(self):
        pdir = self.base / 'pkt'
        pdir.mkdir()
        (pdir / 'plan.md').write_text('topic plan')
        rec = {'schema': E.SCHEMA, 'episode': '',
               'stages': {}, 'stage_rules': E.RULES_MARKER}
        rec['state_sha256'] = E._seal(rec)
        state = pdir / 'episode-state.json'
        state.write_bytes(E._encode(rec))
        return state

    def _record(self, state, on, topic='The Bank Holiday, 1933',
                path=None, clock='2026-12-06T10:00:00+00:00'):
        kw = {}
        if topic is not None:
            kw = {'catalogue_topic': topic,
                  'catalogue_path': str(path or self.scratch)}
        kw = {**topic_current_kwargs(
            Path(state).parent, on), **kw}
        with pinned_clock(clock):
            return E.record_stage(
                state, 'topic', 'plan.md', 'test', on,
                attestations=attest('topic'), **kw)

    def _scratch_marked(self):
        return json.loads(
            self.scratch.read_text())['in_production']

    def test_mangled_slug_string_date_scratch_refused(self):
        state = self._packet('e15-bank-holiday')
        with self.assertRaises(ValueError) as cm:
            self._record(state, '2026-12-06')
        self.assertTrue('canonical' in str(cm.exception) or 'episode number unknown' in str(cm.exception))
        self.assertIsNone(self._scratch_marked())

    def test_mangled_slug_date_object_scratch_refused(self):
        from datetime import date as _date
        state = self._packet('e15-bank-holiday')
        with self.assertRaises(ValueError) as cm:
            self._record(state, _date(2026, 12, 6))
        self.assertTrue('canonical' in str(cm.exception) or 'episode number unknown' in str(cm.exception))
        self.assertIsNone(self._scratch_marked())

    def test_ep_prefixed_slug_scratch_refused(self):
        from datetime import date as _date
        state = self._packet('ep15-bank-holiday')
        with self.assertRaises(ValueError) as cm:
            self._record(state, _date(2026, 12, 6))
        self.assertTrue('canonical' in str(cm.exception) or 'episode number unknown' in str(cm.exception))
        self.assertIsNone(self._scratch_marked())

    def test_empty_slug_scratch_refused(self):
        from datetime import date as _date
        state = self._crafted_empty_slug_state()
        with self.assertRaises(ValueError) as cm:
            self._record(state, _date(2026, 12, 6))
        self.assertTrue('canonical' in str(cm.exception) or 'episode number unknown' in str(cm.exception))
        self.assertIsNone(self._scratch_marked())

    def test_mangled_slug_without_pair_demands_pair(self):
        from datetime import date as _date
        state = self._packet('e15-bank-holiday')
        with self.assertRaises(ValueError) as cm:
            self._record(state, _date(2026, 12, 6),
                         topic=None)
        self.assertIn('must mark the episode in '
                      'production', str(cm.exception))

    def test_date_object_records_against_canonical(self):
        # The date-object caller is judged on the day
        # it handed over, not refused for its shape:
        # the marking lands in the canonical catalogue
        # and the stored entry date is the ISO string.
        from datetime import date as _date
        state = self._packet('e15-bank-holiday')
        rec = self._record(state, _date(2026, 12, 6),
                           path=self.canon)
        doc = json.loads(self.canon.read_text())
        self.assertEqual(doc['in_production']['topic'],
                         'The Bank Holiday, 1933')
        self.assertEqual(rec['stages']['topic']['date'],
                         '2026-12-06')

    def test_parseable_slug_date_object_scratch_refused(self):
        from datetime import date as _date
        state = self._packet('e15-bank-holiday')
        with self.assertRaises(ValueError) as cm:
            self._record(state, _date(2026, 12, 6))
        self.assertTrue('canonical' in str(cm.exception) or 'episode number unknown' in str(cm.exception))
        self.assertIsNone(self._scratch_marked())

    def test_identity_less_pre_era_date_scratch_refused(self):
        # Era deletion family 4: no marking era/fallback.
        state = self._packet('bank-holiday')
        with self.assertRaises(ValueError) as cm:
            self._record(state, '2026-12-05',
                         clock='2026-12-05T10:00:00+00:00')
        self.assertTrue('canonical' in str(cm.exception) or 'episode number unknown' in str(cm.exception))
        self.assertIsNone(self._scratch_marked())

    def test_episode_key_no_longer_governs(self):
        state = self._packet('e14-panic-1893')
        with self.assertRaises(ValueError) as cm:
            self._record(state, '2026-12-06')
        self.assertTrue('canonical' in str(cm.exception) or 'episode number unknown' in str(cm.exception))
        self.assertIsNone(self._scratch_marked())


class RecordStageBindingRound8(unittest.TestCase):
    """Round 8 (re-attack 3, H3/H5/H6/H7): the marking
    binding's strength and reach. H3: a wrong topic was
    accepted on ONE shared generic word ('bank'). H7:
    an eNN-less slug skipped the tripwire entirely.
    H5/H6: an underscore slug yielded no episode number
    (the old pattern needed a word boundary after the
    digits; '_' is a word character), so the episode
    key never engaged and a pre-era declared date
    switched the mandates off inside the backfill
    window."""

    CAT = {"published": [
               {"topic": "The Panic of 1907"},
               {"topic": "Jackson's Bank War"},
               {"topic": "The Panic of 1893"},
               {"topic": "The Crime of 1873"}],
           "queue": [
               {"topic": "The Bank Holiday, 1933",
                "card_title": "THE BANK HOLIDAY"},
               {"topic": "Black Friday, 1869",
                "card_title": "THE BLACK FRIDAY"},
               {"topic": "First Bank of the United "
                         "States, 1791",
                "card_title": "THE FIRST BANK"}],
           "in_production": None}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.canon = self.base / 'series-catalogue.json'
        self.canon.write_text(json.dumps(self.CAT))
        self._orig_canon = E._canonical_catalogue_path
        E._canonical_catalogue_path = lambda: self.canon
        self.addCleanup(self._restore_canon)

    def _restore_canon(self):
        E._canonical_catalogue_path = self._orig_canon

    def _record(self, slug, topic, on='2026-12-06',
                path=None, pair=True):
        pdir = self.base / slug
        pdir.mkdir(exist_ok=True)
        (pdir / 'plan.md').write_text('topic plan')
        kw = {}
        if pair:
            kw = {'catalogue_topic': topic,
                  'catalogue_path': str(path or self.canon)}
        kw = {**topic_current_kwargs(pdir, on), **kw}
        with pinned_clock('2026-12-06T10:00:00+00:00'):
            return E.record_stage(
                pdir / 'episode-state.json', 'topic',
                'plan.md', 'test', on,
                attestations=attest('topic'), **kw)

    def test_slug_parser_strict_hyphen(self):
        self.assertEqual(
            E._episode_number_of_slug('e15_bank_holiday'),
            15)
        self.assertEqual(
            E._episode_number_of_slug('e15-bank-holiday'),
            15)
        self.assertIsNone(
            E._episode_number_of_slug('e15bank-holiday'))
        self.assertIsNone(
            E._episode_number_of_slug('bank-holiday-1933'))

    def test_own_topic_records(self):
        self._record('e15-bank-holiday',
                     'The Bank Holiday, 1933')
        doc = json.loads(self.canon.read_text())
        self.assertEqual(doc['in_production']['topic'],
                         'The Bank Holiday, 1933')

    def test_h3_generic_shared_word_refused(self):
        with self.assertRaises(ValueError) as cm:
            self._record(
                'e15-bank-holiday',
                'First Bank of the United States, 1791')
        self.assertIn('distinguishing', str(cm.exception))
        doc = json.loads(self.canon.read_text())
        self.assertIsNone(doc['in_production'])

    def test_year_mismatch_refused(self):
        with self.assertRaises(ValueError) as cm:
            self._record('bank-holiday-1933',
                         'Black Friday, 1869')
        self.assertTrue('year' in str(cm.exception) or 'episode number unknown' in str(cm.exception))

    def test_h7_ennless_slug_wrong_topic_refused(self):
        with self.assertRaises(ValueError):
            self._record('bank-holiday-1933',
                         'Black Friday, 1869')
        doc = json.loads(self.canon.read_text())
        self.assertIsNone(doc['in_production'])

    def test_h7_ennless_slug_own_topic_records(self):
        with self.assertRaises(ValueError):
            self._record('bank-holiday-1933', 'The Bank Holiday, 1933')

    def test_h5_underscore_slug_demands_pair(self):
        with self.assertRaises(ValueError) as cm:
            self._record('e15_bank_holiday', None,
                         on='2026-12-05', pair=False)
        self.assertIn('must mark the episode in '
                      'production', str(cm.exception))

    def test_h6_underscore_slug_scratch_refused(self):
        scratch = self.base / 'scratch.json'
        scratch.write_text(json.dumps(self.CAT))
        with self.assertRaises(ValueError) as cm:
            self._record('e15_bank_holiday',
                         'The Bank Holiday, 1933',
                         on='2026-12-05', path=scratch)
        self.assertTrue('canonical' in str(cm.exception) or 'episode number unknown' in str(cm.exception))
        doc = json.loads(scratch.read_text())
        self.assertIsNone(doc['in_production'])


class EraIdentityRound8(unittest.TestCase):
    """Round 8 (re-attack 4, D-NEW1/D-NEW2): era
    switch-off by lying identity. D-NEW1: a packet slug
    claiming an already-published episode number keyed
    every episode mandate to that episode's era. The
    claim is now refused where identity is established
    (a fresh record, or its topic stage) when the
    canonical catalogue already lists that number as
    published. D-NEW2: a declared date backdated one
    day inside BACKFILL_TOLERANCE switched off the
    mandates that keyed on it — the audio seal now
    keys on the entry's applicability date (its first
    seal for governed entries), and an identity-less
    topic record made while the catalogue marks a
    production underway must mark too, whatever its
    declared date says."""

    CAT = {"published": [
               {"n": 13, "topic": "Executive Order 6102, "
                                  "1933"}],
           "queue": [
               {"topic": "The Bank Holiday, 1933",
                "card_title": "THE BANK HOLIDAY"}],
           "in_production": None}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.canon = self.base / 'series-catalogue.json'
        self.canon.write_text(json.dumps(self.CAT))
        self._orig_canon = E._canonical_catalogue_path
        E._canonical_catalogue_path = lambda: self.canon
        self.addCleanup(self._restore_canon)

    def _restore_canon(self):
        E._canonical_catalogue_path = self._orig_canon

    def _packet(self, slug):
        pdir = self.base / slug
        pdir.mkdir(exist_ok=True)
        (pdir / 'plan.md').write_text('topic plan')
        return pdir / 'episode-state.json'

    def test_slug_claiming_published_number_refused(self):
        state = self._packet('e13-crime-1873')
        with pinned_clock('2026-12-06T10:00:00+00:00'):
            with self.assertRaises(ValueError) as cm:
                E.record_stage(
                    state, 'topic', 'plan.md', 'test',
                    '2026-12-06',
                    attestations=attest('topic'),
                    catalogue_topic='The Bank Holiday, '
                                    '1933',
                    catalogue_path=str(self.canon))
        self.assertIn('already lists as published',
                      str(cm.exception))

    def test_current_episode_number_records(self):
        state = self._packet('e15-bank-holiday')
        with pinned_clock('2026-12-06T10:00:00+00:00'):
            E.record_stage(
                state, 'topic', 'plan.md', 'test',
                '2026-12-06', attestations=attest('topic'),
                **topic_current_kwargs(state.parent),
                catalogue_topic='The Bank Holiday, 1933',
                catalogue_path=str(self.canon))
        doc = json.loads(self.canon.read_text())
        self.assertEqual(doc['in_production']['topic'],
                         'The Bank Holiday, 1933')

    def test_identity_less_record_during_marked_production(
            self):
        cat = dict(self.CAT)
        cat['in_production'] = {
            'topic': 'The Bank Holiday, 1933',
            'card_title': 'THE BANK HOLIDAY'}
        self.canon.write_text(json.dumps(cat))
        state = self._packet('bank-holiday')
        with pinned_clock('2026-12-05T10:00:00+00:00'):
            with self.assertRaises(ValueError) as cm:
                E.record_stage(
                    state, 'topic', 'plan.md', 'test',
                    '2026-12-05',
                    attestations=attest('topic'))
        self.assertIn('must mark the episode in '
                      'production', str(cm.exception))

    def test_identity_less_pre_era_no_production_marked(
            self):
        # Era deletion family 4: the pair is demanded
        # whatever the date/production state.
        state = self._packet('bank-holiday')
        with pinned_clock('2026-12-05T10:00:00+00:00'):
            with self.assertRaises(ValueError) as cm:
                E.record_stage(
                    state, 'topic', 'plan.md', 'test',
                    '2026-12-05', attestations=attest('topic'))
        self.assertIn('must mark the episode in '
                      'production', str(cm.exception))

    def test_audio_era_keys_on_first_seal_not_declared(
            self):
        # D-NEW2: a governed full_render entry (first
        # seal 2026-12-06) whose declared date is
        # backdated to 2026-12-04 — inside
        # BACKFILL_TOLERANCE, before AUDIO_SEAL_FROM.
        # The mandate keys on the applicability date
        # (the first seal), so the missing audio layer
        # is INCOMPLETE, not grandfathered.
        base = self.base / 'pkt'
        base.mkdir()
        pf = {'window_gates': {'text_hold': {
                'status': 'NOT_APPLICABLE'}},
              'layers': {}}
        data = json.dumps(pf).encode()
        (base / 'preflight-record.json').write_bytes(data)
        entry = {'date': '2026-12-04',
                 'sealed_on': '2026-12-06T10:00:00+00:00',
                 'preflight': {
                     'artifact': 'preflight-record.json',
                     'sha256': hashlib.sha256(
                         data).hexdigest()}}
        record = {'episode': 'bank-holiday', 'stages': {}}
        errs = E._full_render_preflight_errors(
            record, entry, base)
        self.assertEqual(len(errs), 1, errs)
        self.assertTrue(
            E._check_runner().is_incomplete_marker(
                errs[0]), errs)


class LeanReleaseContract(unittest.TestCase):
    """Lean release contract (شورا decision, 2026-12-06):
    the face/framing layers are advisory — executed and
    reported, never blocking. The preflight writer records
    their REAL verdicts plus an `advisory` section naming
    the contract; the seal reads a non-PASS verdict on
    such a layer as an advisory finding ONLY when the
    marking validates (contract id, non-empty findings,
    the focal/face audit's stamp on every validator
    finding, findings covering the record's own sections).
    Blocking layers keep their full force: a failed or
    missing blocking verdict still refuses the record,
    and an advisory verdict WITHOUT a valid marking
    refuses exactly as before the contract."""

    FOCAL_1 = ('E99_02: props.focal (0.86, 0.85) lies '
               'outside the recorded face box expanded by '
               '0.25 of its size (focal-face audit, '
               'post-E8 fix build; the E8_11 class)')
    FOCAL_2 = ('E99_50: the audited face leaves the frame '
               'under the cover crop + camera (focal/face '
               'audit, root-fix build; the E1 Fisher class)')
    FACE_FINDING = ('E99_01: rule text_over_face at frame '
                    '10 — plate covers the recorded face')
    ZOOM_FINDING = ('E99_01: rule eye_target (dy=0.3, '
                    'end_h_frac=0.4, asset_share=0.5)')
    NARR = 'e' * 64

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        # Fixture inputs the window gates re-derive from:
        # one shot, one credit element held 3.0 s for a
        # two-word text (need 1.2 s) — text_hold PASS with
        # checked=1; every other gate's subject absent.
        shotlist = {'shots': [{'shot_id': 'E99_01',
                               'template': 'QuoteCard',
                               'props': {}}]}
        # Manifest dimensions + credit bbox match the
        # encoded 960x540 sample's centred 'One two'
        # (fontsize 72): the rendered-hold guard measures
        # the credit in its own region and refuses a
        # subject with no rendered region (CR PR #8
        # review 6430044715, outside-diff Major).
        manifest = {'env': {'fps': 30, 'width': 960,
                            'height': 540},
                    'shots': [{'shot_id': 'E99_01',
                               'elements': [
                                   {'kind': 'credit',
                                    'id': 'c1',
                                    'text': 'One two',
                                    'bbox': {'x': 280,
                                             'y': 215,
                                             'w': 400,
                                             'h': 110},
                                    'frames': {'from': 0,
                                               'to': 90}}]}]}
        self.sl_bytes = (json.dumps(shotlist, indent=1)
                         + '\n').encode()
        self.mf_bytes = (json.dumps(manifest, indent=1)
                         + '\n').encode()
        (self.base / 'shotlist.json').write_bytes(
            self.sl_bytes)
        (self.base / 'manifest.json').write_bytes(
            self.mf_bytes)
        tools_dir, src_dir = E._frozen_tools_dir(), \
            E._frozen_src_dir()
        sys.path.insert(0, str(tools_dir))
        import window_gates as wg
        limits = json.loads(
            (src_dir / 'limits.json').read_text())
        self.wg = wg.compute(shotlist, manifest,
                             limits)['window_gates']
        for gate in self.wg.values():
            self.assertIn(gate['status'],
                          ('pass', 'not_applicable'),
                          str(self.wg))
        # The receipt binds the CURRENT tree's hashes —
        # computed at run time, exactly as the seal reads
        # them, so the fixture cannot go stale silently.
        self.tools = {}
        names = list(E.D6_GATE_MANIFEST['receipt_tools']) \
            + ['face_overlap.py', 'deliverable_spec.py'] \
            + [name for _, name in E.ROOTFIX_LAYER_TOOLS]
        for name in dict.fromkeys(names):
            p = E._resolve_receipt_tool(tools_dir, src_dir,
                                        name)
            self.assertIsNotNone(p, name)
            self.tools[name] = hashlib.sha256(
                p.read_bytes()).hexdigest()
        self.config_sha = hashlib.sha256(
            (src_dir / 'limits.json').read_bytes()).hexdigest()
        self.spec_sha = hashlib.sha256(
            (src_dir / 'deliverable-spec.json')
            .read_bytes()).hexdigest()
        self.cat_sha = hashlib.sha256(
            E._canonical_catalogue_path()
            .read_bytes()).hexdigest()

    # -- fixture builders ---------------------------------

    _LEAN_VIDEO = None

    @classmethod
    def _lean_video(cls):
        # Real encoded sample carrying the checked credit
        # text 'One two' for its whole 3 s window — the
        # D6 gate measures the hold from these frames.
        if cls._LEAN_VIDEO is None:
            draw = ("drawtext=fontfile=/usr/share/fonts/"
                    "truetype/dejavu/DejaVuSans-Bold.ttf"
                    ":text='One two':fontsize=72"
                    ":fontcolor=white:x=(w-text_w)/2"
                    ":y=(h-text_h)/2")
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / 'lean.mp4'
                subprocess.run(
                    ['ffmpeg', '-y', '-v', 'error', '-f',
                     'lavfi', '-i',
                     'color=c=black:s=960x540:r=30:d=4',
                     '-vf', draw, '-c:v', 'libx264',
                     '-preset', 'ultrafast', '-crf', '18',
                     '-pix_fmt', 'yuv420p', str(out)],
                    check=True)
                cls._LEAN_VIDEO = out.read_bytes()
        return cls._LEAN_VIDEO

    def _record(self, layers=None, advisory=None,
                face_check=None, zoom=None):
        lay = {'validator': 'PASS', 'layout': 'PASS',
               'geometry': 'PASS', 'word_sync': 'PASS',
               'assembly': 'PASS', 'stills_pack': 'PASS',
               'band_fit': 'PASS', 'face_overlap': 'PASS',
               'zoom_framing': 'PASS', 'endcard': 'PASS'}
        if layers:
            lay.update(layers)
        rec = {
            'shotlist_sha256': hashlib.sha256(
                self.sl_bytes).hexdigest(),
            'manifest_sha256': hashlib.sha256(
                self.mf_bytes).hexdigest(),
            'manifest_540p_sha256': 'f' * 64,
            'window_gates': self.wg,
            'layers': lay,
            'face_check': face_check or {
                'tool': 'face_overlap/2.11',
                'violations': [], 'shots': [],
                'adjudicated': []},
            'zoom_framing': zoom or {
                'status': 'PASS',
                'shots': [{'state': 'PASS'}]},
            'endcard': {'status': 'PASS',
                        'cards': [{'state': 'PASS'}],
                        'catalogue_sha256': self.cat_sha},
            'narration_sha256': self.NARR,
            # D6 evidence scope (CR PR #8): measured
            # rendered-frame interval for the one checked
            # credit, bound to the sample deliverable below.
            'rendered_hold': {
                'evidence': 'rendered-frames',
                'film_sha256': hashlib.sha256(
                    self._lean_video()).hexdigest(),
                'intervals': [{
                    'shot_id': 'E99_01', 'element': 'c1',
                    'from_s': 0.0, 'to_s': 3.0,
                    'required_s': 1.2}]},
            'receipt': {'exit_status': 'complete',
                        'git': {'commit': 'fixture',
                                'dirty': False},
                        'tools': dict(self.tools),
                        'config_sha256': self.config_sha,
                        'spec_sha256': self.spec_sha},
        }
        if advisory is not None:
            rec['advisory'] = advisory
        body = {k: v for k, v in rec.items()}
        rec['record_sha256'] = hashlib.sha256(
            (json.dumps(body, sort_keys=True,
                        ensure_ascii=False, indent=2,
                        allow_nan=False) + '\n'
             ).encode()).hexdigest()
        raw = (json.dumps(rec, indent=1) + '\n').encode()
        (self.base / 'preflight-record.json').write_bytes(raw)
        (self.base / 'sample.mp4').write_bytes(
            self._lean_video())
        entry = {'artifact': 'sample.mp4',
                 'sha256': hashlib.sha256(
                     self._lean_video()).hexdigest(),
                 'date': '2026-12-06',
                 'preflight': {
                     'artifact': 'preflight-record.json',
                     'sha256': hashlib.sha256(
                         raw).hexdigest()}}
        return entry, rec

    def _marking(self, **layers):
        return {'contract': E.LEAN_RELEASE_CONTRACT,
                'layers': layers}

    def _advisory_record(self):
        face_check = {
            'tool': 'face_overlap/2.11',
            'violations': [{'shot_id': 'E99_01',
                            'rule': 'text_over_face',
                            'frame': 10,
                            'detail': 'plate covers the '
                                      'recorded face'}],
            'shots': [{'shot_id': 'E99_01',
                       'state': 'FAIL',
                       'incomplete_reasons': []}],
            'adjudicated': []}
        zoom = {'status': 'FAIL',
                'violations': [{'shot_id': 'E99_01',
                                'rule': 'eye_target',
                                'dy': 0.3,
                                'end_h_frac': 0.4,
                                'asset_share': 0.5}],
                'shots': [{'state': 'FAIL'}]}
        advisory = self._marking(
            validator={'findings': [self.FOCAL_1,
                                    self.FOCAL_2]},
            face_overlap={'findings': [self.FACE_FINDING]},
            zoom_framing={'findings': [self.ZOOM_FINDING]})
        return self._record(
            layers={'validator': 'FAIL',
                    'face_overlap': 'FAIL',
                    'zoom_framing': 'FAIL'},
            advisory=advisory, face_check=face_check,
            zoom=zoom)

    def _d6(self, entry):
        return E._d6_machine_errors(
            entry, base=self.base,
            narration_sha256=self.NARR, episode=15)

    # -- the predicate ------------------------------------

    def test_marking_validates(self):
        _entry, rec = self._advisory_record()
        for layer in ('validator', 'face_overlap',
                      'zoom_framing'):
            self.assertIsNotNone(
                E._advisory_marking(rec, layer), layer)

    def test_marking_rejects_wrong_contract(self):
        rec = {'advisory': {'contract': 'other/contract',
                            'layers': {'face_overlap':
                                       {'findings': ['x']}}}}
        self.assertIsNone(
            E._advisory_marking(rec, 'face_overlap'))

    def test_marking_rejects_empty_findings(self):
        rec = {'advisory': {
            'contract': E.LEAN_RELEASE_CONTRACT,
            'layers': {'face_overlap': {'findings': []}}}}
        self.assertIsNone(
            E._advisory_marking(rec, 'face_overlap'))

    def test_marking_rejects_non_advisory_layer(self):
        rec = {'advisory': {
            'contract': E.LEAN_RELEASE_CONTRACT,
            'layers': {'endcard': {'findings': ['x']},
                       'word_sync': {'findings': ['x']}}}}
        self.assertIsNone(E._advisory_marking(rec, 'endcard'))
        self.assertIsNone(
            E._advisory_marking(rec, 'word_sync'))

    def test_validator_marking_needs_the_focal_stamp(self):
        rec = {'advisory': {
            'contract': E.LEAN_RELEASE_CONTRACT,
            'layers': {'validator': {'findings': [
                self.FOCAL_1,
                'E99_03: claim C99 is not in the ledger']}}}}
        self.assertIsNone(E._advisory_marking(rec, 'validator'))
        rec['advisory']['layers']['validator'] = {
            'findings': [self.FOCAL_1, self.FOCAL_2]}
        self.assertIsNotNone(
            E._advisory_marking(rec, 'validator'))

    def test_findings_must_cover_the_records_own_content(self):
        _entry, rec = self._advisory_record()
        face = E._advisory_marking(rec, 'face_overlap')
        zoom = E._advisory_marking(rec, 'zoom_framing')
        self.assertTrue(E._face_advisory_covers(rec, face))
        self.assertTrue(E._zoom_advisory_covers(rec, zoom))
        short = {'findings': []}
        self.assertFalse(E._face_advisory_covers(rec, short))
        rec2 = json.loads(json.dumps(rec))
        rec2['face_check']['violations'].append(
            {'shot_id': 'E99_02', 'rule': 'text_over_face',
             'frame': 3, 'detail': 'a second violation the '
                                   'marking does not list'})
        self.assertFalse(
            E._face_advisory_covers(rec2, face))

    # -- root-fix bindings --------------------------------

    def _rootfix_fixture(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        tools = Path(tmp.name)
        hashes = {}
        for _, name in E.ROOTFIX_LAYER_TOOLS:
            data = (name + ' gate bytes').encode()
            (tools / name).write_bytes(data)
            hashes[name] = hashlib.sha256(data).hexdigest()
        return tools, hashes

    def test_rootfix_zoom_advisory_excused_endcard_never(self):
        tools, hashes = self._rootfix_fixture()
        pf = {'layers': {'zoom_framing': 'FAIL',
                         'endcard': 'FAIL'},
              'zoom_framing': {
                  'status': 'FAIL',
                  'violations': [{'shot_id': 'E99_01',
                                  'rule': 'eye_target'}],
                  'shots': [{'state': 'FAIL'}]},
              'endcard': {'status': 'FAIL',
                          'cards': [{'state': 'FAIL'}]},
              'advisory': self._marking(
                  zoom_framing={'findings': [self.ZOOM_FINDING]},
                  endcard={'findings': ['anything']}),
              'receipt': {'tools': dict(hashes)}}
        blocked, fails = E._d6_rootfix_errors(
            pf, dict(hashes), tools)
        self.assertEqual(blocked, [])
        self.assertEqual(len(fails), 1, str(fails))
        self.assertIn('endcard', fails[0])

    def test_rootfix_zoom_fail_without_marking_still_fails(self):
        tools, hashes = self._rootfix_fixture()
        pf = {'layers': {'zoom_framing': 'FAIL'},
              'zoom_framing': {
                  'status': 'FAIL',
                  'violations': [{'shot_id': 'E99_01',
                                  'rule': 'eye_target'}],
                  'shots': [{'state': 'FAIL'}]},
              'receipt': {'tools': dict(hashes)}}
        _blocked, fails = E._d6_rootfix_errors(
            pf, dict(hashes), tools)
        self.assertTrue(
            any('zoom_framing' in f for f in fails),
            str(fails))

    # -- the record path (the brief's two cases) ----------

    def test_record_succeeds_with_advisory_findings(self):
        entry, _rec = self._advisory_record()
        self.assertEqual(self._d6(entry), [])

    def test_record_succeeds_clean(self):
        entry, _rec = self._record()
        self.assertEqual(self._d6(entry), [])

    def test_record_refuses_blocking_layer_failed(self):
        entry, _rec = self._record(
            layers={'word_sync': 'FAIL'})
        errs = self._d6(entry)
        self.assertTrue(
            any('word_sync' in e for e in errs), str(errs))

    def test_record_refuses_blocking_layer_missing(self):
        entry, rec = self._record()
        del rec['layers']['word_sync']
        raw_path = self.base / 'preflight-record.json'
        body = {k: v for k, v in rec.items()
                if k != 'record_sha256'}
        rec['record_sha256'] = hashlib.sha256(
            (json.dumps(body, sort_keys=True,
                        ensure_ascii=False, indent=2,
                        allow_nan=False) + '\n'
             ).encode()).hexdigest()
        raw = (json.dumps(rec, indent=1) + '\n').encode()
        raw_path.write_bytes(raw)
        entry['preflight']['sha256'] = hashlib.sha256(
            raw).hexdigest()
        errs = self._d6(entry)
        self.assertTrue(
            any('word_sync' in e for e in errs), str(errs))

    def test_record_refuses_unmarked_advisory_verdict(self):
        # The pre-contract behaviour, preserved: a face
        # FAIL with NO advisory marking refuses.
        face_check = {
            'tool': 'face_overlap/2.11',
            'violations': [{'shot_id': 'E99_01',
                            'rule': 'text_over_face',
                            'frame': 10,
                            'detail': 'plate covers the '
                                      'recorded face'}],
            'shots': [{'shot_id': 'E99_01',
                       'state': 'FAIL',
                       'incomplete_reasons': []}],
            'adjudicated': []}
        entry, _rec = self._record(
            layers={'face_overlap': 'FAIL'},
            face_check=face_check)
        errs = self._d6(entry)
        self.assertTrue(
            any('face' in e for e in errs), str(errs))

    def test_advisory_verdicts_are_loud_at_read_time(self):
        # public_override_notes prints the ADVISORY lines
        # for a bound advisory record (and must not crash
        # on any record shape — the ledger self-check runs
        # it over every sealed record in the repo).
        entry, _rec = self._advisory_record()
        record = {'stages': {'scene_sample': entry}}
        lines = E.public_override_notes(record, self.base)
        self.assertTrue(
            any(l.startswith('ADVISORY') for l in lines),
            str(lines))
        self.assertEqual(
            len([l for l in lines
                 if l.startswith('ADVISORY')]), 3,
            str(lines))
        self.assertEqual(
            E.public_override_notes({'stages': {}},
                                     self.base), [])
        clean_entry, _r = self._record()
        clean = {'stages': {'scene_sample': clean_entry}}
        self.assertEqual(
            [l for l in E.public_override_notes(
                clean, self.base)
             if l.startswith('ADVISORY')], [])

    def test_record_refuses_validator_marking_with_nonfocal(self):
        advisory = self._marking(validator={'findings': [
            self.FOCAL_1,
            'E99_03: claim C99 is not in the ledger']})
        entry, _rec = self._record(
            layers={'validator': 'FAIL'}, advisory=advisory)
        errs = self._d6(entry)
        self.assertTrue(
            any('validator' in e for e in errs), str(errs))

    # -- the run-record consumer (B17-1, second consumer) --
    # _bound_preflight_verdict_errors is the seal-side
    # mirror of render_chunks' preflight_verdict_problems:
    # it refuses the seal when the run record's final_gates
    # entry binds a preflight record carrying FAIL
    # verdicts. It must excuse exactly the advisory FAILs
    # the D6 path excuses — otherwise the seal accepts the
    # preflight for scene_sample but refuses the render
    # that consumed the same record (the E15 Gate 5 gap:
    # the render was blocked AND the full_render record
    # would have been refused next).

    def test_bound_verdict_errors_excuse_marked_advisory(self):
        _entry, rec = self._advisory_record()
        self.assertEqual(
            E._bound_preflight_verdict_errors(rec), [])

    def test_bound_verdict_errors_refuse_unmarked_advisory(self):
        _entry, rec = self._record(
            layers={'face_overlap': 'FAIL'})
        errs = E._bound_preflight_verdict_errors(rec)
        self.assertEqual(
            errs, ['layer face_overlap reports FAIL'])

    def test_bound_verdict_errors_refuse_blocking_fail(self):
        # A blocking FAIL refuses even beside excused
        # advisory FAILs: only the blocking layer is
        # listed.
        _entry, rec = self._advisory_record()
        rec['layers']['geometry'] = 'FAIL'
        self.assertEqual(
            E._bound_preflight_verdict_errors(rec),
            ['layer geometry reports FAIL'])

    def test_bound_verdict_errors_short_face_marking_refuses(self):
        # The marking validates but its findings no longer
        # cover the record's face content (a second
        # violation the marking does not list): only the
        # face layer is listed; validator and zoom stay
        # excused.
        _entry, rec = self._advisory_record()
        rec['face_check']['violations'].append(
            {'shot_id': 'E99_02', 'rule': 'text_over_face',
             'frame': 3, 'detail': 'a second violation the '
                                   'marking does not list'})
        self.assertEqual(
            E._bound_preflight_verdict_errors(rec),
            ['layer face_overlap reports FAIL'])

    def test_bound_verdict_errors_window_gate_and_receipt(self):
        # Window gates and the receipt are not
        # advisory-capable: they refuse beside excused
        # advisory FAILs.
        _entry, rec = self._advisory_record()
        rec['window_gates'] = {'text_hold': {'pass': False}}
        self.assertEqual(
            E._bound_preflight_verdict_errors(rec),
            ['window gate text_hold reports pass=false'])
        _entry, rec = self._advisory_record()
        rec['receipt'] = {'exit_status': 'failed'}
        self.assertEqual(
            E._bound_preflight_verdict_errors(rec),
            ["receipt exit_status is 'failed', "
             "not 'complete'"])


class AuditSeals(EpisodeStateFixture):
    """Audit findings 1 + 5a + 8b (owner order,
    2026-12-10; era deletion family 5): every open
    comparison seal refuses without the per-competitor
    floor evidence (typed transcript + comments per
    competitor), or an M1 register waiver; the
    full_render/final_package seals refuse without the
    typed F7 cold-review evidence; closed packets are
    hash-only; the series catalogue is internally
    consistent."""

    def setUp(self):
        super().setUp()
        self.packet = self.dir / 'e18-fixture'
        self.packet.mkdir()
        self.state = self.packet / 'episode-state.json'
        (self.packet / 'comparison.md').write_text(
            'comparison\n', encoding='utf-8')
        (self.packet / 'full.mp4').write_bytes(b'full-film')
        (self.packet / 'package.zip').write_bytes(b'package')
        self.film_sha = hashlib.sha256(b'full-film').hexdigest()

    def _record(self, episode='e18-fixture', stages=None):
        return {'schema': E.SCHEMA, 'episode': episode,
                'stage_rules': E.RULES_MARKER,
                'stages': stages or {}}

    def _entry(self, stage, artifact, **kw):
        raw = (self.packet / artifact).read_bytes()
        entry = {'artifact': artifact,
                 'sha256': hashlib.sha256(raw).hexdigest(),
                 'date': '2026-12-10', 'recorded_by': 'test',
                 'sealed_on': '2026-12-10T09:00:00+00:00',
                 'attestations': []}
        entry.update(kw)
        return entry

    def _errors(self, stage, entry, episode='e18-fixture',
                stages=None):
        return E.stage_rule_errors(
            self._record(episode, stages), stage, entry,
            base=self.packet, record_path=self.state)

    def _typed_artifacts(self):
        tdir = self.packet / 'transcripts'
        tdir.mkdir()
        raw = b'1\n00:00:00,000 --> 00:00:01,000\nhello\n'
        (tdir / 'c1.en.srt').write_bytes(raw)
        (tdir / 'manifest.json').write_text(json.dumps({
            'schema': 'timeledger.preserved-material.v1',
            'items': [{'file': 'c1.en.srt', 'type': 'transcript',
                       'origin': 'agent_fetched',
                       'method': 'yt-dlp subtitle download',
                       'date': '2026-12-10',
                       'sha256': hashlib.sha256(
                           raw).hexdigest()}]}),
            encoding='utf-8')
        (self.packet / 'comments.json').write_text(json.dumps(
            {'comments': [{'text': 'why did nobody vote?'}]}),
            encoding='utf-8')

    def test_comparison_without_typed_artifacts_refuses(self):
        errs = self._errors(
            'comparison', self._entry('comparison',
                                      'comparison.md'))
        self.assertTrue(any('M1 evidence' in e
                            and 'comparison_evidence' in e
                            for e in errs), errs)

    def test_comparison_description_is_not_a_transcript(self):
        self._typed_artifacts()
        manifest = self.packet / 'transcripts' / 'manifest.json'
        doc = json.loads(manifest.read_text(encoding='utf-8'))
        doc['items'][0]['type'] = 'description'
        manifest.write_text(json.dumps(doc), encoding='utf-8')
        # Family 6: any-artifact typed transcripts no
        # longer stand in for the per-competitor floor.
        errs = self._errors(
            'comparison', self._entry('comparison',
                                      'comparison.md'))
        self.assertTrue(any('M1 evidence' in e
                            for e in errs), errs)

    def test_comparison_with_typed_artifacts_passes(self):
        entry = self._entry('comparison', 'comparison.md')
        entry['line_checklist'] = typed_line_checklist(
            self.packet, 'comparison', entry, episode=18)
        self.assertEqual(
            self._errors('comparison', entry), [])

    def test_comparison_register_waiver_passes(self):
        doc = json.loads(
            self.register_path.read_text(encoding='utf-8'))
        rel = self.state.resolve().relative_to(
            self.register_path.resolve().parents[1]).as_posix()
        doc['exceptions'].append(register_row(
            'W-M1', rule='M1',
            path=rel + ' (comparison stage only)'))
        self.register_path.write_text(json.dumps(doc),
                                      encoding='utf-8')
        entry = self._entry('comparison', 'comparison.md')
        entry['line_checklist'] = typed_line_checklist(
            self.packet, 'comparison', entry, episode=18)
        del entry['comparison_evidence']
        self.assertEqual(
            self._errors('comparison', entry), [])

    def test_comparison_binds_e17_and_identityless(self):
        # Era deletion family 5: no audit-seal era.
        entry = self._entry('comparison', 'comparison.md')
        entry['attestations'] = attest('comparison')
        for episode in ('e17-fixture', 'fixture'):
            errs = self._errors('comparison', entry,
                                episode=episode)
            self.assertTrue(any('M1 evidence' in e
                                for e in errs),
                            (episode, errs))

    def _cold_review(self):
        triage = {'schema': 1, 'film_sha256': self.film_sha,
                  'findings': [{'id': 'F1',
                                'disposition': 'REJECTED',
                                'evidence': 'checked'}]}
        raw = (json.dumps(triage) + '\n').encode()
        (self.packet / 'triage.json').write_bytes(raw)
        return {'file_sha256': self.film_sha,
                'routes': ['gemini-web'],
                'triage_ref': 'triage.json',
                'triage_sha256': hashlib.sha256(
                    raw).hexdigest()}

    def test_full_render_without_f7_evidence_refuses(self):
        errs = self._errors(
            'full_render', self._entry('full_render', 'full.mp4'))
        self.assertTrue(any('cold_review record' in e
                            and 'F7' in e for e in errs), errs)

    def test_full_render_with_f7_evidence_has_no_f7_error(self):
        entry = self._entry('full_render', 'full.mp4')
        ticks = typed_line_checklist(
            self.packet, 'full_render', entry, episode=18)
        entry['cold_review'] = self._cold_review()
        ticks['cold_review'] = {'status': 'done',
            'evidence': {'artifact': 'triage.json',
                         'sha256': entry['cold_review']
                         ['triage_sha256']}}
        entry['line_checklist'] = ticks
        errs = self._errors('full_render', entry)
        self.assertFalse(any('cold_review' in e for e in errs),
                         errs)

    def test_final_package_without_f7_evidence_refuses(self):
        stages = {'full_render': self._entry(
            'full_render', 'full.mp4',
            cold_review=self._cold_review())}
        errs = self._errors(
            'final_package',
            self._entry('final_package', 'package.zip'),
            stages=stages)
        self.assertTrue(any('cold_review record' in e
                            and 'F7' in e for e in errs), errs)

    def test_final_package_with_f7_evidence_passes(self):
        stages = {'full_render': self._entry(
            'full_render', 'full.mp4',
            cold_review=self._cold_review())}
        entry = self._entry('final_package', 'package.zip')
        ticks = typed_line_checklist(
            self.packet, 'final_package', entry,
            episode=18)
        entry['cold_review'] = self._cold_review()
        entry['line_checklist'] = ticks
        errs = self._errors('final_package', entry,
                            stages=stages)
        self.assertEqual(errs, [])

    def test_final_package_binds_e17(self):
        # Era deletion family 5: F7 binds every open
        # package seal.
        entry = self._entry('final_package', 'package.zip')
        entry['attestations'] = attest('final_package')
        errs = self._errors('final_package', entry,
                            episode='e17-fixture')
        self.assertTrue(any('cold_review' in e for e in errs),
                        errs)

    def test_catalogue_internal_consistency(self):
        real = json.loads(
            (ROOT / 'docs/series-catalogue.json').read_text(
                encoding='utf-8'))
        # Pin today (verifier item 5): scheduled
        # publish_dates are judged against the day this
        # fixture describes, not the wall clock — the
        # past-dated check has its own test below.
        def errors(cat, **kw):
            return E.catalogue_consistency_errors(
                cat, today='2026-12-10', **kw)
        self.assertEqual(errors(real),
                         [])
        stale = json.loads(json.dumps(real))
        stale['queue'].insert(0, {
            'topic': real['published'][-1]['topic'],
            'card_title': 'STALE'})
        self.assertTrue(any('already published' in e for e in
                            errors(
                                stale)))
        gap = json.loads(json.dumps(real))
        gap['published'][-1]['n'] += 1
        self.assertTrue(any('numbered 1..N' in e for e in
                            errors(gap)))
        both = json.loads(json.dumps(real))
        both['in_production'] = dict(real['queue'][0])
        self.assertTrue(any('still stands in the queue' in e
                            for e in
                            errors(both)))
        # Freshness (verifier verdict 2026-12-10): the
        # internal check alone passed E15 standing as
        # scheduled after it published. With a channel
        # read-back mapping supplied, that shape flags.
        read_back = {e['video_id']: 'published'
                     for e in real['published']}
        self.assertEqual(
            errors(
                real, channel_read_back=read_back), [])
        stale = json.loads(json.dumps(real))
        last = stale['published'].pop()
        stale['scheduled'].insert(0, {
            'n': last['n'], 'topic': last['topic'],
            'publish_date': '2026-12-10'})
        # Internal consistency alone cannot see it...
        self.assertEqual(
            errors(stale), [])
        # ...the read-back can: the channel shows the
        # video published, no published entry claims it.
        errs = errors(
            stale, channel_read_back=read_back)
        self.assertTrue(any(last['video_id'] in e
                            and 'stale catalogue' in e
                            for e in errs), errs)
        # A published entry the channel does not show as
        # published flags; an empty read-back is not a
        # pass; a non-mapping read-back fails closed.
        missing = dict(read_back)
        missing[last['video_id']] = 'private'
        errs = errors(
            real, channel_read_back=missing)
        self.assertTrue(any('not shown as published' in e
                            for e in errs), errs)
        self.assertTrue(errors(
            real, channel_read_back={}))
        self.assertTrue(any('not a mapping' in e for e in
                            errors(
                                real,
                                channel_read_back=['x'])))
        # A scheduled entry carrying a video_id the
        # channel already shows published flags by name.
        sched_live = json.loads(json.dumps(real))
        sched_live['scheduled'][0]['video_id'] = 'VIDX'
        errs = errors(
            sched_live,
            channel_read_back=dict(read_back, VIDX={
                'status': 'public'}))
        self.assertTrue(any('already published on the '
                            'channel read-back' in e
                            for e in errs), errs)
        # Scheduled numbering / duplication is internal.
        bad_sched = json.loads(json.dumps(real))
        bad_sched['scheduled'][0]['n'] += 5
        self.assertTrue(any('scheduled entries must be '
                            'numbered' in e for e in
                            errors(
                                bad_sched)))

    def test_catalogue_past_dated_scheduled_flags(self):
        # Verifier item 5 (2026-12-10): a scheduled entry
        # whose publish_date has passed is stale by the
        # calendar alone — no channel read-back needed.
        # `today` is injectable; default is the real today.
        real = json.loads(
            (ROOT / 'docs/series-catalogue.json').read_text(
                encoding='utf-8'))
        first = real['scheduled'][0]
        # The day before its publish date: clean. On the
        # publish date itself: not past-dated. The day
        # after: flagged, naming the entry and both dates.
        # Dates derive from the entry itself — hardcoding
        # them broke CI when the catalogue rolled forward
        # (2026-12-13).
        from datetime import date as _date, timedelta
        pub = _date.fromisoformat(first['publish_date'])
        before = (pub - timedelta(days=1)).isoformat()
        after = (pub + timedelta(days=1)).isoformat()
        self.assertEqual(
            E.catalogue_consistency_errors(
                real, today=before), [])
        self.assertFalse(any(
            'past' in e or 'before today' in e for e in
            E.catalogue_consistency_errors(
                real, today=first['publish_date'])))
        errs = E.catalogue_consistency_errors(
            real, today=after)
        self.assertTrue(any(
            first['topic'] in e
            and first['publish_date'] in e
            and f'before today {after}' in e
            for e in errs), errs)
        # A date object works as today too.
        self.assertTrue(any(
            'before today' in e for e in
            E.catalogue_consistency_errors(
                real, today=pub + timedelta(days=1))))
        # No parseable publish_date cannot prove it is
        # not past-dated; an unparseable today fails
        # closed instead of silently judging nothing.
        undated = json.loads(json.dumps(real))
        del undated['scheduled'][0]['publish_date']
        self.assertTrue(any(
            'no parseable publish_date' in e for e in
            E.catalogue_consistency_errors(
                undated, today='2026-12-10')))
        self.assertTrue(any(
            'today parameter' in e for e in
            E.catalogue_consistency_errors(
                real, today='not-a-date')))


class ComparisonFloorGate(EpisodeStateFixture):
    """Verifier item 2 (2026-12-10): from episode 19 the
    comparison seal refuses unless every selected
    competitor carries a typed hash-bound transcript or
    a recorded no-captions record AND a commentThreads
    comments artifact with its recorded count (zero
    honest). E18 — sealed at 1/5 transcripts + 6
    comments under the thinner audit-seal check — is
    exempt from the floor and never re-judged."""

    VIDS = ('competitor1', 'competitor2', 'competitor3')

    def setUp(self):
        super().setUp()
        self.packet = self.dir / 'e19-fixture'
        self.packet.mkdir()
        self.state = self.packet / 'episode-state.json'
        (self.packet / 'comparison.md').write_text(
            'comparison\n', encoding='utf-8')

    def _entry(self, evidence=None):
        raw = (self.packet / 'comparison.md').read_bytes()
        entry = {'artifact': 'comparison.md',
                 'sha256': hashlib.sha256(raw).hexdigest(),
                 'date': '2026-12-10', 'recorded_by': 'test',
                 'sealed_on': '2026-12-10T09:00:00+00:00',
                 'attestations': attest('comparison',
                                        episode=19)}
        if evidence is not None:
            entry['comparison_evidence'] = evidence
        entry['line_checklist'] = typed_line_checklist(
            self.packet, 'comparison', entry,
            create_derived=False)
        return entry

    def _errors(self, entry, episode='e19-fixture'):
        record = {'schema': E.SCHEMA, 'episode': episode,
                  'stage_rules': E.RULES_MARKER, 'stages': {}}
        return E.stage_rule_errors(
            record, 'comparison', entry,
            base=self.packet, record_path=self.state)

    def _transcript(self, vid):
        rel = 'transcripts/' + vid + '.txt'
        path = self.packet / rel
        path.parent.mkdir(exist_ok=True)
        raw = ('transcript of ' + vid + '\n').encode()
        path.write_bytes(raw)
        return {'artifact': rel,
                'sha256': hashlib.sha256(raw).hexdigest(),
                'origin': 'agent_fetched',
                'method': 'yt-dlp captions',
                'date': '2026-12-10'}

    def _comments(self, vid, texts, **over):
        rel = 'comments/' + vid + '/comments.json'
        path = self.packet / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        doc = {'schema': 'timeledger.comments.v1',
               'date': '2026-12-10', 'video_id': vid,
               'source': 'YouTube Data API v3 '
                         'commentThreads.list '
                         'order=relevance',
               'comments': [{'text': t} for t in texts]}
        doc.update(over.pop('doc', {}))
        raw = (json.dumps(doc) + '\n').encode()
        path.write_bytes(raw)
        binding = {'artifact': rel,
                   'sha256': hashlib.sha256(raw).hexdigest(),
                   'count': len(texts),
                   'route': 'commentThreads.list '
                            '(scripts/comment_mining.py)'}
        binding.update(over)
        return binding

    def _evidence(self, rows=None):
        if rows is None:
            rows = [{'video_id': vid, 'role': 'relevant',
                     'transcript': self._transcript(vid),
                     'comments': self._comments(
                         vid, ['why?', 'source?'])}
                    for vid in self.VIDS]
        return {'competitors': rows}

    def test_floor_complete_evidence_passes(self):
        self.assertEqual(
            self._errors(self._entry(self._evidence())), [])

    def test_floor_missing_one_transcript_refuses(self):
        # The E18 shape at E19: 2 of 3 transcripts bound,
        # the third competitor named with comments only.
        rows = self._evidence()['competitors']
        del rows[2]['transcript']
        errs = self._errors(self._entry(
            {'competitors': rows}))
        self.assertTrue(any(
            self.VIDS[2] in e and 'no-captions' in e
            for e in errs), errs)
        # No comparison_evidence at all refuses too.
        errs = self._errors(self._entry())
        self.assertTrue(any('comparison_evidence' in e
                            for e in errs), errs)

    def test_floor_no_captions_record_passes(self):
        rows = self._evidence()['competitors']
        rows[1] = {
            'video_id': self.VIDS[1], 'role': 'relevant',
            'no_captions': {
                'method': 'yt-dlp captions + Innertube '
                          'timedtext',
                'date': '2026-12-10',
                'detail': 'no caption tracks exist for '
                          'this video'},
            'comments': self._comments(self.VIDS[1], [])}
        # Zero comments, recorded honestly as count 0
        # over an empty list, passes beside it.
        self.assertEqual(
            self._errors(self._entry(
                {'competitors': rows})), [])

    def test_floor_comments_below_floor_refuses(self):
        # Recorded count the artifact does not carry.
        rows = self._evidence()['competitors']
        rows[0]['comments']['count'] = 50
        errs = self._errors(self._entry(
            {'competitors': rows}))
        self.assertTrue(any(
            self.VIDS[0] in e and 'count is recorded as 50'
            in e for e in errs), errs)
        # No comments binding for one competitor.
        rows = self._evidence()['competitors']
        del rows[1]['comments']
        errs = self._errors(self._entry(
            {'competitors': rows}))
        self.assertTrue(any(
            self.VIDS[1] in e and 'comments artifact' in e
            for e in errs), errs)
        # Empty-text rows do not inflate the count.
        rows = self._evidence()['competitors']
        rows[2]['comments'] = self._comments(
            self.VIDS[2], ['real', ''])
        errs = self._errors(self._entry(
            {'competitors': rows}))
        self.assertTrue(any('no text' in e for e in errs),
                        errs)

    def test_floor_comments_wrong_route_refuses(self):
        rows = self._evidence()['competitors']
        rows[0]['comments']['route'] = 'innertube collector'
        errs = self._errors(self._entry(
            {'competitors': rows}))
        self.assertTrue(any(
            'is not exactly commentThreads' in e for e in errs), errs)
        # The artifact's own source must name it too, and
        # the artifact must be this competitor's.
        rows = self._evidence()['competitors']
        rows[1]['comments'] = self._comments(
            self.VIDS[1], ['x'],
            doc={'source': 'scraped page',
                 'video_id': self.VIDS[0]})
        errs = self._errors(self._entry(
            {'competitors': rows}))
        self.assertTrue(any(
            'comments artifact source' in e
            for e in errs), errs)
        self.assertTrue(any(
            'not this competitor' in e for e in errs),
            errs)

    def test_floor_binds_e18(self):
        # Family 6: the thinner shape (1 typed transcript
        # + a comments artifact, no comparison_evidence)
        # refuses at E18 exactly as at E19; closed
        # packets stay hash-only and never reach here.
        tdir = self.packet / 'transcripts'
        tdir.mkdir(exist_ok=True)
        raw = b'only one transcript\n'
        (tdir / 'c1.txt').write_bytes(raw)
        (tdir / 'manifest.json').write_text(json.dumps({
            'items': [{'file': 'c1.txt',
                       'type': 'transcript',
                       'origin': 'agent_fetched',
                       'method': 'yt-dlp captions',
                       'date': '2026-12-10',
                       'sha256': hashlib.sha256(
                           raw).hexdigest()}]}),
            encoding='utf-8')
        (self.packet / 'comments.json').write_text(
            json.dumps({'comments': [
                {'text': 'c' + str(i)} for i in range(6)]}),
            encoding='utf-8')
        e18 = self._entry()
        e18['attestations'] = []
        errs = self._errors(e18, episode='e18-fixture')
        self.assertTrue(any('M1 evidence' in e
                            for e in errs), errs)
        errs = self._errors(self._entry(),
                            episode='e19-fixture')
        self.assertTrue(any('M1 evidence' in e
                            for e in errs), errs)


class DemandEvidenceGate(EpisodeStateFixture):
    """Verifier item 4 (2026-12-10): from episode 19 the
    topic seal refuses without dated, typed, hash-bound
    autocomplete + Trends + outlier artifacts for the
    exact target query (rule T6), or a T6 register waiver.
    E18 (in production) and earlier are exempt."""

    QUERY = 'what were greenbacks'

    def setUp(self):
        super().setUp()
        self.packet = self.dir / 'e19-fixture'
        self.packet.mkdir()
        self.state = self.packet / 'episode-state.json'
        (self.packet / 'topic.md').write_text(
            'topic brief\n', encoding='utf-8')

    def _artifact(self, name, doc):
        raw = (json.dumps(doc) + '\n').encode()
        (self.packet / name).write_bytes(raw)
        return {'artifact': name,
                'sha256': hashlib.sha256(raw).hexdigest()}

    def _evidence(self, **over):
        videos = over.pop('videos', None)
        subject_terms = over.pop('subject_terms', None)
        docs = {
            'autocomplete': {
                'schema': 'timeledger.gate1-autocomplete.v1',
                'date': '2026-12-10', 'query': 'what were',
                'source': 'suggestqueries.google.com',
                'suggestions': [self.QUERY]},
            'trends': {
                'schema': 'timeledger.gate1-trends.v1',
                'date': '2026-12-10', 'query': self.QUERY,
                'direction': 'flat', 'values': [10, 12]},
            'outlier': {
                'schema': 'timeledger.gate1-outlier.v1',
                'date': '2026-12-10', 'query': self.QUERY,
                'videos': [{'video_id': 'x', 'title': 'What were greenbacks', 'views': 500000, 'subscribers': 10000, 'views_per_subscriber': 50.0}],
                'small_channel_outliers': []},
        }
        if videos is not None:
            docs['outlier']['videos'] = videos
        for kind, doc in docs.items():
            inputs = {'query': doc['query']}
            doc['producer'] = {
                'tool': 'scripts/gate1_' + kind + '.py',
                'version': '1', 'inputs': inputs,
                'inputs_sha256': hashlib.sha256(
                    json.dumps(inputs, sort_keys=True)
                    .encode()).hexdigest(),
                'payload_sha256': hashlib.sha256(
                    json.dumps(doc, sort_keys=True)
                    .encode()).hexdigest(),
                'produced_at': '2026-12-10T09:00:00Z'}
        docs.update(over)
        evidence = {'query': self.QUERY}
        if subject_terms is not None:
            evidence['subject_terms'] = subject_terms
        for kind, doc in docs.items():
            if doc is not None:
                evidence[kind] = self._artifact(
                    kind + '-2026-12-10.json', doc)
        return evidence

    def _errors(self, entry, episode='e19-fixture'):
        record = {'schema': E.SCHEMA, 'episode': episode,
                  'stage_rules': E.RULES_MARKER, 'stages': {}}
        return E.stage_rule_errors(
            record, 'topic', entry, base=self.packet,
            record_path=self.state)

    def _entry(self, evidence=None):
        raw = (self.packet / 'topic.md').read_bytes()
        entry = {'artifact': 'topic.md',
                 'sha256': hashlib.sha256(raw).hexdigest(),
                 'date': '2026-12-10', 'recorded_by': 'test',
                 'sealed_on': '2026-12-10T09:00:00+00:00',
                 'attestations': attest('topic', episode=19)}
        if evidence is not None:
            entry['demand_evidence'] = evidence
        entry['line_checklist'] = typed_line_checklist(
            self.packet, 'topic', entry,
            create_derived=False)
        return entry

    def test_no_demand_evidence_refuses(self):
        errs = self._errors(self._entry())
        self.assertTrue(any('T6 demand evidence' in e
                            and 'no demand_evidence' in e
                            for e in errs), errs)

    def test_missing_outlier_refuses_advisory_absent_ok(self):
        # Simplification 2026-12-11: one strong signal
        # (outlier) blocks; autocomplete/Trends advisory.
        errs = self._errors(self._entry(
            self._evidence(outlier=None)))
        self.assertTrue(any('no outlier artifact' in e
                            for e in errs), errs)
        for kind in ('autocomplete', 'trends'):
            with self.subTest(kind=kind):
                errs = self._errors(self._entry(
                    self._evidence(**{kind: None})))
                self.assertFalse(any(
                    'T6 demand evidence' in e
                    for e in errs), errs)

    def test_hand_written_demand_artifact_refuses(self):
        # Hand-written OUTLIER (blocking signal) refuses;
        # broken advisory autocomplete never blocks.
        evidence = self._evidence(outlier={
            'schema': 'timeledger.gate1-outlier.v1',
            'date': '2026-12-10', 'query': self.QUERY,
            'videos': [{'video_id': 'x',
                        'title': 'greenbacks',
                        'views': 500000,
                        'subscribers': 10000}],
            'small_channel_outliers': []})
        errs = self._errors(self._entry(evidence))
        self.assertTrue(any(
            'no producer record' in e for e in errs), errs)

    def test_complete_demand_evidence_passes(self):
        self.assertEqual(
            self._errors(self._entry(self._evidence())), [])

    def test_subject_term_relevance_passes(self):
        # E19 shape (2026-12-11): the 387,920-view leader
        # is on-topic but its title carries no query term;
        # a declared subject term present in the topic
        # brief makes it relevant. Description counts too.
        (self.packet / 'topic.md').write_text(
            'Greenbacks: America had no national currency '
            'until 1863; legal tender notes.\n',
            encoding='utf-8')
        leader = [{'video_id': 'x', 'views': 387920,
                   'subscribers': 6720,
                   'title': 'America Had No National '
                            'Currency Until 1863'}]
        errs = self._errors(self._entry(self._evidence(
            videos=leader,
            subject_terms=['national currency'])))
        self.assertEqual(errs, [], errs)
        # Same leader, no declared subject term: refuses.
        errs = self._errors(self._entry(
            self._evidence(videos=leader)))
        self.assertTrue(any('proven-audience floor' in e
                            for e in errs), errs)
        # Subject term matched in the description.
        desc = [dict(leader[0], title='Paper Money Story',
                     description='How legal tender '
                                 'changed America')]
        errs = self._errors(self._entry(self._evidence(
            videos=desc, subject_terms=['legal tender'])))
        self.assertEqual(errs, [], errs)

    def test_unrelated_comparable_refuses(self):
        cats = [{'video_id': 'x', 'views': 500000,
                 'subscribers': 10000,
                 'title': 'Funny cats compilation'}]
        errs = self._errors(self._entry(
            self._evidence(videos=cats)))
        self.assertTrue(any('proven-audience floor' in e
                            for e in errs), errs)
        # Declaring the unrelated term does not launder
        # it: subject terms must appear in the topic
        # brief.
        errs = self._errors(self._entry(self._evidence(
            videos=cats, subject_terms=['funny cats'])))
        self.assertTrue(any('does not appear in the '
                            'topic brief' in e
                            for e in errs), errs)

    def test_sealed_stage_grandfathered(self):
        # A topic stage sealed under prior code stays
        # valid on re-verify when the entry is exactly
        # the sealed entry and evidence bytes are
        # unchanged, even if today's relevance rule
        # would refuse a new seal on the same evidence.
        cats = [{'video_id': 'x', 'views': 500000,
                 'subscribers': 10000,
                 'title': 'Funny cats compilation'}]
        entry = self._entry(self._evidence(videos=cats))
        errs = self._errors(entry)
        self.assertTrue(any('proven-audience floor' in e
                            for e in errs), errs)
        record = {'schema': E.SCHEMA,
                  'episode': 'e19-fixture',
                  'stage_rules': E.RULES_MARKER,
                  'stages': {'topic': entry}}
        record['state_sha256'] = E._seal(record)
        errs = E.stage_rule_errors(
            record, 'topic', entry, base=self.packet,
            record_path=self.state)
        self.assertFalse(any('proven-audience floor' in e
                             for e in errs), errs)
        # Changed evidence bytes refuse even grandfathered.
        (self.packet / 'outlier-2026-12-10.json') \
            .write_text('{}', encoding='utf-8')
        errs = E.stage_rule_errors(
            record, 'topic', entry, base=self.packet,
            record_path=self.state)
        self.assertTrue(any('SHA-256 does not match' in e
                            for e in errs), errs)

    def test_register_waiver_no_longer_bypasses(self):
        doc = json.loads(
            self.register_path.read_text(encoding='utf-8'))
        rel = self.state.resolve().relative_to(
            self.register_path.resolve().parents[1]).as_posix()
        doc['exceptions'].append(register_row(
            'W-T6', rule='T6',
            path=rel + ' (topic stage only)'))
        self.register_path.write_text(json.dumps(doc),
                                      encoding='utf-8')
        # Red-team 2026-12-11: register row cannot waive
        # proven-audience demand.
        self.assertTrue(self._errors(self._entry()))

    def test_t6_binds_every_open_entry(self):
        # Family 6: no pre-E19 exemption; identity-less
        # and pre-adoption dates bind too (closed packets
        # are hash-only and never reach the seal check).
        for episode in ('e18-fixture', 'e17-fixture',
                        'fixture'):
            errs = self._errors(self._entry(),
                                episode=episode)
            self.assertTrue(any('T6' in e for e in errs),
                            (episode, errs))
        entry = self._entry()
        entry['date'] = '2026-11-01'
        errs = self._errors(entry, episode='fixture')
        self.assertTrue(any('T6' in e for e in errs),
                        errs)

    def test_attack_shapes_refuse(self):
        # Broken advisory Trends binding never blocks
        # (red-team 2026-12-11).
        evidence = self._evidence()
        (self.packet / 'trends-2026-12-10.json').write_text(
            '{}', encoding='utf-8')
        self.assertEqual(
            self._errors(self._entry(evidence)), [])
        # Evidence for a different query.
        evidence = self._evidence(outlier={
            'schema': 'timeledger.gate1-outlier.v1',
            'date': '2026-12-10', 'query': 'panic of 1873',
            'videos': [], 'small_channel_outliers': []})
        errs = self._errors(self._entry(evidence))
        self.assertTrue(any('not the exact target query'
                            in e for e in errs), errs)
        # Undated / postdated evidence.
        for day in ('not-a-date', '2026-12-11'):
            evidence = self._evidence(outlier={
                'schema': 'timeledger.gate1-outlier.v1',
                'date': day, 'query': self.QUERY,
                'videos': [{'video_id': 'x',
                            'title': 'greenbacks',
                            'views': 500000,
                            'subscribers': 10000}],
                'small_channel_outliers': []})
            errs = self._errors(self._entry(evidence))
            self.assertTrue(any('outlier artifact' in e
                                and 'date' in e
                                for e in errs), (day, errs))



class ClaimVerificationGate(EpisodeStateFixture):
    """E18 B-3 (2026-12-10): from episode 19 the
    text_lock seal refuses without a completed
    claim-verification artifact bound to the locked
    narration bytes (rule X8), or an X8 register
    waiver. E18 and earlier are exempt."""

    def setUp(self):
        super().setUp()
        self.packet = self.dir / 'e19-fixture'
        self.packet.mkdir()
        self.state = self.packet / 'episode-state.json'
        (self.packet / 'narration.txt').write_text(
            'Sixty-three million in 1778.\n',
            encoding='utf-8')
        ledger = (
            'claim_id,claim,source,status\n'
            'C01,"63 million in 1778",'
            '"https://www.loc.gov/item/123/",verified\n'
            'C02,"the corrected figure",'
            '"Annual Report 1778, p. 12",corrected\n')
        (self.packet / 'claim-ledger.csv').write_text(
            ledger, encoding='utf-8')
        self.ledger_binding = {
            'artifact': 'claim-ledger.csv',
            'sha256': hashlib.sha256(
                ledger.encode()).hexdigest()}
        # Batch 2 item 5: one preserved snapshot per
        # source, pinpoint quoted from its text.
        self.sources = []
        for sid, locator, name, text, pinpoint in (
                ('S1', 'https://www.loc.gov/item/123/',
                 'source-loc.txt',
                 'The emissions reached sixty-three '
                 'million dollars in the year 1778, and '
                 'ninety-nine million in 1779.\n',
                 'emissions reached sixty-three million '
                 'dollars in the year 1778'),
                ('S2', 'Annual Report 1778, p. 12',
                 'source-annual.txt',
                 'The corrected figure stands in the '
                 'annual report table of emissions.\n',
                 'corrected figure stands in the annual '
                 'report table')):
            raw = text.encode()
            (self.packet / name).write_bytes(raw)
            snap_sha = hashlib.sha256(raw).hexdigest()
            prov = {
                'schema': 'timeledger.source-provenance.v1',
                'tool': 'scripts/source_fetch.py',
                'url': locator if locator.startswith('http')
                       else 'https://www.loc.gov/item/123/',
                'final_url': locator
                             if locator.startswith('http')
                             else 'https://www.loc.gov/item/123/',
                'http_status': 200,
                'response_sha256': snap_sha,
                'snapshot_sha256': snap_sha,
                'excerpt': False, 'excerpt_offset': None,
                'fetched_at': '2026-12-10T09:00:00+00:00'}
            prov_raw = (json.dumps(prov) + '\n').encode()
            prov_name = name + '.provenance.json'
            (self.packet / prov_name).write_bytes(prov_raw)
            self.sources.append({
                'id': sid, 'locator': locator,
                'snapshot': {
                    'artifact': name,
                    'sha256': snap_sha},
                'provenance': {
                    'artifact': prov_name,
                    'sha256': hashlib.sha256(
                        prov_raw).hexdigest()},
                'pinpoint': pinpoint})

    def _doc(self, **over):
        raw = (self.packet / 'narration.txt').read_bytes()
        doc = {
            'schema': 'timeledger.claim-verification.v1',
            'date': '2026-12-10',
            'narration_sha256':
                hashlib.sha256(raw).hexdigest(),
            'claim_ledger': self.ledger_binding,
            'sources': self.sources,
            'claims': [
                {'id': 'C01', 'verdict': 'supported',
                 'source': 'https://www.loc.gov/item/123/',
                 'source_evidence': 'S1'},
                {'id': 'C02', 'verdict': 'corrected',
                 'source': 'Annual Report 1778, p. 12',
                 'source_evidence': 'S2'}],
            'unresolved': []}
        doc.update(over)
        return doc

    def _binding(self, doc):
        raw = (json.dumps(doc) + '\n').encode()
        (self.packet / 'claim-verification.json') \
            .write_bytes(raw)
        return {'artifact': 'claim-verification.json',
                'sha256': hashlib.sha256(raw).hexdigest()}

    def _errors(self, entry, episode='e19-fixture'):
        record = {'schema': E.SCHEMA, 'episode': episode,
                  'stage_rules': E.RULES_MARKER, 'stages': {}}
        return [e for e in E.stage_rule_errors(
            record, 'text_lock', entry, base=self.packet,
            record_path=self.state) if 'X8' in e]

    def _entry(self, binding=None):
        raw = (self.packet / 'narration.txt').read_bytes()
        entry = {'artifact': 'narration.txt',
                 'sha256': hashlib.sha256(raw).hexdigest(),
                 'date': '2026-12-10', 'recorded_by': 'test',
                 'sealed_on': '2026-12-10T09:00:00+00:00',
                 'attestations': attest('text_lock')}
        if binding is not None:
            entry['claim_verification'] = binding
        return entry

    def test_no_claim_verification_refuses(self):
        errs = self._errors(self._entry())
        self.assertTrue(any(
            'no claim_verification' in e for e in errs),
            errs)

    def test_complete_verification_passes(self):
        self.assertEqual(self._errors(self._entry(
            self._binding(self._doc()))), [])

    def test_unsupported_claim_refuses(self):
        doc = self._doc(claims=[
            {'id': 'C01', 'verdict': 'unsupported',
             'source': 'ledger C01'}])
        errs = self._errors(self._entry(
            self._binding(doc)))
        self.assertTrue(any('blocks the text lock' in e
                            for e in errs), errs)

    def test_wrong_narration_hash_refuses(self):
        doc = self._doc(narration_sha256='0' * 64)
        errs = self._errors(self._entry(
            self._binding(doc)))
        self.assertTrue(any('different text' in e
                            for e in errs), errs)

    def test_postdated_and_unresolved_refuse(self):
        for over in ({'date': '2026-12-11'},
                     {'unresolved': ['C09']},
                     {'claims': []}):
            errs = self._errors(self._entry(
                self._binding(self._doc(**over))))
            self.assertTrue(errs, over)

    def test_placeholder_source_refuses(self):
        # Batch C item 10: one hand-written row with
        # source "not a source" used to pass X8. Batch 2
        # item 5: no source-evidence reference at all
        # refuses, whatever the source string says.
        doc = self._doc(claims=[
            {'id': 'C01', 'verdict': 'supported',
             'source': 'not a source'},
            {'id': 'C02', 'verdict': 'corrected',
             'source': 'Annual Report 1778, p. 12',
             'source_evidence': 'S2'}])
        errs = self._errors(self._entry(
            self._binding(doc)))
        self.assertTrue(any('source-evidence' in e
                            for e in errs), errs)

    def test_wrong_1779_figure_refuses(self):
        # The E18 shape: narration figure with no ledger
        # backing (177.9M claimed, ~99M sourced) must
        # fail before the lock, and a ledger claim left
        # unverified/unexempted fails too.
        (self.packet / 'narration.txt').write_text(
            'Emissions reached $177.9 million in 1779, '
            'nearly as much again.\n', encoding='utf-8')
        ledger = (
            'claim_id,claim,source,status\n'
            'C01,"99 million in 1779",'
            '"https://www.loc.gov/item/123/",verified\n'
            'C02,"the corrected figure",'
            '"Annual Report 1778, p. 12",corrected\n')
        (self.packet / 'claim-ledger.csv').write_text(
            ledger, encoding='utf-8')
        self.ledger_binding = {
            'artifact': 'claim-ledger.csv',
            'sha256': hashlib.sha256(
                ledger.encode()).hexdigest()}
        doc = self._doc(claims=[
            {'id': 'C01', 'verdict': 'supported',
             'source': 'https://www.loc.gov/item/123/',
             'source_evidence': 'S1'}])
        errs = self._errors(self._entry(
            self._binding(doc)))
        self.assertTrue(any('unaccounted' in e
                            for e in errs), errs)
        self.assertTrue(any('C02' in e
                            and 'not verified' in e
                            for e in errs), errs)

    def _waiver_row(self, **over):
        doc = json.loads(
            self.register_path.read_text(encoding='utf-8'))
        rel = self.state.resolve().relative_to(
            self.register_path.resolve().parents[1]) \
            .as_posix()
        row = register_row(
            'W-X8', rule='X8',
            path=rel + ' (text_lock stage only)')
        row.update(over)
        doc['exceptions'].append(row)
        self.register_path.write_text(json.dumps(doc),
                                      encoding='utf-8')

    def test_register_waiver_passes_when_named_and_dated(
            self):
        # Batch 2 item 6: the whole-check waiver stands
        # only stage-scoped + approved-dated + named in
        # DECISIONS.md (beside the register).
        self._waiver_row(approved='2026-12-10')
        (self.register_path.parent / 'DECISIONS.md') \
            .write_text('X8 waiver W-X8 approved for the '
                        'fixture record.\n',
                        encoding='utf-8')
        self.assertEqual(self._errors(self._entry()), [])

    def test_silent_register_waiver_refuses(self):
        # No approved date, no DECISIONS naming: the row
        # alone no longer waives the whole check.
        self._waiver_row()
        errs = self._errors(self._entry())
        self.assertTrue(any(
            'no claim_verification' in e for e in errs),
            errs)

    def test_x8_binds_every_open_entry(self):
        # Family 6: X8 binds e17/e18/identity-less and
        # pre-adoption dates alike.
        for episode in ('e18-fixture', 'e17-fixture',
                        'fixture'):
            errs = self._errors(self._entry(),
                                episode=episode)
            self.assertTrue(any('X8' in e for e in errs),
                            (episode, errs))
        entry = self._entry()
        entry['date'] = '2026-11-01'
        errs = self._errors(entry, episode='fixture')
        self.assertTrue(any('X8' in e for e in errs),
                        errs)

    def _e18_packet(self, narration):
        (self.packet / 'narration.txt').write_text(
            narration, encoding='utf-8')
        ledger = (
            'claim_id,claim,source,status\n'
            'C01,"63 million in 1778",'
            '"https://www.loc.gov/item/123/",verified\n'
            'C02,"99 million in 1779",'
            '"Annual Report 1778, p. 12",verified\n')
        (self.packet / 'claim-ledger.csv').write_text(
            ledger, encoding='utf-8')
        self.ledger_binding = {
            'artifact': 'claim-ledger.csv',
            'sha256': hashlib.sha256(
                ledger.encode()).hexdigest()}

    def test_e18_wrong_line_fails_corrected_passes(self):
        # Batch 2 item 4, the exact defect class:
        # spelled-out figures + "nearly as much again"
        # used to yield zero figures and PASS.
        self._e18_packet(
            'Sixty-three million in 1778, and nearly as '
            'much again in 1779.\n')
        errs = self._errors(self._entry(
            self._binding(self._doc())))
        self.assertTrue(any('comparison' in e
                            for e in errs), errs)
        self._e18_packet(
            'Sixty-three million in 1778, and '
            'ninety-nine million in 1779.\n')
        self.assertEqual(self._errors(self._entry(
            self._binding(self._doc()))), [])
        self._e18_packet(
            'Seventy million in 1778.\n')
        errs = self._errors(self._entry(
            self._binding(self._doc())))
        self.assertTrue(any('Seventy million' in e
                            for e in errs), errs)

    def test_plausible_fabricated_url_hand_snapshot_refuses(self):
        # Audit 2026-12-11 (4 voices): an invented loc.gov
        # item URL / made-up domain plus a self-written
        # snapshot containing the pinpoint passed X8 with
        # 0 errors. Without fetch provenance both refuse.
        for locator in (
                'https://www.loc.gov/item/fabricated-000000/',
                'https://totally-made-up-archive-999.org/doc-1779'):
            sources = [dict(s) for s in self.sources]
            sources[0] = {k: v for k, v in sources[0].items()
                          if k != 'provenance'}
            sources[0]['locator'] = locator
            doc = self._doc(sources=sources, claims=[
                {'id': 'C01', 'verdict': 'supported',
                 'source': locator, 'source_evidence': 'S1'},
                {'id': 'C02', 'verdict': 'corrected',
                 'source': 'Annual Report 1778, p. 12',
                 'source_evidence': 'S2'}])
            errs = self._errors(self._entry(
                self._binding(doc)))
            self.assertTrue(any(
                'fetch provenance' in e for e in errs),
                (locator, errs))

    def test_fabricated_source_and_pinpoint_refuse(self):
        # Batch 2 item 5: example.invalid and an invented
        # pinpoint with no matching snapshot fail.
        sources = [dict(s) for s in self.sources]
        sources[0] = dict(
            sources[0],
            locator='https://example.invalid/report')
        doc = self._doc(sources=sources, claims=[
            {'id': 'C01', 'verdict': 'supported',
             'source': 'https://example.invalid/report',
             'source_evidence': 'S1'},
            {'id': 'C02', 'verdict': 'corrected',
             'source': 'Annual Report 1778, p. 12',
             'source_evidence': 'S2'}])
        errs = self._errors(self._entry(
            self._binding(doc)))
        self.assertTrue(any('fabricated' in e
                            for e in errs), errs)
        sources = [dict(s) for s in self.sources]
        sources[1] = dict(
            sources[1],
            locator='Annual Report 1895 p. 3',
            pinpoint='the emissions table shows the '
                     'corrected total for the year')
        doc = self._doc(sources=sources, claims=[
            {'id': 'C01', 'verdict': 'supported',
             'source': 'https://www.loc.gov/item/123/',
             'source_evidence': 'S1'},
            {'id': 'C02', 'verdict': 'corrected',
             'source': 'Annual Report 1895 p. 3',
             'source_evidence': 'S2'}])
        errs = self._errors(self._entry(
            self._binding(doc)))
        self.assertTrue(any('pinpoint does not appear'
                            in e for e in errs), errs)
        sources = [dict(s) for s in self.sources]
        del sources[0]['snapshot']
        doc = self._doc(sources=sources)
        errs = self._errors(self._entry(
            self._binding(doc)))
        self.assertTrue(any('binds no snapshot' in e
                            for e in errs), errs)

    def test_free_text_exemptions_refuse(self):
        # Batch 2 item 6: "ok" exempts nothing, for
        # claims or figures; a reason code that fits
        # stands.
        doc = self._doc(
            claims=[{'id': 'C01', 'verdict': 'supported',
                     'source':
                         'https://www.loc.gov/item/123/',
                     'source_evidence': 'S1'}],
            exempted=[{'id': 'C02', 'reason': 'ok'}])
        errs = self._errors(self._entry(
            self._binding(doc)))
        self.assertTrue(any('free-text exemption' in e
                            for e in errs), errs)
        (self.packet / 'narration.txt').write_text(
            'Sixty-three million in 1778 and in 1801.\n',
            encoding='utf-8')
        doc = self._doc(figure_exemptions=[
            {'figure': '1801', 'reason': 'ok'}])
        errs = self._errors(self._entry(
            self._binding(doc)))
        self.assertTrue(any('1801' in e for e in errs),
                        errs)
        doc = self._doc(figure_exemptions=[
            {'figure': '1801', 'reason_code': 'date'}])
        self.assertEqual(self._errors(self._entry(
            self._binding(doc))), [])
        # A date code cannot exempt a money figure.
        (self.packet / 'narration.txt').write_text(
            'Seventy million in 1778.\n', encoding='utf-8')
        doc = self._doc(figure_exemptions=[
            {'figure': 'Seventy million',
             'reason_code': 'date'}])
        errs = self._errors(self._entry(
            self._binding(doc)))
        self.assertTrue(any('does not fit' in e
                            for e in errs), errs)

    def test_missing_narration_fails_closed(self):
        entry = self._entry(self._binding(self._doc()))
        entry['artifact'] = 'narration-gone.txt'
        errs = self._errors(entry)
        self.assertTrue(any('missing narration' in e
                            for e in errs), errs)


class ProductionLineChecklist(EpisodeStateFixture):
    """Production line (owner order, 2026-12-10): from
    episode 19 every stage seal refuses until its
    line_checklist items are ticked done with hash-bound
    evidence or waived on an applicable register row;
    E18 and earlier exempt. One refusal test per stage,
    plus the tick shapes."""

    def setUp(self):
        super().setUp()
        self.packet = self.dir / 'e19-fixture'
        self.packet.mkdir()
        self.state = self.packet / 'episode-state.json'
        (self.packet / 'evidence.md').write_text(
            'evidence\n', encoding='utf-8')
        self.ev_sha = hashlib.sha256(
            b'evidence\n').hexdigest()

    def _tick(self):
        return {'status': 'done',
                'evidence': {'artifact': 'evidence.md',
                             'sha256': self.ev_sha}}

    def _full(self, stage):
        entry = {'artifact': 'evidence.md',
                 'sha256': self.ev_sha,
                 'date': '2026-12-10',
                 'recorded_by': 'test',
                 'sealed_on': '2026-12-10T09:00:00+00:00'}
        checklist = typed_line_checklist(
            self.packet, stage, entry)
        self._derived_entry = entry
        return checklist

    def _errors(self, stage, checklist_marker,
                episode='e19-fixture'):
        entry = {'artifact': 'evidence.md',
                 'sha256': self.ev_sha,
                 'date': '2026-12-10',
                 'recorded_by': 'test',
                 'sealed_on': '2026-12-10T09:00:00+00:00'}
        derived = getattr(self, '_derived_entry', {})
        for key in ('demand_evidence',
                    'comparison_evidence',
                    'claim_verification', 'deliverable',
                    'factual_review', 'cold_review',
                    'checks', 'preflight', 'evidence',
                    'artifact', 'sha256'):
            if key in derived:
                entry[key] = derived[key]
        if checklist_marker is not None:
            entry['line_checklist'] = checklist_marker
        record = {'schema': E.SCHEMA, 'episode': episode,
                  'stage_rules': E.RULES_MARKER,
                  'stages': {}}
        return [e for e in E.stage_rule_errors(
            record, stage, entry, base=self.packet,
            record_path=self.state)
            if 'production line' in e]

    def test_production_line_doc_matches_code(self):
        # Batch 3: docs/PRODUCTION-LINE.md enforced
        # items are exactly the code table (25 from
        # Episode 21; 21 through E20 grandfathered); the
        # judgement items are advisory notes named
        # there, and no line receipt schema remains.
        import re
        text = (ROOT / 'docs/PRODUCTION-LINE.md') \
            .read_text(encoding='utf-8')
        doc_items = re.findall(
            r'^- \[ \] `(\w+)`', text, re.M)
        code_items = [item for stage in E.STAGES
                      for item in
                      E.LINE_CHECKLIST_ITEMS[stage]]
        self.assertEqual(doc_items, code_items)
        self.assertEqual(len(code_items), 25)
        self.assertEqual(
            set(E.LINE_EVIDENCE_SCHEMAS), set(code_items))
        for schema in ('timeledger.gate1-outlier.v1',
                       'timeledger.claim-verification.v1',
                       'timeledger.samples-completion-'
                       'manifest.v1',
                       'timeledger.owner-approval.v1',
                       'youtube_upload_record',
                       'youtube_studio_readback',
                       'LINE_SHARED_EVIDENCE'):
            self.assertIn(schema, text)
        for item in ('story_review', 'listening_check',
                     'seeding_shorts_plan'):
            self.assertIn(item, text)
            self.assertNotIn(item, code_items)
        for item in ('content_gap', 'angle_hook'):
            self.assertIn(item, code_items)
        # The deleted receipt pattern is named only as
        # deleted history, never as evidence.
        self.assertIn('former `timeledger.line-'
                      '<item>.v1` schemas are\ndeleted',
                      text)

    def test_every_stage_refuses_without_checklist(self):
        for stage in E.STAGES:
            errs = self._errors(stage, None)
            self.assertTrue(
                any('no line_checklist' in e for e in errs),
                (stage, errs))

    def test_every_stage_passes_fully_ticked(self):
        for stage in E.STAGES:
            self.assertEqual(
                self._errors(stage, self._full(stage)), [],
                stage)

    def test_motion_checklist_blocks_e21_scene_seal(self):
        # Owner 2026-12-13 deliberate violations: an E21
        # scene_sample without the motion tick refuses,
        # a tick over a decorative shotlist refuses, and
        # the fully ticked E21 checklist passes. E19
        # keeps the legacy item set.
        entry = {'artifact': 'evidence.md',
                 'sha256': self.ev_sha,
                 'date': '2026-12-10',
                 'recorded_by': 'test',
                 'sealed_on': '2026-12-10T09:00:00+00:00'}
        checklist = typed_line_checklist(
            self.packet, 'scene_sample', entry,
            episode=21)
        self._derived_entry = entry
        self.assertIn('motion_checklist', checklist)
        self.assertIn('director_pass', checklist)
        missing_dir = {k: v for k, v in checklist.items()
                       if k != 'director_pass'}
        errs = self._errors('scene_sample', missing_dir,
                            episode='e21-fixture')
        self.assertTrue(
            any('director_pass' in e for e in errs), errs)
        self.assertNotIn(
            'director_pass',
            E.line_items_for('scene_sample', 19))
        self.assertEqual(
            self._errors('scene_sample', checklist,
                         episode='e21-fixture'), [])
        missing = {k: v for k, v in checklist.items()
                   if k != 'motion_checklist'}
        errs = self._errors('scene_sample', missing,
                            episode='e21-fixture')
        self.assertTrue(
            any('motion_checklist' in e for e in errs),
            errs)
        # Decorative shotlist: 53/81 Kinetic, no motion.
        raw = (json.dumps({'episode': 'E21', 'shots': [
            {'shot_id': 'E21_%02d' % (i + 1),
             'template': 'KineticStatement'}
            for i in range(53)] + [
            {'shot_id': 'E21_%02d' % (i + 54),
             'template': 'PhotoCard'}
            for i in range(28)]}) + '\n').encode()
        (self.packet / 'shotlist.json').write_bytes(raw)
        decorative = dict(checklist)
        decorative['motion_checklist'] = {
            'status': 'done',
            'evidence': {
                'artifact': 'shotlist.json',
                'sha256': hashlib.sha256(
                    raw).hexdigest()}}
        errs = self._errors('scene_sample', decorative,
                            episode='e21-fixture')
        self.assertTrue(
            any('motion checklist' in e for e in errs),
            errs)
        self.assertNotIn(
            'motion_checklist',
            E.line_items_for('scene_sample', 19))

    def test_generic_evidence_for_all_items_refuses(self):
        # Batch C item 9: the old fixture shape — one
        # generic evidence.md ticking every item — now
        # refuses on typed schema AND same-file sharing.
        for stage in E.STAGES:
            checklist = {item: self._tick()
                         for item in
                         E.LINE_CHECKLIST_ITEMS[stage]}
            errs = self._errors(stage, checklist)
            self.assertTrue(
                any('not typed' in e
                    or 'derives from' in e
                    or 'same evidence' in e
                    for e in errs), (stage, errs))

    def test_same_file_two_items_refuses(self):
        checklist = self._full('comparison')
        checklist['title'] = dict(
            checklist['competitor_transcripts_comments'])
        errs = self._errors('comparison', checklist)
        self.assertTrue(any('same evidence' in e
                            for e in errs), errs)

    def test_same_triage_cross_stage_refuses(self):
        # Verification round-2 Batch 1: duplicate
        # evidence is packet-wide across stages — the
        # same triage file cannot tick both
        # scene_sample:factual_pass and
        # full_render:cold_review.
        scene_checklist = self._full('scene_sample')
        triage_tick = scene_checklist['factual_pass']
        full_checklist = self._full('full_render')
        full_checklist['cold_review'] = triage_tick
        entry = {'artifact': 'evidence.md',
                 'sha256': self.ev_sha,
                 'date': '2026-12-10',
                 'recorded_by': 'test',
                 'sealed_on': '2026-12-10T09:00:00+00:00',
                 'line_checklist': full_checklist}
        derived = getattr(self, '_derived_entry', {})
        for key in ('cold_review',):
            if key in derived:
                entry[key] = derived[key]
        # The cold_review binding must name the same
        # triage hash, so only the duplicate-evidence
        # rule can refuse.
        if isinstance(entry.get('cold_review'), dict):
            entry['cold_review'] = dict(
                entry['cold_review'],
                triage_sha256=triage_tick['evidence']
                ['sha256'])
        record = {'schema': E.SCHEMA,
                  'episode': 'e19-fixture',
                  'stage_rules': E.RULES_MARKER,
                  'stages': {'scene_sample': {
                      'line_checklist': scene_checklist}}}
        errs = [e for e in E.stage_rule_errors(
            record, 'full_render', entry,
            base=self.packet, record_path=self.state)
            if 'production line' in e]
        self.assertTrue(
            any('scene_sample:factual_pass' in e
                and 'full_render:cold_review' in e
                and 'same evidence' in e for e in errs),
            errs)
        self.assertEqual(E.LINE_SHARED_EVIDENCE, {})

    def test_wrong_schema_and_wrong_binding_refuse(self):
        # Batch 3: an agent-authored line receipt ticks
        # nothing — the deleted schema refuses.
        checklist = self._full('comparison')
        raw = (json.dumps({
            'schema': 'timeledger.line-title.v1',
            'episode': 19, 'date': '2026-12-10',
            'recorded_by': 'test',
            'titles': ['a', 'b', 'c']}) + '\n').encode()
        (self.packet / 'wrong-schema.json').write_bytes(raw)
        checklist['title'] = {
            'status': 'done',
            'evidence': {
                'artifact': 'wrong-schema.json',
                'sha256': hashlib.sha256(
                    raw).hexdigest()}}
        errs = self._errors('comparison', checklist)
        self.assertTrue(any('title' in e
                            for e in errs), errs)
        # Advisory judgement item as a tick refuses
        # (unknown checklist item).
        checklist = self._full('comparison')
        checklist['story_review'] = self._tick()
        errs = self._errors('comparison', checklist)
        self.assertTrue(any(
            'unknown checklist item story_review' in e
            for e in errs), errs)
        # content_gap blocks: an empty shell refuses.
        checklist = self._full('comparison')
        raw = b'# Content gap\n'
        (self.packet / 'content-gap.md').write_bytes(raw)
        checklist['content_gap'] = {
            'status': 'done',
            'evidence': {
                'artifact': 'content-gap.md',
                'sha256': hashlib.sha256(
                    raw).hexdigest()}}
        errs = self._errors('comparison', checklist)
        self.assertTrue(any(
            'content_gap' in e for e in errs), errs)
        # Owner approval without the verbatim owner
        # message refuses; wrong film hash refuses.
        checklist = self._full('final_package')
        doc = json.loads((self.packet
                          / 'line-owner-approval.json')
                         .read_text(encoding='utf-8'))
        doc['owner_message'] = ''
        raw = (json.dumps(doc) + '\n').encode()
        (self.packet / 'line-owner-approval.json') \
            .write_bytes(raw)
        checklist['owner_viewing_approval']['evidence'][
            'sha256'] = hashlib.sha256(raw).hexdigest()
        errs = self._errors('final_package', checklist)
        self.assertTrue(any('verbatim owner' in e
                            for e in errs), errs)
        checklist = self._full('final_package')
        doc = json.loads((self.packet
                          / 'line-owner-approval.json')
                         .read_text(encoding='utf-8'))
        doc['film_sha256'] = '0' * 64
        raw = (json.dumps(doc) + '\n').encode()
        (self.packet / 'line-owner-approval.json') \
            .write_bytes(raw)
        checklist['owner_viewing_approval']['evidence'][
            'sha256'] = hashlib.sha256(raw).hexdigest()
        errs = self._errors('final_package', checklist)
        self.assertTrue(any('exact film' in e
                            for e in errs), errs)

    def test_unticked_and_unknown_items_refuse(self):
        checklist = self._full('text_lock')
        del checklist['claims_verified']
        checklist['bogus'] = self._tick()
        errs = self._errors('text_lock', checklist)
        self.assertTrue(any('claims_verified is unticked'
                            in e for e in errs), errs)
        self.assertTrue(any('unknown checklist item bogus'
                            in e for e in errs), errs)

    def test_done_without_true_evidence_refuses(self):
        for evidence in (None,
                         {'artifact': 'missing.md',
                          'sha256': self.ev_sha},
                         {'artifact': 'evidence.md',
                          'sha256': '0' * 64}):
            checklist = self._full('voice')
            checklist['narration_two_part'] = {
                'status': 'done', 'evidence': evidence}
            errs = self._errors('voice', checklist)
            self.assertTrue(
                any('narration_two_part' in e for e in errs),
                (evidence, errs))

    def test_waiver_needs_applicable_register_row(self):
        checklist = self._full('topic')
        checklist['catalogue_updated'] = {
            'status': 'waived', 'register': 'W-NOPE'}
        errs = self._errors('topic', checklist)
        self.assertTrue(any('catalogue_updated' in e
                            and 'waiver' in e for e in errs),
                        errs)
        doc = json.loads(
            self.register_path.read_text(encoding='utf-8'))
        rel = self.state.resolve().relative_to(
            self.register_path.resolve().parents[1]
        ).as_posix()
        doc['exceptions'].append(register_row(
            'W-LINE', rule='LINE:topic:catalogue_updated',
            path=rel + ' (topic stage only)'))
        self.register_path.write_text(json.dumps(doc),
                                      encoding='utf-8')
        checklist['catalogue_updated'] = {
            'status': 'waived', 'register': 'W-LINE'}
        self.assertEqual(self._errors('topic', checklist),
                         [])

    def test_attestation_lines_refused_one_ruleset(self):
        # Era deletion: zero attestation rules block —
        # line-covered, advisory and machine-converted
        # attestation lines are refused if present at
        # every episode number; absence/empty passes.
        entry = {'artifact': 'evidence.md',
                 'sha256': self.ev_sha,
                 'date': '2026-12-10',
                 'recorded_by': 'test',
                 'sealed_on': '2026-12-10T09:00:00+00:00',
                 'attestations': []}
        record = {'schema': E.SCHEMA,
                  'episode': 'e19-fixture',
                  'stage_rules': E.RULES_MARKER,
                  'stages': {}}
        self.assertEqual(
            E._attestation_coverage_errors(
                record, 'topic', entry), [])
        entry['attestations'] = [
            {'rule': r, 'status': 'done'}
            for r in ('T1', 'T2', 'T5')]
        errs = E._attestation_coverage_errors(
            record, 'topic', entry)
        self.assertTrue(any('T2 is not accepted' in e
                            for e in errs), errs)
        self.assertTrue(any('T5 is not accepted' in e
                            for e in errs), errs)
        self.assertTrue(any('T1' in e
                            and 'advisory' in e
                            for e in errs), errs)
        entry.pop('attestations')
        self.assertEqual(
            E._attestation_coverage_errors(
                record, 'topic', entry), [])

    def test_line_binds_e18_numbered(self):
        errs = self._errors('text_lock', None,
                            episode='e18-fixture')
        self.assertTrue(any('production line' in e
                            for e in errs), errs)

    def test_identityless_record_fails_closed(self):
        # Family 6: identity-less entries bind the line;
        # a fully ticked checklist still passes.
        errs = self._errors('text_lock', None,
                            episode='fixture')
        self.assertTrue(any('production line' in e
                            for e in errs), errs)
        self.assertEqual(
            self._errors('text_lock',
                         self._full('text_lock'),
                         episode='fixture'), [])

    def test_identityless_pre_line_date_still_binds(self):
        entry = {'artifact': 'evidence.md',
                 'sha256': self.ev_sha,
                 'date': '2026-11-20',
                 'recorded_by': 'test'}
        record = {'schema': E.SCHEMA, 'episode': '',
                  'stage_rules': E.RULES_MARKER,
                  'stages': {}}
        errs = [e for e in E.stage_rule_errors(
            record, 'text_lock', entry, base=self.packet,
            record_path=self.state)
            if 'production line' in e]
        self.assertTrue(errs, errs)


if __name__ == '__main__':
    unittest.main()
