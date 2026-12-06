"""Chaka demo renderer (from the motion-design render template).
python3 render.py probe t1 t2 ...        -> probe/sheet.png
python3 render.py draft                  -> 30 fps, 1 sample, 3 parallel chunks -> out/draft_video.mp4 (960 wide)
python3 render.py full                   -> 30 fps, SUB subframes on a 180deg shutter, 3 parallel chunks -> out/chaka_demo_video.mp4
python3 render.py chunk <mode> <a> <b>   -> (internal) render frames [a, b)
python3 render.py pops [file]            -> single-frame pop scan
Files are served to Chromium by page.route from this folder; no HTTP server needed.
"""
import asyncio, json, os, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from playwright.async_api import async_playwright

HERE = Path(__file__).parent
FF = shutil.which("ffmpeg")
NAME, PORT = "chaka_demo", 8791
URL = f"http://film.local/{NAME}.html"  # served from this folder by request interception (no server)
MIME = {".html": "text/html", ".json": "application/json", ".png": "image/png", ".jpg": "image/jpeg", ".woff2": "font/woff2", ".svg": "image/svg+xml"}
FPS, SUB, SHUTTER = 30, 3, 0.5
T = json.load(open(HERE / "cues.json"))["T"]
CHUNKS = 3
ARGS = ["--autoplay-policy=no-user-gesture-required", "--font-render-hinting=none", "--force-color-profile=srgb", "--disable-checker-imaging"]


async def open_page(p):
    b = await p.chromium.launch(args=ARGS)
    pg = await b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append("console: " + m.text) if m.type in ("error", "warning") else None)
    async def serve(route):
        rel = route.request.url.split("film.local/", 1)[1].split("?")[0]
        f = (HERE / rel).resolve()
        if HERE.resolve() not in f.parents or not f.is_file(): return await route.fulfill(status=404, body="")
        await route.fulfill(status=200, body=f.read_bytes(), content_type=MIME.get(f.suffix, "application/octet-stream"))
    await pg.route("http://film.local/**", serve)
    await pg.goto(URL)
    await pg.wait_for_function("window.ready === true", timeout=180000)
    await pg.evaluate("document.fonts.ready")
    await pg.add_style_tag(content="*,*::before,*::after{transition:none!important;caret-color:transparent!important} #hud{display:none!important}")
    await pg.evaluate("document.getAnimations().forEach(a => a.pause())")
    return b, pg, errs


async def shot(pg, t, path, fmt="png"):
    await pg.evaluate(f"window.seek({t})")
    await pg.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    el = await pg.query_selector("#stage")
    await el.screenshot(path=str(path), type=fmt, **({"quality": 94} if fmt == "jpeg" else {}))


async def probe(times):
    out = HERE / "probe"; shutil.rmtree(out, ignore_errors=True); out.mkdir()
    async with async_playwright() as p:
        b, pg, errs = await open_page(p)
        for i, t in enumerate(times): await shot(pg, t, out / f"p_{i:02d}.png")
        await b.close()
    if errs: print("PAGE ERRORS:", errs[:8])
    cols = 3 if len(times) > 4 else 2
    subprocess.run([FF, "-v", "error", "-y", "-i", str(out / "p_%02d.png"), "-vf", f"scale=640:-1,tile={cols}x{-(-len(times)//cols)}:padding=6:color=white",
                    "-frames:v", "1", str(out / "sheet.png")], check=True)
    print("probe ->", out / "sheet.png")


async def chunk(mode, a, b):
    sub = HERE / ("sub_" + mode); sub.mkdir(exist_ok=True)
    nsub = SUB if mode == "full" else 1
    offs = [(j - (nsub - 1) / 2) * SHUTTER / (FPS * nsub) for j in range(nsub)] if nsub > 1 else [0.0]
    async with async_playwright() as p:
        bro, pg, errs = await open_page(p)
        for i in range(a, b):
            for j, o in enumerate(offs):
                t = min(T - 1e-3, max(0.0, i / FPS + o))
                await shot(pg, t, sub / f"f_{i:05d}_{j}.jpg", "jpeg")
            if (i - a) % 150 == 0: print(f"[{mode} {a}-{b}] frame {i}", flush=True)
        await bro.close()
    if errs: print("PAGE ERRORS:", errs[:8], flush=True)


def run_parallel(mode):
    n = int(round(T * FPS)); sub = HERE / ("sub_" + mode); shutil.rmtree(sub, ignore_errors=True); sub.mkdir()
    cuts = [round(n * k / CHUNKS) for k in range(CHUNKS + 1)]
    procs = [subprocess.Popen([sys.executable, __file__, "chunk", mode, str(cuts[k]), str(cuts[k + 1])]) for k in range(CHUNKS)]
    for pr in procs: pr.wait()
    if any(pr.returncode for pr in procs): raise SystemExit("chunk failed")
    encode(mode)


def encode_full(): encode("full")


def encode(mode):
    n = int(round(T * FPS)); sub = HERE / ("sub_" + mode)
    nsub = SUB if mode == "full" else 1
    got = len(list(sub.glob("f_*.jpg")))
    assert got == n * nsub, f"frame count {got} != {n * nsub}"
    # list files in order for ffmpeg concat (image2 pattern can't do two indices)
    lst = sub / "list.txt"
    with open(lst, "w") as f:
        for i in range(n):
            for j in range(nsub): f.write(f"file 'f_{i:05d}_{j}.jpg'\nduration {1 / (FPS * nsub):.8f}\n")
    (HERE / "out").mkdir(exist_ok=True)
    if mode == "full":
        vf = f"tmix=frames={nsub},select='eq(mod(n\\,{nsub})\\,{nsub - 1})',setpts=N/{FPS}/TB,scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p"
        outp = HERE / f"out/{NAME}_video.mp4"
        subprocess.run([FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf", vf, "-r", str(FPS), "-frames:v", str(n),
                        "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(outp)], check=True)
    else:
        outp = HERE / "out/draft_video.mp4"
        subprocess.run([FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf", "scale=960:-2,format=yuv420p", "-r", str(FPS), "-frames:v", str(n),
                        "-c:v", "libx264", "-crf", "23", "-preset", "veryfast", str(outp)], check=True)
    cnt = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(outp)], capture_output=True, text=True).stdout.strip()
    print(mode, "->", outp, "frames", cnt, "expected", n)


def partial(ranges):
    """re-render frame ranges (seconds) into sub_full, balanced over CHUNKS processes, then re-encode"""
    n = int(round(T * FPS))
    frames = sorted({i for a, b in ranges for i in range(max(0, int(a * FPS)), min(n, int(b * FPS) + 1))})
    spans, s = [], frames[0]
    for prev, f in zip(frames, frames[1:] + [None]):
        if f != prev + 1: spans.append((s, prev + 1)); s = f
    # split long spans so the load balances
    total = len(frames); target = total // CHUNKS + 1; pieces = []
    for a, b in spans:
        while b - a > target: pieces.append((a, a + target)); a += target
        pieces.append((a, b))
    groups = [[] for _ in range(CHUNKS)]
    for sp in sorted(pieces, key=lambda x: -(x[1] - x[0])): min(groups, key=lambda g: sum(b - a for a, b in g)).append(sp)
    procs = [subprocess.Popen([sys.executable, __file__, "chunks", "full", json.dumps(g)]) for g in groups if g]
    for pr in procs: pr.wait()
    if any(pr.returncode for pr in procs): raise SystemExit("partial chunk failed")
    print("re-rendered", total, "frames in", len(pieces), "pieces"); encode("full")


async def chunks(mode, spans):
    for a, b in spans: await chunk(mode, a, b)


def pops(path):
    raw = subprocess.run([FF, "-v", "quiet", "-i", str(path), "-vf", "scale=180:180,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 180, 180).astype(np.float32)
    d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    hits = [(i + 1, round((i + 1) / FPS, 2), round(float(d[i]), 2)) for i in range(1, len(d) - 1) if d[i] > 3 * max(d[i - 1], d[i + 1], .3) and d[i] > 2]
    print("pops:", len(hits)); [print("  frame", *h) for h in hits]
    fl = [(n, round(n / FPS, 2)) for n in range(1, len(fr) - 1) if min(d[n - 1], d[n]) > 2 and np.abs(fr[n + 1] - fr[n - 1]).mean() < .35 * min(d[n - 1], d[n])]
    print("one-frame flashes:", len(fl)); [print("  frame", *f) for f in fl]


async def dump_tl():
    async with async_playwright() as p:
        b, pg, errs = await open_page(p)
        tl = await pg.evaluate("JSON.stringify({TL, CLICKS})")
        await b.close()
    (HERE / "out").mkdir(exist_ok=True); open(HERE / "out/tl.json", "w").write(tl); print("tl ->", HERE / "out/tl.json")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "probe": asyncio.run(probe([float(x) for x in sys.argv[2:]]))
    elif cmd == "chunk": asyncio.run(chunk(sys.argv[2], int(sys.argv[3]), int(sys.argv[4])))
    elif cmd in ("draft", "full"): run_parallel(cmd)
    elif cmd == "tl": asyncio.run(dump_tl())
    elif cmd == "partial": partial([tuple(map(float, r.split("-"))) for r in sys.argv[2:]])
    elif cmd == "chunks": asyncio.run(chunks(sys.argv[2], json.loads(sys.argv[3])))
    elif cmd == "encode": encode_full()
    elif cmd == "pops": pops(sys.argv[2] if len(sys.argv) > 2 else HERE / f"out/{NAME}_video.mp4")
