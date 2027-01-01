#!/usr/bin/env python3
"""FROZEN FORMAT v1 — stills pack builder (early-detection layer,
owner decision 2026-11-23; stage rules D14/F8).

Assembles the cold stills-review pack: contact sheets of ALL
shots' probe stills (one row per shot, the shot's spoken lines
printed under its frames, in the contact_sheets.py visual
language) plus questions.json — the muted-viewer probe. For each
key frame (a NumberCard's held final, a MapShot's completed
route, a chart's completed frame) the question asks what
figure/route/result the reviewer reads with the sound off, and
the expected reading is extracted from the manifest/shotlist
data, so a mismatch is a finding, not an opinion.

A shot with no still FAILS the build: a pack that silently omits
shots is worse than no pack, because the stills_review record
hashes this pack and the review is only as complete as it is.

The gate (episode_state.py) binds the record's pack_sha256 to
the pack.json file written here; pack.json in turn lists every
sheet's SHA-256 and the questions file's SHA-256, so a swapped
sheet or edited question breaks the chain.

Stills naming: files in --stills-dir named <shot_id>.<ext> or
<shot_id>__<label>.<ext> (the check_render.py probe convention);
the key still is the one whose label contains final/hold/end,
else the shot's last still in name order.

Usage:
  python3 tools/build_stills_pack.py --stills-dir DIR \
      --manifest M.json --shotlist S.json --cues C.json --out DIR
Exit 0 on success; 1 when any shot lacks a still or an input is
unreadable.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SHEET_W = 1920
MARGIN = 24
HEADER_H = 64

# Stills draw_sheet could not open (v2.11, Class M1, F-45);
# main() turns a non-empty list into an INCOMPLETE exit.
_UNOPENABLE = []
ROW_TITLE_H = 34
THUMB_W = 440
THUMB_H = 248
STRIP_H = 72
ROW_GAP = 24
BG = (16, 15, 13)
PANEL = (26, 24, 20)
INK = (232, 224, 205)
MUTED = (168, 158, 138)
GOLD = (201, 162, 75)
EXTS = (".png", ".jpg", ".jpeg", ".webp")
CHART_TEMPLATES = {
    "MoneyFlow", "WaterfallChart", "SlopeChart", "AreaCompare",
    "ShareDonut", "TimeBreakdown", "UnitGrid", "BarChart",
    "LineChart", "DualLineChart", "TimelineChart", "AnimatedLineChart",
    "HeroObject",
}
# The NumberCard family (round-3 P11): the stills-pack
# probe dispatches on the family, as the validator does
# (validate_shotlist.NUMBERCARD_TEMPLATES) — the literal
# name let every NumberCard2 card skip the probe question
# that asks the cold reviewer what amount the card shows.
NUMBERCARD_TEMPLATES = frozenset({"NumberCard", "NumberCard2"})
KEY_LABEL_HINTS = ("final", "hold", "end")


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(
            f"/usr/share/fonts/truetype/dejavu/{name}", size)
    except OSError:
        return ImageFont.load_default(size=size)


F_TITLE = font(26, bold=True)
F_ROW = font(21, bold=True)
F_BODY = font(20)
F_SMALL = font(17)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def wrap(draw, text, fnt, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


_LABEL_RANKS = (("start", 0), ("early", 1), ("mid", 2),
                ("band", 3), ("path", 3), ("draw", 3))


def _still_rank(label):
    """Chronological rank of a probe label (stability build,
    2026-11-24, hardening (d)): probes print in the order they
    happen in the shot — start, early, mid, band/path/draw —
    and the held-final probe (final/hold/end) always LAST, so a
    sheet reads as the shot's timeline, not as a name sort that
    put 'final' before 'mid' before 'start'."""
    low = label.lower()
    if any(h in low for h in KEY_LABEL_HINTS):
        return 9
    for name, rank in _LABEL_RANKS:
        if name in low:
            return rank
    return 4


def shot_stills(stills_dir: Path, shot_ids):
    """shot_id -> [(label, path)] using the probe naming rules,
    ordered chronologically (held-final last)."""
    by_id = {}
    if not Path(stills_dir).is_dir():
        # Missing stills evidence, not a crash: callers
        # record INCOMPLETE for every shot (CodeRabbit
        # 6430690138).
        return by_id
    files = [p for p in sorted(stills_dir.iterdir())
             if p.is_file() and p.suffix.lower() in EXTS]
    for sid in sorted(shot_ids, key=len, reverse=True):
        for p in files:
            stem = p.name[: -len(p.suffix)]
            if stem == sid:
                by_id.setdefault(sid, []).append(("", p))
            elif stem.startswith(sid) and len(stem) > len(sid) \
                    and not stem[len(sid)].isalnum():
                label = stem[len(sid):].lstrip("_- ")
                by_id.setdefault(sid, []).append((label, p))
    for sid in by_id:
        by_id[sid].sort(key=lambda lp: (_still_rank(lp[0]),
                                        lp[1].name))
    return by_id


def key_still(stills):
    for hint in KEY_LABEL_HINTS:
        for label, p in stills:
            if hint in label.lower():
                return p
    return stills[-1][1]


def cue_texts(cues):
    """Cue id -> spoken text, in either cue-file dialect
    (stability build, hardening (d)): the validator dialect
    {spans: [{id, text}]} and the episode-build dialect
    {sentences: [{id, text}]}. The pack used to read only
    'sentences', so packs built from validator-dialect inputs
    printed an empty SAYS line under every row."""
    out = {}
    for s in cues.get("spans", []) or []:
        if s.get("id"):
            out[s["id"]] = s.get("text", "")
    for s in cues.get("sentences", []) or []:
        if s.get("id"):
            out.setdefault(s["id"], s.get("text", ""))
    return out


def shot_sentence_ids(shot):
    nar = shot.get("narration") or {}
    ids = nar.get("cue_ids") or ([nar["cue_id"]] if nar.get("cue_id")
                                 else [])
    return ids or shot.get("narration_sentence_ids", [])


def shot_window_s(shot, fps):
    """(start, end) in seconds, in either shotlist dialect:
    start/end seconds (validator dialect) or start_frame/
    end_frame (episode-build dialect). The pack used to read
    only frames, so validator-dialect packs printed 0.0s-0.0s
    over every row."""
    if shot.get("start") is not None and shot.get("end") is not None:
        return float(shot["start"]), float(shot["end"])
    return (shot.get("start_frame", 0) / fps,
            shot.get("end_frame", 0) / fps)


def texts_of(manifest_shot):
    return {el["id"]: el.get("text", "")
            for el in manifest_shot.get("elements", [])
            if el.get("kind") in ("text", "credit")}


def build_questions(manifest, shotlist, cues, stills_by_shot):
    sentences = cue_texts(cues)
    man = {s["shot_id"]: s for s in manifest.get("shots", [])}
    questions = []
    for shot in shotlist.get("shots", []):
        sid = shot["shot_id"]
        template = shot.get("template", "")
        mshot = man.get(sid, {})
        texts = texts_of(mshot)
        key = key_still(stills_by_shot[sid]).name
        if template in NUMBERCARD_TEMPLATES:
            amount = next((t for i, t in texts.items()
                           if i.endswith(":value")), "")
            line = next((t for i, t in texts.items()
                         if i.endswith(":value-label")), "")
            questions.append({
                "qid": f"Q-{sid}", "shot_id": sid,
                "template": template, "key_still": key,
                "question": (
                    "The number card has finished counting. What "
                    "amount does the card show, and what does the "
                    "line under the amount say?"),
                "expected": {"amount": amount, "line": line}})
        elif template == "MapShot":
            title = next((t for i, t in texts.items()
                          if i.endswith(":label")), "")
            lines = [sentences.get(i, "") for i in
                     shot_sentence_ids(shot)]
            questions.append({
                "qid": f"Q-{sid}", "shot_id": sid,
                "template": template, "key_still": key,
                "question": (
                    "The map's line has finished drawing. "
                    "Describe the route it draws: where does it "
                    "start, where does it end, and does it travel "
                    "over land or by sea? What does the map's "
                    "title say?"),
                "expected": {"title": title,
                             "narration": [t for t in lines if t]}})
        elif template in CHART_TEMPLATES:
            title = next((t for i, t in texts.items()
                          if i.endswith(":title")), "")
            if not title:
                title = ((shot.get("props") or {}).get("title")
                         or {}).get("text", "")
            values = [t for i, t in texts.items()
                      if ":seg-" in i or i.endswith(":total")]
            expected = {"title": title, "values": values}
            if template == "ShareDonut":
                # Stability build, hardening (d): the donut's
                # readings live in its legend + centre total,
                # whose manifest elements carry neither ':seg-'
                # nor ':total' ids — the extractor read nothing
                # and E7's Q-E7_48 expected came out EMPTY. The
                # shotlist props are the data of record: segment
                # label + valueText pairs and the centre total.
                chart = (shot.get("props") or {}).get("chart") or {}
                segs = chart.get("segments") or []
                if segs:
                    expected["values"] = [
                        f"{sg.get('label', '')} "
                        f"{sg.get('valueText', '')}".strip()
                        for sg in segs]
                total = chart.get("total") or {}
                if total:
                    expected["total"] = (
                        f"{total.get('label', '')} "
                        f"{total.get('valueText', '')}".strip())
            questions.append({
                "qid": f"Q-{sid}", "shot_id": sid,
                "template": template, "key_still": key,
                "question": (
                    "The chart is complete. What does its title "
                    "say, and what values does it show?"),
                "expected": expected})
        elif template == "DossierCastGrid":
            # Storytelling cast card (2027-01-01): the props are
            # the data of record (the card paints them verbatim).
            members = (shot.get("props") or {}).get("members") or []
            questions.append({
                "qid": f"Q-{sid}", "shot_id": sid,
                "template": template, "key_still": key,
                "question": (
                    "The cast card is complete. Which people does it "
                    "show, and what role and status does each carry?"),
                "expected": {"people": [
                    {"name": m.get("name", ""), "role": m.get("role", ""),
                     "status": (m.get("status") or {}).get("label", "")}
                    for m in members if isinstance(m, dict)]}})
        elif template == "PrimaryArtifactCard":
            props = shot.get("props") or {}
            questions.append({
                "qid": f"Q-{sid}", "shot_id": sid,
                "template": template, "key_still": key,
                "question": (
                    "The artifact card is complete. What kind of "
                    "document is it (post, email, headline or filing), "
                    "and which words are highlighted?"),
                "expected": {"variant": props.get("variant", ""),
                             "highlight": props.get("highlightPhrase", ""),
                             "source": props.get("source", "")}})
        elif template == "FlowNetworkDiagram":
            # Second storytelling set (2027-01-01): the props are the
            # data of record (the diagram paints them verbatim).
            props = shot.get("props") or {}
            questions.append({
                "qid": f"Q-{sid}", "shot_id": sid,
                "template": template, "key_still": key,
                "question": (
                    "The flow diagram is complete. Which parties does it "
                    "connect, in what order, and which link is broken?"),
                "expected": {
                    "nodes": [n.get("label", "") for n in
                              props.get("nodes") or [] if isinstance(n, dict)],
                    "broken": [e.get("label", "") for e in
                               props.get("edges") or []
                               if isinstance(e, dict) and e.get("broken")],
                    "source": props.get("source", "")}})
        elif template == "MapLocationZoom":
            props = shot.get("props") or {}
            questions.append({
                "qid": f"Q-{sid}", "shot_id": sid,
                "template": template, "key_still": key,
                "question": (
                    "The map has landed. Which place is pinned, and what "
                    "date and caption does its card show?"),
                "expected": {"stops": [
                    {"name": st.get("name", ""), "date": st.get("date", ""),
                     "caption": st.get("caption", "")}
                    for st in props.get("stops") or []
                    if isinstance(st, dict)]}})
        elif template == "CodeSpecTerminal":
            props = shot.get("props") or {}
            questions.append({
                "qid": f"Q-{sid}", "shot_id": sid,
                "template": template, "key_still": key,
                "question": (
                    "The code window is complete. Which file or document "
                    "is it, and which token on which line is marked?"),
                "expected": {"windowTitle": props.get("windowTitle", ""),
                             "marks": [
                                 {"line": h.get("line"),
                                  "match": h.get("match", "")}
                                 for h in props.get("highlights") or []
                                 if isinstance(h, dict)],
                             "source": props.get("source", "")}})
    return questions


def draw_sheet(rows, out_path, header):
    height = HEADER_H + sum(r[3] for r in rows) + MARGIN
    img = Image.new("RGB", (SHEET_W, height), BG)
    d = ImageDraw.Draw(img)
    d.text((MARGIN, 18), header, font=F_TITLE, fill=GOLD)
    y = HEADER_H
    for sid, template, span, row_h, stills, says in rows:
        d.rectangle([MARGIN, y, SHEET_W - MARGIN, y + row_h - 8],
                    fill=PANEL)
        d.text((MARGIN + 14, y + 6),
               f"{sid} — {template} — {span}",
               font=F_ROW, fill=INK)
        x = MARGIN + 14
        ty = y + ROW_TITLE_H
        for _label, p in stills:
            try:
                im = Image.open(p).convert("RGB")
            except Exception:
                # v2.11 (Class M1, F-45): a still that cannot
                # be opened used to vanish from the sheet
                # silently — the pack then bound a review of
                # fewer frames than the episode has. Record
                # it; main() reports the build INCOMPLETE.
                _UNOPENABLE.append(str(p))
                continue
            im.thumbnail((THUMB_W, THUMB_H))
            img.paste(im, (x, ty))
            x += THUMB_W + 14
            if x + THUMB_W > SHEET_W - MARGIN:
                break
        sy = ty + THUMB_H + 6
        for line in wrap(d, "SAYS: " + says, F_BODY,
                         SHEET_W - 2 * MARGIN - 28)[:3]:
            d.text((MARGIN + 14, sy), line, font=F_BODY, fill=MUTED)
            sy += 24
        y += row_h
    img.save(out_path, quality=90)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills-dir", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--shotlist", required=True)
    ap.add_argument("--cues", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    stills_dir = Path(args.stills_dir)
    out_dir = Path(args.out)
    try:
        manifest_raw = Path(args.manifest).read_bytes()
        shotlist_raw = Path(args.shotlist).read_bytes()
        manifest = json.loads(manifest_raw)
        shotlist = json.loads(shotlist_raw)
        cues_raw = Path(args.cues).read_bytes()
        cues = json.loads(cues_raw)
    except (OSError, ValueError) as exc:
        print(f"build_stills_pack: cannot read inputs: {exc}")
        return 1
    if not stills_dir.is_dir():
        print(f"build_stills_pack: stills dir missing: {stills_dir}")
        return 1

    shots = shotlist.get("shots", [])
    ids = [s["shot_id"] for s in shots]
    by_shot = shot_stills(stills_dir, ids)
    missing = [sid for sid in ids if sid not in by_shot]
    if missing:
        print("build_stills_pack: FAIL — shots without stills: "
              + ", ".join(missing))
        return 1

    sentences = cue_texts(cues)
    man = {s["shot_id"]: s for s in manifest.get("shots", [])}
    fps = (manifest.get("env") or {}).get("fps", 30)

    rows = []
    shots_detail = []
    for shot in shots:
        sid = shot["shot_id"]
        start, end = shot_window_s(shot, fps)
        says = " ".join(sentences.get(i, "") for i in
                        shot_sentence_ids(shot))
        row_h = ROW_TITLE_H + THUMB_H + 6 + STRIP_H + ROW_GAP
        rows.append((sid, shot.get("template", ""),
                     f"{start:.1f}s–{end:.1f}s", row_h,
                     by_shot[sid], says.strip()))
        shots_detail.append({
            "shot_id": sid, "template": shot.get("template", ""),
            "span": f"{start:.1f}s–{end:.1f}s",
            "says": says.strip(),
            "stills": [p.name for _label, p in by_shot[sid]]})

    out_dir.mkdir(parents=True, exist_ok=True)
    per_sheet = 3
    sheet_records = []
    for i in range(0, len(rows), per_sheet):
        chunk = rows[i:i + per_sheet]
        name = f"sheet-{i // per_sheet:02d}.jpg"
        header = (f"STILLS PACK — shots "
                  f"{chunk[0][0]} … {chunk[-1][0]} "
                  f"({len(rows)} shots total)")
        draw_sheet(chunk, out_dir / name, header)
        sheet_records.append({
            "file": name,
            "sha256": sha256_bytes((out_dir / name).read_bytes())})

    questions = build_questions(manifest, shotlist, cues, by_shot)
    q_bytes = (json.dumps({"questions": questions}, indent=1,
                          ensure_ascii=False) + "\n").encode()
    (out_dir / "questions.json").write_bytes(q_bytes)

    pack = {
        "tool": "build_stills_pack.py",
        "inputs": {
            "manifest_sha256": sha256_bytes(manifest_raw),
            "shotlist_sha256": sha256_bytes(shotlist_raw),
            "cues_sha256": sha256_bytes(cues_raw),
            # Pre-render pack: no film exists yet. Explicit
            # null, never absent — the final binding to the
            # exact film hash is proven by
            # scripts/release_evidence_gate.py, which refuses
            # a pack whose shotlist/manifest inputs differ
            # from the packet the film was rendered from
            # (audit 2026-12-15).
            "film_sha256": None},
        "shots": len(rows),
        "shots_detail": shots_detail,
        "sheets": sheet_records,
        "questions_file": "questions.json",
        "questions_sha256": sha256_bytes(q_bytes),
        "questions": len(questions),
    }
    pack_bytes = (json.dumps(pack, indent=1) + "\n").encode()
    (out_dir / "pack.json").write_bytes(pack_bytes)
    print(f"stills pack: {len(rows)} shots, "
          f"{len(sheet_records)} sheets, {len(questions)} muted-"
          f"probe questions; pack_sha256 "
          f"{sha256_bytes(pack_bytes)}")
    if _UNOPENABLE:
        # v2.11 (Class M1, F-45): the pack was written, but it
        # does not show every still — the build is INCOMPLETE
        # (exit 3) and no consumer may treat it as complete.
        print(f"INCOMPLETE: {len(_UNOPENABLE)} still(s) could "
              f"not be opened and are missing from the "
              f"sheets: {', '.join(_UNOPENABLE)}")
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
