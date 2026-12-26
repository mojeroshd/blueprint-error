"""Test helper (Phase 2B, 2026-12-26): a synthetic Shorts
registry for the suites that seal a previous_distribution
item. The live docs/shorts-registry.json holds Blueprint Error
Shorts only (the predecessor channel's entries were removed),
so suites that need "a Short of previous episode N" point
episode_state.SHORTS_REGISTRY_PATH at this fixture instead of
the live file. Ids are synthetic: NoShortE<NN>x."""
import json
import tempfile
from pathlib import Path


def short_id(episode):
    return 'NoShortE%02dx' % episode


def short_url(episode):
    return 'https://www.youtube.com/shorts/' + short_id(episode)


def install(module, episodes=range(1, 41)):
    """Write the fixture registry and point `module`
    (episode_state) at it; returns the path."""
    d = Path(tempfile.mkdtemp(prefix='shorts-registry-fixture-'))
    path = d / 'shorts-registry.json'
    entries = [{'video_id': short_id(n), 'date': '2026-12-24',
                'slot': 1, 'episode': n,
                'hook': 'Fixture hook for episode %d' % n}
               for n in episodes]
    path.write_text(json.dumps({'shorts': [e['video_id']
                                           for e in entries],
                                'entries': entries}),
                    encoding='utf-8')
    module.SHORTS_REGISTRY_PATH = path
    return path
