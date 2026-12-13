#!/usr/bin/env python3
"""Fetch golden PNGs from this repo's goldens-v1 release.

PNGs live outside the main tree (like music-bank-v1); only
goldens.json (hash registry) + golden-props.json stay in
goldens/. Each fetched file must hash to the registry value
or the fetch refuses.
"""
import hashlib, json, sys, urllib.request
from pathlib import Path
GOLDENS = Path(__file__).resolve().parents[1] / "goldens"
BASE = "https://github.com/mojeroshd/kit-builder/releases/download/goldens-v1"
def main():
    reg = json.loads((GOLDENS/"goldens.json").read_text())["files"]
    for name, meta in sorted(reg.items()):
        dest = GOLDENS/name
        if not dest.is_file():
            tmp = dest.with_suffix(".png.part")
            with urllib.request.urlopen(f"{BASE}/{name}", timeout=120) as r, tmp.open("wb") as fh:
                for chunk in iter(lambda: r.read(1<<20), b""): fh.write(chunk)
            tmp.replace(dest)
        digest = hashlib.sha256(dest.read_bytes()).hexdigest()
        if digest != meta["sha256"]:
            print(f"fetch_goldens: hash mismatch {name}", file=sys.stderr); return 1
        print(f"ok {name}")
    return 0
if __name__ == "__main__": raise SystemExit(main())
