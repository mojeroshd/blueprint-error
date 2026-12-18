"""Workflow v1: hash-derived status, pull queue, maker-checker gate.

Truth rules (consult 2026-12-18, Duck Opus + ML.ai Opus + owner forwards;
hardened after Opus findings same day):
- Status RECOMPUTES the checks on the packet files on disk. Checker
  reports are a cache/audit trail only: a forged or stale report can
  never make status PASS, because the verdict is re-derived, and the
  newest report is the only one whose freshness is reported.
- Typed stage/status fields in packets are never read as truth.
- The checker is read-only over the packet and refuses to write its
  report inside the packet (maker-checker separation).
- check_packet is total: malformed packet/catalogue input yields FAIL
  checks in the report, never an exception.
- Existing seal/ledger machinery is untouched (freeze); this layer only
  reads. Deletion of old machinery is a later, separate decision.
"""
import csv, hashlib, io, json, math, re
from pathlib import Path

PACKET_ARTIFACTS = ("narration.md", "shotlist.json", "claim-ledger.csv",
                    "packaging.md", "pool.json")
INTERNAL_ID = re.compile(r"[\(\[]C\d{2,}[\)\]]|\bclaim[_ ]?id\b", re.I)
# A source must be locatable: a URL, a year, a preserved excerpt path,
# or a document identifier carrying digits. "xxxxxxxxxxxx" is not a source.
SOURCE_LOCATOR = re.compile(
    r"https?://|\b(1[6-9]|20)\d\d\b|research/sources/|\b[A-Z]{2,}[- ]?\d")
PLACEHOLDER_SOURCES = ("tbd", "unknown", "none", "n/a", "source", "internet")
CLAIM_OK_STATUS = ("verified", "corrected")

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def packet_hashes(packet):
    packet = Path(packet)
    out = {}
    for n in PACKET_ARTIFACTS:
        p = packet / n
        try:
            if p.is_file():
                out[n] = sha256_file(p)
        except OSError:
            pass
    return out

def load_catalogue(root):
    try:
        cat = json.loads((Path(root) / "docs/series-catalogue.json")
                         .read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return cat if isinstance(cat, dict) else {}

def _list(v):
    return v if isinstance(v, list) else []

def _dict(v):
    return v if isinstance(v, dict) else {}

def _entries(cat, key):
    return [e for e in _list(_dict(cat).get(key)) if isinstance(e, dict)]

def _num(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return float(v) if math.isfinite(float(v)) else None

def _read(p):
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""

# ---------------- checker (read-only over packet, total) ----------------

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
    return re.sub(r"[^a-z0-9 ]", "", str(s).lower()).split()

def check_packet(packet, catalogue):
    """Return report dict. Reads only; never writes, never raises on
    malformed packet/catalogue content."""
    packet = Path(packet)
    catalogue = _dict(catalogue)
    checks = []
    def add(cid, ok, detail):
        checks.append({"id": cid, "pass": bool(ok), "detail": str(detail)})

    # 0. required artifacts present and non-empty (absence is never a pass)
    missing = [n for n in PACKET_ARTIFACTS
               if not (packet / n).is_file()
               or (packet / n).stat().st_size == 0]
    add("required_artifacts", not missing,
        f"missing/empty: {missing or 'none'}")

    # 1. claims sourced + verified (proven catch: unsourced figures at lock)
    ledger = packet / "claim-ledger.csv"
    if not ledger.is_file():
        add("claims_sourced", False, "claim-ledger.csv missing")
    else:
        try:
            rows = list(csv.DictReader(io.StringIO(_read(ledger))))
        except csv.Error as e:
            rows = []
            add("claims_sourced", False, f"claim-ledger.csv unparseable: {e}")
        if rows or not checks[-1]["id"] == "claims_sourced":
            bad, seen = [], set()
            for r in rows:
                r = _dict(r)
                cid = str(r.get("claim_id") or "").strip()
                claim = str(r.get("claim") or "").strip()
                source = str(r.get("source") or "").strip()
                status_ = str(r.get("status") or "").strip().lower()
                if (not cid or cid in seen or not claim
                        or len(source) < 12
                        or source.lower() in PLACEHOLDER_SOURCES
                        or not SOURCE_LOCATOR.search(source)
                        or status_ not in CLAIM_OK_STATUS):
                    bad.append(cid or "?")
                seen.add(cid)
            add("claims_sourced", bool(rows) and not bad,
                f"{len(rows)} claims, bad: {bad or 'none'}")

    shotlist_p = packet / "shotlist.json"
    shots, shot_texts, parse_ok = [], [], False
    if shotlist_p.is_file():
        try:
            data = json.loads(_read(shotlist_p))
            if isinstance(data, dict) and isinstance(data.get("shots"), list) \
                    and all(isinstance(s, dict) for s in data["shots"]):
                shots = data["shots"]
                shot_texts = list(_strings(data))
                parse_ok = True
            else:
                add("shotlist_parse", False,
                    "shotlist.json: shots must be a list of objects")
        except json.JSONDecodeError as e:
            add("shotlist_parse", False, str(e))
    else:
        add("shotlist_parse", False, "shotlist.json missing")

    # 2. internal claim-id leak onto screen (proven catch: E22 "(C04)")
    leaks = [t for t in shot_texts if INTERNAL_ID.search(t)]
    add("no_internal_id_leak", parse_ok and not leaks,
        f"leaks: {leaks[:3] or 'none'}")

    # 3. EndCard: exactly one, last shot, names the queue head only —
    # never the in-production or a published episode (E11 class).
    queue = _entries(catalogue, "queue")
    head = str(queue[0].get("card_title") or "").strip().lower() \
        if queue else ""
    forbidden = {str(e.get(k) or "").strip().lower()
                 for e in _entries(catalogue, "published")
                 + _entries(catalogue, "scheduled")
                 for k in ("topic", "card_title")}
    ip = _dict(catalogue.get("in_production"))
    forbidden |= {str(ip.get(k) or "").strip().lower()
                  for k in ("topic", "card_title")}
    forbidden.discard("")
    endcards = [(i, s) for i, s in enumerate(shots)
                if "endcard" in str(s.get("template") or "").lower()]
    titles = [str(_dict(_dict(s.get("props")).get("card"))
                  .get("title") or "").strip() for _, s in endcards]
    ok = (parse_ok and bool(head) and len(endcards) == 1
          and endcards[0][0] == len(shots) - 1
          and titles[0].lower() == head
          and titles[0].lower() not in forbidden)
    add("endcard_queue_head", ok,
        f"queue_head={head or 'none'} endcard_titles={titles}")

    # 4. quote cards verbatim in narration (proven catch class)
    narration = _read(packet / "narration.md")
    narr_words = " ".join(_norm(narration))
    quotes, bad_quotes = [], []
    for s in shots:
        if "quote" in str(s.get("template") or "").lower():
            q = _dict(_dict(s.get("props")).get("quote")).get("text")
            if not isinstance(q, str) or len(q.split()) < 3:
                bad_quotes.append(s.get("shot_id", "?"))
            else:
                quotes.append(q)
    missing_q = [q for q in quotes
                 if " ".join(_norm(q)) not in narr_words]
    add("quotes_verbatim",
        bool(narration) and not missing_q and not bad_quotes,
        f"{len(quotes)} quotes, missing: {missing_q[:2] or 'none'}, "
        f"empty/short: {bad_quotes or 'none'}")

    # 5. narration runtime in documentary range (~150 wpm, 5-16 min)
    words = len(narration.split())
    add("narration_runtime", 750 <= words <= 2400, f"{words} words")

    # 6. shotlist contiguous: numeric finite timings, end=start+duration,
    # no gaps/overlaps/zero shots, unique ids, templates named.
    bad, seen_ids, prev_end = [], set(), 0.0
    for s in shots:
        sid = s.get("shot_id")
        start, end, dur = (_num(s.get("start")), _num(s.get("end")),
                           _num(s.get("duration_s")))
        if (not isinstance(sid, str) or not sid or sid in seen_ids
                or not str(s.get("template") or "").strip()
                or start is None or end is None or dur is None
                or dur <= 0 or abs(start - prev_end) > 0.05
                or abs(end - (start + dur)) > 0.05):
            bad.append(str(sid or "?"))
        if isinstance(sid, str):
            seen_ids.add(sid)
        prev_end = end if end is not None else prev_end
    add("shotlist_contiguous", parse_ok and bool(shots) and not bad,
        f"{len(shots)} shots, breaks: {bad[:5] or 'none'}")

    return {"packet": packet.name,
            "input_hashes": packet_hashes(packet),
            "checks": checks,
            "pass": all(c["pass"] for c in checks)}

def _newest_report(packet, reports_dir):
    """Newest report naming this packet, or None. Malformed ignored."""
    reports = Path(reports_dir)
    best = None
    if reports.is_dir():
        for rp in reports.glob("*.json"):
            try:
                rep = json.loads(rp.read_text(encoding="utf-8"))
                mtime = rp.stat().st_mtime
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(rep, dict) \
                    and rep.get("packet") == Path(packet).name:
                if best is None or mtime > best[0]:
                    best = (mtime, rep)
    return best[1] if best else None

def report_freshness(packet, reports_dir):
    """FRESH/STALE/UNVERIFIED for the newest cached report. Cache only:
    freshness never decides the verdict when checks can be recomputed."""
    rep = _newest_report(packet, reports_dir)
    if rep is None:
        return "UNVERIFIED"
    return "FRESH" if rep.get("input_hashes") == packet_hashes(packet) \
        else "STALE"

def verdict_for(packet, reports_dir, catalogue=None):
    """PASS/FAIL recomputed from the files on disk when the catalogue is
    known; reports are cache only. Without a catalogue, fall back to the
    newest report, requiring its checks to agree with its pass flag."""
    if catalogue is not None:
        return "PASS" if check_packet(packet, catalogue)["pass"] else "FAIL"
    rep = _newest_report(packet, reports_dir)
    if rep is None:
        return "UNVERIFIED"
    if rep.get("input_hashes") != packet_hashes(packet):
        return "STALE"
    checks = _list(rep.get("checks"))
    consistent = bool(checks) and all(
        isinstance(c, dict) and c.get("pass") is True for c in checks)
    return "PASS" if rep.get("pass") is True and consistent else "FAIL"

# ---------------- status (recomputed, hash-derived) ----------------

def _packet_for(root, ep):
    task = Path(root) / "docs/ledger/task"
    if not task.is_dir() or ep.get("n") is None:
        return None
    packets = sorted(task.glob(f"e{ep['n']}-*"))
    packets = [p for p in packets if p.is_dir()]
    return packets[0] if packets else None

def status(root):
    root = Path(root)
    cat = load_catalogue(root)
    if not cat:
        return "CATALOGUE MISSING/MALFORMED docs/series-catalogue.json"
    lines = []
    for e in _entries(cat, "published"):
        lines.append(f"E{e.get('n','?')} PUBLISHED "
                     f"{e.get('video_id','?')} {e.get('topic','?')}")
    for e in _entries(cat, "scheduled"):
        lines.append(f"E{e.get('n','?')} SCHEDULED "
                     f"{e.get('video_id','?')} "
                     f"{e.get('publish_at','?')} {e.get('topic','?')}")
    ip = _dict(cat.get("in_production"))
    if ip:
        packet = _packet_for(root, ip)
        if packet is not None:
            hashes = packet_hashes(packet)
            verdict = verdict_for(packet, root / "workflow/reports", cat)
            fresh = report_freshness(packet, root / "workflow/reports")
            lines.append(f"E{ip.get('n','?')} IN_PRODUCTION "
                         f"checker={verdict}(recomputed) report={fresh} "
                         f"artifacts={len(hashes)} {ip.get('topic','?')}")
            for name, h in sorted(hashes.items()):
                lines.append(f"  {name} sha256:{h[:12]}")
        else:
            lines.append(f"E{ip.get('n','?')} IN_PRODUCTION "
                         f"checker=UNVERIFIED artifacts=0 "
                         f"(no packet on this branch) {ip.get('topic','?')}")
    for i, q in enumerate(_entries(cat, "queue")):
        lines.append(f"QUEUE[{i}] {q.get('topic')} card={q.get('card_title')}")
    return "\n".join(lines)

# ---------------- next (pull queue, WIP = 2) ----------------

def next_task(root):
    """Pull both WIP slots: Finishing (in production, until recomputed
    checker PASS) and Preparing (queue head) are named together, so a
    blocked Finishing slot never idles the agent — Preparing work is
    already pulled. Queue empty after PASS pulls Shorts."""
    root = Path(root)
    cat = load_catalogue(root)
    if not cat:
        return "NEXT blocked: catalogue missing/malformed"
    ip = _dict(cat.get("in_production"))
    queue = _entries(cat, "queue")
    lines = []
    finishing_open = False
    if ip:
        packet = _packet_for(root, ip)
        verdict = verdict_for(packet, root / "workflow/reports", cat) \
            if packet is not None else "UNVERIFIED"
        finishing_open = verdict != "PASS"
        if finishing_open:
            lines.append(f"NEXT finishing: E{ip.get('n','?')} "
                         f"{ip.get('topic','?')} (checker={verdict} "
                         f"recomputed; run: ./run check <packet>)")
    if queue:
        q = queue[0]
        slot = "preparing (parallel, WIP=2)" if finishing_open \
            else "preparing"
        lines.append(f"NEXT {slot}: {q.get('topic')} "
                     f"(pitch/script; card={q.get('card_title')})")
    if not lines:
        lines.append("NEXT shorts: from last approved master (queue empty)")
    return "\n".join(lines)
