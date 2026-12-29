"""Mixes voice, music and sound effects, then writes the video. Usage: python3 engine/mix.py <project_dir> [output_name]
Effects come from video.json: {"sfx": [{"file": "whoosh.wav", "t": 1.2, "db": 0}]}. Music: assets/music.mp3, made by engine/music.py or supplied by the owner"""
import random
import subprocess
import sys
import wave
import zlib
from common import FPS, HOOK_SOUNDS, REPO, drop_time, hook_sound, load, loudness, project_dir

p = project_dir()
out = p / f"{sys.argv[2] if len(sys.argv) > 2 else 'video'}.mp4"
dur, voice, music = load(p / "timings.json")["duration"], p / "assets" / "voice.wav", p / "assets" / "music.mp3"
sfx, drop = load(p / "video.json").get("sfx", []), drop_time(p)
if drop:  # the lift out of the hook; other effects stay out of its way
    exit_name = hook_sound(p)
    up, hit, up_db, hit_db = HOOK_SOUNDS[exit_name]
    with wave.open(str(REPO / "sfx" / up)) as w:
        length = w.getnframes() / w.getframerate()
    reserved = {name for pair in HOOK_SOUNDS.values() for name in pair[:2]}
    sfx = [s for s in sfx if s["file"] not in reserved and not drop - .7 < s["t"] < drop + .5]
    sfx += [{"file": up, "t": max(0, drop - length), "skip": max(0, length - drop), "db": up_db, "rate": 1}, {"file": hit, "t": drop, "db": hit_db}]
sfx.sort(key=lambda s: s["t"])
for s in sfx:
    if not (REPO / "sfx" / s["file"]).exists():
        sys.exit(f"unknown effect {s['file']}. Available: {', '.join(sorted(f.name for f in (REPO / 'sfx').glob('*.wav')))}")


def run(cmd):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit("ffmpeg failed: " + r.stderr[-800:])


inputs = ["-i", str(voice)]
gain = -16 - float(loudness(voice)["input_i"])
f = [f"[0:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=75,volume={gain:.2f}dB,"
     f"dynaudnorm=f=300:g=11:p=0.6:m=2.8:t=0.02,"  # lifts whispered lines so they are not lost on a phone
     f"acompressor=threshold=-20dB:ratio=2.5:attack=12:release=180:makeup=1.5dB,apad,atrim=0:{dur}[{'vo' if music.exists() else 'v'}]"]
labels, n = ["[v]"], 1
vary = random.Random(zlib.crc32(voice.read_bytes()))  # effects are tuned a little differently in every video
if music.exists():
    inputs += ["-stream_loop", "-1", "-i", str(music)]
    f.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{dur},volume={-34 - float(loudness(music)['input_i']):.2f}dB,"
             f"afade=t=in:d=1,afade=t=out:st={max(0, dur - 1.8):.2f}:d=1.8"
             # quiet under the hook, silent for a breath, then full from the drop
             + (f",volume=0.5:enable='lt(t,{drop - .4:.3f})',volume=0:enable='between(t,{drop - .4:.3f},{drop:.3f})'" if drop else "") + "[m0]")
    # the music steps back while someone speaks and rises in the pauses
    f.append("[vo]asplit=2[v][key];[m0]volume=4dB[m1];[m1][key]sidechaincompress=threshold=0.02:ratio=5:attack=40:release=420:makeup=1[m]")
    labels.append("[m]")
    n += 1
for s in sfx:
    inputs += ["-i", str(REPO / "sfx" / s["file"])]
    ms = round(s["t"] * 1000)
    rate = s.get("rate") or vary.uniform(.9, 1.12)
    f.append(f"[{n}:a]atrim=start={s.get('skip', 0):.3f},asetpts=PTS-STARTPTS,aresample=48000,asetrate={round(48000 * rate)},aresample=48000,aformat=channel_layouts=stereo,volume={s.get('db', 0) - 10}dB,adelay={ms}:all=1[x{n}]")
    labels.append(f"[x{n}]")
    n += 1
f.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=first,alimiter=limit=0.9:level=disabled[o]")
run(inputs + ["-filter_complex", ";".join(f), "-map", "[o]", "-c:a", "pcm_s16le", str(p / "premix.wav")])
target = -14.0
for attempt in range(3):
    m = loudness(p / "premix.wav", target)
    lift = target - float(m["input_i"])
    run(["-i", str(p / "premix.wav"), "-af", f"volume={lift:.2f}dB,alimiter=limit=0.8:attack=3:release=60:level=disabled",
         "-ar", "48000", "-c:a", "pcm_s16le", str(p / "mix.wav")])
    run(["-framerate", str(FPS), "-i", str(p / "frames" / "%05d.jpg"), "-i", str(p / "mix.wav"), "-c:v", "libx264", "-preset", "medium",
         "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", str(dur), "-movflags", "+faststart", str(out)]
        if attempt == 0 else ["-i", str(p / "mix.wav"), "-i", str(out), "-map", "1:v", "-map", "0:a", "-c:v", "copy", "-c:a", "aac",
                              "-b:a", "192k", "-t", str(dur), "-movflags", "+faststart", str(p / "fixed.mp4")])
    if attempt:
        (p / "fixed.mp4").replace(out)
    got = loudness(out)
    if abs(float(got["input_i"]) + 14) <= .6:
        break
    target += -14 - float(got["input_i"])
black = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(out), "-vf", "blackdetect=d=0.2", "-an", "-f", "null", "-"],
                       capture_output=True, text=True).stderr.count("black_start")
print(f"{out}\nduration={dur:.2f}s loudness={got['input_i']} LUFS peak={got['input_tp']} dBTP effects={len(sfx)} "
      f"drop={drop} hookSound={exit_name if drop else 'none'} music={'yes' if music.exists() else 'no'} black_parts={black}")
