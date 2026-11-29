"""Puppet 2D Arsip Gelap: 1 gambar karakter -> animasi (napas, goyang, kepala miring, kedip, mulut bicara).

Pakai: python puppet/render_puppet.py puppet/tes-stasiun.json
Hasil: out/<nama>.mp4 + out/<nama>-preview.jpg
Semua CPU (GitHub Actions gratis). Butuh: numpy, opencv-python-headless, pillow, edge-tts, ffmpeg.
"""
import json, math, os, subprocess, sys, wave

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, SR = 1080, 1920, 30, 24000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(7)


def sh(*a):
    subprocess.run(a, check=True)


# ---------------------------------------------------------------- audio
def load_wav(p):
    w = wave.open(p)
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return x


def trim(x, thr=0.01):
    idx = np.where(np.abs(x) > thr)[0]
    return x if len(idx) == 0 else x[max(0, idx[0] - 600): idx[-1] + 1200]


def tts(text, out, voice, rate, pitch, fx=""):
    mp3 = out + ".mp3"
    try:
        sh(sys.executable, "-m", "edge_tts", "--voice", voice, "--rate", rate, "--pitch", pitch,
           "--text", text, "--write-media", mp3)
        sh("ffmpeg", "-v", "error", "-y", "-i", mp3, "-af", "aresample=24000" + ("," + fx if fx else ""),
           "-ac", "1", "-ar", str(SR), out)
        return trim(load_wav(out))
    except Exception as e:  # tetap render walau TTS gagal
        print(f"::warning::TTS gagal ({e}); pakai jeda hening", flush=True)
        return np.zeros(int(SR * max(1.5, len(text.split()) * 0.4)), np.float32)


def onepole(x, a):
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc += a * (x[i] - acc); y[i] = acc
    return y


def ambience(n, t_off, t_rev):
    t = np.arange(n) / SR
    # angin: noise disaring lembut (low-pass berulang via kumulatif bocor)
    wn = rng.standard_normal(n).astype(np.float32)
    k = np.exp(-np.arange(0, 400) / 80.0); k /= k.sum()
    wind = np.convolve(wn, k, mode="same")
    wind = wind / (np.abs(wind).max() + 1e-6) * (0.55 + 0.45 * np.sin(2 * np.pi * t / 6.5) ** 2)
    drone = 0.6 * np.sin(2 * np.pi * 55 * t) + 0.4 * np.sin(2 * np.pi * 82.4 * t + 1.3)
    drone *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * t)
    amb = 0.13 * wind + 0.05 * drone
    # hening saat lentera padam, lalu dentum saat sosok muncul
    amb[(t >= t_off) & (t < t_rev)] *= 0.15
    tb = t - t_rev; m = tb >= 0
    boom = np.zeros(n, np.float32)
    boom[m] = (np.sin(2 * np.pi * (48 - 18 * np.clip(tb[m], 0, 1)) * tb[m]) * np.exp(-tb[m] * 2.2))
    hit = rng.standard_normal(n).astype(np.float32) * np.where(m, np.exp(-np.clip(tb, 0, None) * 9), 0)
    hit = np.convolve(hit, np.ones(30) / 30, mode="same")
    return amb + 0.75 * boom + 0.5 * hit


# ---------------------------------------------------------------- karakter
def cutout(bgr):
    a = bgr.astype(np.int16)
    bgc = np.median(np.concatenate([a[:20, :20].reshape(-1, 3), a[:20, -20:].reshape(-1, 3)]), 0)
    bg = ((np.abs(a - bgc).max(2) < 16) & ((a.max(2) - a.min(2)) < 8)).astype(np.uint8)
    fg = cv2.morphologyEx(1 - bg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg, 8)
    m = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    n2, l2, s2, _ = cv2.connectedComponentsWithStats(1 - m, 4)
    for i in range(1, n2):
        if s2[i, cv2.CC_STAT_AREA] < 25:
            m[l2 == i] = 1
    return cv2.GaussianBlur(m.astype(np.float32), (3, 3), 0)


def find_eyes(bgr, alpha):
    ys, xs = np.where(alpha > 0.5)
    top, cx = ys.min(), int(np.median(xs[ys < ys.min() + 300]))
    y0, y1, x0, x1 = top + 60, top + 260, cx - 120, cx + 120
    roi = bgr[y0:y1, x0:x1].astype(int)
    white = (roi.min(2) > 215).astype(np.uint8)
    n, l, s, c = cv2.connectedComponentsWithStats(white, 8)
    cand = [(s[i], c[i]) for i in range(1, n) if 150 < s[i, 4] < 2500 and 0.6 < s[i, 2] / max(1, s[i, 3]) < 2.0]
    cand.sort(key=lambda z: -z[0][4])
    eyes = sorted(cand[:2], key=lambda z: z[1][0])
    return [((int(cc[0] + x0), int(cc[1] + y0)), (int(st[2] / 2 + 3), int(st[3] / 2 + 3))) for st, cc in eyes]


def add_lids(bgr, eyes):
    out = bgr.copy()
    for (cx, cy), (ax, ay) in eyes:
        ring = []
        for ang in np.linspace(0, 2 * np.pi, 24, endpoint=False):
            px, py = int(cx + (ax + 6) * np.cos(ang)), int(cy + (ay + 6) * np.sin(ang))
            ring.append(bgr[py, px])
        col = np.median(np.array(ring), 0).astype(int).tolist()
        cv2.ellipse(out, (cx, cy), (ax + 1, ay + 1), 0, 0, 360, col, -1, cv2.LINE_AA)
        cv2.ellipse(out, (cx, cy - 2), (ax, max(3, ay // 3)), 0, 10, 170, (25, 12, 30), 3, cv2.LINE_AA)
    return out


class Puppet:
    def __init__(self, path, talk_path):
        bgr = cv2.imread(path)
        talk = cv2.imread(talk_path) if talk_path and os.path.exists(talk_path) else bgr
        if talk.shape != bgr.shape:
            talk = cv2.resize(talk, (bgr.shape[1], bgr.shape[0]))
        self.alpha = cutout(bgr)
        ys, xs = np.where(self.alpha > 0.5)
        self.top, self.foot = ys.min(), ys.max()
        self.cx = (xs.min() + xs.max()) / 2
        self.height = self.foot - self.top
        eyes = find_eyes(bgr, self.alpha)
        print(f"[puppet] mata terdeteksi: {eyes}", flush=True)
        # mulut: hanya area yang berbeda antara gambar diam dan bicara (sekitar wajah)
        diff = (np.abs(bgr.astype(int) - talk.astype(int)).max(2) > 40).astype(np.uint8)
        if eyes:
            ey = max(e[0][1] for e in eyes)
            diff[:ey + 10] = 0
            diff[ey + 160:] = 0
        mm = cv2.dilate(diff, np.ones((9, 9), np.uint8))
        mm = cv2.GaussianBlur(mm.astype(np.float32), (9, 9), 0)[..., None]
        talk_m = (talk * mm + bgr * (1 - mm)).astype(np.uint8)
        a = self.alpha[..., None]
        mk = lambda im: np.dstack([im.astype(np.float32) / 255, a[..., 0]])
        self.var = {
            (0, 0): mk(bgr), (0, 1): mk(add_lids(bgr, eyes)),
            (1, 0): mk(talk_m), (1, 1): mk(add_lids(talk_m, eyes)),
        }
        h, w = bgr.shape[:2]
        self.X, self.Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        self.neck = (self.cx, (max(e[0][1] for e in eyes) + 85) if eyes else self.top + 240)

    def frame(self, t, talk, blink, head_extra=0.0):
        img = self.var[(int(talk), int(blink))]
        X, Y = self.X, self.Y
        px, py = self.neck
        # kepala miring (rambut ikut, makin ke bawah makin sedikit)
        th = math.radians(2.2 * math.sin(2 * math.pi * t / 4.1) + head_extra)
        wh = np.clip((py + 25 - Y) / 90.0, 0, 1)
        rx = px + math.cos(-th) * (X - px) - math.sin(-th) * (Y - py)
        ry = py + math.sin(-th) * (X - px) + math.cos(-th) * (Y - py)
        mx = X + wh * (rx - X); my = Y + wh * (ry - Y)
        # ujung gaun berkibar + rambut samping bergoyang
        wb = np.clip((Y - (self.top + 0.62 * self.height)) / (0.38 * self.height), 0, 1) ** 1.4
        mx = mx - wb * 7 * np.sin(2 * np.pi * 0.8 * t + Y * 0.025)
        hs = (np.clip((np.abs(X - px) - 60) / 120, 0, 1) * np.clip((Y - py) / 150, 0, 1)
              * np.clip((self.top + 0.65 * self.height - Y) / 200, 0, 1))
        mx = mx - hs * 4 * np.sin(2 * np.pi * 0.6 * t + Y * 0.018 + 1.0)
        # napas
        s = 1 + 0.007 * math.sin(2 * math.pi * t / 3.2)
        my = self.foot + (my - self.foot) / s
        return cv2.remap(img, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))

    def place(self, rgba, x, foot, height, sway_deg):
        s = height / self.height
        c, sn = math.cos(math.radians(sway_deg)) * s, math.sin(math.radians(sway_deg)) * s
        # M: titik kaki karakter -> (x, foot) di dunia, diputar & diskalakan
        M = np.array([[c, -sn, x - (c * self.cx - sn * self.foot)],
                      [sn, c, foot - (sn * self.cx + c * self.foot)]], np.float32)
        return cv2.warpAffine(rgba, M, (W, H), flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))


# ---------------------------------------------------------------- dunia
def noise_tex(w, h, scale, blur, seed):
    r = np.random.default_rng(seed).random((h // scale + 1, w // scale + 1)).astype(np.float32)
    r = cv2.GaussianBlur(r, (0, 0), blur)
    r = cv2.resize(r, (w, h), interpolation=cv2.INTER_CUBIC)
    r = (r - r.min()) / (r.max() - r.min() + 1e-6)
    return r


def band(y0, y1, y2, y3):
    y = np.arange(H, dtype=np.float32)
    m = np.clip((y - y0) / max(1, y1 - y0), 0, 1) * np.clip((y3 - y) / max(1, y3 - y2), 0, 1)
    return m[:, None, None]


def caption_img(text, color):
    f = ImageFont.truetype(os.path.join(ROOT, "fonts", "Anton-Regular.ttf"), 66)
    words, lines, cur = text.split(), [], ""
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    for wd in words:
        trial = (cur + " " + wd).strip()
        if d.textlength(trial, font=f) > 900 and cur:
            lines.append(cur); cur = wd
        else:
            cur = trial
    lines.append(cur)
    lh = 84
    im = Image.new("RGBA", (W, lh * len(lines) + 30), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    for i, ln in enumerate(lines):
        tw = dr.textlength(ln, font=f)
        dr.text(((W - tw) / 2, 10 + i * lh), ln, font=f, fill=color, stroke_width=7, stroke_fill=(0, 0, 0, 255))
    a = np.asarray(im).astype(np.float32) / 255
    return a[..., [2, 1, 0, 3]]  # ke BGRA


def lantern_level(t):
    v = 0.75 + 0.12 * math.sin(t * 9.1) + 0.08 * math.sin(t * 23.7 + 1.1)
    if (t % 2.9) < 0.08 or 4.4 < (t % 7.3) < 4.47:  # kedip mendadak
        v *= 0.35
    return max(0.0, min(1.0, v))


def main(cfg_path):
    C = json.load(open(cfg_path))
    name = C["nama"]
    work = os.path.join(ROOT, "work-puppet"); os.makedirs(work, exist_ok=True)
    out_dir = os.path.join(ROOT, "out"); os.makedirs(out_dir, exist_ok=True)

    # --- suara & timeline
    narr = [tts(s, f"{work}/n{i}.wav", "id-ID-GadisNeural", "-4%", "-10Hz", "lowpass=f=7000")
            for i, s in enumerate(C["narasi"])]
    ghost = tts(C["ucapan_hantu"], f"{work}/g.wav", "id-ID-GadisNeural", "-18%", "-22Hz",
                "aecho=0.8:0.7:70|140:0.45|0.25,lowpass=f=5200")
    caps, t, segs = [], 0.7, []
    for s, x in zip(C["narasi"], narr):
        d = len(x) / SR
        caps.append((t, t + d, s, (255, 255, 255, 255))); segs.append((t, x)); t += d + 0.35
    t_off = t + 0.3
    t_rev = t_off + 0.55
    t_g = t_rev + 0.7
    gd = len(ghost) / SR
    caps.append((t_g, t_g + gd + 0.3, C["ucapan_hantu"], (235, 70, 70, 255)))
    segs.append((t_g, ghost))
    total = t_g + gd + 1.4
    n_au = int(total * SR)
    vo = np.zeros(n_au, np.float32)
    for st, x in segs:
        i = int(st * SR); vo[i:i + len(x)] += x[: n_au - i]
    mix = vo + ambience(n_au, t_off, t_rev)
    mix = mix / (np.abs(mix).max() + 1e-6) * 0.92
    wav_path = f"{work}/mix.wav"
    with wave.open(wav_path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())

    # mulut: amplop suara hantu, dengan histeresis
    gi = int(t_g * SR)
    env = np.abs(np.pad(vo[gi: gi + len(ghost)], (0, 0)))
    hop = SR // FPS
    genv = [env[k * hop:(k + 1) * hop].mean() if k * hop < len(env) else 0 for k in range(int(gd * FPS) + 2)]
    gmax = max(genv) + 1e-6
    mouth, open_ = [], False
    for v in genv:
        v /= gmax
        open_ = v > 0.32 if not open_ else v > 0.18
        mouth.append(open_)

    # --- aset visual
    bg = cv2.resize(cv2.imread(os.path.join(ROOT, C["latar"])), (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255
    P = Puppet(os.path.join(ROOT, C["karakter"]), os.path.join(ROOT, C.get("karakter_bicara", "")))
    lx, ly = C["lentera"]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    glow = np.exp(-(((xx - lx) ** 2 + (yy - ly) ** 2) / (2 * 170.0 ** 2)))[..., None]
    glow_col = np.array([90, 190, 255], np.float32) / 255  # BGR hangat
    fog_a = noise_tex(W + 900, H, 24, 6, 1); fog_b = noise_tex(W + 900, H, 40, 5, 2)
    fog_back = band(950, 1200, 1500, 1750) * 0.55
    fog_front = band(1450, 1700, 1920, 1921) * 0.7
    fog_col = np.array([0.72, 0.78, 0.70], np.float32)
    vig = (1 - 0.55 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)).clip(0.25, 1)[..., None]
    dust = rng.random((70, 4)) * [W, H, 1, 1]
    caps_img = [(a, b, caption_img(txt, col)) for a, b, txt, col in caps]
    far, near = C["posisi_jauh"], C["posisi_dekat"]
    tint = np.array([0.96, 0.94, 0.84], np.float32)
    blink_at = np.arange(1.2, total, 3.1) + rng.random(len(np.arange(1.2, total, 3.1))) * 0.8

    nfr = int(total * FPS)
    out_mp4 = os.path.join(out_dir, f"{name}.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", wav_path, "-c:v", "libx264", "-preset", "veryfast",
                           "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
                           "-movflags", "+faststart", out_mp4], stdin=subprocess.PIPE)
    preview_k = int((t_g + 0.4) * FPS)
    print(f"[puppet] durasi {total:.1f}s, {nfr} frame", flush=True)

    for k in range(nfr):
        t = k / FPS
        dark = t_off <= t < t_rev
        revealed = t >= t_rev
        lv = 0.0 if dark else lantern_level(t)
        world = bg * (0.78 + 0.22 * lv)
        world = world + glow * glow_col * (0.45 * lv)
        # kabut belakang
        off = int(18 * t) % 900
        world = world * (1 - fog_back * fog_a[:, off:off + W, None]) + fog_col * fog_back * fog_a[:, off:off + W, None]

        # sosok
        if not dark:
            blink = (not revealed) and any(0 <= t - b < 0.13 for b in blink_at)
            talk = False
            if revealed and t >= t_g:
                gk = int((t - t_g) * FPS)
                talk = gk < len(mouth) and mouth[gk]
            head_extra = 0.0
            if revealed:
                head_extra = 9 * min(1.0, (t - t_rev) / 1.6) ** 2  # kepala pelan miring makin jauh
            rgba = P.frame(t, talk, blink, head_extra)
            pos = near if revealed else far
            sway = 0.8 * math.sin(2 * math.pi * t / 5.3)
            g = P.place(rgba, pos["x"], pos["kaki"], pos["tinggi"], sway)
            ga = g[..., 3:4] * 0.95
            halo = cv2.GaussianBlur(g[..., 3], (0, 0), 14)[..., None]
            world = world + halo * np.array([0.55, 0.62, 0.45], np.float32) * 0.35
            if not revealed:  # bayangan di lantai
                sh_ = np.zeros((H, W), np.float32)
                cv2.ellipse(sh_, (int(pos["x"]), int(pos["kaki"])), (int(pos["tinggi"] * 0.17), int(pos["tinggi"] * 0.03)),
                            0, 0, 360, 1.0, -1, cv2.LINE_AA)
                sh_ = cv2.GaussianBlur(sh_, (0, 0), 8)[..., None]
                world = world * (1 - 0.4 * sh_)
            world = world * (1 - ga) + g[..., :3] * tint * (0.82 + 0.18 * lv) * ga

        # kabut depan + debu
        off2 = int(30 * t) % 900
        fb = fog_front * fog_b[:, off2:off2 + W, None]
        world = world * (1 - fb) + fog_col * fb
        if not dark:
            for d in dust:
                x = (d[0] + 12 * t * (d[2] - 0.5) + 8 * math.sin(t * 0.7 + d[3] * 6)) % W
                y = (d[1] - 10 * t * d[3]) % H
                cv2.circle(world, (int(x), int(y)), 2, (0.85, 0.9, 0.8), -1, cv2.LINE_AA)
        if dark:
            world = world * 0.1

        # kamera
        if revealed:
            z = 1.0 + 0.04 * min(1.0, (t - t_rev) / 3)
            cx, cy = W / 2, H * 0.42
            shk = 16 * math.exp(-(t - t_rev) * 5)
            jx, jy = shk * math.sin(t * 77), shk * math.cos(t * 63)
        else:
            p = min(1.0, t / max(1.0, t_off))
            p = p * p * (3 - 2 * p)
            z = 1.0 + 0.16 * p
            cx, cy = far["x"], far["kaki"] - far["tinggi"] * 0.55
            jx, jy = 3 * math.sin(t * 0.9), 2 * math.sin(t * 1.3)
        M = np.array([[z, 0, (1 - z) * cx + jx], [0, z, (1 - z) * cy + jy]], np.float32)
        frame = cv2.warpAffine(world, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

        # kilat merah saat muncul, vinyet, grain
        if revealed and t - t_rev < 0.25:
            a = 1 - (t - t_rev) / 0.25
            frame = frame * (1 - 0.35 * a) + np.array([0.1, 0.05, 0.75], np.float32) * 0.35 * a
        frame = frame * vig
        frame = frame + rng.normal(0, 0.022, (H // 2, W // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1)

        # teks
        for a, b, ci in caps_img:
            if a <= t < b:
                fade = min(1.0, (t - a) / 0.12, (b - t) / 0.12)
                hh = ci.shape[0]; y0 = 1560 - hh // 2
                al = ci[..., 3:4] * fade
                frame[y0:y0 + hh] = frame[y0:y0 + hh] * (1 - al) + ci[..., :3] * al

        out = (np.clip(frame, 0, 1) * 255).astype(np.uint8)
        ff.stdin.write(out.tobytes())
        if k == preview_k:
            cv2.imwrite(os.path.join(out_dir, f"{name}-preview.jpg"), out, [cv2.IMWRITE_JPEG_QUALITY, 90])
        if k % 60 == 0:
            print(f"[puppet] frame {k}/{nfr}", flush=True)
    ff.stdin.close(); ff.wait()
    print(f"[puppet] selesai: {out_mp4}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "puppet/tes-stasiun.json")
