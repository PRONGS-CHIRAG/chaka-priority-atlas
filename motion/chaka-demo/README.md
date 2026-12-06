# Chaka — product demo film

Rebuild, in order (from this folder):
1. `python3 vo.py` — Gradium TTS per section (needs `GRADIUM_API_KEY` in `.env`, gitignored). Voice: Warren.
2. `python3 assemble.py` — VO timeline → `vo/voice.wav`, `cues.json`, `out/chaka_demo.srt`.
3. `python3 render.py probe 10 40 80` — stills; `render.py draft` — 30 fps preview; `render.py full` — final picture.
4. `python3 render.py tl && python3 audio.py` — music + ducking + SFX → `out/mix.wav` (−14 LUFS).
5. Mux (see INDEX / final command in the session).

Script lives in `script.json` (spoken text + caption text). Change a line → steps 1–5, no code edits.
Facts and sources: `facts.md`. UI states captured from the local app with Playwright into `brand/screenshots/`.
Preview: open `chaka_demo.html` through any static server; Space = play, ←/→ = frame, R = replay, `?t=` deep link.
