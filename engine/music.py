"""Composes an original background track for one video. Usage: python3 engine/music.py <project_dir> <mood> [seed]
The track is as long as the voice, its first strong bar lands on the drop, it grows towards the answer and ends with the video.
The same seed gives the same track; without a seed the script text is the seed, so every video sounds different.
Moods: inspiring, tech, story, playful, calm, news, luxury, oriental"""
import json
import random
import shutil
import subprocess
import sys
import zlib
from common import REPO, drop_time, load, loudness, project_dir

MAJ, MIN, HIJ = [0, 2, 4, 5, 7, 9, 11], [0, 2, 3, 5, 7, 8, 10], [0, 1, 4, 5, 7, 8, 10]
# bpm range, scale, chord roots as scale degrees, then instrument choices as (bank, program). Drums name a pattern below.
MOODS = {
    "inspiring": dict(bpm=(92, 108), scale=MAJ, prog=[(0, 4, 5, 3), (5, 3, 0, 4), (0, 2, 5, 3), (3, 4, 5, 0), (3, 0, 4, 5)],
                      arp=[(0, 0), (0, 25), (12, 0), (0, 46)], pad=[(0, 49), (0, 48), (0, 89)], bass=[(0, 33), (0, 43)], lead=[(0, 60), (0, 40), (0, 11)], drums=["drive", "march"]),
    "tech": dict(bpm=(104, 120), scale=MIN, prog=[(0, 5, 2, 6), (0, 3, 5, 6), (5, 6, 0, 0), (0, 2, 6, 5)],
                 arp=[(0, 28), (0, 90), (0, 5), (0, 108)], pad=[(0, 50), (0, 95), (0, 89)], bass=[(0, 38), (0, 39)], lead=[(0, 98), (0, 88), (0, 4)], drums=["electro", "drive"]),
    "story": dict(bpm=(72, 88), scale=MIN, prog=[(0, 5, 3, 4), (0, 6, 5, 4), (0, 3, 0, 4), (5, 2, 6, 0)],
                  arp=[(0, 42), (0, 0), (0, 45)], pad=[(0, 49), (0, 52), (0, 44)], bass=[(0, 43)], lead=[(0, 68), (0, 42), (0, 73)], drums=["taiko"]),
    "playful": dict(bpm=(108, 124), scale=MAJ, prog=[(0, 5, 3, 4), (0, 3, 0, 4), (0, 3, 1, 4), (0, 2, 3, 4)],
                    arp=[(0, 45), (0, 12), (8, 24)], pad=[(0, 21), (0, 53)], bass=[(0, 32), (0, 58)], lead=[(0, 78), (0, 9), (0, 71)], drums=["clap", "shuffle"]),
    "calm": dict(bpm=(62, 74), scale=MAJ, prog=[(0, 3, 5, 4), (0, 5, 3, 0), (3, 0, 4, 5), (0, 2, 3, 3)],
                 arp=[(0, 46), (0, 0), (0, 24)], pad=[(0, 89), (0, 49), (0, 52)], bass=[(0, 43)], lead=[(0, 73), (0, 75), (0, 42)], drums=[None]),
    "news": dict(bpm=(104, 116), scale=MIN, prog=[(0, 0, 5, 6), (0, 5, 6, 0), (0, 3, 6, 5), (0, 6, 5, 6)],
                 arp=[(0, 12), (0, 28), (0, 45)], pad=[(0, 48), (0, 50)], bass=[(0, 38), (0, 33)], lead=[(0, 11), (0, 88), (0, 98)], drums=["pulse", "electro"]),
    "luxury": dict(bpm=(76, 90), scale=MIN, prog=[(3, 6, 2, 5), (0, 3, 5, 4), (5, 4, 0, 0), (1, 4, 0, 5)],
                   arp=[(0, 4), (8, 4), (0, 26)], pad=[(0, 89), (0, 50)], bass=[(0, 32), (0, 35)], lead=[(0, 59), (0, 11), (0, 66)], drums=["brush", "lofi"]),
    "oriental": dict(bpm=(88, 104), scale=None, prog=[(0, 1, 0, 6), (0, 0, 1, 0), (0, 3, 1, 0), (0, 6, 1, 0)],  # hijaz; nahawand uses the story chords
                    
                     arp=[(0, 15), (0, 107), (0, 24)], pad=[(0, 49), (0, 44)], bass=[(0, 43), (0, 32)], lead=[(0, 75), (0, 40), (0, 77)], drums=["maqsum", "malfuf"]),
}
# 16 steps a bar: (drum key, steps, velocity). The number after the name is the lowest intensity that plays it.
KITS = {
    "drive": (0, [(36, "x.......x.x.....", .8, 1), (38, "....x.......x...", .6, 2), (42, "x.x.x.x.x.x.x.x.", .32, 1), (46, "..............x.", .35, 3)]),
    "march": (48, [(36, "x.......x.......", .8, 1), (38, "x..xx..xx..xx.xx", .28, 2), (59, "........x.......", .25, 3)]),
    "electro": (24, [(36, "x...x...x...x...", .75, 1), (39, "....x.......x...", .45, 2), (42, "..x...x...x...x.", .4, 1), (44, "x.xxx.xxx.xxx.xx", .2, 3)]),
    "pulse": (25, [(36, "x.....x.x.......", .75, 1), (37, "....x.......x...", .5, 2), (42, "x.xxx.xxx.xxx.xx", .26, 1)]),
    "taiko": (48, [(36, "x.....x...x.....", .8, 1), (41, "............x.x.", .55, 2), (38, "..............xx", .3, 3)]),
    "clap": (0, [(36, "x.......x.......", .7, 1), (39, "....x.......x...", .5, 1), (70, "x.x.x.x.x.x.x.x.", .35, 1), (54, "..x...x...x...x.", .3, 3)]),
    "shuffle": (40, [(36, "x.....x.x.......", .65, 1), (38, "....x..x....x...", .45, 1), (70, "x.xxx.xxx.xxx.xx", .3, 2)]),
    "brush": (40, [(36, "x.........x.....", .55, 1), (38, "....x.......x..x", .4, 1), (51, "x...x.x.x...x.x.", .3, 2)]),
    "lofi": (0, [(36, "x......x..x.....", .65, 1), (37, "....x.......x...", .5, 1), (42, "x.x.x.x.x.x.x.x.", .24, 1)]),
    "maqsum": (0, [(64, "x.......x.......", .95, 1), (60, "..x...x.....x...", .7, 1), (61, "...x.......x.xx.", .35, 2), (54, "x...x...x...x...", .25, 3)]),
    "malfuf": (0, [(64, "x.......x.......", .95, 1), (60, "...x..x....x..x.", .65, 1), (61, "..x..x....x..x..", .3, 2)]),
}


def compose(mood, seed, dur, drop):
    r, m = random.Random(seed), dict(MOODS[mood])
    scale = m["scale"] or r.choice([HIJ, HIJ, MIN])
    if mood == "oriental" and scale is MIN:
        m["prog"] = MOODS["story"]["prog"]
    root = r.choice([-5, -4, -3, -2, 0, 1, 2, 3, 4])
    want = r.uniform(*m["bpm"])
    bar, first = 240 / want, 0.0
    if drop:  # whole bars before the drop, so its hit is a downbeat; the speed moves a little to fit
        n = max(1, round(drop / bar))
        bar = min((drop / k for k in (n, n + 1, max(1, n - 1))), key=lambda b: abs(b - 240 / want))
        if not 240 / m["bpm"][1] * .9 < bar < 240 / m["bpm"][0] * 1.12:
            bar, first = 240 / want, drop % (240 / want) - 240 / want
    prog = r.choice(m["prog"])
    lift = r.choice([p for p in m["prog"] if p != prog])
    arp, pad, bass, lead = (r.choice(m[k]) for k in ("arp", "pad", "bass", "lead"))
    kit = r.choice(m["drums"])
    notes, end = [], dur + 1.5

    def deg(d, octave=0):
        return 60 + root + octave * 12 + scale[d % 7] + 12 * (d // 7)

    def add(ch, t, d, key, v, loose=.006):
        t = max(0, t + r.uniform(-loose, loose))
        if t < end - .1:
            notes.append((ch, t, max(.05, min(d, end - t)), key, max(.05, min(1, v * r.uniform(.9, 1.08)))))

    bars, t = [], first
    while t < dur - .6 * bar:
        bars.append(t)
        t += bar
    start = next((i for i, b in enumerate(bars) if b >= (drop or 0) - .05), 0)
    body = len(bars) - start
    calm, peak = start + round(body * .56), start + round(body * .64)
    step = bar / 16
    shape = r.choice([(0, 2, 1, 2), (0, 1, 2, 1), (0, 2, 4, 2), (2, 1, 0, 1), (0, 1, 2, 3)])  # chord notes the arpeggio walks through
    grid = r.choice([2, 2, 4, 1]) if mood in ("tech", "news") else r.choice([2, 2, 4])
    if mood == "calm":
        grid = 4
    skip = r.randrange(16)
    motif = [(r.choice([0, 2, 4, 6, 8]), r.choice([0, 1, 2, 4])) for _ in range(3)]
    if mood == "oriental":  # neighbouring notes, the way a maqam moves
        motif = list(zip(r.choice([(4, 3, 2), (2, 1, 0), (0, 1, 2), (2, 3, 2), (3, 2, 1)]), (0, 1, 0)))
    for i, b in enumerate(bars):
        last = i == len(bars) - 1
        lev = 0 if i < start else 0 if calm <= i < peak else 3 if i >= peak else 1 if i < start + max(2, body // 4) else 2
        seq = lift if i >= peak else prog
        c = 0 if last else seq[(i - (peak if i >= peak else start)) % 4]
        chord = [c, c + 2, c + 4]
        if mood == "luxury":
            chord.append(c + 6)
        hold = end - b if last else bar
        for d in chord:  # pad, kept inside one octave so chords flow
            k = deg(d) - 12 * ((deg(d) - 57) // 12)
            add(1, b, hold * 1.02, k, .5 + .1 * lev, .012)
        if last:
            for j, d in enumerate(chord + [c + 7]):
                add(0, b + j * step * .5, hold, deg(d), .6)
            add(2, b, hold, deg(0, -2) if deg(0, -2) >= 33 else deg(0, -1), .7)
            if kit:
                add(9, b, 2, 49, .35)
            continue
        for s in range(0, 16, grid):  # arpeggio
            if lev == 0 and s % (grid * 2) and mood != "calm":
                continue
            if s == skip and lev < 3:
                continue
            q = shape[(s // grid) % len(shape)]
            d = (chord + [c + 7, c + 9])[min(q, len(chord) + 1)]
            add(0, b + s * step, step * grid * (2.5 if mood in ("calm", "inspiring", "luxury") else 1.4), deg(d, 1 if lev == 3 and s % 8 == 0 else 0),
                (.72 if s % 8 == 0 else .55) + .05 * lev)
        low = deg(c, -2)
        low += 12 if low < 31 else 0
        if lev >= 1:  # bass
            for s in {1: (0,), 2: (0, 8), 3: (0, 6, 8, 14)}[lev] if mood not in ("tech", "news") else {1: (0, 8), 2: (0, 6, 8, 14), 3: range(0, 16, 2)}[lev]:
                add(2, b + s * step, step * (12 if lev == 1 else 4 if lev == 2 else 2.2), low + (7 if s == 14 and r.random() < .4 else 0), .75)
        elif i >= start:
            add(2, b, bar, low, .55)
        if lev >= 2 or (mood in ("oriental", "calm", "story") and lev == 1 and i % 2):  # a short answer phrase, not a constant melody
            if (i - start) % 4 in ((0, 1, 2) if lev == 3 else (1, 3)):
                for j, (s, d) in enumerate(motif):
                    s2 = s + j * 4 if s + j * 4 < 16 else 14
                    add(3, b + s2 * step, step * (5 if j == 2 else 3), deg(c + d + ((i // 4) % 2 if j == 1 else 0), 1 if lead[1] not in (42, 60, 66, 59) else 0), .62)
        if kit and lev >= 1:
            fill = i + 1 in (peak, calm) or (i - start) % 8 == 7
            for key, pat, v, need in KITS[kit][1]:
                if lev >= need:
                    for s, x in enumerate(pat):
                        if x == "x":
                            add(9, b + s * step, .3, key, v * (.9 if s % 4 else 1), .004)
            if fill:
                for s in (12, 13, 14, 15):
                    add(9, b + s * step, .2, {48: 41, 40: 38}.get(KITS[kit][0], 45 if mood != "oriental" else 60), .3 + .08 * (s - 12))
            if i in (start, peak):
                add(9, b, 2.5, 49, .45)
    lines = [f"E {end:.3f}", f"C 0 {arp[0]} {arp[1]} -21 {r.choice([-.3, .3])} .5", f"C 1 {pad[0]} {pad[1]} -25 0 .7", f"C 2 {bass[0]} {bass[1]} -20 0 .05",
             f"C 3 {lead[0]} {lead[1]} -23 {r.choice([-.25, .25])} .8", f"C 9 128 {KITS[kit][0] if kit else 0} -20 0 .22"]
    lines += [f"N {c} {t:.4f} {d:.4f} {k} {v:.3f}" for c, t, d, k, v in notes]
    return "\n".join(lines), dict(bpm=round(240 / bar, 1), key=root, scale={id(MAJ): "major", id(MIN): "minor", id(HIJ): "hijaz"}[id(scale)], arp=arp, pad=pad, lead=lead, drums=kit, bars=len(bars), first=round(first % bar, 4), peak=round(bars[min(peak, len(bars) - 1)], 1))


def main():
    p = project_dir()
    if len(sys.argv) < 3 or sys.argv[2] not in MOODS:
        sys.exit("Choose a mood: " + ", ".join(MOODS))
    mood, src = sys.argv[2], REPO / "music"
    seed = sys.argv[3] if len(sys.argv) > 3 else str(zlib.crc32((p / "script.txt").read_bytes()) if (p / "script.txt").exists() else 1)
    if not shutil.which("gcc"):
        sudo = [] if __import__("os").geteuid() == 0 else ["sudo"]
        subprocess.run(sudo + ["apt-get", "install", "-y", "-qq", "gcc", "libc6-dev"], check=False)
    work = p / "music-work"
    work.mkdir(exist_ok=True)
    subprocess.run(["gcc", "-O2", "-w", "-o", str(work / "render"), str(src / "render.c"), "-lm"], check=True)
    dur = load(p / "timings.json")["duration"]
    text, info = compose(mood, f"{mood}-{seed}", dur, drop_time(p))
    (work / "notes.txt").write_text(text, encoding="utf-8")
    subprocess.run([str(work / "render"), str(src / "instruments.sf2"), str(work / "notes.txt"), str(work / "out.f32")], check=True)
    raw = ["-f", "f32le", "-ar", "48000", "-ac", "2", "-i"]
    (p / "assets").mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", *raw, str(work / "out.f32"), str(work / "mix.wav")], check=True)
    gain = -16 - float(loudness(work / "mix.wav")["input_i"])  # one gain for the whole track keeps its rise and fall
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(work / "mix.wav"), "-af",
                    f"highpass=f=35,volume={gain:.2f}dB,alimiter=limit=0.84:attack=4:release=80:level=disabled,afade=t=out:st={dur - 1.2:.2f}:d=1.6",
                    "-ar", "48000", "-b:a", "192k", str(p / "assets" / "music.mp3")], check=True)
    (p / "assets" / "music.json").write_text(json.dumps({"beat": round(60 / info["bpm"], 5), "first": info["first"]}))  # so pictures can follow the beat
    shutil.rmtree(work)
    print(f"music: mood={mood} seed={seed}", " ".join(f"{k}={v}" for k, v in info.items()))


if __name__ == "__main__":
    main()
