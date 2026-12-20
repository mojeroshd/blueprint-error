#!/usr/bin/env python3
"""FROZEN FORMAT v1 — negative tests for tools/unexpected_text_scan.py.

The scan is a triage instrument, so its failure modes are scoped
wrong, not gates wrongly red:

  * a still carrying an undeclared word (the E7 running-head
    shape, drawn as plain text) -> exit 0, the word flagged, the
    declared words not flagged
  * a still carrying only declared words -> exit 0, no flags
  * no stills mapped at all -> exit 1, SCAN EMPTY (an empty scan
    must never look like a clean one)
  * only a document shot mapped -> exit 1, SCAN EMPTY (document
    shots are out of scope by design)
  * period-signage triage with no source photograph -> exit 4
    (classification alone never clears, CR PR #8)
  * period-signage triage whose word OCRs from the source
    photograph under assets/ beside the pool -> exit 0
  * certifying run over unverified stills (bare declared
    --film-sha256, or stills absent from the bound pack)
    -> exit 4, no film_sha256/triaged status recorded;
    old clean stills beside a new film flag the film's
    own text, because judged frames are extracted from
    --film (CR PR #8 review 6425046859)
  * complete HOUSEKEEPING painted, OCR-split into
    HOUSE/KEEPING (split established from scan_still
    evidence) -> no flag under the declared word

Usage: python3 tools/text_scan_negative_tests.py (exit 0 = pass)
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


def run(args):
    return subprocess.run([sys.executable, *args], capture_output=True,
                          text=True)


def make_still(path, lines):
    img = Image.new("RGB", (1280, 720), (196, 188, 170))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 64)
    except OSError:
        font = ImageFont.load_default(size=64)
    y = 80
    for line in lines:
        d.text((90, y), line, fill=(30, 28, 24), font=font)
        y += 120
    img.save(path)


def make_film(still, path):
    """Encode a still as a 2 s 30 fps film; return its
    measured sha256 (the triage binding hash)."""
    import hashlib
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-loop", "1",
         "-framerate", "30", "-i", str(still), "-t", "2",
         "-c:v", "libx264", "-pix_fmt", "yuv420p",
         str(path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-300:]
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_still_at(path, text, xy, size=64):
    img = Image.new("RGB", (1280, 720), (196, 188, 170))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            size)
    except OSError:
        font = ImageFont.load_default(size=size)
    d.text(xy, text, fill=(30, 28, 24), font=font)
    img.save(path)


def main() -> int:
    failures = []

    def expect(name, cond, detail=""):
        print(("PASS " if cond else "FAIL ") + name
              + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            failures.append(name)

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        manifest = {"env": {"width": 960, "height": 540, "fps": 30},
                    "shots": [
                        {"shot_id": "S1", "template": "NumberCard",
                         "elements": [
                             {"id": "S1:value", "kind": "text",
                              "text": "REGISTERED TREASURE"},
                             {"id": "S1:credit", "kind": "credit",
                              "text": "Harper's Weekly — Oct. 3, 1857"}]},
                        {"shot_id": "S2", "template": "DocPage",
                         "elements": [
                             {"id": "S2:doc", "kind": "doc",
                              "text": ""}]}]}
        shotlist = {"shots": [
            {"shot_id": "S1", "template": "NumberCard",
             "asset_id": "a1", "start": 0, "end": 2},
            {"shot_id": "S2", "template": "DocPage",
             "asset_id": "a2", "start": 2, "end": 4}]}
        pool = {"assets": {
            "a1": {"content_class": "photograph",
                   "file": "a1-source.png",
                   "identity_as_read": "A crowd of miners dancing",
                   "credit": "Harper's Weekly — Oct. 3, 1857",
                   "narration_line": "The registered treasure"},
            "a2": {"content_class": "document",
                   "identity_as_read": "A newspaper page",
                   "credit": "Harper's Weekly",
                   "narration_line": "The lists of the drowned"}}}
        pm = td / "manifest.json"; pm.write_text(json.dumps(manifest))
        ps = td / "shotlist.json"; ps.write_text(json.dumps(shotlist))
        pp = td / "pool.json"; pp.write_text(json.dumps(pool))
        base = [str(HERE / "unexpected_text_scan.py"),
                "--manifest", str(pm), "--shotlist", str(ps),
                "--pool", str(pp)]

        stray = td / "stray.png"
        make_still(stray, ["HOUSEKEEPING.", "REGISTERED TREASURE"])
        smap = td / "map.json"
        smap.write_text(json.dumps({"S1": [str(stray)]}))
        r = run(base + ["--stills-map", str(smap)])
        expect("scan flags the undeclared word, not the declared ones",
               r.returncode == 0 and "HOUSEKEEPING" in r.stdout
               and "FLAG S1: REGISTERED" not in r.stdout
               and "FLAG S1: TREASURE" not in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])

        clean = td / "clean.png"
        make_still(clean, ["REGISTERED TREASURE"])
        smap.write_text(json.dumps({"S1": [str(clean)]}))
        r = run(base + ["--stills-map", str(smap)])
        expect("scan passes a still with only declared words",
               r.returncode == 0 and "FLAG" not in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])

        smap.write_text(json.dumps({}))
        r = run(base + ["--stills-map", str(smap)])
        expect("scan with no stills fails closed (SCAN EMPTY)",
               r.returncode == 1 and "SCAN EMPTY" in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])

        doc = td / "doc.png"
        make_still(doc, ["HOUSEKEEPING."])
        smap.write_text(json.dumps({"S2": [str(doc)]}))
        r = run(base + ["--stills-map", str(smap)])
        expect("scan of only a document shot fails closed (SCAN EMPTY)",
               r.returncode == 1 and "SCAN EMPTY" in r.stdout,
               r.stdout[-300:] + r.stderr[-200:])

        # Period-signage triage (CR PR #8): the classification
        # alone must not clear the HOUSEKEEPING flag; the word
        # must OCR from the source photograph. The film is a
        # real encoded mp4 of the stray still; judged frames
        # are extracted from it (--film), and the triage
        # record binds to its measured hash.
        import hashlib
        film = td / "film.mp4"
        sha = make_film(stray, film)
        triage = td / "text-triage.json"
        triage.write_text(json.dumps({
            "film_sha256": sha,
            "entries": [{"shot_id": "S1",
                         "word": "HOUSEKEEPING",
                         "classification": "period-signage",
                         "reason": "running head on the "
                                   "source engraving"}]}))
        # Explicit moment: a still with no recognized
        # moment fails the film scan INCOMPLETE (review
        # 6432180098), never substituted probes.
        smap.write_text(json.dumps({"S1": [{
            "path": str(stray), "timestamp_s": 1.0}]}))
        r = run(base + ["--stills-map", str(smap),
                        "--require-triage",
                        "--triage", str(triage),
                        "--film", str(film)])
        expect("period-signage without source photo blocks",
               r.returncode == 4 and "TRIAGE blocked" in r.stdout,
               r.stdout[-400:] + r.stderr[-200:])

        (td / "assets").mkdir()
        make_still(td / "assets" / "a1-source.png",
                   ["HOUSEKEEPING."])
        r = run(base + ["--stills-map", str(smap),
                        "--require-triage",
                        "--triage", str(triage),
                        "--film", str(film)])
        expect("period-signage readable on source photo clears",
               r.returncode == 0 and "TRIAGE triaged" in r.stdout,
               r.stdout[-400:] + r.stderr[-200:])

        # Film binding (CR PR #8 review 6425046859):
        # unverified stills must not certify. (a) Bare
        # declared --film-sha256 over clean stills blocks
        # and records no film hash / triaged status.
        out = td / "scan-out.json"
        smap.write_text(json.dumps({"S1": [{
            "path": str(clean), "timestamp_s": 1.0}]}))
        empty_triage = td / "empty-triage.json"
        empty_triage.write_text(json.dumps(
            {"film_sha256": sha, "entries": []}))
        r = run(base + ["--stills-map", str(smap),
                        "--require-triage",
                        "--triage", str(empty_triage),
                        "--film-sha256", sha,
                        "--out", str(out)])
        rep = json.loads(out.read_text())
        expect("bare film-sha256 over unverified stills "
               "blocks, certifies nothing",
               r.returncode == 4
               and "TRIAGE blocked" in r.stdout
               and "film_sha256" not in rep
               and rep["film_binding"]["verified"] is False
               and rep["triage"]["status"] == "blocked"
               and rep["shots"] == {},
               r.stdout[-400:] + str(rep)[:300])
        # (b) Old clean stills beside the new film: the
        # judged frames are extracted from the film, so
        # its HOUSEKEEPING flags and blocks untriaged.
        r = run(base + ["--stills-map", str(smap),
                        "--require-triage",
                        "--triage", str(empty_triage),
                        "--film", str(film),
                        "--out", str(out)])
        rep = json.loads(out.read_text())
        expect("old clean stills do not certify new film; "
               "film text flags",
               r.returncode == 4
               and "FLAG S1: HOUSEKEEPING" in r.stdout
               and rep.get("film_sha256") == sha
               and rep["film_binding"] == {
                   "verified": True,
                   "method": "film-extracted-frames",
                   "problems": []}
               and rep["shots"]["S1"]["usable_words_read"]
               > 0,
               r.stdout[-400:] + str(rep)[:300])
        # (c) Pack route (CR PR #8 review 6426069946):
        # pack records alone never certify film
        # provenance, even when stills hash to the
        # bound pack and the declared film digest is
        # correct; pack + --film verifies the pack,
        # then judges frames extracted from the film.
        # A still the pack does not show blocks with
        # no certifying binding. (Pack shape is
        # build_stills_pack's pack.json; its production
        # is proven by stills_pack tests.)
        pack = {"tool": "build_stills_pack.py",
                "inputs": {
                    "film_sha256": sha,
                    "shotlist_sha256": hashlib.sha256(
                        ps.read_bytes()).hexdigest(),
                    "manifest_sha256": hashlib.sha256(
                        pm.read_bytes()).hexdigest()},
                "shots_detail": [{
                    "shot_id": "S1",
                    "stills": [stray.name],
                    "stills_sha256": {
                        stray.name: hashlib.sha256(
                            stray.read_bytes())
                        .hexdigest()}}]}
        pack_path = td / "pack.json"
        pack_path.write_text(json.dumps(pack))
        smap.write_text(json.dumps({"S1": [{
            "path": str(stray), "timestamp_s": 1.0}]}))
        r = run(base + ["--stills-map", str(smap),
                        "--require-triage",
                        "--triage", str(triage),
                        "--film-sha256", sha,
                        "--stills-pack", str(pack_path),
                        "--out", str(out)])
        rep = json.loads(out.read_text())
        expect("pack records alone do not certify film "
               "provenance",
               r.returncode == 4
               and "TRIAGE blocked" in r.stdout
               and "film_sha256" not in rep
               and rep["film_binding"]["verified"] is False,
               r.stdout[-400:] + str(rep)[:300])
        r = run(base + ["--stills-map", str(smap),
                        "--require-triage",
                        "--triage", str(triage),
                        "--film", str(film),
                        "--stills-pack", str(pack_path),
                        "--out", str(out)])
        rep = json.loads(out.read_text())
        expect("pack plus film judges film frames and "
               "triage clears",
               r.returncode == 0
               and "TRIAGE triaged" in r.stdout
               and rep["film_binding"]["method"]
               == "film-extracted-frames"
               and rep.get("film_sha256") == sha,
               r.stdout[-400:] + str(rep)[:300])
        smap.write_text(json.dumps({"S1": [str(clean)]}))
        r = run(base + ["--stills-map", str(smap),
                        "--require-triage",
                        "--triage", str(empty_triage),
                        "--film-sha256", sha,
                        "--stills-pack", str(pack_path),
                        "--out", str(out)])
        rep = json.loads(out.read_text())
        expect("still absent from bound pack blocks, "
               "certifies nothing",
               r.returncode == 4
               and "TRIAGE blocked" in r.stdout
               and "film_sha256" not in rep
               and rep["film_binding"]["verified"] is False,
               r.stdout[-400:] + str(rep)[:300])

        # Pack generation race (CR PR #8 review
        # 6431004957, architecture): validation read
        # pack.json, then coordinate selection opened it
        # again without the reader lock — a concurrent
        # rebuild between the reads could swap the
        # generation, so moments from a successor pack
        # (which may no longer record the accepted
        # still's digest) certified the scan. Validation
        # and coordinate selection must resolve from one
        # snapshot taken under the reader lock, with the
        # referenced stills stable while they resolve.
        # Generation 1 accepts a renamed still by digest
        # and records its probe at 0.5 s; generation 2
        # drops that digest and moves the labelled
        # moment to 1.5 s. Resolving generation 1, then
        # publishing generation 2, must leave the
        # resolved coordinates at generation 1's moment;
        # and while resolution hashes the referenced
        # still, an exclusive pack lock (a publisher)
        # must be refused.
        import fcntl
        import os
        sys.path.insert(0, str(HERE))
        import unexpected_text_scan as _uts_pack
        pack_dir = td / "race-pack"
        pack_dir.mkdir()
        renamed = pack_dir / "renamed-still.png"
        renamed.write_bytes(stray.read_bytes())
        gen1 = {"tool": "build_stills_pack.py",
                "inputs": {
                    "film_sha256": sha,
                    "shotlist_sha256": hashlib.sha256(
                        ps.read_bytes()).hexdigest(),
                    "manifest_sha256": hashlib.sha256(
                        pm.read_bytes()).hexdigest()},
                "shots_detail": [{
                    "shot_id": "S1",
                    "stills": ["S1__final-aaaaaaaaaaaa.png"],
                    "stills_sha256": {
                        "S1__final-aaaaaaaaaaaa.png":
                            hashlib.sha256(
                                stray.read_bytes())
                            .hexdigest()},
                    "probes": [{
                        "label": "final",
                        "file":
                            "S1__final-aaaaaaaaaaaa.png",
                        "timestamp_s": 0.5,
                        "frame_in_shot": 15}]}]}
        (pack_dir / "pack.json").write_text(
            json.dumps(gen1))
        _race_stills = {"S1": [{
            "path": renamed, "timestamp_s": None,
            "frame_in_shot": None, "label": None}]}
        _lock_states = []
        _real_sha = _uts_pack._sha256_file

        def _sha_probe_lock(path):
            _fd = os.open(pack_dir, os.O_RDONLY)
            try:
                try:
                    fcntl.flock(
                        _fd,
                        fcntl.LOCK_EX | fcntl.LOCK_NB)
                    _lock_states.append("publisher-in")
                    fcntl.flock(_fd, fcntl.LOCK_UN)
                except BlockingIOError:
                    _lock_states.append("publisher-out")
            finally:
                os.close(_fd)
            return _real_sha(path)

        _uts_pack._sha256_file = _sha_probe_lock
        try:
            _problems, _coords, _snapshot = \
                _uts_pack._resolve_stills_pack(
                    pack_dir, film_sha256=sha,
                    shotlist_sha256=hashlib.sha256(
                        ps.read_bytes()).hexdigest(),
                    manifest_sha256=hashlib.sha256(
                        pm.read_bytes()).hexdigest(),
                    stills=_race_stills,
                    judged_sids=["S1"])
        finally:
            _uts_pack._sha256_file = _real_sha
        gen2 = json.loads(json.dumps(gen1))
        gen2["shots_detail"][0]["stills_sha256"] = {
            "S1__final-bbbbbbbbbbbb.png": "0" * 64}
        gen2["shots_detail"][0]["probes"][0].update(
            file="S1__final-bbbbbbbbbbbb.png",
            timestamp_s=1.5, frame_in_shot=45)
        (pack_dir / "pack.json").write_text(
            json.dumps(gen2))
        # CR PR #8 review 6431424242: when pack
        # validation fails, coordinate selection stops —
        # resolving the invalid generation returns its
        # problems with NO coordinates, never moments
        # selected from a pack that did not verify.
        _bad_problems, _bad_coords, _bad_snapshot = \
            _uts_pack._resolve_stills_pack(
                pack_dir, film_sha256=sha,
                shotlist_sha256=hashlib.sha256(
                    ps.read_bytes()).hexdigest(),
                manifest_sha256=hashlib.sha256(
                    pm.read_bytes()).hexdigest(),
                stills=_race_stills,
                judged_sids=["S1"])
        expect("failed pack validation returns problems "
               "with no coordinates selected",
               bool(_bad_problems)
               and _bad_coords == {}
               and _bad_snapshot == gen2,
               f"problems={_bad_problems} "
               f"coords={_bad_coords}")
        expect("pack validation and coordinates resolve "
               "from one locked snapshot generation",
               _problems == []
               and _coords.get("S1")
               and _coords["S1"][0]["timestamp_s"] == 0.5
               and _snapshot == gen1
               and _lock_states
               and set(_lock_states)
               == {"publisher-out"},
               f"problems={_problems} coords={_coords} "
               f"locks={_lock_states}")

        # CLI filter (CR PR #8): metadata substring/fuzzy
        # matches must not suppress a separate recovered
        # word. HOUSE is a substring of metadata
        # HOUSEKEEPING, TREASURF one edit from metadata
        # TREASURE; neither is declared on screen, so
        # both stay flagged for triage. Exact declared
        # handling above is unchanged.
        manifest2 = json.loads(json.dumps(manifest))
        manifest2["shots"][0]["elements"][0]["text"] = \
            "REGISTERED VAULT"
        pool2 = json.loads(json.dumps(pool))
        pool2["assets"]["a1"]["identity_as_read"] = \
            "HOUSEKEEPING TREASURE weekly"
        pool2["assets"]["a1"]["narration_line"] = ""
        pm2 = td / "manifest2.json"
        pm2.write_text(json.dumps(manifest2))
        pp2 = td / "pool2.json"
        pp2.write_text(json.dumps(pool2))
        meta = td / "meta.png"
        make_still(meta, ["HOUSE", "TREASURF"])
        smap.write_text(json.dumps({"S1": [str(meta)]}))
        r = run([str(HERE / "unexpected_text_scan.py"),
                 "--manifest", str(pm2), "--shotlist", str(ps),
                 "--pool", str(pp2),
                 "--stills-map", str(smap)])
        expect("metadata substring/fuzzy cannot suppress "
               "recovered words",
               r.returncode == 0
               and "FLAG S1: HOUSE" in r.stdout
               and "FLAG S1: TREASURF" in r.stdout,
               r.stdout[-400:] + r.stderr[-200:])

        # Declared substring tolerance preserved, proven
        # as an OCR split of the COMPLETE rendered word
        # (CR PR #8 additional comment): every letter of
        # HOUSEKEEPING is painted, with a 10 px letterpress
        # gap after HOUSE; scan_still evidence must show
        # OCR splitting it into HOUSE/KEEPING at usable
        # confidence, and the CLI must not flag either
        # fragment under the declared word.
        manifest3 = json.loads(json.dumps(manifest))
        manifest3["shots"][0]["elements"][0]["text"] = \
            "HOUSEKEEPING"
        pm3 = td / "manifest3.json"
        pm3.write_text(json.dumps(manifest3))
        house = td / "house.png"
        img = Image.new("RGB", (1280, 720), (196, 188, 170))
        d = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/"
                "DejaVuSans-Bold.ttf", 64)
        except OSError:
            font = ImageFont.load_default(size=64)
        d.text((90, 80), "HOUSE", fill=(30, 28, 24),
               font=font)
        d.text((90 + d.textlength("HOUSE", font=font) + 10,
                80), "KEEPING", fill=(30, 28, 24),
               font=font)
        img.save(house)
        sys.path.insert(0, str(HERE))
        import unexpected_text_scan as _uts  # noqa: E402
        found = _uts.scan_still(house, min_conf=40.0)
        expect("complete HOUSEKEEPING OCR-splits into "
               "HOUSE/KEEPING (OCR evidence)",
               found.get("HOUSE", 0) >= 40
               and found.get("KEEPING", 0) >= 40
               and found.get("HOUSEKEEPING", 0) < 40,
               str({k: round(v) for k, v in found.items()
                    if v >= 20}))
        smap.write_text(json.dumps({"S1": [str(house)]}))
        r = run([str(HERE / "unexpected_text_scan.py"),
                 "--manifest", str(pm3), "--shotlist", str(ps),
                 "--pool", str(pp),
                 "--stills-map", str(smap)])
        expect("declared-word OCR-split tolerance preserved",
               r.returncode == 0 and "FLAG" not in r.stdout,
               r.stdout[-400:] + r.stderr[-200:])

        # Rendered edge word through real OCR + CLI
        # triage (CR PR #8 additional minor; the mock
        # edge-veto cases below are supplemental only):
        # HOUSEKEEPING rendered at the top frame edge,
        # straddling a tile boundary, undeclared — real
        # OCR coordinate conversion and edge collection
        # must surface it, and CLI triage must block on
        # the untriaged flag.
        edge = td / "edge.png"
        make_still_at(edge, "HOUSEKEEPING.", (300, 8))
        smap.write_text(json.dumps({"S1": [{
            "path": str(edge), "timestamp_s": 1.0}]}))
        edge_film = td / "edge-film.mp4"
        edge_sha = make_film(edge, edge_film)
        empty_triage = td / "empty-triage.json"
        empty_triage.write_text(json.dumps(
            {"film_sha256": edge_sha, "entries": []}))
        r = run(base + ["--stills-map", str(smap),
                        "--require-triage",
                        "--triage", str(empty_triage),
                        "--film", str(edge_film)])
        expect("rendered edge word flagged through real "
               "OCR and blocks CLI triage",
               r.returncode == 4
               and "FLAG S1: HOUSEKEEPING" in r.stdout
               and "TRIAGE blocked" in r.stdout,
               r.stdout[-400:] + r.stderr[-200:])

    # Edge-word veto (CR PR #8): HOUSE edge-dropped by two
    # tile passes (conf 80) is re-admitted unless a longer
    # recovered word meeting --min-conf overlaps its box.
    # ocr_words is monkeypatched at the scan_still
    # boundary: whole-frame pass recovers the longer word,
    # two tile passes edge-drop HOUSE.
    sys.path.insert(0, str(HERE))
    import unexpected_text_scan as uts  # noqa: E402
    _real_ocr = uts.ocr_words
    _edge_box = (90.0, 80.0, 100.0, 30.0)

    def _scan_with(longer, conf, box):
        calls = [0]

        def fake_ocr(img, region=None, scale=1.0, frame=None,
                     psm=11, edge_words=None,
                     word_boxes=None):
            calls[0] += 1
            if calls[0] == 1:  # whole-frame pass
                if word_boxes is not None and box is not None:
                    word_boxes.setdefault(longer, []).append(
                        (box, conf))
                return {longer: conf}
            if calls[0] in (2, 3) and edge_words is not None:
                prev = edge_words.get("HOUSE")
                regions = prev[1] if prev else set()
                regions.add(region)
                edge_words["HOUSE"] = (80.0, regions,
                                       _edge_box)
            return {}

        uts.ocr_words = fake_ocr
        try:
            with tempfile.TemporaryDirectory() as td2:
                still = Path(td2) / "still.png"
                Image.new("RGB", (1280, 720)).save(still)
                return uts.scan_still(still, min_conf=40.0)
        finally:
            uts.ocr_words = _real_ocr

    _overlap_box = (90.0, 80.0, 220.0, 30.0)
    _far_box = (900.0, 600.0, 220.0, 30.0)
    found = _scan_with("HOUSEKEEPING", 20.0, _overlap_box)
    expect("weak longer read cannot veto edge word",
           found.get("HOUSE") == 80.0, str(found))
    found = _scan_with("HOUSEKEEPING", 80.0, _overlap_box)
    expect("strong overlapping longer read vetoes edge word",
           "HOUSE" not in found
           and found.get("HOUSEKEEPING") == 80.0, str(found))
    found = _scan_with("HOUSEKEEPING", 80.0, _far_box)
    expect("strong longer read elsewhere cannot veto edge word",
           found.get("HOUSE") == 80.0, str(found))
    found = _scan_with("OTHER", 20.0, _overlap_box)
    expect("weak overlapping box cannot veto edge word",
           found.get("HOUSE") == 80.0, str(found))

    print("TEXT SCAN NEGATIVE TESTS: " + ("FAIL" if failures else "PASS"))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
