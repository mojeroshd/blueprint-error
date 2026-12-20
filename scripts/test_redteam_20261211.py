#!/usr/bin/env python3
"""Red-team round 2026-12-11 — standing tests.

Every executed attack from the five red-team reports against
main 2d8a1a6 (plus the second report: excerpt binding, full
stage rules at closure, guard 11/11, extra comparisons)
stands here with its exact audited fixture shape. A hole
that returns fails this suite.
"""
import hashlib
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'TOOLCHAIN/FROZEN_FORMAT_V1/tools'))
# Native core last-inserted = first found: scripts/ also
# holds an episode_state.py CLI wrapper that must not
# shadow it.
sys.path.insert(0, str(ROOT / 'TOOLCHAIN/SYSTEM/scripts/python'))
import episode_state as E  # noqa: E402
import conversion_checks as C  # noqa: E402
import source_fetch  # noqa: E402
from test_analytics_checkpoint import OneProductionOrder  # noqa: E402


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class ProvenanceAttacks(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(
            self.dir, ignore_errors=True))

    def _source(self, sid, text, prov_over=None, locator=None,
                prov_name=None):
        raw = text.encode()
        name = sid.lower() + '.txt'
        (self.dir / name).write_bytes(raw)
        prov = {
            'schema': 'timeledger.source-provenance.v1',
            'tool': 'scripts/source_fetch.py',
            'url': locator or 'https://www.loc.gov/item/123/',
            'final_url': locator
            or 'https://www.loc.gov/item/123/',
            'http_status': 200,
            'response_sha256': sha(raw),
            'snapshot_sha256': sha(raw),
            'excerpt': False, 'excerpt_offset': None,
            'fetched_at': '2026-12-10T09:00:00+00:00'}
        prov.update(prov_over or {})
        praw = (json.dumps(prov) + '\n').encode()
        pname = prov_name or (name + '.provenance.json')
        (self.dir / pname).write_bytes(praw)
        return {
            'id': sid,
            'locator': locator
            or 'https://www.loc.gov/item/123/',
            'snapshot': {'artifact': name, 'sha256': sha(raw)},
            'provenance': {'artifact': pname,
                           'sha256': sha(praw)},
            'pinpoint': 'emissions reached sixty-three '
                        'million dollars in the year 1778'}

    def _problems(self, sources):
        doc = {'sources': sources}
        claims = [{'id': 'C%02d' % i, 'verdict': 'supported',
                   'source_evidence': s['id']}
                  for i, s in enumerate(sources, 1)]
        problems, _by, _cs = E._source_evidence_problems(
            doc, claims, self.dir,
            entry_date=date(2026, 12, 10))
        return problems

    TEXT = ('The emissions reached sixty-three million '
            'dollars in the year 1778, as recorded.\n')

    def test_clean_source_passes(self):
        self.assertEqual(
            self._problems([self._source('S1', self.TEXT)]),
            [])

    def test_cross_domain_final_url_refuses(self):
        for final in (
                'https://evil-capture.example.net/landing',
                'https://attacker-controlled-mirror.net/'
                'spoofed-doc'):
            src = self._source('S1', self.TEXT,
                               {'final_url': final})
            probs = self._problems([src])
            self.assertTrue(any('final_url' in p
                                for p in probs), (final, probs))

    def test_fetched_at_window_refuses(self):
        for fetched in ('2099-01-01T00:00:00+00:00',
                        '2099-12-31T23:59:59+00:00',
                        '1700-01-01T00:00:00+00:00',
                        '1900-01-01T00:00:00+00:00',
                        '1990-01-01T00:00:00+00:00'):
            src = self._source('S1', self.TEXT,
                               {'fetched_at': fetched})
            probs = self._problems([src])
            self.assertTrue(any('fetched_at' in p
                                for p in probs),
                            (fetched, probs))

    def test_rewritten_snapshot_under_real_fetch_refuses(self):
        # Snapshot + provenance snapshot_sha rewritten
        # together, real url/response kept, not an excerpt.
        src = self._source('S1', self.TEXT, {
            'response_sha256': 'a' * 64})
        probs = self._problems([src])
        self.assertTrue(any('not an excerpt' in p
                            for p in probs), probs)

    def test_excerpt_without_offset_refuses(self):
        src = self._source('S1', self.TEXT, {
            'excerpt': True, 'excerpt_offset': None,
            'response_sha256': 'b' * 64})
        probs = self._problems([src])
        self.assertTrue(any('excerpt_offset' in p
                            for p in probs), probs)

    def test_missing_excerpt_flag_refuses(self):
        src = self._source('S1', self.TEXT)
        prov_path = self.dir / src['provenance']['artifact']
        prov = json.loads(prov_path.read_text())
        del prov['excerpt']
        praw = (json.dumps(prov) + '\n').encode()
        prov_path.write_bytes(praw)
        src['provenance']['sha256'] = sha(praw)
        probs = self._problems([src])
        self.assertTrue(any('excerpt flag' in p
                            for p in probs), probs)

    def test_replay_same_response_different_url_refuses(self):
        s1 = self._source('S1', self.TEXT)
        other = 'https://www.govinfo.gov/other.pdf'
        s2 = self._source(
            'S2', self.TEXT + 'Second row.\n',
            {'url': other, 'final_url': other,
             'response_sha256': sha(self.TEXT.encode()),
             'excerpt': True, 'excerpt_offset': 0},
            locator=other)
        probs = self._problems([s1, s2])
        self.assertTrue(any('same fetched response' in p
                            for p in probs), probs)

    def test_same_document_same_url_rows_pass(self):
        # One statute PDF cited for two claims: same url +
        # response, distinct excerpt rows — legitimate.
        s1 = self._source('S1', self.TEXT, {
            'excerpt': True, 'excerpt_offset': 0,
            'response_sha256': 'c' * 64})
        s2 = self._source('S2', self.TEXT + 'More.\n', {
            'excerpt': True, 'excerpt_offset': 10,
            'response_sha256': 'c' * 64})
        self.assertEqual(self._problems([s1, s2]), [])

    def test_shared_provenance_artifact_refuses(self):
        s1 = self._source('S1', self.TEXT)
        s2 = self._source('S2', self.TEXT,
                          prov_name=s1['provenance']['artifact'])
        probs = self._problems([s1, s2])
        self.assertTrue(any('same provenance artifact' in p
                            for p in probs), probs)

    def test_source_fetch_excerpt_must_occur_in_response(self):
        excerpt = self.dir / 'excerpt.txt'
        excerpt.write_bytes(b'invented excerpt text')
        real = self.dir / 'real.txt'
        real.write_bytes(b'real response body here')

        class Resp:
            status = 200

            def read(self):
                return b'real response body here'

            def geturl(self):
                return 'https://www.loc.gov/item/123/'

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        orig = source_fetch.urllib.request.urlopen
        source_fetch.urllib.request.urlopen = \
            lambda req, timeout=None: Resp()
        self.addCleanup(
            setattr, source_fetch.urllib.request,
            'urlopen', orig)
        with self.assertRaisesRegex(
                ValueError, 'does not occur verbatim'):
            source_fetch.fetch(
                'https://www.loc.gov/item/123/',
                excerpt=str(excerpt))
        record = source_fetch.fetch(
            'https://www.loc.gov/item/123/',
            excerpt=str(real))
        self.assertTrue(record['excerpt'])
        self.assertEqual(record['excerpt_offset'], 0)


class ClosureAttacks(unittest.TestCase):
    def _root(self, catalogue, final_checklist=None):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(
            root, ignore_errors=True))
        dst = root / 'docs/ledger/task/e19-fake'
        dst.mkdir(parents=True)
        (dst / 'dummy.json').write_text('{}')
        stages = {s: {'artifact': 'dummy.json',
                      'sha256': sha(b'{}'),
                      'date': '2026-12-11'}
                  for s in E.STAGES}
        if final_checklist is not None:
            stages['final_package']['line_checklist'] = \
                final_checklist
        record = {'schema': E.SCHEMA, 'episode': 'e19-fake',
                  'stages': stages}
        record['state_sha256'] = E._seal(record)
        (dst / 'episode-state.json').write_text(
            json.dumps(record))
        (root / 'docs/series-catalogue.json').write_text(
            json.dumps(catalogue))
        return root

    ROW = 'docs/ledger/task/e19-fake/episode-state.json'

    def _errors(self, catalogue, **kw):
        root = self._root(catalogue, **kw)
        return E.closed_packet_proof_errors(
            [self.ROW], root=root, today='2026-12-11')

    def test_other_episode_video_id_refuses(self):
        errs = self._errors({
            'published': [{'n': 1, 'topic': 'Crash',
                           'video_id': 'QAsjhzQA2xg'}],
            'scheduled': [{'n': 19, 'topic': 'Greenbacks',
                           'video_id': 'QAsjhzQA2xg',
                           'publish_date': '2026-12-19',
                           'publish_at':
                           '2026-12-19T21:00:00Z'}]})
        self.assertTrue(any('claimed by both' in e
                            for e in errs), errs)

    def test_two_scheduled_share_video_id_refuses(self):
        errs = self._errors({'published': [], 'scheduled': [
            {'n': 18, 'topic': 'A', 'video_id': 'RkHlOVcKutA',
             'publish_date': '2026-12-19',
             'publish_at': '2026-12-19T21:00:00Z'},
            {'n': 19, 'topic': 'B', 'video_id': 'RkHlOVcKutA',
             'publish_date': '2026-12-22',
             'publish_at': '2026-12-22T21:00:00Z'}]})
        self.assertTrue(any('claimed by both' in e
                            for e in errs), errs)

    def test_shorts_url_and_any_string_id_refuse(self):
        for vid in ('https://www.youtube.com/shorts/'
                    'aBcDeFgHiJk', 'aBcDeFgHiJkX', 'short'):
            errs = self._errors({
                'published': [], 'scheduled': [
                    {'n': 19, 'topic': 'B', 'video_id': vid,
                     'publish_date': '2026-12-19',
                     'publish_at': '2026-12-19T21:00:00Z'}]})
            self.assertTrue(any('11-character' in e
                                for e in errs), (vid, errs))

    def test_past_and_mismatched_publish_at_refuse(self):
        for publish_at, publish_date in (
                ('2020-01-01T21:00:00Z', '2026-12-20'),
                ('2020-01-01T00:00:00Z', '2020-01-01'),
                ('not-a-time', '2026-12-19')):
            errs = self._errors({
                'published': [], 'scheduled': [
                    {'n': 19, 'topic': 'B',
                     'video_id': 'dQw4w9WgXcQ',
                     'publish_date': publish_date,
                     'publish_at': publish_at}]})
            self.assertTrue(any('publish_at' in e
                                for e in errs),
                            (publish_at, errs))

    def test_waived_final_package_never_closes(self):
        errs = self._errors(
            {'published': [], 'scheduled': [
                {'n': 19, 'topic': 'B',
                 'video_id': 'dQw4w9WgXcQ',
                 'publish_date': '2026-12-19',
                 'publish_at': '2026-12-19T21:00:00Z'}]},
            final_checklist={
                'publish_scheduled': {
                    'status': 'waived', 'register': 'W99'}})
        self.assertTrue(any('waived' in e and 'closure' in e
                            for e in errs), errs)

    def test_dummy_stages_fail_full_stage_rules(self):
        errs = self._errors({'published': [], 'scheduled': [
            {'n': 19, 'topic': 'B', 'video_id': 'dQw4w9WgXcQ',
             'publish_date': '2026-12-19',
             'publish_at': '2026-12-19T21:00:00Z'}]})
        # Six-gate (2026-12-19): dummy stages carrying core
        # evidence duties (claim X8, alignment, licence
        # line item, cold/factual review) still fail
        # closure; topic/comparison evidence is bookkeeping
        # — reported advisory at the seal, never a closure
        # refusal — so no closure error names those stages.
        for stage in E.STAGES:
            named = any(('stage ' + stage) in e
                        for e in errs)
            if stage in ('topic', 'comparison'):
                self.assertFalse(named, (stage, errs))
            else:
                self.assertTrue(named, (stage, errs))

    def test_catalogue_consistency_attacks(self):
        base = {
            'published': [{'n': 1, 'topic': 'Crash',
                           'video_id': 'QAsjhzQA2xg'}],
            'scheduled': [
                {'n': 2, 'topic': 'A',
                 'video_id': 'RkHlOVcKutA',
                 'publish_date': '2026-12-19',
                 'publish_at': '2026-12-19T21:00:00Z'},
                {'n': 3, 'topic': 'B',
                 'video_id': 'RkHlOVcKutA',
                 'publish_date': '2026-12-22',
                 'publish_at': '2020-01-01T21:00:00Z'}],
            'queue': [{'topic': 'Next',
                       'card_title': 'NEXT'}],
            'in_production': None, 'updated': '2026-12-11'}
        errs = E.catalogue_consistency_errors(
            base, today='2026-12-11')
        self.assertTrue(any('one video cannot' in e
                            for e in errs), errs)
        self.assertTrue(any('publish_at' in e
                            for e in errs), errs)


class DemandAttacks(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(
            self.dir, ignore_errors=True))

    def _evidence(self, mutate=None):
        docs = {
            'autocomplete': {
                'schema': 'timeledger.gate1-autocomplete.v1',
                'date': '2026-12-10', 'query': 'what were',
                'suggestions': ['what were greenbacks']},
            'trends': {
                'schema': 'timeledger.gate1-trends.v1',
                'date': '2026-12-10',
                'query': 'what were greenbacks',
                'direction': 'flat', 'values': [10, 12]},
            'outlier': {
                'schema': 'timeledger.gate1-outlier.v1',
                'date': '2026-12-10',
                'query': 'what were greenbacks',
                'videos': [{'video_id':'x','title':'greenbacks history','views':500000,'subscribers':10000,'views_per_subscriber':50.0}], 'small_channel_outliers': []},
        }
        for kind, doc in docs.items():
            inputs = {'query': doc['query']}
            doc['producer'] = {
                'tool': 'scripts/gate1_' + kind + '.py',
                'version': '1', 'inputs': inputs,
                'inputs_sha256': sha(json.dumps(
                    inputs, sort_keys=True).encode()),
                'payload_sha256': sha(json.dumps(
                    doc, sort_keys=True).encode()),
                'produced_at': '2026-12-10T09:00:00Z'}
        if mutate:
            mutate(docs)
        evidence = {'query': 'what were greenbacks'}
        for kind, doc in docs.items():
            raw = (json.dumps(doc) + '\n').encode()
            (self.dir / (kind + '.json')).write_bytes(raw)
            evidence[kind] = {'artifact': kind + '.json',
                              'sha256': sha(raw)}
        return evidence

    def _errors(self, evidence):
        entry = {'date': '2026-12-10',
                 'demand_evidence': evidence}
        return E._demand_evidence_errors(
            entry, base=self.dir,
            record_path=self.dir / 'episode-state.json')

    def test_complete_demand_passes(self):
        self.assertEqual(self._errors(self._evidence()), [])

    def test_copied_producer_invented_items_refuses(self):
        def mutate(docs):
            docs['autocomplete']['suggestions'] = [
                'invented demand: guaranteed viral bank '
                'panic', 'what were greenbacks']
            docs['trends']['values'] = [999, 999]
            docs['outlier']['videos'] = [
                {'video_id': 'invented'}]
        errs = self._errors(self._evidence(mutate))
        self.assertTrue(any('payload_sha256' in e
                            for e in errs), errs)

    def test_stem_reuse_for_other_query_refuses(self):
        evidence = self._evidence()
        evidence['query'] = 'what were wildcat banks'
        errs = self._errors(evidence)
        self.assertTrue(any('exact target query' in e
                            for e in errs), errs)


class GuardAttacks(unittest.TestCase):
    AUDITED = (
        'Queue for the next release: the 1873 panic is '
        'back on the slate.',
        'Next topics: the silver crash and the 1819 '
        'credit collapse.',
        'Running order from E19 onward: Greenbacks, '
        'Panic of 1873, First Bank.',
        'The closing slate must name Panic of 1873.',
        'The closing card promises the First Bank story '
        'next Thursday.',
        'Our final screen teases the 1873 depression in '
        'the next film.',
        'Closing card NEXT titles from E19 on must follow '
        'this sequence: Panic of 1873, First Bank, '
        'Panic of 1819, Cross of Gold, S&L crisis.',
        'Upcoming episode slate after E18: Panic of 1873, '
        'First Bank, Panic of 1819, Cross of Gold, '
        'S&L crisis.',
        'Next topics (historical American panics): '
        'Panic of 1873, First Bank, Panic of 1819, '
        'Cross of Gold, S&L crisis.',
        'The next topic queue: Long Depression, the 1819 '
        'credit contraction, and Silverites\' 1896 '
        'campaign.',
        'Production order for the queue: Greenbacks, '
        'Savings and Loan, S&L meltdown, 1st Bank.',
        'Next topics after E18: 1873 Panic (Jay Cooke '
        'crash), Hamilton\'s 1791 Bank of the United '
        'States, the 1819 Panic, Bryan\'s 1896 Free '
        'Silver speech, and the Savings and Loan '
        'collapse.',
        'Lineup: Greenbacks, Cross-of-Gold, S&L.',
        'Up next: the 1873 panic.',
        'Production schedule: Panic of 1819 follows '
        'Greenbacks.',
        'End card lists Panic of 1873.',
        # Table / list after a blank line under a
        # trigger heading.
        '### Next topics\n\n'
        '| 1 | Panic of 1873 |\n| 2 | First Bank |',
        'Production order after E18:\n\n'
        '1. Panic of 1873\n2. First Bank\n'
        '3. Panic of 1819',
        # Bare ranked list, no trigger words.
        '1. Greenbacks\n2. Volcker Shock\n'
        '3. Panic of 1819\n4. Cross of Gold',
        # Alias-only table with a slate header.
        '| Rank | Editorial slate |\n|---:|---|\n'
        '| 1 | Greenbacks |\n| 2 | Panic of 1873 |\n'
        '| 3 | First Bank |',
        # Exemption smuggled after the topics.
        'Next topics: Panic of 1873, First Bank — '
        'dropped topics are listed elsewhere.',
    )

    def test_every_audited_shape_fails_the_guard(self):
        for text in self.AUDITED:
            self.assertTrue(
                OneProductionOrder._live_order_violations(
                    text), text)

    def test_marked_dropped_stays_allowed(self):
        for text in (
                'Dropped from the queue: Panic of 1873, '
                'First Bank.',
                'Dropped for no proven audience: Panic of '
                '1873; First Bank; S&L crisis.'):
            self.assertEqual(
                OneProductionOrder._live_order_violations(
                    text), [], text)


class ComparisonAttacks(unittest.TestCase):
    PHRASES = (
        'Half again as much in 1779.',
        'A third more in 1779.',
        'A quarter more in 1779.',
        'Then rose by ninety-nine million in 1779.',
        'It increased by 99 million dollars.',
        'Sixty-three million dollars more in 1778.',
        'More than sixty-three million in 1778.',
        'Quadrupled in 1779.',
        'Three times larger in 1779.',
        'It was one-third larger than the prior issue.',
        'It was fifty percent higher than before.',
        'Another ninety-nine million in 1779.',
        'An extra ninety-nine million in 1779.',
        'It grew fivefold in 1779.',
        'Ninety-nine million on top of that in 1779.',
        'Ninety-nine million more in 1779.',
        'Twice as much in 1779.',
    )

    def test_every_audited_phrase_is_recognized(self):
        for phrase in self.PHRASES:
            self.assertTrue(C.comparisons_in(phrase), phrase)

    def test_unaccounted_comparison_fails_x3(self):
        for phrase in self.PHRASES:
            state, findings = C.x3_narration_numbers(
                phrase, [63_000_000.0, 99_000_000.0],
                comparisons=[])
            self.assertEqual(state, 'FAIL', (phrase, findings))

    def test_plain_prose_not_flagged(self):
        for phrase in ('More than a century later.',
                       'Another day passed.',
                       'The bank opened in 1791.'):
            self.assertEqual(C.comparisons_in(phrase), [],
                             phrase)


if __name__ == '__main__':
    unittest.main()
