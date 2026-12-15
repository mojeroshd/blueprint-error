#!/usr/bin/env python3
"""Listening-check record producer (voice station, V5/K06).

listening_check was an advisory note with no producer: the
record was whatever the agent typed. This producer measures
the joined narration itself (ffprobe duration/streams,
ffmpeg volumedetect peak/mean, silencedetect gaps) and binds
the record to the exact narration bytes + the alignment
artifact hash, with the join listen-through stated by the
listener. Machine measurement and the human/agent judgement
stay distinct fields (RULES C31): the verdict FAILs on
measured defects (clipping peak, a >2.5s silence gap, no
audio) or an unresolved finding; it never claims the
measurement proves the listening happened.

From Episode 22 the voice seal requires this record bound in
checks.listening_record (episode_state alignment_checked);
earlier episodes keep the advisory note.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

SCHEMA = "timeledger.listening-record.v1"
MAX_SILENCE_GAP_S = 2.5
CLIP_PEAK_DB = -0.1


class ListeningError(ValueError):
    pass


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def measure_narration(path):
    """Measured facts about the narration file. Raises
    ListeningError when the file cannot be probed."""
    path = Path(path)
    if not path.is_file():
        raise ListeningError(f"narration not found: {path}")
    try:
        probe = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json",
             "-show_format", "-show_streams", str(path)],
            capture_output=True, text=True)
    except OSError as exc:
        raise ListeningError(f"ffprobe unavailable: {exc}")
    if probe.returncode != 0:
        raise ListeningError("ffprobe cannot read the narration")
    doc = json.loads(probe.stdout)
    audio = [s for s in doc.get("streams") or []
             if s.get("codec_type") == "audio"]
    if not audio:
        raise ListeningError("narration carries no audio stream")
    try:
        duration = float((doc.get("format") or {})["duration"])
    except (KeyError, TypeError, ValueError):
        raise ListeningError("narration duration unreadable")
    stats = subprocess.run(
        ["ffmpeg", "-i", str(path), "-af",
         "volumedetect,silencedetect=noise=-50dB:d=1.0",
         "-f", "null", "-"],
        capture_output=True, text=True)
    log = stats.stderr
    peak = re.search(r"max_volume:\s*(-?[\d.]+) dB", log)
    mean = re.search(r"mean_volume:\s*(-?[\d.]+) dB", log)
    gaps = []
    starts = [float(x) for x in
              re.findall(r"silence_start:\s*([\d.]+)", log)]
    ends = [float(x) for x in
            re.findall(r"silence_end:\s*([\d.]+)", log)]
    for start, end in zip(starts, ends):
        gaps.append({"start_s": start, "end_s": end,
                     "duration_s": round(end - start, 3)})
    return {
        "duration_s": duration,
        "codec": audio[0].get("codec_name"),
        "peak_db": float(peak.group(1)) if peak else None,
        "mean_db": float(mean.group(1)) if mean else None,
        "silence_gaps": gaps,
    }


def build_record(narration, alignment, listener, join_note,
                 findings=None):
    if not isinstance(listener, str) or not listener.strip():
        raise ListeningError("listener is required")
    if not isinstance(join_note, str) or len(join_note.strip()) < 10:
        raise ListeningError(
            "join_note is missing — state the section-join "
            "listen-through result (V5: a clean transcript "
            "diff does not clear a seam)")
    measured = measure_narration(narration)
    problems = []
    if measured["peak_db"] is not None \
            and measured["peak_db"] > CLIP_PEAK_DB:
        problems.append(
            f"peak {measured['peak_db']} dB clips "
            f"(> {CLIP_PEAK_DB} dB)")
    for gap in measured["silence_gaps"]:
        if gap["duration_s"] > MAX_SILENCE_GAP_S:
            problems.append(
                f"silence gap {gap['duration_s']}s at "
                f"{gap['start_s']}s exceeds {MAX_SILENCE_GAP_S}s")
    findings = findings or []
    for finding in findings:
        if not isinstance(finding, dict) \
                or not str(finding.get("text") or "").strip():
            raise ListeningError(f"finding is a shell: {finding!r}")
        if finding.get("resolved") is not True:
            problems.append(
                f"unresolved finding: {finding['text']}")
    return {
        "schema": SCHEMA,
        "producer": "listening_record.py",
        "narration_sha256": _sha256(narration),
        "alignment_sha256": _sha256(alignment)
        if alignment else None,
        "listener": listener.strip(),
        "join_listen_through": join_note.strip(),
        "measured": measured,
        "findings": findings,
        "verdict": "FAIL" if problems else "PASS",
        "problems": problems,
    }


def validate_record(doc, narration_sha256=None,
                    alignment_sha256=None):
    """Problems list for a listening record (empty = valid
    PASS bound to the given hashes)."""
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        return ["not a " + SCHEMA + " record"]
    problems = []
    if doc.get("producer") != "listening_record.py":
        problems.append("producer is not listening_record.py")
    if narration_sha256 and \
            doc.get("narration_sha256") != narration_sha256:
        problems.append(
            "narration_sha256 does not bind the sealed narration")
    if alignment_sha256 and \
            doc.get("alignment_sha256") != alignment_sha256:
        problems.append(
            "alignment_sha256 does not bind the sealed alignment")
    if not str(doc.get("listener") or "").strip():
        problems.append("no listener recorded")
    if len(str(doc.get("join_listen_through") or "").strip()) < 10:
        problems.append("no join listen-through recorded")
    measured = doc.get("measured")
    if not isinstance(measured, dict) \
            or not isinstance(measured.get("duration_s"),
                              (int, float)):
        problems.append("no measured narration facts")
    if doc.get("verdict") != "PASS":
        problems.append(
            "listening verdict is " + repr(doc.get("verdict"))
            + ": " + "; ".join(doc.get("problems") or []))
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--narration", required=True)
    ap.add_argument("--alignment",
                    help="narration-alignment artifact to bind")
    ap.add_argument("--listener", required=True)
    ap.add_argument("--join-note", required=True,
                    help="section-join listen-through result")
    ap.add_argument("--findings",
                    help="JSON list of {text, resolved}")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        findings = json.loads(a.findings) if a.findings else []
        record = build_record(a.narration, a.alignment,
                              a.listener, a.join_note, findings)
    except (ListeningError, ValueError, OSError) as exc:
        print(f"listening record refused: {exc}", file=sys.stderr)
        return 2
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1) + "\n",
                   encoding="utf-8")
    print(f"listening record -> {out} ({record['verdict']})")
    return 0 if record["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
