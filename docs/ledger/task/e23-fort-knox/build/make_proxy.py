#!/usr/bin/env python3
"""480p review proxy + lineage (SOUL S2 proxy exception).
Usage: make_proxy.py FINAL_FILM OUT_DIR
Writes proxy-480p.mp4, halves if >25MB, proxy-lineage.json with
source/proxy sha256+duration and exact half offset ranges."""
import hashlib, json, subprocess, sys
from pathlib import Path

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dur(p):
    return float(subprocess.run(["ffprobe","-v","error","-show_entries",
        "format=duration","-of","csv=p=0",str(p)],
        check=True,capture_output=True,text=True).stdout)

src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
proxy = out/"proxy-480p.mp4"
subprocess.run(["ffmpeg","-y","-v","error","-i",str(src),
    "-vf","scale=854:480","-c:v","libx264","-crf","28","-preset","medium",
    "-c:a","aac","-b:a","96k",str(proxy)],check=True)
rec={"source":{"file":src.name,"sha256":sha(src),"duration_s":dur(src)},
     "proxy":{"file":proxy.name,"sha256":sha(proxy),"duration_s":dur(proxy),
              "bytes":proxy.stat().st_size},"halves":[]}
if proxy.stat().st_size > 25_000_000:
    half = dur(proxy)/2
    for i,(start,end) in enumerate([(0,half),(half,dur(proxy))],1):
        h=out/f"proxy-480p-half{i}.mp4"
        subprocess.run(["ffmpeg","-y","-v","error","-ss",str(start),"-to",str(end),
            "-i",str(proxy),"-c","copy",str(h)],check=True)
        rec["halves"].append({"file":h.name,"sha256":sha(h),
            "duration_s":dur(h),"offset_start_s":start,"offset_end_s":end})
(out/"proxy-lineage.json").write_text(json.dumps(rec,indent=1)+"\n")
print(json.dumps(rec,indent=1))
