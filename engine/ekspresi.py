"""Ekspresi wajah otomatis dengan LivePortrait (MIT) + MediaPipe (Apache-2.0). Tanpa video penggerak, tanpa InsightFace.

Pakai (dari folder LivePortrait):
  python ekspresi.py <gambar> <preset> <detik> <keluaran.mp4> [fps_hitung=12] [bagian i/N]
  python ekspresi.py gabung <keluaran.mp4.frames> <fps_hitung> <keluaran.mp4>   (setelah semua bagian selesai)
Preset: diam, takut, seringai, menoleh, teriak. Beberapa wajah: "takut,seringai" (urut kiri->kanan)
"""
import math, os, subprocess, sys, time
import cv2
import numpy as np
import torch

sys.path.insert(0, os.getcwd())
from src.config.inference_config import InferenceConfig
from src.config.crop_config import CropConfig
from src.live_portrait_wrapper import LivePortraitWrapper
from src.utils.human_landmark_runner import LandmarkRunner
from src.utils.crop import crop_image, prepare_paste_back, paste_back
from src.utils.camera import get_rotation_matrix
from src.utils.retargeting_utils import calc_eye_close_ratio, calc_lip_close_ratio

torch.set_num_threads(os.cpu_count() or 4)
MP_MODEL = os.environ.get("MP_FACE_MODEL", "face_landmarker.task")


# ---------------------------------------------------------------- deteksi wajah (MediaPipe)
def _pt5(L, w, h, x0=0.0, y0=0.0, k=1.0):
    P = np.array([[p.x * w, p.y * h] for p in L], np.float32) / k + [x0, y0]
    le = (P[33] + P[133]) / 2; re = (P[362] + P[263]) / 2
    return np.stack([le, re, P[1], P[61], P[291]]).astype(np.float32)


def wajar(pt):
    """Buang 'wajah' palsu (pohon, bulan): susunan mata-hidung-mulut harus masuk akal."""
    e = np.linalg.norm(pt[0] - pt[1]); m = np.linalg.norm(pt[3] - pt[4])
    mata_y = (pt[0][1] + pt[1][1]) / 2; mulut_y = (pt[3][1] + pt[4][1]) / 2
    v = (mulut_y - mata_y) / max(e, 1e-3)
    return 0.4 < m / e < 1.4 and 0.5 < v < 1.8 and mata_y < pt[2][1] < mulut_y


def terang(img, pt):
    """Bulan purnama sering 'terlihat' seperti wajah: area sangat terang & pucat dibuang."""
    e = np.linalg.norm(pt[0] - pt[1]); c = pt.mean(0).astype(int); r = max(3, int(0.8 * e))
    a = img[max(0, c[1] - r):c[1] + r, max(0, c[0] - r):c[0] + r].astype(np.float32)
    return a.size > 0 and a.mean() > 180 and a.std(axis=2).mean() < 40


def cek_ulang(det, img, pt, mp):
    """Potong ketat di sekitar kandidat, perbesar, deteksi lagi; wajah asli muncul lagi di tempat yang sama."""
    e = np.linalg.norm(pt[0] - pt[1]); c = pt.mean(0); r = int(2.2 * e)
    H, W = img.shape[:2]; x0, y0 = max(0, int(c[0]) - r), max(0, int(c[1]) - r)
    crop = np.ascontiguousarray(img[y0:min(H, int(c[1]) + r), x0:min(W, int(c[0]) + r)])
    k = 512 / max(crop.shape[:2]); crop = cv2.resize(crop, (int(crop.shape[1] * k), int(crop.shape[0] * k)))
    for L in det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(crop))).face_landmarks or []:
        q = _pt5(L, crop.shape[1], crop.shape[0], x0, y0, k)
        if np.linalg.norm(q.mean(0) - c) < 0.35 * e: return True
    return False


def semua_wajah(img_rgb):
    """Cari semua wajah, termasuk yang kecil di adegan penuh: gambar utuh dulu, lalu potongan bertumpuk yang diperbesar."""
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    opt = vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=MP_MODEL), num_faces=4,
                                       min_face_detection_confidence=0.2, min_face_presence_confidence=0.2)
    det = vision.FaceLandmarker.create_from_options(opt)
    H, W = img_rgb.shape[:2]
    jendela = [(0, 0, W, H)]
    for frac in (0.6, 0.4):
        s = int(min(W, H) * frac) if frac < 1 else min(W, H)
        s = max(s, int(max(W, H) * frac * 0.7))
        s = min(s, W, H); st = max(1, s // 2)
        for y in list(range(0, H - s + 1, st)) + [H - s]:
            for x in list(range(0, W - s + 1, st)) + [W - s]:
                jendela.append((x, y, s, s))
    hasil = []
    for (x, y, w, h) in jendela:
        crop = np.ascontiguousarray(img_rgb[y:y + h, x:x + w])
        k = 768 / max(w, h)
        if k > 1: crop = cv2.resize(crop, (int(w * k), int(h * k)), interpolation=cv2.INTER_CUBIC)
        else: k = 1.0
        res = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=crop))
        for L in res.face_landmarks or []:
            pt = _pt5(L, crop.shape[1], crop.shape[0], x, y, k)
            jarak = np.linalg.norm(pt[0] - pt[1])
            if jarak < 8: continue
            c = pt[:2].mean(0)
            if not wajar(pt) or terang(img_rgb, pt) or not cek_ulang(det, img_rgb, pt, mp): continue
            if all(np.linalg.norm(c - q[:2].mean(0)) > 1.6 * max(jarak, np.linalg.norm(q[0] - q[1])) for q in hasil):
                hasil.append(pt)
    hasil.sort(key=lambda q: q[:, 0].mean())                      # urut kiri -> kanan
    return hasil


# ---------------------------------------------------------------- pengubah ekspresi (dari gradio_pipeline LivePortrait)
def eyeball(d, x, y):
    if x > 0: d[0, 11, 0] += x * 0.0007; d[0, 15, 0] += x * 0.001
    else: d[0, 11, 0] += x * 0.001; d[0, 15, 0] += x * 0.0007
    d[0, 11, 1] += y * -0.001; d[0, 15, 1] += y * -0.001
    return d


def smile(d, v):
    d[0, 20, 1] += v * -0.01; d[0, 14, 1] += v * -0.02; d[0, 17, 1] += v * 0.0065; d[0, 17, 2] += v * 0.003
    d[0, 13, 1] += v * -0.00275; d[0, 16, 1] += v * -0.00275; d[0, 3, 1] += v * -0.0035; d[0, 7, 1] += v * -0.0035
    return d


def eyebrow(d, v):
    if v > 0: d[0, 1, 1] += v * 0.001; d[0, 2, 1] += v * -0.001
    else:
        d[0, 1, 0] += v * -0.001; d[0, 2, 0] += v * 0.001; d[0, 1, 1] += v * 0.0003; d[0, 2, 1] += v * -0.0003
    return d


def aaa(d, v):  # mulut terbuka "aaa" (rentang LivePortrait -90..120)
    d[0, 20, 2] += v * -0.001; d[0, 20, 1] += v * -0.001; d[0, 14, 1] += v * -0.001
    return d


# ---------------------------------------------------------------- preset gerak per waktu
def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)


def kedip(t, period=2.9, off=0.6):
    k = (t + off) % period
    return 1 - math.sin(math.pi * k / 0.2) if k < 0.2 else 1.0     # 1 = buka, ~0 = tutup


def preset(nama, t, D):
    p = dict(pitch=1.5 * math.sin(0.45 * t), yaw=2.0 * math.sin(0.6 * t), roll=0.8 * math.sin(0.35 * t),
             ex=0.0, ey=0.0, buka=0.0, alis=0.0, senyum=0.0, mulut=0.0, mata=kedip(t))
    r = ease(t / max(D * 0.4, 0.1))
    if nama == "takut":
        p["alis"] = 14 * r; p["mata"] *= 1.0 + 0.18 * r
        p["ex"] = 14 * math.tanh(3 * math.sin(2 * math.pi * t / 1.8))        # melirik kiri-kanan gelisah
        p["mulut"] = 22 * r + 6 * math.sin(7 * t) * r
        p["roll"] += 1.0 * math.sin(13 * t) * r; p["yaw"] += 6 * r
    elif nama == "seringai":
        p["senyum"] = 1.1 * r; p["alis"] = -14 * r; p["mata"] = min(p["mata"], 1 - 0.25 * r)
        p["roll"] += 7 * r; p["pitch"] -= 5 * r; p["ex"] = 0; p["yaw"] *= 0.3
    elif nama == "menoleh":
        lead = ease(t / max(D * 0.25, 0.1)); turn = ease((t - D * 0.15) / max(D * 0.55, 0.1))
        p["ex"] = -22 * lead * (1 - 0.6 * turn); p["yaw"] += -20 * turn; p["alis"] = 9 * turn
        p["mulut"] = 15 * turn
    elif nama == "teriak":
        p["mulut"] = 12 * r; p["buka"] = 0.55 * r + 0.05 * math.sin(9 * t) * r; p["alis"] = 22 * r; p["mata"] *= 1 + 0.25 * r
        p["pitch"] += 7 * r; p["roll"] += 1.5 * math.sin(17 * t) * r
    return p


# ---------------------------------------------------------------- utama
@torch.no_grad()
def main(src, presets, detik, out, fps=12, bagian=None):
    t0 = time.time()
    inf = InferenceConfig(flag_force_cpu=True, flag_use_half_precision=False)
    ccfg = CropConfig()
    lp = LivePortraitWrapper(inference_cfg=inf)
    lmr = LandmarkRunner(ckpt_path=ccfg.landmark_ckpt_path, onnx_provider="cpu", device_id=0)

    img = cv2.cvtColor(cv2.imread(src), cv2.COLOR_BGR2RGB)
    wajah = semua_wajah(img)
    if not wajah:   # bukan error: adegan ini nanti memakai gerak kamera biasa (Gaya A)
        print(f"::warning::Wajah tidak terdeteksi di {src}; adegan ini memakai gerak kamera biasa.", flush=True)
        os._exit(0)
    daftar = presets.split(",")
    print(f"[ekspresi] {len(wajah)} wajah ditemukan (kiri->kanan), preset {daftar}", flush=True)
    F = []
    for i, pts in enumerate(wajah):
        crop = crop_image(img, pts, dsize=ccfg.dsize, scale=ccfg.scale, vx_ratio=ccfg.vx_ratio, vy_ratio=ccfg.vy_ratio, flag_do_rot=ccfg.flag_do_rot)
        lmk = lmr.run(img, pts)
        I_s = lp.prepare_source(cv2.resize(crop["img_crop"], (256, 256), interpolation=cv2.INTER_AREA))
        info = lp.get_kp_info(I_s)
        F.append(dict(crop=crop, lmk=lmk, info=info, f_s=lp.extract_feature_3d(I_s), x_s=lp.transform_keypoint(info),
                      R_s=get_rotation_matrix(info["pitch"], info["yaw"], info["roll"]),
                      mask=prepare_paste_back(inf.mask_crop, crop["M_c2o"], dsize=(img.shape[1], img.shape[0])),
                      eye0=float(calc_eye_close_ratio(lmk[None]).mean()), lip0=float(calc_lip_close_ratio(lmk[None])[0][0]), preset=daftar[min(i, len(daftar) - 1)],
                      off=0.37 * i))
        print(f"[ekspresi] wajah {i + 1} di ({pts[:, 0].mean():.0f},{pts[:, 1].mean():.0f}): lebar mata {np.linalg.norm(pts[0] - pts[1]):.0f}px, preset {F[-1]['preset']}", flush=True)

    n = max(2, int(round(detik * fps)))
    tmp = out + ".frames"; os.makedirs(tmp, exist_ok=True)
    # bagian "i/N": mesin ke-i hanya menghitung frame k dengan k % N == i (beban rata), digabung di akhir
    bi, bn = (int(x) for x in bagian.split("/")) if bagian else (0, 1)
    for k in range(bi, n, bn):
        t = k / fps; full = img
        for f in F:
            info = f["info"]; p = preset(f["preset"], t + f["off"], detik)
            R_d = get_rotation_matrix(info["pitch"] + p["pitch"], info["yaw"] + p["yaw"], info["roll"] + p["roll"])
            R_new = (R_d @ f["R_s"].permute(0, 2, 1)) @ f["R_s"]
            d = info["exp"].clone()
            d = eyeball(d, p["ex"], p["ey"])
            if p["senyum"]: d = smile(d, p["senyum"])
            if p["alis"]: d = eyebrow(d, p["alis"])
            if p["mulut"]: d = aaa(d, p["mulut"])
            x_d = info["scale"] * (info["kp"] @ R_new + d) + info["t"]
            x_d = x_d + lp.retarget_eye(f["x_s"], lp.calc_combined_eye_ratio([[f["eye0"] * p["mata"]]], f["lmk"]))
            if p["buka"]:
                x_d = x_d + lp.retarget_lip(f["x_s"], lp.calc_combined_lip_ratio([f["lip0"] + p["buka"]], f["lmk"]))
            x_d = lp.stitching(f["x_s"], x_d)
            o = lp.parse_output(lp.warp_decode(f["f_s"], f["x_s"], x_d)["out"])[0]
            full = paste_back(o, f["crop"]["M_c2o"], full, f["mask"])
        cv2.imwrite(f"{tmp}/{k:04d}.png", cv2.cvtColor(full, cv2.COLOR_RGB2BGR))
        print(f"[ekspresi] frame {k + 1}/{n} ({time.time() - t0:.0f} dtk)", flush=True)
    if bagian:
        print(f"[ekspresi] bagian {bagian} selesai, {time.time() - t0:.0f} dtk", flush=True); os._exit(0)
    gabung(tmp, fps, out)
    print(f"[ekspresi] selesai {out}: {n} frame x {len(F)} wajah, {time.time() - t0:.0f} dtk total", flush=True)
    os._exit(0)   # hindari error MediaPipe saat penutupan


def gabung(tmp, fps, out):
    """Satukan frame (12/10 fps) jadi video 30 fps yang halus lewat interpolasi gerak."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", f"{tmp}/%04d.png",
                    "-vf", "minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1,scale=trunc(iw/2)*2:trunc(ih/2)*2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", out], check=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "gabung":                       # ekspresi.py gabung <folder_frame> <fps> <keluaran.mp4>
        gabung(a[1], int(a[2]), a[3])
    else:
        main(a[0], a[1], float(a[2]), a[3], int(a[4]) if len(a) > 4 else 12, a[5] if len(a) > 5 else None)
