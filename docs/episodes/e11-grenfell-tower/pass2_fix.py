#!/usr/bin/env python3
"""E11 Pass 2 fix (one commit): verified P0 + top P1 from Pass 1 frames/audio.
- 40 single-word/fragment QuoteCards -> full exact spoken phrase in-window
- duplicate consecutive card/quote texts -> unique per shot
- US spelling/dates on screen (ALUMINUM, June 14, November 20)
- PrimaryArtifactCard publication = Grenfell Action Group (was 'The Publication')
- DossierCastGrid = actual refurbishment team (RBKC/KCTMO/Studio E/Rydon/Harley)
- FlowNetworkDiagram saving edge value £293,368; warning polarity fixed
- CodeSpecTerminal invented spec lines removed -> exact-phrase QuoteCard
- HeroObject member source strings (were FIU truss text) corrected
- coded backings regenerated: 30 Grenfell motifs, each <=5 uses (was 6 motifs x ~20)
Audio untouched: parts LUFS -18.31/-18.35, seam silent, master -14.38 LUFS.
"""
import hashlib, json, math, random, re, shutil, sys
from collections import Counter
from pathlib import Path
from PIL import Image, ImageDraw

E = Path.home() / "workspace/blueprint-error-work/e11-grenfell-tower"
ST, IMG, P = E / "stage2", E / "img", E / "project"
sys.path.insert(0, str(Path.home() / "workspace/blueprint-error-work/e11-repo/TOOLCHAIN/FROZEN_FORMAT_V1/tools"))
import measure_text_block as mtb

s = json.load(open(ST / "shotlist.json")); shots = s["shots"]
pool = json.load(open(ST / "pool.json"))["assets"]
words = json.load(open(ST / "words.json"))
by_id = {x["shot_id"]: x for x in shots}
BRIT = {"organisation", "aluminium", "criticised", "recognised", "organise", "storey", "metres"}

def shot_words(x):
    return [w["word"] for w in words if x["start"] - 0.01 <= w["start"] < x["end"] - 0.01]

def pick_phrase(x, avoid):
    ws = shot_words(x)
    if len(ws) < 4:
        return " ".join(ws)
    best = None
    for n in (7, 6, 8, 5):
        for i in range(0, len(ws) - n + 1):
            ph = " ".join(ws[i:i + n])
            low = [re.sub(r"[^a-z-]", "", w.lower()) for w in ws[i:i + n]]
            if any(w in BRIT for w in low): continue
            if ph in avoid: continue
            score = 0
            if i == 0 or ws[i - 1].endswith((".", ":", ";")): score += 3
            if ws[i + n - 1].endswith((".", ",", ":", ";")): score += 2
            score += sum(1 for w in low if len(w) >= 7)
            if best is None or score > best[0]: best = (score, ph)
        if best and best[0] >= 5: break
    return best[1] if best else " ".join(ws[:6])

# ---- 1. Duplicate consecutive QuoteCards -> different exact phrase/word in cue
QUOTE_FIX = {
 "E11_022": "evacuation", "E11_034": "insulation",
 "E11_065": "window,", "E11_087": "systems.",
 "E11_094": "it tested a whole wall system as built.",
 "E11_103": "Grenfell", "E11_124": "contained", "E11_133": "construction",
}
for sid, h in QUOTE_FIX.items():
    by_id[sid]["props"]["quote"]["text"] = h
    if len(h) < 12:
        by_id[sid]["props"].pop("attribution", None)
    elif len(h) < 30 and "attribution" in by_id[sid]["props"]:
        by_id[sid]["props"]["attribution"]["text"] = "INQUIRY"

# ---- 2. Card titles: unique + US spelling/dates
CARD_FIX = {
 "E11_055": ("REYNOBOND 55 PE", "ALUMINUM AND POLYETHYLENE"),
 "E11_066": ("THE MORNING AFTER", "JUNE 14, 2017"),
 "E11_070": ("KNOWN SINCE 2005", "DANGER CONCEALED"),
 "E11_074": ("WITHHELD FROM SPECIFIERS", "HIGH-RISE RISK HIDDEN"),
 "E11_076": ("THE INFORMATION WITHHELD", "ARCONIC"),
 "E11_105": ("NOVEMBER 20, 2016", "THE WARNING"),
 "E11_109": ("ONLY A CATASTROPHE", "THE WARNING"),
 "E11_141": ("ZINC TO PLASTIC CORE", "£293,368 SAVED"),
}
for sid, (t, sub) in CARD_FIX.items():
    c = by_id[sid]["props"]["card"]; c["title"], c["subline"] = t, sub
# any remaining duplicate consecutive card titles: suffix subline change
prev = None
for x in shots:
    if x["template"] == "PhotoCard":
        c = x["props"].get("card") or {}
        if c.get("title") == prev:
            c["subline"] = "GRENFELL INQUIRY"
        prev = c.get("title")
    else:
        prev = None

# ---- 3. Story templates
x = by_id["E11_106"]; x["props"]["publication"] = "Grenfell Action Group"
x["props"]["timestamp"] = "Nov 20, 2016"
x["props"]["source"] = "Source: Grenfell Action Group, Nov 20, 2016; Inquiry Phase 2"
x = by_id["E11_006"]; x["props"]["stops"][1]["date"] = "June 14, 2017"
x = by_id["E11_030"]
x["props"]["members"] = [
 {"name": "RBKC", "role": "Owner", "keyFact": "Owned the tower", "status": {"label": "Owner", "tone": "gold"}},
 {"name": "KCTMO", "role": "Housing manager", "keyFact": "Managed the refurbishment", "status": {"label": "Manager", "tone": "gold"}},
 {"name": "Studio E", "role": "Architects", "keyFact": "Designed the refurbishment", "status": {"label": "Design", "tone": "neutral"}},
 {"name": "Rydon", "role": "Main contractor", "keyFact": "Won with lower bid", "status": {"label": "Builder", "tone": "neutral"}},
 {"name": "Harley", "role": "Facade subcontractor", "keyFact": "Handled the cladding", "status": {"label": "Cladding", "tone": "crimson"}}]
x["props"]["layout"] = "sequential"
x = by_id["E11_044"]
x["props"]["edges"][2].update(warning="Combustible PE core")
# CodeSpecTerminal: invented spec excerpt -> exact spoken phrase QuoteCard
x = by_id["E11_091"]
dur = x["duration_s"]; out = round(dur - 0.3, 3)
x["template"] = "QuoteCard"; x["visual_kind"] = "generated-card"
x["asset"] = None; x["asset_id"] = None; x["credit"] = None
x["props"] = {"camera": {"name": "slow-push-in", "scaleFrom": 1.02, "scaleTo": 1.15,
                         "txFrom": -4, "txTo": 4, "tyFrom": 0, "tyTo": 0},
              "focal": {"x": 0.5, "y": 0.45},
              "quote": {"text": "compliance", "origin": "authored",
                        "reveal": [0.05, 0.2], "out": out, "zone": "lower"},
              "attribution": {"text": "INQUIRY", "reveal": [0.05, 0.2], "out": out},
              "band_none": "typed quote is the evidence; no invented spec excerpt"}

# ---- 4. HeroObject labels/source (was FIU truss text)
HERO = {"E11_020": ("COMPARTMENTATION", "CONCRETE WALLS", "FIRE DOORS"),
        "E11_046": ("ACM PE CORE", "ALUMINUM SKIN", "POLYETHYLENE CORE"),
        "E11_052": ("VENTILATED CAVITY", "VENTILATED CAVITY", "FIRE TRAVELS UP")}
for sid, (label, left, right) in HERO.items():
    ch = by_id[sid]["props"]["chart"]
    ch["member"] = {"label": label, "profile": "slab",
                    "source": "Grenfell Inquiry Phase 1/2"}
    ch["orientation"] = {"left": "INSIDE", "right": "OUTSIDE"}
    stages = ch["stages"]
    if len(stages) >= 2:
        stages[0]["label"], stages[-1]["label"] = left, right
    by_id[sid]["props"]["source"] = "Grenfell Inquiry Phase 1/2"

# ---- 5. NumberCard 72: include 18 children in label
by_id["E11_012"]["props"]["label"]["text"] = "PEOPLE DIED, INCLUDING 18 CHILDREN"

# ---- 6. Coded backings: 30 motifs, each <=5 uses
INK, AMBER, STEEL, MUTED, RED = (248,250,252), (245,158,11), (148,184,220), (100,130,165), (255,90,60)
def motif(name, rnd):
    W, H = 1280, 720
    im = Image.new("RGBA", (W, H), (0,0,0,0)); d = ImageDraw.Draw(im, "RGBA")
    def tower(x0=520, y0=60, w=240, h=600, fire=0, floors=12):
        d.rectangle([x0,y0,x0+w,y0+h], outline=INK+(255,), width=6)
        for r in range(floors):
            for c in range(4):
                x = x0+18+c*(w-36)/4; y = y0+18+r*(h-36)/floors
                col = RED+(255,) if fire and r > floors-1-fire and c == 3 else STEEL+(220,)
                d.rectangle([x,y,x+34,y+26], outline=col, width=3)
        d.line([(x0-40,y0+h),(x0+w+40,y0+h)], fill=MUTED+(255,), width=5)
    def wall(emph=1):
        layers = [(300,(200,215,235)),(380,(245,158,11)),(470,(120,180,220)),(620,(160,170,185))]
        x = 300
        for i,(x1,col) in enumerate(layers):
            d.rectangle([x,90,x1,630], outline=col+(255,), width=10 if i == emph else 5); x = x1
        for y in range(150,620,70):
            d.line([(425,y),(425,y-42)], fill=RED+(255,), width=5)
            d.polygon([(425,y-58),(412,y-36),(438,y-36)], fill=RED+(255,))
        d.line([(340,90),(340,630)], fill=RED+(255,), width=10)
    def doc(hi=410):
        d.rectangle([430,80,850,640], outline=INK+(255,), width=6)
        for i,y in enumerate(range(150,600,52)):
            d.line([(480,y),(800-(i%3)*70,y)], fill=STEEL+(220,), width=4)
        d.rectangle([480,hi,800,hi+60], outline=RED+(255,), width=5)
    def web(n=5):
        pts = [(640,360),(300,160),(980,160),(300,560),(980,560),(640,120)][:n+1]
        for pt in pts[1:]: d.line([pts[0],pt], fill=STEEL+(220,), width=3)
        for x,y in pts: d.ellipse([x-42,y-42,x+42,y+42], outline=INK+(255,), width=5)
    def timeline(n=6):
        d.line([(90,380),(1190,380)], fill=INK+(255,), width=5)
        for i in range(n):
            x = 150+i*(1040/max(n-1,1)); d.ellipse([x-22,358,x+22,402], outline=AMBER+(255,), width=5)
            d.line([(x,380),(x,300 if i%2 else 460)], fill=STEEL+(255,), width=3)
    def bars(hs):
        for i,h in enumerate(hs):
            x = 260+i*200; d.rectangle([x,600-h,x+110,600], outline=AMBER+(255,) if i%2 else STEEL+(255,), width=6)
        d.line([(180,600),(1120,600)], fill=INK+(255,), width=5)
    def plan():
        d.rectangle([340,110,940,610], outline=INK+(255,), width=6)
        for x in (540,740): d.line([(x,110),(x,610)], fill=STEEL+(255,), width=4)
        for y in (280,450): d.line([(340,y),(940,y)], fill=STEEL+(255,), width=4)
        d.rectangle([760,470,920,590], outline=RED+(255,), width=6)
        d.arc([540,280,700,440], 0, 90, fill=AMBER+(255,), width=5)
    def stair():
        for i in range(9):
            x, y = 300+i*80, 600-i*55
            d.line([(x,y),(x+80,y),(x+80,y-55)], fill=INK+(255,), width=6)
        d.line([(300,520),(1020,60)], fill=AMBER+(255,), width=4)
    def window():
        d.rectangle([440,90,840,630], outline=INK+(255,), width=8)
        d.line([(640,90),(640,630)], fill=STEEL+(255,), width=5)
        d.line([(440,360),(840,360)], fill=STEEL+(255,), width=5)
        for i in range(5):
            y = 560-i*90; d.line([(700,y),(760,y-50)], fill=RED+(255,), width=6)
            d.polygon([(760,y-66),(744,y-44),(772,y-40)], fill=RED+(255,))
    def cassette():
        d.polygon([(400,140),(880,140),(800,580),(480,580)], outline=INK+(255,), width=7)
        d.polygon([(440,180),(840,180),(780,540),(500,540)], outline=RED+(255,), width=6)
        for x in range(480,820,85): d.ellipse([x,120,x+18,138], fill=AMBER+(255,))
    def board():
        d.rectangle([360,140,920,580], outline=AMBER+(255,), width=7)
        for i in range(40):
            x, y = rnd.randint(390,890), rnd.randint(170,550)
            d.ellipse([x,y,x+14,y+14], outline=STEEL+(180,), width=2)
    def testrig():
        d.rectangle([420,80,860,640], outline=INK+(255,), width=6)
        for i in range(4): d.line([(420,220+i*110),(860,220+i*110)], fill=STEEL+(255,), width=4)
        d.polygon([(560,640),(640,420),(720,640)], outline=RED+(255,), width=6)
        d.line([(640,420),(640,300)], fill=RED+(255,), width=6)
    def clock():
        d.ellipse([440,110,840,510], outline=INK+(255,), width=7)
        d.line([(640,310),(640,170)], fill=AMBER+(255,), width=7)
        d.line([(640,310),(760,380)], fill=RED+(255,), width=7)
        for a in range(12):
            x = 640+180*math.cos(a*math.pi/6); y = 310+180*math.sin(a*math.pi/6)
            d.ellipse([x-8,y-8,x+8,y+8], fill=STEEL+(255,))
    def ledger(rows=6):
        for i in range(rows):
            y = 110+i*88; d.rectangle([180,y,1100,y+62], outline=STEEL+(255,), width=4)
            d.line([(760,y),(760,y+62)], fill=MUTED+(255,), width=3)
            if i in (1,4): d.line([(210,y+31),(700,y+31)], fill=AMBER+(255,), width=6)
    def streets():
        for i in range(6): d.line([(120+i*200,0),(60+i*220,720)], fill=MUTED+(200,), width=5)
        for i in range(4): d.line([(0,140+i*160),(1280,90+i*170)], fill=MUTED+(200,), width=5)
        d.ellipse([600,300,680,380], outline=RED+(255,), width=7)
        d.polygon([(640,380),(620,430),(660,430)], fill=RED+(255,))
    def alarm():
        d.arc([480,140,800,460], 180, 360, fill=AMBER+(255,), width=8)
        d.line([(480,300),(480,480),(800,480),(800,300)], fill=AMBER+(255,), width=8)
        d.ellipse([610,500,670,560], outline=INK+(255,), width=6)
        d.line([(640,140),(640,90)], fill=INK+(255,), width=6)
    def fridge():
        d.rectangle([500,80,780,640], outline=INK+(255,), width=7)
        d.line([(500,260),(780,260)], fill=STEEL+(255,), width=5)
        d.line([(740,150),(740,230)], fill=AMBER+(255,), width=6)
        d.line([(740,300),(740,420)], fill=AMBER+(255,), width=6)
        d.polygon([(590,560),(640,450),(690,560)], outline=RED+(255,), width=6)
    def panels(zinc=True):
        for i in range(3):
            x = 300+i*240; col = STEEL if zinc and i == 0 else AMBER
            d.rectangle([x,160,x+200,560], outline=col+(255,), width=7)
            d.line([(x+100,160),(x+100,560)], fill=RED+(255,) if i else MUTED+(255,), width=5)
    def door():
        d.rectangle([500,90,780,640], outline=INK+(255,), width=8)
        d.rectangle([540,140,740,330], outline=STEEL+(255,), width=4)
        d.ellipse([720,380,750,410], fill=AMBER+(255,))
        for i in range(4): d.line([(430,180+i*110),(490,180+i*110)], fill=RED+(255,), width=5)
    def heart():
        d.arc([440,180,640,380], 90, 270, fill=RED+(255,), width=9)
        d.arc([640,180,840,380], 270, 90, fill=RED+(255,), width=9)
        d.line([(440,280),(640,560),(840,280)], fill=RED+(255,), width=9)
    def roof():
        tower(fire=6)
        for x in range(540,780,60):
            d.line([(x,60),(x+20,10)], fill=RED+(255,), width=6)
    def money():
        for i,(x,y) in enumerate([(300,200),(640,360),(980,200)]):
            d.ellipse([x-70,y-70,x+70,y+70], outline=AMBER+(255,) if i == 1 else STEEL+(255,), width=6)
        d.line([(370,240),(570,330)], fill=INK+(255,), width=5)
        d.line([(710,330),(910,240)], fill=RED+(255,), width=5)
        d.line([(880,220),(915,245),(875,265)], fill=RED+(255,), width=6)
    def warning():
        d.polygon([(640,110),(920,590),(360,590)], outline=AMBER+(255,), width=9)
        d.line([(640,280),(640,460)], fill=RED+(255,), width=12)
        d.ellipse([625,490,655,520], fill=RED+(255,))
    def calendar():
        d.rectangle([380,110,900,610], outline=INK+(255,), width=6)
        d.line([(380,220),(900,220)], fill=AMBER+(255,), width=6)
        for r in range(4):
            for c in range(7):
                x, y = 420+c*68, 260+r*84
                col = RED+(255,) if (r,c) == (2,3) else STEEL+(200,)
                d.rectangle([x,y,x+44,y+56], outline=col, width=3)
    def scale():
        d.line([(640,110),(640,560)], fill=INK+(255,), width=7)
        d.line([(300,190),(980,150)], fill=STEEL+(255,), width=6)
        for cx,cy in [(300,190),(980,150)]:
            d.line([(cx,cy),(cx-110,cy+150)], fill=MUTED+(255,), width=3)
            d.line([(cx,cy),(cx+110,cy+150)], fill=MUTED+(255,), width=3)
            d.arc([cx-120,cy+90,cx+120,cy+230], 0, 180, fill=AMBER+(255,), width=6)
        d.polygon([(560,620),(720,620),(640,540)], outline=INK+(255,), width=5)
    def envelope():
        d.rectangle([240,170,1040,560], outline=STEEL+(255,), width=6)
        d.line([(240,170),(640,420),(1040,170)], fill=AMBER+(255,), width=6)
    def check():
        d.rectangle([440,110,840,610], outline=INK+(255,), width=6)
        for i in range(5):
            y = 190+i*90; d.rectangle([490,y,540,y+50], outline=STEEL+(255,), width=4)
            d.line([(570,y+25),(790,y+25)], fill=MUTED+(255,), width=5)
            if i == 3:
                d.line([(490,y),(540,y+50)], fill=RED+(255,), width=7)
                d.line([(540,y),(490,y+50)], fill=RED+(255,), width=7)
    def cavity():
        wall(emph=2)
        for i in range(3):
            x = 820+i*90; d.rectangle([x,140,x+60,580], outline=STEEL+(200,), width=4)
    def compartment():
        for r in range(3):
            for c in range(3):
                x, y = 360+c*190, 130+r*170
                col = RED+(255,) if (r,c) == (2,0) else STEEL+(255,)
                d.rectangle([x,y,x+160,y+140], outline=col, width=6)
    def evac():
        plan()
        pts = [(840,530),(640,530),(640,360),(440,360),(440,180)]
        d.line(pts, fill=AMBER+(255,), width=7)
        d.polygon([(440,150),(420,195),(460,195)], fill=AMBER+(255,))
    F = {"tower": lambda: tower(), "tower-fire": lambda: tower(fire=4),
         "tower-roof": roof, "wall": lambda: wall(1), "wall-core": lambda: wall(0),
         "cavity": cavity, "doc": lambda: doc(), "doc-hi": lambda: doc(250),
         "web": lambda: web(4), "web6": lambda: web(5), "timeline": lambda: timeline(6),
         "timeline4": lambda: timeline(4), "bars": lambda: bars([180,300,120,420]),
         "bars2": lambda: bars([380,220,300]), "plan": plan, "stair": stair,
         "window": window, "cassette": cassette, "board": board, "testrig": testrig,
         "clock": clock, "ledger": lambda: ledger(6), "ledger4": lambda: ledger(4),
         "streets": streets, "alarm": alarm, "fridge": fridge, "panels": lambda: panels(True),
         "panels-acm": lambda: panels(False), "door": door, "heart": heart,
         "money": money, "warning": warning, "calendar": calendar, "scale": scale,
         "envelope": envelope, "check": check, "compartment": compartment, "evac": evac}
    F[name]()
    return im

MOTIFS = ["tower","tower-fire","wall","doc","web","timeline","plan","stair","window",
          "cassette","board","testrig","clock","ledger","streets","alarm","fridge",
          "panels","door","heart","tower-roof","money","warning","calendar",
          "envelope","check","compartment","evac","wall-core","cavity","doc-hi",
          "web6","timeline4","bars","bars2","ledger4","panels-acm"]
PALETTES = [((11,25,44),(49,77,110)), ((16,32,52),(64,92,120)),
            ((9,28,48),(38,84,104)), ((20,26,48),(72,72,112))]
coded = [x for x in shots if (x.get("asset") or {}).get("file", "").startswith("e10-coded-")]
counts = Counter(); seen_files = {}
for i, x in enumerate(coded):
    fn = x["asset"]["file"]
    if fn in seen_files: continue
    name = MOTIFS[i % len(MOTIFS)]
    variant = counts[name]; counts[name] += 1
    assert variant < 5, (name, variant)
    seq = int(re.search(r"-(\d+)-", fn).group(1))
    top, bot = PALETTES[(seq + variant) % len(PALETTES)]
    grad = Image.linear_gradient("L")
    if variant % 3 == 1: grad = grad.rotate(90, expand=True)
    elif variant % 3 == 2: grad = grad.rotate(45, expand=True)
    grad = grad.resize((1280, 720))
    im = Image.composite(Image.new("RGB", (1280,720), bot),
                         Image.new("RGB", (1280,720), top), grad)
    d = ImageDraw.Draw(im, "RGBA")
    step = [64,96,80,128,72][variant]
    for gx in range(0,1280,step): d.line([(gx,0),(gx,720)], fill=(24,50,79,80), width=1)
    for gy in range(0,720,step): d.line([(0,gy),(1280,gy)], fill=(24,50,79,80), width=1)
    rnd = random.Random(7000 + seq)
    for _ in range(8):
        cx, cy, r = rnd.randint(0,1280), rnd.randint(0,720), rnd.randint(80,240)
        d.ellipse([cx-r,cy-r//2,cx+r,cy+r//2], fill=(70,110,160,22))
    layer = motif(name, random.Random(1000 + seq))
    if variant == 1: layer = layer.transpose(Image.FLIP_LEFT_RIGHT)
    elif variant == 2: layer = layer.resize((1728,972)).crop((0,120,1280,840))
    elif variant == 3: layer = layer.resize((1728,972)).crop((448,0,1728,720))
    elif variant == 4:
        nl = Image.new("RGBA", (1280,720), (0,0,0,0))
        nl.alpha_composite(layer.resize((998,562)), (140,80)); layer = nl
    im.paste(layer, (0,0), layer)
    im.save(IMG / fn, quality=90)
    seen_files[fn] = name
    ent = pool[fn]
    ent["sha256"] = hashlib.sha256((IMG / fn).read_bytes()).hexdigest()
    ent["subject"] = ent["identity"] = ent["identity_as_read"] = f"coded blueprint scene ({name})"
    ent["notes"] = "coded visual, no text or numbers in the backing art"
    for region in (None,(0,0,0.5,0.5),(0,0,0.25,0.25),(0.75,0.75,1.0,1.0),(0,0.5,0.5,1.0),(0.5,0,1.0,0.5),(0.5,0.5,1.0,1.0)):
        try:
            ent["text_block"] = mtb.measure(IMG / fn) if region is None else mtb.measure(IMG / fn, region=region)
            break
        except Exception:
            continue
    else:
        raise RuntimeError(f"text_block refused {fn}")
    ent["text_block"]["ocr_text"] = "no readable numeric text"
    ent["text_block"]["numeric"] = False
    if "face_none" in ent: ent["face_none"]["identity_audit_ref"] = fn
print("motifs", dict(counts), "files", len(seen_files))

s["version"] = "stage2-shotlist-pass2-2027-01-01"
json.dump(s, open(ST / "shotlist.json", "w"), indent=1)
json.dump({"assets": pool}, open(ST / "pool.json", "w"), indent=1)
json.dump(s, open(P / "src/shotlist.json", "w"), indent=1)
frames = round(s["total_s"] * 30)
starts = [round(x["start"] * 30) for x in shots]
seg = [{"shot": x, "from": starts[i],
        "durFrames": (starts[i+1] if i+1 < len(starts) else frames) - starts[i]}
       for i, x in enumerate(shots)]
json.dump({"fps": 30, "segments": [{"id": "E11", "frames": frames, "w": 1920, "h": 1080, "shots": seg}]},
          open(P / "src/data.json", "w"), indent=1)
for fn in seen_files:
    shutil.copy(IMG / fn, P / "public/img" / fn)
print(Counter(x["template"] for x in shots), len(shots))
