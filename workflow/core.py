"""Workflow v1: hash-derived status, pull queue, maker-checker gate.

Truth rules (consult 2026-12-18, Duck Opus + ML.ai Opus + owner forwards):
- Status is a pure function of file hashes + checker reports + catalogue
  platform facts (video_id). Typed stage/status fields in packets are
  never read as truth.
- A checker verdict is valid only while every input hash it bound still
  matches the file on disk; any edit makes it STALE automatically.
- The checker is read-only over the packet and refuses to write its
  report inside the packet (maker-checker separation).
- Existing seal/ledger machinery is untouched (freeze); this layer only
  reads. Deletion of old machinery is a later, separate decision.
"""
import csv, hashlib, io, json, re
from pathlib import Path

PACKET_ARTIFACTS = ("narration.md", "shotlist.json", "claim-ledger.csv",
                    "packaging.md", "pool.json")
INTERNAL_ID = re.compile(r"\(C\d{2,}\)|\bclaim[_ ]?id\b", re.I)
YEAR_OR_URL = re.compile(r"https?://|\b(1[6-9]|20)\d\d\b")

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def packet_hashes(packet):
    packet = Path(packet)
    return {n: sha256_file(packet / n) for n in PACKET_ARTIFACTS
            if (packet / n).is_file()}

def load_catalogue(root):
    return json.loads((Path(root) / "docs/series-catalogue.json")
                      .read_text(encoding="utf-8"))

# ---------------- checker (read-only over packet) ----------------

def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)

def _norm(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower()).split()

def check_packet(packet, catalogue):
    """Return report dict. Reads only; never writes into packet."""
    packet = Path(packet)
    checks = []
    def add(cid, ok, detail):
        checks.append({"id": cid, "pass": bool(ok), "detail": detail})

    # 1. claims sourced (proven catch: unsourced/wrong figures reached lock)
    ledger = packet / "claim-ledger.csv"
    if not ledger.is_file():
        add("claims_sourced", False, "claim-ledger.csv missing")
    else:
        rows = list(csv.DictReader(io.StringIO(
            ledger.read_text(encoding="utf-8", errors="replace"))))
        bad = [r.get("claim_id", "?") for r in rows
               if len((r.get("source") or "").strip()) < 8
               or (r.get("source") or "").strip().lower()
               in ("tbd", "unknown", "none", "n/a")]
        add("claims_sourced", rows and not bad,
            f"{len(rows)} claims, unsourced: {bad or 'none'}")

    shotlist_p = packet / "shotlist.json"
    shots, shot_texts = [], []
    if shotlist_p.is_file():
        try:
            data = json.loads(shotlist_p.read_text(encoding="utf-8"))
            shots = data.get("shots", [])
            shot_texts = list(_strings(data))
        except json.JSONDecodeError as e:
            add("shotlist_parse", False, str(e))

    # 2. internal claim-id leak onto screen (proven catch: E22 "(C04)")
    leaks = [t for t in shot_texts if INTERNAL_ID.search(t)]
    add("no_internal_id_leak", shotlist_p.is_file() and not leaks,
        f"leaks: {leaks[:3] or 'none'}")

    # 3. EndCard names queue head / in-production, never published (E11)
    queue = catalogue.get("queue") or []
    allowed = {(queue[0].get("card_title") or "").lower()} if queue else set()
    ip = catalogue.get("in_production") or {}
    if ip.get("card_title"):
        allowed.add(ip["card_title"].lower())
    published = {e.get("topic", "").lower()
                 for e in catalogue.get("published", [])}
    titles = [str(s.get("props", {}).get("card", {}).get("title", ""))
              for s in shots if "endcard" in str(s.get("template", "")).lower()]
    ok = bool(titles) and all(t.lower() in allowed for t in titles) \
        and not any(t.lower() in published for t in titles)
    add("endcard_queue_head", ok,
        f"allowed={sorted(allowed)} endcard_titles={titles}")

    # 4. quote cards verbatim in narration (proven catch class)
    narration_p = packet / "narration.md"
    narration = narration_p.read_text(encoding="utf-8", errors="replace") \
        if narration_p.is_file() else ""
    narr_words = " ".join(_norm(narration))
    quotes = []
    for s in shots:
        if "quote" in str(s.get("template", "")).lower():
            q = s.get("props", {}).get("quote", {}).get("text", "")
            if len(q.split()) >= 5:
                quotes.append(q)
    missing = [q for q in quotes if " ".join(_norm(q)) not in narr_words]
    add("quotes_verbatim", narration and not missing,
        f"{len(quotes)} quotes, missing: {missing[:2] or 'none'}")

    # 5. narration runtime in documentary range (~150 wpm, 5-16 min)
    words = len(narration.split())
    add("narration_runtime", 750 <= words <= 2400, f"{words} words")

    # 6. shotlist contiguous, no gaps/overlaps/dead zero shots (sync class)
    bad = []
    prev_end = 0.0
    for s in shots:
        if abs(float(s.get("start", -1)) - prev_end) > 0.05 \
                or float(s.get("duration_s", 0)) <= 0:
            bad.append(s.get("shot_id", "?"))
        prev_end = float(s.get("end", prev_end))
    add("shotlist_contiguous", shots and not bad,
        f"{len(shots)} shots, breaks: {bad[:5] or 'none'}")

    return {"packet": packet.name,
            "input_hashes": packet_hashes(packet),
            "checks": checks,
            "pass": all(c["pass"] for c in checks)}

def verdict_for(packet, reports_dir):
    """PASS/FAIL only if a report binds exactly the current hashes."""
    current = packet_hashes(packet)
    reports = Path(reports_dir)
    if reports.is_dir():
        for rp in sorted(reports.glob("*.json")):
            try:
                rep = json.loads(rp.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if rep.get("packet") == Path(packet).name:
                if rep.get("input_hashes") == current:
                    return "PASS" if rep.get("pass") else "FAIL"
                return "STALE"
    return "UNVERIFIED"

# ---------------- status (hash-derived) ----------------

def status(root):
    root = Path(root)
    cat = load_catalogue(root)
    lines = []
    for e in cat.get("published", []):
        lines.append(f"E{e['n']} PUBLISHED {e.get('video_id','?')} {e['topic']}")
    for e in cat.get("scheduled", []):
        lines.append(f"E{e['n']} SCHEDULED {e.get('video_id','?')} "
                     f"{e.get('publish_at','?')} {e['topic']}")
    ip = cat.get("in_production") or {}
    if ip:
        packets = sorted((root / "docs/ledger/task").glob(
            f"e{ip['n']}-*")) if (root / "docs/ledger/task").is_dir() else []
        if packets:
            hashes = packet_hashes(packets[0])
            verdict = verdict_for(packets[0], root / "workflow/reports")
            lines.append(f"E{ip['n']} IN_PRODUCTION checker={verdict} "
                         f"artifacts={len(hashes)} {ip['topic']}")
            for name, h in sorted(hashes.items()):
                lines.append(f"  {name} sha256:{h[:12]}")
        else:
            lines.append(f"E{ip['n']} IN_PRODUCTION checker=UNVERIFIED "
                         f"artifacts=0 (no packet on this branch) {ip['topic']}")
    for i, q in enumerate(cat.get("queue", [])):
        lines.append(f"QUEUE[{i}] {q.get('topic')} card={q.get('card_title')}")
    return "\n".join(lines)

# ---------------- next (pull queue, WIP = 2) ----------------

def next_task(root):
    """One next task. Slots: Finishing (in production) + Preparing (queue
    head). Blocked Finishing never idles the agent: pull Preparing."""
    root = Path(root)
    cat = load_catalogue(root)
    ip = cat.get("in_production") or {}
    queue = cat.get("queue", [])
    verdict = "UNVERIFIED"
    if ip and (root / "docs/ledger/task").is_dir():
        packets = sorted((root / "docs/ledger/task").glob(f"e{ip['n']}-*"))
        if packets:
            verdict = verdict_for(packets[0], root / "workflow/reports")
    if ip and verdict != "PASS":
        return (f"NEXT finishing: E{ip['n']} {ip['topic']} "
                f"(checker={verdict}; run: ./run check <packet>)")
    if queue:
        q = queue[0]
        return (f"NEXT preparing: {q.get('topic')} "
                f"(pitch/script; card={q.get('card_title')})")
    return "NEXT shorts: from last approved master (queue empty)"
