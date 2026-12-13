# Episode 20 — Volcker Shock: shot spec. ~82 shots, every asset
# used once. NumberCards count and land on the spoken figure;
# anchors carry the claim id. DocPage caption is the document's
# own name only. Portraits are PhotoCards with name+role.
import json
from pathlib import Path

import build_shotlist as _bs  # noqa: F401

_HERE = Path(__file__).resolve().parent
_FOCALS = json.loads((_HERE / "focals.json").read_text()) \
    if (_HERE / "focals.json").exists() else {}
PAGE_FOCAL = {"x": 0.50, "y": 0.40}


def focal_for(asset):
    return _FOCALS.get(asset, PAGE_FOCAL)


def build_spec(H):
    W_at, W_end = H.W_at, H.W_end

    def KSW(asset, cues, zone="center"):
        def f(s, e):
            r = H.ks_words2(cues, asset, s, e, zone=zone)
            r["props"]["focal"] = focal_for(asset)
            return r
        return f

    def KSEG(asset, cue, i0, i1, zone="center"):
        def f(s, e):
            r = H.ks_words_seg([(cue, i0, i1)], asset, s, e, zone=zone)
            r["props"]["focal"] = focal_for(asset)
            return r
        return f

    def NC2(asset, value, decimals, label, claim, anchor_spec,
            prefix="", unit=""):
        def f(s, e):
            anchors = []
            for spec in anchor_spec:
                cue, tok, kind, val = spec[:4]
                after = spec[4] if len(spec) > 4 else -1
                dt = spec[5] if len(spec) > 5 else 0.0
                at = (W_at(cue, tok, s, after) if kind == "at"
                      else W_end(cue, tok, s, after))
                anchors.append({"at": round(at + dt, 3), "value": val})
            r = H.nc(asset, value, decimals, label, anchors, s, e,
                     prefix=prefix, unit=unit, template="NumberCard2")
            r["props"]["value"]["claim"] = claim
            r["props"]["focal"] = focal_for(asset)
            return r
        return f

    def PC(asset, title, subline, out_trim=0.0):
        def f(s, e):
            r = H.pc(asset, title, subline, s, e, title_at=0.05)
            if out_trim:
                r["props"]["card"]["out"] = round(e - s - out_trim, 3)
            r["props"]["focal"] = focal_for(asset)
            return r
        return f

    def QC(text, attribution):
        def f(s, e):
            dur = e - s
            return {"template": "QuoteCard", "asset": None,
                    "props": {
                        "quote": {"text": text, "reveal": [0.05, 0.35],
                                  "out": round(dur, 3)},
                        "attribution": {"text": attribution,
                                        "reveal": [0.2, 0.4],
                                        "out": round(dur, 3)}}}
        return f

    def DP(asset, caption, zoom=1.7):
        def f(s, e):
            dur = e - s
            hold = max(2.4, len(caption.split()) / 2.5) + 0.3
            half = round(1 / (2 * zoom), 4)
            return {"template": "DocPage", "asset": asset,
                    "props": {
                        "camera_move": "push-in",
                        "band_none": "contact sheet as document evidence; narration quotes no line from this page",
                        "caption": {"text": caption,
                                    "reveal": [round(dur - hold - 0.8, 3),
                                               round(dur - hold, 3)],
                                    "out": round(dur, 3)},
                        "focus": {"x0": round(0.5 - half, 4),
                                  "y0": round(0.5 - half, 4),
                                  "x1": round(0.5 + half, 4),
                                  "y1": round(0.5 + half, 4)}}}
        return f


    return {
        "S1": KSW("oil-tanker", ['E21_001', 'E21_002']),
        "S2": KSW("cable-paper", ['E21_003', 'E21_004']),
        "S3": PC("jeddah-old", 'DECEMBER 1974', 'THE JEDDAH CABLE'),
        "S4": KSW("stake-today", ['E21_006', 'E21_007']),
        "S5": KSW("ledger-book", ['E21_008', 'E21_009']),
        "S6": KSW("river-dollars", ['E21_010']),
        "S7": KSW("driver-ledger", ['E21_011']),
        "S8": KSW("imports-port", ['E21_012']),
        "S9": KSW("securities-paper", ['E21_013', 'E21_014']),
        "S10": KSW("washington", ['E21_015']),
        "S11": QC('"suspend temporarily the convertibility of the dollar into gold"', 'PRESIDENT NIXON · 15 AUGUST 1971'),
        "S12": PC("gold-bars", 'TEMPORARY', 'BECAME PERMANENT'),
        "S13": KSW("transfer-price", ['E21_019']),
        "S14": NC2("congress-capitol", 2.2, 1, 'EMERGENCY AID TO ISRAEL · DOLLARS', "C03", [('E21_020', 'asked', 'at', 0), ('E21_020', 'billion', 'end', 2.2)], prefix='$', unit='B'),
        "S15": NC2("gas-pump-70s", 11.65, 2, 'OIL PRICE · JANUARY 1974 · FROM $2.90', "C03", [('E21_021', 'from', 'at', 2.90), ('E21_021', 'sixty-five', 'end', 11.65)], prefix='$'),
        "S16": KSW("embargo-line", ['E21_022', 'E21_023']),
        "S17": KSW("system-gears", ['E21_024']),
        "S18": NC2("import-country", 6, 0, 'US OIL IMPORTS · BARRELS A DAY', "C05", [('E21_025', 'America', 'at', 0), ('E21_025', 'million', 'end', 6)], unit='M'),
        "S19": NC2("cia-building", 95, 0, 'PRODUCER OIL REVENUES 1974 · DOLLARS', "C04", [('E21_026', 'estimated', 'at', 0), ('E21_026', 'billion', 'end', 95)], prefix='$', unit='B'),
        "S20": KSW("riyadh", ['E21_027', 'E21_028']),
        "S21": KSW("treasury-building", ['E21_029']),
        "S22": KSW("telegram", ['E21_030']),
        "S23": PC("handshake-saudi", '15 JULY 1974', 'NIXON WITH KING FAISAL · RIASA PALACE'),
        "S24": PC("commission-doc", 'SEPTEMBER 1978', 'SIXTEEN PROJECT AGREEMENTS'),
        "S25": KSW("confidential-file", ['E21_033', 'E21_034']),
        "S26": KSW("separate-papers", ['E21_035']),
        "S27": KSW("saudi-desert-oil", ['E21_036']),
        "S28": PC("yamani", 'AHMED ZAKI YAMANI', 'SAUDI PETROLEUM MINISTER'),
        "S29": PC("auction-room", 'DECEMBER 1974', 'THE OPERATING PROTOCOL'),
        "S30": KSW("fed-building", ['E21_039']),
        "S31": PC("banks-firms", 'THE EURODOLLAR MARKET', 'DEPOSITS, THEN LOANS'),
        "S32": KSW("currency-exchange", ['E21_042']),
        "S33": KSW("bank-lending", ['E21_043']),
        "S34": KSW("commission-table", ['E21_044']),
        "S35": KSW("pricing-barrel", ['E21_045']),
        "S36": KSW("empty-archive", ['E21_046', 'E21_047']),
        "S37": KSW("treasury-gain", ['E21_048']),
        "S38": KSW("eurodollar-city", ['E21_049']),
        "S39": KSW("food-shop", ['E21_050']),
        "S40": NC2("inflation-shop", 12.3, 1, 'US CONSUMER PRICES · DECEMBER 1974 · YEAR', "C11", [('E21_051', 'By', 'at', 0), ('E21_051', 'three', 'end', 12.3)], unit='%'),
        "S41": KSW("pump-driver", ['E21_052']),
        "S42": KSW("driver-car", ['E21_053']),
        "S43": KSW("incentive-table", ['E21_054', 'E21_055']),
        "S44": KSW("treasury-buyer", ['E21_056']),
        "S45": KSW("saudi-gain", ['E21_057']),
        "S46": KSW("quiet-cost", ['E21_058', 'E21_059']),
        "S47": KSW("phone-posts", ['E21_060', 'E21_061']),
        "S48": NC2("nixon-portrait", 50, 0, 'CLAIMED TREATY TERM · YEARS · NEVER PRODUCED', "C13", [('E21_062', 'fifty-year', 'at', 0), ('E21_062', 'produced,', 'end', 50)]),
        "S49": KSW("commission-doc2", ['E21_063']),
        "S50": KSW("investment-bond", ['E21_064']),
        "S51": KSW("secrecy-safe", ['E21_065']),
        "S52": KSW("three-dials", ['E21_066']),
        "S53": PC("nibble-one", 'SEPARATE MECHANISMS', 'SEPARATE DATES, SEPARATE PAPERS'),
        "S54": PC("custody-vault", 'THE SECRECY', 'WAS REAL'),
        "S55": KSW("foia-paper", ['E21_070']),
        "S56": NC2("river-dollars2", 116.8, 1, 'SAUDI TREASURY HOLDINGS · MARCH 2016', "C10", [('E21_071', 'out:', 'at', 0), ('E21_071', 'billion', 'end', 116.8)], prefix='$', unit='B'),
        "S57": KSW("surplus-vault", ['E21_072']),
        "S58": KSW("ledger-settle2", ['E21_073', 'E21_074']),
        "S59": NC2("gas-pump2", 11.65, 2, 'BARREL PRICE PAID · JANUARY 1974', "C03", [('E21_075', 'at', 'at', 2.90), ('E21_075', 'sixty-five', 'end', 11.65)], prefix='$'),
        "S60": NC2("food-shop2", 12.3, 1, 'HOUSEHOLD PRICES · RISE IN A YEAR', "C11", [('E21_076', 'The', 'at', 0), ('E21_076', 'three', 'end', 12.3)], unit='%'),
        "S61": KSW("import-country2", ['E21_077']),
        "S62": NC2("riyadh2", 14, 0, 'SAUDI RECEIPTS RISE 1974 · DOLLARS', "C04", [('E21_078', 'gained?', 'at', 0), ('E21_079', 'billion', 'end', 14)], prefix='$', unit='B'),
        "S63": NC2("treasury-building2", 3, 0, 'TREASURY SECURITIES · SIX MONTHS', "C08", [('E21_080', 'found', 'at', 2), ('E21_080', 'billion', 'end', 3)], prefix='$', unit='B'),
        "S64": NC2("banks-firms2", 800, 0, 'JOINT COMMISSION CONTRACTS · DOLLARS', "C07", [('E21_081', 'under', 'at', 0), ('E21_081', 'million', 'end', 800)], prefix='$', unit='M'),
        "S65": KSW("quiet-cost2", ['E21_082', 'E21_083']),
        "S66": NC2("reserve-share", 56, 0, 'DOLLAR SHARE OF RESERVES · 2025 · FROM 64%', "C01", [('E21_084', 'fallen', 'at', 64), ('E21_084', 'percent', 'end', 56, 1)], unit='%'),
        "S67": NC2("auction-room2", 88, 0, 'FX TRANSACTIONS WITH DOLLAR · 2022', "C02", [('E21_084', 'yet', 'at', 0), ('E21_084', 'eighty-eight', 'end', 88)], unit='%'),
        "S68": KSW("stake-today2", ['E21_085', 'E21_086', 'E21_087']),
        "S69": KSW("three-dials2", ['E21_088']),
        "S70": KSW("pricing-barrel2", ['E21_089']),
        "S71": KSW("reserves-insurance", ['E21_090']),
        "S72": KSW("investment-bond2", ['E21_091']),
        "S73": KSW("separate-papers2", ['E21_092']),
        "S74": QC('"Pricing is a convention. Reserves are insurance."', 'THREE DIFFERENT THINGS'),
        "S75": KSW("nibble-one2", ['E21_096']),
        "S76": KSW("phone-posts2", ['E21_097']),
        "S77": PC("web-incentives", 'A WEB OF INCENTIVES', 'BUILT IN A CRISIS'),
        "S78": KSW("fray-rope", ['E21_100', 'E21_101']),
        "S79": KSW("gold-next", ['E21_102']),
        "S80": PC("gold-next2", 'GOLD REVALUATION', 'NEXT EPISODE'),
        "S81": lambda s, e: {"template": "EndCard", "props": {
            "card": {"kicker": "NEXT", "title": "GOLD REVALUATION",
                     "subline": "Another American fight over the value of money.",
                     "reveal": [0.05, 0.16], "out": round(e - s, 3)}}},
    }


def _c(n):
    return (f"E21_{n:03d}", None, None)


def _t(n, idx):
    return (f"E21_{n:03d}", "tok", idx)


DESIGN = [
    ("S1", [_c(1), _c(2)]), ("S2", [_c(3), _c(4)]), ("S3", [_c(5)]),
    ("S4", [_c(6), _c(7)]), ("S5", [_c(8), _c(9)]), ("S6", [_c(10)]),
    ("S7", [_c(11)]), ("S8", [_c(12)]), ("S9", [_c(13), _c(14)]),
    ("S10", [_c(15)]), ("S11", [_c(16)]), ("S12", [_c(17), _c(18)]),
    ("S13", [_c(19)]), ("S14", [_c(20)]), ("S15", [_c(21)]),
    ("S16", [_c(22), _c(23)]), ("S17", [_c(24)]), ("S18", [_c(25)]),
    ("S19", [_c(26)]), ("S20", [_c(27), _c(28)]), ("S21", [_c(29)]),
    ("S22", [_c(30)]), ("S23", [_c(31)]), ("S24", [_c(32)]),
    ("S25", [_c(33), _c(34)]), ("S26", [_c(35)]), ("S27", [_c(36)]),
    ("S28", [_c(37)]), ("S29", [_c(38)]), ("S30", [_c(39)]),
    ("S31", [_c(40), _c(41)]), ("S32", [_c(42)]), ("S33", [_c(43)]),
    ("S34", [_c(44)]), ("S35", [_c(45)]), ("S36", [_c(46), _c(47)]),
    ("S37", [_c(48)]), ("S38", [_c(49)]), ("S39", [_c(50)]),
    ("S40", [_c(51)]), ("S41", [_c(52)]), ("S42", [_c(53)]),
    ("S43", [_c(54), _c(55)]), ("S44", [_c(56)]), ("S45", [_c(57)]),
    ("S46", [_c(58), _c(59)]), ("S47", [_c(60), _c(61)]),
    ("S48", [_c(62)]), ("S49", [_c(63)]), ("S50", [_c(64)]),
    ("S51", [_c(65)]), ("S52", [_c(66)]), ("S53", [_c(67), _c(68)]),
    ("S54", [_c(69)]), ("S55", [_c(70)]), ("S56", [_c(71)]),
    ("S57", [_c(72)]), ("S58", [_c(73), _c(74)]), ("S59", [_c(75)]),
    ("S60", [_c(76)]), ("S61", [_c(77)]), ("S62", [_c(78), _c(79)]),
    ("S63", [_c(80)]), ("S64", [_c(81)]), ("S65", [_c(82), _c(83)]),
    ("S66", [_t(84, 0)]), ("S67", [_t(84, 23)]), ("S68", [_c(85), _c(86), _c(87)]),
    ("S69", [_c(88)]), ("S70", [_c(89)]), ("S71", [_c(90)]),
    ("S72", [_c(91)]), ("S73", [_c(92)]),
    ("S74", [_c(93), _c(94), _c(95)]), ("S75", [_c(96)]),
    ("S76", [_c(97)]), ("S77", [_c(98), _c(99)]),
    ("S78", [_c(100), _c(101)]), ("S79", [_c(102)]),
    ("S80", [_c(103)]), ("S81", []),
]
