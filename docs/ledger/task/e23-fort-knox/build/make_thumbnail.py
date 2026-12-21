#!/usr/bin/env python3
"""Interim E23 thumbnail (1280x720) typeset over the real Fort Knox
postcard asset. The Google Flow Nano Banana pass (packaging.md prompt)
is still owed before publication (live browser); this image is the
comparison-station thumbnail until that pass replaces it."""
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
from pathlib import Path
SRC = Path.home()/"workspace/studio-work/runtime/e23/assets/fort-knox-vault-postcard.jpg"
OUT = Path(__file__).resolve().parents[1]/"publication/thumbnail.jpg"
im = Image.open(SRC).convert("RGB")
# crop to 16:9 favouring building right, text left
# Full-bleed 16:9 crop inside the postcard art (no cream border,
# no black pillarbar): art spans roughly x 1.5%-97%, y 4%-96%.
w0,h0 = im.size
im = im.crop((int(w0*0.02),int(h0*0.045),int(w0*0.965),int(h0*0.955)))
w,h = im.size; tw = int(h*16/9)
if tw <= w:
    x0 = max(0, min(w-tw, int(w*0.10)))
    im = im.crop((x0,0,x0+tw,h))
else:
    th = int(w*9/16); y0 = max(0, min(h-th, int(h*0.16)))
    im = im.crop((0,y0,w,y0+th))
im = im.resize((1280,720))
im = ImageEnhance.Color(im).enhance(0.85)
# left dark gradient
ov = Image.new("L",(1280,720),0); d=ImageDraw.Draw(ov)
for x in range(1280):
    d.line([(x,0),(x,720)], fill=int(215*max(0,1-x/900)))
black = Image.new("RGB",(1280,720),(8,10,14))
im = Image.composite(black, im, ov)
d = ImageDraw.Draw(im)
FB="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def text(xy,s,size,fill):
    f=ImageFont.truetype(FB,size)
    d.text(xy,s,font=f,fill=fill,stroke_width=max(3,size//28),stroke_fill=(0,0,0))
    return d.textbbox(xy,s,font=f)
# plate
f=ImageFont.truetype(FB,44); bb=d.textbbox((0,0),"FORT KNOX",font=f)
d.rectangle([48,52,48+(bb[2]-bb[0])+36,52+72],fill=(245,183,49))
d.text((66,64),"FORT KNOX",font=f,fill=(10,10,10))
text((48,168),"SEALED,",118,(255,255,255))
text((48,300),"NOT",118,(245,183,49))
text((48,432),"COUNTED",118,(255,255,255))
text((52,592),"THE YEARLY AUDIT, IN THE DOCUMENTS",34,(255,255,255))
OUT.parent.mkdir(parents=True,exist_ok=True)
im.save(OUT,quality=90)
print(OUT, im.size)
