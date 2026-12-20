#!/usr/bin/env python3
"""Attestation-form deletion — real-path negative tests.

Era deletion (2026-12-11): zero attestation rules block
in the one E19+ ruleset. Every former attestation rule
is machine-enforced (CONVERTED), line-covered, or
advisory; an attestation line is reported not-accepted
if present at every episode number, and absence/empty
passes. Six-gate (2026-12-19): that report is advisory
— it never blocks the seal (core errors stay empty).
Closed packets are hash-only and never reach this
check. Driven through episode_state.stage_rule_report,
the seal's own core/advisory surface.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(
    ROOT / 'TOOLCHAIN/SYSTEM/scripts/python'))
import episode_state as E  # noqa: E402


def attestation_report(episode, stage, attestations):
    record = {'schema': E.SCHEMA, 'episode': episode,
              'stage_rules': E.RULES_MARKER, 'stages': {}}
    entry = {'artifact': 'x.md', 'sha256': '0' * 64,
             'date': '2026-12-10', 'recorded_by': 'test',
             'sealed_on': '2026-12-10T09:00:00+00:00',
             'attestations': attestations}
    core, advisory = E.stage_rule_report(
        record, stage, entry)
    return ([e for e in core if 'attestation' in e],
            [e for e in advisory if 'attestation' in e])


def attestation_errors(episode, stage, attestations):
    return attestation_report(
        episode, stage, attestations)[1]


class AttestationFormDeleted(unittest.TestCase):
    def test_empty_attestations_pass_every_stage(self):
        for stage in E.STAGES:
            with self.subTest(stage=stage):
                self.assertEqual(
                    attestation_errors(
                        'e19-fixture', stage, []), [])

    def test_every_former_rule_line_refused(self):
        for stage, rules in E.ATTESTATION_RULES.items():
            lines = [{'rule': r, 'status': 'done'}
                     for r in rules]
            with self.subTest(stage=stage):
                core, errs = attestation_report(
                    'e19-fixture', stage, lines)
                # Six-gate: reported, never seal-blocking.
                self.assertEqual(core, [])
                for rule in rules:
                    self.assertTrue(
                        any(rule in e
                            and 'not accepted' in e
                            for e in errs), errs)

    def test_refusal_is_episode_independent(self):
        # No era remains: an e17-shaped open record is
        # judged by the same one ruleset (closed E17
        # itself is hash-only and never re-judged).
        core, errs = attestation_report(
            'e17-fixture', 'comparison',
            [{'rule': 'M1', 'status': 'done'}])
        self.assertEqual(core, [])
        self.assertTrue(
            any('M1' in e and 'not accepted' in e
                for e in errs), errs)

    def test_partition_is_exact(self):
        att = {r for v in E.ATTESTATION_RULES.values()
               for r in v}
        conv = {r for v in
                E.CONVERTED_ATTESTATION_RULES.values()
                for r in v}
        line = {r for v in
                E.LINE_COVERED_ATTESTATION_RULES.values()
                for r in v}
        adv = {r for v in
               E.ADVISORY_ATTESTATION_RULES.values()
               for r in v}
        self.assertEqual(att, conv | line | adv)
        self.assertFalse(conv & line)
        self.assertFalse(conv & adv)
        self.assertFalse(line & adv)


if __name__ == '__main__':
    unittest.main()
