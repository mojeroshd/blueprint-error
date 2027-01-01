"""Two-part narration (owner 2026-12-12, from E20).

Blind E19 test: single-take second half robotic, two-part
second half not. Dispatcher allows 1-2 parts, main once per
part; three parts and a second main for a part refuse.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1]
           / 'TOOLCHAIN/SYSTEM/scripts/python'))
import voice_dispatch  # noqa: E402


def spec(n, ep=21):
    s={'episode':ep} if ep else {}
    # 'seed': the voice session seed every plan carries from E11
    # (voice_dispatch VOICE_SESSION_FROM_EPISODE, 2027-01-01).
    return {**s,'model': 'gemini-3.8-flash-tts', 'voice': 'Charon',
            'seed': 1101,
            'max_characters_per_request': 16000,
            'parts': [{'part': i + 1,
                       'delivery': ('narration words here. ' * 80) + str(i),
                       'chars': 2000 + i, 'words': 320,
                       'style': 'Investigative, conversational'}
                      for i in range(n)]}


class TwoPartNarration(unittest.TestCase):
    def test_two_parts_allowed(self):
        self.assertIsNone(
            voice_dispatch.refusal(spec(2), [], 'main', 1))
        self.assertIsNone(
            voice_dispatch.refusal(spec(2), [], 'main', 2))

    def test_three_parts_refused(self):
        self.assertIsNotNone(
            voice_dispatch.refusal(spec(3), [], 'main', 1))

    def test_second_main_same_part_refused_other_part_ok(self):
        rows = [{'take': 'main', 'status': 'OK', 'part': 1}]
        self.assertIsNotNone(
            voice_dispatch.refusal(spec(2), rows, 'main', 1))
        self.assertIsNone(
            voice_dispatch.refusal(spec(2), rows, 'main', 2))

    def test_legacy_one_part_allowed_only_at_sealed_e1(self):
        # Two parts bind from E2 (era skip removed 2026-12-25).
        self.assertIsNone(
            voice_dispatch.refusal(spec(1, 1), [], 'main', 1))
        self.assertIsNotNone(
            voice_dispatch.refusal(spec(1, 2), [], 'main', 1))
        self.assertIsNotNone(
            voice_dispatch.refusal(spec(1, 19), [], 'main', 1))
    def test_episode_required_and_stub_refused(self):
        self.assertIsNotNone(voice_dispatch.refusal(spec(2, None), [], 'main', 1))
        stub = spec(2); stub['parts'][1]['delivery'] = 'x'; stub['parts'][1]['chars'] = 1
        self.assertIsNotNone(voice_dispatch.refusal(stub, [], 'main', 2))


if __name__ == '__main__':
    unittest.main()

class E21OnePartAttack(unittest.TestCase):
    def test_e21_one_part_refused_before_provider(self):
        self.assertIsNotNone(voice_dispatch.refusal(spec(1,21),[],'main',1))
        self.assertIsNone(voice_dispatch.refusal(spec(2,21),[],'main',1))

class TruncatedTwoPartRefused(unittest.TestCase):
    def test_dispatch_words_must_cover_locked_narration(self):
        # Audit 2026-12-13: per-part floors accepted 311 words
        # against a 2,151-word locked narration.
        import hashlib, json, tempfile
        import episode_state as E
        with tempfile.TemporaryDirectory() as td:
            packet = Path(td)
            (packet / 'narration.md').write_text('word ' * 2151)
            rows = []
            for part, words in ((1, 155), (2, 156)):
                rows.append({'take': 'main', 'status': 'DISPATCH',
                             'part': part, 'chars': 1200 + part,
                             'words': words,
                             'model': 'gemini-3.8-flash-tts',
                             'voice': 'Charon',
                             'style': 'Investigative, conversational'})
                rows.append({'take': 'main', 'status': 'OK',
                             'part': part})
            raw = ('\n'.join(json.dumps(r) for r in rows)
                   + '\n').encode()
            (packet / 'tts-journal.jsonl').write_bytes(raw)
            entry = {'checks': {'tts_journal': {
                'artifact': 'tts-journal.jsonl',
                'sha256': hashlib.sha256(raw).hexdigest()}}}
            record = {'stages': {'text_lock': {
                'artifact': 'narration.md'}}}
            problems = E._producer_problems(
                'narration_two_part',
                [('tts-journal.jsonl', raw)], entry, packet,
                21, record)
            self.assertTrue(any('outside [85%, 115%]' in p
                                for p in problems), problems)
