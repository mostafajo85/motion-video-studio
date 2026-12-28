"""Draws the two thumbnails of a video. Usage: python3 engine/thumbs.py <project_dir>
video.json: "cover": {"image": "thumb.jpg", "text": "line | coloured line"}   or "t": a second of the video instead of "image".
thumbnail.jpg         1080x1920 for YouTube, Instagram and Facebook: the words stay inside the 3:4 crop of profile grids
thumbnail-tiktok.jpg  1080x1920 for TikTok: the words stay in the middle square, clear of the title and the buttons
check/thumbs.jpg      how both look small, the way people really see them"""
import io
import sys
from PIL import Image
from playwright.sync_api import sync_playwright
from common import H, W, launch, load, project_dir

SAFE = {"thumbnail.jpg": (980, 240, 1640, 250), "thumbnail-tiktok.jpg": (840, 420, 1470, 200)}  # width, top, bottom, biggest letters


def draw(p):
    v = load(p / "video.json").get("cover")
    if not v:
        print("NOTE no cover in video.json, so no thumbnails")
        return
    words = v["text"].replace("|", " ").split()
    if len(words) > 5:
        sys.exit(f"cover text has {len(words)} words, use 2 to 4 so it can be read on a phone")
    if v.get("image") and not (p / "assets" / "images" / v["image"]).exists():
        sys.exit(f"cover picture not found: assets/images/{v['image']}")
    small = []
    with sync_playwright() as pw:
        br = launch(pw)
        for name, (wide, top, bottom, big) in SAFE.items():
            page = br.new_page(viewport={"width": W, "height": H})
            page.goto((p / "scene.html").as_uri(), wait_until="load")
            page.evaluate("READY")
            page.evaluate("document.fonts.load('900 60px TitleFont', 'سلام')")
            box = page.evaluate("o => renderCover(o)", {"t": v.get("t", 0), "image": v.get("image"), "text": v["text"], "wide": wide, "bottom": bottom, "big": big})
            if box["top"] < top or box["size"] < 90:
                sys.exit(f"{name}: the cover text does not fit, make it shorter")
            shot = Image.open(io.BytesIO(page.screenshot(type="png"))).convert("RGB")
            shot.save(p / name, quality=94, subsampling=0)
            page.close()
            small.append(shot.crop((0, 240, 1080, 1680)).resize((240, 320), Image.LANCZOS))  # the crop of profile grids
            if "tiktok" in name:
                small.append(shot.crop((0, 420, 1080, 1500)).resize((240, 240), Image.LANCZOS))
        br.close()
    sheet = Image.new("RGB", (3 * 256 + 16, 352), (24, 24, 24))
    for i, im in enumerate(small):
        sheet.paste(im, (16 + i * 256, 16))
    (p / "check").mkdir(exist_ok=True)
    sheet.save(p / "check" / "thumbs.jpg", quality=92)
    print("thumbnails:", ", ".join(SAFE), "- look at", p / "check" / "thumbs.jpg")


if __name__ == "__main__":
    draw(project_dir())
