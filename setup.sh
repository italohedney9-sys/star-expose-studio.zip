#!/bin/bash
# Installs TTS (Kokoro, model from GitHub releases) + python deps. Playwright/Chromium and ffmpeg are expected present.
set -e
REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
pip install --break-system-packages -q kokoro-onnx soundfile scipy
mkdir -p ~/tts && cd ~/tts
[ -f kokoro-v1.0.onnx ] || curl -sSL -o kokoro-v1.0.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
[ -f voices-v1.0.bin ] || curl -sSL -o voices-v1.0.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
fc-list | grep -qi anton || echo "WARN: Anton font missing"
echo setup ok
# expose Kokoro's phoneme durations so captions sync to the real narration (cel/build_cel.py uses it)
[ -f ~/tts/kokoro-v1.0-timed.onnx ] || { pip install --break-system-packages -q onnx && python3 "$REPO_DIR/cel/make_timed_model.py"; }
