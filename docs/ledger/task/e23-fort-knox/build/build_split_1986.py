#!/usr/bin/env python3
"""Own graphic: 1986 audited split. 97% of Mint-held gold audited
and sealed (Thorson OIG-CA-11-007); about 92% of all government
gold audited as of 30 Sep 1986 (OIG-87-42); FRB NY gold considered
unaudited, not in the audited share (OIG-87-42)."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FS = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
NAVY = (24, 38, 64); CREAM = (250, 247, 240); GOLD = (245, 183, 49)
INK = (18, 18, 18); GREY = (90, 90, 90); TRACK = (224, 220, 208)

def render(out: Path):
    # 2400x1080 canvas: wider than 16:9 so the DocPage
    # pull-out end state fills >=85%W (layout floor); content
    # centred at x+240, same size as the 1920 design.
    im = Image.new("RGB", (2400, 1080), CREAM)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 2400, 26], fill=NAVY)
    d.text((330, 60), "CONTINUING AUDITS OF GOVERNMENT GOLD",
           font=ImageFont.truetype(FB, 34), fill=NAVY)
    d.text((330, 118), "Audited share by 30 September 1986",
           font=ImageFont.truetype(FS, 64), fill=INK)
    d.line([(330, 212), (2070, 212)], fill=NAVY, width=4)
    rows = [
        ("97%", "of Mint-held gold", "audited and sealed", 0.97),
        ("92%", "of all government gold", "audited", 0.92),
    ]
    y = 280
    for pct, label, sub, frac in rows:
        d.text((330, y), pct, font=ImageFont.truetype(FB, 110), fill=NAVY)
        d.text((670, y + 18), label, font=ImageFont.truetype(FB, 52), fill=INK)
        d.text((670, y + 84), sub, font=ImageFont.truetype(FR, 40), fill=GREY)
        d.rectangle([330, y + 170, 2070, y + 216], fill=TRACK)
        d.rectangle([330, y + 170, 330 + int(1740 * frac), y + 216], fill=GOLD)
        y += 300
    d.rectangle([330, y + 10, 2070, y + 110], fill=NAVY)
    d.text((358, y + 34), "FRB New York gold: not in the audited share",
           font=ImageFont.truetype(FB, 44), fill=(255, 255, 255))
    d.text((330, 1006), "Sources: Treasury OIG-87-42; Thorson testimony OIG-CA-11-007",
           font=ImageFont.truetype(FR, 30), fill=GREY)
    im.save(out, quality=92)

if __name__ == "__main__":
    import sys
    render(Path(sys.argv[1]))
    print("wrote", sys.argv[1])
