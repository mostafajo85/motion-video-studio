"""Works out how far away everything in a picture is, so the camera can move inside it. Usage: python3 engine/depth.py <project_dir>
Writes assets/depth/<name>.png for every picture in assets/images. Uses MiDaS small (MIT licence, about 64 MB, downloaded once).
Without it the video still works: the player then moves the picture as one flat piece."""
import subprocess
import sys
from pathlib import Path
from browser import OWN, fetch
from common import project_dir

URL = "https://github.com/isl-org/MiDaS/releases/download/v2_1/model-small.onnx"


def need(module, package):
    try:
        __import__(module)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", package], check=True)


def main():
    p = project_dir()
    out = p / "assets" / "depth"
    out.mkdir(parents=True, exist_ok=True)
    todo = [f for f in sorted((p / "assets" / "images").glob("*")) if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
            and not ((out / (f.stem + ".png")).exists() and (out / (f.stem + ".png")).stat().st_mtime > f.stat().st_mtime)]
    if not todo:
        print("depth: nothing new")
        return
    need("numpy", "numpy")
    need("onnxruntime", "onnxruntime")
    import numpy as np
    import onnxruntime
    from PIL import Image, ImageFilter, ImageOps
    model = OWN / "midas-small.onnx"
    fetch(URL, model)
    net = onnxruntime.InferenceSession(str(model), providers=["CPUExecutionProvider"])
    for f in todo:
        im = ImageOps.fit(Image.open(f).convert("RGB"), (1080, 1920)).resize((256, 256), Image.LANCZOS)
        x = ((np.asarray(im) / 255 - [.485, .456, .406]) / [.229, .224, .225]).transpose(2, 0, 1)[None].astype("float32")
        d = net.run(None, {net.get_inputs()[0].name: x})[0].squeeze()[3:-3, 3:-3]  # the outer rim is unreliable
        lo, hi = np.percentile(d, 1), np.percentile(d, 99)
        d = np.clip((d - lo) / max(1e-6, hi - lo), 0, 1)
        # a slightly wider near side, so edges of the subject travel with it and do not smear
        g = Image.fromarray((d * 255).astype("uint8")).resize((270, 480), Image.BICUBIC).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3))
        g.save(out / (f.stem + ".png"))
        print("depth:", f.name, flush=True)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # never stop a video for this
        print(f"depth: skipped ({type(e).__name__}: {e}). Pictures will move without depth.")
