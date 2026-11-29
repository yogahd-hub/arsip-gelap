# Puppet 2D (tes)

Satu gambar karakter digerakkan kode: napas, goyang, kepala miring, rambut & gaun berkibar, kedip mata,
mulut bicara mengikuti suara, plus kabut, lentera berkedip, debu, gerak kamera, dan momen kaget.
Dirender di GitHub Actions (CPU, gratis); GPU laptop tidak dipakai.

- Aset: `puppet/aset/` — `latar.jpg`, `karakter.jpg` (latar polos abu), `karakter_bicara.jpg` (sama persis, mulut terbuka).
- Config adegan: `puppet/tes-stasiun.json` (narasi, ucapan hantu, posisi lentera & sosok).
- Push perubahan di `puppet/` → workflow **Render puppet 2D** → hasil di Releases (`puppet-N`).

## Mode episode (beberapa scene)
- Latar dari **1 gambar grid 2×2** Flow (9:16, 2K) → `puppet/aset/grid/…jpg`, dipotong otomatis (`puppet/grid.py`).
- Config: `puppet/ep-tes-stasiun.json` — tiap scene: `latar` (`grid:1`…`grid:4` atau path gambar), `narasi`,
  `cam` (`push`, `pan_left`, `pan_right`, `zoom_out`), `fokus`, `lampu`, `fx: ["kedip"]`,
  `sosok` (`x`, `kaki`, `tinggi`, `samar`). `akhir`: ucapan hantu + posisi dekat (jumpscare).
- Mesin: `puppet/render_episode.py`. Workflow otomatis memilih mesin episode bila config punya `scenes`.
