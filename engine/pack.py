"""Collects one finished video and its publishing texts in one folder, ready to upload.
Usage: python3 engine/pack.py <project_dir> <video_name> "001 - 2027-01-15 - short topic"
Needs seo.json (see GUIDE.md). Checks the limits of every platform and writes seo.txt, ready to copy."""
import re
import shutil
import sys
from common import load, project_dir

LIMITS = {"youtube": ("description", 5000, 3), "tiktok": ("caption", 2200, 5), "instagram": ("caption", 2200, 5), "facebook": ("caption", 2200, 3)}
NAMES = {"youtube": "يوتيوب", "tiktok": "تيك توك", "instagram": "إنستجرام", "facebook": "فيسبوك"}
p = project_dir()
if len(sys.argv) < 4:
    sys.exit(__doc__)
video, name = p / f"{sys.argv[2]}.mp4", re.sub(r'[\\/:*?"<>|#%&{}$!\'@+`=]', "", sys.argv[3]).strip(". ")
seo, bad, out = load(p / "seo.json"), [], []
used = []
for key, (field, limit, most) in LIMITS.items():
    s = seo.get(key)
    if not s or not s.get(field):
        bad.append(f"{key}: {field} is missing")
        continue
    tags = ["#" + re.sub(r"[\s#]+", "_", t.strip().lstrip("#")) for t in s.get("hashtags", [])]
    if not 1 <= len(tags) <= most:
        bad.append(f"{key}: {len(tags)} hashtags, use 1 to {most}")
    text = s[field].strip() + "\n\n" + " ".join(tags)
    if len(text.encode() if key == "youtube" else text) > limit:
        bad.append(f"{key}: the text is too long, the limit is {limit}")
    if s[field].strip() in used:
        bad.append(f"{key}: same text as another platform, write it for this one")
    used.append(s[field].strip())
    out.append(f"\n{'=' * 14} {NAMES[key]} {'=' * 14}")
    if key == "youtube":
        titles = s.get("titles", [])
        if len(titles) != 3:
            bad.append("youtube: write exactly 3 titles, the best one first")
        bad += [f"youtube: title over 100 letters: {t}" for t in titles if len(t) > 100]
        if len(", ".join(s.get("tags", []))) > 480:
            bad.append("youtube: tags are too long together, keep them under 480 letters")
        out += ["العنوان:", titles[0] if titles else "", "\nعناوين بديلة:", *titles[1:], "\nالوصف:"]
    out.append(text)
    if key == "youtube":
        out += ["\nالكلمات المفتاحية (Tags):", ", ".join(s.get("tags", []))]
if not seo.get("pinned_comment"):
    bad.append("pinned_comment is missing")
out += [f"\n{'=' * 14} تعليق مثبت {'=' * 14}", seo.get("pinned_comment", ""), f"\n{'=' * 14} إفصاح الذكاء الاصطناعي {'=' * 14}", seo.get("disclosure") or "راجع إعداد الإفصاح في كل منصة قبل النشر."]
for f in (video, p / "thumbnail.jpg", p / "thumbnail-tiktok.jpg", p / "info.md"):
    if not f.exists():
        bad.append(f"file missing: {f.name}")
if bad:
    sys.exit("\n".join("ERROR " + b for b in bad))
d = p / "out" / name
d.mkdir(parents=True, exist_ok=True)
for f, to in ((video, "video.mp4"), (p / "thumbnail.jpg", "thumbnail.jpg"), (p / "thumbnail-tiktok.jpg", "thumbnail-tiktok.jpg"), (p / "info.md", "info.md")):
    shutil.copy(f, d / to)
(d / "seo.txt").write_text("\n".join(out).strip() + "\n", encoding="utf-8")
print("ready:", d)
