#!/usr/bin/env python3
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
E=Path.home()/"workspace/blueprint-error-work/e03-silver-bridge"; ST=E/"stage2"; IMG=E/"img"
shots=json.load(open(ST/"shotlist.json"))["shots"]
font=ImageFont.load_default(size=22); small=ImageFont.load_default(size=17)
cols=6; cw,ch=480,360
rows=(len(shots)+cols-1)//cols
sheet=Image.new("RGB",(cols*cw,rows*ch),(11,25,44)); d=ImageDraw.Draw(sheet)
for i,sh in enumerate(shots):
    x,y=(i%cols)*cw,(i//cols)*ch
    aid=sh.get("asset_id")
    if aid and (IMG/aid).exists():
        im=Image.open(IMG/aid).convert("RGB"); im.thumbnail((cw-16,ch-92))
        sheet.paste(im,(x+8,y+8))
    else:
        d.rectangle([x+8,y+8,x+cw-8,y+ch-84],fill=(24,44,72),outline=(245,158,11))
        d.text((x+20,y+120),sh["template"],fill=(248,250,252),font=font)
    cap=""
    pr=sh.get("props",{})
    for k in ("caption","label","title","card","statement","quote"):
        v=pr.get(k)
        if isinstance(v,dict) and v.get("text"): cap=v["text"]; break
        if isinstance(v,dict) and v.get("title"): cap=v["title"]; break
    d.text((x+10,y+ch-78),f"{sh['shot_id']} {sh['template']}",fill=(245,158,11),font=small)
    d.text((x+10,y+ch-52),cap[:52],fill=(248,250,252),font=small)
    d.text((x+10,y+ch-28),(sh.get("line") or "")[:58],fill=(180,195,215),font=small)
out=ST/"contact-sheet-rebuild.jpg"; sheet.save(out,quality=82)
print(out,sheet.size)
