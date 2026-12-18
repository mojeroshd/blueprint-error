"""EndCard catalogue projection digest (scene/full reseal deadlock fix).

The EndCard gate reads published topics and the queue head. Uploading
a private viewing film rewrites in_production.current_film; that edit
must not stale the scene_sample D6 catalogue binding."""
import hashlib
import json


def endcard_catalogue_sha256(cat_bytes):
    """Projection digest, or None when the catalogue bytes
    are not a JSON object (Opus PR8): None mismatches every
    recorded hash, so every caller blocks instead of the
    digest crashing the gate."""
    try:
        d = json.loads(cat_bytes)
    except (TypeError, ValueError):
        return None
    if not isinstance(d, dict):
        return None
    d.pop('updated', None)
    ip = d.get('in_production')
    if isinstance(ip, dict):
        ip = dict(ip)
        ip.pop('current_film', None)
        d['in_production'] = ip
    return hashlib.sha256(json.dumps(
        d, sort_keys=True, ensure_ascii=False,
        separators=(',', ':')).encode('utf-8')).hexdigest()
