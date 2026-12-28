"""One performance tag per recording. Voice tools may read a second tag aloud, so the text is cut at every tag.

python3 engine/voice_parts.py split <project_dir>   voice-script.txt -> voice-parts/01.txt, 02.txt ...
    The parts are spelled the way Egyptians say them (دلوقتي -> دلوأتي), because these voices read ق as in formal Arabic.
    script.txt and the captions keep the normal spelling. Add --keep-qaf for Gemini voices, which already speak Egyptian.
python3 engine/voice_parts.py join  <project_dir>   voice-parts/01.wav, 02.wav ... -> assets/voice.wav"""
import re
import statistics
import subprocess
import sys
import wave
from pathlib import Path
from common import loudness

RATE = 24000
# Everyday words where Egyptians say a glottal stop instead of ق. Words that keep ق are simply not here.
STEMS = """دلوقت وقت قوم قبل قدام قلت قال قول قهوة قهوت قلب قلة قليل قعد قرب قريب قفل قطع قديم قام قلق قصير قصر فوق طريق سوق
لاقي لاقى بقى بقي بقا باقي تبق نبق يبق هيبق قرا فرق ضيق تقيل تقل عقل لقى لقي ورق قدر دقيق دقايق نقط صدق قلم قطة قميص شقة رقم حق بتاعق مقاس سرق حرق زهق
خلق عرق رقص قشر قص دقة قاس قاعد قايم قفز وقف وقع واقف واقع يقف يقع زقة عقد شوق دوق ذوق سابق لاحق رقيق غرق قدم يقسم نقسم تقسم قلد""".split()
KEEP = """حقيق مستقبل القاهرة قاهر قرآن قرار قانون ثقاف ثقة موسيق قناة قنات تقني عبقر مقال قومي واقعي قيمة اقتصاد دقة عقد حقوق مواقع موقع توقع
وقائع منطق قرن رقمي قياس قائمة سياق تسويق تطبيق فريق اتفاق مقدمة تقدم""".split()
SPECIAL = {"قلة": "إلة", "اقرا": "إئرا", "اقعد": "أؤعد", "اقف": "أؤف", "أقل": "أأل", "نقط": "نؤط", "نقطة": "نؤطة"}
CHECK = str.maketrans({**{c: "ا" for c in "قأإءؤئا"}, "آ": "اا", "ُ": ""})


def egyptian(word):
    core = word.strip("،.؟!:؛,?")
    if "ق" not in core or any(k in core for k in KEEP):
        return word
    if core in SPECIAL:
        return word.replace(core, SPECIAL[core])
    if not any(k in core for k in STEMS):
        return word
    out = ""
    for i, c in enumerate(core):
        if c != "ق":
            out += c
            continue
        before, after = core[i - 1:i], core[i + 1:i + 2]
        if i == 0:
            out += "أُ" if after == "و" else "أ"  # أُول is said "ool", not "awwal"
        else:
            out += "ء" if not after else "ؤ" if after == "و" else "ئ" if "ي" in (before, after) else "أ"
    return word.replace(core, out.replace("أا", "آ"))


def split(p, keep_qaf=False):
    said = (p / "voice-script.txt").read_text(encoding="utf-8").strip()
    plain = (p / "script.txt").read_text(encoding="utf-8").split()
    bare = re.sub(r"\[[^\]]*\]", " ", said).split()  # ق may already be written as a hamza
    if [w.translate(CHECK) for w in bare] != [w.translate(CHECK) for w in plain]:
        sys.exit("voice-script.txt must have exactly the words of script.txt, plus [tags]")
    parts = [x.strip() for x in re.split(r"(?=\[)", said) if x.strip()]
    spoken = [" ".join(w if w.startswith("[") or w.endswith("]") or keep_qaf else egyptian(w) for w in x.split()) for x in parts]
    changed = {a: b for x, y in zip(parts, spoken) for a, b in zip(x.split(), y.split()) if a != b}
    left = sorted({w for x in spoken for w in x.split() if "ق" in w})
    parts = spoken
    d = p / "voice-parts"
    d.mkdir(exist_ok=True)
    for old in list(d.glob("*.txt")) + list(d.glob("*.wav")):
        old.unlink()
    for i, x in enumerate(parts, 1):
        if len(x.split()) < 4:
            print(f"NOTE part {i:02d} is very short, join it to its neighbour: {x}")
        (d / f"{i:02d}.txt").write_text(x, encoding="utf-8")
        print(f"{i:02d}: {x}")
    if keep_qaf:
        return
    print("said with a hamza:", ", ".join(f"{a} -> {b}" for a, b in changed.items()) or "none")
    print("still said with ق (edit the part if Egyptians do not say it):", "، ".join(left) or "none")


def join(p):
    d = p / "voice-parts"
    texts = sorted(d.glob("*.txt"))
    missing = [t.stem for t in texts if not t.with_suffix(".wav").exists()]
    if missing or not texts:
        sys.exit(f"missing recordings: {missing}")
    pcm, speed = [], []
    for t in texts:
        src, tag = t.with_suffix(".wav"), re.match(r"\[([^\]]*)\]", t.read_text(encoding="utf-8"))
        words = re.sub(r"\[[^\]]*\]", " ", t.read_text(encoding="utf-8")).split()
        quiet = 3 if tag and "whisper" in tag.group(1).lower() else 0
        gain = -19 - quiet - float(loudness(src)["input_i"])
        edge = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.04"
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-af",
                              f"volume={gain:.2f}dB,{edge},areverse,{edge},areverse,alimiter=limit=0.9:level=disabled",
                              "-ar", str(RATE), "-ac", "1", "-f", "s16le", "-"], capture_output=True, check=True).stdout
        speed.append((len(raw) / 2 / RATE) / sum(len(w) + 1 for w in words))
        pcm += [raw, bytes(int((.5 if words[-1][-1] in ".؟!?" else .28) * RATE) * 2)]
    usual = statistics.median(speed)
    for t, s in zip(texts, speed):
        if s > usual * 1.45:
            print(f"NOTE part {t.stem} is long for its words: listen for a tag read aloud, or record it again")
    with wave.open(str(p / "assets" / "voice.wav"), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", ""))
        w.writeframes(b"".join(pcm[:-1]) + bytes(int(.3 * RATE) * 2))
    (p / "timings.json").unlink(missing_ok=True)
    print(f"{len(texts)} parts joined, {sum(map(len, pcm)) / 2 / RATE:.2f}s")


if __name__ == "__main__":
    keep = "--keep-qaf" in sys.argv
    if keep:
        sys.argv.remove("--keep-qaf")
    if len(sys.argv) != 3 or sys.argv[1] not in ("split", "join"):
        sys.exit(__doc__)
    where = Path(sys.argv[2]).resolve()
    split(where, keep) if sys.argv[1] == "split" else join(where)
