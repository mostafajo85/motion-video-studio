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
from common import REPO, load, project_dir

MODEL = "gemini-3.1-flash-tts-preview"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
DEFAULT_STYLE = ("Speak in natural, simple Egyptian Arabic with a warm, friendly, and confident tone. "
                 "Keep a clear, steady, conversational pace suitable for an educational short video, "
                 "without rushing or being overly dramatic. Read only the following text:")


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
    for part in data.get("candidates", [{}])[0].get("content", {}).get("parts", []):
        if "inlineData" in part:
            return part["inlineData"]
    raise RuntimeError("The reply has no audio")


def speak(text, voice, style, out):
    for attempt in (1, 2):
        try:
            audio = request(text, voice, style)
            break
        except (urllib.error.URLError, RuntimeError, TimeoutError) as e:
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
        todo = [f for f in sorted((p / "voice-parts").glob("*.txt")) if not f.with_suffix(".wav").exists()]
        for i, f in enumerate(todo):
            if i:
                time.sleep(21)  # stay under the free limit per minute
            speak(f.read_text(encoding="utf-8").strip(), voice, style, f.with_suffix(".wav"))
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
    speak(text, voice, style, p / "assets" / "voice.wav")


if __name__ == "__main__":
    main()
