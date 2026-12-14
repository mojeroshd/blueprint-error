#!/usr/bin/env python3
"""Shortcut debt ledger (the ponytail-debt mechanism, implemented as a
kit script rather than a skill — see docs/DECISIONS.md, 2026-11-22
skills batch; the marker convention itself is rule C44 in docs/RULES.md).

Every deliberate deferral in kit code is marked at the line that carries
it:  shortcut: <limit>, <upgrade trigger>   (older code may say
`ponytail:`). This harvests every marker into one ledger so a deferral
cannot quietly become permanent, and flags markers that name no upgrade
trigger — those are the ones that silently rot.

The skills/ archive is excluded from the scan: it documents this
convention (its files carry example markers that are not deferrals).
The ledger is about code.

Usage:
  python3 scripts/shortcut_debt.py [--all] [PATH ...]

  --all   also scan skills/
  PATH    limit the scan to these paths (default: the whole repo)

Reads only; changes nothing.
"""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

MARKER = re.compile(r'(?:#|//|/\*|<!--)\s*(?:shortcut|ponytail):\s*(.*)$')


def scan(paths, include_skills):
    args = ['grep', '--no-index', '--exclude-standard', '-nE',
            r'(#|//|/[*]|<!--) ?(shortcut|ponytail):']
    if not include_skills:
        args += ['--', *[p for p in paths]] if paths else ['--', '.']
        # pathspec exclusion must come after the pathspec itself
        if not paths:
            args += [':(exclude)skills']
    else:
        args += ['--', *(paths or ['.'])]
    out = subprocess.run(['git', *args], cwd=ROOT, capture_output=True,
                         text=True)
    if out.returncode not in (0, 1):
        raise SystemExit(out.stderr.strip() or 'git grep failed')
    rows = []
    for line in out.stdout.splitlines():
        # git grep --no-index prints <path>:<line>:<text>
        parts = line.split(':', 2)
        if len(parts) < 3:
            continue
        path, lineno, text = parts[0], parts[1], parts[2]
        m = MARKER.search(text)
        if not m:
            continue
        body = m.group(1).strip().rstrip('*/').strip()
        ceiling, sep, trigger = body.partition(',')
        ceiling = ceiling.strip()
        trigger = trigger.strip() if sep else ''
        rows.append((path, lineno, body, ceiling, trigger))
    return rows


def main(argv):
    include_skills = '--all' in argv
    paths = [a for a in argv if not a.startswith('--')]
    rows = scan(paths, include_skills)
    if not rows:
        print('No shortcut debt. Clean ledger.')
        print('0 markers, 0 with no trigger.')
        return 0
    current = None
    no_trigger = 0
    for path, lineno, body, ceiling, trigger in rows:
        if path != current:
            current = path
            print(f'\n{path}')
        flag = ''
        if not trigger:
            flag = ' [no-trigger]'
            no_trigger += 1
        print(f'  {path}:{lineno}, {body}. ceiling: {ceiling or "—"}. '
              f'upgrade: {trigger or "—"}{flag}')
    print(f'\n{len(rows)} markers, {no_trigger} with no trigger.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
