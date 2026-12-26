#!/usr/bin/env python3
"""Standing tests: red-team simplification fixes
(2026-12-11). Every proven attack becomes a test."""
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'TOOLCHAIN/SYSTEM/scripts/python'))
sys.path.insert(0, str(ROOT / 'scripts'))
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location(
    'episode_state_core',
    ROOT / 'TOOLCHAIN/SYSTEM/scripts/python/episode_state.py')
E = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(E)
import thumbnail_contract as TC


def png(w, h, color=(200, 30, 30)):
    from PIL import Image
    buf = io.BytesIO()
    Image.new('RGB', (w, h), color).save(buf, 'PNG')
    return buf.getvalue()


def _previews(raw):
    """Real previews when the image decodes; an undecodable
    image (the refusal under test is its contract) gets
    well-formed records so the proof shape is not the refusal."""
    import tempfile
    import thumbnail_contract as _tc
    try:
        return _tc.write_mobile_previews(raw, tempfile.mkdtemp(), 't')
    except (OSError, ValueError):
        return {k: {'file': 't-preview-%s.png' % k, 'sha256': '0' * 64}
                for k in ('320x180', '160x90')}



def proof_for(raw, name='t.png'):
    # Blueprint Error (2026-12-24): the thumbnail proof
    # binds every episode (E1 on), so the seal judges the
    # image next to a proof record bound to its bytes; the
    # image contract below is what must refuse.
    import hashlib
    return json.dumps({
        'schema': TC.PROOF_SCHEMA,
        'producer': 'thumbnail_contract.py proof',
        'image_file': name,
        'image_sha256': hashlib.sha256(raw).hexdigest(),
        'width': 1280, 'height': 720, 'bytes': len(raw),
        'prompt': 'YouTube Thumbnail, gold coins falling',
        'title': 'Challenger: The Call That Overruled the Engineers',
        'thumbnail_text': '73 SECONDS',
        # Phase 2B: the real 320x180/160x90 previews are recorded.
        'mobile_previews': _previews(raw)}).encode()


class ThumbnailSeal(unittest.TestCase):
    def seal(self, raw, name='t.png'):
        problems = E._producer_problems(
            'thumbnail', [(name, raw),
                          ('t-proof.json', proof_for(raw, name))],
            {}, None, 19, {})
        # The refusal under test is the image contract,
        # never a missing/extra proof file.
        self.assertFalse(any('evidence file(s)' in p
                             for p in problems), problems)
        return problems

    def test_good_passes(self):
        self.assertEqual(self.seal(png(1280, 720)), [])

    def test_image_without_proof_refuses_at_e19(self):
        # No era: E19 needs the proof record too.
        problems = E._producer_problems(
            'thumbnail', [('t.png', png(1280, 720))], {},
            None, 19, {})
        self.assertTrue(any('not 2' in p for p in problems),
                        problems)

    def test_square_refuses(self):
        self.assertTrue(self.seal(png(1280, 1280)))

    def test_oversize_refuses(self):
        import os
        from PIL import Image
        buf = io.BytesIO()
        Image.frombytes('RGB', (1920, 1080),
                        os.urandom(1920 * 1080 * 3)
                        ).save(buf, 'PNG')
        self.assertGreater(len(buf.getvalue()), 2_000_000)
        self.assertTrue(self.seal(buf.getvalue()))

    def test_truncated_jpeg_refuses(self):
        from PIL import Image
        buf = io.BytesIO()
        Image.new('RGB', (1280, 720), (10, 200, 90)
                  ).save(buf, 'JPEG', quality=95)
        self.assertTrue(self.seal(buf.getvalue()[:700],
                                  't.jpg'))
        self.assertTrue(TC.validate_thumbnail_bytes(
            't.jpg', buf.getvalue()[:700]))


class TitleSeal(unittest.TestCase):
    def seal(self, text):
        return E._producer_problems(
            'title', [('titles.md', text.encode())],
            {}, None, 19, {})

    def test_one_passes(self):
        self.assertEqual(
            self.seal('1. "What Were Greenbacks?"\n'), [])

    def test_duplicate_lines_refuse(self):
        self.assertTrue(self.seal(
            '1. "Same"\n2. "Same"\n'))

    def test_long_refuses(self):
        self.assertTrue(self.seal(
            '1. "' + 'x' * 150 + '"\n'))


class ContentItems(unittest.TestCase):
    def seal(self, item, name, text):
        return E._producer_problems(
            item, [(name, text.encode())], {}, None, 19, {})

    def test_gap_shell_refuses(self):
        self.assertTrue(self.seal(
            'content_gap', 'content-gap.md',
            '| covered | missed | angle |\n'
            '|---|---|---|\n| | | |\n| | | |\n'))

    def test_gap_real_passes(self):
        self.assertEqual(self.seal(
            'content_gap', 'content-gap.md',
            '| covered | missed | angle |\n'
            '|---|---|---|\n'
            '| dates | who paid | follow the $100 |\n'
            '| battles | wage loss | incidence |\n'), [])

    def test_hook_shell_refuses(self):
        self.assertTrue(self.seal(
            'angle_hook', 'angle-hook.md',
            'Angle:\nHook:\n' + '.' * 80))

    def test_hook_real_passes(self):
        self.assertEqual(self.seal(
            'angle_hook', 'angle-hook.md',
            'Angle: follow $100 through four hands\n'
            'Hook: who paid for the other sixty-five?\n'),
            [])


class ClosedPruned(unittest.TestCase):
    def test_e19_pruned_refuses(self):
        rows = [{'record': 'docs/ledger/task/e19-x/'
                           'episode-state.json',
                 'summary': 'docs/ledger/closed/e19.json',
                 'summary_sha256': '0' * 64}]
        cat = {'published': [], 'scheduled': [
            {'n': 19, 'video_id': 'ABCDEFGHIJK',
             'publish_at': '2999-01-01T00:00:00Z',
             'publish_date': '2999-01-01'}]}
        errs = E.closed_packet_proof_errors(
            rows, root=ROOT, catalogue=cat)
        self.assertTrue(any('pruned' in e for e in errs))


class DemandComputed(unittest.TestCase):
    def test_declared_ratio_not_trusted(self):
        # Direct floor logic via a forged entry is covered
        # by test_episode_state demand fixtures; here the
        # computed-ratio invariant is pinned by source.
        src = (ROOT / 'TOOLCHAIN/SYSTEM/scripts/python'
               / 'episode_state.py').read_text()
        self.assertIn('v / s >= 3', src)
        self.assertNotIn(
            "(r.get('views_per_subscriber') or 0) >= 3",
            src)


class MakeShortProbe(unittest.TestCase):
    def test_probe_refuses_missing(self):
        import make_short
        self.assertTrue(make_short.probe_short(
            '/nonexistent/x.mp4'))


if __name__ == '__main__':
    unittest.main()
