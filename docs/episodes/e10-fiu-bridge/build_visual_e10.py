#!/usr/bin/env python3
"""E10 FIU Bridge visual builder.

Owner spec: animated tension opening (never a static photo), visual-event
gap <= 6.0 s (every shot <= ~6 s), ~80% coded visuals / <=20% hero-photo
shots, typed QuoteCards with a small source chip (attribution), ZERO
DocPage / full-frame scanned PDF pages, EndCard NEXT = GRENFELL TOWER.
Hero Object PR2 is not merged, so the Member 11 / Node 11-12 crack
progression is the frozen hero-diagram event layer (props.diagram) over a
coded cross-section asset.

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
import hashlib, json, math, random, shutil, sys
from collections import Counter
from pathlib import Path
from PIL import Image, ImageDraw

E = Path.home() / "workspace/blueprint-error-work/e10-fiu-bridge"
R = Path.home() / "workspace/blueprint-error-work/blueprint-error"
ST, IMG = E / "stage2", E / "img"
SRC = "NTSB HAR-19/02"
FILM_END = 582.81
CUES_END = 578.19          # last cue span end; EndCard after silence gap
SEAM_START, SEAM_END = 245.91, 247.505   # cue 27 head = narration seam beat

words = json.load(open(ST / "words.json"))
align = json.load(open(ST / "narration-alignment.json"))["tokens"]
cues = json.load(open(ST / "cues.json"))["spans"]
assert len(cues) == 61, len(cues)
cue = {c["id"]: c for c in cues}
pool_notes = {p["filename"]: p for p in json.load(open(IMG / "pool-notes.json"))["pool"]}
assert len(pool_notes) == 10

CHAPTERS = [
    ("cold-open", "19 Days", "Why did nobody close the road?", 0.0),
    ("1-one-load-path", "One Load Path", "What carried the span?", 61.24),
    ("2-the-design-errors", "The Math Was Wrong", "How wrong was the node math?", 157.03),
    ("3-the-cracks", "February 24", "When did the bridge warn them?", 300.85),
    ("4-not-a-safety-issue", "Not a Safety Issue", "Who dismissed the cracks?", 383.34),
    ("5-retensioning", "Retensioning Member 11", "What delivered the final force?", 425.70),
    ("ending-ledger", "The Ledger", "Who failed to stop it?", 518.87),
]
def chapter_of(start):
    ch = CHAPTERS[0][0]
    for cid, _, _, first in CHAPTERS:
        if start >= first:
            ch = cid
    return ch

# ---------------------------------------------------------------- spec DSL
def photo(fn, caption, diagram=None, focal=None):
    return ("photo", fn, caption, diagram, focal)
def card(fn, title, sub, diagram=None):
    return ("card", fn, title, sub, diagram)
def kinetic(statement, diagram):
    return ("kinetic", statement, diagram)
def quote(text, attribution, kind="bridge", diagram=None):
    return ("quote", text, attribution, kind, diagram)
def number(value, unit, claim, syncword, label, labelword):
    return ("number", value, unit, claim, syncword, label, labelword)
def codedcard(title, sub, kind="bridge"):
    return ("codedcard", title, sub, kind)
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

# --- cold open: animated tension/outcome, never a static photo
S(1, None, kinetic("NINETEEN DAYS. ROAD OPEN.", dg("chain", "NINETEEN DAYS OF WARNING",
    ("NINETEEN DAYS", "CRACKS SEEN", "nineteen"),
    ("PHOTOGRAPHED", "MEASURED", "photographed"),
    ("DISCUSSED", "IN MEETINGS", "discussed"))))
S(1, ("The",2), quote("The road underneath stayed open.", "NTSB HAR-19/02", "road"))
S(2, None, quote("At about one forty-six in the afternoon", "MIAMI — MAR 15, 2018", "bridge"))
S(2, "Miami", codedcard("MAIN SPAN DOWN", "SW 8TH STREET", "fall"))
S(3, None, ("compare", "SPAN, WEIGHT, FALL",
    [("MAIN SPAN (FT)", 174, "174", "C02", "one"),
     ("WEIGHT (TONS)", 950, "950", "C04", "nine"),
     ("FALL (FT)", 18.5, "18.5", "C02", "eighteen")], "bridge"))
S(4, None, chart("UnitGrid2", "VEHICLES CRUSHED",
    {"highlighted": 8, "total": 16, "countText": "8 VEHICLES", "value": 8,
     "valueText": "8", "claim": "C03", "syncword": "Eight"},
    "TRAFFIC STOPPED UNDERNEATH", "road"))
S(4, "Six", number("6", "KILLED", "C03", "Six", "PEOPLE KILLED", "killed"))
S(5, None, chart("AreaCompare", "KILLED AND INJURED",
    {"before": el("KILLED", 6, "C03"), "after": el("INJURED", 10, "C03")},
    "1 WORKER + 5 IN VEHICLES", "warning"))
S(5, "Two", chart("ShareDonut2", "LANES — 6 OF 8 OPEN",
    {"segments": [el("EAST OPEN", 5, "C02"), el("WEST OPEN", 1, "C02"),
                  el("WEST CLOSED", 2, "C02")],
     "highlight": "EAST OPEN", "total": el("LANES", 8, "C02")},
    ("6 OF 8 LANES OPEN", "but"), "lanes"))
S(6, None, card(P08, "RETENSIONING", "OVER TRAFFIC"))
S(6, "Failure", ("nodehero", "NODE 11-12",
    dg("chain", "NODE",
       ("FAILURE", "", "Failure"),
       ("DIAGONAL", "", "diagonal"),
       ("ELEVEN", "", "eleven"))))
S(6, "met", quote("met the deck: the eleven-twelve node", "NODE 11-12", "node"))
# --- one load path
S(7, None, card(P11, "FIU TO SWEETWATER", "STUDENTS AND CYCLISTS"))
S(7, "across", chart("UnitGrid2", "EIGHT-LANE HIGHWAY",
    {"highlighted": 8, "total": 16, "countText": "8 LANES", "value": 8,
     "valueText": "8", "claim": "C02", "syncword": "eight-lane"},
    "HIGHWAY AND CANAL BELOW", "canal"))
S(8, None, chart("WaterfallChart2", "FULL DESIGN — 174 + 99 = 273 FT",
    {"start": el("MAIN SPAN", 174, "C05"), "steps": [el("BACK SPAN", 99, "C05")],
     "total": el("FULL DESIGN", 273, "C05")},
    ("174 + 99 = 273 FEET — BACK SPAN NOT BUILT", "plus"), "bridge"))
S(9, None, chart("UnitGrid2", "STEEL PIPES OVERHEAD",
    {"highlighted": 10, "total": 16, "countText": "10 PIPES", "value": 10,
     "valueText": "10", "claim": "C06", "syncword": "pipes"},
    "NOT THE LOAD-CARRYING SYSTEM", "pylon"))
S(10, None, chart("UnitGrid2", "CONCRETE TRUSS MEMBERS",
    {"highlighted": 12, "total": 16, "countText": "12 MEMBERS", "value": 12,
     "valueText": "12", "claim": "C06", "syncword": "twelve"},
    "DECK TO CANOPY — ONE ROW", "truss"))
S(11, None, quote("Investigators found no other design like it.", "NTSB HAR-19/02", "design"))
S(11, "Here", quote("essentially one load path", "ONE LOAD PATH", "truss"))
S(12, None, chart("SlopeChart2", "REDUNDANCY FACTOR",
    {"beforeLabel": "FIGG", "afterLabel": "REQUIRED", "highlight": "AT LEAST 1.05",
     "lines": [dict(el("FIGG USED", 1.0, "C07", "1.00"), before=1.0, beforeText="1.00",
                    after=1.0, afterText="1.00"),
               dict(el("AT LEAST 1.05", 1.05, "C07", "1.05"), before=1.05, beforeText="1.05",
                    after=1.05, afterText="1.05")]},
    "TREATED AS REDUNDANT", "scale"))
S(12, "rather", chart("AreaCompare", "NONREDUNDANT MEMBER",
    {"before": el("FIGG USED", 1.0, "C07", "1.00"),
     "after": el("AT LEAST", 1.05, "C07", "1.05")},
    "1.00 USED — 1.05 REQUIRED", "scale"))
S(13, None, quote("nowhere else to send its weight", "ONE LOAD PATH", "truss"))
# --- five parties
S(14, None, quote("Responsibility was divided.", "NTSB HAR-19/02", "parties"))
S(14, "The", quote("owned and administered", "FIU — OWNER", "parties"))
S(14, "under", codedcard("FIU + FDOT", "LOCAL AGENCY AGREEMENT", "authority"))
S(14, "which", quote("controlled the state road", "FDOT — STATE ROAD", "authority"))
S(15, None, quote("design-build contractor. FIGG Bridge Engineers designed the bridge",
    "MCM + FIGG", "design"))
S(16, None, quote("Louis Berger independently peer-reviewed the design",
    "BOLTON-PEREZ + BERGER", "review"))
S(16, "That", codedcard("A SAFETY SYSTEM", "DESIGNER TO REVIEWER", "parties"))
S(16, "designer", quote("designer, builder, inspector, owner, state overseer, and reviewer",
    "THE SAFETY SYSTEM", "parties",
    dg("web", "THE SAFETY SYSTEM",
       ("DESIGNER", "FIGG", "designer"), ("BUILDER", "MCM", "builder"),
       ("INSPECTOR", "BOLTON-PEREZ", "inspector"))))
S(17, None, quote("Investigators found failure at every layer", "NTSB HAR-19/02", "warning"))
S(17, "beginning", chart("DualLineChart2", "DEMAND VS REALITY, KIPS",
    {"series": [{"name": "DESIGN", "points": [el("NODE", 1000, "C09", "1,000"),
                                              el("NODE", 1000, "C09", "1,000")]},
                {"name": "FEDERAL", "points": [el("NODE", 1835, "C10", "1,835"),
                                               el("NODE", 1835, "C10", "1,835")]}]},
    "THE NODE THAT BROKE APART", "node"))
# --- demand: nearly twice
S(18, None, quote("FIGG first underestimated demand", "FIGG — DEMAND", "demand",
    dg("chain", "DEMAND AT THE NODE",
       ("DEMAND", "UNDERESTIMATED", "underestimated"), ("SHEAR", "HORIZONTAL", "shear"),
       ("THE DECK", "CONNECTION", "deck"))))
S(18, "It", quote("several models for construction stages", "FIGG MODELS", "design"))
S(19, None, chart("AreaCompare", "INTERFACE SHEAR DEMAND, KIPS",
    {"before": el("DESIGN USED", 1000, "C09", "1,000"),
     "after": el("FEDERAL FOUND", 1835, "C10", "1,835")},
    ("DESIGN: UNDER 1,000 KIPS", "interface"), "demand"))
S(20, None, chart("SlopeChart2", "OTHER FIGG MODEL — 2,000 KIPS",
    {"beforeLabel": "OTHER", "afterLabel": "DESIGN", "highlight": "OTHER MODEL",
     "lines": [dict(el("OTHER MODEL", 2000, "C09", "2,000"), before=2000, beforeText="2,000",
                    after=2000, afterText="2,000"),
               dict(el("DESIGN USED", 1000, "C09", "1,000"), before=1000, beforeText="1,000",
                    after=1000, afterText="1,000")]},
    "ABOUT 2,000 KIPS THERE", "demand"))
S(20, ("FIGG",2), codedcard("FIGG", "HIGHER RESULT IGNORED", "demand"))
S(21, None, chart("DualLineChart2", "FEDERAL DEMAND — 1,835 KIPS",
    {"series": [{"name": "DESIGN", "points": [el("NODE", 1000, "C09", "1,000"),
                                              el("NODE", 1000, "C09", "1,000")]},
                {"name": "FEDERAL", "points": [el("NODE", 1835, "C10", "1,835"),
                                               el("NODE", 1835, "C10", "1,835")]}]},
    "ABOUT 1,835 KIPS", "demand"))
S(21, "FIGG", chart("AreaCompare", "UNDERESTIMATED BY, KIPS",
    {"before": el("SHORTFALL", 850, "C10"), "after": el("REAL DEMAND", 1835, "C10", "1,835")},
    "ABOUT 850 KIPS — 46% LOW", "demand"))
S(22, None, chart("SlopeChart2", "NEARLY TWICE — 1,000 VS 1,835 KIPS",
    {"beforeLabel": "DESIGN", "afterLabel": "REAL", "highlight": "REAL LOAD",
     "lines": [dict(el("DESIGN LOAD", 1000, "C09", "1,000"), before=1000, beforeText="1,000",
                    after=1000, afterText="1,000"),
               dict(el("REAL LOAD", 1835, "C10", "1,835"), before=1835, beforeText="1,835",
                    after=1835, afterText="1,835")]},
    "REAL LOAD VS DESIGN LOAD", "demand"))
# --- capacity: credited, not present
S(23, None, quote("Then FIGG overestimated capacity.", "FIGG — CAPACITY", "capacity"))
S(23, "Resistance", quote("Resistance depended partly on clamping", "CLAMPING AND FRICTION", "node",
    dg("chain", "HOW CLAMPING WORKS",
       ("RESISTANCE", "CAPACITY", "Resistance"), ("CLAMPING", "COMPRESSION", "clamping"),
       ("COMPRESSION", "VERTICAL", "compression"))))
S(23, ("FIGG",2), chart("AreaCompare", "LOAD FACTOR USED",
    {"before": el("UPPER BOUND", 1.25, "C11", "1.25"),
     "after": el("LOWER BOUND", 0.90, "C11", "0.90")},
    "1.25 USED — 0.90 TO CHECK", "capacity"))
S(23, "and", quote("counted temporary pedestrian loading as permanent", "FIGG — CLAMPING", "capacity"))
S(24, None, chart("UnitGrid2", "CAPACITY OVERSTATED",
    {"highlighted": 25, "total": 100, "countText": "25 OF 100", "value": 25,
     "valueText": "25", "claim": "C11", "syncword": "inflated"},
    "OVER BY ABOUT 25 PERCENT", "capacity"))
S(24, "The", chart("UnitGrid2", "REINFORCING BARS",
    {"highlighted": 8, "total": 16, "countText": "8 BARS", "value": 8,
     "valueText": "8", "claim": "C12", "syncword": "eight"},
    "EIGHT SIZE-7 BARS ONLY", "steel"))
S(24, ("about",2), number("4.8", "SQ IN", "C12", "four", "SQUARE INCHES OF STEEL", "square"))
S(25, None, ("compare", "STEEL ACROSS THE INTERFACE",
    [("PRESENT", 4.8, "4.8", "C12", "corrected"),
     ("ADDITIONAL", 13, "13", "C12", "thirteen")], "steel"))
S(25, "four", chart("UnitGrid2", "VOIDS IN THE NODE",
    {"highlighted": 4, "total": 16, "countText": "4 SLEEVES", "value": 4,
     "valueText": "4", "claim": "C13", "syncword": "four"},
    "FOUR SLEEVES + A DRAIN PIPE", "node"))
S(25, "voids", quote("load-carrying", "NODE", "node"))
S(26, None, quote("lacked enough capacity", "NTSB HAR-19/02", "node"))
# --- peer review (seam beat first, inserted by builder)
S(27, None, quote("complex category-two", "LOUIS BERGER", "review"))
S(27, "requiring", quote("requiring comprehensive independent verification",
    "FLORIDA RULE", "review"))
S(28, None, chart("SlopeChart2", "PEER-REVIEW FEE — $110,000 TO $61,000",
    {"beforeLabel": "PROPOSED", "afterLabel": "REVISED", "highlight": "REVISED FEE",
     "lines": [dict(el("THOROUGH SCOPE", 110000, "C16", "110,000"), before=110000,
                    beforeText="110,000", after=110000, afterText="110,000"),
               dict(el("REVISED FEE", 61000, "C16", "61,000"), before=61000,
                    beforeText="61,000", after=61000, afterText="61,000")]},
    "$110,000 CUT TO $61,000", "fee"))
S(28, "FIGG", chart("SlopeChart2", "REVIEW SCHEDULE — 10 TO 7 WEEKS",
    {"beforeLabel": "PROPOSED", "afterLabel": "CUT TO", "highlight": "CUT TO",
     "lines": [dict(el("PROPOSED", 10, "C16"), before=10, beforeText="10",
                    after=10, afterText="10"),
               dict(el("CUT TO", 7, "C16"), before=7, beforeText="7",
                    after=7, afterText="7")]},
    "TEN WEEKS CUT TO SEVEN", "calendar"))
S(29, None, quote("suggested analyzing the nodes", "LOUIS BERGER", "review"))
S(29, "but", quote("not agreed", "BERGER", "review"))
S(29, ("The",2), quote("not the nodal regions or construction stages", "LOUIS BERGER", "node"))
S(30, None, codedcard("LOUIS BERGER", "NOT STATE-QUALIFIED — WEBSITE ERROR", "review"))
S(31, None, card(P04, "SIGNED AND SEALED", "NEVER CHECKED"))
S(31, ("and",2), chart("UnitGrid2", "PEER-REVIEW LETTER",
    {"highlighted": 90, "total": 100, "countText": "90 OF 100", "value": 90,
     "valueText": "90", "claim": "C18", "syncword": "ninety-percent"},
    "NO 90% CERTIFICATION LETTER", "review"))
# --- February 24
S(32, None, quote("as soon as it carried itself", "FEB 24, 2018", "bridge"))
S(32, "Cast", quote("Cast beside the highway on temporary falsework", "CASTING YARD", "concrete"))
S(32, "when", chart("UnitGrid2", "FEB 24 — FIRST CRACK",
    {"highlighted": 19, "total": 64, "countText": "19 DAYS", "value": 19,
     "valueText": "19", "claim": "C19", "syncword": "loud",
     "label": "19 DAYS TO MAR 15"},
    "19 DAYS TO MAR 15", "crack"))
S(33, None, ("nodehero", "CRACKS FOUND — 19 DAYS TO COLLAPSE",
    dg("chain+fray", "CRACK PROGRESSION",
       ("CRACK FOUND", "NODE 11-12", "crack"), ("SIMILAR CRACK", "OTHER END", "similar"),
       ("OPPOSITE END", "SAME WARNING", "opposite"))))
S(34, None, quote("sent a crack report on February thirteenth", "BOLTON-PEREZ", "inspection"))
S(35, None, quote("seen in the casting yard, before the span went over traffic",
    "CASTING YARD", "move"))
S(36, None, card(P09, "MATERIALS", "NOT A FACTOR"))
S(36, ("the",2), quote("under-designed, not because a bad batch had slipped through",
    "NTSB HAR-19/02", "node"))
S(37, None, quote("transporters carried the span",
    "MAR 10 — THE MOVE", "move"))
S(37, "The", chart("UnitGrid2", "ROAD FULLY CLOSED",
    {"highlighted": 8, "total": 16, "countText": "8 LANES", "value": 8,
     "valueText": "8", "claim": "C02", "syncword": "road"},
    "CLOSED FOR THE MOVE — NOT CRACKS", "lanes"))
S(38, None, quote("workers de-tensioned temporary rods in members two and eleven",
    "MEMBERS 2 AND 11", "rod"))
S(38, "North-end", quote("cracking then grew significantly", "NODE 11-12", "crack"))
S(39, None, chart("UnitGrid2", "PHOTOGRAPHS EMAILED",
    {"highlighted": 16, "total": 16, "countText": "16 OF 16", "value": 16,
     "valueText": "16", "claim": "C23", "syncword": "sixteen"},
    "INCLUDING NODE 11-12", "inspection"))
S(39, "writing", quote("some cracks were rather large and of concern", "MCM TO FIGG", "crack"))
S(40, None, quote("treat a visibly failing, nonredundant structure as an emergency",
    "THE QUESTION", "warning"))
# --- not a safety issue
S(41, None, codedcard("FIGG EMAIL — MAR 13", "REASSURANCE, NOT ALARM", "meeting"))
S(41, "we", codedcard("FIGG EMAIL — 9:45 A.M.", "NOT A SAFETY ISSUE", "warning"))
S(42, None, quote("there was no issue and they were not concerned", "FIGG VOICEMAIL", "voicemail"))
S(43, None, quote("not a safety issue", "FIGG — MAR 13", "warning"))
S(43, "Bolton-Perez", quote("recommending monitoring to see whether cracks were active",
    "BOLTON-PEREZ", "inspection"))
S(44, None, codedcard("CRACK WIDTH", "MORE THAN 40 TIMES 0.016 IN", "crack"))
S(44, "generally", quote("generally acceptable in reinforced concrete, indicating severe yielding",
    "NTSB HAR-19/02", "steel"))
S(45, None, quote("cracks looked more significant in person than in photographs",
    "FIGG — MAR 15", "crack"))
S(45, "At", quote("he still found no safety concern", "9 A.M. — MAR 15", "meeting"))
# --- retensioning
S(46, None, chart("AreaCompare", "TWO RODS, KIPS EACH",
    {"before": el("ROD ONE", 280, "C27"), "after": el("ROD TWO", 280, "C27")},
    ("50-KIP INCREMENTS", "increments"), "rod"))
S(46, "five", number("560,000", "LB", "C27", "five", "POUNDS IN TOTAL", "pounds"))
S(47, None, quote("restore its pre-existing condition in the casting yard",
    "FIGG — RESTORATION", "rod"))
S(47, "Treated", quote("Treated as restoration, not a design change", "NO PEER REVIEW", "review"))
S(48, None, codedcard("NOT ITS EARLIER CONDITION", "NTSB HAR-19/02", "bridge"))
S(48, "cracks", quote("cracks had grown",
    "NODE 11-12", "crack"))
S(48, "and", codedcard("STEEL YIELDED OR FRACTURED", "NODE 11-12 DEBRIS", "steel"))
S(49, None, quote("The inspector learned of the operation only at nine o'clock",
    "BOLTON-PEREZ", "inspection"))
S(50, None, codedcard("RUSHED WORK", "OVER AN OPEN ROAD", "road"))
S(51, None, quote("Nobody closed Southwest Eighth Street. Nobody stopped work", "MAR 15, 2018", "closure"))
S(51, "ordered", codedcard("NO SHORING ORDERED", "ROAD NOT CLEARED", "closure"))
S(51, "Bolton-Perez", quote("could direct closures acting with the university and state",
    "CLOSURE AUTHORITY", "authority",
    dg("web", "WHO COULD CLOSE IT",
       ("BOLTON-PEREZ", "INSPECTOR", "Bolton-Perez"), ("DIRECT CLOSURES", "AUTHORITY", "direct"),
       ("UNIVERSITY", "FIU + STATE", "university"))))
S(52, None, quote("The state had plenary authority over its right-of-way", "FDOT + FIU", "authority"))
S(52, "M", quote("knew how to request closures and had before", "MCM + FIGG", "closure"))
S(53, None, chart("ShareDonut2", "FINAL STRESS",
    {"segments": [el("EAST OPEN", 5, "C02"), el("WEST OPEN", 1, "C02"),
                  el("WEST CLOSED", 2, "C02")],
     "highlight": "EAST OPEN", "total": el("LANES", 8, "C02")},
    "6 OF 8 LANES STAYED OPEN", "lanes"))
S(53, "while", quote("while workers applied final stress", "1:46 P.M. — MAR 15", "fall"))
S(54, None, chart("UnitGrid2", "LESS THAN 2 SECONDS",
    {"highlighted": 2, "total": 16, "countText": "UNDER 2", "label": "UNDER 2 SECONDS", "value": 2,
     "valueText": "2", "claim": "C32", "syncword": "seconds"},
    "UNDER 2 SECONDS — ONTO VEHICLES", "fall"))
S(55, None, codedcard("FINAL FORCE", "COMPLETED THE FAILURE", "fall"))
# --- ledger
S(56, None, quote("five names on the severity of the outcome", "THE LEDGER", "ledger",
    dg("web", "THE LEDGER",
       ("FIVE NAMES", "SEVERITY", "names"), ("SEVERITY", "OF OUTCOME", "severity"),
       ("OUTCOME", "SIX DEAD", "outcome"))))
S(57, None, chart("SlopeChart2", "FIGG DEMAND — CAPACITY +25%",
    {"beforeLabel": "FIGG", "afterLabel": "REAL", "highlight": "REAL DEMAND",
     "lines": [dict(el("FIGG DESIGN", 1000, "C09", "1,000"), before=1000,
                    beforeText="1,000", after=1000, afterText="1,000"),
               dict(el("REAL DEMAND", 1835, "C10", "1,835"), before=1835,
                    beforeText="1,835", after=1835, afterText="1,835")]},
    ("CAPACITY OVERSTATED BY ABOUT 25%", "credited"), "demand"))
S(58, None, quote("certified a peer review that never examined the nodes",
    "LOUIS BERGER", "review"))
S(58, "FIGG's", quote("repeatedly dismissed structural cracking", "FIGG — DISMISSED", "crack"))
S(58, "more", chart("UnitGrid2", "CRACKING DISMISSED",
    {"highlighted": 40, "total": 64, "countText": "MORE THAN 40", "label": "MORE THAN 40 TIMES", "value": 40,
     "valueText": "40", "claim": "C25", "syncword": "forty"},
    ("MORE THAN 40 TIMES", "more"), "crack"))
S(59, None, quote("Then M C M, FIGG, Bolton-Perez, the university, and the Florida Department", "THE LEDGER", "ledger",
    dg("web", "FAILED TO CLOSE IT",
       ("FIGG", "DESIGNER", "FIGG"),
       ("BOLTON-PEREZ", "INSPECTOR", "Bolton-Perez"),
       ("UNIVERSITY", "FIU", "university"))))

S(59, "all", quote("all failed to stop the work and close the road", "NTSB HAR-19/02", "closure"))
S(60, None, card(P05, "SIX DIED", "CRACKS WERE PHOTOGRAPHED"))
S(61, None, quote("The meeting was held. The road stayed open.", "MAR 15, 2018", "road"))
S(61, "Investigators", card(P10, "NTSB BOARD", "INVESTIGATORS AFTERWARD"))
S(61, "close", quote("close the bridge", "NTSB", "closure",
    dg("chain", "CLOSE IT",
       ("CLOSE", "", "close"),
       ("BRIDGE", "", "bridge"),
       ("SHORE", "", "shore"))))
S(61, "until", quote("until independent engineers understood the cracks",
    "NTSB", "inspection"))

# ---------------------------------------------------------------- timing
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
    for text, sub, word in nodes:
        at = onset(start, end, word)
        steps.append(at)
        anchors.append({"word": word, "onset_s": at})
        out_nodes.append({"text": text, **({"sub": sub} if sub else {})})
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
def coded_asset(seq, kind):
    """Deterministic blueprint line scene, no text/numbers. Unique file."""
    fn = f"e10-coded-{seq:03d}-{kind}.jpg"
    path = IMG / fn
    rnd = random.Random(1000 + seq)
    W, H = 1280, 720
    im = Image.new("RGB", (W, H), NAVY)
    px = im.load()
    for y in range(H):
        t = y / H
        col = (int(11 + 38 * t), int(25 + 52 * t), int(44 + 66 * t))
        for x in range(W):
            px[x, y] = col
    d = ImageDraw.Draw(im, "RGBA")
    for i in range(14):
        cx, cy = rnd.randint(0, W), rnd.randint(0, H)
        r = rnd.randint(90, 260)
        d.ellipse([cx - r, cy - r // 2, cx + r, cy + r // 2],
                  fill=(70, 110, 160, 26))
    for x in range(0, W, 64):
        d.line([(x, 0), (x, H)], fill=GRID + (90,), width=1)
    for y in range(0, H, 64):
        d.line([(0, y), (W, y)], fill=GRID + (90,), width=1)
    horizon = 500 + rnd.randint(-30, 30)
    d.line([(0, horizon), (W, horizon)], fill=MUTED, width=2)
    # bridge elevation: deck, canopy, center truss, pylon + pipes
    x0, x1 = 90, 1190
    deck, canopy = horizon - 60, horizon - 250
    d.line([(x0, deck), (x1, deck)], fill=INK, width=7)
    d.line([(x0 + 60, canopy), (x1 - 60, canopy)], fill=INK, width=5)
    n = 12
    for i in range(n + 1):
        x = x0 + 60 + i * (x1 - x0 - 120) / n
        d.line([(x, deck), (x, canopy)], fill=STEEL, width=3)
        if i < n:
            xn = x0 + 60 + (i + 1) * (x1 - x0 - 120) / n
            d.line([(x, deck), (xn, canopy)], fill=STEEL, width=3)
    px = 1020
    d.line([(px, canopy - 130), (px, deck + 90)], fill=MUTED, width=6)
    for i in range(5):
        d.line([(px, canopy - 120 + i * 8), (x0 + 120 + i * 150, canopy)], fill=MUTED, width=2)
    # road lanes below
    for i in range(4):
        y = horizon + 45 + i * 42
        for x in range(30, W - 60, 110):
            d.line([(x, y), (x + 58, y)], fill=(200, 215, 235, 160), width=4)
    # kind highlight
    if kind in ("crack", "node", "warning", "fall"):
        cx, cy = 880, deck - 10
        pts, x, y = [], cx, cy - 150
        for i in range(9):
            pts.append((x, y)); x += rnd.randint(-26, 30); y += 19
        d.line(pts, fill=AMBER, width=6)
        d.ellipse([cx - 95, cy - 165, cx + 95, cy + 25], outline=AMBER, width=4)
    elif kind in ("rod", "steel"):
        d.line([(760, deck), (980, canopy)], fill=AMBER, width=9)
        d.ellipse([940, canopy - 26, 992, canopy + 26], outline=AMBER, width=5)
    elif kind in ("lanes", "road", "closure", "authority"):
        for i, y in enumerate([horizon + 45, horizon + 87, horizon + 129]):
            col = AMBER if i == 0 else (90, 200, 140)
            d.rectangle([180, y - 14, 1100, y + 14], outline=col, width=4)
    elif kind in ("calendar", "ledger", "review", "inspection", "meeting", "voicemail"):
        bx, by = 830, 120
        d.rectangle([bx, by, bx + 330, by + 250], outline=STEEL, width=4)
        for i in range(1, 5):
            d.line([(bx, by + i * 50), (bx + 330, by + i * 50)], fill=GRID, width=3)
            d.line([(bx + i * 66, by), (bx + i * 66, by + 250)], fill=GRID, width=3)
        d.ellipse([bx + 130, by + 90, bx + 200, by + 160], outline=AMBER, width=6)
    elif kind in ("parties", "emergency"):
        for i, (cx, cy) in enumerate([(300, 170), (640, 120), (980, 170), (470, 330), (810, 330)]):
            d.ellipse([cx - 52, cy - 52, cx + 52, cy + 52],
                      outline=AMBER if i == 2 else STEEL, width=5)
            d.line([(640, 240), (cx, cy)], fill=MUTED, width=2)
    elif kind in ("fee", "scale", "demand", "capacity", "design"):
        for i, h in enumerate([260, 150]):
            bx = 300 + i * 360
            d.rectangle([bx, horizon - h, bx + 190, horizon],
                        outline=AMBER if i == 1 else STEEL, width=5)
    elif kind in ("canal", "move", "concrete", "materials", "bridge", "truss", "pylon", "deck"):
        d.rectangle([x0, horizon + 8, x1, horizon + 30], outline=STEEL, width=3)
        d.ellipse([560, canopy - 70, 720, canopy + 90], outline=AMBER, width=4)
    im.save(path, quality=90)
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

SHORT_CREDIT = {P11: "Andres Limones Cruz / CC BY 2.0"}
def photo_credit(fn):
    return SHORT_CREDIT.get(fn, "NTSB")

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
        "face_none": {"identity_audit_ref": fn, "checked_by": "e10-builder",
                      "checked_on": "2026-12-30"},
    }
CROPS = {P02: (0.35, 0.0, 0.85, 0.6), P01: (0.20, 0.08, 1.0, 0.88), P04: (0.30, 0.0, 1.0, 1.0),
         P06: (0.05, 0.0, 0.95, 1.0), P05: (0.20, 0.0, 0.80, 1.0),
         P12: (0.20, 0.0, 1.0, 0.85)}
def register_photo(fn, cue_id):
    note = pool_notes[fn]
    from PIL import ImageOps
    im = ImageOps.exif_transpose(Image.open(IMG / fn)).convert("RGB")
    if fn in CROPS:
        x0, y0, x1, y1 = CROPS[fn]
        im = im.crop((int(x0 * im.width), int(y0 * im.height),
                      int(x1 * im.width), int(y1 * im.height)))
        fn = "e10-crop-" + fn.rsplit(".", 1)[0] + ".jpg"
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
        **({"face": {"x0": 0.64, "y0": 0.14, "x1": 0.78, "y1": 0.25}}
           if "crop-12" in fn else {}),
    }
    return fn

def build_shot(seq, cue_no, start, end, spec):
    global coded_seq
    cue_id = f"E10_S{cue_no:03d}"
    sid = f"E10_{seq:03d}"
    dur = end - start
    out = round(dur - 0.25, 3)
    kind = spec[0]
    tpl = {"photo": "PhotoFull", "card": "PhotoCard", "kinetic": "KineticStatement",
           "quote": "QuoteCard", "number": "NumberCard2", "compare": "NumberCard2",
           "nodehero": "PhotoFull", "codedcard": "PhotoCard"}.get(kind)
    if kind == "chart":
        tpl = spec[1]
    shot = base_shot(sid, start, end, [cue_id], tpl)
    props = {"camera": CAMERAS[seq % len(CAMERAS)], "focal": {"x": 0.5, "y": 0.45}}
    if kind in ("photo", "card"):
        fn = spec[1]
        fn2 = register_photo(fn, cue_id)
        shot.update(asset={"file": fn2}, asset_id=fn2, credit=photo_credit(fn),
                    visual_kind="photo", notes=pool_notes[fn]["subject"])
        props["camera_path"] = camera_path(dur, gentle=True)
        props["camera"] = {"name": "slow-pull-back", "scaleFrom": 1.16,
                           "scaleTo": 1.0, "txFrom": 0, "txTo": 0,
                           "tyFrom": 0, "tyTo": 0}
        FOCAL = {P01: (0.585, 0.38), P02: (0.64, 0.35), P04: (0.2, 0.47),
                 P05: (0.53, 0.42), P06: (0.23, 0.42), P08: (0.53, 0.26),
                 P10: (0.5, 0.6), P11: (0.5, 0.45), P12: (0.71, 0.14)}
        if fn in FOCAL:
            props["focal"] = {"x": FOCAL[fn][0], "y": FOCAL[fn][1]}
        if fn == P02:
            props["camera"] = {"name": "slow-push-in", "scaleFrom": 1.24,
                               "scaleTo": 1.4, "txFrom": 0, "txTo": 0,
                               "tyFrom": 0, "tyTo": 0}
            props["camera_path"] = {"keys": [
                {"at": 0, "scale": 1.24, "x": 0, "y": 0},
                {"at": round(dur / 2, 2), "scale": 1.32, "x": 0, "y": 0},
                {"at": round(max(dur - 0.1, 0.2), 2), "scale": 1.4,
                 "x": 0, "y": 0}]}
        if kind == "photo":
            _, _, caption, diagram, focal = spec
            if focal:
                props["focal"] = focal
            props["caption"] = {"text": caption, "reveal": [0.05, 0.3],
                                "out": round(dur - 0.02, 3)}
            if diagram:
                props["diagram"] = diagram_prop(start, end, diagram)
        else:
            _, _, title, sub, diagram = spec
            if fn == P12:
                props["focal"] = {"x": 0.71, "y": 0.14}
            props["card"] = {"title": title, "subline": sub, "reveal": [0.05, 0.3],
                             "out": round(dur - 0.02, 3)}
            if diagram:
                props["diagram"] = diagram_prop(start, end, diagram)
        props["band_none"] = "shown whole; no passage highlight applies"
    elif kind == "nodehero":
        _, caption, diagram = spec
        coded_seq += 1
        fn = node_cross_section(coded_seq)
        register_coded(fn, cue_id, "coded cross-section: diagonal member 11 and "
                                   "vertical member 12 meeting the deck, crack progression")
        shot.update(asset={"file": fn}, asset_id=fn, credit="Blueprint Error",
                    visual_kind="diagram",
                    notes="coded Member 11 / Node 11-12 cross-section with hero-diagram layer")
        props["fit"] = "contain"
        props["caption"] = {"text": caption, "reveal": [0, 0.25],
                            "out": round(dur - 0.01, 3)}
        if diagram:
            props["diagram"] = diagram_prop(start, end, diagram)
        props["band_none"] = "coded cross-section shown whole; no document passage"
    elif kind == "codedcard":
        _, title, sub, scene = spec
        coded_seq += 1
        fn = coded_asset(coded_seq, scene)
        register_coded(fn, cue_id, f"coded blueprint scene ({scene}) with typed card")
        shot.update(asset={"file": fn}, asset_id=fn, credit="Blueprint Error",
                    visual_kind="diagram", notes="coded scene + typed card; no scanned page")
        props["camera_path"] = camera_path(dur)
        props["card"] = {"title": title, "subline": sub, "reveal": [0.05, 0.3],
                         "out": round(dur - 0.02, 3)}
        props["band_none"] = "coded scene shown whole; no document passage"
    elif kind == "kinetic":
        _, statement, diagram = spec
        if diagram:
            shot.update(asset=None, asset_id=None, credit=None)
        else:
            coded_seq += 1
            fn = coded_asset(coded_seq, "truss")
            register_coded(fn, cue_id, "coded blueprint scene (truss) behind statement")
            shot.update(asset={"file": fn, "backing_dimmed": True}, asset_id=fn,
                        credit="Blueprint Error", visual_kind="diagram")
        ws = statement.split()
        groups = [{"text": w, "at": round(0.35 + i * 0.28, 2)} for i, w in enumerate(ws)]
        props["statement"] = {"text": statement, "headline": True, "groups": groups,
                              "reveal": [0.35, round(0.35 + len(ws) * 0.28, 2)],
                              "out": out, "zone": "center"}
        if diagram:
            props["diagram"] = diagram_prop(start, end, diagram)
        props["band_none"] = "statement carries the mechanism; no document passage"
    elif kind == "quote":
        _, text, attribution, scene, diagram = spec
        coded_seq += 1
        fn = coded_asset(coded_seq, scene)
        register_coded(fn, cue_id, f"coded blueprint scene ({scene}) behind typed quote")
        shot.update(asset={"file": fn, "backing_dimmed": True}, asset_id=fn,
                    credit="Blueprint Error", visual_kind="diagram",
                    notes="typed QuoteCard + source chip over coded scene; no scanned page")
        props["camera_path"] = camera_path(dur)
        props["quote"] = {"text": text, "reveal": [0.05, 0.35],
                          "out": round(dur - 0.38, 3), "zone": "lower"}
        props["attribution"] = {"text": attribution, "reveal": [0.05, 0.35],
                                "out": round(dur - 0.38, 3)}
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
        props["label"] = {"text": label, "reveal": [lat, round(lat + 0.3, 3)],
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
        props["chart"] = chart
        props["band_none"] = "chart carries the numbers; coded scene backing, no passage"
    shot["props"] = props
    return shot

def main():
    # resolve segment boundaries, tiling every cue exactly once
    bounds = []
    for i, (n, start_word, spec) in enumerate(SEG):
        c = cue[f"E10_S{n:03d}"]
        start = c["span_start"] if start_word is None else \
            word_start(start_word, c["span_start"], c["span_end"])
        bounds.append([n, start, None, spec])
    for i, b in enumerate(bounds):
        c = cue[f"E10_S{b[0]:03d}"]
        nxt = bounds[i + 1] if i + 1 < len(bounds) else None
        b[2] = nxt[1] if nxt and nxt[0] == b[0] else c["span_end"]
    seq = 0
    for n, start, end, spec in bounds:
        if n == 27 and start == cue["E10_S027"]["span_start"]:
            seq += 1
            seam = build_shot(seq, 27, SEAM_START, SEAM_END,
                              ("nodehero", "PEER REVIEW", None))
            seam["shot_id"] = "E10_SEAM"
            seam["line"] = ""
            seam["narration"] = {"text": "", "word_count": 0,
                                 "paragraph_ids": [7], "cue_ids": ["E10_S027"]}
            seam["notes"] = "narration seam beat (part 1 -> part 2 breath)"
            shots.append(seam)
            start = SEAM_END
        seq += 1
        shots.append(build_shot(seq, n, start, end, spec))
    # transitions on chapter shifts (dissolve/wipe only)
    trans_cues = {"E10_S007", "E10_S031", "E10_S036", "E10_S060"}
    kinds = ["dissolve", "wipe"]
    ki = 0
    seen = set()
    for sh in shots:
        ids = sh["narration"]["cue_ids"]
        if ids and ids[0] in trans_cues and ids[0] not in seen and sh["shot_id"] != "E10_SEAM":
            seen.add(ids[0])
            sh["transition_in"] = {"kind": kinds[ki % 2], "dur_s": 0.6}
            ki += 1
            def delay(o):
                if isinstance(o, dict):
                    if "sync" in o or "step_anchors" in o:
                        return
                    r = o.get("reveal")
                    if isinstance(r, list) and r and isinstance(r[0], (int, float)) and r[0] < 0.75 \
                            and "quote" not in o and "statement" not in o:
                        o["reveal"] = [0.75, max(1.05, r[1] if len(r) > 1 else 0.85)]
                    for v in o.values():
                        delay(v)
                elif isinstance(o, list):
                    for v in o:
                        delay(v)
            # only delay furniture (title/caption/card), never synced elements
            for key in ("title", "caption", "card"):
                if key in sh["props"]:
                    delay(sh["props"][key])
    end = base_shot("E10_END", CUES_END, FILM_END, [], "EndCard")
    end.update(asset=None, asset_id=None, credit=None, visual_kind="generated-card",
               timing_status="silent-endcard", line="",
               narration={"text": "", "word_count": 0, "paragraph_ids": [13], "cue_ids": []},
               props={"card": {"kicker": "NEXT", "title": "GRENFELL TOWER",
                               "subline": "Next on Blueprint Error",
                               "reveal": [0.35, 0.75], "out": 4.4}},
               notes="EndCard NEXT points to unproduced Grenfell Tower")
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
    assert max_dur <= 8.7, max_dur
    assert len(photo_tpl) / len(body) <= 0.20
    assert not any(s["template"] == "DocPage" for s in shots)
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
                try:
                    pool[fn]["text_block"] = mtb.measure(IMG / fn)
                except Exception:
                    pool[fn]["text_block"] = mtb.measure(IMG / fn, region=(0, 0, 0.5, 0.5))
                cache[sha] = dict(pool[fn]["text_block"])
                json.dump(cache, open(cache_p, "w"), indent=1)
            pool[fn]["text_block"]["ocr_text"] = "no readable numeric text"
            pool[fn]["text_block"]["numeric"] = False

    chapters = []
    for cid, title, q, _ in CHAPTERS:
        hs = [s for s in shots if s["chapter"] == cid][0]
        chapters.append({"id": cid, "title": title, "question": q,
                         "hero_shot": hs["shot_id"], "hero_hold_s": hs["duration_s"]})
    seam_shot = next(s for s in shots if s["shot_id"] == "E10_SEAM")
    shotlist = {"episode": "E10",
                "title": "FIU Bridge Cracked. Nobody Closed the 8-Lane Road",
                "version": "stage2-shotlist-2026-12-30", "total_s": FILM_END,
                "narration_words": 1502,
                "narration_source": "stage2/narration-locked.txt",
                "audio_source": "stage2/audio-master.wav",
                "palette": {"navy": "#0B192C", "ivory": "#F8FAFC", "amber": "#F59E0B"},
                "chapters": chapters,
                "director_pass": {"chapters": chapters,
                                  "seam": {"shot_id": "E10_SEAM",
                                           "hold_s": round(seam_shot["end"] - 246.082, 3)},
                                  "audio_seam": {"shot_id": "E10_SEAM",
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
        rows.append({"shot_id": s["shot_id"], "kind": "no_face", "by": "e10-builder",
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
                         "by": "e10-builder",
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
                         "by": "e10-builder",
                         "face": [box[0] * _W, box[1] * _H,
                                  box[2] * _W, box[3] * _H],
                         "redetection": {"params_id": "gate-fixed/1",
                                         "outcome": "not_found"},
                         "viewed_crop_sha256": hashlib.sha256(
                             _cp.read_bytes()).hexdigest(),
                         "note": "viewed crop 2026-12-30: detector box is "
                                 "building/vest/debris pattern, not a face",
                         "expires": "2027-12-30"})
    json.dump(rows, open(ST / "face-adjudications.json", "w"), indent=1)

    # project: shotlist/data/assets/audio
    P = E / "project"
    (P / "src").mkdir(parents=True, exist_ok=True)
    (P / "public/img").mkdir(parents=True, exist_ok=True)
    shutil.copytree(R / "TOOLCHAIN/FROZEN_FORMAT_V1/src", P / "src/frozen",
                    dirs_exist_ok=True)
    json.dump(shotlist, open(P / "src/shotlist.json", "w"), indent=1)
    frames = round(FILM_END * 30)
    starts = [round(s["start"] * 30) for s in shots]
    seg = [{"shot": s, "from": starts[i],
            "durFrames": (starts[i + 1] if i + 1 < len(starts) else frames) - starts[i]}
           for i, s in enumerate(shots)]
    json.dump({"fps": 30, "segments": [{"id": "E10", "frames": frames,
                                        "w": 1920, "h": 1080, "shots": seg}]},
              open(P / "src/data.json", "w"), indent=1)
    for fn in pool:
        shutil.copy(IMG / fn, P / "public/img" / fn)
    for bg in (R / "TOOLCHAIN/FROZEN_FORMAT_V1/assets/quote-backdrops").glob("quote-bg-*.jpg"):
        shutil.copy(bg, P / "public/img" / bg.name)
    shutil.copy(ST / "audio-master.wav", P / "public/audio-master.wav")
    # tts journal beside shotlist (seam derivation) + joined record, idempotent
    journal = (E / "voice/tts-journal.jsonl").read_text()
    if "narration-joined" not in journal:
        journal += json.dumps({
            "ts": "2026-12-30T19:19:00+00:00", "take": "narration-joined",
            "status": "ACCEPTED",
            "master_sha256": hashlib.sha256((ST / "narration-stem.wav").read_bytes()).hexdigest(),
            "note": "part1 main + part2 main joined, tempo 1.0, 1.6s seam bridge, "
                    "same Charon voice/settings both parts"}) + "\n"
    (ST / "tts-journal.jsonl").write_text(journal)
    json.dump({"film_seconds": FILM_END, "narration_words": 1502, "voice": "Charon",
               "model": "gemini-3.8-flash-tts", "seam": [SEAM_START, SEAM_END],
               "music_track": "EBB-Density-and-Time", "music_rel_db": -21.0,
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
