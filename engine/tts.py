"""Voice-over with Gemini TTS. Usage: python3 engine/tts.py <project_dir> [voice] [--parts | --show]
Reads script.txt (or voice-script.txt, the same words with [tags]), writes assets/voice.wav. The key comes only from GEMINI_API_KEY.
--show prints the request without sending it."""
import base64
import io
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

MODELS = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"]  # the second one only when today's free requests of the first are used up
API = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
DEFAULT_STYLE = ("Speak in natural, simple Egyptian Arabic with a warm, friendly, and confident tone. "
                 "Keep a clear, steady, conversational pace suitable for an educational short video, "
                 "without rushing or being overly dramatic.")
# Gemini 3.8 reads "text" word for word. How a sentence is acted goes to its own style field,
# and only short sounds stay inside the text, in angle brackets. The scripts keep one spelling, [like this], for every voice tool.
SOUNDS = {"sigh": "sigh", "sighs": "sigh", "laugh": "laugh", "chuckle": "chuckle", "chuckles": "chuckle", "giggle": "giggle", "gasp": "gasp",
          "breath": "breath", "exhales": "exhales", "cough": "cough", "short pause": "short pause", "long pause": "long pause"}
ACTING = {"laughs": "amused, laughing while speaking"}
# A whisper loses against words like "confident" or "steady" in the same note, so it gets a note of its own.
ALONE = {"whispers": "Whisper the whole line: breathy, very quiet, no full voice at all, as if telling a secret close to the microphone."}


class Blocked(RuntimeError):
    """The model answered without audio, for example finishReason SAFETY. It can happen on harmless text."""


class Quota(RuntimeError):
    """No free requests left for this model today."""


def clean_style(style):
    """Older voice-style.txt files end with an order that belonged inside the text."""
    return re.sub(r"\s*Read only the following text:?\s*$", "", style.strip())


def pieces(text, style):
    """[intense] first sentence. [calm] second one. -> one part for each tag, with its own acting."""
    out, mood, words = [], "", ""
    for bit in re.split(r"(\[[^\]]*\])", text):
        tag = bit[1:-1].strip().lower() if bit.startswith("[") and bit.endswith("]") else None
        if tag is None:
            words += bit
        elif tag in SOUNDS:
            words += f" <{SOUNDS[tag]}> "
        else:
            if words.strip():
                out.append((mood, " ".join(words.split())))
            mood, words = ACTING.get(tag, tag), ""
    if words.strip():
        out.append((mood, " ".join(words.split())))
    note = lambda m: f"{ALONE[m]} {re.split(r' with ', short_style(style))[0].rstrip('.')}." if m in ALONE else f"{style} This part: {m}." if m else style
    return [{"text": t, "speechMetadata": {"style": note(m)}} for m, t in out]


def body(text, voice, style):
    return {"contents": [{"role": "user", "parts": pieces(text, style)}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}


def request(text, voice, style, model):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("GEMINI_API_KEY is not set. Add the Network Secret in Antigravity settings first.")
    req = urllib.request.Request(API.format(model), data=json.dumps(body(text, voice, style)).encode(), method="POST",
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
    return re.split(r"(?<=\.)\s", style)[0].rstrip(".:") + "."


def attempt(text, voice, style, model):
    for n in (1, 2):
        try:
            return request(text, voice, style, model)
        except (urllib.error.URLError, TimeoutError) as e:
            code = getattr(e, "code", None)
            detail = e.read().decode(errors="replace")[:500] if code else ""
            print(f"{model} attempt {n} failed: {e} {detail}", flush=True)
            if code == 429 and (n == 2 or "PerDay" in detail or "per day" in detail):
                raise Quota(model)
            if n == 2 or code in (400, 401, 403, 404):
                sys.exit(1)
            time.sleep(60)


def speak(text, voice, style, out):
    while True:
        try:
            audio = attempt(text, voice, style, MODELS[0])
            break
        except Quota:
            if len(MODELS) == 1:
                sys.exit("No free voice requests left today. Try again tomorrow, or use a recording.")
            MODELS.pop(0)
            print(f"NOTE using {MODELS[0]} instead: say so in the report", flush=True)
    raw = base64.b64decode(audio["data"])
    if raw[:4] == b"RIFF":  # 3.8 answers with a complete WAV file
        with wave.open(io.BytesIO(raw)) as w:
            rate, width, channels = w.getframerate(), w.getsampwidth(), w.getnchannels()
            raw = w.readframes(w.getnframes())
        if (width, channels) != (2, 1):
            sys.exit(f"unexpected audio: {channels} channels, {width * 8} bit")
    else:
        m = re.search(r"rate=(\d+)", audio.get("mimeType", ""))
        rate = int(m.group(1)) if m else 24000
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(raw)
    print(f"{out} {len(raw) / 2 / rate:.2f}s voice={voice} model={MODELS[0]}", flush=True)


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
    parts, show = "--parts" in sys.argv, "--show" in sys.argv
    sys.argv[:] = [x for x in sys.argv if x not in ("--parts", "--show")]
    p = project_dir()
    voice = sys.argv[2] if len(sys.argv) > 2 else "Charon"
    known = load(REPO / "engine" / "voices.json")
    if voice not in known:
        sys.exit("unknown voice. Choose: " + ", ".join(f"{k} ({v['gender']}, {v['tone']})" for k, v in known.items()))
    sf = p / "voice-style.txt"
    style = clean_style(sf.read_text(encoding="utf-8")) if sf.exists() else DEFAULT_STYLE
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
    if show:  # for agents that reach Gemini through a connector: send exactly this, save the audio as assets/voice.wav
        print(json.dumps({"url": API.format(MODELS[0]), "body": body(text, voice, style)}, ensure_ascii=False, indent=1))
        return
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
