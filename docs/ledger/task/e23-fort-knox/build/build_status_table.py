#!/usr/bin/env python3
"""Own-graphic Treasury status-report table (1920x1080), identical
rows for S10 and S72. All location lines incl. the FRB display and
coin lines (1,993 + 73,452 + 377 = 75,822 oz; the remaining 1 oz is
whole-ounce rounding of the exact 261,498,926.241 total, footnoted).
Data: Treasury Fiscal Data status report, record date 30 Nov 2026
(packet research/sources/excerpt-fisc.txt)."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

ROWS = [
    ("Fort Knox, KY", "Mint · Deep Storage · Gold Bullion", "147,341,858", "$6.221B", True),
    ("West Point, NY", "Mint · Deep Storage · Gold Bullion", "54,067,331", "$2.283B", False),
    ("Denver, CO", "Mint · Deep Storage · Gold Bullion", "43,853,707", "$1.852B", False),
    ("FRB NY Vault", "Federal Reserve Bank · Gold Bullion", "13,376,988", "$0.565B", False),
    ("Mint working stock", "Mint · Working Stock · Gold Coins", "2,783,219", "$0.118B", False),
    ("FRB Display", "Federal Reserve Bank · Gold Bullion", "1,993", "$84,162", False),
    ("FRB NY Vault", "Federal Reserve Bank · Gold Coins", "73,452", "$3,101,308", False),
    ("FRB Display", "Federal Reserve Bank · Gold Coins", "377", "$15,936", False),
]
assert sum(int(r[2].replace(",", "")) for r in ROWS) == 261_498_925

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FS = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
NAVY = (24, 38, 64); CREAM = (250, 247, 240); GOLD = (245, 183, 49)
INK = (18, 18, 18); GREY = (90, 90, 90); BAND = (238, 240, 246)

def render(out: Path):
    im = Image.new("RGB", (1920, 1080), CREAM)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1920, 26], fill=NAVY)
    d.text((90, 52), "U.S. DEPARTMENT OF THE TREASURY", font=ImageFont.truetype(FB, 34), fill=NAVY)
    d.text((90, 98), "Fiscal Data", font=ImageFont.truetype(FR, 30), fill=GREY)
    d.line([(90, 150), (1830, 150)], fill=NAVY, width=4)
    d.text((90, 172), "Status Report of U.S. Government Gold Reserve",
           font=ImageFont.truetype(FS, 58), fill=INK)
    d.text((90, 248), "Record date: 30 November 2026", font=ImageFont.truetype(FR, 34), fill=GREY)
    y = 318
    d.rectangle([90, y, 1830, y + 58], fill=NAVY)
    hf = ImageFont.truetype(FB, 32)
    d.text((118, y + 12), "LOCATION", font=hf, fill=(255, 255, 255))
    d.text((1010, y + 12), "FINE TROY OUNCES", font=hf, fill=(255, 255, 255))
    d.text((1490, y + 12), "BOOK VALUE", font=hf, fill=(255, 255, 255))
    y += 58
    nf = ImageFont.truetype(FB, 37); sf = ImageFont.truetype(FR, 25)
    of = ImageFont.truetype(FR, 40); vf = ImageFont.truetype(FB, 40)
    for i, (name, sub, oz, val, hot) in enumerate(ROWS):
        h = 72
        if hot:
            d.rectangle([90, y, 1830, y + h], fill=(252, 231, 160))
        elif i % 2 == 1:
            d.rectangle([90, y, 1830, y + h], fill=BAND)
        d.text((118, y + 3), name, font=nf, fill=INK)
        d.text((118, y + 43), sub, font=sf, fill=GREY)
        d.text((1010, y + 14), oz, font=of, fill=INK)
        d.text((1490, y + 14), val, font=vf, fill=INK)
        y += h
    d.rectangle([90, y, 1830, y + 76], fill=NAVY)
    tf = ImageFont.truetype(FB, 44)
    d.text((118, y + 14), "TOTAL", font=tf, fill=(255, 255, 255))
    d.text((1010, y + 14), "261,498,926", font=tf, fill=(255, 255, 255))
    d.text((1490, y + 14), "$11.041B", font=tf, fill=GOLD)
    y += 76
    d.text((90, y + 14),
           "Rows rounded to whole ounces; exact total 261,498,926.241 oz. "
           "Own graphic from the published dataset.",
           font=ImageFont.truetype(FR, 27), fill=GREY)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=92)
    print(out, im.size)

if __name__ == "__main__":
    assets = Path.home() / "workspace/studio-work/runtime/e23/scenes-v2/assets"
    render(assets / "status-report-s3-full-table.jpg")
    render(assets / "status-report-s6-locations.jpg")
