"""Chaka demo mix: Gradium VO (vo/voice.wav) + Mixkit "Driving Ambition" (spliced on the bar grid, ducked under the voice)
+ a few Mixkit SFX placed by measured peak on the picture's own click times (out/tl.json) -> out/mix.wav at -14 LUFS / TP -1.3.
python3 audio.py
"""
import json, re, subprocess, shutil
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent
FF = shutil.which("ffmpeg")
SR = 48000
MUSIC = HERE.parent / "audio/mixkit-32-driving-ambition.mp3"
SFX = HERE.parent / "sfx"
cues = json.load(open(HERE / "cues.json")); T = cues["T"]
tl = json.load(open(HERE / "out/tl.json")); TL, CLICKS = tl["TL"], tl["CLICKS"]


def load(path, sr=SR):
    raw = subprocess.run([FF, "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


n = int(T * SR)
voice = np.zeros(n, np.float32); v = load(HERE / "vo/voice.wav"); voice[:min(n, len(v))] = v[:n]

# ---- music: hit (song 37.66 s) on the logo drop; splice back 19 bars so a second lift lands on "Open an area"
song = load(MUSIC)
BPM = 99.4; BAR = 4 * 60 / BPM
HIT_SONG, DROP = 37.66, TL["drop"]
O = HIT_SONG - DROP                     # song time at film 0
Y = HIT_SONG - 2 * BAR                  # re-entry point: 2 bars before the hit
X = Y + 19 * BAR                        # leave point (same beat phase)
F1 = X - O                              # film time of the splice
xf = int(0.08 * SR)
music = np.zeros(n, np.float32)
a = song[int(O * SR):int(X * SR) + xf]
music[:len(a)] += a
fo = np.cos(np.linspace(0, np.pi / 2, xf)) ** 2; fi = np.sin(np.linspace(0, np.pi / 2, xf)) ** 2
s1 = int(F1 * SR); music[s1:s1 + xf] *= fo[:len(music[s1:s1 + xf])]; music[s1 + xf:] = 0
b = song[int(Y * SR):]
seg = b[:n - s1]; seg = seg.copy(); seg[:xf] *= fi
music[s1:s1 + len(seg)] += seg
print(f"music: song starts at {O:.2f}s, splice film {F1:.2f}s (song {X:.2f} -> {Y:.2f}), second hit at film {F1 + 2 * BAR:.2f}s")

# ---- ducking: envelope from the voice, music -9 dB under speech, attack 60 ms, release 400 ms
win = int(0.03 * SR)
env = np.sqrt(np.convolve(voice ** 2, np.ones(win) / win, mode="same"))
gate = (env > 0.01).astype(np.float32)
duck = np.zeros_like(gate); g = 0.0
att, rel = 1 - np.exp(-1 / (0.06 * SR)), 1 - np.exp(-1 / (0.40 * SR))
step = 64
for i in range(0, n, step):
    target = gate[i:i + step].max()
    g += (target - g) * (1 - (1 - (att if target > g else rel)) ** step)
    duck[i:i + step] = g
music_gain = 10 ** (-9.0 * duck / 20)
mlevel = 0.55
music *= mlevel * music_gain
# fade in 0..1.2 s, fade out over the last 3 s
music[:int(1.2 * SR)] *= np.linspace(0, 1, int(1.2 * SR))
fl = int(3.0 * SR); music[-fl:] *= np.linspace(1, 0, fl) ** 1.5

# ---- SFX by measured peak
sfx = np.zeros(n, np.float32)
def place(name, t, gain):
    s = load(SFX / name)
    pk = int(np.argmax(np.abs(s)))
    st = int(t * SR) - pk
    s = s * gain
    tail = min(len(s), int(0.6 * SR)); s[-tail // 3:] *= np.linspace(1, 0, len(s[-tail // 3:]))
    a0, b0 = max(0, st), min(n, st + len(s))
    if b0 > a0: sfx[a0:b0] += s[a0 - st:b0 - st]

for c in CLICKS: place("mixkit-1125.mp3", c + 0.02, 0.22)
place("mixkit-w1490.mp3", DROP - 0.02, 0.16)           # chips converge into the logo
place("mixkit-w1490.mp3", TL["bIn"] + 0.25, 0.10)     # browser rises in
place("mixkit-w1490.mp3", TL["toDetail"] + 0.2, 0.07) # page slide
place("mixkit-w1490.mp3", TL["toDash"] + 0.2, 0.07)
for k in ("eco", "soc", "fin"): place("mixkit-1117.mp3", TL[k] + 0.05, 0.12)
place("mixkit-2364.mp3", TL["counts"] - 0.3, 0.10)    # pin drop

mix = voice * 1.0 + music + sfx
pre = HERE / "out/mix_pre.wav"
import wave
with wave.open(str(pre), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())

# ---- two-pass loudnorm to -14 LUFS, TP -1.3
r = subprocess.run([FF, "-hide_banner", "-i", str(pre), "-af", "loudnorm=I=-14:TP=-1.3:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
m = json.loads(r[r.rfind("{"):r.rfind("}") + 1])
af = (f"loudnorm=I=-14:TP=-1.3:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
      f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000")
subprocess.run([FF, "-v", "error", "-y", "-i", str(pre), "-af", af, "-ac", "2", "-ar", "48000", str(HERE / "out/mix.wav")], check=True)
r2 = subprocess.run([FF, "-hide_banner", "-i", str(HERE / "out/mix.wav"), "-af", "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
m2 = json.loads(r2[r2.rfind("{"):r2.rfind("}") + 1])
gain = -14.0 - float(m2["input_i"])
if abs(gain) > 0.15 and float(m2["input_tp"]) + gain < -1.3:
    tmp = HERE / "out/mix_tmp.wav"; (HERE / "out/mix.wav").rename(tmp)
    subprocess.run([FF, "-v", "error", "-y", "-i", str(tmp), "-af", f"volume={gain:.2f}dB", str(HERE / "out/mix.wav")], check=True); tmp.unlink()
    r2 = subprocess.run([FF, "-hide_banner", "-i", str(HERE / "out/mix.wav"), "-af", "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    m2 = json.loads(r2[r2.rfind("{"):r2.rfind("}") + 1])
print(f"mix -> out/mix.wav  integrated {m2['input_i']} LUFS, true peak {m2['input_tp']} dBTP")
