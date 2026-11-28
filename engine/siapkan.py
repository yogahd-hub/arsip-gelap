"""Tahap 1 (Gaya B): buat gambar semua adegan, lalu susun daftar pekerjaan ekspresi wajah untuk dirender paralel.

python engine/siapkan.py scripts/a.json [scripts/b.json ...]
Menulis ke $GITHUB_OUTPUT:
  matrix = {"include": [{"naskah","scene","gambar","preset","detik","bagian"}, ...]}
  ada    = 1 bila ada pekerjaan ekspresi
"""
import json, math, os, sys

sys.path.insert(0, os.path.dirname(__file__))
import images as IMG

FPS_HITUNG = 10            # frame yang benar-benar dihitung per detik (dihaluskan jadi 30 fps)
FRAME_PER_MESIN = 16       # ~1,5-2 menit hitung per mesin
MAKS_MESIN = 20            # batas mesin paralel akun GitHub gratis


def perkiraan_detik(sc):
    """Durasi adegan ditebak dari jumlah kata (VO ±2,5 kata/detik); klip dibuat sedikit lebih panjang."""
    kata = len(sc.get("text", "").split())
    return round(min(8.0, max(3.0, kata / 2.5 + 0.8)), 1)


def main(paths):
    jobs = []
    for p in paths:
        S = json.load(open(p)); name = os.path.splitext(os.path.basename(p))[0]
        if not any(sc.get("ekspresi") for sc in S["scenes"]):
            continue
        work = f"work/{name}"
        imgs = IMG.get_images(S, name, work)
        for i, sc in enumerate(S["scenes"]):
            if not sc.get("ekspresi") or os.path.exists(f"ekspresi/{name}/{i + 1:02d}.mp4"):
                continue
            if imgs[i].endswith((".mp4", ".mov", ".webm")):
                continue
            detik = perkiraan_detik(sc)
            jobs.append(dict(naskah=name, scene=i + 1, gambar=imgs[i], preset=sc["ekspresi"].replace(" ", ""),
                             detik=detik, n=math.ceil(detik * FPS_HITUNG)))
    # bagi frame ke mesin; kalau total melebihi batas, jatah mesin per adegan dikurangi
    per = [max(1, math.ceil(j["n"] * len(j["preset"].split(",")) / FRAME_PER_MESIN)) for j in jobs]   # 2 wajah = 2x kerja
    while sum(per) > MAKS_MESIN and max(per, default=1) > 1:
        k = per.index(max(per)); per[k] -= 1
    inc = []
    for j, m in zip(jobs, per):
        for b in range(m):
            inc.append(dict(naskah=j["naskah"], scene=j["scene"], gambar=j["gambar"], preset=j["preset"],
                            detik=str(j["detik"]), bagian=f"{b}/{m}"))
    print(f"[siapkan] {len(jobs)} adegan ekspresi, {len(inc)} mesin paralel", flush=True)
    for x in inc: print("   ", x, flush=True)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f:
            f.write("matrix=" + json.dumps({"include": inc or [{"naskah": "-"}]}) + "\n")
            f.write(f"ada={1 if inc else 0}\n")


if __name__ == "__main__":
    main(sys.argv[1:])
