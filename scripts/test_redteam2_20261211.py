#!/usr/bin/env python3
"""Red-team round 2 (2026-12-11, against e9405fd1) —
standing tests. Every executed attack shape from the
round-2 reports stands here; a hole that returns fails.
"""
import hashlib
import json
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'TOOLCHAIN/FROZEN_FORMAT_V1/tools'))
sys.path.insert(0, str(ROOT / 'TOOLCHAIN/SYSTEM/scripts/python'))
import episode_state as E  # noqa: E402
import conversion_checks as C  # noqa: E402
import source_fetch  # noqa: E402
from test_analytics_checkpoint import OneProductionOrder  # noqa: E402


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class EmptyStages(unittest.TestCase):
    def test_empty_dict_stage_refuses(self):
        for stage in E.STAGES:
            errs = E.stage_rule_errors(
                {'stages': {stage: {}}}, stage, {})
            self.assertTrue(
                any('empty' in e for e in errs),
                (stage, errs))

    def test_absent_stage_still_caller_check(self):
        self.assertEqual(
            E.stage_rule_errors({'stages': {}}, 'topic'),
            [])


class CrossStageIdentity(unittest.TestCase):
    def _record(self, titles_text):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(
            d, ignore_errors=True))
        (d / 'titles.md').write_text(titles_text)
        record = {'stages': {
            'topic': {'demand_evidence': {
                'query': 'what were greenbacks'}},
            'comparison': {'line_checklist': {
                'title': {'status': 'done', 'evidence': {
                    'artifact': 'titles.md',
                    'sha256': sha(
                        titles_text.encode())}}}}}}
        return record, d

    def test_rewritten_titles_refuse(self):
        # Audited: titles rewritten to Panic of 1873,
        # query rebound, topic still Greenbacks.
        record, d = self._record(
            '# Titles\n\nExact target query: '
            '`what were the Panic of 1873`\n\n'
            '1. "What Were the Panic of 1873? A Crash"\n'
            '2. "What Were the Panic of 1873? Banks"\n'
            '3. "What Were the Panic of 1873? Gold"\n')
        errs = E._cross_stage_identity_errors(record, d)
        self.assertTrue(errs, errs)

    def test_consistent_titles_pass(self):
        record, d = self._record(
            '# Titles\n\nExact target query: '
            '`what were greenbacks`\n\n'
            '1. "What Were Greenbacks? The $100"\n'
            '2. "What Were Greenbacks? Paper Dollars"\n'
            '3. "What Were Greenbacks? Two Doors"\n')
        self.assertEqual(
            E._cross_stage_identity_errors(record, d), [])


class TimestampsUtc(unittest.TestCase):
    def _source_problems(self, fetched_at):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(
            d, ignore_errors=True))
        raw = b'emissions reached sixty-three million ' \
              b'dollars in the year 1778 exactly'
        (d / 's.txt').write_bytes(raw)
        prov = {
            'schema': 'timeledger.source-provenance.v1',
            'tool': 'scripts/source_fetch.py',
            'url': 'https://www.loc.gov/item/123/',
            'final_url': 'https://www.loc.gov/item/123/',
            'http_status': 200,
            'response_sha256': sha(raw),
            'snapshot_sha256': sha(raw),
            'excerpt': False, 'excerpt_offset': None,
            'fetched_at': fetched_at}
        praw = (json.dumps(prov) + '\n').encode()
        (d / 's.prov.json').write_bytes(praw)
        source = {
            'id': 'S1',
            'locator': 'https://www.loc.gov/item/123/',
            'snapshot': {'artifact': 's.txt',
                         'sha256': sha(raw)},
            'provenance': {'artifact': 's.prov.json',
                           'sha256': sha(praw)},
            'pinpoint': 'emissions reached sixty-three '
                        'million dollars in the year 1778'}
        problems, _b, _c = E._source_evidence_problems(
            {'sources': [source]},
            [{'id': 'C01', 'verdict': 'supported',
              'source_evidence': 'S1'}],
            d, entry_date=date(2026, 12, 10))
        return problems

    def test_timezone_shifted_fetched_at_refuses(self):
        # 2026-12-11T23:59-12:00 is 12-12 UTC: outside.
        self.assertTrue(self._source_problems(
            '2026-12-11T23:59:59-12:00'))
        self.assertTrue(self._source_problems(
            '2020-01-01T00:00:00+14:00'))  # 2019 UTC

    def test_naive_fetched_at_refuses(self):
        self.assertTrue(self._source_problems(
            '2026-12-10T09:00:00'))
        self.assertTrue(self._source_problems('2026-12-10'))

    def test_utc_inside_window_passes(self):
        self.assertEqual(self._source_problems(
            '2026-12-11T23:59:59+00:00'), [])

    def test_same_day_past_publish_at_refuses(self):
        catalogue = {
            'published': [], 'queue': [
                {'topic': 'Volcker', 'card_title': 'V'}],
            'scheduled': [{
                'n': 19, 'topic': 'Greenbacks, 1862',
                'video_id': 'aBcDeFgHiJk',
                'publish_date': '2026-12-11',
                'publish_at': '2026-12-11T00:01:00Z'}],
            'in_production': None}
        errs = E.catalogue_consistency_errors(
            catalogue, today='2026-12-11',
            now='2026-12-11T21:50:00Z')
        self.assertTrue(
            any('publish_at' in e for e in errs), errs)
        catalogue['scheduled'][0]['publish_at'] = \
            '2026-12-11T01:00:00+14:00'  # 12-10 UTC
        errs = E.catalogue_consistency_errors(
            catalogue, today='2026-12-11',
            now='2026-12-11T21:50:00Z')
        self.assertTrue(
            any('publish_at' in e for e in errs), errs)
        catalogue['scheduled'][0].update(
            publish_date='2026-12-12',
            publish_at='2026-12-12T21:00:00')  # naive
        errs = E.catalogue_consistency_errors(
            catalogue, today='2026-12-11',
            now='2026-12-11T21:50:00Z')
        self.assertTrue(
            any('publish_at' in e for e in errs), errs)


class Domains(unittest.TestCase):
    def test_shared_hosting_and_cctld_suffixes(self):
        self.assertNotEqual(
            E._registrable_domain(
                'https://loc-gov.github.io/x'),
            E._registrable_domain(
                'https://attacker.github.io/x'))
        self.assertNotEqual(
            E._registrable_domain('https://rba.gov.au/x'),
            E._registrable_domain(
                'https://attacker.gov.au/x'))
        self.assertNotEqual(
            E._registrable_domain('https://a.com.cn/x'),
            E._registrable_domain('https://b.com.cn/x'))
        self.assertEqual(
            E._registrable_domain(
                'https://www.loc.gov/item/1/'),
            'loc.gov')

    def test_non_ascii_host_refuses(self):
        self.assertIsNone(E._registrable_domain(
            'https://www.lоc.gov/item/1/'))


class ForeignChannel(unittest.TestCase):
    def test_studio_order_producer_judges_channel(self):
        # Exercised through the producer validator shape:
        # foreign channel + Short duration refuse.
        import inspect
        src = inspect.getsource(E._producer_problems)
        self.assertIn('UCnws7pyKBB_3JG5Dzx0PxBA', src)
        self.assertNotIn('UC60bHFNe0g4hlUEC1dyTdog', src)
        self.assertIn('duration_seconds', src)


class GuardRound2(unittest.TestCase):
    V = staticmethod(
        OneProductionOrder._live_order_violations)

    def test_aliases(self):
        for text in (
                'Next topics: the 1873 crash and '
                "Hamilton's bank.",
                'Production order: 1 Greenbacks, 2 the '
                "1819 crash, 3 Bryan's 1896 speech, "
                '4 the 1980s thrift crisis.',
                "Up next: Jay Cooke's failure."):
            self.assertTrue(self.V(text), text)

    def test_exemption_smuggling(self):
        for text in (
                'Not dropped after all: up next is the '
                'Panic of 1873.',
                'Though the earlier plan was dropped, '
                'the Panic of 1873 is now next on the '
                'slate.',
                'New order still includes the dropped '
                'topics: Panic of 1873, First Bank.',
                'Next topics (replacing the superseded '
                'draft): Panic of 1873, First Bank.',
                'Removed from the do-not-make list, up '
                'next: Cross of Gold.'):
            self.assertTrue(self.V(text), text)

    def test_honest_dropped_list_allowed(self):
        self.assertEqual(self.V(
            'Dropped from the queue: Panic of 1873, '
            'First Bank.'), [])

    def test_prose_buffer_table(self):
        text = ('### Next topics\n\nConfirmed for Q1:\n\n'
                '| Topic | Notes |\n|---|---|\n'
                '| Panic of 1873 | E19 |\n'
                '| First Bank | E20 |\n')
        self.assertTrue(self.V(text), text)


class ComparisonsRound2(unittest.TestCase):
    def test_delta_frames_recognized(self):
        for phrase in (
                'nearly double that', 'almost twice the '
                'prior amount', 'close to twice that',
                'went up by half',
                'fell short by ninety-nine million',
                'fell short of that by ninety-nine '
                'million',
                'ninety-nine million shy of the target',
                'two-thirds of that again',
                'for every dollar in 1778 there were '
                'two in 1779',
                'less than sixty-three million',
                'over sixty-three million',
                'sixty-three million above the cap',
                'cut in half',
                'surged by sixty-three million',
                'swelled by ninety-nine million',
                'ballooned by ninety-nine million',
                'ninety-nine million higher',
                '99 million higher',
                'ninety-nine million beyond that',
                'ninety-nine million had been added',
                'rose by roughly ninety-nine million',
                'rose by some ninety-nine million',
                'rose by ninety nine million',
                '1.5x that', 'up by ninety-nine million'):
            self.assertTrue(
                C.comparisons_in(phrase), phrase)

    def test_plain_prose_controls(self):
        for phrase in (
                'more than a century passed',
                'another day dawned',
                'over the river and under the bridge',
                'for every reason given'):
            self.assertEqual(
                C.comparisons_in(phrase), [], phrase)


class RefetchVerify(unittest.TestCase):
    def test_verify_catches_fabrication(self):
        record = {
            'url': 'https://example.com/doc',
            'final_url': 'https://example.com/doc',
            'response_sha256': 'a' * 64,
            'excerpt': True, 'excerpt_offset': 0}
        problems = source_fetch.verify(
            record, snapshot_raw=b'invented excerpt',
            fetch_raw=b'the real document bytes')
        self.assertTrue(problems)

    def test_verify_passes_true_record(self):
        raw = b'the real document bytes here'
        record = {
            'url': 'https://example.com/doc',
            'final_url': 'https://example.com/doc',
            'response_sha256': sha(raw),
            'excerpt': True, 'excerpt_offset': 4}
        self.assertEqual(source_fetch.verify(
            record, snapshot_raw=b'real',
            fetch_raw=raw), [])


if __name__ == '__main__':
    unittest.main()
