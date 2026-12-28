import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

FPS = 30
W, H = 1080, 1920
REPO = Path(__file__).resolve().parent.parent


def project_dir():
    if len(sys.argv) < 2:
        sys.exit("Usage: python3 " + Path(sys.argv[0]).name + " <project_dir>")
    p = Path(sys.argv[1]).resolve()
    if not p.is_dir():
        sys.exit(f"Project folder not found: {p}")
    return p


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def launch(p):
    try:
        return p.chromium.launch()
    except Exception:
        for name in ("google-chrome", "chromium", "chromium-browser"):
            exe = shutil.which(name)
            if exe:
                return p.chromium.launch(executable_path=exe)
        raise


def loudness(path, i=-14.0, tp=-1.5):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af",
                        f"loudnorm=I={i}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, check=True)
    return json.loads(re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr)[-1])


def drop_time(p):
    """The moment the hook ends and the video opens. video.json "drop": "auto" (default), a second, or false."""
    v = load(p / "video.json").get("drop", "auto")
    if v is False or v is None:
        return None
    if v != "auto":
        return float(v)
    words = load(p / "timings.json")["words"]
    for a, b in zip(words, words[1:]):
        if a["word"][-1] in ".؟!?":
            return round(b["start"] - .12, 3)
    return None
