import json
import re
import subprocess
import sys
import zlib
from pathlib import Path
from browser import launch  # noqa: F401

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


# The sound that takes the viewer out of the hook: rising file, opening hit, and how loud each one is
HOOK_SOUNDS = {
    "cinema": ("riser.wav", "drop.wav", 7, 8),
    "heart": ("heart-up.wav", "heart-hit.wav", 7, 4),
    "bell": ("bell-up.wav", "bell-hit.wav", 7, 6),
    "clock": ("clock-up.wav", "clock-hit.wav", 10, 7),
    "power": ("power-up.wav", "power-hit.wav", 0, 9),
    "drums": ("drums-up.wav", "drums-hit.wav", 6, 6),
    "air": ("air-up.wav", "air-hit.wav", 4, 3),
}


def hook_sound(p):
    """video.json "hookSound": a name from HOOK_SOUNDS. Left out, it is picked from the script, so videos do not all share one."""
    name = load(p / "video.json").get("hookSound")
    if name is None:
        words = " ".join(w["word"] for w in load(p / "timings.json")["words"])
        name = sorted(HOOK_SOUNDS)[zlib.crc32(words.encode()) % len(HOOK_SOUNDS)]
    if name not in HOOK_SOUNDS:
        sys.exit(f"hookSound must be one of {', '.join(HOOK_SOUNDS)}")
    return name
