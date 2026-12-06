"""Generate voiceover per section with Gradium TTS (JSON/NDJSON mode -> pcm + text timestamps).
python3 vo.py [section_id ...] [--speed -0.6]"""
import json, os, sys, base64, wave, urllib.request
from pathlib import Path
HERE = Path(__file__).parent
env = dict(l.strip().split("=", 1) for l in open(HERE / ".env") if "=" in l)
KEY = os.environ.get("GRADIUM_API_KEY") or env["GRADIUM_API_KEY"]
S = json.load(open(HERE / "script.json"))
args = sys.argv[1:]; speed = 0.0
if "--speed" in args: i = args.index("--speed"); speed = float(args[i + 1]); del args[i:i + 2]
want = set(args)
(HERE / "vo").mkdir(exist_ok=True)
for sec in S["sections"]:
    if want and sec["id"] not in want: continue
    body = {"text": sec["say"], "voice_id": S["voice_id"], "output_format": "pcm", "only_audio": False,
            "json_config": {"padding_bonus": sec.get("speed", speed), "rewrite_rules": "en"}}
    req = urllib.request.Request("https://api.gradium.ai/api/speech/tts", data=json.dumps(body).encode(),
                                 headers={"x-api-key": KEY, "Content-Type": "application/json", "User-Agent": "claude-code-mcp-client/1.0"})
    pcm, words, sr = bytearray(), [], 48000
    with urllib.request.urlopen(req, timeout=180) as r:
        for line in r:
            line = line.strip()
            if not line: continue
            m = json.loads(line)
            if m["type"] == "ready": sr = m.get("sample_rate", sr)
            elif m["type"] == "audio": pcm += base64.b64decode(m["audio"])
            elif m["type"] == "text": words.append({"text": m["text"], "start": m["start_s"], "end": m["stop_s"]})
            elif m["type"] == "error": raise SystemExit(f"{sec['id']}: {m}")
    with wave.open(str(HERE / "vo" / f"{sec['id']}.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(bytes(pcm))
    json.dump({"sr": sr, "dur": len(pcm) / 2 / sr, "words": words}, open(HERE / "vo" / f"{sec['id']}.json", "w"), indent=1)
    print(f"{sec['id']:10s} {len(pcm)/2/sr:6.2f}s  {len(words)} segs  first={words[:3]}", flush=True)
