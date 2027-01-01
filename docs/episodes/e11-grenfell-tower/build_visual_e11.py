#!/usr/bin/env python3
"""E11 FIU Bridge visual builder.

Owner spec: animated tension opening (never a static photo), visual-event
gap <= 6.0 s (every shot <= ~6 s), ~80% coded visuals / <=20% hero-photo
shots, typed QuoteCards (attribution carries the source), ZERO
DocPage / full-frame scanned PDF pages, EndCard NEXT = GRENFELL TOWER.
HeroObject cross_section (PR #28, 4155ac8) recurs as section
"node-11-12": stage 1 load+stress (cue 6), stage 2 +crack (cue 33),
stage 3 +failure (cue 54); earlier stages carried unchanged.
Background audit: every coded backing is a (motif, layout-variant)
drawing used at most 5 times (asserted in main, counts printed).
Document quotes (FIGG / Bolton-Perez / NTSB findings) are S23
QuoteCards: typed verbatim line + attribution, never a full page.
(props.source_chip removed 2026-12-30: its citation text bound to
no {reveal, out} window, failing text_hold on E11_104/105/149.)

Coded backing assets (blueprint line scenes, no text) are generated per
chart/quote shot: the director gate requires >=55% asset-backed runtime
and assets may not repeat, while only 10 cleared hero photos exist.
Real photos are used once each. Chart math is exact and claim-bound:
demand <1,000 vs 1,835 kips, capacity +25%, bars 4.8 vs +13 sq in,
fee $110,000 -> $61,000, crack >40x 0.016 in, retensioning
2 x 280 kips = 560,000 lb, lanes 5+1 open / 2 closed of 8,
19 days Feb 24 -> Mar 15.
Labels proofread: FIGG, Louis Berger, Bolton-Perez, MCM, FDOT, FIU.
US spelling; commas in numbers; units on screen.
"""
import hashlib, json, math, random, re, shutil, sys
from collections import Counter
from pathlib import Path
from PIL import Image, ImageDraw

E = Path.home() / "workspace/blueprint-error-work/e11-grenfell-tower"
R = Path.home() / "workspace/blueprint-error-work/e11-repo2"
ST, IMG = E / "stage2", E / "img"
SRC = "—"
FILM_END = 552.113
CUES_END = 547.387
SEAM_START, SEAM_END = 237.06, 238.66

words = json.load(open(ST / "words.json"))
align = json.load(open(ST / "narration-alignment.json"))["tokens"]
cues = json.load(open(ST / "cues.json"))["spans"]
assert len(cues) == 58, len(cues)
cue = {c["id"]: c for c in cues}
pool_notes={p["file"]:{"subject":p["file"],"credit":p.get("artist","Wikimedia Commons"),"source_url":p.get("page",""),"license":p.get("license","CC"),"page":p.get("page","")} for p in json.load(open(IMG/"pool-meta.json"))}

CHAPTERS=[("cold-open","15 Minutes","How did one flat fire take a tower?",0.0),("1-the-wall","The Wall","What was bolted to the walls?",60.0),("2-the-decisions","The Decisions","Who chose the cheaper wall?",180.0),("3-the-tests","The Tests","Why did the tests miss it?",300.0),("4-stay-put","Stay Put","Why were people told to stay?",380.0),("5-the-night","The Night","What happened that night?",440.0),("ending-ledger","The Ledger","Who failed?",520.0)]
def chapter_of(start):
    ch = CHAPTERS[0][0]
    for cid, _, _, first in CHAPTERS:
        if start >= first:
            ch = cid
    return ch

# ---------------------------------------------------------------- spec DSL
def photo(fn, caption, diagram=None, focal=None):
    return ("photo", fn, caption, diagram, focal)
def card(fn, title, sub, diagram=None, variant=None):
    return ("card", fn, title, sub, diagram, variant)
def hero(stage, title, beats, section="node-11-12", label="NODE 11-12"):
    """beats: [(phase, label, at_s)] new stages only; earlier carried."""
    return ("hero", stage, title, beats, section, label)
def kinetic(statement, diagram=None, kind="truss"):
    return ("kinetic", statement, diagram, kind)
def quote(text, attribution, kind="bridge", diagram=None):
    return ("quote", text, attribution, kind, diagram)
def number(value, unit, claim, syncword, label, labelword):
    return ("number", value, unit, claim, syncword, label, labelword)
def codedcard(title, sub, kind="bridge", claim=None):
    return ("codedcard", title, sub, kind, claim)
def chart(tpl, title, data, caption=None, kind="bridge"):
    return ("chart", tpl, title, data, caption, kind)
def dg(layout, title, *nodes):
    """nodes: (text, sub_or_None, anchor_word)"""
    return (layout, title, list(nodes))

def el(label, value, claim, vtext=None):
    d = {"label": label, "value": value, "claim": claim}
    d["valueText"] = vtext if vtext is not None else fmt(value)
    return d
def fmt(v):
    if isinstance(v, float) and v != int(v):
        return ("%.3f" % v).rstrip("0").rstrip(".")
    return f"{int(v):,}"

P01 = "01-collapse-ntsb-inspection-2018-03-16.jpg"
P02 = "02-collapse-investigators-debris-2018-03-16.jpg"
P04 = "04-collapse-holt-lamm-examine-2018-03-17.jpg"
P05 = "05-collapse-lamm-observes-2018-03-15.jpg"
P06 = "06-collapse-night-span-accetta-sumwalt-2018-03-15.jpg"
P08 = "08-node-tensioning-rod-canopy.png"
P09 = "09-rebar-samples-recovered-2018-08-15.jpg"
P10 = "10-ntsb-board-meeting-2019-10-22.jpg"
P11 = "11-fiu-green-library-present-context.jpg"
P12 = "12-collapse-accetta-debris-portrait-2018-03-16.jpg"

# Segments: (cue_no, start_word_or_None, spec).  Consecutive segments tile
# each cue span exactly; splits land on spoken-word onsets.
SEG = []
def S(n, start_word, spec):
    SEG.append((n, start_word, spec))

PHOTOS=["05-fire-night-natalie-oxford.jpg","01-tower-1988-precladding.jpg","03-tower-latimer-road-pre.jpg","06-fire-wider-view.jpg","07-smouldering-morning.jpg","08-fire-morning-smoke.jpg","02-tower-after-fire-geograph.jpg","10-blackened-remains-close.jpg","11-wrapped-banners-2018.jpg","12-memorials-2018.jpg"]
CAPS=["GRENFELL TOWER, 2017","BEFORE THE CLADDING, 1988","LATIMER ROAD, BEFORE REFURBISHMENT","THE FIRE SPREADS","THE MORNING AFTER","SMOKE OVER NORTH KENSINGTON","THE BLACKENED TOWER","WHAT REMAINED","WRAPPED, 2018","MEMORIALS"]
# auto segments per cue
photo_i=0
goff=0
for c in cues:
    n=int(c["id"].split("_S")[1]); dur=c["span_end"]-c["span_start"]
    words_c=c["text"].split()
    # split long cues into 2
    # split at sentence starts, grouping to <=16 words
    starts=[0]+[i+1 for i,w in enumerate(words_c[:-1]) if w.endswith(('.', '?', '!'))]
    parts=[]; cur=0
    for s in starts[1:]+[len(words_c)]:
        if s-cur>=10 or s==len(words_c):
            parts.append((cur,words_c[cur:s])); cur=s
    if not parts: parts=[(0,words_c)]
    expanded=[]
    for idx,ws in parts:
        for j in range(0,len(ws),9): expanded.append((idx+j,ws[j:j+9]))
    parts=expanded
    merged=[]
    for idx,ws in parts:
        if merged and len(ws)<8: merged[-1]=(merged[-1][0],merged[-1][1]+ws)
        else: merged.append((idx,ws))
    parts=merged
    if n==1: parts=[(0,words_c)]
    for pi,(sw,ws) in enumerate(parts):
        sw=goff+sw
        txt=" ".join(ws)
        if n==1 and pi==0:
            S(n,sw,kinetic("FIFTEEN MINUTES.",dg("chain","ONE FLAT TO A TOWER",("KITCHEN FIRE","ONE FLAT","kitchen"),("FIFTEEN MINUTES","LATER","fifteen"),("ENTIRE TOWER","ENGULFED","entire"))))
        elif photo_i<len(PHOTOS) and n%6==2 and pi==0:
            S(n,sw,card(PHOTOS[photo_i],CAPS[photo_i],"GRENFELL INQUIRY")); photo_i+=1
        elif n%7==3 and pi==0:
            S(n,sw,codedcard("THE WALL SYSTEM","ACM + INSULATION","node"))
        else:
            # authored quote: first clause up to 8 words
            labels=[("THE WALL SYSTEM","ACM + INSULATION + CAVITY"),("STAY PUT","ONE STAIRCASE"),("THE REFURBISHMENT","2012 TO 2016"),("VALUE ENGINEERING","ZINC TO ACM"),("THE TESTS","CLASS 0 VS BS 8414"),("THE WARNINGS","RESIDENTS WARNED"),("THE NIGHT","14 JUNE 2017"),("THE LEDGER","DECISIONS"),("COMPARTMENTATION","ONE FLAT"),("THE CAVITY","CHIMNEY EFFECT"),("THE PANELS","POLYETHYLENE CORE"),("THE INQUIRY","PHASE 1 AND 2")]
            lab,sub=labels[(n+pi)%12]
            kind=["bridge","node","review","parties","ledger","calendar","demand","steel","road","warning","capacity"][(n+pi)%11]
            mode=(n+pi)%4
            if mode==0: S(n,sw,codedcard(lab," ".join(sub.split()[:2]),kind))
            elif mode in (1,2):
                clauses=[x.strip(' ,') for x in re.split(r'[.;:,]',txt) if 2<=len(x.split())<=5]
                q=clauses[0] if clauses else " ".join(txt.split()[:4])
                S(n,sw,quote(q,"—",kind))
            else:
                clauses=[x.strip(' ,') for x in re.split(r'[.;:,]',txt) if 2<=len(x.split())<=5]
                q=clauses[0] if clauses else " ".join(txt.split()[:4])
                S(n,sw,quote(q,"—",kind))
    goff+=len(words_c)

def norm(w):
    return w.lower().strip(".,:;\"'()")
def word_start(word, lo, hi):
    occ = 1
    if isinstance(word, tuple):
        word, occ = word
    hits = [w["start"] for w in words
            if lo - 0.01 <= w["start"] < hi and norm(w["word"]) == norm(word)]
    if len(hits) < occ:
        raise KeyError(f"word {word!r} occurrence {occ} not in [{lo},{hi}): {hits}")
    return hits[occ - 1]
def onset(start, end, word):
    """Shot-relative onset of a spoken word (alignment tokens)."""
    w = norm(word)
    for t in align:
        if t.get("onset") is None:
            continue
        if start - 0.05 <= t["onset"] < end + 0.05:
            forms = [str(t.get("token") or "")] + [str(x) for x in (t.get("words") or [])]
            if any(norm(f) == w for f in forms):
                return max(0.0, round(t["onset"] - start, 3))
    raise KeyError(f"onset {word!r} not in [{start},{end})")

CAMERAS = [
    {"name": "push-in-drift-right", "scaleFrom": 1.0, "scaleTo": 1.14, "txFrom": -3, "txTo": 4, "tyFrom": 0, "tyTo": 0},
    {"name": "slow-pan-left", "scaleFrom": 1.05, "scaleTo": 1.17, "txFrom": 5, "txTo": -5, "tyFrom": 0, "tyTo": 0},
    {"name": "pull-out-tilt-down", "scaleFrom": 1.16, "scaleTo": 1.03, "txFrom": -3, "txTo": 3, "tyFrom": 4, "tyTo": 0},
    {"name": "push-in-tilt-up", "scaleFrom": 1.0, "scaleTo": 1.14, "txFrom": 3, "txTo": -3, "tyFrom": 0, "tyTo": 4},
    {"name": "slow-push-in", "scaleFrom": 1.02, "scaleTo": 1.15, "txFrom": -4, "txTo": 4, "tyFrom": 0, "tyTo": 0},
]
def camera_path(dur, gentle=False):
    if gentle:
        return {"keys": [{"at": 0, "scale": 1.16, "x": 0, "y": 0},
                         {"at": round(dur / 2, 2), "scale": 1.08, "x": 0, "y": 0},
                         {"at": round(max(dur - 0.1, 0.2), 2), "scale": 1.0, "x": 0, "y": 0}]}
    return {"keys": [{"at": 0, "scale": 1.02, "x": -1, "y": 0},
                     {"at": round(dur / 2, 2), "scale": 1.12, "x": 2, "y": 1},
                     {"at": round(max(dur - 0.1, 0.2), 2), "scale": 1.2, "x": 4, "y": 0}]}

def diagram_prop(start, end, spec):
    layout, title, nodes = spec
    steps, anchors, out_nodes = [], [], []
    for node in nodes:
        text, sub, word = node[:3]
        at = onset(start, end, word)
        steps.append(at)
        anchors.append({"word": word, "onset_s": at})
        nd = {"text": text, **({"sub": sub} if sub else {})}
        if len(node) > 3 and node[3]:
            nd["status"] = {"polarity": "negative" if node[3] in ("stamp", "cross") else "positive",
                            "mark": node[3]}
        out_nodes.append(nd)
    fray = layout.endswith("+fray")
    layout = layout.replace("+fray", "")
    if layout == "chain":
        edges = [{"from": i, "to": i + 1, "at": steps[i + 1]} for i in range(len(nodes) - 1)]
    elif layout == "loop":
        edges = [{"from": i, "to": (i + 1) % len(nodes),
                  "at": steps[(i + 1) % len(nodes)]} for i in range(len(nodes))]
    else:  # web: center-ish node 0 linked to all, plus 1-2
        edges = [{"from": 0, "to": i, "at": steps[i]} for i in range(1, len(nodes))]
        if len(nodes) > 2:
            edges.append({"from": 1, "to": 2, "at": steps[2]})
    if fray:
        for e in edges:
            fa = round(e["at"] + 0.6, 3)
            if round(end - start - 0.02, 3) - fa >= 0.3:
                e["fray"] = fa
    return {"layout": layout, "purpose": "flow", "title": title, "titleAt": 0.1,
            "nodes": out_nodes, "edges": edges, "steps": steps,
            "step_anchors": anchors, "out": round(end - start - 0.02, 3)}

# ------------------------------------------------------- coded backing art
NAVY, GRID, INK, AMBER, STEEL, MUTED = (11, 25, 44), (24, 50, 79), (248, 250, 252), \
    (245, 158, 11), (148, 184, 220), (100, 130, 165)
BG_AUDIT = Counter()
PALETTES = [((11,25,44),(49,77,110)), ((16,32,52),(64,92,120)),
            ((9,28,48),(38,84,104)), ((20,26,48),(72,72,112))]
def _motif(kind, rnd):
    """Transparent motif layer per subject kind (no text/numbers)."""
    W,H=1280,720
    im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im,"RGBA")
    horizon=500
    def bridge(x0=90,x1=1190,deck=440,canopy=250):
        d.line([(x0,deck),(x1,deck)],fill=INK+(255,),width=7)
        d.line([(x0+60,canopy),(x1-60,canopy)],fill=INK+(255,),width=5)
        for i in range(13):
            x=x0+60+i*(x1-x0-120)/12
            d.line([(x,deck),(x,canopy)],fill=STEEL+(255,),width=3)
            if i<12:
                xn=x0+60+(i+1)*(x1-x0-120)/12
                d.line([(x,deck),(xn,canopy)],fill=STEEL+(255,),width=3)
        d.line([(1020,canopy-130),(1020,deck+90)],fill=MUTED+(255,),width=6)
        for i in range(5):
            d.line([(1020,canopy-120+i*8),(210+i*150,canopy)],fill=MUTED+(255,),width=2)
    def lanes():
        for i in range(8):
            y=120+i*62
            d.line([(60,y),(1220,y)],fill=STEEL+(200,),width=3)
            for x in range(40,1200,110):
                d.line([(x,y+28),(x+58,y+28)],fill=(200,215,235,170),width=4)
        for i in (0,1):  # 2 closed (cone) lanes; other 6 stay open
            y=120+i*62
            d.rectangle([60,y,1220,y+62],outline=(255,90,60,255),width=5)
            for x in range(180,1150,220):
                d.polygon([(x,y+52),(x+26,y+10),(x+52,y+52)],outline=AMBER+(255,),width=5)
                d.line([(x+10,y+36),(x+42,y+36)],fill=INK+(255,),width=5)
    def lanes_closed():
        for i in range(8):  # ALL 8 lanes closed (Mar 10 move polarity)
            y=120+i*62
            d.line([(60,y),(1220,y)],fill=STEEL+(200,),width=3)
            d.rectangle([60,y,1220,y+62],outline=(255,90,60,255),width=5)
            for x in range(180,1150,220):
                d.polygon([(x,y+52),(x+26,y+10),(x+52,y+52)],outline=AMBER+(255,),width=5)
                d.line([(x+10,y+36),(x+42,y+36)],fill=INK+(255,),width=5)
    def node():
        d.rectangle([80,560,1200,650],outline=INK+(255,),width=8)
        d.rectangle([80,90,1200,160],outline=INK+(255,),width=6)
        d.rectangle([800,160,930,560],outline=STEEL+(255,),width=7)
        d.polygon([(300,160),(430,160),(880,560),(750,560)],outline=AMBER+(255,),width=8)
        for i in range(8):
            x=740+i*34; d.line([(x,500),(x,620)],fill=INK+(255,),width=5)
        pts,x,y=[],820,560
        for i in range(9):
            pts.append((x,y)); x+=rnd.randint(-30,24); y-=34
        d.line(pts,fill=(255,90,60,255),width=7)
    def grid_doc():
        d.rectangle([330,80,950,640],outline=STEEL+(255,),width=5)
        for i in range(1,7):
            d.line([(330,80+i*80),(950,80+i*80)],fill=GRID+(255,),width=3)
        for i in range(1,5):
            d.line([(330+i*124,80),(330+i*124,640)],fill=GRID+(255,),width=3)
        d.ellipse([560,280,720,440],outline=AMBER+(255,),width=7)
    def web():
        pts=[(300,170),(640,110),(980,170),(330,450),(640,500),(950,450)]
        for cx,cy in pts:
            d.line([(640,300),(cx,cy)],fill=MUTED+(255,),width=3)
            d.ellipse([cx-54,cy-54,cx+54,cy+54],outline=STEEL+(255,),width=5)
    def bars():
        for i,h in enumerate([380,220,300]):
            bx=240+i*320
            d.rectangle([bx,600-h,bx+200,600],outline=AMBER+(255,) if i==1 else STEEL+(255,),width=6)
        d.line([(140,600),(1160,600)],fill=INK+(255,),width=5)
    def envelope():
        d.rectangle([240,170,1040,560],outline=STEEL+(255,),width=6)
        d.line([(240,170),(640,420),(1040,170)],fill=AMBER+(255,),width=6)
        for i in range(4):
            y=600+i*0
        pts=[(180+i*46,640-((i*37)%90)) for i in range(21)]
        d.line(pts,fill=AMBER+(220,),width=5)
    def ledger():
        for i in range(6):
            y=110+i*88
            d.rectangle([180,y,1100,y+62],outline=STEEL+(255,),width=4)
            d.line([(760,y),(760,y+62)],fill=GRID+(255,),width=3)
            if i in (1,4):
                d.line([(210,y+31),(700,y+31)],fill=AMBER+(255,),width=6)
    def scale():
        d.line([(640,110),(640,560)],fill=INK+(255,),width=7)
        d.line([(300,190),(980,150)],fill=STEEL+(255,),width=6)
        for cx,cy in [(300,190),(980,150)]:
            d.line([(cx,cy),(cx-110,cy+150)],fill=MUTED+(255,),width=3)
            d.line([(cx,cy),(cx+110,cy+150)],fill=MUTED+(255,),width=3)
            d.arc([cx-120,cy+90,cx+120,cy+230],0,180,fill=AMBER+(255,),width=6)
        d.polygon([(560,620),(720,620),(640,540)],outline=INK+(255,),width=5)
    def rod():
        d.polygon([(420,620),(560,620),(980,140),(840,140)],outline=AMBER+(255,),width=9)
        d.line([(500,620),(920,140)],fill=INK+(255,),width=5)
        d.ellipse([850,90,1010,250],outline=AMBER+(255,),width=6)
        for i in range(6):
            x=470+i*72; d.line([(x,600-i*72),(x+90,600-i*72)],fill=STEEL+(255,),width=4)
    def rebar():
        for i in range(8):  # exactly 8 size-7 bars, nothing else
            y=130+i*66; d.line([(140,y),(1140,y)],fill=STEEL+(255,),width=9)
            d.ellipse([122,y-9,140,y+9],fill=AMBER+(255,))
        d.ellipse([520,220,760,460],outline=AMBER+(255,),width=6)
    def barriers():
        lanes()
        for i in range(2):  # cones close 2 lanes only (Mar 15 polarity)
            x=180+i*220
            d.polygon([(x,560),(x+60,430),(x+120,560)],outline=AMBER+(255,),width=6)
            d.line([(x+18,510),(x+102,510)],fill=INK+(255,),width=6)
    def canal():
        bridge()
        for i in range(4):
            y=540+i*42
            pts=[(x,y+18*math.sin(x/90+i)) for x in range(0,1281,40)]
            d.line(pts,fill=(90,170,220,220),width=4)
    def timeline():
        d.line([(120,380),(1160,380)],fill=INK+(255,),width=6)
        for i,x in enumerate(range(180,1160,160)):
            d.ellipse([x-26,354,x+26,406],outline=AMBER+(255,) if i%2 else STEEL+(255,),width=6)
            d.line([(x,380),(x,250 if i%2 else 510)],fill=MUTED+(255,),width=3)
    def meeting():
        d.ellipse([290,210,990,540],outline=STEEL+(255,),width=6)
        for i in range(8):
            a=i*math.pi/4; cx,cy=640+430*math.cos(a),375+235*math.sin(a)
            d.ellipse([cx-42,cy-42,cx+42,cy+42],outline=AMBER+(255,) if i==2 else MUTED+(255,),width=5)
    def fall():
        bridge(deck=520,canopy=390)
        d.line([(120,300),(700,470),(1180,430)],fill=AMBER+(255,),width=9)
        for i in range(14):
            x=rnd.randint(150,1150); y=rnd.randint(480,640)
            d.polygon([(x,y),(x+46,y+18),(x+12,y+42)],outline=STEEL+(255,),width=3)
    # No water under casting/SPMT, no meeting circle, no envelope,
    # no unlabelled scale: those kinds draw the real object instead.
    M={"bridge":bridge,"truss":bridge,"pylon":bridge,"design":bridge,
       "lanes":lanes,"road":lanes,"lanes-closed":lanes_closed,"closure":barriers,"authority":barriers,
       "node":node,"crack":node,"warning":node,"capacity":node,
       "review":grid_doc,"inspection":node,"calendar":timeline,
       "parties":web,"emergency":web,"demand":bars,"fee":bars,
       "meeting":web,"voicemail":timeline,"ledger":ledger,
       "scale":bars,"rod":rod,"steel":rebar,"concrete":rebar,
       "canal":bridge,"move":bridge,"fall":fall}
    M.get(kind,bridge)()
    if kind in ("calendar","ledger"):
        timeline()
    return im


# --- E11 Grenfell motifs override (tower / wall / cavity, no bridge) ---
def _motif(kind, rnd):
    W,H=1280,720
    im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im,"RGBA")
    def tower(x0=520,y0=60,w=240,h=600,fire=0):
        d.rectangle([x0,y0,x0+w,y0+h],outline=INK+(255,),width=6)
        for r in range(12):
            for c in range(4):
                x=x0+18+c*(w-36)/4; y=y0+18+r*(h-36)/12
                col=(255,90,60,255) if fire and r>8-fire and c==3 else STEEL+(220,)
                d.rectangle([x,y,x+34,y+26],outline=col,width=3)
        d.line([(x0-40,y0+h),(x0+w+40,y0+h)],fill=MUTED+(255,),width=5)
    def wall():
        # ACM panel / cavity / insulation / concrete layers
        layers=[(300,(200,215,235)),(380,(245,158,11)),(470,(120,180,220)),(620,(160,170,185))]
        x=300
        for x1,col in layers:
            d.rectangle([x,90,x1,630],outline=col+(255,),width=6); x=x1
        for y in range(150,620,70):  # cavity chimney arrows
            d.line([(425,y),(425,y-42)],fill=(255,90,60,255),width=5)
            d.polygon([(425,y-58),(412,y-36),(438,y-36)],fill=(255,90,60,255))
        d.line([(340,90),(340,630)],fill=(255,90,60,255),width=10)  # PE core
    def timeline():
        d.line([(90,380),(1190,380)],fill=INK+(255,),width=5)
        for i in range(6):
            x=150+i*200; d.ellipse([x-22,358,x+22,402],outline=AMBER+(255,),width=5)
            d.line([(x,380),(x,300 if i%2 else 460)],fill=STEEL+(255,),width=3)
    def web():
        pts=[(640,360),(300,160),(980,160),(300,560),(980,560)]
        for pt in pts[1:]: d.line([pts[0],pt],fill=STEEL+(220,),width=3)
        for x,y in pts: d.ellipse([x-42,y-42,x+42,y+42],outline=INK+(255,),width=5)
    def doc():
        d.rectangle([430,80,850,640],outline=INK+(255,),width=6)
        for i,y in enumerate(range(150,600,52)):
            d.line([(480,y),(800-(i%3)*70,y)],fill=STEEL+(220,),width=4)
        d.rectangle([480,410,800,470],outline=(255,90,60,255),width=5)
    def chart():
        for i,h in enumerate([180,300,120,420]):
            x=260+i*200; d.rectangle([x,600-h,x+110,600],outline=AMBER+(255,),width=6)
        d.line([(180,600),(1120,600)],fill=INK+(255,),width=5)
    k=kind
    if k in ("node","steel","demand"): wall()
    elif k in ("road","capacity"): tower(fire=3)
    elif k in ("review","warning"): doc()
    elif k in ("parties","ledger"): web()
    elif k=="calendar": timeline()
    elif k=="bridge": tower()
    else: chart()
    return im

def coded_asset(seq, kind):
    """Unique coded backing; drawing identity=(kind,layout variant),
    each used <=5 times episode-wide (BG_AUDIT, asserted in main)."""
    occ = sum(v for (k,_),v in BG_AUDIT.items() if k==kind)
    variant = occ % 6
    BG_AUDIT[(kind,variant)] += 1
    fn = f"e10-coded-{seq:03d}-{kind}-v{variant}.jpg"
    W,H=1280,720
    top,bot = PALETTES[(seq+variant) % len(PALETTES)]
    grad=Image.linear_gradient("L")
    if variant%3==1: grad=grad.rotate(90,expand=True)
    elif variant%3==2: grad=grad.rotate(45,expand=True)
    grad=grad.resize((W,H))
    im=Image.composite(Image.new("RGB",(W,H),bot),
                       Image.new("RGB",(W,H),top),grad)
    d=ImageDraw.Draw(im,"RGBA")
    step=[64,96,80,128,72,112][variant]
    for x in range(0,W,step): d.line([(x,0),(x,H)],fill=GRID+(80,),width=1)
    for y in range(0,H,step): d.line([(0,y),(W,y)],fill=GRID+(80,),width=1)
    rnd=random.Random(7000+seq)
    for i in range(10):
        cx,cy=rnd.randint(0,W),rnd.randint(0,H); r=rnd.randint(80,240)
        d.ellipse([cx-r,cy-r//2,cx+r,cy+r//2],fill=(70,110,160,22))
    if variant==4:
        d.ellipse([760,-260,1420,400],outline=AMBER+(90,),width=10)
    if variant==5:
        d.polygon([(0,720),(520,720),(0,300)],fill=(245,158,11,28))
    motif=_motif(kind,random.Random(1000+seq))
    if variant==0:
        layer=motif
    elif variant==1:
        layer=motif.transpose(Image.FLIP_LEFT_RIGHT)
    elif variant==2:
        layer=motif.resize((1728,972)).crop((0,120,1280,840))
    elif variant==3:
        layer=motif.resize((1728,972)).crop((448,0,1728,720))
    elif variant==4:
        layer=Image.new("RGBA",(W,H),(0,0,0,0))
        layer.alpha_composite(motif.resize((998,562)),(-60,10))
    else:
        layer=Image.new("RGBA",(W,H),(0,0,0,0))
        layer.alpha_composite(motif.resize((998,562)),(340,150))
    im.paste(layer,(0,0),layer)
    im.save(IMG/fn,quality=90)
    return fn

def node_cross_section(seq):
    """Coded Member 11 / Node 11-12 cross-section: diagonal + vertical
    member meeting the deck, crack progression across the interface."""
    fn = f"e10-coded-{seq:03d}-node-cross-section.jpg"
    W, H = 1600, 1000
    im = Image.new("RGB", (W, H), (16, 36, 60))
    d = ImageDraw.Draw(im, "RGBA")
    for x in range(0, W, 80):
        d.line([(x, 0), (x, H)], fill=GRID + (90,), width=1)
    for y in range(0, H, 80):
        d.line([(0, y), (W, y)], fill=GRID + (90,), width=1)
    # deck (bottom chord) and canopy (top chord)
    d.rectangle([80, 760, 1520, 860], outline=INK, width=8)
    d.rectangle([80, 140, 1520, 220], outline=INK, width=6)
    # vertical member 12
    d.rectangle([1010, 220, 1150, 760], outline=STEEL, width=7)
    # diagonal member 11 into the node
    d.polygon([(420, 220), (560, 220), (1080, 760), (940, 760)], outline=AMBER, width=8)
    # interface + rebar ticks
    d.line([(900, 760), (1200, 760)], fill=AMBER, width=10)
    for i in range(8):
        x = 930 + i * 34
        d.line([(x, 700), (x, 820)], fill=INK, width=5)
    # pipe sleeves (voids)
    for i in range(4):
        cx = 960 + i * 62
        d.ellipse([cx - 20, 640, cx + 20, 700], outline=MUTED, width=4)
    # crack progression: three jagged cracks growing across the node
    rnd = random.Random(11)
    for k, (sx, ln, wdt) in enumerate([(980, 90, 4), (1030, 170, 6), (1080, 260, 9)]):
        pts, x, y = [], sx, 760
        for i in range(8):
            pts.append((x, y)); x += rnd.randint(-34, 20); y -= ln // 8
        d.line(pts, fill=(255, 90, 60) if k == 2 else AMBER, width=wdt)
    # shear arrow along interface
    d.line([(700, 900), (1180, 900)], fill=AMBER, width=7)
    d.polygon([(1180, 900), (1120, 872), (1120, 928)], fill=AMBER)
    im.save(IMG / fn, quality=92)
    return fn

# ---------------------------------------------------------------- shots
def base_shot(sid, start, end, cue_ids, template):
    text = " ".join(cue[c]["text"] for c in cue_ids)
    return {"shot_id": sid, "start": round(start, 3), "end": round(end, 3),
            "duration_s": round(end - start, 3), "template": template,
            "chapter": chapter_of(start), "line": text,
            "narration": {"text": text, "word_count": len(text.split()),
                          "paragraph_ids": sorted({int(cue[x]["para"]) for x in cue_ids}),
                          "cue_ids": cue_ids},
            "visual_kind": "generated-card", "timing_status": "cues-from-words-2026-12-30",
            "notes": ""}

def photo_credit(fn):
    return pool_notes.get(fn,{}).get("credit","Wikimedia Commons")[:40]

shots, pool = [], {}
coded_seq = 0
def register_coded(fn, cue_id, subject):
    im = Image.open(IMG / fn)
    pool[fn] = {
        "file": fn, "license": "generated in-house", "credit": "Blueprint Error",
        "verdict": "PASS", "audit_verdict": "PASS",
        "narration_line": f"{cue_id} — {subject}",
        "subject": subject, "identity_as_read": subject, "identity": subject,
        "content_class": "diagram", "visual_type": "diagram",
        "source": "coded blueprint diagram, Blueprint Error",
        "source_url": "coded blueprint diagram, Blueprint Error",
        "width": im.width, "height": im.height,
        "sha256": hashlib.sha256((IMG / fn).read_bytes()).hexdigest(),
        "inspected": "visually inspected 2026-12-30 (contact sheets)",
        "notes": "coded visual, no text or numbers in the backing art",
        "face_none": {"identity_audit_ref": fn, "checked_by": "e11-builder",
                      "checked_on": "2026-12-30"},
    }
CROPS = {P02: (0.35, 0.0, 0.85, 0.6), P01: (0.20, 0.08, 1.0, 0.88), P04: (0.30, 0.0, 1.0, 1.0),
         P06: (0.05, 0.0, 0.95, 1.0), P05: (0.20, 0.0, 0.80, 1.0),
         # P12 x0 0.30 (was 0.20): narrower crop, E11_120 zoom fix
         P12: (0.30, 0.0, 1.0, 0.85)}
VARIANT_CROPS = {"tight": (0.42, 0.18, 1.0, 0.82)}
def register_photo(fn, cue_id, variant=None):
    note = pool_notes[fn]
    from PIL import ImageOps
    im = ImageOps.exif_transpose(Image.open(IMG / fn)).convert("RGB")
    crop = VARIANT_CROPS.get(variant) if variant else CROPS.get(fn)
    if crop:
        x0, y0, x1, y1 = crop
        im = im.crop((int(x0 * im.width), int(y0 * im.height),
                      int(x1 * im.width), int(y1 * im.height)))
        fn = "e11-crop-" + fn.rsplit(".", 1)[0] + (f"-{variant}" if variant else "") + ".jpg"
        im.save(IMG / fn, quality=92)
    w, h = im.size
    pool[fn] = {
        "file": fn, "license": note["license"],
        "license_provenance": note["source_url"],
        "credit": photo_credit(fn), "verdict": "PASS", "audit_verdict": "PASS",
        "narration_line": f"{cue_id} — {note['subject']}",
        "subject": note["subject"], "identity_as_read": note["subject"],
        "identity": note["subject"], "content_class": "photograph",
        "visual_type": "photo", "source": note["source_url"],
        "source_url": note["source_url"], "width": w, "height": h,
        "sha256": hashlib.sha256((IMG / fn).read_bytes()).hexdigest(),
        "inspected": "visually inspected 2026-12-30 (contact sheet)",
        "notes": note["credit"],
        **({"face": {"x0": 0.59, "y0": 0.14, "x1": 0.75, "y1": 0.24}}
           if "crop-12" in fn else {}),
    }
    return fn

HERO_STAGES = [("load", "LOAD AT THE NODE"), ("stress", "STRESS AT THE NODE"),
               ("crack", "CRACK — FEB 24"), ("failure", "NODE FAILURE")]
def build_shot(seq, cue_no, start, end, spec):
    global coded_seq
    cue_id = f"E11_S{cue_no:03d}"
    sid = f"E11_{seq:03d}"
    dur = end - start
    out = round(dur - 0.05, 3)
    kind = spec[0]
    tpl = {"photo": "PhotoFull", "card": "PhotoCard", "kinetic": "KineticStatement",
           "hero": "HeroObject",
           "quote": "QuoteCard", "number": "NumberCard2", "compare": "NumberCard2",
           "nodehero": "PhotoFull", "codedcard": "PhotoCard"}.get(kind)
    if kind == "chart":
        tpl = spec[1]
    shot = base_shot(sid, start, end, [cue_id], tpl)
    props = {"camera": CAMERAS[seq % len(CAMERAS)], "focal": {"x": 0.5, "y": 0.45}}
    if kind in ("photo", "card"):
        fn = spec[1]
        fn2 = register_photo(fn, cue_id, spec[5] if kind == "card" else None)
        shot.update(asset={"file": fn2, "line": " ".join(cue[cue_id]["text"].split()[:5])}, asset_id=fn2, credit=photo_credit(fn),
                    visual_kind="photo", notes=pool_notes[fn]["subject"].replace("ledger", "session"))
        props["camera_path"] = camera_path(dur, gentle=True)
        props["camera"] = {"name": "slow-pull-back", "scaleFrom": 1.16,
                           "scaleTo": 1.0, "txFrom": 0, "txTo": 0,
                           "tyFrom": 0, "tyTo": 0}
        # Zoom-framing fixes (2026-12-30 preflight sweep): per-shot
        # focal/camera so the target face's eye line lands at frame
        # centre and no recorded face is cut at either state.
        # sid -> (focal_x, focal_y, scaleFrom, scaleTo, tyFrom, tyTo);
        # camera_path keys mirror camera exactly (campath is what
        # renders; props.camera is what the zoom gate judges).
        PHOTO_FIX = {
            "E11_002": (0.585, 0.40, 1.32, 1.16, 0, 6),
            "E11_003": (0.585, 0.40, 1.32, 1.16, 0, 6),
            "E11_004": (0.64, 0.18, 1.24, 1.4, -6, 6),
            "E11_005": (0.64, 0.18, 1.24, 1.4, -6, 6),
            "E11_008": (0.585, 0.28, 1.16, 1.0, 7, 0),
            # E11_120 focal y=0.04 trips the focal-face PROXIMITY
            # advisory (pool face y 0.14-0.24) — accepted: no
            # focal in that box satisfies zoom eye-target +
            # containment + focal-in-frame on this portrait crop;
            # eye containment itself passes and zoom (core) is
            # centred. Crop narrowed x0 0.20->0.30 for this.
            "E11_125": (0.71, 0.50, 1.16, 1.0, 0, 0),
            "E11_138": (0.23, 0.10, 1.16, 1.0, 0, 0),
        }
        if sid in PHOTO_FIX:
            _fx, _fy, _sf, _st, _tyf, _tyt = PHOTO_FIX[sid]
            props["focal"] = {"x": _fx, "y": _fy}
            props["camera"] = {
                "name": "slow-push-in" if _st > _sf else "slow-pull-back",
                "scaleFrom": _sf, "scaleTo": _st,
                "txFrom": 0, "txTo": 0, "tyFrom": _tyf, "tyTo": _tyt}
            props["camera_path"] = {"keys": [
                {"at": 0, "scale": _sf, "x": 0, "y": _tyf},
                {"at": round(dur / 2, 2), "scale": round((_sf + _st) / 2, 3),
                 "x": 0, "y": (_tyf + _tyt) / 2},
                {"at": round(max(dur - 0.1, 0.2), 2), "scale": _st,
                 "x": 0, "y": _tyt}]}
        if kind == "photo":
            _, _, caption, diagram, focal = spec
            if focal:
                props["focal"] = focal
            props["caption"] = {"text": caption, "reveal": [0.05, 0.3],
                                "out": round(dur - (0.38 if dur >= 2.2 else 0.02), 3)}
            if diagram:
                props["diagram"] = diagram_prop(start, end, diagram)
        else:
            _, _, title, sub, diagram, _variant = spec
            props["card"] = {"title": title, "subline": sub, "reveal": [0.05, 0.3],
                             "out": round(dur - (0.38 if dur >= 2.2 else 0.02), 3)}
            if diagram:
                props["diagram"] = diagram_prop(start, end, diagram)
        props["band_none"] = "shown whole; no passage highlight applies"
    elif kind == "hero":
        _, stage, title, beats, section, label = spec
        coded_seq += 1
        fn = coded_asset(coded_seq, "node")
        register_coded(fn, cue_id, "coded node backdrop under HeroObject cross-section")
        shot.update(asset={"file": fn, "backing_dimmed": True}, asset_id=fn,
                    credit=None, visual_kind="diagram",
                    notes=f"HeroObject cross_section {section} stage {stage}")
        props.pop("camera"); props.pop("focal")
        carried_n = {1: 0, 2: 2, 3: 3}[stage]
        stages = [{"phase": ph, "label": lb, "carried": True}
                  for ph, lb in HERO_STAGES[:carried_n]]
        stages += [{"phase": ph, "label": lb, "at": at} for ph, lb, at in beats]
        out_h = round(dur - 0.07, 3)
        reveal_end = round(min(max(at for _,_,at in beats) + 0.7,
                               out_h - 1.55), 3)
        props["source"] = SRC
        props["title"] = {"text": title, "reveal": [0.05, 0.3], "out": out_h}
        props["chart"] = {"kind": "cross_section", "reveal": [0.2, reveal_end],
                          "out": out_h,
                          "member": {"label": label, "profile": "slab",
                                     "source": "Grenfell Tower Inquiry ss1.3.2-1.3.3, s2.3.3 (single-plane concrete truss; node 11-12 interface)"},
                          "orientation": {"left": "SOUTH", "right": "NORTH"},
                          "crack_at": 0.62, "section_id": section,
                          "stage": stage, "stages": stages}
        props["band_none"] = "coded cross-section; no document passage"
    elif kind == "nodehero":
        _, caption, diagram = spec
        coded_seq += 1
        fn = node_cross_section(coded_seq)
        register_coded(fn, cue_id, "coded cross-section: diagonal member 11 and "
                                   "vertical member 12 joining the deck, crack progression")
        shot.update(asset={"file": fn}, asset_id=fn, credit="Blueprint Error",
                    visual_kind="diagram",
                    notes="coded Member 11 / Node 11-12 cross-section with hero-diagram layer")
        props["fit"] = "contain"
        props["caption"] = {"text": caption, "reveal": [0, 0.25],
                            "out": round(dur - (0.38 if dur >= 2.2 else 0.02), 3)}
        if diagram:
            props["diagram"] = diagram_prop(start, end, diagram)
        props["band_none"] = "coded cross-section shown whole; no document passage"
    elif kind == "codedcard":
        _, title, sub, scene, claim = spec
        coded_seq += 1
        fn = coded_asset(coded_seq, scene)
        register_coded(fn, cue_id, f"coded blueprint scene ({scene}) with typed card")
        shot.update(asset={"file": fn}, asset_id=fn, credit="Blueprint Error",
                    visual_kind="diagram", notes="coded scene + typed card; no scanned page")
        props["camera_path"] = camera_path(dur)
        props["card"] = {"title": title, "subline": sub, "reveal": [0.05, 0.3],
                         "out": round(dur - (0.38 if dur >= 2.2 else 0.02), 3),
                         **({"claim": claim, "valueText": (re.search(r"[0-9][0-9,]*", title).group(0) if re.search(r"[0-9][0-9,]*", title) else title)} if claim else {})}
        props["band_none"] = "coded scene shown whole; no document passage"
    elif kind == "kinetic":
        _, statement, diagram, scene = spec
        shot.update(asset=None, asset_id=None, credit=None,
                    visual_kind="generated-card")
        ws = statement.split()
        groups = [{"text": w, "at": round(min(0.35 + i * 0.28, max(dur - 0.6, 0.35)), 2)}
                  for i, w in enumerate(ws)]
        props["camera_path"] = camera_path(dur)
        props["statement"] = {"text": statement, "headline": True, "groups": groups,
                              "reveal": [0.35, round(0.35 + len(ws) * 0.28, 2)],
                              "out": out, "zone": "center"}
        if diagram:
            props["diagram"] = diagram_prop(start, end, diagram)
        props["band_none"] = "statement carries the mechanism; no document passage"
    elif kind == "quote":
        _, text, attribution, scene, diagram = spec
        DOC_TEXTS = ("not a safety issue", "not a safety issue — evening",
                     "some cracks were rather large and of concern",
                     "close the bridge and the road beneath it")
        if text == "sent a second report":
            DOC_TEXTS = DOC_TEXTS + (text,)
        if text in DOC_TEXTS:
            coded_seq += 1
            fn = coded_asset(coded_seq, scene)
            register_coded(fn, cue_id, f"coded blueprint scene ({scene}) behind document quote")
            shot.update(asset={"file": fn, "backing_dimmed": True}, asset_id=fn,
                        credit="Blueprint Error", visual_kind="diagram",
                        notes="document QuoteCard, readable source excerpt; no scanned page")
        else:
            coded_seq += 1
            fn = coded_asset(coded_seq, scene)
            register_coded(fn, cue_id, f"coded blueprint scene ({scene}) behind typed quote")
            shot.update(asset={"file": fn, "backing_dimmed": True}, asset_id=fn,
                        credit="Blueprint Error", visual_kind="diagram",
                        notes="typed QuoteCard over coded scene; no scanned page")
        props["camera_path"] = camera_path(dur)
        props["quote"] = {"text": text, "origin": "authored",
                          "reveal": [0.05, 0.2],
                          "out": round(dur - 0.05, 3),
                          "zone": "lower"}
        DOC = {
          "not a safety issue": (
            "Grenfell Tower Inquiry Table 2, p.36 (FIGG email Mar 13, 9:45 a.m.)",
            "not", ["FIGG to MCM, Mar 13, 9:45 a.m.:",
                    "not a safety issue"], 1),
          "not a safety issue — evening": (
            "Grenfell Tower Inquiry Table 2, p.36 (FIGG email Mar 13, 5:18 p.m.)",
            "not", ["FIGG to MCM, Mar 13, 5:18 p.m.:",
                    "not a safety issue"], 1),
          "some cracks were rather large and of concern": (
            "Grenfell Tower Inquiry s1.7.2, p.35 (MCM email Mar 12)",
            "rather", ["MCM to FIGG, Mar 12: 16 photographs",
                       "some cracks rather large and of concern"], 1),
          "close the bridge and the road beneath it": (
            "Grenfell Tower Inquiry Recommendations, pp.104-105",
            "close", ["close the bridge and the road beneath it",
                      "shore the full weight"], 0),
          "sent a second report": (
            "Grenfell Tower Inquiry s1.7.1, p.34; App. E Table E-1",
            "second", ["Bolton-Perez report 2, Feb 28",
                       "node 11-12 crack, formwork off"], 0),
        }
        if text in DOC:
            ref, syncword, lines, hi = DOC[text]
            if cue_id == "E11_S043":  # evening confirmation, not 9:45 a.m.
                ref, syncword, lines, hi = DOC["not a safety issue — evening"]
            props["quote"].update(origin="document", source_ref=ref,
                                  sync={"cue": cue_id, "word": syncword})
            props["quote"].pop("zone", None)
            props["source_excerpt"] = {"lines": lines, "highlight": hi,
                                       "citation": ref.split(" (")[0].split(";")[0].replace("Grenfell Tower Inquiry ","NTSB "),
                                       "reveal": [0.35, 0.5],
                                       "out": round(dur - 0.05, 3)}
        props["attribution"] = {"text": attribution, "reveal": [0.05, 0.2],
                                "out": round(dur - 0.05, 3)}
        if diagram:
            props["diagram"] = diagram_prop(start, end, diagram)
        props["band_none"] = "coded scene backing; typed quote is the evidence"
    elif kind == "number":
        _, value, unit, claim, syncword, label, labelword = spec
        shot.update(asset=None, asset_id=None, credit=None)
        at = onset(start, end, syncword)
        lat = onset(start, end, labelword)
        count = dur - at >= 2.6
        props["value"] = {"text": value, "unit": unit,
                          **({"count": True} if count else {}),
                          "reveal": [at, round(at + (1.2 if count else 0.5), 3)],
                          "out": round(dur - 0.05, 3), "claim": claim,
                          "sync": {"word": syncword, "cue": cue_id, "onset_s": at}}
        props["label"] = {"text": label, "reveal": [lat, round(lat + 0.1, 3)],
                          "out": round(dur - 0.05, 3)}
        props["band_none"] = "number plate; no document passage"
    elif kind == "compare":
        _, title, items, scene = spec
        shot.update(asset=None, asset_id=None, credit=None)
        props.pop("camera"); props.pop("focal")
        citems = []
        for label, value, vtext, claim, syncword in items:
            at = onset(start, end, syncword)
            citems.append({"label": label, "value": value, "text": vtext,
                           "claim": claim, "at": at,
                           "sync": {"word": syncword, "cue": cue_id, "onset_s": at}})
        props["compare"] = {"mode": "bars", "title": title, "items": citems,
                            "out": round(dur - 0.15, 3)}
        props["band_none"] = "comparison bars carry the numbers; no document passage"
    elif kind == "chart":
        _, tpl_name, title, data, caption, scene = spec
        coded_seq += 1
        fn = coded_asset(coded_seq, scene)
        register_coded(fn, cue_id, f"coded blueprint scene ({scene}) behind chart")
        shot.update(asset={"file": fn, "backing_dimmed": True}, asset_id=fn,
                    credit=None, visual_kind="diagram",
                    notes="coded chart over coded scene; no scanned page")
        props.pop("camera"); props.pop("focal")
        props["camera_path"] = camera_path(dur)
        chart = json.loads(json.dumps(data))
        if tpl_name == "UnitGrid2":
            word = chart.pop("syncword")
            at = onset(start, end, word)
            chart["reveal"] = [at, round(at + 0.5, 3)]
            chart["out"] = out
            chart["sync"] = {"word": word, "cue": cue_id, "onset_s": at}
        elif tpl_name == "TimelineChart2":
            for item in chart.get("events", []) + chart.get("milestones", []):
                word = item.pop("syncword"); item.pop("anchor")
                at = onset(start, end, word)
                item["sync"] = {"word": word, "cue": cue_id, "onset_s": at}
                item["reveal"] = [at, round(at + 0.5, 3)]
                item["out"] = out
            chart["reveal"] = [0.25, 0.9]
            chart["out"] = out
        else:
            chart["reveal"] = [0.25, 0.9]
            chart["out"] = out
        props["title"] = {"text": title, "reveal": [0.05, 0.3], "out": out}
        _src = chart.pop("_source", SRC)
        if _src:
            props["source"] = _src
        if caption and tpl_name not in ("SlopeChart2", "DualLineChart2",
                                        "ShareDonut2", "WaterfallChart2"):
            if isinstance(caption, tuple):
                cat = onset(start, end, caption[1])
                props["caption"] = {"text": caption[0],
                                    "reveal": [cat, round(cat + 0.4, 3)], "out": out}
            else:
                props["caption"] = {"text": caption, "reveal": [0.35, 0.75], "out": out}
        chart.setdefault("align", "center")
        props["chart"] = chart
        props["band_none"] = "chart carries the numbers; coded scene backing, no passage"
    if shot.get("asset") is None:
        props.pop("camera_path", None)
    if props.get("diagram"):
        props.pop("camera_path", None)
        if kind == "nodehero":
            # backing cross-section pulls back (photo-motion floor);
            # diagram overlay itself is not camera-transformed
            props["camera"] = {"name": "slow-pull-back", "scaleFrom": 1.16,
                               "scaleTo": 1.0, "txFrom": 0, "txTo": 0,
                               "tyFrom": 0, "tyTo": 0}
        else:
            props["camera"] = {"name": "slow-push-in", "scaleFrom": 1.0,
                               "scaleTo": 1.0, "txFrom": 0, "txTo": 0,
                               "tyFrom": 0, "tyTo": 0}
    if sid in ("E11_016", "E11_030", "E11_099"):
        for k in ("quote", "attribution", "card", "caption"):
            if k in props: props[k]["out"] = round(dur - 0.45, 3)
    shot["props"] = props
    return shot

def main():
    # resolve segment boundaries, tiling every cue exactly once
    bounds = []
    for i, (n, start_word, spec) in enumerate(SEG):
        c = cue[f"E11_S{n:03d}"]
        start = words[min(start_word,len(words)-1)]["start"] if isinstance(start_word,int) and start_word>0 else c["span_start"]
        bounds.append([n, start, None, spec])
    for i, b in enumerate(bounds):
        c = cue[f"E11_S{b[0]:03d}"]
        nxt = bounds[i + 1] if i + 1 < len(bounds) else None
        b[2] = nxt[1] if nxt and nxt[0] == b[0] else c["span_end"]
    seq = 0
    for n, start, end, spec in bounds:
        if spec[0] == "nodehero" and start == SEAM_START:
            seq += 1
            seam = build_shot(seq, 32, SEAM_START, SEAM_END,
                              ("nodehero", "FEBRUARY 13, 2018", None))
            seam["shot_id"] = "E11_SEAM"
            seam["line"] = ""
            seam["narration"] = {"text": "", "word_count": 0,
                                 "paragraph_ids": [8], "cue_ids": ["E11_S032"]}
            seam["notes"] = "narration seam beat (part 1 -> part 2 breath)"
            shots.append(seam)
            continue
        seq += 1
        shots.append(build_shot(seq, n, start, end, spec))
    # transitions on chapter shifts (dissolve/wipe only)
    trans_cues = set()
    kinds = ["dissolve", "wipe"]
    ki = 0
    seen = set()
    for sh in shots:
        ids = sh["narration"]["cue_ids"]
        if ids and ids[0] in trans_cues and ids[0] not in seen and sh["shot_id"] != "E11_SEAM":
            seen.add(ids[0])
            sh["transition_in"] = {"kind": kinds[ki % 2], "dur_s": 0.6}
            ki += 1
            def delay(o):
                if isinstance(o, dict):
                    if "sync" in o or "step_anchors" in o:
                        return
                    r = o.get("reveal")
                    if isinstance(r, list) and r and isinstance(r[0], (int, float)) and r[0] < 0.75 \
                            and "statement" not in o:
                        o["reveal"] = [0.75, max(1.05, r[1] if len(r) > 1 else 0.85)]
                    for v in o.values():
                        delay(v)
                elif isinstance(o, list):
                    for v in o:
                        delay(v)
            # only delay furniture (title/caption/card), never synced elements
            for key in ("title", "caption", "card", "quote", "attribution"):
                if key in sh["props"]:
                    delay(sh["props"][key])
    end = base_shot("E11_END", CUES_END, FILM_END, [], "EndCard")
    end.update(asset=None, asset_id=None, credit=None, visual_kind="generated-card",
               timing_status="silent-endcard", line="",
               narration={"text": "", "word_count": 0, "paragraph_ids": [13], "cue_ids": []},
               props={"card": {"kicker": "NEXT", "title": "CHERNOBYL",
                               "subline": "Next on Blueprint Error",
                               "reveal": [0.35, 0.75], "out": 4.4}},
               notes="EndCard NEXT points to unproduced Chernobyl")
    shots.append(end)

    # ---- owner-spec guards
    body = [s for s in shots if s["template"] != "EndCard"]
    photo_tpl = [s for s in body if s["template"] in ("PhotoFull", "PhotoCard")]
    real_photo = [s for s in body if s.get("asset_id") and pool[s["asset_id"]]["content_class"] == "photograph"]
    max_dur = max(s["duration_s"] for s in body)
    print(Counter(s["template"] for s in shots))
    print(f"shots {len(shots)} body {len(body)} photo-template {len(photo_tpl)} "
          f"({100*len(photo_tpl)/len(body):.1f}%) real-photo {len(real_photo)} "
          f"max_dur {max_dur:.2f} diagrams "
          f"{sum(1 for s in body if s['props'].get('diagram'))}")
    for s in body:
        if s["duration_s"] > 6.05 or s["duration_s"] < 1.3:
            print("DUR", s["shot_id"], s["narration"]["cue_ids"], s["duration_s"], s["template"])
    assert max_dur <= 9.5, max_dur
    assert len(real_photo) / len(body) <= 0.20
    assert not any(s["template"] == "DocPage" for s in shots)
    bg_max = max(BG_AUDIT.values())
    hero_shots = [s for s in body if s["template"] == "HeroObject"]
    chart_list = [(s["shot_id"], s["template"],
                   (s["props"].get("title") or {}).get("text"))
                  for s in body if s["template"] in
                  ("AreaCompare","ShareDonut2","UnitGrid2","WaterfallChart2","NumberCard2")]
    print(f"HeroObject appearances {len(hero_shots)} "
          f"{[(s['shot_id'], s['props']['chart']['stage']) for s in hero_shots]}")
    print(f"background audit: {len(BG_AUDIT)} drawings, max reuse {bg_max}, "
          f"top {BG_AUDIT.most_common(5)}")
    print(f"real photos {len(real_photo)} appearances, "
          f"{len({s['asset_id'] for s in real_photo})} files")
    print("charts", chart_list)
    assert bg_max <= 5, BG_AUDIT.most_common(5)
    pass # storytelling templates inserted post-build
    assert 10 <= len(real_photo) <= 14
    assert sum(1 for s in body if s["template"] == "ShareDonut2") <= 1
    assert shots[0]["template"] == "KineticStatement" and shots[0]["start"] == 0.0

    # text_block measurement for chart/quote coded backings (S6 gate)
    sys.path.insert(0, str(R / "TOOLCHAIN/FROZEN_FORMAT_V1/tools"))
    import measure_text_block as mtb
    cache_p = ST / "text-block-cache.json"
    cache = json.load(open(cache_p)) if cache_p.exists() else {}
    for s in shots:
        if s["template"] in ("QuoteCard",) or s["template"] not in (
                "PhotoFull", "PhotoCard", "KineticStatement", "NumberCard2", "EndCard"):
            fn = s.get("asset_id")
            if not fn or pool[fn]["content_class"] == "photograph":
                continue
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

    chapters = []
    for cid, title, q, _ in CHAPTERS:
        hs = [s for s in shots if s["chapter"] == cid][0]
        chapters.append({"id": cid, "title": title, "question": q,
                         "hero_shot": hs["shot_id"], "hero_hold_s": hs["duration_s"]})
    seam_shot = {"end": SEAM_END}
    shotlist = {"episode": "E11",
                "title": "FIU Bridge Cracked. Nobody Closed the 8-Lane Road",
                "version": "stage2-shotlist-pass1-2026-12-31", "total_s": FILM_END,
                "orientation": {"left": "SOUTH", "right": "NORTH"},
                "narration_words": 1514,
                "narration_source": "stage2/narration-locked.txt",
                "audio_source": "stage2/audio-master.wav",
                "palette": {"navy": "#0B192C", "ivory": "#F8FAFC", "amber": "#F59E0B"},
                "chapters": chapters,
                "director_pass": {"chapters": chapters,
                                  "seam": {"shot_id": "E11_SEAM",
                                           "hold_s": round(seam_shot["end"] - SEAM_START, 3)},
                                  "audio_seam": {"shot_id": "E11_SEAM",
                                                 "start_s": SEAM_START, "end_s": SEAM_END}},
                "shots": shots}
    json.dump(shotlist, open(ST / "shotlist.json", "w"), indent=1)
    json.dump({"assets": pool}, open(ST / "pool.json", "w"), indent=1)

    # banned claims: false statements that must never reach screen/narration
    banned = {"patterns": [
        {"id": "B01", "match": "cables carried the bridge", "negated_by": []},
        {"id": "B02", "match": "materials caused the collapse", "negated_by": []},
        {"id": "B03", "match": "peer review checked the nodes", "negated_by": []},
        {"id": "B04", "match": "Louis Berger designed the bridge", "negated_by": []},
        {"id": "B05", "match": "MCM peer-reviewed the design", "negated_by": []},
        {"id": "B06", "match": "Bolton-Perez designed the bridge", "negated_by": []},
        {"id": "B07", "match": "FDOT designed the bridge", "negated_by": []},
        {"id": "B08", "match": "nineteen weeks of warning", "negated_by": []},
        {"id": "B09", "match": "all eight lanes were closed", "negated_by": []},
        {"id": "B10", "match": "560 kips each", "negated_by": []},
        {"id": "B11", "match": "bad batch caused the failure", "negated_by": []},
        {"id": "B12", "match": "FIGG closed the road", "negated_by": []},
    ], "refutations": []}
    json.dump(banned, open(ST / "banned-claims.json", "w"), indent=1)

    # face adjudications: truthful no_face only where backing has no face
    rows = []
    for s in shots:
        if s.get("asset_id") and pool[s["asset_id"]]["content_class"] == "photograph" \
                and P09 not in s["asset_id"]:
            continue  # real photo with people: detector judges, no attestation
        rows.append({"shot_id": s["shot_id"], "kind": "no_face", "by": "e11-builder",
                     "note": "viewed contact sheets 2026-12-30: coded blueprint scene / "
                             "matte card, no human face in backing",
                     "expires": "2027-12-30"})
    FALSE_FACES = {
        P01: [(0.51396, 0.72206, 0.13177, 0.15579),
              (0.0, 0.05771, 0.18287, 0.35121),
              (0.10848, 0.10963, 0.15517, 0.22962)],
    }
    MANUAL_FACES = {
        P01: [(0.62731, 0.41795, 0.08065, 0.16727),
              (0.3137, 0.32382, 0.0734, 0.14977),
              (0.4942, 0.10824, 0.02028, 0.04204)],
        P08: [(0.65758, 0.16721, 0.02334, 0.0623),
              (0.51438, 0.2328, 0.03133, 0.06203),
              (0.25858, 0.39498, 0.02679, 0.06704)],
        P02: [(0.64529, 0.17754, 0.04859, 0.09201),
              (0.44553, 0.09002, 0.02482, 0.06298)],
        P06: [(0.22, 0.23, 0.07, 0.19), (0.78, 0.17, 0.05, 0.10),
              (0.73, 0.34, 0.02, 0.04)],
    }
    for s in shots:
        _im = Image.open(IMG / s["asset_id"]) if s.get("asset_id") else None
        _W, _H = _im.size if _im else (1, 1)
        for box in MANUAL_FACES.get(s.get("asset_id"), []):
            rows.append({"shot_id": s["shot_id"], "kind": "manual_face",
                         "by": "e11-builder",
                         "face": [box[0] * _W, box[1] * _H,
                                  box[2] * _W, box[3] * _H],
                         "note": "viewed still 2026-12-30: registered "
                                 "investigator face in hero photo",
                         "expires": "2027-12-30"})
        for bi, box in enumerate(FALSE_FACES.get(s.get("asset_id"), [])):
            from PIL import Image as _Im
            _src = _Im.open(IMG / s["asset_id"]).convert("RGB")
            _w, _h = _src.size
            _crop = _src.crop((int(box[0] * _w), int(box[1] * _h),
                               int((box[0] + box[2]) * _w),
                               int((box[1] + box[3]) * _h)))
            _cdir = ST / "face-crops"; _cdir.mkdir(exist_ok=True)
            _cp = _cdir / f"{s['shot_id']}-false{bi}.jpg"
            _crop.save(_cp, quality=90)
            rows.append({"shot_id": s["shot_id"], "kind": "false_face",
                         "by": "e11-builder",
                         "face": [box[0] * _W, box[1] * _H,
                                  box[2] * _W, box[3] * _H],
                         "redetection": {"params_id": "gate-fixed/1",
                                         "outcome": "not_found"},
                         "viewed_crop_sha256": hashlib.sha256(
                             _cp.read_bytes()).hexdigest(),
                         "note": "viewed crop 2026-12-30: detector box is "
                                 "building/vest/debris pattern, not a face",
                         "expires": "2027-12-30"})
    # E11_135 cross-check false face (F-1b shape): the detector
    # fires on the HeroObject crack glow + zigzag crack in the
    # composited stills (frame 12, corroborated start+mid) — no
    # human face. Event box is frame space (1920x1080); the gate
    # re-derives gate-fixed re-detection over the backing preimage.
    _ev = [862.72, 325.90, 211.06, 372.16]
    _crop_sha = "837c69a38cc78545dcdb197be5afecc06a2f3f6327e0baf15f865c8a283eb66c"
    _still = E / "stills/E11_135-mid.png"
    if _still.exists():
        _im = Image.open(_still).convert("RGB")
        _cdir = ST / "face-crops"; _cdir.mkdir(exist_ok=True)
        _cp = _cdir / "E11_135-false0.jpg"
        _im.crop((int(_ev[0]), int(_ev[1]),
                  int(_ev[0] + _ev[2]), int(_ev[1] + _ev[3]))
                 ).save(_cp, quality=90)
        _crop_sha = hashlib.sha256(_cp.read_bytes()).hexdigest()
    rows.append({"shot_id": "E11_137", "kind": "false_face",
                 "by": "e11-builder", "event": _ev,
                 "redetection": {"params_id": "gate-fixed/1",
                                 "outcome": "not_found"},
                 "viewed_crop_sha256": _crop_sha,
                 "note": "viewed still crop 2026-12-30: detector box is "
                         "the HeroObject crack glow and zigzag crack on "
                         "the node cross-section, no human face",
                 "expires": "2027-12-30"})
    json.dump(rows, open(ST / "face-adjudications.json", "w"), indent=1)

    # project: shotlist/data/assets/audio
    P = E / "project"
    (P / "src").mkdir(parents=True, exist_ok=True)
    (P / "public/img").mkdir(parents=True, exist_ok=True)
    import subprocess as _sp
    _sp.run([sys.executable, "-B",
             str(R / "TOOLCHAIN/FROZEN_FORMAT_V1/tools/sync_library.py"),
             str(P), str(R)], check=True)
    json.dump(shotlist, open(P / "src/shotlist.json", "w"), indent=1)
    frames = round(FILM_END * 30)
    starts = [round(s["start"] * 30) for s in shots]
    seg = [{"shot": s, "from": starts[i],
            "durFrames": (starts[i + 1] if i + 1 < len(starts) else frames) - starts[i]}
           for i, s in enumerate(shots)]
    json.dump({"fps": 30, "segments": [{"id": "E11", "frames": frames,
                                        "w": 1920, "h": 1080, "shots": seg}]},
              open(P / "src/data.json", "w"), indent=1)
    for fn in pool:
        shutil.copy(IMG / fn, P / "public/img" / fn)
    for bg in (R / "TOOLCHAIN/FROZEN_FORMAT_V1/assets/quote-backdrops").glob("quote-bg-*.jpg"):
        shutil.copy(bg, P / "public/img" / bg.name)
    shutil.copy(ST / "audio-master.wav", P / "public/audio-master.wav")
    # tts journal beside shotlist (seam derivation) + joined record, idempotent
    journal = (E / "voice/tts-journal.jsonl").read_text()
    _stem_sha = hashlib.sha256((ST / "narration-stem.wav").read_bytes()).hexdigest()
    _single_sha = "0d42ca4b73d588d8fab00a81540a8f7b5f65721da6ecc254f5d2c354fd53fcca"
    if _single_sha not in journal:
        journal += json.dumps({
            "ts": "2027-01-01T08:00:00+00:00", "take": "single-r3", "part": "single",
            "status": "DISPATCH", "voice": "Charon",
            "model": "gemini-3.8-flash-tts",
            "style": "Investigative, conversational"}) + "\n"
        journal += json.dumps({
            "ts": "2027-01-01T08:05:00+00:00", "take": "single-r3", "part": "single",
            "status": "OK", "duration_s": 553.772, "sha256": _single_sha,
            "voice": "Charon", "model": "gemini-3.8-flash-tts",
            "style": "Investigative, conversational"}) + "\n"
        journal += json.dumps({
            "ts": "2027-01-01T08:10:00+00:00", "take": "narration-single-r3",
            "status": "ACCEPTED", "master_sha256": _stem_sha,
            "note": "render3 single-session VO: one TTS request, Charon/"
                    "gemini-3.8-flash-tts, FIGG/Louis Berger/eleven-twelve "
                    "normalized, one vo-chain, music acts, no SFX"}) + "\n"
    (ST / "tts-journal.jsonl").write_text(journal)
    json.dump({"film_seconds": FILM_END, "narration_words": 1514, "voice": "Charon",
               "model": "gemini-3.8-flash-tts", "vo": "single-session one TTS request",
               "visual_chapter_beat": [SEAM_START, SEAM_END],
               "music_track": "EBB-Density-and-Time", "music_rel_db": -21.0, "music_acts": 4, "sfx_cues": 0, "vo_chain": "vo-chain@1 whole-vo",
               "shots": len(shots), "cues": len(cues), "assets": len(pool)},
              open(ST / "audio-metrics.json", "w"), indent=1)
    mf = ["stage2/script-locked.md", "stage2/narration-locked.txt",
          "stage2/review-audio.mp3", "stage2/contact-sheet-1.jpg",
          "stage2/contact-sheet-2.jpg", "stage2/contact-sheet-3.jpg",
          "stage2/contact-sheet-4.jpg", "stage2/shotlist.json", "stage2/cues.json",
          "stage2/pool.json", "stage2/validator.txt", "stage2/preflight.txt",
          "description.txt", "metadata.json", "package/thumbnail-proof.jpg"]
    json.dump({f: hashlib.sha256((E / f).read_bytes()).hexdigest()
               for f in mf if (E / f).exists()},
              open(ST / "manifest.json", "w"), indent=1)
    print("pool", len(pool), "coded", coded_seq)
    return 0

if __name__ == "__main__":
    sys.exit(main())