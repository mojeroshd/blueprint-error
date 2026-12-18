#!/usr/bin/env python3
"""E22 MapShot base maps (S9/S42/S43), own rendering from
Natural Earth 1:50m Admin-0 countries (public domain,
https://www.naturalearthdata.com/about/terms-of-use/).
Input: runtime/e22-pool/maps/ne_50m_admin_0_countries.geojson
sha256 3e458fc036ad0a66411f2c1e6cac49c5d7bfb81cb1123bc513b22511a2b7fdeb
(fetched 2026-12-18 from nvkelso/natural-earth-vector master).
Outputs 1920x1080 PNG+JPG beside the geojson; prints the
normalized path points for build/spec.py MAP() calls.
S42/S43 carry no text in the base (the MapShot label plate
carries words); S9 is a 1.2 s shot where a label plate
cannot hold D6, so its place labels + larger dots are baked
in (defect 4 fix, film d05453aa). The template path carries
the route; gold dots baked at the named places so pins
read even under the moving camera.
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path.home() / "workspace/studio-work/runtime/e22-pool/maps"
W, H, SS = 1920, 1080, 2
OCEAN = (18, 16, 12)
LAND = (52, 46, 36)
LAND_EDGE = (122, 106, 76)
HOME = (74, 64, 46)        # subject country, slightly lifted
HIGHLIGHT = (176, 138, 62)  # gold
DOT = (232, 197, 110)

feats = json.loads((ROOT / "ne_50m_admin_0_countries.geojson")
                   .read_text())["features"]


def rings(geom):
    if geom["type"] == "Polygon":
        yield geom["coordinates"][0]
    elif geom["type"] == "MultiPolygon":
        for poly in geom["coordinates"]:
            yield poly[0]


def area(geom):
    pts = [p for r in rings(geom) for p in r]
    if not pts:
        return 0
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (max(xs) - min(xs)) * (max(ys) - min(ys))


# draw large first so enclaves/small states paint over neighbours
feats.sort(key=lambda f: -area(f["geometry"]))


def render(name, proj, view, home=(), highlight=(), dots=(),
           labels=None, dot_r=9):
    """proj(lon,lat)->(x,y) plane coords; view=(x0,y0,x1,y1)
    plane box fitted into the frame (letterbox = ocean)."""
    x0, y0, x1, y1 = view
    scale = min(W / (x1 - x0), H / (y1 - y0))
    ox = (W - (x1 - x0) * scale) / 2
    oy = (H - (y1 - y0) * scale) / 2

    def px(lon, lat):
        x, y = proj(lon, lat)
        return ((ox + (x - x0) * scale) * SS,
                (oy + (y1 - y) * scale) * SS)

    img = Image.new("RGB", (W * SS, H * SS), OCEAN)
    d = ImageDraw.Draw(img)
    for f in feats:
        admin = f["properties"].get("ADMIN")
        if admin == "Antarctica":
            continue
        fill = (HIGHLIGHT if admin in highlight else
                HOME if admin in home else LAND)
        for ring in rings(f["geometry"]):
            pts = []
            for lon, lat in ring:
                q = px(lon, lat)
                # decimate sub-3px steps: 50m rings are far
                # denser than the frame; outline joins on the
                # raw ring are the render bottleneck.
                if not pts or abs(q[0] - pts[-1][0]) + \
                        abs(q[1] - pts[-1][1]) > 3 * SS:
                    pts.append(q)
            if len(pts) >= 3:
                xs = [q[0] for q in pts]
                ys = [q[1] for q in pts]
                if max(xs) < 0 or min(xs) > W * SS or \
                        max(ys) < 0 or min(ys) > H * SS:
                    continue
                d.polygon(pts, fill=fill)
                d.line(pts + [pts[0]], fill=LAND_EDGE, width=SS)
    for lon, lat in dots.values():
        cx, cy = px(lon, lat)
        r = dot_r * SS
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=DOT,
                  outline=(20, 16, 8), width=2 * SS)
    # Baked place labels (S9): cream bold text on a dark
    # plate beside each dot, sized to read in a 1.2 s shot
    # at phone size. labels: key -> (text, dx, dy, anchor)
    # in final-frame px relative to the dot.
    if labels:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
            46 * SS)
        for key, (text, dx, dy, anchor) in labels.items():
            cx, cy = px(*dots[key])
            x, y = cx + dx * SS, cy + dy * SS
            box = d.textbbox((x, y), text, font=font,
                             anchor=anchor)
            pad = 12 * SS
            d.rounded_rectangle(
                [box[0] - pad, box[1] - pad,
                 box[2] + pad, box[3] + pad],
                radius=8 * SS, fill=(13, 11, 8),
                outline=(201, 170, 115), width=2 * SS)
            d.text((x, y), text, font=font, anchor=anchor,
                   fill=(245, 238, 220))
    img = img.resize((W, H), Image.LANCZOS)
    img.save(ROOT / f"{name}.png")
    img.save(ROOT / f"{name}.jpg", quality=92)
    pts = {}
    for label, (lon, lat) in dots.items() if isinstance(dots, dict) else []:
        cx, cy = px(lon, lat)
        pts[label] = [round(cx / SS / W, 4), round(cy / SS / H, 4)]
    print(name, pts)
    return pts


def equi(coslat):
    return lambda lon, lat: (lon * coslat, lat)


def miller(lon, lat):
    lat = max(-82.0, min(82.0, lat))
    return (lon, math.degrees(1.25 * math.log(
        math.tan(math.pi / 4 + 0.4 * math.radians(lat)))))


# S9 USA gold locations: Fort Knox already named in S8;
# S9 line names West Point, Denver, FRBNY (+ Mint stock).
render("map-usa-gold-locations", equi(math.cos(math.radians(37))),
       (-125.5 * math.cos(math.radians(37)), 23.0,
        -65.5 * math.cos(math.radians(37)), 50.5),
       home=("United States of America",),
       dots={"west_point": (-73.95, 41.39),
             "denver": (-104.99, 39.74),
             "new_york": (-74.01, 40.71),
             "fort_knox": (-85.96, 37.88)},
       dot_r=16,
       labels={"west_point": ("WEST POINT", -28, -34, "rm"),
               "new_york": ("NEW YORK", -28, 40, "rm"),
               "denver": ("DENVER", 0, -40, "mb"),
               "fort_knox": ("FORT KNOX", 0, 40, "mt")})

# S42 five revaluation cases (FEDS Notes 2025, C09):
# Germany, Italy, Lebanon, South Africa, Curacao and
# Saint Martin (one case, two islands).
render("map-world-five-countries", miller,
       (-172, miller(0, -56)[1], 188, miller(0, 76)[1]),
       highlight=("Germany", "Italy", "Lebanon",
                  "South Africa", "Curaçao", "Saint Martin"),
       dots={"germany": (10.4, 51.1), "italy": (12.8, 42.8),
             "lebanon": (35.9, 33.9), "south_africa": (24.7, -29.0),
             "curacao": (-69.0, 12.2), "saint_martin": (-63.05, 18.07)},
       dot_r=13,
       # Defect 36: all five cases named on the map; the
       # fifth (Curacao and Saint Martin) is not narrated.
       labels={"germany": ("GERMANY", -28, -14, "rm"),
               "italy": ("ITALY", -28, 44, "rm"),
               "lebanon": ("LEBANON", 28, -30, "lm"),
               "south_africa": ("SOUTH AFRICA", 0, 42, "mt"),
               "saint_martin": ("CURACAO + SAINT MARTIN",
                                28, 64, "lm")})

# S43 Europe: Germany <0.5%, Italy ~1% of economy (C09).
render("map-europe-germany-italy", equi(math.cos(math.radians(47))),
       (-22 * math.cos(math.radians(47)), 33.5,
        42 * math.cos(math.radians(47)), 58.5),
       highlight=("Germany", "Italy"),
       dots={"germany": (10.4, 51.1), "italy": (12.8, 42.8)})
