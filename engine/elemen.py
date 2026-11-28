"""Elemen bergerak yang digambar dengan kode di atas lukisan AI (seperti tokoh di Kisah Setelah Dunia).

Dipakai per scene lewat "elemen": [ ... ]. Tiap elemen boleh string ("gagak") atau dict:
  {"tipe": "sosok", "x": 0.6, "y": 0.78, "besar": 0.35, "gerak": "jalan", "arah": -1}
x, y = posisi kaki/pusat (0..1 dari lebar/tinggi gambar), besar = tinggi relatif terhadap tinggi gambar.

Tipe:
  sosok    siluet berkerudung: gerak "diam" (bergoyang, kepala menoleh), "jalan" (melangkah menyeberang),
           "muncul" (berkedip muncul-hilang), "mendekat" (makin besar)
  mata     sepasang mata menyala di kegelapan, berkedip
  gagak    kawanan gagak terbang mengepak sayap melintasi langit
  lilin    nyala api/lilin yang bergoyang dengan pendar cahaya
  lentera  lentera tergantung yang berayun
  kilat    sambaran petir bercabang + kilatan (pakai di momen kaget)
  bayangan bayangan besar lewat cepat di depan kamera
  tangan   tangan-tangan bayangan merayap naik dari bawah
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

DEF = {
    "sosok":    {"x": 0.62, "y": 0.80, "besar": 0.32, "gerak": "diam", "arah": -1},
    "mata":     {"x": 0.5, "y": 0.55, "besar": 0.09, "warna": [255, 40, 30]},
    "gagak":    {"y": 0.22, "besar": 0.085, "jumlah": 6, "arah": 1},
    "lilin":    {"x": 0.5, "y": 0.75, "besar": 0.05},
    "lentera":  {"x": 0.32, "y": 0.25, "besar": 0.12},
    "kilat":    {"x": 0.55, "mulai": 0.0},
    "bayangan": {"mulai": 0.3, "arah": 1},
    "tangan":   {"jumlah": 4},
}


def norm(e):
    if isinstance(e, str): e = {"tipe": e}
    d = dict(DEF.get(e["tipe"], {})); d.update(e)
    return d


def _glow(img, cx, cy, R, paint):
    """Tambahkan pendar hanya di kotak sekitar (cx, cy) supaya cepat."""
    W, H = img.size; R = float(R); cx = float(cx); cy = float(cy)
    x0, y0 = max(0, int(cx - R * 2)), max(0, int(cy - R * 2)); x1, y1 = min(W, int(cx + R * 2)), min(H, int(cy + R * 2))
    if x1 <= x0 or y1 <= y0: return
    g = Image.new("RGB", (x1 - x0, y1 - y0), (0, 0, 0)); paint(ImageDraw.Draw(g), x0, y0)
    g = g.filter(ImageFilter.GaussianBlur(max(1, R * 0.35)))
    base = img.crop((x0, y0, x1, y1))
    a = np.asarray(base, np.float32) + np.asarray(g, np.float32)
    img.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (x0, y0))


def _ease(p):
    p = min(1, max(0, p)); return p * p * (3 - 2 * p)


# ------------------------------------------------------------------ sosok
def _figure(d, cx, foot, h, t, walk, turn, col):
    """Siluet berkerudung bermantel panjang. h = tinggi total piksel."""
    hw = h * 0.13                                     # setengah lebar bahu
    head = h * 0.11
    bob = (abs(math.sin(t * 5.2)) * h * 0.012) if walk else math.sin(t * 1.1) * h * 0.004
    sway = math.sin(t * 0.9) * h * 0.01 * (0 if walk else 1)
    top = foot - h + bob
    # kaki (terlihat di bawah mantel saat berjalan)
    if walk:
        for s in (-1, 1):
            a = math.sin(t * 5.2 + (0 if s > 0 else math.pi)) * 0.45
            kx = cx + s * hw * 0.25; ky = foot - h * 0.2 + bob
            fx = kx + math.sin(a) * h * 0.2; fy = foot
            d.line([(kx, ky), (fx, fy)], fill=col, width=int(h * 0.06))
    # mantel (trapesium melebar ke bawah, ujung bawah sedikit berkibar)
    flap = math.sin(t * 3.1) * h * 0.02
    coat = [(cx - hw * 0.8 + sway, top + head * 1.6), (cx + hw * 0.8 + sway, top + head * 1.6),
            (cx + hw * 1.35 + flap, foot - h * (0.17 if walk else 0.02)), (cx - hw * 1.3 + flap * 0.5, foot - h * (0.17 if walk else 0.02))]
    d.polygon(coat, fill=col)
    # bahu & lengan
    d.ellipse([cx - hw + sway, top + head * 1.4, cx + hw + sway, top + head * 2.6], fill=col)
    for s in (-1, 1):
        a = (math.sin(t * 5.2 + (math.pi if s > 0 else 0)) * 0.35) if walk else 0.05 * s
        sx, sy = cx + s * hw * 0.9 + sway, top + head * 2.0
        ex, ey = sx + math.sin(a) * h * 0.28 + s * h * 0.02, sy + math.cos(a) * h * 0.3
        d.line([(sx, sy), (ex, ey)], fill=col, width=int(h * 0.07))
    # kepala berkerudung (menoleh = sedikit bergeser)
    hx = cx + sway + turn * head * 0.35
    d.ellipse([hx - head * 0.75, top, hx + head * 0.75, top + head * 1.9], fill=col)
    d.polygon([(hx - head * 0.95, top + head * 1.7), (hx + head * 0.95, top + head * 1.7), (hx, top - head * 0.25)], fill=col)


def sosok(img, e, t, lt, dur):
    W, H = img.size
    h = e["besar"] * H; g = e.get("gerak", "diam")
    x = e["x"] * W; foot = e["y"] * H; alpha = 235
    walk = g == "jalan"
    if walk:
        x = (e["x"] + e.get("arah", -1) * 0.06 * lt) * W
    if g == "mendekat":
        h = h * (1 + 0.5 * _ease(lt / max(dur, 0.1))); foot = foot + 0.04 * H * _ease(lt / max(dur, 0.1))
    if g == "muncul":
        ph = (lt * 1.7) % 3.0
        alpha = int(235 * (1 if ph < 1.6 else (0 if ph > 2.0 else (2.0 - ph) / 0.4)))
        if int(lt * 24) % 9 == 0: alpha //= 3                     # kedip
    if alpha <= 0: return
    turn = math.sin(lt * 0.6) if g == "diam" else 0
    pad = int(h * 0.6)
    box = (int(x - pad), int(foot - h - pad * 0.3), int(x + pad), int(foot + pad * 0.2))
    lay = Image.new("L", (box[2] - box[0], box[3] - box[1]), 0)
    dd = ImageDraw.Draw(lay)
    _figure(dd, x - box[0], foot - box[1], h, t, walk, turn, 255)
    lay = lay.filter(ImageFilter.GaussianBlur(float(max(1, h * 0.006))))
    mask = lay.point(lambda v: v * alpha // 255)
    dark = Image.new("RGB", lay.size, (6, 6, 9))
    img.paste(dark, box[:2], mask)
    # bayangan tipis di tanah
    sh = Image.new("L", lay.size, 0); ds = ImageDraw.Draw(sh)
    ds.ellipse([x - box[0] - h * 0.25, foot - box[1] - h * 0.02, x - box[0] + h * 0.3, foot - box[1] + h * 0.03], fill=int(alpha * 0.5))
    img.paste(dark, box[:2], sh.filter(ImageFilter.GaussianBlur(float(h * 0.02))))


# ------------------------------------------------------------------ mata
def mata(img, e, t, lt, dur):
    W, H = img.size
    r = e["besar"] * W * 0.25; cx, cy = e["x"] * W, e["y"] * H; gap = r * 3.2
    cyc = (lt + 0.7) % 3.4
    open_ = 0.08 if 3.0 < cyc < 3.25 else 1.0                       # berkedip
    fade = min(1, lt / 0.6)
    col = tuple(int(c * fade) for c in e.get("warna", [255, 40, 30]))
    look = math.sin(lt * 0.8) * r * 0.6
    def paint(gd, ox, oy):
        for s in (-1, 1):
            ex = cx + s * gap / 2 + look - ox; ey = cy - oy
            gd.ellipse([ex - r * 2.6, ey - r * 1.6, ex + r * 2.6, ey + r * 1.6], fill=tuple(int(c * 0.45) for c in col))
    _glow(img, cx, cy, gap + r * 4, paint)
    d = ImageDraw.Draw(img)                                            # mata tajam di atas pendar
    for s in (-1, 1):
        ex = cx + s * gap / 2 + look; tilt = s * r * 0.25
        if open_ > 0.5:
            d.polygon([(ex - r * 1.1, cy + tilt), (ex, cy - r * 0.55), (ex + r * 1.1, cy - tilt), (ex, cy + r * 0.45)], fill=col)
            d.ellipse([ex - r * 0.28, cy - r * 0.3, ex + r * 0.28, cy + r * 0.3], fill=tuple(int(c * fade) for c in (255, 240, 210)))
        else:
            d.line([(ex - r * 1.1, cy), (ex + r * 1.1, cy)], fill=col, width=max(2, int(r * 0.15)))


# ------------------------------------------------------------------ gagak
def gagak(img, e, t, lt, dur):
    W, H = img.size; d = ImageDraw.Draw(img)
    n = int(e.get("jumlah", 5)); s0 = e["besar"] * W; arah = e.get("arah", 1)
    rng = np.random.default_rng(7)
    for k in range(n):
        off = rng.random(); spd = 0.09 + 0.05 * rng.random()
        x = ((off + lt * spd * arah) % 1.4 - 0.2) * W
        y = e["y"] * H + (rng.random() - 0.5) * H * 0.12 + math.sin(lt * 1.3 + k) * H * 0.01
        s = s0 * (0.6 + 0.6 * rng.random())
        flap = math.sin(lt * 9 + k * 1.7)
        wy = -flap * s * 0.45
        body = (8, 8, 10)
        d.polygon([(x - s, y + wy), (x - s * 0.35, y - s * 0.08), (x, y + s * 0.08), (x + s * 0.35, y - s * 0.08), (x + s, y + wy),
                   (x + s * 0.3, y + s * 0.12), (x, y + s * 0.25), (x - s * 0.3, y + s * 0.12)], fill=body)
        d.ellipse([x - s * 0.12 + arah * s * 0.18, y - s * 0.05, x + s * 0.12 + arah * s * 0.18, y + s * 0.13], fill=body)


# ------------------------------------------------------------------ lilin / lentera
def _flame(img, cx, cy, s, t, sway=0.0):
    fl = 1 + 0.15 * math.sin(t * 17) + 0.1 * math.sin(t * 23 + 1)
    R = s * 6 * fl
    def paint(g, ox, oy):
        g.ellipse([cx - R - ox, cy - R - oy, cx + R - ox, cy + R - oy], fill=(90, 45, 10))
        g.ellipse([cx - R * 0.4 - ox, cy - R * 0.4 - oy, cx + R * 0.4 - ox, cy + R * 0.4 - oy], fill=(160, 90, 25))
    _glow(img, cx, cy, R, paint)
    d = ImageDraw.Draw(img)
    tip = (cx + sway + math.sin(t * 9) * s * 0.25, cy - s * 1.6 * fl)
    d.polygon([(cx - s * 0.35, cy), tip, (cx + s * 0.35, cy), (cx, cy + s * 0.3)], fill=(255, 190, 80))
    d.polygon([(cx - s * 0.15, cy), (tip[0], cy - s * 0.8 * fl), (cx + s * 0.15, cy)], fill=(255, 245, 200))


def lilin(img, e, t, lt, dur):
    W, H = img.size; s = e["besar"] * W * 0.3
    cx, cy = e["x"] * W, e["y"] * H
    d = ImageDraw.Draw(img)
    d.rectangle([cx - s * 0.45, cy + s * 0.3, cx + s * 0.45, cy + s * 3], fill=(215, 205, 185))
    _flame(img, cx, cy + s * 0.25, s, t)


def lentera(img, e, t, lt, dur):
    W, H = img.size; s = e["besar"] * H
    px, py = e["x"] * W, 0
    ang = math.sin(lt * 1.6) * 0.25
    L = e["y"] * H
    cx, cy = px + math.sin(ang) * L, py + math.cos(ang) * L
    d = ImageDraw.Draw(img)
    d.line([(px, py), (cx, cy)], fill=(15, 15, 15), width=max(2, int(s * 0.03)))
    w = s * 0.28
    d.rectangle([cx - w, cy, cx + w, cy + s * 0.55], outline=(20, 18, 15), width=max(3, int(s * 0.04)))
    _flame(img, cx, cy + s * 0.35, s * 0.12, t, sway=math.sin(ang) * s * 0.05)


# ------------------------------------------------------------------ kilat / bayangan / tangan
def kilat(img, e, t, lt, dur):
    m = e.get("mulai", 0.0); k = lt - m
    if not (0 <= k < 0.55): return
    W, H = img.size
    on = k < 0.08 or 0.16 < k < 0.24 or 0.3 < k < 0.34
    if not on: return
    a = np.asarray(img, np.float32); a = a * 0.6 + np.array([200, 210, 255], np.float32) * 0.4
    img.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    d = ImageDraw.Draw(img); rng = np.random.default_rng(int(e["x"] * 100))
    x, y = e["x"] * W, 0
    pts = [(x, y)]
    while y < H * 0.55:
        x += rng.normal(0, W * 0.035); y += H * 0.03; pts.append((x, y))
        if rng.random() < 0.15:
            bx, by = x, y
            for _ in range(5):
                bx += rng.normal(W * 0.02, W * 0.02); by += H * 0.025
                d.line([(bx - W * 0.02, by - H * 0.025), (bx, by)], fill=(235, 240, 255), width=3)
    d.line(pts, fill=(245, 248, 255), width=7)


def bayangan(img, e, t, lt, dur):
    m = e.get("mulai", 0.3); k = lt - m
    if not (0 <= k < 0.7): return
    W, H = img.size; arah = e.get("arah", 1)
    x = (-0.4 + 1.8 * (k / 0.7)) * W if arah > 0 else (1.4 - 1.8 * (k / 0.7)) * W
    mask = Image.new("L", img.size, 0); d = ImageDraw.Draw(mask)
    d.ellipse([x - W * 0.45, H * 0.05, x + W * 0.45, H * 1.1], fill=235)
    d.ellipse([x - W * 0.2, H * 0.0, x + W * 0.2, H * 0.3], fill=235)
    img.paste(Image.new("RGB", img.size, (3, 3, 5)), (0, 0), mask.filter(ImageFilter.GaussianBlur(W * 0.06)))


def tangan(img, e, t, lt, dur):
    """Tangan-tangan bayangan merayap naik dari bawah layar, jari terbuka dan bergerak."""
    W, H = img.size; n = int(e.get("jumlah", 4)); rng = np.random.default_rng(3)
    lay = Image.new("L", img.size, 0); d = ImageDraw.Draw(lay)
    for k in range(n):
        bx = (k + 0.5 + (rng.random() - 0.5) * 0.4) / n * W
        reach = _ease((lt - k * 0.3) / 2.2) * H * (0.28 + 0.14 * rng.random())
        if reach <= 0: continue
        lean = (rng.random() - 0.5) * 0.5 + math.sin(lt * 1.7 + k) * 0.08
        wx, wy = bx + math.sin(lean) * reach, H - math.cos(lean) * reach          # pergelangan
        aw = W * 0.045
        d.polygon([(bx - aw, H + 5), (wx - aw * 0.55, wy), (wx + aw * 0.55, wy), (bx + aw, H + 5)], fill=255)   # lengan meruncing
        pr = aw * 1.05
        d.ellipse([wx - pr, wy - pr * 1.5, wx + pr, wy + pr * 0.4], fill=255)                                 # telapak
        for f in range(5):
            ang = lean + (-0.75 + f * 0.37) + math.sin(lt * 3.1 + f + k) * 0.12                              # jari mengembang & bergerak
            L = pr * (1.5 if f in (1, 2, 3) else 1.05) * (0.85 + 0.15 * math.sin(lt * 2 + f))
            fx0, fy0 = wx + math.sin(ang) * pr * 0.7, wy - pr * 0.9 - math.cos(ang) * pr * 0.3
            mx, my = fx0 + math.sin(ang) * L * 0.55, fy0 - math.cos(ang) * L * 0.55
            cang = ang + 0.35 * math.sin(lt * 2.5 + f)                                                       # ruas ujung menekuk
            ex, ey = mx + math.sin(cang) * L * 0.5, my - math.cos(cang) * L * 0.5
            wdt = int(pr * (0.42 if f else 0.48))
            d.line([(fx0, fy0), (mx, my)], fill=255, width=wdt); d.line([(mx, my), (ex, ey)], fill=255, width=int(wdt * 0.8))
            d.ellipse([ex - wdt * 0.4, ey - wdt * 0.4, ex + wdt * 0.4, ey + wdt * 0.4], fill=255)
    img.paste(Image.new("RGB", img.size, (4, 4, 6)), (0, 0), lay.filter(ImageFilter.GaussianBlur(3)))


FUNCS = {"sosok": sosok, "mata": mata, "gagak": gagak, "lilin": lilin, "lentera": lentera,
         "kilat": kilat, "bayangan": bayangan, "tangan": tangan}


def draw(img, elems, t, lt, dur):
    for e in elems:
        f = FUNCS.get(e["tipe"])
        if f: f(img, e, t, lt, dur)
    return img
