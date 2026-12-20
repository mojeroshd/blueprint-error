# Episode 22 — Gold Revaluation: final shotlist spec (prep,
# 2026-12-18). 67 shots per build/shot-plan.md (templates as
# planned; S12/S25/S62 PhotoCard, S59 DocPage per the
# 2026-12-18 pool gap closure), mapped onto the sealed cues
# (runtime/e22/scenes/cues.json, 96 spans, 0-473.21 s) +
# 6.5 s EndCard hold (build/build-spec.json) = 479.71 s.
# Interface: TOOLCHAIN build_shotlist.py (build_spec(H) +
# DESIGN), studied from E21 build/spec.py. DESIGN segments
# tile every cue exactly once, in order; token splits (_t)
# cut a cue at the named token's acoustic onset (builder
# refine_onset over runtime/e22/voice/narration-master.wav
# silences). Reveals bind to spoken words (W_at); numbers
# reveal on the spoken value, counting only between two
# real spoken/sourced values — never from a fabricated
# zero. On-screen text = headline / number / name / question
# only, never the narration sentence. Plates sit low
# (caption/card lower zone); face eye/mouth boxes arrive
# via pool-src faces -> props.faces in the builder, which
# refuses plates over eyes/mouth — S1/S5/S31/S34/S57/S61
# interiors, S53 Roosevelt, S60 Mnuchin must carry measured
# faces in pool-src before build.
#
# Asset ids below are the pool-asset-assignment.json file
# stems (58 distinct assigned files incl. the three own
# Natural Earth MapShot bases, build/render_maps.py);
# pool-src.json uses these exact asset_ids. S18 series,
# DocPage passage lines/band_none and focals.json bound
# 2026-12-18 (build/shotlist-build.md).
import json
from pathlib import Path

import build_shotlist as _bs  # noqa: F401

_HERE = Path(__file__).resolve().parent
_FOCALS = json.loads((_HERE / "focals.json").read_text()) \
    if (_HERE / "focals.json").exists() else {}


def focal_for(asset):
    # focals.json: measured face centres (pool-src faces) for
    # people shots, 0.5/0.45 documents, 0.5/0.5 maps; default
    # page focal elsewhere (E21 shape).
    return _FOCALS.get(asset, {"x": 0.50, "y": 0.40})

# shot -> pool asset_id (assignment stem); charts/maps with
# no assigned file are None except MapShot, whose contract
# requires a map base asset (pool gap, spec-prep.md).
A = {
    "S1": "fort-knox-interior-2017-p25", "S2": "fort-knox-interior-2017-p28",
    "S3": "status-report-s3-full-table", "S4": "usc-31-5117-1",
    "S5": "fort-knox-interior-2017-p51", "S6": "status-report-s6-locations",
    "S7": "status-report-s7-total", "S8": "fort-knox-exterior-2017-p67",
    "S9": "map-usa-gold-locations",
    "S10": "west-point-mint-2019", "S11": "denver-mint-2023",
    "S12": "frbny-building-s12", "S13": "gold-bar-umicore-2016",
    "S15": "gold-bar-closeup", "S16": "fort-knox-gold-delivery-1941",
    "S19": "usc-31-5117-2", "S20": "usc-31-5117-3",
    "S21": "capitol-today-1", "S22": "treasury-building-today-4",
    "S23": "treasury-building-today-5", "S24": "capitol-today-2",
    "S25": "frbny-building-s25", "S26": "treasury-building-today-6",
    "S27": "gold-certificate-specimen", "S29": "frbny-building-2026-s29",
    "S30": "treasury-building-today-2",
    "S31": "fort-knox-interior-2017-p44", "S32": "capitol-today-3",
    "S33": "constitution-appropriations-clause",
    "S34": "fort-knox-interior-2017-p39", "S35": "capitol-today-4",
    "S36": "treasury-building-today-3",
    "S39": "feds-notes-2025-weiss-title",
    "S40": "gold-ingot-bar-banque-france-2022", "S41": "capitol-today-5",
    "S42": "map-world-five-countries", "S43": "map-europe-germany-italy",
    "S44": "sarb-pretoria-2018", "S45": "beirut-central-2005",
    "S47": "beirut-2025", "S48": "executive-order-6102",
    "S49": "saint-gaudens-double-eagle-s49-obverse",
    "S50": "gold-reserve-act-1934-p337",
    "S51": "proclamation-2072-p2", "S53": "roosevelt-1933-portrait",
    "S54": "gold-reserve-act-1934-p341-sec10", "S56": "fort-knox-exterior-s56",
    "S57": "fort-knox-interior-2017-p31", "S58": "oig-ca-11-007-p5",
    "S59": "gao-fod-75-10-p2", "S60": "mnuchin-fort-knox-2017",
    "S61": "fort-knox-interior-2017-p34", "S62": "frbny-building-2019-s62",
    "S63": "saint-gaudens-double-eagle-s63-reverse",
    "S64": "treasury-building-today-1", "S65": "capitol-today-6",
    "S66": "public-law-93-110-1973", "S67": "fort-knox-exterior-2017-p20",
}
GENTLE = {"scaleFrom": 1.0, "scaleTo": 1.13, "txFrom": -1.0, "txTo": 1.0}
DISSOLVE = {"kind": "dissolve", "dur_s": 0.3}


def build_spec(H):
    W_at = H.W_at

    def reveal(cue, word, s, dur, span=0.45):
        at = round(min(max(W_at(cue, word, s), 0.0), max(dur - 0.05, 0.0)), 3)
        return [at, round(min(dur, at + span), 3)]

    def bound(cue, anchor, s, dur):
        # Full mechanism binding (E21): cue+anchor+onset+reveal.
        at = round(W_at(cue, anchor.split()[0], s), 3)
        return {"cue": cue, "anchor": anchor, "anchor_onset_s": at,
                "sync": {"cue": cue, "word": anchor.split()[0],
                         "onset_s": at},
                "reveal": [at, round(min(dur, at + 0.7), 3)]}

    def PF(sid, caption, cue, word, transition=None,
           camera=None, focal=None):
        def f(s, e):
            dur = round(e - s, 3)
            props = {"focal": focal or focal_for(A[sid]),
                         "camera": camera or GENTLE}
            if caption:
                # Dissolve-in: caption reveals after the
                # 0.3 s transition window (layout
                # TRANSITION-OVERLAP).
                rev = [0.5, 0.9] if transition else [0.1, 0.5]
                props["caption"] = {"text": caption,
                                    "reveal": rev,
                                    "out": dur}
            r = {"template": "PhotoFull", "asset": A[sid], "props": props}
            if transition:
                r["transition_in"] = transition
            return r
        return f

    def PC(sid, title, subline, cue, word, claim=None,
           focal=None, camera=None, reveal_s=0.7, anchor=None,
           value_text=None):
        def f(s, e):
            dur = round(e - s, 3)
            at = 0.1
            r = H.pc(A[sid], title, subline, s, e, title_at=at)
            r["props"]["card"]["reveal"] = [at, round(min(dur, at + reveal_s), 3)]
            r["props"]["focal"] = focal or focal_for(A[sid])
            r["props"]["camera"] = camera or GENTLE
            if anchor:
                r["props"]["card"]["anchor"] = anchor
            if claim:
                r["props"]["card"]["claim"] = claim
            if value_text:
                r["props"]["card"]["valueText"] = value_text
            return r
        return f

    def DP(sid, caption, cue, word, passage=None, band_none=None,
           move="push-in", crop=None, focus=None):
        # DocPage caption = the document's own name only.
        # passage=[first,last] measured line indices (builder
        # derives the band via measure_text_block --passage;
        # never authored geometry). band_none names why no
        # printed line is banded (certificate/handwriting/
        # own-graphic table shown whole).
        def f(s, e):
            dur = round(e - s, 3)
            r = {"template": "DocPage", "asset": A[sid],
                 "props": {"caption": {
                     "text": caption,
                     "reveal": [0.1, 0.5],
                     "out": dur},
                     "camera_move": move}}
            if focus:
                r["props"]["focus"] = focus
            elif not passage:
                # centred push-in focus (validator centre rule)
                r["props"]["focus"] = {"x0": 0.15, "y0": 0.25,
                                       "x1": 0.85, "y1": 0.75}
            if crop:
                r["props"]["crop"] = crop
            if passage:
                r["props_extra_passage"] = {"lines": list(passage)}
            elif band_none:
                r["props_extra_band_none"] = band_none
            return r
        return f

    def KS(sid, text, groups, zone="lower", claim=None):
        # groups: [(group_text, cue, spoken_word)] — each
        # headline group lands on its spoken word.
        def f(s, e):
            r = H.ks_groups(text, groups, A.get(sid), s, e, zone=zone)
            r["props"]["statement"]["headline"] = True
            if claim: r["props"]["statement"]["claim"] = claim
            r["props"]["focal"] = focal_for(A.get(sid))
            r["props"]["camera"] = {"scaleFrom": 1.0,
                                    "scaleTo": 1.05,
                                    "txFrom": -0.5, "txTo": 0.5}
            return r
        return f

    def NC(sid, value_text, label, claim, cue, word,
           count_from=None):
        # NumberCard2: final value reveals exactly when
        # spoken. count_from=(cue, word, value, text) counts
        # only between that real earlier value and the final.
        def f(s, e):
            dur = round(e - s, 3)
            at = reveal(cue, word, s, dur)[0]
            value = {"text": value_text, "claim": claim,
                     "reveal": [at, round(min(dur, at + 0.45), 3)],
                     "out": dur, "sync": {"cue": cue, "word": word}}
            if count_from:
                c0, w0, v0, _t0 = count_from
                a0 = reveal(c0, w0, s, dur)[0]
                value["count"] = True
                value["anchors"] = [
                    {"at": a0, "value": v0,
                     "sync": {"cue": c0, "word": w0}},
                    {"at": at, "value": _num(value_text),
                     "sync": {"cue": cue, "word": word}}]
            return {"template": "NumberCard2", "asset": A.get(sid),
                    "props": {"value": value,
                              "label": {"text": label,
                                        "reveal": value["reveal"],
                                        "out": dur},
                              "focal": focal_for(A.get(sid)),
                              "camera": {"scaleFrom": 1.0,
                                         "scaleTo": 1.0,
                                         "txFrom": 0.0,
                                         "txTo": 0.0}}}
        return f

    def _num(text):
        import re
        m = re.search(r"[\d,]+(?:\.\d+)?", text)
        return float(m.group(0).replace(",", "")) if m else 0

    def CHART(tpl, sid, title, source, chart_fn,
              transition=None):
        def f(s, e):
            dur = round(e - s, 3)
            r = H.chart(tpl, A.get(sid),
                        {"chart": chart_fn(s, dur)},
                        title, source, s, e)
            if transition:
                r["transition_in"] = transition
            return r
        return f

    def timeline(sid, title, source, axis, events, milestones=None):
        def chart_fn(s, dur):
            def _b(ev):
                ev = dict(ev)
                cue, anchor = ev.pop("cue"), ev.pop("anchor")
                at = round(max(0.0, W_at(cue, anchor.split()[0], s) - (0.14 if cue == "E22_072" else 0.0)), 3)
                ev.update({"cue": cue, "anchor": anchor,
                           "anchor_onset_s": at,
                           "sync": {"cue": cue,
                                    "word": anchor.split()[0],
                                    "onset_s": at},
                           "reveal": [at, round(min(dur, at + 0.7), 3)]})
                return ev
            c = {"axis": axis, "reveal": [0.1, min(3.0, dur)],
                 "out": dur, "events": [_b(e) for e in events]}
            if milestones:
                c["milestones"] = [_b(m) for m in milestones]
            return c
        return CHART("TimelineChart2", sid, title, source, chart_fn)

    def MAP(sid, label, cue, word, points, camera=None,
            path_reveal_s=2.0):
        def f(s, e):
            dur = round(e - s, 3)
            at = 0.1
            props = {"path": {"points": points},
                    "pathWindow": {"reveal": [0.05, min(dur, path_reveal_s)],
                                   "out": dur}}
            if camera:
                props["camera"] = camera
            if label:
                props["label"] = {
                    "text": label,
                    "reveal": [at, round(min(dur, at + 0.4), 3)],
                    "out": dur}
            return {"template": "MapShot", "asset": A[sid],
                    "props": props}
        return f

    return {
        # Ch1 Exhibit (S1-S5, cues 1-7)
        "S1": KS("S1", "$11 BILLION ON THE BOOKS",
                 [("$11 BILLION ON THE BOOKS", "E22_001", "eleven")]),
        # F3 (gate4): market value dated on screen.
        "S2": KS("S2", "NEARLY $1 TRILLION AT $3,675/OZ",
                 [("NEARLY $1 TRILLION AT $3,675/OZ", "E22_002",
                   "nearly")]),
        # Defect 28: push-in cropped the header and plates
        # covered the FRB rows. Pull-out from the title block
        # to the locations table (TOTAL row is S7); crop
        # starts at the table header, ends below the FRB NY
        # Vault bullion row, no glyph line clipped. Tall
        # whole-table pull-out fails the 85% end floor
        # (80%H cap), so the excerpt is the table head.
        "S3": DP("S3", "30 NOV 2026", "E22_003", "official",
                 band_none="own-graphic status-report table shown whole; no single printed line is spoken",
                 move="pull-out",
                 crop={"x0": 0.0, "y0": 0.302, "x1": 1.0, "y1": 0.695},
                 focus={"x0": 0.3, "y0": 0.35, "x1": 0.7, "y1": 0.65}),
        # DocPage pull-out end state too small (layout FAIL
        # 2026-12-18); PhotoCard inset, written downgrade.
        "S4": PC("S4", "31 U.S.C. § 5117", "THE LAW TODAY",
                 "E22_005", "Congress", claim="C03", anchor="top",
                 camera={"scaleFrom": 1.0, "scaleTo": 1.0, "txFrom": 0.0, "txTo": 0.0}),
        # KS statement plate covered a protected face in
        # layout (EVENT-OVERLAP, every zone); caption plate
        # sits below the faces.
        "S5": PF("S5", "WHO COLLECTS THE DIFFERENCE?",
                 "E22_006", "who"),
        # Ch2 Ledger today (S6-S15, cues 8-14). Defect 104
        # (owner viewing fix12): map flashed 1.08 s and the
        # West Point/Denver buildings 0.94/0.70 s. S9 map now
        # holds the whole names sentence (cue 12, 6.26 s);
        # buildings follow in cue 13's opening, each >1 s;
        # S13 gold bar keeps 1.30 s before S14.
        # Defect 2 fix (film d05453aa): push-in clipped the
        # "Published monthly" line at the frame edge (pan-v
        # over this crop is unrepresentable: centre travel
        # 6.29% < 12% gate, layout LimitError). Crop to the
        # locations table alone (below the subtitle, clean
        # margin above the Published line) and pull out from
        # the table centre to the whole table: every row lands
        # inside the frame, caption/credit below the text.
        "S6": DP("S6", "30 NOV 2026", "E22_009", "status",
                 band_none="own-graphic locations table shown whole; locations are named in the following shots",
                 move="pull-out",
                 crop={"x0": 0.03, "y0": 0.285, "x1": 0.97, "y1": 0.805},
                 focus={"x0": 0.16, "y0": 0.15, "x1": 0.84, "y1": 0.85}),
        # DocPage envelope impossible for this square own-graphic
        # (pull-out/pan/static/pan-zoom all LimitError 2026-12-18);
        # PhotoCard shows the whole table inset, written downgrade.
        # Defect 1 fix: focal y 0.45 put "All other locations"
        # under the bottom-left credit plate. Focal y 0.634
        # frames total box -> All other locations -> Booked
        # line, all clear of credit (above Booked) and card
        # (blank right); pull-back 1.13->1.0 reveals the box.
        "S7": PC("S7", "STATUS REPORT", "BOOK VALUE $11 BILLION",
                 "E22_010", "two", claim="C01",
                 focal={"x": 0.5, "y": 0.50},
                 camera={"scaleFrom": 1.0, "scaleTo": 1.0,
                         "txFrom": 0.0, "txTo": 0.0}),
        "S8": PF("S8", "FORT KNOX, KENTUCKY — 56%", "E22_011", "half"),
        # Map bases: own renderings from Natural Earth 50m
        # PD geo data (build/render_maps.py), viewed; points
        # are the rendered dot coordinates.
        # Defect 4 fix: 1.2 s map had tiny unlabelled dots
        # (a label plate cannot hold D6 in 1.2 s — layout
        # LimitError — so place labels + larger dots are
        # baked into the map base, build/render_maps.py).
        # Route draws in 0.7 s and holds; camera push is
        # recorded (no seed drift) so dots stay glued.
        "S9": MAP("S9", None,
                  "E22_012", "divided",
                  [[0.852, 0.3313], [0.345, 0.3913],
                   [0.8511, 0.356]],
                  camera={"scaleFrom": 1.0, "scaleTo": 1.08,
                          "txFrom": 0.0, "txTo": 0.0},
                  path_reveal_s=4.5),
        # No plates on the buildings: D6 caption/card holds
        # (1.2/2.4 s) cannot fit 1.06-1.78 s shots; the map
        # labels just named all three places (defect 104).
        "S10": PF("S10", None, "E22_013", "weight"),
        # Defect 105: buildings in spoken names order
        # West Point -> Denver -> New York right after the
        # names sentence; Denver no longer under Germany.
        "S11": PF("S11", None, "E22_013", "eight",
                  camera={"scaleFrom": 1.0, "scaleTo": 1.05,
                          "txFrom": -0.5, "txTo": 0.5}),
        "S12": PC("S12", "NEW YORK", None,
                  "E22_013", "thirty-three", reveal_s=0.3),
        # Statement/caption plates covered the detector's false
        # faces on the gold bar/nuggets (face-overlap
        # landmark-eye/mouth/area, 2026-12-18); plate removed —
        # 8,133 is spoken here and shown on the S14 chart.
        # Defect 41: asset cropped to nuggets/bar edge, so
        # Umicore/FEINGOLD markings stay out of frame.
"S13": PF("S13", None, "E22_013", "Germany",
                  camera={"scaleFrom": 1.15, "scaleTo": 1.3,
                          "txFrom": -2.0, "txTo": -1.0},
                  focal={"x": 0.25, "y": 0.3}),
        "S14": CHART("AreaCompare", "S14", "U.S. 8,133 TONNES · GERMANY 3,350",
                     "World Gold Council · IMF ranking",
                     lambda s, dur: {
                         "before": {"label": "GERMANY",
                                    "value": 3350,
                                    "valueText": "3,350",
                                    "claim": "C02"},
                         "after": {"label": "UNITED STATES",
                                   "value": 8133,
                                   "valueText": "8,133",
                                   "claim": "C02"},
                         "reveal": [0.1, min(0.8, dur)], "out": dur}),
        # Defect 41: asset cropped to bar end (999.9), PAMP /
        # SWITZERLAND markings out of frame.
        "S15": PF("S15", "$42.22 AN OUNCE", "E22_014", "forty-two"),
        # Ch3 How 42 got frozen (S16-S24, cues 15-30)
        "S16": KS("S16", "A FOSSIL PRICE",
                  [("A FOSSIL PRICE", "E22_016", "fossil")]),
        # Timeline numeric anchors cannot be acoustic-judged
        # (alignment tokens are num<35> etc., onset lookup by
        # spoken word fails; preflight INCOMPLETE 2026-12-18).
        # AreaCompare endpoints, written downgrade; 1972 $38
        # carried in narration (defect 30: title names only
        # the two plotted values).
        "S17": CHART("AnimatedLineChart", "S17",
                     "OFFICIAL PRICE \u00b7 1934\u20131973",
                     "31 U.S.C. \u00a7 5117 \u00b7 convertibility ended 1971",
                     lambda s, dur: {
                         "reveal": [0.1, round(max(0.5, dur - 2.2), 3)], "out": dur,
                         "unit": "$",
                         # Step series: statutory price is flat
                         # between acts, never interpolated.
                         "points": [
                             {"x": 1934, "label": "1934", "value": 35,
                              "valueText": "$35", "claim": "C04"},
                             {"x": 1971.8, "value": 35, "claim": "C04"},
                             {"x": 1972, "label": "1972 · $38", "value": 38,
                              "claim": "C04"},
                             {"x": 1972.8, "value": 38, "claim": "C04"},
                             {"x": 1973, "label": "1973", "value": 42.22,
                              "valueText": "$42.22", "claim": "C04"}]}),
        # S18 series bound 2026-12-18: World Bank Pink Sheet
        # monthly gold $/troy oz (CC BY 4.0), held CSV sha256
        # 29ed3a33 (runtime/e22-pool/remaining/
        # gold-price-series.csv, 803 rows 1960-01..2026-11);
        # plotted points are annual averages of the monthly
        # values 1973-2025 plus the labelled Nov 2026 monthly
        # average $3,821 endpoint (never spot/"today").
        # AnimatedLineChart is single-series (strict grammar):
        # the flat $42.22 statute price (C04) is carried in
        # the title/source, at axis scale under this series.
        # Every plotted value binds claim C12.
        "S18": CHART("AnimatedLineChart", "S18",
                     "MARKET PRICE — STATUTE FLAT $42.22",
                     "World Bank Pink Sheet \u00b7 Nov 2026 avg $3,821 \u00b7 "
                     "17 Dec $3,675/oz",
                     lambda s, dur: {
                         "reveal": [0.1, round(max(0.5, dur - 2.2), 3)], "out": dur,
                         "unit": "$",
                         "reference": {"value": 42.22,
                                       "label": "STATUTE $42.22",
                                       "claim": "C04"},
                         "points": [
                             {"x": 1973, "label": "1973", "value": 97.33, "valueText": "$97", "claim": "C12"},
                             {"x": 1976, "value": 124.83, "claim": "C12"},
                             {"x": 1979, "value": 306.75, "claim": "C12"},
                             {"x": 1982, "label": "1982", "value": 375.75, "claim": "C12"},
                             {"x": 1985, "value": 318.0, "claim": "C12"},
                             {"x": 1988, "value": 437.08, "claim": "C12"},
                             {"x": 1991, "value": 362.25, "claim": "C12"},
                             {"x": 1994, "value": 383.92, "claim": "C12"},
                             {"x": 1997, "value": 331.17, "claim": "C12"},
                             {"x": 2000, "label": "2000", "value": 279.0, "claim": "C12"},
                             {"x": 2003, "value": 363.58, "claim": "C12"},
                             {"x": 2006, "value": 604.42, "claim": "C12"},
                             {"x": 2009, "value": 973.0, "claim": "C12"},
                             {"x": 2012, "value": 1669.58, "claim": "C12"},
                             {"x": 2015, "value": 1160.75, "claim": "C12"},
                             {"x": 2018, "value": 1269.25, "claim": "C12"},
                             {"x": 2021, "value": 1799.58, "claim": "C12"},
                             {"x": 2024, "value": 2387.58, "claim": "C12"},
                             {"x": 2025, "value": 3441.5, "claim": "C12"},
                             {"x": 2026.87, "label": "NOV 2026",
                               "value": 3821, "valueText": "$3,821",
                               "claim": "C12"}]}),
        # Defect 3 fix: push-in clipped the document bottom
        # line and the caption plate sat over document text.
        # A banded pull-out is unrepresentable here (band-fit
        # shrinks the view to 55.6%W, below the pull-out end
        # floor — layout LimitError) and no printed line is
        # spoken verbatim in this cue, so band_none + crop
        # above the last line (clean line boundary) + pull
        # out from the excerpt centre to the whole excerpt:
        # end state holds every cropped line inside the
        # frame with caption/credit below the document.
        "S19": DP("S19", "TITLE 31, SECTION 5117", "E22_022", "title",
                  band_none="statute excerpt shown whole; no single printed line is spoken verbatim in this cue",
                  move="pull-out",
                  crop={"x0": 0.0, "y0": 0.0, "x1": 1.0, "y1": 0.94},
                  focus={"x0": 0.16, "y0": 0.15, "x1": 0.84, "y1": 0.85}),
        # S20 asset re-padded to 950x620 (aspect 1.53) so
        # the ceiling sentence sits inside the DocPage
        # envelope; passage = 42 and two-ninths lines.
        # DocPage envelope impossible for this excerpt (all moves
        # LimitError 2026-12-18); PhotoCard inset, written downgrade.
        "S20": PC("S20", "42 AND TWO-NINTHS", "DOLLARS AN OUNCE",
                  "E22_023", "forty-two", claim="C04"),
        "S21": KS("S21", "THE CEILING STILL GOVERNS",
                  [("THE CEILING STILL GOVERNS", "E22_025",
                    "ceiling")]),
        "S22": PC("S22", "FEBRUARY 2025", "MONETIZE THE ASSET SIDE",
                  "E22_026", "February"),
        "S23": lambda s, e: {"template": "QuoteCard", "asset": A["S23"],
                             "props": {"focal": focal_for(A["S23"]),
                                       "quote": {
                                           "text": "I can say today we're not revaluing the gold",
                                           "zone": "lower",
                                           "reveal": reveal("E22_027", "revaluing", s, round(e - s, 3), 0.4),
                                           "out": round(e - s, 3)},
                                       "attribution": {
                                           "text": "SCOTT BESSENT · MAR 2025",
                                           "reveal": reveal("E22_027", "revaluing", s, round(e - s, 3), 0.4),
                                           "out": round(e - s, 3)}}},
        "S24": KS("S24", "ONLY CONGRESS",
                  [("ONLY CONGRESS", "E22_030", "Congress")]),
        # Ch4 Mechanism + seam (S25-S34, cues 31-43)
        "S25": PC("S25", "NO GOLD MOVES. NONE IS SOLD.", None,
                  "E22_031", "no"),
        "S26": PC("S26", "TREASURY OWNS IT", None,
                  "E22_032", "Treasury", reveal_s=0.3),
        "S27": DP("S27", "GOLD CERTIFICATES · SPECIMEN",
                  "E22_033", "certificates",
                  band_none="specimen certificate shown whole, both sides; no single printed line is spoken"),
        # F1 (gate4): only the difference (~$950B) is credited
        # to the TGA; $961B is total certificates / market
        # value, not cash. MoneyFlow2 requires 2..6 sources
        # summing to its target, so a single-difference flow
        # into the TGA cannot be drawn with it (LimitError
        # 2026-12-18); AreaCompare existing certs vs the TGA
        # credit is the written downgrade.
        "S28": CHART("AreaCompare", "S28",
                     "TREASURY ACCOUNT GETS ONLY THE DIFFERENCE",
                     "31 U.S.C. \u00a7 5117 \u00b7 gain at $3,675/oz, 17 Dec 2026",
                     lambda s, dur: {
                         "before": {"label": "EXISTING CERTS",
                                    "value": 11,
                                    "valueText": "$11B",
                                    "claim": "C06"},
                         "after": {"label": "TREASURY CREDIT",
                                   "value": 950,
                                   "valueText": "$950B",
                                   "claim": "C07"},
                         "reveal": [0.1, min(3.0, dur)], "out": dur}),
        "S29": KS("S29", "TREASURY GENERAL ACCOUNT",
                  [("TREASURY GENERAL ACCOUNT", "E22_035", "Treasury")]),
        "S30": KS("S30", "$950 BILLION AT $3,675/OZ",
                  [("$950 BILLION AT $3,675/OZ", "E22_036", "billion")]),
        "S31": KS("S31", "NO BONDS NO BARS NO BUYER",
                  [("NO BONDS", "E22_037", "bonds"),
                   ("NO BARS", "E22_038", "bars"),
                   ("NO BUYER", "E22_039", "buyer")]),
        "S32": PF("S32", "ONE LEDGER TO ANOTHER", "E22_041", "transfer"),
        "S33": DP("S33", "APPROPRIATION REQUIRED", "E22_043", "appropriate",
                  band_none="handwritten Constitution page shown whole; the appropriations clause is not legibly bandable at frame scale"),
        # Seam: chapter card over the c43 tail ("dollar by
        # dollar…"), dissolve in, hero hold into Ch5.
        "S34": PF("S34", "WHO GETS THE MONEY?", "E22_043", "dollar"),
        # Ch5 Scale honesty (S35-S41, cues 44-53)
        "S35": PF("S35", "THE PART HEADLINES LEAVE OUT",
                  "E22_044", "headlines"),
        "S36": KS("S36", "FY2026 INTEREST: $1.05T",
                  [("FY2026 INTEREST: $1.05T",
                    "E22_046", "interest")]),
        "S37": CHART("AreaCompare", "S37", "GAIN ~$950B < INTEREST $1.05T",
                     "Monthly Treasury Statement · FY2026",
                     lambda s, dur: {
                         "before": {"label": "REVALUATION GAIN",
                                    "value": 950,
                                    "valueText": "$950B",
                                    "claim": "C07"},
                         "after": {"label": "FY2026 INTEREST",
                                   "value": 1050,
                                   "valueText": "$1,050B",
                                   "claim": "C08"},
                         "reveal": [0.1, min(3.0, dur)], "out": dur}),
        # F6 (gate4): 950/40,170 = 2.36% -> 2.4% on screen
        # (narration "about two and a half" is the rounded
        # spoken form, recorded in gate4 triage); the large
        # slice is the denominator for scale, not a remainder
        # the gain is part of.
        "S38": CHART("ShareDonut2", "S38", "GAIN = 2.4% OF THE DEBT",
                     "Total debt above $40T \u00b7 FY2026",
                     lambda s, dur: {
                         "segments": [
                             {"label": "REVALUATION GAIN",
                              "value": 2.4, "valueText": "2.4%",
                              "claim": "C08"},
                             {"label": "DEBT (SCALE)", "value": 97.6,
                              "valueText": "97.6%",
                              "claim": "C08"}],
                         "total": {"label": "TOTAL DEBT",
                                   "value": 100,
                                   "valueText": "100.0%",
                                   "claim": "C08"},
                         "highlight": "REVALUATION GAIN",
                         "reveal": [0.0, min(1.5, dur)],
                         "out": dur}),
        # Defect 35: band sat on the five-countries line
        # while narration says Fed researcher / ~3%; no
        # printed line is spoken verbatim, so no band.
        "S39": DP("S39", "FEDS NOTES · 2025", "E22_050", "researcher",
                  band_none="FEDS Notes excerpt shown whole; narration paraphrases the researcher and output share, no single printed line is spoken verbatim",
                  move="pull-out",
                  crop={"x0": 0.0, "y0": 0.042, "x1": 1.0, "y1": 0.985},
                  focus={"x0": 0.16, "y0": 0.15, "x1": 0.84, "y1": 0.85}),
        "S40": KS("S40", "REAL MONEY — NO RESCUE",
                  [("REAL MONEY —", "E22_051", "Real"),
                   ("NO RESCUE", "E22_052", "rescue")]),
        "S41": PF("S41", "SIZE OF THE NUMBER / SIZE OF THE PROBLEM",
                  "E22_053", "selling"),
        # Ch6 Five countries (S42-S47, cues 54-63)
        "S42": MAP("S42", "FIVE CASES, 30 YEARS", "E22_055", "five",
                   [[0.5067, 0.3059], [0.5133, 0.3577],
                    [0.5775, 0.4089], [0.5464, 0.7302],
                    [0.2861, 0.5224], [0.3026, 0.4927]],
                   camera={"scaleFrom": 1.0, "scaleTo": 1.0,
                           "txFrom": 0.0, "txTo": 0.0}),
        "S43": MAP("S43", "GERMANY '97 0.4% · ITALY '02 1.1%", "E22_056", "Germany",
                   [[0.5061, 0.296], [0.543, 0.628]],
                   camera={"scaleFrom": 1.0, "scaleTo": 1.0,
                           "txFrom": 0.0, "txTo": 0.0}),
        "S44": PC("S44", "SOUTH AFRICA 2024", "~2% OF THE ECONOMY",
                  "E22_058", "South", reveal_s=0.3),
        "S45": PC("S45", "LEBANON — 2002 GAIN 11%", "BEIRUT PHOTO 2005 · DEBT RATIO ROSE",
                  "E22_059", "Lebanon", claim="C09", value_text="11%"),
        # S46: Lebanon ratio donut (gain = 11% of economy,
        # C09; F6 gate4) — large slice is the economy as
        # denominator for scale, not a whole the gain is
        # part of; debt ratio rising is S45/narration.
        "S46": CHART("ShareDonut2", "S46", "GAIN = 11% OF ECONOMY",
                     "FEDS Notes 2025",
                     lambda s, dur: {
                         "segments": [
                             {"label": "ONE-TIME GAIN", "value": 11,
                              "valueText": "11%", "claim": "C09"},
                             {"label": "ECONOMY (SCALE)", "value": 89,
                              "valueText": "89%", "claim": "C09"}],
                         "total": {"label": "LEBANON ECONOMY",
                                   "value": 100,
                                   "valueText": "100%",
                                   "claim": "C09"},
                         "highlight": "ONE-TIME GAIN",
                         "reveal": [0.1, min(3.0, dur)], "out": dur}),
        "S47": PF("S47", "IT BUYS TIME", "E22_062", "buys"),
        # Ch7 1934 precedent (S48-S56, cues 64-77)
        "S48": DP("S48", "EXECUTIVE ORDER 6102",
                  "E22_065", "surrender",
                  band_none="1933 surrender poster shown whole; its headline is the page, no single line banded"),
        # Lower caption plate covered the detector's false face
        # on the coin relief (face-overlap landmark-eye/area,
        # 2026-12-18); plate removed — $20.67 is spoken here
        # and shown on the S52 chart.
        "S49": PF("S49", None, "E22_065", "twenty"),
        "S50": DP("S50", "GOLD RESERVE ACT",
                  "E22_066", "Gold",
                  band_none="Statutes at Large page shown whole; measurer lines fragment on the two-column page, no band derived"),
        # DocPage pan envelope impossible (LimitError 2026-12-18);
        # PhotoCard inset, written downgrade.
        "S51": PC("S51", "PROCLAMATION 2072", "$35 AN OUNCE",
                  "E22_066", "thirty-five", claim="C10", anchor="top",
                  camera={"scaleFrom": 1.0, "scaleTo": 1.0,
                          "txFrom": 0.0, "txTo": 0.0}),
        "S52": CHART("AreaCompare", "S52", "PAID $20.67, BOOKED $35",
                     "Gold Reserve Act 1934",
                     lambda s, dur: {
                         "before": {"label": "PAID 1933",
                                    "value": 20.67,
                                    "valueText": "$20.67",
                                    "claim": "C10"},
                         "after": {"label": "BOOKED 1934",
                                   "value": 35,
                                   "valueText": "$35",
                                   "claim": "C10"},
                         "reveal": [0.1, min(3.0, dur)], "out": dur}),
        # S53 plate lower-third, clear of Roosevelt eyes/mouth
        # (faces prop gates it at build).
        # NC value plate covered the portrait face in
        # layout (EVENT-OVERLAP); lower-zone statement
        # plate bound to the spoken figure instead.
        "S53": PC("S53", "$2.8 BILLION", "PAPER PROFIT", "E22_069", "two", claim="C10", focal={"x":0.485,"y":0.42}, camera={"scaleFrom":1.0,"scaleTo":1.04,"txFrom":0.0,"txTo":0.0}),
        "S54": DP("S54", "EXCHANGE STABILIZATION FUND",
                  "E22_069", "Exchange",
                  band_none="section 10 crop shown whole; the $2,000,000,000 line closes the crop, measurer lines fragment, no band derived"),
        # Apr 1933 surrender -> 31 Jan 1934 $35: nine months,
        # not the two calendar years the axis used to claim.
        "S55": timeline("S55", "1933 SURRENDER, 1934 $35",
                        "Treasury history",
                        {"from": "1933-04", "to": "1934-02"},
                        [{"from": "1933-04", "to": "1934-01",
                          "label": "PAID AT THE OLD PRICE",
                          "cue": "E22_072",
                          "anchor": "paid at the old price"},
                         {"from": "1934-01", "to": "1934-02",
                          "label": "PROFITED — THE NEW ONE",
                          "cue": "E22_073",
                          "anchor": "profited at the new one"}]),
        "S56": PF("S56", "THE HOLDER COLLECTS", "E22_075", "holds"),
        # Ch8 Audit question (S57-S62, cues 78-86)
        "S57": PF("S57", "IS IT ACTUALLY THERE?", "E22_078", "actually",
                  camera={"scaleFrom": 1.0, "scaleTo": 1.0,
                          "txFrom": 0.0, "txTo": 0.0}),
        "S58": DP("S58", "ANNUAL AUDIT · SEALED COMPARTMENTS",
                  "E22_080", "Inspector",
                  passage=[15, 17]),  # all 42 compartments lines
        # DocPage pan envelope impossible (LimitError 2026-12-18);
        # PhotoCard inset, written downgrade.
        "S59": PC("S59", "1974", "3 OF 13 COMPARTMENTS",
                  "E22_082", "three", claim="C11", anchor="top",
                  camera={"scaleFrom": 1.0, "scaleTo": 1.0,
                          "txFrom": 0.0, "txTo": 0.0}),
        # S60 plate clear of face (faces prop gates it).
        "S60": PC("S60", "2017", "SECRETARY INSIDE",
                  "E22_082", "Secretary"),
        "S61": KS("S61", "NO FULL INDEPENDENT COUNT",
                  [("NO FULL INDEPENDENT COUNT", "E22_083", "full")]),
        "S62": PC("S62", "UNKNOWN MEANS UNKNOWN", None,
                  "E22_086", "Unknown"),
        # Ch9 Ledger close / Next (S63-S67, cues 87-96 + hold)
        "S63": PF("S63", "WHO PAID? $20.67", "E22_088", "paid"),
        "S64": PC("S64", "WHO PROFITED?", "THE TREASURY",
                  "E22_090", "profited"),
        # F4 (gate4): FY2026 figure, not "every year" on
        # screen; narration "a year" residual recorded.
        "S65": KS("S65", "FY2026 INTEREST: $1.05T",
                  [("FY2026 INTEREST: $1.05T",
                    "E22_093", "interest")]),
        "S66": DP("S66", "WATCH THE LEDGER", "E22_095", "watch",
                  band_none="1973 statute crop shown whole; measurer lines fragment on the marginalia page, no band derived"),
        "S67": lambda s, e: {"template": "EndCard", "asset": None,
                             "props": {"card": {
                                 "kicker": "NEXT", "title": "FORT KNOX",
                                 "reveal": [0.1, 0.5],
                                 "out": round(e - s, 3)}}},
    }


def _c(n):
    return (f"E22_{n:03d}", None, None)


def _t(n, idx):
    return (f"E22_{n:03d}", "tok", idx)


# DESIGN: each shot's first segment start = shot start;
# consecutive shots tile the cue timeline with no gaps.
# Token splits: S10/S11/S12/S13 buildings+gold in c13 (defect
# 104: S9 map holds all of c12), S14 Germany
# in c13, S34 seam at c43 'dollar', S49 at c65 'paid',
# S51 at c66 'and', S54 at c69 'and', S60 at c82 'and'
# (Treasury Secretary). S67 covers cue 96 + EndCard hold.
DESIGN = [
    ("S1", [_c(1)]), ("S2", [_c(2)]), ("S3", [_c(3), _c(4)]),
    ("S4", [_c(5)]), ("S5", [_c(6), _c(7)]),
    ("S6", [_c(8), _c(9)]), ("S7", [_c(10)]), ("S8", [_c(11)]),
    ("S9", [_c(12)]), ("S10", [_t(13, 0)]), ("S11", [_t(13, 6)]),
    ("S12", [_t(13, 10)]), ("S14", [_t(13, 17), _t(14, 0)]),
    ("S15", [_t(14, 3)]),
    ("S16", [_c(15), _c(16)]), ("S17", [_c(17), _c(18), _c(19), _c(20)]),
    ("S18", [_c(21)]), ("S19", [_c(22)]),
    ("S20", [_c(23), _c(24)]), ("S21", [_c(25)]), ("S22", [_c(26)]),
    ("S23", [_c(27), _c(28), _c(29)]), ("S24", [_c(30)]),
    ("S25", [_c(31)]), ("S26", [_c(32)]), ("S27", [_c(33)]),
    ("S28", [_c(34)]), ("S29", [_c(35)]), ("S30", [_c(36)]),
    ("S31", [_c(37), _c(38), _c(39)]), ("S32", [_c(40), _c(41)]),
    ("S33", [_c(42), _t(43, 0)]), ("S34", [_t(43, 10), _c(44)]),
    # Seam chapter beat: S34 holds over c44's opening words
    # to "the" (223.05) so the measured breath after the
    # 221.28 split is 1.77s (director gate 1.4-1.8s); the
    # split reads as the Ch5 chapter card, never a splice.
    # (fix10: 0.7s inserted seam silence + P2 r7 pushed the
    # old token-7 "out" boundary to 224.17 = 2.89s breath,
    # preflight FAIL; token 4 restores the chapter beat.)
    ("S35", [_t(44, 4), _c(45)]), ("S36", [_c(46), _c(47)]),
    ("S37", [_c(48)]), ("S38", [_c(49)]), ("S39", [_c(50)]),
    ("S40", [_c(51), _c(52)]), ("S41", [_c(53)]),
    ("S42", [_c(54), _c(55)]), ("S43", [_c(56), _c(57)]),
    ("S44", [_c(58)]), ("S45", [_c(59)]),
    ("S46", [_c(60), _c(61)]), ("S47", [_c(62), _c(63)]),
    ("S48", [_c(64), _t(65, 0)]), ("S49", [_t(65, 12)]),
    ("S50", [_t(66, 0)]), ("S51", [_t(66, 14)]),
    ("S52", [_c(67), _c(68)]), ("S53", [_c(69)]),
    ("S54", [_c(70), _c(71)]),
    ("S55", [_c(72), _c(73), _t(74, 0)]),
    ("S56", [_t(74, 3), _c(75), _c(76), _c(77)]),
    ("S57", [_c(78), _c(79)]), ("S58", [_c(80), _c(81)]),
    ("S59", [_t(82, 0)]), ("S60", [_t(82, 33)]),
    ("S61", [_c(83), _c(84)]), ("S62", [_c(85), _c(86)]),
    ("S63", [_c(87), _c(88), _c(89)]), ("S64", [_c(90), _c(91)]),
    ("S65", [_c(92), _c(93)]), ("S66", [_c(94), _c(95), _c(96)]),
    ("S67", []),  # silent EndCard hold
]
