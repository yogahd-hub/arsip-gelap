"""Peta kedalaman per gambar untuk efek 3D (parallax).

Di GitHub: Depth Anything V2 Small (Apache-2.0) lewat transformers, jalan di CPU (±1-3 dtk per gambar).
Cadangan (kalau model gagal / uji lokal): perkiraan dari posisi vertikal + kabut terang = jauh.
Hasil: PNG abu-abu, putih = dekat kamera, hitam = jauh.
"""
import os
import numpy as np
from PIL import Image, ImageFilter

_PIPE = None


def _model():
    global _PIPE
    if _PIPE is None:
        from transformers import pipeline
        _PIPE = pipeline("depth-estimation", model=os.environ.get("DEPTH_MODEL", "depth-anything/Depth-Anything-V2-Small-hf"), device="cpu")
    return _PIPE


def guess(im):
    w, h = im.size
    g = np.asarray(im.convert("L").resize((w // 4, h // 4)).filter(ImageFilter.GaussianBlur(6)), np.float32) / 255
    y = np.linspace(0, 1, h // 4, dtype=np.float32)[:, None] * np.ones((1, w // 4), np.float32)
    d = 0.75 * y ** 1.4 + 0.25 * (1 - g)
    d = (d - d.min()) / (np.ptp(d) + 1e-6)
    return Image.fromarray((d * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)


def make(img_path, out_path):
    if os.path.exists(out_path):
        return out_path
    im = Image.open(img_path).convert("RGB")
    d = None
    if os.environ.get("OFFLINE") != "1" and os.environ.get("NO_DEPTH") != "1":
        try:
            r = _model()(im)
            arr = np.asarray(r["predicted_depth"].squeeze().cpu().numpy(), np.float32)   # besar = dekat
            arr = (arr - arr.min()) / (np.ptp(arr) + 1e-6)
            d = Image.fromarray((arr * 255).astype(np.uint8)).resize(im.size, Image.BICUBIC)
        except Exception as e:
            print(f"[3d] model kedalaman gagal ({e}); pakai perkiraan", flush=True)
    if d is None:
        d = guess(im)
    d.filter(ImageFilter.GaussianBlur(3)).save(out_path)
    return out_path
