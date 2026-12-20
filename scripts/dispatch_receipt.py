#!/usr/bin/env python3
"""Append-only, hash-chained dispatch receipts.

A receipt may be written ONLY after a real send returned a provider
remote id (GitHub comment id, conversation id, message id).  The chain
makes later edits/deletions detectable: each entry hashes the previous
entry's hash plus its own canonical content.

Usage:
  dispatch_receipt.py append --provider github_comment --remote-id 123 \
      --to coderabbit --what "review request PR #14" [--url URL] \
      [--file .claim-gate/receipts.jsonl]
  dispatch_receipt.py verify [--file .claim-gate/receipts.jsonl]
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_FILE = ".claim-gate/receipts.jsonl"
GENESIS = "0" * 64


def entry_hash(entry):
    body = {k: entry[k] for k in
            ("seq", "ts", "provider", "remote_id", "to", "what", "url",
             "prev")}
    canon = json.dumps(body, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def read_receipts(path):
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def verify_chain(receipts):
    """Return list of problems; empty means the chain is intact."""
    problems = []
    prev = GENESIS
    for i, r in enumerate(receipts):
        if r.get("seq") != i:
            problems.append(f"receipt {i}: seq is {r.get('seq')!r}")
        if r.get("prev") != prev:
            problems.append(f"receipt {i}: prev does not match chain")
        if not str(r.get("remote_id") or "").strip():
            problems.append(f"receipt {i}: empty remote_id")
        try:
            if entry_hash(r) != r.get("hash"):
                problems.append(f"receipt {i}: hash mismatch (edited?)")
        except KeyError as e:
            problems.append(f"receipt {i}: missing field {e}")
        prev = r.get("hash", prev)
    return problems


def append_receipt(path, provider, remote_id, to, what, url=""):
    if not str(remote_id or "").strip():
        raise ValueError("remote_id is required: no receipt without a "
                         "real send returning an id")
    receipts = read_receipts(path)
    problems = verify_chain(receipts)
    if problems:
        raise ValueError("existing receipt chain broken: "
                         + "; ".join(problems))
    entry = {
        "seq": len(receipts),
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "provider": provider,
        "remote_id": str(remote_id),
        "to": to,
        "what": what,
        "url": url or "",
        "prev": receipts[-1]["hash"] if receipts else GENESIS,
    }
    entry["hash"] = entry_hash(entry)
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("append")
    a.add_argument("--file", default=DEFAULT_FILE)
    a.add_argument("--provider", required=True)
    a.add_argument("--remote-id", required=True)
    a.add_argument("--to", required=True)
    a.add_argument("--what", required=True)
    a.add_argument("--url", default="")
    v = sub.add_parser("verify")
    v.add_argument("--file", default=DEFAULT_FILE)
    args = ap.parse_args(argv)
    if args.cmd == "append":
        try:
            e = append_receipt(args.file, args.provider, args.remote_id,
                               args.to, args.what, args.url)
        except ValueError as exc:
            print(f"REFUSED: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(e, ensure_ascii=False))
        return 0
    receipts = read_receipts(args.file)
    problems = verify_chain(receipts)
    if problems:
        for p in problems:
            print(f"BROKEN: {p}", file=sys.stderr)
        return 2
    print(f"OK: {len(receipts)} receipt(s), chain intact")
    return 0


if __name__ == "__main__":
    sys.exit(main())
