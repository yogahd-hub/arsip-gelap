# Arsip Gelap — mesin video horor & misteri

Naskah JSON → video 9:16 siap upload, dirender gratis di GitHub Actions.

Beda dengan mesin Kisah Setelah Dunia: **setiap scene mendapat gambar AI baru** dari prompt, jadi tidak ada dua video
yang gambarnya sama. Gambar dihidupkan dengan **efek 3D** (peta kedalaman Depth Anything V2: benda dekat bergeser
lebih jauh dari latar), gerak kamera, salju/abu/debu, kabut, hujan, lampu berkedip, glitch, blur kaget + denyut merah,
grain film, narasi suara wanita, dan suara latar seram yang dibuat otomatis. Semua gratis.

## Alur
1. Tempel `CHECKPOINT.md` ke AI mana pun → minta naskah.
2. Simpan JSON ke `scripts/<nama>.json` → commit.
3. Ambil hasil di tab **Releases** (MP4 + cover + caption). Gambar AI per scene ada di **Actions → Artifacts**.

## Opsional
- **Secrets** (Settings → Secrets and variables → Actions):
  - `GEMINI_API_KEY` → suara Gemini. Tanpa ini memakai Edge TTS gratis.
  - `CF_ACCOUNT_ID` + `CF_API_TOKEN` → gambar dari Cloudflare Workers AI (FLUX.1 schnell): gratis 10.000 neuron/hari
    (±100+ gambar), tanpa watermark. **Disarankan.**
  - `POLLINATIONS_KEY` → cadangan; tanpa key: 1 gambar/45 detik + watermark kecil.
- Gambar/klip sendiri (Google Flow: Nano Banana / Veo): `gambar/<nama>/<nomor-scene>.jpg` atau `.mp4`.
- Suara sendiri: `suara/<nama>.wav` (bacaan harus sama persis dengan naskah).

## Isi folder
- `engine/render.py` — mesin utama; `engine/images.py` — gambar AI & gaya visual; `engine/check.py` — cek naskah.
- `fonts/` — Anton, Creepster (OFL), Special Elite (Apache), Poppins (OFL).
