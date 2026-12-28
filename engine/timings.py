"""Word and caption timing from the pauses in the voice. Usage: python3 engine/timings.py <project_dir>
Reads script.txt and assets/voice.wav, writes timings.json and prints the sentences with their times."""
import hashlib
import json
import re
import shutil
import subprocess
import wave
from common import drop_time, load, loudness, project_dir

BREATH = 0.8  # seconds of air after the hook, so the riser and the drop can be heard

STOP = "،.؟!:؛,?;"
# Words that lean on the next word, so a pause rarely falls right after them.
LEAN = set("هي هو في من على عن إن أن قبل بعد لو لما أو كل ما غير زي بس عشان".split())
# Words that lean on the previous word.
TAIL = set("له لها لهم لي لك لنا منه منها فيه فيها".split())


def speech_segments(wav, dur, level):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(wav), "-af",
                        f"silencedetect=n={level - 15:.1f}dB:d=0.2", "-f", "null", "-"], capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    segs, cur = [], 0.0
    for i, s in enumerate(starts):
        if s - cur > 0.12:
            segs.append([cur, s])
        cur = ends[i] if i < len(ends) else dur
    if dur - cur > 0.12:
        segs.append([cur, dur])
    return segs


def weight(w):
    return max(1.8, len(w.strip(STOP)) ** 0.92)


def align(words, segs):
    """Split the words over the spoken segments so that each one gets the share its length can hold."""
    while len(segs) > len(words):
        k = min(range(len(segs) - 1), key=lambda i: segs[i + 1][0] - segs[i][1])
        segs[k:k + 2] = [[segs[k][0], segs[k + 1][1]]]
    ws = [weight(w) for w in words]
    pre = [0.0]
    for x in ws:
        pre.append(pre[-1] + x)
    rate = sum(b - a for a, b in segs) / pre[-1]
    n, m, inf = len(words), len(segs), 1e18
    best = [[inf] * (n + 1) for _ in range(m + 1)]
    back = [[0] * (n + 1) for _ in range(m + 1)]
    best[0][0] = 0
    for k in range(1, m + 1):
        d = segs[k - 1][1] - segs[k - 1][0]
        for j in range(k, n - (m - k) + 1):
            for i in range(k - 1, j):
                if best[k - 1][i] >= inf:
                    continue
                skipped = sum(1 for q in range(i, j - 1) if words[q][-1] in STOP)
                c = best[k - 1][i] + ((pre[j] - pre[i]) * rate - d) ** 2 / (d + 0.3) \
                    + (0 if words[j - 1][-1] in STOP or j == n else 0.3) + 0.6 * skipped \
                    + (0.25 if words[j - 1] in LEAN else 0) + (0.25 if i and words[i] in TAIL else 0)
                if c < best[k][j]:
                    best[k][j], back[k][j] = c, i
    cuts, j = [], n
    for k in range(m, 0, -1):
        cuts.append((back[k][j], j))
        j = back[k][j]
    out = []
    for (i, j), (a, b) in zip(reversed(cuts), segs):
        cur, total = a, pre[j] - pre[i]
        for q in range(i, j):
            e = cur + (b - a) * ws[q] / total
            out.append({"word": words[q], "start": round(cur, 3), "end": round(e, 3)})
            cur = e
    return out


def captions(ws):
    n, inf = len(ws), 1e18
    best, back = [inf] * (n + 1), [0] * (n + 1)
    best[0] = 0
    for j in range(1, n + 1):
        for i in range(max(0, j - 7), j):
            size = j - i
            if size < 3 and n >= 3:
                continue
            c = best[i] + abs(size - 4.6) * 0.25
            if ws[j - 1]["word"][-1] not in STOP:
                c += 1.4 if j == n or ws[j]["start"] - ws[j - 1]["end"] < 0.1 else 0.25
            for q in range(i, j - 1):
                if ws[q]["word"][-1] in ".؟!?":
                    c += 3
                elif ws[q]["word"][-1] in STOP and 0 < q - i:
                    c += 0.5
                elif ws[q + 1]["start"] - ws[q]["end"] > 0.45:
                    c += 0.8
            if ws[j - 1]["word"] in LEAN or (i and ws[i]["word"] in TAIL):
                c += 0.8
            if sum(len(w["word"]) + 1 for w in ws[i:j]) > 44:
                c += 1
            if c < best[j]:
                best[j], back[j] = c, i
    out, j = [], n
    while j:
        i = back[j]
        out.append({"start": ws[i]["start"], "end": ws[j - 1]["end"], "words": ws[i:j]})
        j = i
    return out[::-1]


def digest(wav):
    return hashlib.sha256(wav.read_bytes()).hexdigest()


def tighten(wav, level, longest=1.0, keep=.75):
    """Performance tags can leave pauses of 2 seconds or more. Shortens only silence, never words."""
    with wave.open(str(wav), "rb") as r:
        q, raw = r.getparams(), r.readframes(r.getnframes())
    size, dur = q.sampwidth * q.nchannels, q.nframes / q.framerate
    segs = speech_segments(wav, dur, level)
    out, pos = [], 0.0
    for (_, a), (b, _) in zip(segs, segs[1:]):
        if b - a > longest:
            out.append(raw[int(pos * q.framerate) * size:int((a + keep * .5) * q.framerate) * size])
            pos = b - keep * .5
    if not out:
        return
    out.append(raw[int(pos * q.framerate) * size:])
    with wave.open(str(wav), "wb") as w:
        w.setparams(q)
        w.writeframes(b"".join(out))
    print(f"shortened {len(out) - 1} long pauses")


def breathe(p, wav):
    """Widens the pause after the hook. The untouched recording stays in voice-original.wav."""
    ws = load(p / "timings.json")["words"]
    d = drop_time(p)
    if d is None or load(p / "video.json").get("drop", "auto") != "auto":
        return False
    i = next(k for k, w in enumerate(ws) if w["start"] > d)
    a, b = ws[i - 1]["end"], ws[i]["start"]
    if b - a >= BREATH - .02 or b - a < .12:
        return False
    with wave.open(str(wav), "rb") as r:
        q, raw = r.getparams(), r.readframes(r.getnframes())
    size = q.sampwidth * q.nchannels
    cut = int((a * .3 + b * .7) * q.framerate) * size
    with wave.open(str(wav), "wb") as w:
        w.setparams(q)
        w.writeframes(raw[:cut] + bytes(int((BREATH - (b - a)) * q.framerate) * size) + raw[cut:])
    return True


def main(first=True):
    p = project_dir()
    wav = p / "assets" / "voice.wav"
    keep = p / "assets" / "voice-original.wav"
    if first:
        old = load(p / "timings.json").get("breath") if (p / "timings.json").exists() else None
        if keep.exists() and old and old == digest(wav):
            shutil.copy(keep, wav)  # a second run starts again from the untouched recording
        else:
            shutil.copy(wav, keep)
        tighten(wav, float(loudness(wav)["input_i"]))
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                str(wav)], capture_output=True, text=True, check=True).stdout)
    words = (p / "script.txt").read_text(encoding="utf-8").split()
    ws = align(words, speech_segments(wav, dur, float(loudness(wav)["input_i"])))
    caps = captions(ws)
    (p / "timings.json").write_text(json.dumps({"duration": round(dur, 3), "words": ws, "captions": caps, "breath": digest(wav)},
                                               ensure_ascii=False, indent=1), encoding="utf-8")
    if first and (p / "video.json").exists() and breathe(p, wav):
        return main(first=False)
    print(f"duration={dur:.2f}s words={len(ws)} captions={len(caps)}")
    for c in caps:
        print(f"{c['start']:6.2f} {c['end']:6.2f}  {' '.join(w['word'] for w in c['words'])}")


if __name__ == "__main__":
    main()
