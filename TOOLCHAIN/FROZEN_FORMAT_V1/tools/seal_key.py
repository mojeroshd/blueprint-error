#!/usr/bin/env python3
"""FROZEN FORMAT v1 — seal HMAC keying for render run records.

v2.11 Batch 17 (B17-1e; شورا Q1, KEY THE SEAL, 2-1): the run
record render_chunks writes is the seal's only source for the
final_gates verdict, and until this batch it was integrity-
protected only by the full-render record's hash binding — a
binding the same hand that rewrites the run record can simply
recompute. The recorder now HMAC-signs the record at every
write, and the seal verifies the signature BEFORE any content
check. The signature attests AUTHORSHIP (the record was
written by a holder of the key), never the truth of its
contents — the seal's content checks still judge those.

The key lives OUTSIDE the tree, in the protected files
location (~/workspace/user/files/Seal-HMAC-Key.txt, 0600).
Its value is never printed, logged, committed, or placed in
any fixture. The path is overridable by the
TAL_SEAL_HMAC_KEY_FILE environment variable — the test
suites point it at their OWN throwaway key in scratch.

Recorder behaviour: sign on every write when a key is
available; when none is available, write unsigned with a
LOUD stderr warning (render mechanics on a keyless box must
not crash — but such a record can never seal). Seal
behaviour: absent key, absent signature, or a signature
that does not verify is a REFUSAL — there is no unkeyed
fallback.
"""
import hashlib
import hmac
import json
import os
import sys
from pathlib import Path

ENV_VAR = "TAL_SEAL_HMAC_KEY_FILE"
DEFAULT_KEY_PATH = (Path.home() / "workspace" / "user"
                    / "files" / "Seal-HMAC-Key.txt")
FIELD = "record_hmac"


def key_path():
    override = os.environ.get(ENV_VAR)
    if override:
        return Path(override)
    return DEFAULT_KEY_PATH


def load_key():
    """The key bytes, or None when no key is available.

    The file's bytes are whitespace-stripped (the protected
    file is a single line); recorder and sealer read through
    this one function, so they agree by construction.
    """
    try:
        raw = key_path().read_bytes()
    except OSError:
        return None
    key = raw.strip()
    return key or None


def canonical_bytes(record):
    """The signed bytes: the record minus the signature
    field, as canonical JSON (sorted keys, no NaN) — the
    same canonicalization discipline as the preflight
    record's self-hash."""
    body = {k: v for k, v in record.items() if k != FIELD}
    return json.dumps(body, sort_keys=True,
                      ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


_UNSIGNED_WARNED = False


def sign_record(record):
    """Sign `record` in place. Returns True when signed.

    With no key available the record is written unsigned and
    the fact is printed loudly — mechanics never crash on a
    keyless box, and the seal refuses unsigned records, so
    the gap cannot pass silently where it matters.
    """
    key = load_key()
    if key is None:
        record.pop(FIELD, None)
        # Phase 2 item 7 (2026-12-26): one warning line per
        # process — the driver re-signs the record on every
        # phase write, and the repeated line buried the
        # gate output. The record is still written unsigned
        # every time, and the seal still refuses it.
        global _UNSIGNED_WARNED
        if not _UNSIGNED_WARNED:
            _UNSIGNED_WARNED = True
            print("seal_key: WARNING — no seal HMAC key at "
                  + str(key_path()) + "; writing the run "
                  "record UNSIGNED (this warning prints once "
                  "per process; every later write in this "
                  "process is unsigned too). It cannot seal "
                  "until it is re-written on a keyed box.",
                  file=sys.stderr)
        return False
    record[FIELD] = hmac.new(key, canonical_bytes(record),
                             hashlib.sha256).hexdigest()
    return True


def verify_record(record):
    """(ok, why_not): the seal-side verification.

    Absent key = refusal (no unkeyed fallback); absent or
    non-string signature = refusal; a signature that does
    not verify = refusal.
    """
    key = load_key()
    if key is None:
        return False, ("no seal HMAC key is available at "
                       + str(key_path()) + " — an unkeyed "
                       "verification is never a pass")
    sig = record.get(FIELD) if isinstance(record, dict) \
        else None
    if not isinstance(sig, str) or not sig:
        return False, ("the record carries no " + FIELD
                       + " signature — the recorder signs "
                       "every write; an unsigned record is "
                       "not the recorder's output")
    want = hmac.new(key, canonical_bytes(record),
                    hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, want):
        return False, ("the record's " + FIELD + " signature "
                       "does not verify — the record was "
                       "rewritten after the recorder signed "
                       "it, or signed under another key")
    return True, None
