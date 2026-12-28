"""Builds scene.html: one page that holds the whole video, with its pictures inside. Usage: python3 engine/build.py <project_dir>"""
import base64
import io
import json
import re
import subprocess
import sys
import zlib
from PIL import Image, ImageOps
from common import FPS, REPO, drop_time, load, project_dir

p = project_dir()
eng = REPO / "engine"
style = load(REPO / "styles" / (load(p / "video.json")["style"] + ".json"))
colours = {**style["css"], **load(p / "video.json").get("css", {})}
def light(c):
    v = [x / 255 for x in map(float, c.split(","))]
    v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def contrast(a, b):
    x, y = sorted((light(colours[a]), light(colours[b])))
    return (y + .05) / (x + .05)


for a, b in (("text", "bg"), ("oncolor", "on1"), ("oncolor", "on2"), ("captext", "capbg")):
    if contrast(a, b) < 4:
        print(f"NOTE colours: {a} on {b} has contrast {contrast(a, b):.1f}, make it 4 or more so it can be read")
cap = load(p / "video.json").get("captions") or {}
if not cap:
    print('NOTE no "captions" in video.json: using one big word at a time. Choose the style that fits this content.')
cap.setdefault("style", "word")
STYLES, MOVES = ("word", "build", "phrase", "karaoke", "none"), ("pop", "rise", "soft", "slam")
if cap["style"] not in STYLES or cap.get("hook", "word") not in STYLES or cap.get("move", "pop") not in MOVES:
    sys.exit(f"captions: style and hook must be one of {STYLES}, move one of {MOVES}")
bare = lambda w: re.sub(r'[،.؟!:؛,?;«»"]', "", w)
said = {bare(w["word"]) for w in load(p / "timings.json")["words"]}
lost = [k for k in cap.get("keys", []) if bare(k) not in said]
if lost:
    sys.exit(f"captions keys must be single words exactly as in script.txt: {lost}")
scenes = (p / "scenes.js").read_text(encoding="utf-8")
code = re.sub(r"/\*.*?\*/|(?<!:)//[^\n]*", "", scenes, flags=re.S)
if "Math.random" in code or "setTimeout" in code or "requestAnimationFrame" in code:
    sys.exit("scenes.js must depend on time only: remove Math.random / timers")
# the look: what the owner or the agent did not choose is picked from the text, so two videos do not share one template
seed = zlib.crc32(" ".join(w["word"] for w in load(p / "timings.json")["words"]).encode()) % 100000
LOOKS = {"title": ("top", "tag", "none"), "bar": ("none", "bottom", "top"), "drop": ("flash", "black", "iris", "shock"), "space": ("aurora", "grid", "plain")}
look = dict(load(p / "video.json").get("look") or {})
if not look:
    print('NOTE no "look" in video.json: choosing one from the text. Choose title, bar, drop, space and fx that fit this content.')
for n, (k, options) in enumerate(LOOKS.items()):
    if look.setdefault(k, options[(seed >> n) % (2 if k in ("title", "space") else len(options))]) not in options:
        sys.exit(f"look.{k} must be one of {options}")


def inside(path, size, quality):
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    buf = io.BytesIO()
    ImageOps.fit(im, size, Image.LANCZOS).save(buf, "JPEG", quality=quality)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


ids, tags = {}, []
for i, name in enumerate(sorted(set(re.findall(r"(?:image|backdrop):\s*['\"]([^'\"]+)['\"]", code)))):
    f, d = p / "assets" / "images" / name, p / "assets" / "depth" / (name.rsplit(".", 1)[0] + ".png")
    if not f.exists():
        sys.exit(f"picture not found: assets/images/{name}")
    ids[name] = f"pic{i}"
    tags.append(f'<img id="pic{i}" src="{inside(f, (1080, 1920), 93)}">')
    if d.exists():
        tags.append(f'<img id="pic{i}d" src="{inside(d, (270, 480), 95)}">')
    else:
        print(f"NOTE {name} has no depth: run engine/depth.py first, so the camera can move inside it")
clips = {}
for name in sorted(set(re.findall(r"video:\s*['\"]([^'\"]+)['\"]", code))):
    src, d = p / "assets" / "clips" / name, p / "assets" / "clips" / (name.rsplit(".", 1)[0] + "-frames")
    if not src.exists():
        sys.exit(f"clip not found: assets/clips/{name}")
    if not d.exists() or d.stat().st_mtime < src.stat().st_mtime:
        d.mkdir(exist_ok=True)
        for old in d.glob("*.jpg"):
            old.unlink()
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-an", "-vf",
                        f"fps={FPS},scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920", "-q:v", "3", str(d / "%05d.jpg")], check=True)
    clips[name] = {"dir": f"assets/clips/{d.name}", "n": len(list(d.glob("*.jpg")))}
beat = load(p / "assets" / "music.json") if (p / "assets" / "music.json").exists() else None
(p / "scene.html").write_text(f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>video</title><style>
:root {{ {' '.join(f'--{k}: {v};' for k, v in colours.items())} }}
{(eng / 'core.css').read_text(encoding='utf-8')}</style></head><body><div id="pics" style="display:none">{"".join(tags)}</div><div id="stage"><div id="scenes"></div><svg id="dust"></svg><canvas id="air" width="540" height="960"></canvas>
<div id="ring"></div><div id="vig"></div><div id="leak"></div><div id="flash"></div><canvas id="grain" width="270" height="480"></canvas><div id="black"></div>
<div id="bar"><i></i></div><div id="title"><b></b><i></i></div><div id="cap"><div></div></div><div id="cover"><img><div></div></div></div>
<script>const T = {json.dumps(load(p / 'timings.json'), ensure_ascii=False)}, DROP = {json.dumps(drop_time(p))}, CAP = {json.dumps(cap, ensure_ascii=False)}, LOOK = {json.dumps(look)}, SEED = {seed}, IMAGES = {json.dumps(ids)}, CLIPSET = {json.dumps(clips)}, BEAT = {json.dumps(beat)};
{(eng / 'core.js').read_text(encoding='utf-8')}
{scenes}
</script><script>window.READY = Promise.all([...document.querySelectorAll('#pics img')].map(i => i.decode())).then(() => {{ init(); return renderAt(0); }});</script></body></html>""", encoding="utf-8")
print("built", p / "scene.html", "drop at", drop_time(p), "look", look)
