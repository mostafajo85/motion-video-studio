"""Draws all frames in parallel. Usage: python3 engine/render.py <project_dir>
If it stops halfway, run it again: finished frames of the same scene.html are kept."""
import fcntl
import hashlib
import math
import multiprocessing as mp
import os
import sys
import time
from playwright.sync_api import sync_playwright
from common import FPS, H, W, launch, load, project_dir
from thumbs import draw


LOCK = None


def drop():  # the lock belongs to the main process, so it is free again if that one dies
    if LOCK:
        LOCK.close()


def work(a):
    p, frames = a
    with sync_playwright() as pw:
        br = launch(pw)
        page = br.new_page(viewport={"width": W, "height": H})
        page.goto((p / "scene.html").as_uri(), wait_until="load")
        page.evaluate("READY")
        page.evaluate("Promise.all(['TitleFont','CaptionFont'].map(f => document.fonts.load('700 60px ' + f, 'سلام')))")
        for f in frames:
            if (p / "frames" / f"{f:05d}.jpg").exists():
                continue
            page.evaluate(f"renderAt({f / FPS:.5f})")
            tmp = p / "frames" / f".{f:05d}.jpg"
            page.screenshot(path=str(tmp), type="jpeg", quality=92)
            os.replace(tmp, p / "frames" / f"{f:05d}.jpg")
        br.close()


if __name__ == "__main__":
    p = project_dir()
    (p / "frames").mkdir(exist_ok=True)
    LOCK = open(p / "frames" / "lock", "w")  # two renders at once only slow each other down
    try:
        fcntl.flock(LOCK, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit(f"A render of this project is already running ({len(list((p / 'frames').glob('[0-9]*.jpg')))} frames so far). Wait for it, do not start another.")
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
        with mp.Pool(n, drop) as pool:
            for i, _ in enumerate(pool.imap_unordered(work, [(p, x) for x in parts]), 1):
                print(f"part {i}/{len(parts)}  {time.time() - t0:.0f}s", flush=True)
    missing = [f for f in range(total) if not (p / "frames" / f"{f:05d}.jpg").exists()]
    draw(p)
    print("done" if not missing else f"MISSING {len(missing)} frames, run again")
