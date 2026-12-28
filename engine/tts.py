"""Voice-over with Gemini TTS. Usage: python3 engine/tts.py <project_dir> [voice] [--parts]
Reads script.txt (or voice-script.txt, the same words with [tags]), writes assets/voice.wav. The key comes only from GEMINI_API_KEY."""
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import wave
import voice_parts
from common import REPO, load, project_dir

MODEL = "gemini-3.1-flash-tts-preview"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
DEFAULT_STYLE = ("Speak in natural, simple Egyptian Arabic with a warm, friendly, and confident tone. "
                 "Keep a clear, steady, conversational pace suitable for an educational short video, "
                 "without rushing or being overly dramatic. Read only the following text:")


class Blocked(RuntimeError):
    """The model answered without audio, for example finishReason SAFETY. It can happen on harmless text."""


def request(text, voice, style):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("GEMINI_API_KEY is not set. Add the Network Secret in Antigravity settings first.")
    body = {"contents": [{"parts": [{"text": style + "\n" + text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=240) as r:
        data = json.load(r)
    first = (data.get("candidates") or [{}])[0]
    for part in first.get("content", {}).get("parts", []):
        if "inlineData" in part:
            return part["inlineData"]
    reason = first.get("finishReason") or data.get("promptFeedback", {}).get("blockReason") or "unknown"
    raise Blocked(f"no audio, reason: {reason}")


def short_style(style):
    """Only the first sentence, which names the dialect: a long acting note can also trip the filter."""
    return re.split(r"(?<=\.)\s", style)[0].rstrip(".:") + ". Read only the following text:"


def speak(text, voice, style, out):
    for attempt in (1, 2):
        try:
            audio = request(text, voice, style)
            break
        except Blocked:
            raise
        except (urllib.error.URLError, TimeoutError) as e:
            detail = e.read().decode(errors="replace")[:500] if isinstance(e, urllib.error.HTTPError) else ""
            print(f"attempt {attempt} failed: {e} {detail}", flush=True)
            if attempt == 2:
                sys.exit(1)
            time.sleep(60)
    m = re.search(r"rate=(\d+)", audio.get("mimeType", ""))
    rate = int(m.group(1)) if m else 24000
    raw = base64.b64decode(audio["data"])
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(raw)
    print(f"{out} {len(raw) / 2 / rate:.2f}s voice={voice}", flush=True)


def first_that_works(tries, voice, out):
    for i, (name, text, style) in enumerate(tries):
        if i:
            time.sleep(21)  # stay under the free limit per minute
        try:
            speak(text, voice, style, out)
            print(f"voice made with: {name}", flush=True)
            return True
        except Blocked as e:
            print(f"{name}: {e}", flush=True)
    return False


def no_tags(text):
    return " ".join(re.sub(r"\[[^\]]*\]", " ", text).split())


def record_parts(p, voice, style):
    todo = [f for f in sorted((p / "voice-parts").glob("*.txt")) if not f.with_suffix(".wav").exists()]
    for i, f in enumerate(todo):
        if i:
            time.sleep(21)
        text = f.read_text(encoding="utf-8").strip()
        tries = [(f"{f.stem} with its tag", text, style), (f"{f.stem} without a tag", no_tags(text), short_style(style))]
        if not first_that_works(tries, voice, f.with_suffix(".wav")):
            sys.exit(f"part {f.stem} is refused every time. Reword its sentence in script.txt and voice-script.txt")


def main():
    parts = "--parts" in sys.argv
    if parts:
        sys.argv.remove("--parts")
    p = project_dir()
    voice = sys.argv[2] if len(sys.argv) > 2 else "Charon"
    known = load(REPO / "engine" / "voices.json")
    if voice not in known:
        sys.exit("unknown voice. Choose: " + ", ".join(f"{k} ({v['gender']}, {v['tone']})" for k, v in known.items()))
    sf = p / "voice-style.txt"
    style = sf.read_text(encoding="utf-8").strip() if sf.exists() else DEFAULT_STYLE
    if parts:  # one request per performance tag, after: voice_parts.py split --keep-qaf
        record_parts(p, voice, style)
        print("now run: python3 engine/voice_parts.py join", p)
        return
    text = (p / "script.txt").read_text(encoding="utf-8").strip()
    acted = p / "voice-script.txt"  # the same words with performance tags such as [whispers]
    if acted.exists():
        said = acted.read_text(encoding="utf-8").strip()
        if re.sub(r"\[[^\]]*\]", " ", said).split() != text.split():
            sys.exit("voice-script.txt must have exactly the words of script.txt, plus [tags]")
        text = said
    (p / "timings.json").unlink(missing_ok=True)  # a new recording needs new timings
    out = p / "assets" / "voice.wav"
    name = "all the tags in one request" if acted.exists() else "plain text"
    if first_that_works([(name, text, style), (name + ", short style", text, short_style(style))], voice, out):
        return
    if not acted.exists():
        sys.exit("The text is refused every time. Reword the sentence that may look sensitive.")
    print("one request per tag instead", flush=True)
    voice_parts.split(p, keep_qaf=True)
    record_parts(p, voice, style)
    voice_parts.join(p)


if __name__ == "__main__":
    main()
