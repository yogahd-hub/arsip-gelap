#!/bin/sh
# Build lokal (di GitHub dirender paralel oleh .github/workflows/lemo-render.yml): LIB=<library Lemo-Opuscar> sh build.sh
set -e
HERE=$(cd "$(dirname "$0")" && pwd); cd "$LIB"; PY=.venv/bin/python; export LIB
$PY core/tts/tts_zh.py "$HERE/lines.json" "$HERE/voices"
$PY core/tts/asr_check.py "$HERE/lines.json" "$HERE/voices" --lang id --model small || true
node core/render/events.mjs "$HERE" --size 1080x1920
$PY "$HERE/mix.py"
node core/render/video.mjs "$HERE" --fps 24 --workers 4 --size 1080x1920 --out "$HERE/out/video.mp4"
sh core/render/mux.sh "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/out/tenda-robek.mp4" 24 3
