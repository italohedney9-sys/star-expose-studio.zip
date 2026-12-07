#!/bin/bash
# Installs TTS (Kokoro, model from GitHub releases) + python deps. Playwright/Chromium and ffmpeg are expected present.
set -e
pip install --break-system-packages -q kokoro-onnx soundfile scipy
mkdir -p ~/tts && cd ~/tts
[ -f kokoro-v1.0.onnx ] || curl -sSL -o kokoro-v1.0.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
[ -f voices-v1.0.bin ] || curl -sSL -o voices-v1.0.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
fc-list | grep -qi anton || echo "WARN: Anton font missing"
echo setup ok
