#!/usr/bin/env python3
"""Single entry point. python run.py --help"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent/'SYSTEM/scripts/python'))
# Entries whose process tree drives the render/face machinery
# directly (the frozen tools import cv2 in-process or in children
# that inherit this interpreter's environment verbatim).
CV2_COMMANDS = ('render-host', 'review', 'channel')

def _cv2_importable():
    import importlib.util
    try:
        return importlib.util.find_spec('cv2') is not None
    except (ImportError, ValueError):
        return False

def environment_refusal(argv, version_info=None, cv2_ok=None):
    """Refuse to start outside the one supported environment.

    The E14 face-stage suites died deep inside a run with 'cv2 is
    not importable' because they were launched under the system
    Python 3.12 instead of the pinned 3.13 + kitdeps environment —
    identically on pristine main, so the failure read as a code
    defect. The refusal now happens at the door, by name.

    Python 3.13 is required for EVERY entry. cv2 is required for
    the entries in CV2_COMMANDS, the 'resume doctor' pair and the
    No/unknown command refuses the legacy default route
    before any dependency need. 'front', 'test', 'handoff' and
    'friction' are exempt from the cv2 half: 'front setup'
    provisions the dependency target itself, and the acceptance
    runner assembles child environments from that target — CI's
    own run.py interpreter runs the acceptance command without
    cv2 importable in-process, so a blanket refusal would break
    the provisioning route it protects. The version half has no
    exemptions: every supported route pins 3.13.
    """
    version = tuple(version_info[:2]) if version_info is not None \
        else tuple(sys.version_info[:2])
    if version != (3, 13):
        return ('run.py refuses to start: Python 3.13 is required '
                f'(this interpreter is {version[0]}.{version[1]}); '
                'use the sandbox runtime (see '
                'scripts/bootstrap_sandbox.py)')
    cmd = argv[1] if len(argv) > 1 else None
    needs_cv2 = (cmd in CV2_COMMANDS
                 or (cmd == 'resume' and len(argv) > 2
                     and argv[2] == 'doctor'))
    if needs_cv2:
        ok = _cv2_importable() if cv2_ok is None else cv2_ok
        if not ok:
            return ('run.py refuses to start: cv2 is not importable '
                    'in this interpreter; the suite/render '
                    'environment requires opencv (the sandbox '
                    'dependency target provides it — source '
                    'activate.sh, or put the kitdeps directory on '
                    'PYTHONPATH)')
    return None

def friction_search(argv):
    import argparse
    parser = argparse.ArgumentParser(prog='run.py friction', description='Search recorded stop resolutions')
    parser.add_argument('text')
    query = ' '.join(parser.parse_args(argv).text.split())
    if not query:
        parser.error('text must not be empty')
    log = Path(__file__).resolve().parent.parent / 'docs/FRICTION_LOG.md'
    found = False
    for line in log.read_text(encoding='utf-8').splitlines():
        cells = line.split('|')
        if len(cells) == 8 and cells[1].strip().isdigit() and query in ' '.join(line.split()):
            print(cells[1].strip() + ' | ' + cells[6].strip())
            found = True
    if not found:
        print('no prior friction match')
    return 0

def dispatch():
    refusal = environment_refusal(sys.argv)
    if refusal is not None:
        print(refusal, file=sys.stderr)
        return 2
    if len(sys.argv)>1 and sys.argv[1] in ('-h','--help'):
        print('Kit Builder Phase 1: front (episode workflow), test (default or --extended), friction (recorded stop search).')
        print('Named commands only; no legacy default route. See TOOLCHAIN/README.md and docs/RUNBOOK.md.')
        return 0
    if len(sys.argv)>1 and sys.argv[1] in ('check','legacy'):
        # The legacy check's pinned runtime is absent from this
        # checkout and the command is deleted as a dead end
        # (scatter-audit Batch B): point at the historical
        # recovery record and the archived legacy runbook
        # instead of advertising a command that only errors.
        print('No legacy check in this checkout: its historical pinned runtime inputs are absent. Recovery history and archived legacy commands: archive tag archive/closed-packets-2026-12-11; current route: docs/RUNBOOK.md.',file=sys.stderr)
        return 2
    if len(sys.argv)>1 and sys.argv[1]=='friction':
        return friction_search(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='front':
        from front_cli import main
        return main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='handoff':
        from front_handoff import main
        return main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='studio-build':
        # Legacy multi-role packaging deleted simplify round 3;
        # manager.build() can only raise. Refuse cleanly.
        print('No studio-build in this checkout: legacy '
              'packaging deleted (simplify round 3); current '
              'route: docs/RUNBOOK.md.',file=sys.stderr)
        return 2
    if len(sys.argv)>1 and sys.argv[1]=='test':
        from front_test_runner import main
        return main(sys.argv[2:])
    if len(sys.argv)>2 and sys.argv[1:3]==['resume','doctor']:
        from resume_doctor import main
        return main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='review':
        from review_workflow import main
        return main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='render-host':
        from render_host import main
        return main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=='channel':
        from channel_contract import main as channel_main
        return channel_main(sys.argv[2:])
    # Simplify round 3 (2026-12-12): no/unknown command
    # refuses the legacy manager route instead of
    # falling into it. Named commands above are the
    # whole surface.
    cmd = sys.argv[1] if len(sys.argv) > 1 else '(none)'
    print('run.py refuses legacy default route for command '
          + repr(cmd) + ': use a named command — front, '
          'test, friction, handoff, review, '
          'render-host, channel, resume doctor '
          '(see docs/RUNBOOK.md; archived legacy route: '
          'archive tag archive/closed-packets-2026-12-11)',
          file=sys.stderr)
    return 2
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1] in ('front','handoff','test','friction'):
        sys.exit(dispatch())
    from runlog import frontdoor
    sys.exit(frontdoor(dispatch))
