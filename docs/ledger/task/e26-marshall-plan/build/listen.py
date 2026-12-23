#!/usr/bin/env python3
"""Two independent listenings per part: Groq whisper-large-v3 (word ts)
+ Gemini gemini-3.8-flash transcription. Keys from env, never printed."""
import base64, json, os, pathlib, subprocess, sys, urllib.request, uuid
ROOT = pathlib.Path.home()/"workspace/studio-work/kit-wt-e26/runtime/e26"
V = ROOT / "voice"

def groq(wav, out):
    mp3 = wav.with_suffix(".asr.mp3")
    subprocess.run(["ffmpeg","-y","-v","error","-i",str(wav),"-ac","1","-ar","16000","-b:a","64k",str(mp3)],check=True)
    boundary = uuid.uuid4().hex
    body = b""
    for name,val in [("model","whisper-large-v3"),("response_format","verbose_json"),
                     ("timestamp_granularities[]","word"),("language","en")]:
        body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{val}\r\n".encode()
    body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{mp3.name}\"\r\n"
             "Content-Type: audio/mpeg\r\n\r\n").encode() + mp3.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request("https://api.groq.com/openai/v1/audio/transcriptions", data=body,
        headers={"Authorization":"Bearer "+os.environ["GROQ_API_KEY"],
                 "Content-Type":f"multipart/form-data; boundary={boundary}","User-Agent":"kit-builder/e23"})
    data = urllib.request.urlopen(req, timeout=300).read()
    out.write_bytes(data)
    d = json.loads(data)
    print(out.name, "words", len(d.get("words",[])), "dur", d.get("duration"))
    return mp3

def gemini(mp3, out):
    payload = {"contents":[{"parts":[
        {"text":"Transcribe this narration audio exactly, word for word. Then on a new line write FLAGGED: followed by any garbled, missing, or mispronounced words you heard, or NONE."},
        {"inline_data":{"mime_type":"audio/mpeg","data":base64.b64encode(mp3.read_bytes()).decode()}}]}]}
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent",
        data=json.dumps(payload).encode(),
        headers={"x-goog-api-key":os.environ["GEMINI_API_KEY"],"Content-Type":"application/json","User-Agent":"kit-builder/e23"})
    d = json.load(urllib.request.urlopen(req, timeout=300))
    text = d["candidates"][0]["content"]["parts"][0]["text"]
    out.write_text(text)
    print(out.name, len(text), "chars; tail:", text.strip()[-120:].replace("\n"," "))

for part in (1,2):
    wav = V/"candidates"/f"P{part}-main.wav"
    mp3 = groq(wav, V/f"asr-p{part}.json")
    gemini(mp3, V/f"gem-p{part}.txt")
