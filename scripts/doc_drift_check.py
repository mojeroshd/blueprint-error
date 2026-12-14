#!/usr/bin/env python3
"""Documentation drift check (adapted from addyosmani/agent-skills
`documentation-and-adrs`, the one mechanism adopted from that skill —
see docs/DECISIONS.md, 2026-11-22 skills batch).

A document that was true when written still reads as authoritative after
the code moves on. For each method doc / RUNBOOK, decide from version
control — never from how confident the doc sounds — whether the doc is:

  current     the doc changed after the newest change to the code it
              references, or doc and code changed in the same commit
  stale       the code it references changed after the doc last changed
  can't tell  unordered history (divergent branches, rebase, shallow
              clone), or no referenced code path could be found

"can't tell" is an honest answer and is NEVER reported as current.

Usage:
  python3 scripts/doc_drift_check.py [DOC ...]

With no arguments, every top-level docs/*.md file is checked. A doc's
"code" is the set of existing non-Markdown paths it references
(TOOLCHAIN/..., scripts/..., src/... or any path containing a slash);
the newest commit touching any of them is compared with the newest
commit touching the doc, using git merge-base ancestry.

Reads only; changes nothing. Always exits 0 unless git itself fails.
"""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

PATH_TOKEN = re.compile(r'(?<![\w./-])((?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]+)')


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True,
                          text=True)


def last_commit(pathspec):
    out = git('log', '-1', '--format=%H', '--', pathspec)
    commit = out.stdout.strip()
    return commit or None


def is_ancestor(older, newer):
    return git('merge-base', '--is-ancestor', older, newer).returncode == 0


def referenced_code(doc_path):
    text = doc_path.read_text(encoding='utf-8', errors='replace')
    found = set()
    for token in PATH_TOKEN.findall(text):
        token = token.rstrip('.,;:)')
        if token.lower().endswith(('.md', '.markdown', '.txt', '.rst')):
            continue  # a doc referencing another doc is not code drift
        if (ROOT / token).exists():
            found.add(token)
    return sorted(found)


def classify(doc_path):
    refs = referenced_code(doc_path)
    if not refs:
        return "can't tell", 'no referenced code path found'
    doc_commit = last_commit(doc_path.relative_to(ROOT).as_posix())
    code_commit = None
    newest = git('log', '-1', '--format=%H', '--', *refs)
    code_commit = newest.stdout.strip() or None
    if not doc_commit or not code_commit:
        return "can't tell", 'missing commit history (shallow clone?)'
    if doc_commit == code_commit:
        return 'current', 'doc and code changed together'
    if is_ancestor(doc_commit, code_commit):
        return 'stale', 'code changed after the doc'
    if is_ancestor(code_commit, doc_commit):
        return 'current', 'doc changed after the code'
    return "can't tell", 'unordered history (divergent or rebased)'


def main(argv):
    if argv:
        docs = [Path(a) if Path(a).is_absolute() else ROOT / a for a in argv]
    else:
        docs = sorted((ROOT / 'docs').glob('*.md'))
    counts = {'current': 0, 'stale': 0, "can't tell": 0}
    for doc in docs:
        verdict, basis = classify(doc)
        counts[verdict] += 1
        print(f'{doc.relative_to(ROOT).as_posix()}: {verdict} — {basis}')
    cant = counts["can't tell"]
    print(f"\n{len(docs)} docs: {counts['current']} current, "
          f"{counts['stale']} stale, {cant} can't tell.")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
