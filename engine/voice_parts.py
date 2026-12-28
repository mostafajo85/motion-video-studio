"""One performance tag per recording. Voice tools may read a second tag aloud, so the text is cut at every tag.

python3 engine/voice_parts.py split <project_dir>   voice-script.txt -> voice-parts/01.txt, 02.txt ...
python3 engine/voice_parts.py join  <project_dir>   voice-parts/01.wav, 02.wav ... -> assets/voice.wav"""
import re
import statistics
import subprocess
import sys
import wave
from pathlib import Path
from common import loudness

RATE = 24000


def split(p):
    said = (p / "voice-script.txt").read_text(encoding="utf-8").strip()
    plain = (p / "script.txt").read_text(encoding="utf-8").split()
    if re.sub(r"\[[^\]]*\]", " ", said).split() != plain:
        sys.exit("voice-script.txt must have exactly the words of script.txt, plus [tags]")
    parts = [x.strip() for x in re.split(r"(?=\[)", said) if x.strip()]
    d = p / "voice-parts"
    d.mkdir(exist_ok=True)
    for old in list(d.glob("*.txt")) + list(d.glob("*.wav")):
        old.unlink()
    for i, x in enumerate(parts, 1):
        if len(x.split()) < 4:
            print(f"NOTE part {i:02d} is very short, join it to its neighbour: {x}")
        (d / f"{i:02d}.txt").write_text(x, encoding="utf-8")
        print(f"{i:02d}: {x}")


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
    if len(sys.argv) != 3 or sys.argv[1] not in ("split", "join"):
        sys.exit(__doc__)
    {"split": split, "join": join}[sys.argv[1]](Path(sys.argv[2]).resolve())
