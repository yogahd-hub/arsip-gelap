"""Gambar per adegan.

Urutan sumber:
1. Buatan sendiri (mis. Google Flow): gambar/<nama-naskah>/<nomor-scene>.mp4|mov (klip video, mis. Veo)
   atau .jpg|png|webp (gambar, mis. Nano Banana). Selalu menang.
2. Cloudflare Workers AI (FLUX.1 schnell, gratis 10.000 neuron/hari ≈ 100+ gambar, tanpa watermark)
   bila secret CF_ACCOUNT_ID dan CF_API_TOKEN diisi.
3. Pollinations (gratis). Tanpa key: endpoint anonim, 1 gambar / 45 detik, ukuran 576x1024, ada watermark
   kecil, kadang "sibuk". Dengan secret POLLINATIONS_KEY (daftar gratis): lebih cepat, lebih besar, tanpa watermark.
4. Kalau gagal semua: pakai ulang gambar adegan sebelumnya (dengan gerak kamera berbeda) + peringatan.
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
    "kartun3d": "3D animated horror movie still, stylized Pixar-like characters with big expressive eyes and soft skin, "
                "cinematic moonlit blue lighting, volumetric fog, spooky atmosphere, octane render, highly detailed",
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
    for ext in ("mp4", "mov", "webm", "jpg", "jpeg", "png", "webp"):
        for p in (f"gambar/{name}/{i + 1}.{ext}", f"gambar/{name}/{i + 1:02d}.{ext}"):
            if os.path.exists(p):
                return p
    p = f"ekspresi/{name}/{i + 1:02d}.mp4"            # klip ekspresi wajah (Gaya B, dibuat otomatis oleh LivePortrait)
    return p if os.path.exists(p) else None


def _cloudflare(prompt, seed):
    import json, base64
    acc, tok = os.environ["CF_ACCOUNT_ID"].strip(), os.environ["CF_API_TOKEN"].strip()
    model = os.environ.get("CF_IMAGE_MODEL", "@cf/black-forest-labs/flux-1-schnell")
    body = json.dumps({"prompt": prompt + ", tall vertical framing, main subject centered", "steps": 4}).encode()
    req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{model}", data=body,
                                 headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=120))
    im = Image.open(io.BytesIO(base64.b64decode(r["result"]["image"]))).convert("RGB")
    w, h = im.size                                   # keluaran persegi -> potong tengah jadi 9:16
    if w / h > 9 / 16:
        nw = int(h * 9 / 16); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    return im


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
        if man and man.rsplit(".", 1)[1] in ("mp4", "mov", "webm"):
            print(f"[gambar] scene {i + 1}: pakai klip video {man}", flush=True)
            paths.append(man); continue
        if man:
            Image.open(man).convert("RGB").save(out, quality=94)
            print(f"[gambar] scene {i + 1}: pakai gambar sendiri {man}", flush=True)
            paths.append(out); continue
        keep = f"gambar-ai/{name}/{i + 1:02d}.jpg"           # gambar dari render sebelumnya (disimpan di repo)
        if os.path.exists(keep):
            Image.open(keep).convert("RGB").save(out, quality=94)
            print(f"[gambar] scene {i + 1}: pakai gambar render sebelumnya ({keep})", flush=True)
            paths.append(out); continue
        if os.path.exists(out):
            paths.append(out); continue
        prompt = build_prompt(S, sc)
        if offline:
            placeholder(i, prompt).save(out, quality=92); paths.append(out); continue
        im = None; sumber = ""
        if os.environ.get("CF_ACCOUNT_ID") and os.environ.get("CF_API_TOKEN"):
            for attempt in range(3):
                try:
                    im = _cloudflare(prompt, base_seed + i * 13 + attempt * 1000); sumber = "cf"; print(f"[gambar] scene {i + 1} Cloudflare ok", flush=True); break
                except Exception as e:
                    body = e.read().decode()[:200] if hasattr(e, "read") else ""
                    print(f"[gambar] Cloudflare gagal ({e} {body}); coba lagi", flush=True)
                    if getattr(e, "code", 0) in (400, 401, 403, 429): break  # salah input / kuota harian habis: tidak perlu diulang
                    time.sleep(5)
        for attempt in range(0 if im else 6):
            wait = (4 if key else 50) - (time.time() - last_net)
            if wait > 0: time.sleep(wait)
            try:
                last_net = time.time()
                im = _fetch(prompt, base_seed + i * 13 + attempt * 1000, key); sumber = "key" if key else "anon"
                break
            except Exception as e:
                print(f"[gambar] scene {i + 1} gagal ({e}); coba lagi", flush=True)
                time.sleep(10 if key else 30)
        if im is None:
            prev = [p for p in paths if not p.endswith((".mp4", ".mov", ".webm"))]
            if prev:
                paths.append(prev[-1]); print(f"::warning::Gambar scene {i + 1} gagal dibuat, memakai gambar scene sebelumnya. "
                      f"Bisa diganti manual: upload gambar/{name}/{i + 1}.jpg lalu render ulang.", flush=True)
                continue
            raise SystemExit(f"Gambar scene 1 gagal dibuat. Coba render ulang, atau upload gambar/{name}/1.jpg")
        im.save(out, quality=94)
        if sumber != "anon":                                   # gambar ber-watermark tidak disimpan permanen
            os.makedirs(f"gambar-ai/{name}", exist_ok=True); im.save(keep, quality=92)
        else:
            print(f"::warning::Scene {i + 1} memakai Pollinations tanpa key (ada watermark). Kuota Cloudflare harian mungkin habis; render ulang besok setelah jam 07.00 WIB.", flush=True)
        open(f"{work}/img/{i + 1:02d}.txt", "w").write(prompt)
        print(f"[gambar] scene {i + 1} ok {im.size}", flush=True)
        paths.append(out)
    return paths


def flow_prompts(S, name, out):
    """Daftar prompt untuk membuat klip Veo di Google Flow dari gambar tiap scene (Frames to Video)."""
    L = [f"PROMPT GOOGLE FLOW untuk {name} ({S.get('series', '')} part {S.get('part', 1)})",
         "Cara: buka Google Flow > Frames to Video > upload gambar scene (dari file gambar.zip) sebagai frame awal",
         "> tempel prompt gerak > rasio 9:16 > unduh > upload ke GitHub: gambar/" + name + "/<nomor-scene>.mp4",
         "Scene bertanda * paling disarankan dibuat klip (momen kaget/paling penting).", ""]
    for i, sc in enumerate(S["scenes"], 1):
        star = "*" if sc.get("hit") or sc.get("klip") else " "
        gerak = sc.get("gerak") or "slow subtle cinematic movement, wind, drifting fog, eerie atmosphere"
        L += [f"{star} Scene {i:02d}: {sc['text']}",
              f"   Prompt gerak: {gerak}, vertical 9:16, no text, no camera shake, horror mood", ""]
    open(out, "w").write("\n".join(L))
