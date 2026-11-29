"""Episode puppet 2D: beberapa scene (latar dari grid Flow), satu karakter hantu, narasi + teks, akhir jumpscare.

Pakai: python puppet/render_episode.py puppet/ep-tes-stasiun.json
Hasil: out/<nama>.mp4 + out/<nama>-preview.jpg
"""
import json, math, os, subprocess, sys, wave

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_puppet import (W, H, FPS, SR, ROOT, Puppet, ambience, band, caption_img, lantern_level,
                           noise_tex, tts)
from grid import split_grid

rng = np.random.default_rng(11)


def load_bg(spec, grids):
    if spec.startswith("grid:"):
        _, rest = spec.split(":", 1)
        if "#" in rest:
            gname, idx = rest.split("#")
        else:
            gname, idx = "utama", rest
        return grids[gname][int(idx) - 1].astype(np.float32) / 255
    img = cv2.imread(os.path.join(ROOT, spec))
    return cv2.resize(img, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255


def cam_matrix(sc, p, t):
    kind = sc.get("cam", "push")
    fx, fy = sc.get("fokus", [W / 2, H / 2])
    e = p * p * (3 - 2 * p)
    if kind == "pan_left":
        z = 1.14; cx = W * (0.62 - 0.24 * e); cy = fy
    elif kind == "pan_right":
        z = 1.14; cx = W * (0.38 + 0.24 * e); cy = fy
    elif kind == "zoom_out":
        z = 1.16 - 0.16 * e; cx, cy = fx, fy
    else:  # push
        z = 1.0 + 0.15 * e; cx, cy = fx, fy
    jx, jy = 3 * math.sin(t * 0.9), 2 * math.sin(t * 1.3)
    return z, cx, cy, jx, jy


def main(cfg_path):
    C = json.load(open(cfg_path))
    name = C["nama"]
    work = os.path.join(ROOT, "work-puppet"); os.makedirs(work, exist_ok=True)
    out_dir = os.path.join(ROOT, "out"); os.makedirs(out_dir, exist_ok=True)

    grids = {}
    g = C.get("grid")
    if isinstance(g, str):
        g = {"utama": g}
    for k, v in (g or {}).items():
        grids[k] = split_grid(os.path.join(ROOT, v))

    # ---------- suara & timeline
    scenes, caps, segs, t, n = [], [], [], 0.0, 0
    for si, sc in enumerate(C["scenes"]):
        start = t; t += 0.45
        for s in sc["narasi"]:
            x = tts(s, f"{work}/s{si}_{n}.wav", "id-ID-GadisNeural", "-4%", "-10Hz", "lowpass=f=7000"); n += 1
            d = len(x) / SR
            caps.append((t, t + d + 0.1, s, (255, 255, 255, 255))); segs.append((t, x)); t += d + 0.3
        t += 0.35
        scenes.append({**sc, "t0": start, "t1": t})
    A = C["akhir"]
    t_off = t + 0.2
    t_rev = t_off + 0.55
    ghost = tts(A["ucapan"], f"{work}/g.wav", "id-ID-GadisNeural", "-18%", "-22Hz",
                "aecho=0.8:0.7:70|140:0.45|0.25,lowpass=f=5200")
    t_g = t_rev + 0.7
    gd = len(ghost) / SR
    caps.append((t_g, t_g + gd + 0.3, A["ucapan"], (235, 70, 70, 255)))
    segs.append((t_g, ghost))
    total = t_g + gd + 1.4
    scenes[-1]["t1"] = total  # scene terakhir berlanjut ke akhir

    n_au = int(total * SR)
    vo = np.zeros(n_au, np.float32)
    for st, x in segs:
        i = int(st * SR); vo[i:i + len(x)] += x[: n_au - i]
    mix = vo + ambience(n_au, t_off, t_rev)
    # bunyi "wush" pelan di tiap pergantian scene
    for sc in scenes[1:]:
        i = int(sc["t0"] * SR); L = int(0.5 * SR)
        if i + L < n_au:
            nz = rng.standard_normal(L).astype(np.float32)
            nz = np.convolve(nz, np.ones(60) / 60, mode="same") * np.hanning(L) * 0.9
            mix[i:i + L] += nz
    mix = mix / (np.abs(mix).max() + 1e-6) * 0.92
    wav_path = f"{work}/mix.wav"
    with wave.open(wav_path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())

    gi = int(t_g * SR)
    env = np.abs(vo[gi: gi + len(ghost)])
    hop = SR // FPS
    genv = [env[k * hop:(k + 1) * hop].mean() if k * hop < len(env) else 0 for k in range(int(gd * FPS) + 2)]
    gmax = max(genv) + 1e-6
    mouth, open_ = [], False
    for v in genv:
        v /= gmax
        open_ = v > 0.32 if not open_ else v > 0.18
        mouth.append(open_)

    # ---------- aset visual
    for sc in scenes:
        sc["bg"] = load_bg(sc["latar"], grids)
    P = Puppet(os.path.join(ROOT, C["karakter"]), os.path.join(ROOT, C.get("karakter_bicara", "")))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for sc in scenes:
        if sc.get("lampu"):
            lx, ly = sc["lampu"]
            sc["glow"] = np.exp(-(((xx - lx) ** 2 + (yy - ly) ** 2) / (2 * 170.0 ** 2)))[..., None]
    glow_col = np.array([90, 190, 255], np.float32) / 255
    fog_a = noise_tex(W + 900, H, 24, 6, 1); fog_b = noise_tex(W + 900, H, 40, 5, 2)
    fog_back = band(950, 1200, 1500, 1750) * 0.45
    fog_front = band(1450, 1700, 1920, 1921) * 0.6
    fog_col = np.array([0.72, 0.78, 0.70], np.float32)
    vig = (1 - 0.55 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)).clip(0.25, 1)[..., None]
    dust = rng.random((70, 4)) * [W, H, 1, 1]
    caps_img = [(a, b, caption_img(txt, col)) for a, b, txt, col in caps]
    near = A["posisi_dekat"]
    tint = np.array([0.96, 0.94, 0.84], np.float32)
    blink_at = np.arange(1.2, total, 3.1) + rng.random(len(np.arange(1.2, total, 3.1))) * 0.8

    nfr = int(total * FPS)
    out_mp4 = os.path.join(out_dir, f"{name}.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", wav_path, "-c:v", "libx264", "-preset", "veryfast",
                           "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
                           "-movflags", "+faststart", out_mp4], stdin=subprocess.PIPE)
    preview_k = int((t_g + 0.4) * FPS)
    print(f"[episode] {len(scenes)} scene, durasi {total:.1f}s, {nfr} frame", flush=True)

    for k in range(nfr):
        t = k / FPS
        sc = next(s for s in scenes if s["t0"] <= t < s["t1"] or s is scenes[-1])
        last = sc is scenes[-1]
        dark = last and t_off <= t < t_rev
        revealed = last and t >= t_rev
        flick = "kedip" in sc.get("fx", [])
        lv = 0.0 if dark else lantern_level(t)
        if flick and not dark:
            lv = lv * (0.4 if (t * 7.3) % 3.1 < 0.25 else 1.0)
        world = sc["bg"] * (0.78 + 0.22 * lv)
        if sc.get("glow") is not None:
            world = world + sc["glow"] * glow_col * (0.45 * lv)
        off = int(18 * t) % 900
        fa = fog_back * fog_a[:, off:off + W, None]
        world = world * (1 - fa) + fog_col * fa

        so = sc.get("sosok")
        if (so or revealed) and not dark:
            blink = (not revealed) and any(0 <= t - b < 0.13 for b in blink_at)
            talk = False
            if revealed and t >= t_g:
                gk = int((t - t_g) * FPS)
                talk = gk < len(mouth) and mouth[gk]
            head_extra = 9 * min(1.0, (t - t_rev) / 1.6) ** 2 if revealed else 0.0
            pos = near if revealed else so
            rgba = P.frame(t, talk, blink, head_extra)
            gpl = P.place(rgba, pos["x"], pos["kaki"], pos["tinggi"], 0.8 * math.sin(2 * math.pi * t / 5.3))
            op = 0.95
            if not revealed and so.get("samar"):
                op = 0.35 + 0.3 * (0.5 + 0.5 * math.sin(t * 2.3)) * (0.3 if (t * 5.1) % 2.3 < 0.2 else 1)
            ga = gpl[..., 3:4] * op
            halo = cv2.GaussianBlur(gpl[..., 3], (0, 0), 14)[..., None]
            world = world + halo * np.array([0.55, 0.62, 0.45], np.float32) * 0.35 * op
            world = world * (1 - ga) + gpl[..., :3] * tint * (0.82 + 0.18 * lv) * ga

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

        if revealed:
            z = 1.0 + 0.04 * min(1.0, (t - t_rev) / 3)
            cx, cy = W / 2, H * 0.42
            shk = 16 * math.exp(-(t - t_rev) * 5)
            jx, jy = shk * math.sin(t * 77), shk * math.cos(t * 63)
        else:
            end = t_off if last else sc["t1"]
            p = min(1.0, (t - sc["t0"]) / max(0.5, end - sc["t0"]))
            z, cx, cy, jx, jy = cam_matrix(sc, p, t)
        M = np.array([[z, 0, (1 - z) * cx + jx], [0, z, (1 - z) * cy + jy]], np.float32)
        frame = cv2.warpAffine(world, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

        # transisi gelap singkat antar scene
        for s2 in scenes[1:]:
            dt = t - s2["t0"]
            if -0.18 <= dt < 0.22:
                frame = frame * (abs(dt) / 0.2 if dt < 0 else dt / 0.22)
        if revealed and t - t_rev < 0.25:
            a = 1 - (t - t_rev) / 0.25
            frame = frame * (1 - 0.35 * a) + np.array([0.1, 0.05, 0.75], np.float32) * 0.35 * a
        frame = frame * vig
        frame = frame + rng.normal(0, 0.022, (H // 2, W // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1)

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
        if k % 90 == 0:
            print(f"[episode] frame {k}/{nfr}", flush=True)
    ff.stdin.close(); ff.wait()
    print(f"[episode] selesai: {out_mp4}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "puppet/ep-tes-stasiun.json")
