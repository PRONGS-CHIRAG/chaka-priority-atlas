"""Assemble VO sections into one timeline -> vo/voice.wav, cues.json (sections, words, caption chunks), out/chaka_demo.srt"""
import json, re, wave, difflib
import numpy as np
from pathlib import Path
HERE = Path(__file__).parent
S = json.load(open(HERE / "script.json"))
INTRO, OUTRO, SR = 2.0, 4.2, 48000

def words_of(d):
    out = []
    for seg in d["words"]:
        toks = seg["text"].split()
        L = sum(len(t) + 1 for t in toks); t0, span, acc = seg["start"], seg["end"] - seg["start"], 0
        for t in toks:
            a = t0 + span * acc / L; acc += len(t) + 1; b = t0 + span * acc / L
            out.append({"w": t, "s": a, "e": b})
    return out

norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())

def chunk_caption(words, maxw=8, maxc=46):
    """split caption words into display chunks: break after punctuation or when too long"""
    chunks, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        txt = " ".join(words[j] for j in cur)
        end_punct = re.search(r"[.!?:]$", w) and len(cur) > 1
        soft = re.search(r"[,;]$", w) and len(cur) >= 3
        nxt = len(txt) + 1 + len(words[i + 1]) if i + 1 < len(words) else 0
        glue = i + 1 < len(words) and words[i + 1].lower().strip(".,") in ("million", "billion", "hectares", "percent")
        if (end_punct or soft or len(cur) >= maxw or nxt > maxc) and not (glue and len(cur) < maxw + 2):
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    # merge 1-word orphans into previous chunk
    out = []
    for c in chunks:
        if out and len(c) == 1 and len(out[-1]) <= maxw and not re.search(r"[.!?:]$", words[out[-1][-1]]): out[-1] += c
        else: out.append(c)
    return out

t, secs, allw, caps, mix = INTRO, [], [], [], []
for sec in S["sections"]:
    d = json.load(open(HERE / "vo" / f"{sec['id']}.json"))
    w = wave.open(str(HERE / "vo" / f"{sec['id']}.wav")); a = np.frombuffer(w.readframes(w.getnframes()), np.int16)
    mix.append((t, a))
    sw = words_of(d)
    for x in sw: x["s"] += t; x["e"] += t
    capw = sec["cap"].split()
    sm = difflib.SequenceMatcher(None, [norm(x["w"]) for x in sw], [norm(c) for c in capw], autojunk=False)
    cap_t = [None] * len(capw); cap_e = [None] * len(capw)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size): cap_t[blk.b + k] = sw[blk.a + k]["s"]; cap_e[blk.b + k] = sw[blk.a + k]["e"]
    for op, i1, i2, j1, j2 in sm.get_opcodes():   # replaced spans (numbers): spread over the spoken span
        if op in ("replace", "insert") and j2 > j1:
            s0 = sw[i1]["s"] if i1 < len(sw) else sw[-1]["e"]; e0 = sw[i2 - 1]["e"] if i2 > i1 else s0 + 0.3
            for k in range(j1, j2):
                cap_t[k] = s0 + (e0 - s0) * (k - j1) / (j2 - j1); cap_e[k] = s0 + (e0 - s0) * (k - j1 + 1) / (j2 - j1)
    for k in range(len(capw)):
        if cap_t[k] is None: cap_t[k] = cap_e[k - 1] if k else sw[0]["s"]; cap_e[k] = cap_t[k] + 0.2
    cw = [{"w": capw[k], "s": round(cap_t[k], 3), "e": round(cap_e[k], 3)} for k in range(len(capw))]
    for c in chunk_caption(capw):
        caps.append({"sec": sec["id"], "s": cw[c[0]]["s"], "e": cw[c[-1]]["e"], "words": [cw[k] for k in c]})
    end_speech = t + d["words"][-1]["end"]
    secs.append({"id": sec["id"], "start": round(t, 3), "end": round(end_speech, 3)})
    allw += [{"w": x["w"], "s": round(x["s"], 3), "e": round(x["e"], 3)} for x in sw]
    t = end_speech + 0.15 + sec["gap_after"]
T = round(secs[-1]["end"] + OUTRO, 2)
# caption chunk display windows: hold until next chunk starts (max +0.6 s after last word), min 0.7 s
for i, c in enumerate(caps):
    nxt = caps[i + 1]["s"] - 0.08 if i + 1 < len(caps) else T
    c["show"] = round(c["s"] - 0.08, 3); c["hide"] = round(min(nxt - 0.02, max(c["e"] + 0.6, c["s"] + 0.7)), 3)
n = int(T * SR) + SR; buf = np.zeros(n, np.float32)
for t0, a in mix: i = int(t0 * SR); buf[i:i + len(a)] += a.astype(np.float32)
with wave.open(str(HERE / "vo" / "voice.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.clip(buf[:int(T * SR)], -32768, 32767).astype(np.int16).tobytes())
json.dump({"T": T, "intro": INTRO, "sections": secs, "words": allw, "captions": caps}, open(HERE / "cues.json", "w"), indent=1)
(HERE / "out").mkdir(exist_ok=True)
ts = lambda x: f"{int(x//3600):02d}:{int(x%3600//60):02d}:{int(x%60):02d},{int(round((x%1)*1000)):03d}".replace(",1000", ",999")
with open(HERE / "out" / "chaka_demo.srt", "w") as f:
    for i, c in enumerate(caps, 1): f.write(f"{i}\n{ts(c['show'])} --> {ts(c['hide'])}\n{' '.join(w['w'] for w in c['words'])}\n\n")
print("T =", T); [print(f"  {s['id']:10s} {s['start']:7.2f} -> {s['end']:7.2f}") for s in secs]
print(len(caps), "caption chunks; longest:", max(len(' '.join(w['w'] for w in c['words'])) for c in caps))
for c in caps[:8]: print("   ", c["show"], c["hide"], " ".join(w["w"] for w in c["words"]))
