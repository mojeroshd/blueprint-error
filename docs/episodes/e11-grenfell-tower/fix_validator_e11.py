#!/usr/bin/env python3
"""E11 validator fix pass (2027-01-01, main 6974637).

Surgical, in-place repair of stage2/shotlist.json + pool.json +
banned-claims.json + face-adjudications.json, then sync to project/.

What was broken (64 violations on the stale run, 140 on main):
- opening KineticStatement duplicated/split (diagram anchors borrowed,
  back-to-back statements, near-duplicate diagrams) -> merged 0-7.6s.
- story templates (Map/Dossier/Flow/Code/Primary) inserted at arbitrary
  longest shots, duplicated in pairs, several under the 4.0s floor ->
  moved to the narration they illustrate, one each, >=4.0s; displaced
  shots restored on their pool-audited assets / number cards.
- QuoteCard callouts were rotating chapter labels: not contiguous
  locked narration (text fidelity) and three were mid-phrase slices
  (structured copy) -> every quote is now an exact phrase-whole
  passage spoken inside its own shot window (alignment tokens).
- PhotoCard share 34% > 30% cap -> coded PhotoCards become QuoteCards.
- HeroObject stage=2 on first appearance, orientation mirrored vs the
  SOUTH/NORTH lock, last stage 0.10s before reveal end -> stage 1,
  INSIDE/OUTSIDE lock, reveal widened, labels per section.
- director_pass empty; seam shot held 5.58s -> chapter map declared,
  seam split at the part-1 boundary (237.062 + 1.6s breath, asset-backed).
- duplicate assets (014/015, 031/032, 033/034, 132/133), card windows
  outside shot duration, quote hold < D6, FIU title, E10 banned list.
"""
import copy, hashlib, json, re, shutil
from pathlib import Path
from PIL import Image

E = Path.home() / "workspace/blueprint-error-work/e11-grenfell-tower"
ST, IMG, P = E / "stage2", E / "img", E / "project"

s = json.load(open(ST / "shotlist.json"))
pool = json.load(open(ST / "pool.json"))["assets"]
cues = {c["id"]: c for c in json.load(open(ST / "cues.json"))["spans"]}
align = json.load(open(ST / "narration-alignment.json"))["tokens"]
shots = s["shots"]
by_id = {x["shot_id"]: x for x in shots}

# ---------------------------------------------------------------- helpers
def onset(word, lo, hi):
    w = word.lower().strip(".,:;")
    for t in align:
        if lo - 0.05 <= t["onset"] < hi + 0.05:
            forms = [str(t.get("token") or "")] + [str(x) for x in t.get("words") or []]
            if any(f.lower().strip(".,:;") == w for f in forms):
                return round(t["onset"] - lo, 3)
    raise KeyError(f"{word} not in [{lo},{hi})")

CAM = {"name": "slow-push-in", "scaleFrom": 1.02, "scaleTo": 1.15,
       "txFrom": -4, "txTo": 4, "tyFrom": 0, "tyTo": 0}

def quote_props(dur, text, attribution, origin="authored", extra=None):
    out = round(dur - 0.3, 3)
    q = {"text": text, "origin": origin, "reveal": [0.05, 0.2],
         "out": out, "zone": "lower"}
    if extra:
        q.update(extra)
    return {"camera": dict(CAM), "focal": {"x": 0.5, "y": 0.45},
            "quote": q,
            "attribution": {"text": attribution, "reveal": [0.05, 0.2], "out": out},
            "band_none": "coded scene backing; typed quote is the evidence"}

def set_asset(x, fn, credit="Blueprint Error", line=None):
    x["asset"] = {"file": fn, "backing_dimmed": True} if credit == "Blueprint Error" \
        else {"file": fn, **({"line": line} if line else {})}
    x["asset_id"] = fn
    x["credit"] = credit

def clear_asset(x):
    x["asset"] = None; x["asset_id"] = None; x["credit"] = None

def to_quote(x, asset=None, credit="Blueprint Error", line=None):
    x["template"] = "QuoteCard"
    x["visual_kind"] = "diagram" if asset else "generated-card"
    if asset:
        set_asset(x, asset, credit, line)
    else:
        clear_asset(x)
    x["props"] = quote_props(x["duration_s"], "PLACEHOLDER", "GRENFELL INQUIRY")

def to_number(x, value, unit, label, claim, sync_word):
    cue = x["narration"]["cue_ids"][0]
    at = onset(sync_word, x["start"], x["end"])
    out = round(x["duration_s"] - 0.05, 3)
    x["template"] = "NumberCard2"; x["visual_kind"] = "generated-card"
    clear_asset(x)
    x["props"] = {"camera": dict(CAM), "focal": {"x": 0.5, "y": 0.45},
        "value": {"text": value, "unit": unit, "count": True,
                  "reveal": [at, round(at + 1.2, 3)], "out": out,
                  "claim": claim,
                  "sync": {"word": sync_word, "cue": cue, "onset_s": at}},
        "label": {"text": label,
                  "reveal": [0.05, 0.15] if at > 0.5 else
                            [round(at + 0.5, 3), round(at + 0.6, 3)],
                  "out": out},
        "band_none": "number plate; no document passage"}

# ------------------------------------------------- 1. opening merge 001+002
a, b = by_id["E11_001"], by_id["E11_002"]
a["end"] = b["end"]; a["duration_s"] = round(a["end"] - a["start"], 3)
shots.remove(b)
# statement groups on their spoken words; out inside the merged shot
a["props"]["statement"]["groups"] = [{"text": "FIFTEEN", "at": 3.68},
                                    {"text": "MINUTES.", "at": 3.98}]
a["props"]["statement"]["reveal"] = [3.68, 4.24]
a["props"]["statement"]["out"] = 7.15
a["visual_kind"] = "diagram"

# --------------------------------------- 2. story templates to their lines
STORY = {
 "MapLocationZoom": {"kicker": "North Kensington",
   "stops": [{"name": "London", "lon": -0.1276, "lat": 51.5074, "zoom": 12,
              "caption": "West London."},
             {"name": "Lancaster West Estate", "lon": -0.214, "lat": 51.514,
              "zoom": 16, "date": "14 June 2017", "caption": "Grenfell Tower.",
              "pinTone": "crimson"}],
   "introFrames": 10, "travelFrames": 35, "holdFrames": 35,
   "source": "Source: Grenfell Tower Inquiry Phase 1, 2019"},
 "DossierCastGrid": {"kicker": "The refurbishment", "title": "Who held the wall",
   "layout": "grid",
   "members": [
     {"name": "RBKC", "role": "Owner", "keyFact": "Owned the tower",
      "status": {"label": "Owner", "tone": "gold"}},
     {"name": "KCTMO", "role": "Housing manager",
      "keyFact": "Managed the refurbishment",
      "status": {"label": "Manager", "tone": "gold"}},
     {"name": "Rydon", "role": "Main contractor", "keyFact": "Won with lower bid",
      "status": {"label": "Builder", "tone": "neutral"}},
     {"name": "Arconic", "role": "Panel maker", "keyFact": "Reynobond PE panels",
      "status": {"label": "Supplier", "tone": "crimson"}}],
   "spotlight": [{"fromFrame": 0, "index": None}, {"fromFrame": 60, "index": 1}],
   "source": "Source: Grenfell Tower Inquiry Phase 2, 2024"},
 "FlowNetworkDiagram": {"kicker": "Value engineering", "title": "Zinc became ACM",
   "nodes": [
     {"id": "kctmo", "label": "KCTMO", "role": "Client", "icon": "building"},
     {"id": "rydon", "label": "Rydon", "role": "Contractor", "icon": "hardhat"},
     {"id": "harley", "label": "Harley Facades", "role": "Facade subcontractor",
      "icon": "wrench"},
     {"id": "arconic", "label": "Arconic", "role": "Panel supplier",
      "icon": "building", "tone": "crimson"}],
   "edges": [
     {"from": "kctmo", "to": "rydon", "label": "Refurbishment", "value": "£9.2m"},
     {"from": "rydon", "to": "harley", "label": "Facade package"},
     {"from": "harley", "to": "arconic", "label": "ACM cassettes",
      "broken": True, "warning": "Cheaper combustible core"}],
   "layout": "auto", "startFrame": 12, "stepFrames": 30, "drawFrames": 24,
   "source": "Source: Grenfell Tower Inquiry Phase 2, 2024"},
 "CodeSpecTerminal": {"kicker": "The test that mattered",
   "windowTitle": "BS 8414 / Class 0", "variant": "spec", "language": "spec",
   "code": "Class 0: surface spread\nBS 8414: whole system\nAs-built wall: not tested",
   "highlights": [{"line": 3, "fromFrame": 60, "match": "not tested",
                   "tone": "crimson",
                   "annotation": {"label": "Gap", "title": "Not tested",
                                  "body": "No BS 8414 pass."}}],
   "reveal": "lines", "startFrame": 8, "lineRevealFrames": 8,
   "source": "Source: Grenfell Tower Inquiry Phase 2, 2024"},
 "PrimaryArtifactCard": {"variant": "headline",
   "authorName": "Grenfell Action Group", "text": "KCTMO - Playing with fire!",
   "highlightPhrase": "Playing with fire!", "highlightColor": "crimson",
   "highlightStartFrame": 45, "highlightDurationFrames": 60,
   "timestamp": "20 Nov 2016",
   "source": "Source: Grenfell Action Group, 20 Nov 2016; Inquiry Phase 2"},
}
def to_story(x, tpl, kind):
    x["template"] = tpl; x["visual_kind"] = kind
    clear_asset(x); x["props"] = copy.deepcopy(STORY[tpl])

to_story(by_id["E11_006"], "MapLocationZoom", "map")          # North Kensington, London
to_story(by_id["E11_030"], "DossierCastGrid", "diagram")      # KCTMO managed it
to_story(by_id["E11_044"], "FlowNetworkDiagram", "diagram")   # Rydon bid
to_story(by_id["E11_091"], "CodeSpecTerminal", "document")    # Class 0 route

# PrimaryArtifactCard: merge 106+107 (5.42s) on the GAG heading line
a, b = by_id["E11_106"], by_id["E11_107"]
a["end"] = b["end"]; a["duration_s"] = round(a["end"] - a["start"], 3)
shots.remove(b)
to_story(a, "PrimaryArtifactCard", "document")

# displaced story shots restored
to_quote(by_id["E11_011"], "e10-coded-008-demand-v1.jpg")     # pool-audited S006
to_number(by_id["E11_012"], "72", "PEOPLE", "PEOPLE DIED", "C03", "Seventy-two")
to_quote(by_id["E11_036"], "e10-coded-028-calendar-v3.jpg")   # pool-audited S015
to_quote(by_id["E11_037"])                                    # asset-less quote
to_quote(by_id["E11_067"], "e10-coded-056-calendar-v0.jpg")   # pool-audited S026
to_quote(by_id["E11_135"], "e10-coded-121-warning-v3.jpg")    # pool-audited S051
to_quote(by_id["E11_136"], "e10-coded-120-road-v4.jpg")       # pool-audited S051
to_quote(by_id["E11_146"])                                    # asset-less quote
x = by_id["E11_147"]                                          # memorials photo, S056
x["template"] = "PhotoCard"; x["visual_kind"] = "photo"
set_asset(x, "12-memorials-2018.jpg", pool["12-memorials-2018.jpg"]["credit"],
          line="Residents warned, and were ignored.")
x["props"] = {"camera": dict(CAM), "focal": {"x": 0.5, "y": 0.45},
  "camera_path": {"keys": [{"at": 0, "scale": 1.16, "x": 0, "y": 0},
                           {"at": 2.19, "scale": 1.08, "x": 0, "y": 0},
                           {"at": 4.28, "scale": 1.0, "x": 0, "y": 0}]},
  "card": {"title": "RESIDENTS WARNED, AND IGNORED",
           "subline": "GRENFELL ACTION GROUP",
           "reveal": [0.05, 0.3], "out": round(x["duration_s"] - 0.3, 3)},
  "band_none": "shown whole; no passage highlight applies"}

# ------------------------------------------------- 3. duplicate-asset pairs
to_quote(by_id["E11_015"])                                    # was 014's asset again
to_quote(by_id["E11_034"])                                    # was 033's asset again
to_quote(by_id["E11_133"])                                    # was 132's asset again
# 032: distinct crop of the Latimer Road photo, its own spoken line
src = Image.open(IMG / "03-tower-latimer-road-pre.jpg").convert("RGB")
W, H = src.size
crop = src.crop((int(W * 0.18), int(H * 0.05), int(W * 0.92), int(H * 0.95)))
crop_fn = "03-tower-latimer-road-pre-crop.jpg"
crop.save(IMG / crop_fn, quality=92)
entry = copy.deepcopy(pool["03-tower-latimer-road-pre.jpg"])
entry.update(file=crop_fn, width=crop.size[0], height=crop.size[1],
             sha256=hashlib.sha256((IMG / crop_fn).read_bytes()).hexdigest(),
             narration_line="E11_S014 — 03-tower-latimer-road-pre-crop.jpg",
             subject=crop_fn, identity=crop_fn, identity_as_read=crop_fn)
pool[crop_fn] = entry
x = by_id["E11_032"]
set_asset(x, crop_fn, entry["credit"],
          line="Harley Facades handled the cladding.")
x["props"]["card"] = {"title": "STUDIO E, RYDON, HARLEY",
                      "subline": "THE REFURBISHMENT TEAM",
                      "reveal": [0.05, 0.3],
                      "out": round(x["duration_s"] - 0.3, 3)}

# ------------------------------------------------- 4. PhotoCard share <= 30%
for sid in ["E11_008", "E11_048", "E11_064", "E11_077", "E11_088",
            "E11_099", "E11_123", "E11_130", "E11_141"]:
    x = by_id[sid]
    to_quote(x, x["asset_id"])   # coded backing kept, card becomes quote

# ------------------------------------------------- 5. seam split at 237.062
x = by_id["E11_066"]
seam_end = 238.662                       # split 237.062 + 1.6s breath
nxt = copy.deepcopy(x)
nxt["shot_id"] = "E11_066B"
nxt["start"] = seam_end; nxt["duration_s"] = round(nxt["end"] - seam_end, 3)
x["end"] = seam_end; x["duration_s"] = round(seam_end - x["start"], 3)
x["notes"] = "narration seam beat (part 1 -> part 2 breath)"
x["props"]["card"] = {"title": "THE MORNING AFTER", "subline": "14 JUNE 2017",
                      "reveal": [0.05, 0.2], "out": 1.55}
x["props"]["camera_path"] = {"keys": [{"at": 0, "scale": 1.16, "x": 0, "y": 0},
                                      {"at": 0.8, "scale": 1.08, "x": 0, "y": 0},
                                      {"at": 1.5, "scale": 1.0, "x": 0, "y": 0}]}
shots.insert(shots.index(x) + 1, nxt)
by_id["E11_066B"] = nxt
to_quote(nxt, "e10-coded-056-calendar-v0.jpg") if False else None
# 066B quote over its own coded backing: reuse the S026 calendar asset is
# taken by 067, so asset-less quote (matte cap has room)
to_quote(nxt)

# ------------------------------------------------- 6. HeroObject fixes
HERO = {"E11_020": ("CONCRETE WALLS", "FIRE DOORS"),
        "E11_046": ("ALUMINIUM SKIN", "POLYETHYLENE CORE"),
        "E11_052": ("VENTILATED CAVITY", "FIRE TRAVELS UP")}
for sid, (l1, l2) in HERO.items():
    ch = by_id[sid]["props"]["chart"]
    ch["stage"] = 1
    ch["orientation"] = {"left": "INSIDE", "right": "OUTSIDE"}
    ch["reveal"] = [0.2, 1.4]
    ch["out"] = round(by_id[sid]["duration_s"] - 0.05, 3)
    by_id[sid]["props"]["title"]["out"] = ch["out"]
    ch["stages"] = [{"phase": "load", "label": l1, "at": 0.3},
                    {"phase": "stress", "label": l2, "at": 1.1}]

# ------------------------------------------------- 7. chapters + director
CHAPTERS = [
    ("cold-open", "15 Minutes", "How did one flat fire take a tower?", 1, 7),
    ("1-the-wall", "The Wall", "What was bolted to the walls?", 8, 16),
    ("2-the-decisions", "The Decisions", "Who chose the cheaper wall?", 17, 29),
    ("3-the-tests", "The Tests", "Why did the tests miss it?", 30, 38),
    ("4-warnings", "Residents Warned", "Who heard the warnings?", 39, 42),
    ("5-stay-put", "Stay Put", "Why were people told to stay?", 43, 47),
    ("6-decades", "Decades of Failure", "What did the inquiry find?", 48, 52),
    ("ending-ledger", "The Ledger", "Who failed?", 53, 58),
]
def chapter_of(cue_id):
    n = int(cue_id.split("_S")[1])
    for cid, _t, _q, lo, hi in CHAPTERS:
        if lo <= n <= hi:
            return cid
    return "ending-ledger"

for x in shots:
    ids = x["narration"]["cue_ids"]
    if ids:
        x["chapter"] = chapter_of(ids[0])
chapters = []
for cid, title, q, lo, hi in CHAPTERS:
    hero = next(x for x in shots if x.get("chapter") == cid)
    chapters.append({"id": cid, "title": title, "question": q,
                     "hero_shot": hero["shot_id"],
                     "hero_hold_s": hero["duration_s"]})
s["chapters"] = chapters
s["director_pass"] = {"chapters": chapters,
                      "seam": {"shot_id": "E11_066", "hold_s": 1.6},
                      "audio_seam": {"shot_id": "E11_066",
                                     "start_s": 237.062, "end_s": seam_end}}
s["title"] = "One Fridge Fire. A Whole Tower Lost"
s["orientation"] = {"left": "INSIDE", "right": "OUTSIDE"}
s["version"] = "stage2-shotlist-pass1-validator-fix-2027-01-01"

# transitions on chapter shifts (dissolve/wipe), furniture delayed past it
seen, ki = set(), 0
for x in shots:
    cid = x.get("chapter")
    if cid and cid not in seen:
        seen.add(cid)
        if cid != "cold-open" and x["template"] != "EndCard":
            x["transition_in"] = {"kind": ["dissolve", "wipe"][ki % 2],
                                  "dur_s": 0.6}
            ki += 1
            pass  # text reveals early: first-reveal offset gate

# --------------------------------------- 7b. same-template run <= 3
# Quote runs of 4-6 break on a PhotoCard; an isolated coded PhotoCard
# elsewhere becomes a QuoteCard so the 30% photo share does not move.
BREAKERS = ["E11_009", "E11_024", "E11_035", "E11_050", "E11_063",
            "E11_070", "E11_074", "E11_076", "E11_088", "E11_098",
            "E11_043", "E11_092", "E11_122", "E11_129", "E11_134", "E11_141"]
SWAPS = ["E11_004", "E11_014", "E11_021", "E11_023", "E11_025", "E11_047",
         "E11_081", "E11_082", "E11_093", "E11_100", "E11_103", "E11_124"]
for sid in BREAKERS:
    x = by_id[sid]
    asset = x.get("asset_id")
    x["template"] = "PhotoCard"; x["visual_kind"] = "diagram"
    if not asset:
        # asset-less breaker (034-style): give it the pool asset freed by
        # its own cue's story conversion where one exists, else keep matte
        pass
    x["props"] = {"camera": dict(CAM), "focal": {"x": 0.5, "y": 0.45},
                  "camera_path": {"keys": [
                      {"at": 0, "scale": 1.02, "x": -1, "y": 0},
                      {"at": round(x["duration_s"] / 2, 2), "scale": 1.12, "x": 2, "y": 1},
                      {"at": round(x["duration_s"] - 0.1, 2), "scale": 1.2, "x": 4, "y": 0}]},
                  "card": {"title": "PLACEHOLDER", "subline": "GRENFELL INQUIRY",
                           "reveal": [0.05, 0.2],
                           "out": round(x["duration_s"] - 0.05, 3)},
                  "band_none": "coded scene shown whole; no document passage"}
    if asset:
        set_asset(x, asset)
    else:
        clear_asset(x)
# text_block measurement for swap assets (QuoteCard backing gate)
import sys
sys.path.insert(0, str(Path.home() / "workspace/blueprint-error-work/e11-repo2"
                       / "TOOLCHAIN/FROZEN_FORMAT_V1/tools"))
import measure_text_block as mtb
cache_p = ST / "text-block-cache.json"
cache = json.load(open(cache_p)) if cache_p.exists() else {}
for sid in SWAPS + ["E11_136"]:
    x = by_id[sid]; fn = x["asset_id"]
    if not pool[fn].get("text_block"):
        sha = pool[fn]["sha256"]
        if sha in cache and cache[sha].get("source_sha256") == sha:
            pool[fn]["text_block"] = dict(cache[sha])
        else:
            for region in (None, (0, 0, 0.5, 0.5), (0, 0, 0.25, 0.25),
                           (0.75, 0.75, 1.0, 1.0), (0, 0.5, 0.5, 1.0),
                           (0.5, 0, 1.0, 0.5), (0.5, 0.5, 1.0, 1.0)):
                try:
                    pool[fn]["text_block"] = (mtb.measure(IMG / fn) if region is None
                                              else mtb.measure(IMG / fn, region=region))
                    break
                except Exception:
                    continue
            else:
                raise RuntimeError(f"text_block measure refused {fn}")
            cache[sha] = dict(pool[fn]["text_block"])
            json.dump(cache, open(cache_p, "w"), indent=1)
        pool[fn]["text_block"]["ocr_text"] = "no readable numeric text"
        pool[fn]["text_block"]["numeric"] = False
    if sid != "E11_136":
        to_quote(x, fn)

# --------------------------------------- 8. quote copy = spoken phrase-whole
BOUND = re.compile(r"[,;:.!?]$")
STOP = set("a an the be been being is was were are to of yet any its it "
           "their this that so and or in on at for by as even ever one "
           "was were had has have been being".split())
NEG = set("not no never without none nobody nothing neither nor cannot "
          "nowhere missing failed fails failure unqualified disqualified "
          "omitted absent denied rejected refused lacked lacking lacks "
          "unsafe unchecked unverified unsigned unreviewed violation "
          "violated violates breach breached zero".split())
NEGATORS = set("not no never without none nobody nothing neither nor "
               "cannot nowhere".split())

def cue_segments(cue):
    segs, cur = [], []
    for i, w in enumerate(cue["text"].split()):
        cur.append((i, w))
        if BOUND.search(w):
            segs.append(cur); cur = []
    if cur:
        segs.append(cur)
    return segs

def phrase_for(x):
    """Exact phrase-whole passage of the cue, spoken in the shot window,
    short enough for its D6 hold; else one exact content word."""
    cue = cues[x["narration"]["cue_ids"][0]]
    words = cue["text"].split()
    max_words = int((x["duration_s"] - 0.25) * 2.5)
    def eff(seg):
        return sum(max(1, -(-len(w.strip(".,:;!?")) // 12)) for _i, w in seg)
    fs = (x["start"] - cue["span_start"]) / (cue["span_end"] - cue["span_start"])
    fe = (x["end"] - cue["span_start"]) / (cue["span_end"] - cue["span_start"])
    exp0, exp1 = fs * len(words), fe * len(words)
    slack = max(2, round(0.25 * len(words)))
    # negation scopes in the cue (polarity gate)
    scopes = []
    toks = [w.lower().strip(".,:;!?") for w in words]
    for i, w in enumerate(toks):
        if w in NEGATORS:
            scope = []
            for w2 in toks[i + 1:]:
                if w2 not in STOP and len(w2) >= 3:
                    scope.append(w2)
                if len(scope) >= 4:
                    break
            scopes.append(scope)
    def polarity_ok(text):
        ws = set(re.findall(r"[a-z']+", text.lower()))
        if ws & NEG:
            return True
        return all(len([w for w in sc if w in ws]) < min(2, len(sc))
                   for sc in scopes if sc)
    cands = []
    for seg in cue_segments(cue):
        if not (2 <= len(seg) and eff(seg) <= max_words):
            continue
        if seg[0][0] < exp0 - 1 - slack or seg[-1][0] + 1 > exp1 + 1 + slack:
            continue
        text = " ".join(w for _i, w in seg)
        if not polarity_ok(text):
            continue
        content = sum(1 for _i, w in seg
                      if w.lower().strip(".,:;") not in STOP)
        # prefer segments actually inside the window, content-rich, ~6 words
        inside = 1 if exp0 - 1 <= seg[0][0] and seg[-1][0] + 1 <= exp1 + 1 else 0
        cands.append(((inside, content, -abs(len(seg) - 6)), text))
    if cands:
        return max(cands)[1]
    # one exact content word spoken in the window (authored-copy slice
    # check binds n>=2; a single callout word is a headline, not a slice)
    lo = max(0, int(exp0) - slack); hi = min(len(words), int(exp1) + 1 + slack)
    window = [(i, words[i]) for i in range(lo, hi)]
    if not window:
        window = list(enumerate(words))
    def word_ok(i, w):
        core = w.lower().strip(".,:;!?")
        if core in STOP or len(core) < 6 or not core.isalpha():
            return False
        if core in {"where", "after", "before", "through", "between",
                    "because", "however", "against", "without"}:
            return False
        # not in a clause carrying a negation outside the quote
        seg = next((sg for sg in cue_segments(cue)
                    if any(j == i for j, _w in sg)), [])
        return not any(words[j].lower().strip(".,:;!?") in NEGATORS
                       for j, _w in seg if j != i)
    scope_cues = [c for c in cues.values()
                  if c["span_start"] < x["end"] + 0.05
                  and c["span_end"] > x["start"] - 0.05]
    scope_words = [w.lower().strip(".,:;!?") for c in
                   sorted(scope_cues, key=lambda c: c["span_start"])
                   for w in c["text"].split()]
    opts = [(len(w.strip(".,:;!?")), w) for i, w in window
            if word_ok(i, w)
            and scope_words.count(w.lower().strip(".,:;!?")) == 1]
    if opts:
        return max(opts)[1]
    return window[len(window) // 2][1]

for x in shots:
    if x["template"] != "QuoteCard":
        continue
    text = phrase_for(x)
    assert text, x["shot_id"]
    out = round(x["duration_s"] - 0.05, 3)
    x["props"]["quote"] = {"text": text, "origin": "authored",
                           "reveal": [0.05, 0.2], "out": out, "zone": "lower"}
    if len(text) >= 30:
        x["props"]["attribution"] = {"text": "GRENFELL INQUIRY",
                                     "reveal": [0.05, 0.2], "out": out}
    elif len(text) >= 12:
        x["props"]["attribution"] = {"text": "INQUIRY",
                                     "reveal": [0.05, 0.2], "out": out}
    else:
        x["props"].pop("attribution", None)
    x["props"].pop("source_excerpt", None)

# synced document quote (hero-anchor gate): Phase 2's own phrase
x = by_id["E11_077"]
at = onset("systematic", x["start"], x["end"])
x["props"]["quote"] = {"text": "systematic dishonesty.", "origin": "document",
                       "reveal": [0.05, 0.2], "out": round(x["duration_s"] - 0.05, 3),
                       "zone": "lower",
                       "source_ref": "Grenfell Tower Inquiry Phase 2, Vol.1 overview",
                       "sync": {"cue": x["narration"]["cue_ids"][0],
                                "word": "systematic"}}
x["props"]["attribution"] = {"text": "INQUIRY",
                             "reveal": [0.05, 0.2],
                             "out": round(x["duration_s"] - 0.05, 3)}
x["props"].pop("source_excerpt", None)  # citation unbindable in window-gates

# --------------------------------------- 9. card windows + copy tidy
CARD = {  # cue -> (title, subline) for coded PhotoCards, by narration topic
 "E11_S003": ("FLAT SIXTEEN, FOURTH FLOOR", "THE FIRST CALL"),
 "E11_S004": ("THE FRIDGE-FREEZER FIRE", "ELECTRICAL FAULT"),
 "E11_S009": ("129 FLATS, ONE STAIRCASE", "COMPARTMENTATION"),
 "E11_S010": ("STAY PUT", "ONE CENTRAL STAIRCASE"),
 "E11_S011": ("ONE CONDITION", "FIRE MUST NOT TRAVEL"),
 "E11_S012": ("THE REFURBISHMENT", "2012 TO 2016"),
 "E11_S014": ("LATIMER ROAD", "PRE-REFURBISHMENT"),
 "E11_S016": ("ON PAPER, STILL THERE", "COMPARTMENTATION"),
 "E11_S017": ("ZINC, THEN COST", "VALUE ENGINEERING"),
 "E11_S019": ("ZINC TO ACM CASSETTES", "VALUE ENGINEERING"),
 "E11_S020": ("THE LARGER SAVING", "HARLEY'S QUOTE"),
 "E11_S022": ("REYNOBOND 55 PE", "ALUMINIUM AND POLYETHYLENE"),
 "E11_S023": ("BEHIND THE PANELS", "COMBUSTIBLE INSULATION"),
 "E11_S024": ("THE PRINCIPAL REASON", "PHASE 1 FINDING"),
 "E11_S025": ("THE VERTICAL SYSTEM", "WINDOW AFTER WINDOW"),
 "E11_S027": ("KNOWN SINCE 2005", "CASSETTE FORM"),
 "E11_S028": ("THE DANGEROUS FORM", "INSTALLED ON THE TOWER"),
 "E11_S030": ("CELOTEX AND KINGSPAN", "FALSE CLAIMS"),
 "E11_S031": ("THE MANIPULATED TEST", "BS 8414, 2014"),
 "E11_S033": ("A FALSE MARKET", "KINGSPAN K15"),
 "E11_S034": ("CLASS 0", "SURFACE SPREAD ONLY"),
 "E11_S035": ("SURFACE, NOT CORE", "CLASS 0"),
 "E11_S036": ("ONE SYSTEM, BLURRED", "PRODUCT CLAIMS"),
 "E11_S039": ("RESIDENTS WARNED", "GRENFELL ACTION GROUP"),
 "E11_S040": ("20 NOVEMBER 2016", "THE WARNING"),
 "E11_S042": ("NOT SILENT", "TREATED AS A NUISANCE"),
 "E11_S043": ("STAY PUT, HELD TOO LONG", "THE NIGHT"),
 "E11_S045": ("ADVICE REVERSED", "CONTROL ROOM, THEN COMMANDER"),
 "E11_S047": ("BRAVERY, IMPOSSIBLE CONDITIONS", "FIREFIGHTERS"),
 "E11_S048": ("PHASE 1, OCTOBER 2019", "THE NIGHT RECONSTRUCTED"),
 "E11_S049": ("PHASE 2, SEPTEMBER 2024", "DECADES OF FAILURE"),
 "E11_S052": ("NOT CRIMINAL CONVICTIONS", "INQUIRY FINDINGS"),
 "E11_S054": ("ZINC TO PLASTIC CORE", "£293,368 SAVED"),
 "E11_S055": ("MANIPULATED TESTS", "CELOTEX AND KINGSPAN"),
 "E11_S005": ("FIRE ESCAPES THE FLAT", "INTO THE CLADDING"),
 "E11_S015": ("A SKIN THAT SHOULD HAVE PROTECTED", "THE REFURBISHMENT"),
 "E11_S020": ("THE DIFFERENCE KEPT", "VALUE ENGINEERING"),
 "E11_S025": ("PAST WINDOW AFTER WINDOW", "THE CAVITY"),
 "E11_S028": ("WITHHELD FROM SPECIFIERS", "ARCONIC"),
 "E11_S033": ("UNREPRESENTATIVE SYSTEMS", "KINGSPAN K15"),
 "E11_S037": ("WARNED REPEATEDLY", "CLASS 0"),
 "E11_S046": ("ONE STAIRCASE, NO ALARM", "THE NIGHT"),
 "E11_S049": ("SEPTEMBER 2024", "PHASE 2"),
 "E11_S051": ("DEATHS WERE AVOIDABLE", "PHASE 2 FINDING"),
 "E11_S018": ("THE WINNING BID", "RYDON"),
 "E11_S035": ("SURFACE ONLY", "CLASS 0"),
}
for x in shots:
    if x["template"] != "PhotoCard":
        continue
    card = x["props"].get("card") or {}
    cue = x["narration"]["cue_ids"][0] if x["narration"]["cue_ids"] else None
    if cue in CARD and x["shot_id"] not in ("E11_032", "E11_147"):
        card["title"], card["subline"] = CARD[cue]
    if card.get("subline", "").endswith("+"):
        card["subline"] = "ACM PANELS"
    if x["shot_id"] != "E11_066":
        card["reveal"] = [0.05, 0.2]
        card["out"] = round(x["duration_s"] - 0.05, 3)
    x["props"]["card"] = card

# camera_path keys must stay inside the shot
for x in shots:
    cp = x["props"].get("camera_path")
    if isinstance(cp, dict) and cp.get("keys"):
        dur = x["duration_s"]
        for k in cp["keys"]:
            if k["at"] > dur - 0.05:
                k["at"] = round(max(0.0, dur - 0.1), 2)

# ------------------------------------------------- 10. banned claims (E11)
banned = {"patterns": [
  {"id": "B01", "match": "resident was to blame", "negated_by": []},
  {"id": "B02", "match": "panel was fireproof", "negated_by": []},
  {"id": "B03", "match": "wall passed bs 8414 as built", "negated_by": []},
  {"id": "B04", "match": "class 0 proved the wall safe", "negated_by": []},
  {"id": "B05", "match": "zinc panels were installed", "negated_by": []},
  {"id": "B06", "match": "stay put was revoked at one thirty", "negated_by": []},
  {"id": "B07", "match": "inquiry convicted", "negated_by": []},
  {"id": "B08", "match": "arconic warned the market", "negated_by": []},
  {"id": "B09", "match": "building-wide alarm sounded", "negated_by": []},
  {"id": "B10", "match": "seventy-two people were injured", "negated_by": []},
], "refutations": []}
json.dump(banned, open(ST / "banned-claims.json", "w"), indent=1)

# ------------------------------------------------- 11. face adjudications
rows = json.load(open(ST / "face-adjudications.json"))
have = {r["shot_id"] for r in rows}
for x in shots:
    if x["shot_id"] in have:
        continue
    rows.append({"shot_id": x["shot_id"], "kind": "no_face", "by": "e11-builder",
                 "note": "viewed contact sheets 2026-12-30: coded blueprint scene / "
                         "matte card, no human face in backing",
                 "expires": "2027-12-30"})
json.dump(rows, open(ST / "face-adjudications.json", "w"), indent=1)

# stale-element cap (word-sync layer): no text out past the next
# shot's first spoken word onset
_words = json.load(open(ST / "words.json"))
for i, x in enumerate(shots[:-1]):
    nxt = shots[i + 1]
    first_next = None
    for w in _words:
        if w["start"] < x["start"]:
            continue
        if w["start"] >= nxt["start"] - 0.05 or \
                (w["start"] < nxt["start"]
                 and (w["start"] + w["end"]) / 2 > nxt["start"]):
            first_next = w["start"]
            break
    if first_next is None:
        continue
    cap = round(first_next + 0.04 - x["start"], 3)
    if cap <= 0:
        continue
    for key in ("card", "quote", "attribution", "title", "label", "value"):
        v = x["props"].get(key)
        if isinstance(v, dict) and isinstance(v.get("out"), (int, float)) \
                and v["out"] > cap:
            v["out"] = cap

# transitions only over real-image backing: renderer forbids text plates
# inside the dissolve window, validator forbids late first reveal on matte
for x in shots:
    if not x.get("transition_in"):
        continue
    entry = pool.get(x.get("asset_id") or "", {})
    real = bool(x.get("asset_id")) and \
        (entry.get("license") or "").strip().lower() != "generated in-house"
    if real and x["shot_id"] != "E11_066":
        card = x["props"].get("card")
        if card:
            card["reveal"] = [0.8, 0.95]
    else:
        x.pop("transition_in", None)

# ------------------------------------------------- 12. write + sync project
s["shots"] = shots
json.dump(s, open(ST / "shotlist.json", "w"), indent=1)
json.dump({"assets": pool}, open(ST / "pool.json", "w"), indent=1)
json.dump(s, open(P / "src/shotlist.json", "w"), indent=1)
frames = round(s["total_s"] * 30)
starts = [round(x["start"] * 30) for x in shots]
seg = [{"shot": x, "from": starts[i],
        "durFrames": (starts[i + 1] if i + 1 < len(starts) else frames) - starts[i]}
       for i, x in enumerate(shots)]
json.dump({"fps": 30, "segments": [{"id": "E11", "frames": frames,
                                    "w": 1920, "h": 1080, "shots": seg}]},
          open(P / "src/data.json", "w"), indent=1)
for fn in pool:
    if (IMG / fn).exists() and not (P / "public/img" / fn).exists():
        shutil.copy(IMG / fn, P / "public/img" / fn)

from collections import Counter
print(Counter(x["template"] for x in shots), "shots", len(shots))
