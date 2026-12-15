#!/usr/bin/env python3
"""CLI wrapper: the one writer of docs/shorts-registry.json.
Implementation: TOOLCHAIN/SYSTEM/scripts/python/shorts_registry.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]
                       / "TOOLCHAIN" / "SYSTEM" / "scripts" / "python"))

from shorts_registry import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
