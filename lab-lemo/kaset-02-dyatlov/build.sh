#!/bin/sh
# Bangun ulang "Kaset 02 · Celah Dyatlov" dari nol: LIB=<folder library Lemo-Opuscar> sh build.sh
# Langkah: suara (edge-tts, online) → cek whisper → events → mix → render per frame → mux (−14 LUFS) → SRT → poster
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
[ -n "$LIB" ] && [ -f "$LIB/core/render/video.mjs" ] || { echo "set LIB ke folder library Lemo-Opuscar"; exit 1; }
export LIB
PY="$LIB/.venv/bin/python"; SIZE=1080x1920; WK=${WORKERS:-4}
cd "$LIB"
"$PY" core/tts/tts_zh.py "$HERE/lines.json" "$HERE/voices"                                   # 1. suara operator & pemanggil (Microsoft edge-tts)
"$PY" core/tts/asr_check.py "$HERE/lines.json" "$HERE/voices" --lang id --model small \
  || echo "::warning::cek whisper: ada baris yang tidak persis sama (lihat log di atas)"        # 2. whisper mengecek tiap baris
node core/render/events.mjs "$HERE" --size $SIZE                                             # 3. linimasa halaman → events.json (takarir memakai dur.json)
"$PY" "$HERE/mix.py"                                                                         # 4. semua suara → out/mix.wav
node core/render/video.mjs "$HERE" --fps 24 --workers $WK --size $SIZE --out "$HERE/out/video.mp4"   # 5. render per frame
sh core/render/mux.sh "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/out/kaset-02-dyatlov.mp4" 24 0     # 6. mux, −14 LUFS, tanpa grain tambahan (noise sudah di gambar)
"$PY" -c "import json;E=json.load(open('$HERE/events.json'));json.dump([{'t0':e['t'],'t1':e['t1'],'text':e['text']} for e in E['ev'] if e['type']=='cap'],open('$HERE/out/cues.json','w'))"
"$PY" core/render/srt.py "$HERE/out/cues.json" "$HERE/out/subtitles_id.srt"                  # 7. takarir sudah tertanam; .srt untuk unggahan
node core/render/still.mjs "$HERE" 26.3 20.5 8.8 3.0 --size $SIZE --prefix p_ --out "$HERE/out"   # 8. poster & still
cp "$HERE/out/p_26.3.jpg" "$HERE/out/poster.jpg"
