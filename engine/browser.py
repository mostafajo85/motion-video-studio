"""Finds a Chrome that can draw the frames, or downloads one in small pieces.
Some cloud machines cut long downloads, so every piece is fetched and retried on its own."""
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

HOME = Path.home()
OWN = HOME / ".cache" / "motion-video-studio"
PIECE = 8 * 1024 * 1024


def candidates():
    if os.environ.get("CHROME_PATH"):
        yield os.environ["CHROME_PATH"]
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome-headless-shell"):
        if shutil.which(name):
            yield shutil.which(name)
    for root in (OWN, HOME / ".cache" / "ms-playwright", HOME / ".cache" / "puppeteer", HOME / ".cache" / "hyperframes"):
        if root.is_dir():
            for name in ("chrome-headless-shell", "headless_shell", "chrome"):
                yield from (str(f) for f in sorted(root.rglob(name), reverse=True) if f.is_file())


def works(p, exe=None):
    try:
        b = p.chromium.launch(args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--ignore-gpu-blocklist"], **({"executable_path": exe} if exe else {}))
        page = b.new_page()
        page.set_content("<canvas></canvas>")
        page.screenshot()
        return b
    except Exception:
        return None


def launch(p):
    b = works(p)
    if b:
        return b
    for exe in candidates():
        b = works(p, exe)
        if b:
            return b
    raise RuntimeError("No working Chrome. Run: python3 engine/browser.py")


def fetch(url, target):
    size = int(urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60).headers["Content-Length"])
    target.parent.mkdir(parents=True, exist_ok=True)
    fails = 0
    while (have := target.stat().st_size if target.exists() else 0) < size:
        rng = f"bytes={have}-{min(size, have + PIECE) - 1}"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": rng}), timeout=120) as r, open(target, "ab") as f:
                if r.status != 206:
                    raise RuntimeError("the server does not send pieces")
                while chunk := r.read(262144):
                    f.write(chunk)
            fails = 0
        except (OSError, RuntimeError) as e:
            now = target.stat().st_size if target.exists() else 0
            fails = 0 if now > have else fails + 1
            if fails > 5 or isinstance(e, RuntimeError):
                raise
            time.sleep(1 + fails)
        print(f"browser download {min(size, target.stat().st_size if target.exists() else 0) * 100 // size}%", flush=True)


def download():
    info = subprocess.run([sys.executable, "-m", "playwright", "install", "--dry-run", "chromium-headless-shell"],
                          capture_output=True, text=True).stdout
    url = os.environ.get("BROWSER_URL") or next(iter(re.findall(r"https://\S+headless-shell\S*\.zip", info)), None)
    if not url:
        raise RuntimeError("no download address")
    z = OWN / "browser.zip"
    fetch(url, z)
    with zipfile.ZipFile(z) as f:
        f.extractall(OWN)
    z.unlink()
    for name in ("chrome-headless-shell", "headless_shell"):
        for exe in OWN.rglob(name):
            if exe.is_file():
                exe.chmod(0o755)


def main():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        for step in ("found", "downloaded", "system"):
            if step == "downloaded":
                try:
                    download()
                except Exception as e:
                    print("piece download failed:", e)
            if step == "system":  # libraries that a bare machine may miss
                subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium-headless-shell"])
            try:
                b = launch(p)
                print("browser: ok", b.version, f"({step})")
                b.close()
                return
            except RuntimeError:
                pass
    sys.exit("browser: MISSING - install Chrome or set CHROME_PATH")


if __name__ == "__main__":
    main()
