# Puppet 2D (tes)

Satu gambar karakter digerakkan kode: napas, goyang, kepala miring, rambut & gaun berkibar, kedip mata,
mulut bicara mengikuti suara, plus kabut, lentera berkedip, debu, gerak kamera, dan momen kaget.
Dirender di GitHub Actions (CPU, gratis); GPU laptop tidak dipakai.

- Aset: `puppet/aset/` — `latar.jpg`, `karakter.jpg` (latar polos abu), `karakter_bicara.jpg` (sama persis, mulut terbuka).
- Config adegan: `puppet/tes-stasiun.json` (narasi, ucapan hantu, posisi lentera & sosok).
- Push perubahan di `puppet/` → workflow **Render puppet 2D** → hasil di Releases (`puppet-N`).
