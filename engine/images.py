"""Gambar per adegan.

Urutan sumber:
1. Gambar buatan sendiri: gambar/<nama-naskah>/<nomor-scene>.jpg|png|webp (mulai 1). Selalu menang.
2. Pollinations (gratis). Tanpa key: endpoint anonim, 1 gambar / 45 detik, ukuran 576x1024, ada watermark
   kecil, kadang "sibuk". Dengan secret POLLINATIONS_KEY (daftar gratis): lebih cepat, lebih besar, tanpa watermark.
3. Kalau gagal semua: pakai ulang gambar adegan sebelumnya (dengan gerak kamera berbeda) + peringatan.
"""
import os, io, time, glob, urllib.request, urllib.parse
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

W, H = 1080, 1920

# Gaya visual (bisa dipilih per video lewat "gaya" di naskah). Ganti-ganti supaya akun tidak monoton.
STYLES = {
    "lukisan": "dark cinematic oil painting, moody chiaroscuro lighting, muted desaturated colors, volumetric fog, "
               "eerie atmosphere, highly detailed, dramatic composition",
    "manhwa":  "dark horror manhwa illustration, clean ink lineart, cel shading, cold blue and deep red palette, "
               "dramatic angle, detailed background, eerie mood",
    "foto":    "found footage photograph, 35mm film, harsh flash, grainy, slightly blurry, liminal space, "
               "unsettling, realistic, night",
    "vhs":     "VHS camcorder still frame, 1990s, low light, noisy, washed colors, scan lines, realistic, unsettling",
    "sketsa":  "old charcoal sketch on aged paper, cross hatching, sepia, occult manuscript style, mysterious",
    "noir":    "black and white film noir still, high contrast, hard shadows, rain, cinematic, mysterious",
}
SAFE = "no text, no watermark, no gore, no blood, vertical composition"


def build_prompt(S, sc):
    style = STYLES.get(sc.get("gaya") or S.get("gaya", "lukisan"), S.get("gaya", STYLES["lukisan"]))
    parts = [sc["img"]]
    if sc.get("tokoh") and S.get("tokoh"):
        parts.append(S["tokoh"])                       # deskripsi tokoh agar wajah/baju konsisten
    if S.get("latar"):
        parts.append(S["latar"])                       # latar umum (mis. "rural Java village, 1980s")
    parts += [style, SAFE]
    return ", ".join(p.strip() for p in parts if p)


def _manual(name, i):
    for ext in ("jpg", "jpeg", "png", "webp"):
        for p in (f"gambar/{name}/{i + 1}.{ext}", f"gambar/{name}/{i + 1:02d}.{ext}"):
            if os.path.exists(p):
                return p
    return None


def _fetch(prompt, seed, key):
    q = {"width": 1080, "height": 1920, "seed": seed, "nologo": "true", "model": "flux"}
    if key:
        q["key"] = key
        url = "https://gen.pollinations.ai/image/" + urllib.parse.quote(prompt) + "?" + urllib.parse.urlencode(q)
    else:
        url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt) + "?" + urllib.parse.urlencode(q)
    req = urllib.request.Request(url, headers={"User-Agent": "arsip-gelap-render/1.0"})
    data = urllib.request.urlopen(req, timeout=180).read()
    im = Image.open(io.BytesIO(data)).convert("RGB")
    if min(im.size) < 400:
        raise ValueError(f"gambar terlalu kecil {im.size}")
    return im


def placeholder(i, prompt):
    """Untuk uji lokal tanpa internet (OFFLINE=1)."""
    rng = np.random.default_rng(i + 3)
    y, x = np.mgrid[0:H // 4, 0:W // 4] / np.array([H // 4, W // 4])[:, None, None]
    base = np.stack([20 + 60 * x * rng.random(), 25 + 40 * y, 35 + 70 * (1 - y) * rng.random()], -1)
    im = Image.fromarray(np.clip(base + rng.normal(0, 25, base.shape), 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    im = im.filter(ImageFilter.GaussianBlur(6)); d = ImageDraw.Draw(im)
    for k in range(6):
        cx, cy, r = rng.integers(100, W - 100), rng.integers(300, H - 300), rng.integers(60, 260)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(200, 190, 170), width=6)
    d.rectangle([380, 900, 700, 1500], fill=(10, 10, 12))
    d.ellipse([480, 700, 600, 840], fill=(10, 10, 12))
    return im


def get_images(S, name, work):
    os.makedirs(f"{work}/img", exist_ok=True)
    key = os.environ.get("POLLINATIONS_KEY", "").strip()
    offline = os.environ.get("OFFLINE") == "1"
    paths, last_net = [], 0.0
    base_seed = int(S.get("seed", S.get("no", 1) * 97))
    for i, sc in enumerate(S["scenes"]):
        out = f"{work}/img/{i + 1:02d}.jpg"
        man = _manual(name, i)
        if man:
            Image.open(man).convert("RGB").save(out, quality=94)
            print(f"[gambar] scene {i + 1}: pakai gambar sendiri {man}", flush=True)
            paths.append(out); continue
        if os.path.exists(out):
            paths.append(out); continue
        prompt = build_prompt(S, sc)
        if offline:
            placeholder(i, prompt).save(out, quality=92); paths.append(out); continue
        im = None
        for attempt in range(6):
            wait = (4 if key else 50) - (time.time() - last_net)
            if wait > 0: time.sleep(wait)
            try:
                last_net = time.time()
                im = _fetch(prompt, base_seed + i * 13 + attempt * 1000, key)
                break
            except Exception as e:
                print(f"[gambar] scene {i + 1} gagal ({e}); coba lagi", flush=True)
                time.sleep(10 if key else 30)
        if im is None:
            if paths:
                print(f"::warning::Gambar scene {i + 1} gagal dibuat, memakai gambar scene sebelumnya. "
                      f"Bisa diganti manual: upload gambar/{name}/{i + 1}.jpg lalu render ulang.", flush=True)
                Image.open(paths[-1]).save(out); paths.append(out); continue
            raise SystemExit(f"Gambar scene 1 gagal dibuat. Coba render ulang, atau upload gambar/{name}/1.jpg")
        im.save(out, quality=94)
        open(f"{work}/img/{i + 1:02d}.txt", "w").write(prompt)
        print(f"[gambar] scene {i + 1} ok {im.size}", flush=True)
        paths.append(out)
    return paths
