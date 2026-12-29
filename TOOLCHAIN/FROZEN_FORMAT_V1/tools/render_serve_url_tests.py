#!/usr/bin/env python3
"""render_serve_url_tests.py — F2 (2026-12-28).

KB render jobs run up to 4 render_chunks.py --chunk workers in
one job; each ran its own `remotion bundle` in the same project,
so they shared and cleared one webpack cache and a worker died
with "EISDIR: illegal operation on a directory, read" (KB e28
2026-12-25, e32 2026-12-28). The fix: --bundle-only DIR bundles
ONCE, and every worker takes --serve-url DIR and never bundles.

A stub `remotion` CLI records every call, so these cases prove
which commands the driver issues without Node or a real render.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DRIVER = HERE / "render_chunks.py"
FAILURES = []

STUB = """#!/bin/sh
echo "$@" >> "$(dirname "$0")/../../calls.log"
if [ "$1" = bundle ]; then mkdir -p "$4"; echo x > "$4/index.html"; exit 0; fi
exit 1
"""


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name
          + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def make_project(root):
    proj = root / "proj"
    (proj / "src").mkdir(parents=True)
    (proj / "node_modules" / ".bin").mkdir(parents=True)
    (proj / "src" / "data.json").write_text(
        '{"fps": 30, "segments": [{"id": "S1", "frames": 30, '
        '"w": 320, "h": 240, "shots": []}]}')
    (proj / "src" / "index.ts").write_text("export {};\n")
    cli = proj / "node_modules" / ".bin" / "remotion"
    cli.write_text(STUB)
    cli.chmod(0o755)
    return proj


def drive(args, cwd):
    return subprocess.run([sys.executable, "-B", str(DRIVER), *args],
                          capture_output=True, text=True, cwd=cwd)


def calls(proj):
    log = proj / "calls.log"
    lines = log.read_text().splitlines() if log.exists() else []
    log.unlink(missing_ok=True)
    return lines


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        proj = make_project(root)
        bundle = root / "shared-bundle"

        r = drive(["--project", str(proj), "--out", str(root / "o0"),
                   "--bundle-only", str(bundle)], root)
        c = calls(proj)
        check("--bundle-only bundles once into DIR and exits 0",
              r.returncode == 0 and (bundle / "index.html").is_file()
              and len(c) == 1 and c[0].startswith("bundle ")
              and str(bundle) in c[0],
              f"rc={r.returncode} calls={c} {r.stderr[-300:]}")

        for n in (1, 2):
            r = drive(["--project", str(proj),
                       "--out", str(root / f"o{n}"),
                       "--chunk", "S1:0-29",
                       "--chunk-out", str(root / f"o{n}" / "c.mp4"),
                       "--serve-url", str(bundle)], root)
            c = calls(proj)
            check(f"worker {n} with --serve-url never bundles",
                  not any(x.startswith("bundle") for x in c), str(c))
            check(f"worker {n} renders from the shared bundle path",
                  any(x.startswith(f"render {bundle} ") for x in c),
                  str(c))

        r = drive(["--project", str(proj), "--out", str(root / "o3"),
                   "--chunk", "S1:0-29",
                   "--chunk-out", str(root / "o3" / "c.mp4"),
                   "--serve-url",
                   os.path.relpath(bundle, root)], root)
        c = calls(proj)
        check("a relative --serve-url is passed as an absolute path",
              any(x.startswith(f"render {bundle.resolve()} ")
                  for x in c), str(c))

        r = drive(["--project", str(proj), "--out", str(root / "o4"),
                   "--chunk", "S1:0-29",
                   "--chunk-out", str(root / "o4" / "c.mp4"),
                   "--serve-url",
                   str(root / "no-bundle")], root)
        c = calls(proj)
        check("--serve-url without index.html refuses before any "
              "render", r.returncode != 0 and c == []
              and "not a remotion bundle directory"
              in r.stdout + r.stderr, f"calls={c}")

        r = drive(["--project", str(proj), "--out", str(root / "o5"),
                   "--chunk", "S1:0-29",
                   "--chunk-out", str(root / "o5" / "c.mp4")], root)
        c = calls(proj)
        check("control: without --serve-url the worker bundles "
              "itself", any(x.startswith("bundle ") for x in c),
              str(c))

        r = drive(["--project", str(proj), "--out", str(root / "o6"),
                   "--bundle-only", str(bundle),
                   "--serve-url", str(bundle)], root)
        check("--serve-url with --bundle-only is refused",
              r.returncode != 0)

    repo = HERE.parents[2]
    wf = repo / ".github" / "workflows" / "render.yml"
    if wf.is_file() and "Render this batch of chunks" in wf.read_text():
        text = wf.read_text()
        step = text[text.index("Render this batch of chunks"):]
        step = step[:step.index("- name: Upload chunks")]
        check("batch render step bundles once before the fan-out",
              step.index("--bundle-only") < step.index("for ((i = 0"),
              step[:400])
        check("every batch worker gets --serve-url",
              "--serve-url" in step[step.index("for ((i = 0"):])

    print("\nrender_serve_url_tests: "
          + ("ALL PASS" if not FAILURES else f"FAILURES={FAILURES}"))
    return 1 if FAILURES else 0


if __name__ == "__main__":
    raise SystemExit(main())
