#!/usr/bin/env python3
"""CLI wrapper: listening-check record producer.
Implementation: TOOLCHAIN/SYSTEM/scripts/python/listening_record.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]
                       / "TOOLCHAIN" / "SYSTEM" / "scripts" / "python"))

from listening_record import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
