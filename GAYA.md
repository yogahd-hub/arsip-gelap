# Daftar gaya video Arsip Gelap

Tiap gaya disimpan sebagai *branch* Git dengan nama gayanya, jadi bisa dipakai lagi kapan pun walau mesin terus berkembang.

## Gaya A: Lukisan Hidup  (branch `gaya-a-lukisan-hidup`)
- **Gambar:** lukisan AI gelap per scene (Cloudflare FLUX, cadangan Pollinations), gaya `lukisan`/`manhwa`/`foto`/`vhs`/`sketsa`/`noir`.
- **Gerak:** kamera (zoom, geser, miring, napas zoom, potongan close-up), efek 3D kedalaman, angin, kabut berlapis, cahaya berdenyut, partikel salju/abu/debu.
- **Elemen bergerak (kode):** sosok berkerudung (diam/jalan/muncul/mendekat), mata merah, gagak, lilin, lentera, petir, bayangan, tangan.
- **Suara:** Gemini wanita (Kore) + efek seram, variasi bisik/dalam/gema/radio; backsound `musik/default.mp3` mulai detik 5.
- **Teks:** subtitle per kata (forced alignment), cover thumbnail hook ngobrol di frame pertama.
- **Contoh:** Berkas 01 · Celah Dyatlov part 1.
- Pakai gaya ini: naskah seperti `scripts/b1-ep01.json` (lihat CHECKPOINT.md).

## Gaya B: (menyusul — 3D kartun dari referensi)
