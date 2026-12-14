#!/usr/bin/env python3
"""The ONE episode-slug parser both systems share.

episode_state.py and youtube_upload.py each carried their
own regex and they disagreed: the seal accepted
'e18_bank-holiday' as episode 18 while the upload route's
r"e(\\d+)\\b" returned None ('_' is a word character, so
there is no boundary after the digits) — the release
recompute mandate fell back to the date rule and an E18
publication escaped it (red-team landed 1, executed).
One parser, imported by both, so the identity the seal
sees is the identity the upload route mandates on.
"""
import re

_SLUG_RE = re.compile(r"e(\d+)[-_ ]")


def episode_number_of_slug(slug):
    """The episode number an episode slug declares
    ('e15-bank-holiday' -> 15, 'e18_bank-holiday' -> 18),
    or None. The separator after the number may be a
    hyphen, an underscore or a space; a digit run glued
    to a letter ('e15bank') declares nothing."""
    if not isinstance(slug, str):
        return None
    m = _SLUG_RE.match(slug.strip().lower())
    return int(m.group(1)) if m else None
