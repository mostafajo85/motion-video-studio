"""Draws all frames in parallel. Usage: python3 engine/render.py <project_dir>
If it stops halfway, run it again: finished frames of the same scene.html are kept."""
import hashlib
import math
import multiprocessing as mp
import os
import time
from playwright.sync_api import sync_playwright
from common import FPS, H, W, launch, load, project_dir


def work(a):
    p, frames = a
    with sync_playwright() as pw:
        br = launch(pw)
        page = br.new_page(viewport={"width": W, "height": H})
        page.goto((p / "scene.html").as_uri(), wait_until="load")
        page.evaluate("READY")
        page.evaluate("Promise.all(['TitleFont','CaptionFont'].map(f => document.fonts.load('700 60px ' + f, 'سلام')))")
        for f in frames:
            page.evaluate(f"renderAt({f / FPS:.5f})")
            tmp = p / "frames" / f".{f:05d}.jpg"
            page.screenshot(path=str(tmp), type="jpeg", quality=92)
            os.replace(tmp, p / "frames" / f"{f:05d}.jpg")
        br.close()


if __name__ == "__main__":
    p = project_dir()
    (p / "frames").mkdir(exist_ok=True)
    h = hashlib.sha256((p / "scene.html").read_bytes())
    for im in sorted((p / "assets" / "clips").glob("*.*")):
        h.update(im.read_bytes())
    mark = p / "frames" / "source.txt"
    if not mark.exists() or mark.read_text() != h.hexdigest():
        for f in (p / "frames").glob("*.jpg"):
            f.unlink()
        mark.write_text(h.hexdigest())
    total = math.ceil(load(p / "timings.json")["duration"] * FPS)
    todo = [f for f in range(total) if not (p / "frames" / f"{f:05d}.jpg").exists()]
    n, t0 = max(1, min(4, os.cpu_count() or 2)), time.time()
    print(f"{total} frames, {len(todo)} to draw, {n} workers", flush=True)
    parts = [todo[i:i + 60] for i in range(0, len(todo), 60)]
    if parts:
        with mp.Pool(n) as pool:
            for i, _ in enumerate(pool.imap_unordered(work, [(p, x) for x in parts]), 1):
                print(f"part {i}/{len(parts)}  {time.time() - t0:.0f}s", flush=True)
    missing = [f for f in range(total) if not (p / "frames" / f"{f:05d}.jpg").exists()]
    v = load(p / "video.json").get("cover")
    if v:
        with sync_playwright() as pw:
            br = launch(pw)
            page = br.new_page(viewport={"width": W, "height": H})
            page.goto((p / "scene.html").as_uri(), wait_until="load")
            page.evaluate("READY")
            page.evaluate("document.fonts.load('900 60px TitleFont', 'سلام')")
            page.evaluate("([t, x]) => renderCover(t, x)", [v["t"], v["text"]])
            page.screenshot(path=str(p / "cover.jpg"), type="jpeg", quality=93)
            br.close()
        print("cover:", p / "cover.jpg")
    print("done" if not missing else f"MISSING {len(missing)} frames, run again")
