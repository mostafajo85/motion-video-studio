"""Builds scene.html. Usage: python3 engine/build.py <project_dir>"""
import json
import re
import sys
from common import REPO, drop_time, load, project_dir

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
(p / "scene.html").write_text(f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>video</title><style>
:root {{ {' '.join(f'--{k}: {v};' for k, v in colours.items())} }}
{(eng / 'core.css').read_text(encoding='utf-8')}</style></head><body><div id="stage"><div id="scenes"></div><svg id="dust"></svg><div id="sweep"></div><div id="flash"></div>
<div id="bar"><i></i></div><div id="title"><b></b><i></i></div><div id="cap"><div></div></div></div>
<script>const T = {json.dumps(load(p / 'timings.json'), ensure_ascii=False)}, DROP = {json.dumps(drop_time(p))}, CAP = {json.dumps(cap, ensure_ascii=False)};
{(eng / 'core.js').read_text(encoding='utf-8')}
{scenes}
init(); renderAt(0);</script></body></html>""", encoding="utf-8")
print("built", p / "scene.html", "drop at", drop_time(p))
