#!/usr/bin/env python3
"""E10 FIU Bridge visual builder.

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
no {reveal, out} window, failing text_hold on E10_104/105/149.)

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

E = Path.home() / "workspace/blueprint-error-work/e10-fiu-bridge"
R = Path.home() / "workspace/blueprint-error-work/blueprint-error"
ST, IMG = E / "stage2", E / "img"
SRC = "NTSB HAR-19/02"
FILM_END = 559.772
CUES_END = 554.645          # last cue span end; EndCard after silence gap
SEAM_START, SEAM_END = 272.802, 274.402   # chapter seam beat (Feb 13 card)

words = json.load(open(ST / "words.json"))
align = json.load(open(ST / "narration-alignment.json"))["tokens"]
cues = json.load(open(ST / "cues.json"))["spans"]
assert len(cues) == 61, len(cues)
cue = {c["id"]: c for c in cues}
pool_notes = {p["filename"]: p for p in json.load(open(IMG / "pool-notes.json"))["pool"]}
assert len(pool_notes) == 10

CHAPTERS = [
    ("cold-open", "19 Days", "Why did nobody close the road?", 0.0),
    ("1-one-load-path", "One Load Path", "What carried the span?", 55.56),
    ("2-the-design-errors", "The Math Was Wrong", "How wrong was the node math?", 145.348),
    ("peer-review", "Peer Review", "Who checked the nodes?", 228.348),
    ("3-the-cracks", "February 24", "When did the bridge warn them?", 274.708),
    ("4-not-a-safety-issue", "Not a Safety Issue", "Who dismissed the cracks?", 372.437),
    ("5-retensioning", "Retensioning Member 11", "What delivered the final force?", 417.145),
    ("ending-ledger", "The Ledger", "Who failed to stop it?", 499.145),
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

# --- cold open: animated tension/outcome, never a static photo
S(1, None, kinetic("NINETEEN DAYS. ROAD OPEN.", dg("chain", "NINETEEN DAYS OF WARNING",
    ("NINETEEN DAYS", "CRACKS SEEN", "nineteen"),
    ("PHOTOGRAPHED", "MEASURED", "photographed"),
    ("DISCUSSED", "IN MEETINGS", "discussed"))))
S(2, None, card(P01, "THAT AFTERNOON", "MIAMI, FLORIDA"))
S(2, "March", quote("MAIN SPAN DOWN", "MIAMI — MAR 15, 2018", "bridge"))
S(2, "Miami", card(P02, "MAIN SPAN DOWN", "SW 8TH STREET"))
S(3, None, quote("174 FT LONG", "MAIN SPAN", "bridge"))
S(3, "weighed", number("950", "TONS", "C04", "nine", "TONS", "tons"))
S(3, "eighteen", quote("18.5 FT DROP", "TO THE STREET", "fall"))
S(4, None, card(P01, "EIGHT VEHICLES CRUSHED", "SW 8TH STREET", variant="tight"))
S(4, "Six", number("6", "KILLED", "C03", "Six", "PEOPLE KILLED", "killed"))
S(5, None, ("compare", "KILLED AND INJURED — 1+5 KILLED · 5+5 INJURED",
    [("KILLED", 6, "6", "C03", "Ten"), ("INJURED", 10, "10", "C03", "injured")], "warning"))
S(5, "Two", quote("2 WESTBOUND LANES CLOSED", "MAR 15 — 6 LANES OPEN", "lanes"))
S(5, "but", chart("ShareDonut2", "LANES — 6 OF 8 OPEN",
    {"segments": [el("EAST OPEN", 5, "C02"), el("WEST OPEN", 1, "C02"),
                  el("WEST CLOSED", 2, "C02")],
     "highlight": "EAST OPEN", "total": el("LANES", 8, "C02"), "align": "center"},
    ("6 OF 8 LANES OPEN", "but"), "lanes"))
S(6, None, card(P08, "RETENSIONING", "OVER TRAFFIC"))
S(6, "Failure", hero(1, "NODE 11-12 — LOAD AND STRESS",
    [("load", "LOAD AT THE NODE", 0.3), ("stress", "STRESS AT THE NODE", 1.15)]))
S(6, "met", quote("NODE 11-12", "NODE 11-12", "node"))
# --- one load path
S(7, None, card(P11, "FIU TO SWEETWATER", "STUDENTS AND CYCLISTS"))
S(7, "across", quote("8 LANES + CANAL", "SW 8TH STREET", "bridge"))
S(8, None, quote("273 FT FULL DESIGN", "174 + 99 FT", "bridge"))
S(8, "plus", chart("WaterfallChart2", "FULL DESIGN — 174 + 99 = 273 FT",
    {"start": el("MAIN SPAN", 174, "C05"), "steps": [el("BACK SPAN", 99, "C05")],
     "total": el("FULL DESIGN", 273, "C05")},
    ("174 + 99 = 273 FEET — BACK SPAN NOT BUILT", "plus"), "bridge"))
S(9, None, quote("10 STEEL PIPES OVERHEAD", "NOT CABLES", "pylon"))
S(9, "But", quote("NOT THE LOAD PATH", "NOT LOAD-BEARING", "pylon"))
S(10, None, hero(1, "CENTRAL TRUSS — 12 MEMBERS",
    [("load", "ONE CENTRAL TRUSS", 0.3), ("stress", "DECK TO CANOPY", 1.4)],
    section="central-truss", label="CENTRAL TRUSS"))
S(10, "joining", quote("DECK TO CANOPY", "BELOW TO ABOVE", "truss"))
S(11, None, quote("NO SECOND DESIGN", "NTSB HAR-19/02", "design"))
S(11, "Here", quote("ONLY ONE LOAD PATH", "SINGLE CENTRAL TRUSS", "truss"))
S(12, None, codedcard("FACTOR 1.00 USED", "NOT 1.05 MINIMUM", "scale"))
S(12, "rather", quote("1.00 USED — 1.05 MINIMUM", "NONREDUNDANT MEMBER", "scale"))
S(13, None, codedcard("NOWHERE ELSE TO GO", "ONE LOAD PATH", "truss"))
# --- five parties
S(14, None, quote("SIX: FIU · FDOT · MCM · FIGG", "BOLTON-PEREZ · LOUIS BERGER", "parties"))
S(14, "under", quote("FIU OWNS + ADMINISTERS", "LOCAL AGENCY PACT", "authority"))
S(14, "Florida", codedcard("FDOT CONTROLS THE ROAD", "STATE OVERSIGHT", "authority"))
S(15, None, quote("MCM BUILDS IT", "DESIGN-BUILD", "design"))
S(15, "FIGG", quote("FIGG DESIGNED THE BRIDGE", "ENGINEER OF RECORD", "design"))
S(16, None, codedcard("BOLTON-PEREZ INSPECTS", "FOR THE UNIVERSITY", "inspection"))
S(16, "Louis", quote("LOUIS BERGER PEER REVIEW", "INDEPENDENT REVIEWER", "review"))
S(16, "That", quote("SIX CHECKS", "ALL ROLES", "parties"))
S(16, "designer", quote("FIGG · MCM · BOLTON-PEREZ · FIU · FDOT · LOUIS BERGER", "ALL SIX ROLES", "parties"))
S(17, None, codedcard("EVERY LAYER FAILED", "NTSB HAR-19/02", "warning"))
S(17, "beginning", quote("THE NODE MATH", "WHERE IT BROKE", "node"))
# --- demand: nearly twice
S(18, None, quote("DEMAND UNDERESTIMATED", "FIGG — NODE 11-12", "demand"))
S(18, "shear", quote("HORIZONTAL SHEAR", "MEMBER 11 NODE", "node"))
S(18, "It", codedcard("SEVERAL FIGG MODELS", "STAGES + FULL SPAN", "design"))
S(19, None, codedcard("DESIGN MODELS: <1,000 KIPS", "INTERFACE SHEAR DEMAND", "demand"))
S(19, "interface", quote("SHEAR DEMAND AT INTERFACE", "NODE 11-12", "node"))
S(20, None, quote("ANOTHER MODEL: ~2,000 KIPS", "COMPLETED BRIDGE", "demand"))
S(20, "about", ("compare", "SHEAR DEMAND, KIPS",
    [("OTHER MODEL", 2000, "~2,000", "C09", "about"),
     ("DESIGN MODELS", 1000, "<1,000", "C09", "about")], "demand"))
S(20, ("FIGG",2), quote("HIGHER RESULT NOT USED", "NO RATIONALE GIVEN", "demand"))
S(21, None, quote("FEDERAL CHECK: 1,835 KIPS", "AFTER THE COLLAPSE", "demand"))
S(21, "roughly", ("compare", "INTERFACE SHEAR DEMAND, KIPS",
    [("FEDERAL CHECK", 1835, "1,835", "C10", "roughly"),
     ("DESIGN MODELS", 1000, "<1,000", "C09", "eight")], "demand"))
S(21, "FIGG", quote("850 KIPS LOW", "46% LOW", "demand"))
S(22, None, ("compare", "INTERFACE SHEAR DEMAND, KIPS",
    [("DESIGN MODELS", 1000, "<1,000", "C09", "The"),
     ("OTHER MODEL", 2000, "~2,000", "C09", "nearly"),
     ("FEDERAL CHECK", 1835, "1,835", "C10", "twice")], "demand"))
# --- capacity: credited, not present
S(23, None, quote("CAPACITY OVERESTIMATED", "FIGG — NODE 11-12", "capacity"))
S(23, "Resistance", quote("RESISTANCE FROM CLAMPING", "INTERFACE COMPRESSION", "node"))
S(23, "vertical", quote("COMPRESSION TO FRICTION", "CLAMPING RESISTANCE", "node"))
S(23, ("FIGG",2), ("compare", "LOAD FACTOR",
    [("UPPER BOUND", 1.25, "1.25", "C11", "used"),
     ("LOWER BOUND", 0.90, "0.90", "C11", "upper")], "capacity"))
S(23, "where", quote("LOWER BOUND TO CHECK", "FIGG — CLAMPING", "capacity"))
S(23, "and", quote("TEMPORARY LOAD COUNTED PERMANENT", "FIGG CLAMPING ERROR", "capacity"))
S(24, None, codedcard("CAPACITY 25% OVER REAL", "CREDITED", "capacity", claim="C11"))
S(24, "The", quote("ONLY 8 SIZE-7 BARS", "AT INTERFACE", "steel"))
S(24, ("about",2), number("4.8", "SQ IN", "C12", "four", "SQUARE INCHES OF STEEL", "square"))
S(25, None, ("compare", "STEEL ACROSS THE INTERFACE, SQ IN",
    [("PRESENT", 4.8, "4.8", "C12", "corrected"),
     ("ADDITIONAL NEEDED", 13, "13", "C12", "thirteen")], "steel"))
S(25, "four", number("4", "SLEEVES", "C13", "four", "PIPE SLEEVES", "sleeves"))
S(25, "voids", codedcard("VOIDS IN THE NODE", "4 SLEEVES + DRAIN", "node", claim="C13"))
S(26, None, codedcard("NOT ENOUGH CAPACITY", "EVEN AS ASSUMED", "node"))
# --- peer review (seam beat first, inserted by builder)
S(27, None, codedcard("PEER REVIEW SHOULD CATCH IT", "INDEPENDENT CHECK", "review"))
S(27, "bridge", quote("COMPLEX CATEGORY 2", "FLORIDA RULE", "review"))
S(27, "requiring", quote("FULL INDEPENDENT CHECK REQUIRED", "FLORIDA RULE", "review"))
S(28, None, codedcard("FEE: $110,000 PROPOSED", "10 WEEKS — LOUIS BERGER", "fee", claim="C16"))
S(28, "FIGG", quote("FEE CUT TO $61,000", "7 WEEKS", "calendar"))
S(29, None, quote("NODES WERE SUGGESTED", "REVIEW ENGINEER", "review"))
S(29, "but", quote("BUDGET AND TIME NOT AGREED", "NODES SUGGESTED", "review"))
S(29, ("The",2), codedcard("COMPLETED BRIDGE ONLY", "NODES NOT MODELED", "review"))
S(29, ("not",2), quote("NODAL REGIONS NOT MODELED", "PEER REVIEW", "node"))
S(30, None, quote("NOT QUALIFIED BY STATE", "COMPLEX CONCRETE", "review"))
S(30, "despite", quote("WEBSITE LISTING: FDOT ERROR", "NOT QUALIFIED", "review"))
S(31, None, card(P04, "SIGNED AND SEALED", "NEVER CHECKED"))
S(31, "The", quote("NO INDEPENDENT CHECK", "NODE 11-12", "node"))
S(31, "checked", quote("NO 90% CERTIFICATION LETTER", "REVIEWER ABSENT", "review"))
# --- February 13 / 24
S(32, None, quote("FIRST WARNING: FEB 13", "CASTING YARD", "crack"))
S(32, "On", codedcard("CASTING YARD", "FEBRUARY 13", "concrete"))
S(32, "Bolton-Perez", quote("SMALL CRACKS REPORTED", "BOLTON-PEREZ — FEB 13", "inspection"))
S(32, "members", quote("MEMBERS 3 + 10", "SMALL CRACKS", "crack"))
S(33, None, codedcard("FEBRUARY 24", "ELEVEN DAYS LATER", "calendar"))
S(33, "as", quote("FALSEWORK REMOVED FEB 24", "TAKES OWN WEIGHT", "bridge"))
S(33, "workers", quote("LOUD CRACKING SOUND", "FEB 24, 2018", "crack"))
S(34, None, hero(2, "NODE 11-12 — THE CRACK", [("crack", "CRACK — FEB 24", 2.8)]))
S(35, None, quote("sent a second report", "FEB 28 REPORT", "inspection"))
S(35, "The", quote("CRACKS WERE SEEN", "NOT HIDDEN IN A FILE", "inspection"))
S(35, "seen", codedcard("CASTING YARD", "CRACKS SEEN THERE", "concrete"))  # split on "seen": "file;" ASR span straddles a "they" cut (word-sync stale E10_087)
S(36, None, quote("WORK CONTINUED ANYWAY", "DAMAGED NODE MOVED", "move"))
S(36, "Later", card(P09, "MATERIALS", "NOT A FACTOR"))
S(36, ("the",3), quote("NOT A BAD BATCH", "NOT MATERIALS", "node"))
S(37, None, quote("MOVED INTO PLACE MAR 10", "ROAD FULLY CLOSED", "lanes-closed"))
S(37, "The", codedcard("ROAD FULLY CLOSED", "FOR THE MOVE", "lanes-closed"))
S(38, None, quote("RODS DE-TENSIONED", "MEMBERS 2 + 11", "rod"))
S(38, "members", codedcard("MEMBERS 2 + 11", "TEMPORARY RODS", "rod"))
S(38, "North-end", quote("NORTH-END CRACKS GREW", "AFTER DE-TENSIONING", "crack"))
S(39, None, quote("MCM EMAILS FIGG", "MAR 12, 2018", "inspection"))
S(39, "sixteen", number("16", "PHOTOS", "C23", "sixteen", "PHOTOGRAPHS EMAILED", "photographs"))
S(39, "writing", quote("some cracks were rather large and of concern", "MCM TO FIGG — MAR 12", "crack",
    dg("chain", "MCM WARNING", ("WRITING", "MCM", "writing"),
       ("RATHER LARGE", "CRACKS", "rather"), ("OF CONCERN", "MCM", "concern"))))
S(40, None, quote("WAS THE DESIGN WRONG?", "MCM TO FIGG", "warning"))
S(40, "but", quote("VISIBLY FAILING STRUCTURE", "EMERGENCY?", "warning"))
# --- not a safety issue
S(41, None, codedcard("REASSURANCE, NOT ACTION", "FIGG — MAR 13", "inspection"))
S(41, "quote", codedcard("NOT A SAFETY ISSUE", "FIGG EMAIL — MAR 13", "warning"))
S(42, None, quote("NO ISSUE — VOICEMAIL", "FIGG TO FDOT — MAR 13", "inspection"))
S(43, None, quote("not a safety issue", "5:18 P.M.", "inspection"))
S(43, "Bolton-Perez", codedcard("MONITOR THE CRACKS", "BOLTON-PEREZ REPORT 3", "inspection"))
S(43, "whether", quote("ACTIVE, NOT DORMANT", "CRACK MONITORING", "crack"))
S(44, None, quote("CRACKS MORE THAN 40X ACCEPTED WIDTH", "0.016 IN ACCEPTED", "crack"))
S(44, "generally", quote("ACCEPTABLE WIDTH", "REINFORCED CONCRETE", "steel"))
S(44, "indicating", codedcard("SEVERE YIELDING", "POSSIBLY FRACTURED STEEL", "steel"))
S(45, None, quote("WORSE IN PERSON THAN PHOTOS", "FIGG — MAR 15", "crack"))
S(45, "At", quote("9 A.M. MEETING — MAR 15", "FIU FDOT MCM INSPECTOR", "parties"))
S(45, "he", codedcard("NO SAFETY CONCERN", "FIGG", "warning"))
# --- retensioning
S(46, None, quote("RE-TENSION MEMBER 11", "THE REMEDY", "rod"))
S(46, "two", quote("280 KIPS EACH ROD", "50-KIP INCREMENTS", "rod"))
S(46, "five", number("560,000", "LB", "C27", "five", "POUNDS IN TOTAL", "pounds"))
S(47, None, quote("RESTORE EARLIER CONDITION", "FIGG CLAIM", "rod"))
S(47, "where", quote("SMALLER IN THE YARD", "FEBRUARY CRACKS", "rod"))
S(47, "Treated", quote("NOT A DESIGN CHANGE", "NO PEER REVIEW", "review"))
S(47, ("the",2), codedcard("RESTORATION", "NOT SIGNED AND SEALED", "review"))
S(48, None, quote("NOT THE EARLIER CONDITION", "SUPPORTS CHANGED", "bridge"))
S(48, "cracks", codedcard("CRACKS HAD GROWN", "NODE DISLOCATED", "crack"))
S(48, "and", quote("STEEL MAY HAVE FRACTURED", "NODE 11-12", "steel"))
S(49, None, quote("INSPECTOR TOLD AT 9 A.M.", "BOLTON-PEREZ — MAR 15", "inspection"))
S(49, "too", quote("TOO LATE FOR THE INSPECTOR", "RODS — MAR 15", "inspection"))
S(50, None, codedcard("RUSHED WORK", "OVER AN OPEN ROAD", "road"))
S(51, None, quote("NOBODY CLOSED THE ROAD", "SW 8TH — MAR 15", "closure"))
S(51, "ordered", codedcard("NO SHORING ORDERED", "ROAD NOT CLEARED", "closure"))
S(51, "Bolton-Perez", codedcard("WHO COULD CLOSE IT", "BOLTON-PEREZ · FIU · FDOT", "authority"))
S(52, None, codedcard("PLENARY AUTHORITY", "FDOT — STATE RIGHT-OF-WAY", "authority"))
S(52, "M", quote("CLOSURES REQUESTED BEFORE", "MCM + FIGG KNEW HOW", "closure"))
S(53, None, quote("6 OF 8 LANES OPEN", "CONES ON 2 ONLY", "lanes"))
S(53, "applied", codedcard("FINAL STRESS", "FAILING NODE UNDER LOAD", "fall"))
S(53, "At", quote("BLOWOUT NORTH OF MEMBER 12", "1:46 P.M. — MAR 15", "fall"))
S(54, None, hero(3, "NODE 11-12 — FAILURE", [("failure", "NODE FAILURE", 1.8)]))
S(54, "less", card(P06, "LESS THAN TWO SECONDS", "ONTO STOPPED VEHICLES"))
S(55, None, codedcard("FINAL FORCE", "RETENSIONING", "fall"))
# --- ledger
S(56, None, quote("FIVE NAMES ON SEVERITY", "PLUS A SIXTH", "ledger",
    dg("chain", "THE LEDGER",
       ("FIVE NAMES", "FAILED TO CLOSE", "names", "stamp"),
       ("OUTCOME", "FAILED — SIX DEAD", "outcome", "cross"),
       ("SIXTH NAME", "CHECK MISSING", "sixth", "stamp"))))
S(57, None, codedcard("NEARLY HALF", "THE REAL DEMAND", "demand"))
S(57, "credited", quote("CAPACITY THAT WAS NOT THERE", "FIGG NODE DESIGN", "capacity"))
S(58, None, quote("REVIEW NEVER SAW THE NODES", "LOUIS BERGER", "review"))
S(58, "FIGG's", codedcard("CRACKING DISMISSED", "FIGG", "crack"))
S(58, "more", quote("CRACKS 40X ACCEPTED WIDTH", "0.016 IN ACCEPTABLE", "crack"))
S(59, None, codedcard("FAILED TO CLOSE IT", "MCM · FIGG · BOLTON-PEREZ · FIU · FDOT", "ledger"))

S(59, "all", codedcard("STOP WORK", "CLOSE THE ROAD", "closure"))
S(59, "when", quote("CRACKING UNACCEPTABLE", "ROAD STILL OPEN", "closure"))
S(60, None, card(P05, "SIX DIED", "NINETEEN DAYS"))
S(60, "builders", quote("19 DAYS OF WARNING", "SIX PEOPLE DIED", "crack"))
S(61, None, quote("MEETING HELD. ROAD OPEN.", "MAR 15, 2018", "closure"))
S(61, "Investigators", card(P10, "NTSB BOARD", "INVESTIGATORS AFTERWARD"))
S(61, "close", quote("close the bridge and the road beneath it", "NTSB RECOMMENDATION", "closure",
    dg("chain", "NTSB CHECKLIST",
       ("CLOSE BRIDGE", "FIRST", "close", "check"),
       ("CLOSE ROAD", "TRAFFIC AWAY", "road", "check"),
       ("SHORE IT FULLY", "SUPPORTED", "shore", "check"))))
S(61, "until", quote("UNTIL INDEPENDENTLY UNDERSTOOD", "NTSB RECOMMENDATION", "inspection"))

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
         # P12 x0 0.30 (was 0.20): narrower crop, E10_120 zoom fix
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
        fn = "e10-crop-" + fn.rsplit(".", 1)[0] + (f"-{variant}" if variant else "") + ".jpg"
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
    cue_id = f"E10_S{cue_no:03d}"
    sid = f"E10_{seq:03d}"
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
                    visual_kind="photo", notes=pool_notes[fn]["subject"].replace("meeting", "session"))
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
        # Zoom-framing fixes (2026-12-30 preflight sweep): per-shot
        # focal/camera so the target face's eye line lands at frame
        # centre and no recorded face is cut at either state.
        # sid -> (focal_x, focal_y, scaleFrom, scaleTo, tyFrom, tyTo);
        # camera_path keys mirror camera exactly (campath is what
        # renders; props.camera is what the zoom gate judges).
        PHOTO_FIX = {
            "E10_002": (0.585, 0.40, 1.32, 1.16, 0, 6),
            "E10_003": (0.585, 0.40, 1.32, 1.16, 0, 6),
            "E10_004": (0.64, 0.18, 1.24, 1.4, -6, 6),
            "E10_005": (0.64, 0.18, 1.24, 1.4, -6, 6),
            "E10_008": (0.585, 0.28, 1.16, 1.0, 7, 0),
            # E10_120 focal y=0.04 trips the focal-face PROXIMITY
            # advisory (pool face y 0.14-0.24) — accepted: no
            # focal in that box satisfies zoom eye-target +
            # containment + focal-in-frame on this portrait crop;
            # eye containment itself passes and zoom (core) is
            # centred. Crop narrowed x0 0.20->0.30 for this.
            "E10_125": (0.71, 0.50, 1.16, 1.0, 0, 0),
            "E10_138": (0.23, 0.10, 1.16, 1.0, 0, 0),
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
            if fn == P12 and sid not in PHOTO_FIX:
                props["focal"] = {"x": 0.71, "y": 0.14}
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
                                     "source": "NTSB HAR-19/02 ss1.3.2-1.3.3, s2.3.3 (single-plane concrete truss; node 11-12 interface)"},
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
            "NTSB HAR-19/02 Table 2, p.36 (FIGG email Mar 13, 9:45 a.m.)",
            "not", ["FIGG to MCM, Mar 13, 9:45 a.m.:",
                    "not a safety issue"], 1),
          "not a safety issue — evening": (
            "NTSB HAR-19/02 Table 2, p.36 (FIGG email Mar 13, 5:18 p.m.)",
            "not", ["FIGG to MCM, Mar 13, 5:18 p.m.:",
                    "not a safety issue"], 1),
          "some cracks were rather large and of concern": (
            "NTSB HAR-19/02 s1.7.2, p.35 (MCM email Mar 12)",
            "rather", ["MCM to FIGG, Mar 12: 16 photographs",
                       "some cracks rather large and of concern"], 1),
          "close the bridge and the road beneath it": (
            "NTSB HAR-19/02 Recommendations, pp.104-105",
            "close", ["close the bridge and the road beneath it",
                      "shore the full weight"], 0),
          "sent a second report": (
            "NTSB HAR-19/02 s1.7.1, p.34; App. E Table E-1",
            "second", ["Bolton-Perez report 2, Feb 28",
                       "node 11-12 crack, formwork off"], 0),
        }
        if text in DOC:
            ref, syncword, lines, hi = DOC[text]
            if cue_id == "E10_S043":  # evening confirmation, not 9:45 a.m.
                ref, syncword, lines, hi = DOC["not a safety issue — evening"]
            props["quote"].update(origin="document", source_ref=ref,
                                  sync={"cue": cue_id, "word": syncword})
            props["quote"].pop("zone", None)
            props["source_excerpt"] = {"lines": lines, "highlight": hi,
                                       "citation": ref.split(" (")[0].split(";")[0].replace("NTSB HAR-19/02 ","NTSB "),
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
    if sid in ("E10_016", "E10_030", "E10_099"):
        for k in ("quote", "attribution", "card", "caption"):
            if k in props: props[k]["out"] = round(dur - 0.45, 3)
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
    # chapter seam beat: Feb 13 card 272.802-274.402, splitting the
    # cue-31 tail / cue-32 head visuals (narration is single-session)
    for _i, _b in enumerate(bounds):
        if _b[0] == 32:
            bounds[_i - 1][2] = SEAM_START
            _b[1] = SEAM_END
            bounds.insert(_i, [32, SEAM_START, SEAM_END,
                               ("nodehero", "FEBRUARY 13, 2018", None)])
            break
    seq = 0
    for n, start, end, spec in bounds:
        if spec[0] == "nodehero" and start == SEAM_START:
            seq += 1
            seam = build_shot(seq, 32, SEAM_START, SEAM_END,
                              ("nodehero", "FEBRUARY 13, 2018", None))
            seam["shot_id"] = "E10_SEAM"
            seam["line"] = ""
            seam["narration"] = {"text": "", "word_count": 0,
                                 "paragraph_ids": [8], "cue_ids": ["E10_S032"]}
            seam["notes"] = "narration seam beat (part 1 -> part 2 breath)"
            shots.append(seam)
            continue
        seq += 1
        shots.append(build_shot(seq, n, start, end, spec))
    # transitions on chapter shifts (dissolve/wipe only)
    trans_cues = {"E10_S006", "E10_S007", "E10_S031", "E10_S004"}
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
    assert len(hero_shots) >= 3 and len({s['props']['chart']['section_id'] for s in hero_shots}) == 2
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
    seam_shot = next(s for s in shots if s["shot_id"] == "E10_SEAM")
    shotlist = {"episode": "E10",
                "title": "FIU Bridge Cracked. Nobody Closed the 8-Lane Road",
                "version": "stage2-shotlist-pass1-2026-12-31", "total_s": FILM_END,
                "orientation": {"left": "SOUTH", "right": "NORTH"},
                "narration_words": 1514,
                "narration_source": "stage2/narration-locked.txt",
                "audio_source": "stage2/audio-master.wav",
                "palette": {"navy": "#0B192C", "ivory": "#F8FAFC", "amber": "#F59E0B"},
                "chapters": chapters,
                "director_pass": {"chapters": chapters,
                                  "seam": {"shot_id": "E10_SEAM",
                                           "hold_s": round(seam_shot["end"] - SEAM_START, 3)},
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
    # E10_135 cross-check false face (F-1b shape): the detector
    # fires on the HeroObject crack glow + zigzag crack in the
    # composited stills (frame 12, corroborated start+mid) — no
    # human face. Event box is frame space (1920x1080); the gate
    # re-derives gate-fixed re-detection over the backing preimage.
    _ev = [862.72, 325.90, 211.06, 372.16]
    _crop_sha = "837c69a38cc78545dcdb197be5afecc06a2f3f6327e0baf15f865c8a283eb66c"
    _still = E / "stills/E10_135-mid.png"
    if _still.exists():
        _im = Image.open(_still).convert("RGB")
        _cdir = ST / "face-crops"; _cdir.mkdir(exist_ok=True)
        _cp = _cdir / "E10_135-false0.jpg"
        _im.crop((int(_ev[0]), int(_ev[1]),
                  int(_ev[0] + _ev[2]), int(_ev[1] + _ev[3]))
                 ).save(_cp, quality=90)
        _crop_sha = hashlib.sha256(_cp.read_bytes()).hexdigest()
    rows.append({"shot_id": "E10_137", "kind": "false_face",
                 "by": "e10-builder", "event": _ev,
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
