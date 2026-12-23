#!/usr/bin/env python3
"""E26 shotlist builder: spec.py DESIGN + cues + ASR word onsets -> shotlist.json.
Mirrors E24 shot shapes (NumberCard2/KineticStatement/PhotoCard/PhotoFull/
DocPage/BarChart/EndCard)."""
import importlib.util, json, pathlib, re
ROOT = pathlib.Path.home() / "workspace/studio-work/kit-wt-e26"
P = ROOT / "docs/ledger/task/e26-marshall-plan"
cues = {c["id"]: c for c in json.load(open(ROOT/"runtime/e26/scenes/cues.json"))["spans"]}
words = json.load(open(ROOT/"runtime/e26/voice/asr-words.json"))["words"]
pool = json.load(open(P/"pool.json"))["assets"]
assign = json.load(open(P/"build/pool-asset-assignment.json"))

def norm(s): return re.sub(r"[^a-z0-9]", "", s.lower())
def word_onset(cue, token, after_idx=-1):
    c = cues[cue]; lo, hi = c["span_start"], c["span_end"]
    cand = [w for w in words if lo - 0.3 <= w["start"] < hi + 0.3]
    hits = [w for w in cand if norm(token) in [norm(t) for t in w["word"].split()]]
    if hits:
        idx = after_idx if -len(hits) <= after_idx < len(hits) else -1
        return hits[idx]["start"]
    # fallback: proportional position in cue text
    toks = [norm(t) for t in c["text"].split()]
    if norm(token) in toks:
        frac = toks.index(norm(token)) / max(len(toks), 1)
        return lo + frac * (hi - lo)
    return lo

class H:
    @staticmethod
    def W_at(cue, token, start, after_idx=-1):
        return round(word_onset(cue, token, after_idx) - start, 3)
    @staticmethod
    def pc(asset, title, subline, s, e, title_at=0.1):
        dur = round(e - s, 3)
        return {"template": "PhotoCard", "asset": asset,
                "props": {"card": {"title": title, "subline": subline,
                                   "reveal": [title_at, round(min(dur, title_at + 0.7), 3)],
                                   "out": dur}}}
    @staticmethod
    def ks_groups(text, groups, asset, s, e, zone="lower"):
        dur = round(e - s, 3)
        gs = [{"text": g[0], "at": round(max(0.05, word_onset(g[1], g[2]) - s), 3)}
              for g in groups]
        return {"template": "KineticStatement", "asset": asset,
                "props": {"statement": {"text": text, "groups": gs, "zone": zone,
                                        "reveal": [0.05, 0.9], "out": dur}}}
    @staticmethod
    def chart(tpl, asset, props, title, source, s, e):
        dur = round(e - s, 3)
        props = dict(props)
        props["source"] = source
        props["title"] = {"text": title, "reveal": [0.1, 0.4], "out": dur}
        return {"template": tpl, "asset": asset, "props": props}

spec = importlib.util.spec_from_file_location("spec", P/"build/spec.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
builders = mod.build_spec(H)
TOTAL = json.load(open(ROOT/"runtime/e26/voice/master-record.json"))["master_s"]; ENDCARD = 6.5
starts = []
prev_cues = []
for sid, segs in mod.DESIGN:
    if not segs:
        starts.append(TOTAL); continue
    cue, kind, word = segs[0]
    # Tiling: shots start at cue span_start; a word-split
    # second segment of the same cue starts at its word.
    if kind == "word" and cue in prev_cues:
        starts.append(round(word_onset(cue, word), 3))
    else:
        starts.append(cues[cue]["span_start"])
    prev_cues = [c[0] for c in segs]
starts[0] = 0.0
shots = []
for i, (sid, segs) in enumerate(mod.DESIGN):
    s = starts[i]
    e = starts[i + 1] if i + 1 < len(starts) else TOTAL + ENDCARD
    if sid == "S85": e = TOTAL + ENDCARD
    r = builders[sid](s, e)
    props = r.get("props", {})
    # DocPage extras -> props (E24 shape: band_none in props, docAspect)
    if "props_extra_band_none" in r:
        props["band_none"] = r.pop("props_extra_band_none")
    if "props_extra_passage" in r:
        props["passage"] = r.pop("props_extra_passage")
    shot = {"shot_id": f"E26_{i+1:02d}", "start": round(s, 3), "end": round(e, 3),
            "duration_s": round(e - s, 3),
            "narration": ({"cue_ids": [c[0] for c in segs]} if len(segs) != 1
                          else {"cue_id": segs[0][0]}),
            "template": r["template"], "props": props}
    aid = assign.get(sid)
    if aid:
        shot["asset_id"] = aid
        shot["asset"] = {"file": pool[aid]["file"]}
        if pool[aid].get("credit") and "Chart" not in r["template"]:
            shot["credit"] = pool[aid]["credit"]
    if r["template"] == "DocPage" and aid:
        px = json.load(open(P/"pool-full.json"))["assets"][aid]["px"]
        props["docAspect"] = round(px[0]/px[1], 4)
    if r.get("transition_in"): shot["transition_in"] = r["transition_in"]
    shots.append(shot)
out = {"episode": "E26", "fps": 30,
       "timing_status": "from ASR cues",
       "shots": shots}
(P/"shotlist.json").write_text(json.dumps(out, indent=1) + "\n")
import collections
print(len(shots), collections.Counter(s["template"] for s in shots))
print("assets", len({s.get('asset_id') for s in shots if s.get('asset_id')}))
for s in shots: print(s["shot_id"], s["start"], s["end"], s["template"], s.get("asset_id"))
