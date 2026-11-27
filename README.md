# Arsip Gelap — mesin video horor & misteri

Naskah JSON → video 9:16 siap upload, dirender gratis di GitHub Actions.

Beda dengan mesin Kisah Setelah Dunia: **setiap scene mendapat gambar AI baru** dari prompt (Pollinations, gratis),
jadi tidak ada dua video yang gambarnya sama. Gambar lalu dihidupkan dengan gerak kamera, kabut, hujan,
lampu berkedip, glitch, guncangan, grain film, dan suara latar seram yang dibuat otomatis.

## Alur
1. Tempel `CHECKPOINT.md` ke AI mana pun → minta naskah.
2. Simpan JSON ke `scripts/<nama>.json` → commit.
3. Ambil hasil di tab **Releases** (MP4 + cover + caption). Gambar AI per scene ada di **Actions → Artifacts**.

## Opsional
- **Secrets** (Settings → Secrets and variables → Actions):
  - `GEMINI_API_KEY` → suara Gemini. Tanpa ini memakai Edge TTS gratis.
  - `POLLINATIONS_KEY` → gambar lebih cepat & tanpa watermark (daftar gratis di enter.pollinations.ai).
- Gambar sendiri (Meta AI, Google Flow, dll): `gambar/<nama>/<nomor-scene>.jpg`.
- Suara sendiri: `suara/<nama>.wav` (bacaan harus sama persis dengan naskah).

## Isi folder
- `engine/render.py` — mesin utama; `engine/images.py` — gambar AI & gaya visual; `engine/check.py` — cek naskah.
- `fonts/` — Anton, Creepster (OFL), Special Elite (Apache), Poppins (OFL).
