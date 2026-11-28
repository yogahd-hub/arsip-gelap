# lab-lemo — uji gaya B4: Lemo-Opuscar (film dari kode)

Uji coba library [Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar): 99 gaya film yang seluruh gambarnya, suaranya dan
mixing-nya dibuat oleh kode (three.js + Chrome headless + Python), tanpa AI video.

- `piket-malam/` — film uji ±39 detik, 9:16, gaya **Liminal Found Footage** (rekaman camcorder 1997 di koridor sekolah). Cerita fiksi.
  `TREATMENT.md` = rencana film; `build.sh` = satu perintah membangun ulang.
- Render: `.github/workflows/lemo-render.yml` (jalan otomatis saat `lab-lemo/` berubah di branch ini). Hasil di **Releases** (`uji-lemo-…`) dan Actions → Artifacts.

Beda dengan mesin Arsip Gelap utama: di sini tiap video baru = Claude menulis ulang kode adegan (kamera, ruang, linimasa),
bukan sekadar naskah JSON.
