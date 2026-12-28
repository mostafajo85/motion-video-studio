"""Builds scene.html. Usage: python3 engine/build.py <project_dir>"""
import json
import re
import sys
from common import REPO, drop_time, load, project_dir

p = project_dir()
eng = REPO / "engine"
style = load(REPO / "styles" / (load(p / "video.json")["style"] + ".json"))
colours = {**style["css"], **load(p / "video.json").get("css", {})}
scenes = (p / "scenes.js").read_text(encoding="utf-8")
code = re.sub(r"/\*.*?\*/|(?<!:)//[^\n]*", "", scenes, flags=re.S)
if "Math.random" in code or "setTimeout" in code or "requestAnimationFrame" in code:
    sys.exit("scenes.js must depend on time only: remove Math.random / timers")
(p / "scene.html").write_text(f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>video</title><style>
:root {{ {' '.join(f'--{k}: {v};' for k, v in colours.items())} }}
{(eng / 'core.css').read_text(encoding='utf-8')}</style></head><body><div id="stage"><div id="scenes"></div><svg id="dust"></svg><div id="sweep"></div><div id="flash"></div>
<div id="bar"><i></i></div><div id="title"><b></b><i></i></div><div id="cap"><div></div></div></div>
<script>const T = {json.dumps(load(p / 'timings.json'), ensure_ascii=False)}, DROP = {json.dumps(drop_time(p))};
{(eng / 'core.js').read_text(encoding='utf-8')}
{scenes}
init(); renderAt(0);</script></body></html>""", encoding="utf-8")
print("built", p / "scene.html", "drop at", drop_time(p))
