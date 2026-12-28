#!/usr/bin/env bash
# Prepares one video project folder. Usage: bash engine/setup.sh <project_dir> <Style>
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT="${1:?project folder is required}"
STYLE="${2:-Tech}"
[ -f "$REPO/styles/$STYLE.json" ] || { echo "Unknown style: $STYLE. Available: $(cd "$REPO/styles" && ls *.json | sed 's/.json//' | tr '\n' ' ')"; exit 1; }
SUDO=""; [ "$(id -u)" = 0 ] || SUDO="sudo"
command -v ffmpeg >/dev/null || { $SUDO apt-get update -qq && $SUDO apt-get install -y -qq ffmpeg; }
python3 -c "import playwright" 2>/dev/null || python3 -m pip install -q --break-system-packages playwright
python3 -c "import PIL" 2>/dev/null || python3 -m pip install -q --break-system-packages Pillow
mkdir -p "$PROJECT/assets/images" "$PROJECT/assets/clips"
cp "$REPO/fonts/$STYLE/title.ttf" "$REPO/fonts/$STYLE/caption.ttf" "$PROJECT/assets/"
[ -f "$PROJECT/video.json" ] || printf '{\n  "style": "%s",\n  "sfx": []\n}\n' "$STYLE" > "$PROJECT/video.json"
python3 -c "import numpy, onnxruntime" 2>/dev/null || python3 -m pip install -q --break-system-packages numpy onnxruntime || echo "no depth on this machine: pictures will move flat"
python3 "$REPO/engine/browser.py"
echo "project ready: $PROJECT ($STYLE)"
