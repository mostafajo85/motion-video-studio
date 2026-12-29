"""Test picture and automatic review of every scene. Usage: python3 engine/check.py <project_dir>
Writes check/sheet.jpg. Exit code 1 when something must be fixed before the full render."""
import io
import re
import sys
from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright
from common import H, W, drop_time, hook_sound, launch, load, project_dir

JS = r"""() => {
  const out = {small: [], off: [], crossed: [], digits: [], texts: [], high: false, box: null, tw: document.querySelector('#title b').scrollWidth - document.querySelector('#title b').clientWidth};
  const s = SCENES.filter(q => q.el.style.visibility !== 'hidden').pop(), cap = document.querySelector('#cap div').getBoundingClientRect();
  out.cap = Math.round(document.querySelector('#cap').getBoundingClientRect().bottom);
  const alpha = e => { let a = 1; for (; e && e.id !== 'stage'; e = e.parentElement) a *= +getComputedStyle(e).opacity; return a; };
  const seen = e => { for (; e && e.id !== 'stage'; e = e.parentElement) if (+getComputedStyle(e).opacity < .05) return false; return true; };
  let b = [1e9, 1e9, -1e9, -1e9]; const solid = [], words = [];
  if (s.art) for (const e of s.art.querySelectorAll('*')) {
    if (!seen(e) || e.closest('defs')) continue; const r = e.getBoundingClientRect(); if (r.width + r.height < 4) continue;
    const own = [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (e.ownerSVGElement && /^(rect|circle|ellipse|path|polygon)$/.test(e.tagName) && alpha(e) > .5 && !/none|rgba\(.*, 0\)/.test(getComputedStyle(e).fill)) solid.push(e);
    if (own && e.ownerSVGElement && alpha(e) > .5) words.push(e);
    if (own) { const k = e.ownerSVGElement ? e.getScreenCTM().a : 1, fs = parseFloat(getComputedStyle(e).fontSize) * k, tx = e.textContent.trim();
      if (alpha(e) > .5) out.texts.push([tx, r.left, r.top, r.right, r.bottom]);
      if (fs < 41.5) out.small.push(tx + ' ' + Math.round(fs) + 'px');
      if (r.left < 8 || r.right > 1072 || r.bottom - fs * .3 > cap.top + 4 || r.top + fs * .35 < 190) out.off.push(tx);
      if (/[0-9٠-٩%٪]/.test(tx)) out.digits.push(tx); }
    const cs = getComputedStyle(e), paint = e.ownerSVGElement ? e.tagName !== 'g' : own || e.tagName === 'IMG' || cs.backgroundImage !== 'none' || cs.backgroundColor !== 'rgba(0, 0, 0, 0)' || parseFloat(cs.borderTopWidth) > 0;
    if (!paint) continue;
    if (!own && r.top < 184 && alpha(e) > .25) out.high = true;
    b = [Math.min(b[0], r.left), Math.min(b[1], r.top), Math.max(b[2], r.right), Math.max(b[3], r.bottom)]; }
  if (s.pages) for (const e of s.el.querySelectorAll('.row b')) { const r = e.getBoundingClientRect(); // big words need air at both sides
    if (e.closest('.page').style.visibility !== 'hidden' && new DOMMatrix(getComputedStyle(e).transform).a < 1.02 && (r.left < 50 || r.right > 1030)) out.off.push(e.textContent); }
  // a label that is only partly on top of a shape, or partly under it
  for (const w of words) { if (w.textContent.trim().length < 3) continue; const r = w.getBoundingClientRect(), pts = [];
    for (let i = 1; i < 8; i++) for (const j of [.38, .5, .64]) pts.push([r.left + r.width * i / 8, r.top + r.height * j]);
    const hit = (e, [x, y]) => { const m = e.getScreenCTM(); return Math.abs(m.a * m.d - m.b * m.c) > 1e-6 && e.isPointInFill(new DOMPoint(x, y).matrixTransform(m.inverse())); };
    const before = solid.filter(e => e.compareDocumentPosition(w) & 4), after = solid.filter(e => w.compareDocumentPosition(e) & 4);
    const under = new Set(pts.map(q => { const e = before.filter(z => hit(z, q)).pop(); return e ? getComputedStyle(e).fill : ''; }));
    if (under.size > 1 || pts.some(q => after.some(e => hit(e, q)))) out.crossed.push(w.textContent.trim()); }
  if (/[0-9٠-٩%٪]/.test(s.title)) out.digits.push(s.title);
  if (b[2] > 0) out.box = b; return out; }"""

def faint(img, texts):
    """Texts whose letters do not stand out from what is behind them."""
    out = []
    for tx, x0, y0, x1, y1 in texts:
        x0, y0, x1, y1 = max(0, int(x0)), max(0, int(y0)), min(W, int(x1)), min(H, int(y1))
        if x1 - x0 < 10 or y1 - y0 < 10:
            continue
        h = img.crop((x0, y0, x1, y1)).convert("L").histogram()
        n, acc, lo, hi = sum(h), 0, None, None
        for v, c in enumerate(h):
            acc += c
            if lo is None and acc >= n * .04:
                lo = v
            if hi is None and acc >= n * .96:
                hi = v
        if hi - lo < 60:
            out.append(tx)
    return out


p = project_dir()
if not (p / "scene.html").exists():
    sys.exit("Run build.py first")
(p / "check").mkdir(exist_ok=True)
errors, notes, shots = [], [], []
with sync_playwright() as pw:
    br = launch(pw)
    page = br.new_page(viewport={"width": W, "height": H})
    page.on("pageerror", lambda e: errors.append(f"script error: {e}"))
    page.on("requestfailed", lambda r: errors.append(f"file missing: {r.url.split('/')[-1]}"))
    page.goto((p / "scene.html").as_uri(), wait_until="load")
    try:
        page.evaluate("READY")
    except Exception as e:
        sys.exit("ERROR script error: " + str(e).split("\n")[0])
    fonts = page.evaluate("async () => { await Promise.all(['TitleFont','CaptionFont'].map(f => document.fonts.load('700 60px ' + f, 'سلام'))); return [...document.fonts].map(f => f.status); }")
    if fonts != ["loaded", "loaded"]:
        errors.append(f"fonts not loaded: {fonts}")
    if errors:
        print("\n".join("ERROR " + e for e in errors))
        sys.exit(1)
    scenes = page.evaluate("SCENES.map(s => ({a: s.start, b: s.end, title: s.title, photo: !!s.photo || !!s.words}))")
    if abs(scenes[0]["a"]) > 0.001:
        errors.append("the first scene must start at 0")
    drop = drop_time(p)
    if drop is not None and not load(p / "video.json").get("hookSound"):
        notes.append(f'no "hookSound" in video.json: using "{hook_sound(p)}". Choose one that fits, different from the last 3 videos')
    if drop is None:
        notes.append("no drop after the hook")
    elif not any(abs(s["a"] - drop) < .02 for s in scenes):
        errors.append(f"no scene starts at the drop ({drop}s): use start: DROP for the scene right after the hook")
    elif not 1.5 <= drop <= 7:
        notes.append(f"the hook ends at {drop}s, aim for 2 to 5")
    for i, s in enumerate(scenes, 1):
        name, d = f"scene {i} «{s['title']}»", s["b"] - s["a"]
        if d <= 0:
            errors.append(f"{name}: start times are not in order")
            continue
        if not 2 <= d <= 6:
            notes.append(f"{name}: lasts {d:.1f}s, aim for 3 to 5")
        page.evaluate(f"renderAt({s['a'] + d * .82})")
        r = page.evaluate(JS)
        for part in (.3, .55, .82):  # the same rules must hold while things move
            page.evaluate(f"renderAt({s['a'] + d * part})")
            q = page.evaluate(JS)
            r["small"] += q["small"]
            r["off"] += q["off"]
            r["crossed"] += q["crossed"]
            r["high"] |= q["high"]
            weak = faint(Image.open(io.BytesIO(page.screenshot(type="png"))), q["texts"])
            if weak:
                errors.append(f"{name}: text hard to read at {part:.0%} of the scene {weak}, move it with its background or change the colour")
        r["small"], r["off"] = sorted(set(r["small"])), sorted(set(r["off"]))
        if r["crossed"]:
            errors.append(f"{name}: the edge of a shape cuts through the words {sorted(set(r['crossed']))}, move the text or put it on its own card")
        if r["high"]:
            errors.append(f"{name}: a shape touches the title, move it down or make it smaller")
        shots.append(Image.open(io.BytesIO(page.screenshot(type="jpeg", quality=88))).convert("RGB"))
        shots[-1].save(p / "check" / f"scene-{i:02d}.jpg", quality=88)
        for key, msg in (("small", "text under 42px"), ("off", "text outside the drawing area")):
            if r[key]:
                errors.append(f"{name}: {msg}: {r[key]}")
        if r["tw"] > 1:
            errors.append(f"{name}: title too wide, shorten it")
        if r["cap"] != 1450:
            errors.append(f"{name}: captions end at {r['cap']}, not 1450")
        if r["digits"]:
            notes.append(f"{name}: numbers on screen {r['digits']} - each one must be in the script")
        if not s["photo"]:
            hgt = (r["box"][3] - r["box"][1]) if r["box"] else 0
            wid = (r["box"][2] - r["box"][0]) if r["box"] else 0
            if hgt < 700 or wid < 640:
                errors.append(f"{name}: drawing is {wid:.0f}x{hgt:.0f}, make it fill at least 640x700")
            page.evaluate(f"renderAt({s['a'] + .9})")
            early = page.evaluate(JS)["box"]
            if not early or (early[2] - early[0]) * (early[3] - early[1]) < 200000:
                errors.append(f"{name}: almost empty 0.9s after it starts, bring a big shape in earlier")
            page.add_style_tag(content="#dust,#air,#grain,#cap,#title,#bar,.floor,.back,.tint,.aurora{display:none!important}")
            prev, still, worst, t = None, 0, 0, s["a"] + .3
            while t < s["b"] - .15:
                page.evaluate(f"renderAt({t})")
                im = Image.open(io.BytesIO(page.screenshot(type="jpeg", quality=80))).convert("L").resize((270, 480))
                if prev is not None:
                    still = still + .3 if ImageStat.Stat(ImageChops.difference(im, prev)).mean[0] < .10 else 0
                    worst = max(worst, still)
                prev, t = im, t + .3
            page.evaluate("[...document.querySelectorAll('style')].pop().remove()")
            if worst > 1.3:
                errors.append(f"{name}: the drawing stands still for {worst:.1f}s, keep it moving with the words")
    strip = []  # the whole video, one picture a second
    t = .4
    while t < scenes[-1]["b"]:
        page.evaluate(f"renderAt({t})")
        strip.append(Image.open(io.BytesIO(page.screenshot(type="jpeg", quality=80))).convert("RGB").resize((189, 336)))
        t += 1
    last, cta = scenes[-1], load(p / "video.json").get("cta")
    if last["b"] - last["a"] < 1.5:
        notes.append("last scene is very short")
    if cta is None:
        errors.append('no call to action: add "cta" to video.json with the words shown at the end, and say them in the script')
    elif cta:
        page.evaluate(f"renderAt({last['a'] + (last['b'] - last['a']) * .82})")
        shown = page.evaluate("[...SCENES[SCENES.length - 1].el.querySelectorAll('text, div, b, span, p')].map(e => e.textContent).join(' ')")
        plain = lambda x: set(re.findall(r"\w+", re.sub(r"[\u064B-\u0652]", "", x)))
        if plain(cta) - plain(shown):
            errors.append(f"the call to action is not written in the last scene, missing: {sorted(plain(cta) - plain(shown))}")
        if last["b"] - last["a"] < 3:
            errors.append(f"the call to action is on screen for {last['b'] - last['a']:.1f}s, give it 3 seconds or more")
    br.close()
v, code = load(p / "video.json"), (p / "scenes.js").read_text(encoding="utf-8")
hints = []
enters = re.findall(r"enter:\s*'(\w+)'", code)
for e in set(enters):
    if len(scenes) > 4 and enters.count(e) > max(2, len(scenes) * .4):
        hints.append(f"the transition '{e}' is used {enters.count(e)} times, vary it")
photos = [s for s in scenes if s["photo"]]
if photos and "fx:" not in code and not (v.get("look") or {}).get("fx"):
    hints.append("nothing moves in the air: add fx that belong to the place (embers, dust, rays, fog, rain, snow, bokeh, petals, sparks)")
if photos and "light:" not in code:
    hints.append("no living light: put light on the lamp, window, screen or fire of the pictures")
if "words: true" not in code:
    hints.append("no big moment: give the most important sentence its own scene with words: true")
if "video:" not in code and list((p / "assets" / "clips").glob("*.mp4")):
    hints.append("assets/clips is there but no scene uses a clip")
if not v.get("cover"):
    hints.append("no cover: add cover to video.json")
moves = re.findall(r"move:\s*'(\w+)'", code)
if len(moves) > 3 and len(set(moves)) < 3:
    hints.append("the camera always moves the same way, vary move")
notes += ["DIRECTOR " + h for h in hints]
cols = 4
rows = -(-len(shots) // cols)
sheet = Image.new("RGB", (cols * 380, rows * 672), "black")
for i, im in enumerate(shots):
    sheet.paste(im.resize((372, 661)), (i % cols * 380 + 4, i // cols * 672 + 5))
sheet.save(p / "check" / "sheet.jpg", quality=88)
film = Image.new("RGB", (12 * 193, -(-len(strip) // 12) * 340), "black")
for i, im in enumerate(strip):
    film.paste(im, (i % 12 * 193 + 2, i // 12 * 340 + 2))
film.save(p / "check" / "film.jpg", quality=86)
print("\n".join(["ERROR " + e for e in dict.fromkeys(errors)] + ["NOTE  " + n for n in notes]) or "all scenes passed")
print("look at", p / "check" / "sheet.jpg", "and", p / "check" / "film.jpg")
sys.exit(1 if errors else 0)
