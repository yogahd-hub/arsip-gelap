# Repo GitHub yang sudah diuji (untuk proyek lain)

## mromidev/claude-animated-shorts (skill `cartoon-3d-short`) — diuji 28 Nov 2026
- Isi: skill Claude untuk video cerita vertikal 55–70 dtk, tokoh kartun 2D bergaris tinta di dunia 3D (three.js + Remotion). Lisensi kode MIT; Remotion gratis untuk perorangan / tim ≤3 orang.
- Hasil uji di GitHub (cabang `uji-gaya-b1`, folder `lab-cas/`, hasil di `lab-out/`): tampil rapi & benar-benar 3D, tapi gaya kartun ceria (bukan horor).
- Kecepatan di GitHub (tanpa GPU): ±16 dtk per frame → video 67 dtk ≈ 9 jam (lebih dari batas 6 jam per proses; harus dibagi ke banyak proses paralel).
- Setiap video baru = Claude menulis ulang kode dunia/tokoh/kamera + QA berulang (boros kuota Claude, tidak bisa dari JSON).
- Cocok untuk: proyek edukasi/sejarah/sains bergaya kartun lucu, bila render di PC dengan GPU.

## facebookresearch/AnimatedDrawings (Meta, MIT) — diuji 28 Nov 2026, DILEWATI untuk Arsip Gelap
- Isi: deteksi tokoh di gambar → rangka otomatis → digerakkan rekaman gerak (zombie, melambai, lompat, dansa).
- Hasil uji (cabang `uji-gaya-b2`, folder `lab-ad/`, hasil `lab-out-b2/`): deteksi tokoh gaya 3D akurat (99,7%), deteksi 5 dtk, render ±45 dtk per gerakan, tapi tampak seperti boneka kertas (badan gepeng saat menyamping, kaki melengkung), wajah diam.
- Catatan teknis: Dockerfile asli sudah tidak bisa di-build; pakai `lab-ad/Dockerfile` (python:3.8-slim, torchserve 0.7.1, libgl1). Persiapan server ±12 menit.
- Mungkin cocok untuk: sosok kecil/jauh yang berjalan, animasi gambar anak-anak, konten lucu.

## #3 LivePortrait (KlingTeam, MIT) — berhasil, diarsipkan
- Ekspresi wajah dari 1 gambar tanpa video penggerak (preset takut/seringai/menoleh/teriak/diam), InsightFace diganti MediaPipe agar aman monetisasi.
- CPU GitHub ±5–7 dtk per frame per wajah; dibagi ke maks 20 mesin paralel → ±4 menit per video.
- Kode: branch `gaya-b-kartun3d` (engine/ekspresi.py, engine/siapkan.py) dan uji di `uji-gaya-b3`.
- Keputusan: tidak dipakai untuk Arsip Gelap (Gaya A dipilih); simpan untuk proyek lain.

## #4 lemomo-ai/lemo-opuscar (99 gaya film dari kode) — diuji 28 Nov 2026
- Isi: library gaya film; tiap gaya punya STYLE.md + demo. Film dibuat seluruhnya oleh kode (three.js/Canvas di Chrome headless, suara & mix Python), tanpa AI video. Kode MIT; panduan gaya CC BY-NC 4.0 tapi film yang dibuat boleh komersial, tanpa wajib kredit.
- Uji: gaya **Liminal Found Footage** → film fiksi "Piket Malam" 39 dtk, 9:16 (bingkai camcorder 4:3 di tengah, takarir di bawah). Cabang `uji-gaya-b4`, folder `lab-lemo/piket-malam/`, workflow `.github/workflows/lemo-render.yml`, hasil di Releases `uji-lemo-…`.
- Kecepatan di GitHub (tanpa GPU, mode swiftshader, 4 worker): run 1 ±32 menit, run 2 ±21 menit (seluruh langkah render; 936 frame, sekitar 5–8 dtk per frame per worker). Jauh di bawah batas 6 jam per proses.
- Suara: edge-tts `id-ID-ArdiNeural` / `id-ID-GadisNeural` (gratis, online), dicek whisper `small`. Efek suara prosedural, tanpa musik. Hasil −14 LUFS, file ±55 MB.
- Setiap video baru = Claude menulis ulang kode adegan (ruang, kamera, linimasa, mix); tidak bisa dari JSON saja. Tapi mesin satu gaya bisa dipakai ulang: ganti cerita = ganti `story.js`, `lines.json`, `subs.js`, teks di `tex.js`.
- Cocok untuk: seri "kaset temuan" Arsip Gelap (cerita fiksi/legenda bergaya rekaman 90-an), gaya lain library (Thermal Camera, Silent Film, Scratchboard) untuk variasi.
