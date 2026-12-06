# Motion films — index

| Film | Final file | Length | Notes / what to reuse |
|---|---|---|---|
| chaka-demo | `chaka-demo/out/chaka_demo_final.mp4` (+ `chaka_demo.srt`) | 2:19, 16:9 1080p30 | Product demo with Gradium VO (Warren) + burned captions. Reuse: `vo.py` (Gradium NDJSON → word timings), `assemble.py` (VO timeline → cues.json + caption chunks + SRT, spoken↔caption alignment for numbers), browser-frame camera over real 2× Playwright screenshots (`pageXform`, cursor keys, highlight rings), coded ranking re-sort matched to the real panel, slider overlays, Ethiopia dot map from the real admin0 GeoJSON, `render.py` serving files via `page.route` (no HTTP server) with 3 parallel chunks. |

Shared libraries: `audio/` (Mixkit music: 32 Driving Ambition, 99.4 BPM, hit 37.66 s), `sfx/` (Mixkit 1125 click, 1117 tick, 2364 pop, 1490 whoosh), `fonts/` (Geist VF).
