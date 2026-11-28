"""Mesin video horor/misteri: naskah JSON -> suara -> gambar AI per adegan -> gerak kamera + efek -> MP4 9:16.

Pakai:  python engine/render.py scripts/<nama>.json
Uji lokal tanpa internet:  OFFLINE=1 python engine/render.py scripts/contoh.json
"""
import json, os, re, sys, wave, subprocess, time
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
import images as IMG
import depth as DEP
import elemen as EL
import cv2

W, H, FPS = 1080, 1920, 30
LEAD, TAIL = 0.35, 1.2
CAP_LEAD = 0.05            # detik teks muncul sebelum suara; ubah per naskah lewat "subtitle_geser" (+ lebih awal, - lebih lambat)
F_CAP = "fonts/Anton-Regular.ttf"
F_TITLE = "fonts/Creepster-Regular.ttf"
F_TYPE = "fonts/SpecialElite-Regular.ttf"
F_BOLD = "fonts/Poppins-Bold.ttf"
TTS_MODELS = ["gemini-3.8-flash-lite-tts", "gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-pro-preview-tts"]
CAMS = ["zoom_in", "pan_up", "zoom_out", "pan_left", "push", "pan_right", "drift", "pan_down"]
_FONTS = {}


def font(p, s):
    if (p, s) not in _FONTS: _FONTS[(p, s)] = ImageFont.truetype(p, s)
    return _FONTS[(p, s)]


def sh(*a):
    subprocess.run(list(a), check=True)


def load_wav(p):
    w = wave.open(p); sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    if w.getnchannels() > 1: x = x.reshape(-1, w.getnchannels()).mean(1)
    return x, sr


def save_wav(p, x, sr):
    x = np.clip(x, -1, 1)
    with wave.open(p, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x * 32767).astype(np.int16).tobytes())


# ============================== SUARA ==============================
def full_text(S):
    return " ".join(sc["text"].strip() for sc in S["scenes"])


def edge_tts(S, out):
    voice = S.get("edge_voice", "id-ID-GadisNeural")
    mp3 = out[:-4] + ".mp3"
    print(f"[vo] Edge TTS {voice}", flush=True)
    sh(sys.executable, "-m", "edge_tts", "--voice", voice, "--rate", S.get("edge_rate", "+12%"),
       "--pitch", S.get("edge_pitch", "-8Hz"), "--text", full_text(S), "--write-media", mp3)
    sh("ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ac", "1", out)


def gemini_tts(S, out):
    import gemini as G
    text = "\n\n".join(sc["text"].strip() for sc in S["scenes"])
    last = None
    for m in ([S["tts_model"]] if S.get("tts_model") else TTS_MODELS):
        for attempt in range(3):
            try:
                print(f"[vo] Gemini {m} suara {S.get('voice', 'Kore')} (percobaan {attempt + 1})", flush=True)
                G.tts(text, out, voice=S.get("voice", "Kore"), model=m); return
            except Exception as e:
                last = e; code = getattr(e, "code", None)
                body = e.read().decode()[:300] if hasattr(e, "read") else ""
                print(f"[vo] gagal {code}: {body or e}", flush=True)
                if code == 429 and "PerDay" in body: break
                if code in (400, 404): break
                time.sleep(20)
    raise RuntimeError(f"Gemini TTS gagal: {last}")


def manual_vo(name):
    for ext in ("wav", "mp3", "m4a", "ogg"):
        if os.path.exists(f"suara/{name}.{ext}"): return f"suara/{name}.{ext}"


def make_vo(S, work, name):
    """-> (path wav 24k mono, [[(kata, mulai, selesai), ...] per scene])"""
    os.makedirs(f"{work}/vo", exist_ok=True)
    raw, full = f"{work}/vo/raw.wav", f"{work}/vo/full.wav"
    texts = [sc["text"] for sc in S["scenes"]]
    if os.environ.get("OFFLINE") == "1":            # uji lokal: suara diam, waktu kata perkiraan
        words, t = [], 0.2
        for tx in texts:
            ws = []
            for w in tx.split():
                d = 0.16 + 0.06 * len(re.findall(r"[aiueo]", w.lower())); ws.append((w, t, t + d)); t += d + (0.35 if re.search(r"[.?!,]$", w) else 0.04)
            words.append(ws)
        save_wav(full, np.zeros(int((t + 0.3) * 24000)), 24000)
        return full, words
    man = manual_vo(name)
    if man:
        print(f"[vo] suara manual {man}", flush=True)
        sh("ffmpeg", "-y", "-loglevel", "error", "-i", man, "-ac", "1", raw)
    elif S.get("tts") == "edge" or not os.environ.get("GEMINI_API_KEY"):
        edge_tts(S, raw)
    else:
        try: gemini_tts(S, raw)
        except Exception as e:
            print(f"::warning::Gemini TTS gagal ({e}); pakai Edge TTS", flush=True); edge_tts(S, raw)
    # rapikan: buang hening di awal/akhir
    sh("ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af",
       "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse",
       "-ar", "24000", "-ac", "1", full)
    import wtime as WT
    wa = WT.align(texts, full)
    if not wa:
        raise SystemExit("Sinkron kata gagal: suara tidak cocok dengan naskah. Cek suara manual / ganti voice.")
    x, sr = load_wav(full)
    try:
        if WT.METHOD != "force": wa = rapikan_waktu(wa, x, sr)   # hanya bila forced alignment tidak tersedia
    except Exception as e:
        print(f"::warning::Penyelarasan ulang dilewati: {e}", flush=True)
    json.dump(wa, open(f"{work}/vo/waktu_kata.json", "w"), ensure_ascii=False)
    return seram(S, variasi(S, full, wa)), wa


def _voiced(x, sr, hop=0.01):
    n = int(hop * sr)
    e = np.array([np.sqrt(np.mean(x[i:i + n] ** 2)) for i in range(0, len(x) - n, n)])
    db = 20 * np.log10(e + 1e-9); thr = max(db.max() - 28, np.percentile(db, 5) + 8)
    v = db > thr; iv, st = [], None
    for k, on in enumerate(v):
        if on and st is None: st = k
        if not on and st is not None: iv.append([st, k]); st = None
    if st is not None: iv.append([st, len(v)])
    out = []
    for a, b in iv:                                          # gabung jeda < 120 ms (masih satu kata/frasa)
        if out and (a - out[-1][1]) * hop < 0.12: out[-1][1] = b
        else: out.append([a, b])
    return [(a * hop, b * hop) for a, b in out if (b - a) * hop >= 0.05]


def _syl(w):
    return max(1, len(re.findall(r"[aiueo]+", w.lower()))) + 0.3


def rapikan_waktu(wa, x, sr):
    """Whisper kadang meleset. Awal tiap kalimat dikunci ke awal suara terdekat, lalu kata di dalam kalimat
    dibagi menurut jumlah suku kata di sepanjang bagian yang benar-benar bersuara."""
    ivs = _voiced(x, sr)
    if not ivs: return wa
    flat = [(si, w, a, b) for si, ws in enumerate(wa) for (w, a, b) in ws]
    sents, cur = [], []
    for item in flat:
        cur.append(item)
        if re.search(r"[.?!]$", item[1]): sents.append(cur); cur = []
    if cur: sents.append(cur)
    starts = [a for a, _ in ivs]; ends = [b for _, b in ivs]
    out = []; prev_end = 0.0
    for sent in sents:
        s0, e0 = sent[0][2], sent[-1][3]
        cand = [a for a in starts if abs(a - s0) <= 0.7 and a >= prev_end - 0.02]
        s1 = min(cand, key=lambda a: abs(a - s0)) if cand else max(s0, prev_end)
        cand = [b for b in ends if abs(b - e0) <= 0.7 and b > s1 + 0.15]
        e1 = min(cand, key=lambda b: abs(b - e0)) if cand else max(e0, s1 + 0.3)
        seg = [(max(a, s1), min(b, e1)) for a, b in ivs if b > s1 and a < e1] or [(s1, e1)]
        tot = sum(b - a for a, b in seg)
        wts = np.cumsum([0] + [_syl(w) for _, w, _, _ in sent]); wts = wts / wts[-1] * tot
        def at(v):
            acc = 0.0
            for a, b in seg:
                if v <= acc + (b - a) + 1e-9: return a + (v - acc)
                acc += b - a
            return seg[-1][1]
        for k, (si, w, _, _) in enumerate(sent):
            out.append((si, w, round(float(at(wts[k] + 1e-4)), 3), round(float(at(wts[k + 1])), 3)))
        prev_end = e1
    res = [[] for _ in wa]
    for si, w, a, b in out: res[si].append((w, a, b))
    print("[sinkron] awal kalimat dikunci ke suara", flush=True)
    return res


VARIASI = ("normal", "bisik", "dalam", "gema", "radio")


def _whisper(x, sr):
    """Bisikan: amplop spektrum suara dipakai untuk 'mewarnai' desis (noise vocoder) -> terdengar seperti berbisik."""
    n, hop = 512, 128
    win = np.hanning(n).astype(np.float32)
    pad = np.concatenate([np.zeros(n), x, np.zeros(n)]).astype(np.float32)
    frames = np.lib.stride_tricks.sliding_window_view(pad, n)[::hop] * win
    X = np.fft.rfft(frames, axis=1)
    mag = np.abs(X)
    k = 9; ker = np.ones(k) / k
    mag = np.apply_along_axis(lambda m: np.convolve(m, ker, mode="same"), 1, mag)   # buang harmonik nada -> desis
    rng = np.random.default_rng(3)
    Y = mag * np.exp(1j * rng.uniform(0, 2 * np.pi, mag.shape))
    y = np.fft.irfft(Y, n=n, axis=1) * win
    out = np.zeros(len(pad) + n, np.float32)
    for i, fr in enumerate(y): out[i * hop:i * hop + n] += fr
    out = out[n:n + len(x)] / (np.sum(win ** 2) / hop)
    # sedikit suara asli (frekuensi tinggi) agar kata tetap jelas
    hp = x - np.convolve(x, np.ones(12) / 12, mode="same")
    y = 0.85 * out + 0.35 * hp
    return y / (np.abs(y).max() + 1e-9) * np.abs(x).max() * 0.85


def variasi(S, vo_path, words):
    """Ganti warna suara per scene: "suara": "bisik" | "dalam" | "gema" | "radio" (default normal). Durasi tetap."""
    want = {sc.get("suara", "normal") for sc in S["scenes"]} - {"normal"}
    if not want: return vo_path
    x, sr = load_wav(vo_path)
    ver = {}
    flt = {"dalam": f"asetrate={sr}*0.86,aresample={sr},atempo={1 / 0.86:.5f},lowpass=f=6000,volume=1.2",
           "gema": "aecho=0.8:0.88:420|780:0.35|0.22",
           "radio": "highpass=f=450,lowpass=f=2800,acrusher=bits=10:mix=0.35,volume=1.4"}
    for v in want:
        if v == "bisik":
            ver[v] = _whisper(x, sr)
        elif v in flt:
            tmp = vo_path[:-4] + f"_{v}.wav"
            sh("ffmpeg", "-y", "-loglevel", "error", "-i", vo_path, "-af", flt[v], "-ar", str(sr), "-ac", "1", tmp)
            y, _ = load_wav(tmp); y = np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)]
            ver[v] = y
    rx = np.sqrt(np.mean(x[np.abs(x) > 0.02] ** 2)) + 1e-9
    gain = {"bisik": 0.8, "radio": 0.9, "gema": 0.95, "dalam": 0.95}
    for v in ver:                                             # samakan keras tiap variasi dengan suara asli
        y = ver[v]; ry = np.sqrt(np.mean(y[np.abs(y) > 0.01] ** 2)) + 1e-9
        ver[v] = np.clip(y * rx / ry * gain.get(v, 1), -1, 1)
    out = x.copy(); fade = int(0.04 * sr)
    for sc, ws in zip(S["scenes"], words):
        v = sc.get("suara", "normal")
        if v not in ver or not ws: continue
        a = max(0, int((ws[0][1] - 0.06) * sr)); b = min(len(x), int((ws[-1][2] + 0.25) * sr))
        env = np.ones(b - a, np.float32); f = min(fade, (b - a) // 2)
        env[:f] = np.linspace(0, 1, f); env[-f:] = np.linspace(1, 0, f)
        out[a:b] = out[a:b] * (1 - env) + ver[v][a:b] * env
    p2 = vo_path[:-4] + "_var.wav"; save_wav(p2, out, sr)
    print(f"[vo] variasi suara: {sorted(want)}", flush=True)
    return p2


def seram(S, full):
    """Efek suara seram tanpa mengubah durasi (sinkron teks tetap pas):
    nada diturunkan sedikit, gema ruangan, dan bisikan samar yang mengikuti di belakang."""
    mode = S.get("suara_fx", "seram")
    if mode == "polos": return full
    k = float(S.get("nada", 1.0))                      # 1.0 = nada asli (suara wanita tetap wanita); <1 lebih berat
    out = full[:-4] + "_seram.wav"
    pitch = f"asetrate=24000*{k},aresample=24000,atempo={1 / k:.5f}," if abs(k - 1) > 1e-3 else ""
    flt = (f"[0:a]{pitch}highpass=f=80,"
           f"equalizer=f=250:t=q:w=1:g=3,equalizer=f=3200:t=q:w=1.5:g=-2,asplit=2[d][w];"
           f"[w]highpass=f=1800,adelay=90,volume=0.22,aecho=0.6:0.5:180:0.4[bisik];"
           f"[d]aecho=0.8:0.55:60|130:0.22|0.12[dry];"
           f"[dry][bisik]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[o]")
    sh("ffmpeg", "-y", "-loglevel", "error", "-i", full, "-filter_complex", flt, "-map", "[o]", "-ar", "24000", "-ac", "1", out)
    return out


# ============================== TIMELINE ==============================
def timeline(S, words, vo_dur):
    n = len(S["scenes"])
    st = [LEAD - 0.35] + [max(0.0, LEAD + words[i][0][1] - 0.12) for i in range(1, n)]
    total = LEAD + vo_dur + TAIL
    en = st[1:] + [total]
    return st, en, total


def caption_chunks(words, maxw=3):
    """Kelompok 1-3 kata, putus di tanda baca. -> [(daftar (kata, mulai, selesai))]"""
    out = []
    for si, ws in enumerate(words):
        cur = []
        for w in ws:
            cur.append(w)
            if len(cur) >= maxw or re.search(r"[.?!,;:]$", w[0]):
                out.append((si, cur)); cur = []
        if cur: out.append((si, cur))
    return out


# ============================== EFEK (dibuat sekali per worker) ==============================
def _noise_tex(w, h, scale, seed, blur):
    rng = np.random.default_rng(seed)
    small = Image.fromarray((rng.random((max(2, h // scale), max(2, w // scale))) * 255).astype(np.uint8))
    return np.asarray(small.resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255


def prep_fx(seed):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 1.7)) ** 2)
    vig = np.clip(1.12 - 0.5 * r ** 2.0, 0.22, 1.05)[..., None]
    rng = np.random.default_rng(seed)
    grain = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(4)]
    fog = _noise_tex(W * 2, H, 90, seed + 1, 40)
    fog = (fog - fog.min()) / (fog.max() - fog.min() + 1e-6)
    rain = np.zeros((H, W), np.float32)
    for _ in range(900):
        x, y, L = rng.integers(0, W), rng.integers(0, H), rng.integers(30, 90)
        rain[y:y + L, x] = rng.uniform(0.25, 0.7)
    rain = np.asarray(Image.fromarray((rain * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255
    scan = (1 - 0.12 * (np.arange(H) % 4 < 2)).astype(np.float32)[:, None, None]
    return {"vig": vig, "grain": grain, "fog": fog, "rain": rain, "scan": scan}


def ease(p): return p * p * (3 - 2 * p)


def cam_box(cam, p, iw, ih, shake=(0, 0)):
    """Kotak potong (x0,y0,x1,y1) di gambar sumber untuk progres p 0..1."""
    p = min(1.2, max(0.0, p)); e = ease(min(1, p))
    z, cx, cy = 1.1, 0.5, 0.5
    if cam == "zoom_in": z = 1.0 + 0.34 * e
    elif cam == "zoom_out": z = 1.34 - 0.34 * e
    elif cam == "push": z = 1.0 + 0.55 * (p ** 1.8)
    elif cam == "pan_left": z, cx = 1.32, 0.64 - 0.28 * e
    elif cam == "pan_right": z, cx = 1.32, 0.36 + 0.28 * e
    elif cam == "pan_up": z, cy = 1.3, 0.64 - 0.28 * e
    elif cam == "pan_down": z, cy = 1.3, 0.36 + 0.28 * e
    elif cam == "drift": z, cx, cy = 1.2 + 0.06 * np.sin(p * 3), 0.5 + 0.06 * np.sin(p * 4.1), 0.5 + 0.06 * np.cos(p * 3.3)
    elif cam == "closeup":                                   # potongan close-up ke area paling dekat (di-set lewat CLOSE)
        z = 1.6 + 0.2 * e; cx, cy = CLOSE.get("c", (0.5, 0.55))
    z = z * 1.07                                             # sisakan tepi untuk kemiringan & parallax
    bw, bh = iw / z, ih / z
    x0 = np.clip(cx * iw - bw / 2 + shake[0], 0, iw - bw); y0 = np.clip(cy * ih - bh / 2 + shake[1], 0, ih - bh)
    return (x0, y0, x0 + bw, y0 + bh), cx, cy, z


CLOSE = {}


def cam_mid(cam):
    _, cx, cy, z = cam_box(cam, 0.5, 1000, 1000)
    return cx, cy, z


# ============================== FRAME ==============================
G = {}


def init_worker(job):
    cv2.setNumThreads(1)
    G.update(job)
    G["src"] = []
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    G["uu"], G["vv"] = xx, yy
    for p, dp in zip(job["img_paths"], job["depth_paths"]):
        if os.path.isdir(p):                                  # klip video (sudah dipecah jadi frame)
            G["src"].append({"clip": sorted(os.listdir(p)), "dir": p}); continue
        im = Image.open(p).convert("RGB")
        s = max(W * 1.18 / im.width, H * 1.18 / im.height)   # sedikit lebih besar dari layar agar bisa digeser
        size = (int(im.width * s), int(im.height * s))
        img = np.asarray(im.resize(size, Image.LANCZOS))
        dep = np.asarray(Image.open(dp).convert("L").resize(size, Image.BICUBIC), np.float32) / 255
        wgt = dep ** 4; yy_, xx_ = np.mgrid[0:dep.shape[0], 0:dep.shape[1]]
        c = (float((wgt * xx_).sum() / wgt.sum() / dep.shape[1]), float((wgt * yy_).sum() / wgt.sum() / dep.shape[0]))
        G["src"].append({"img": img, "dep": dep, "near": (min(max(c[0], 0.32), 0.68), min(max(c[1], 0.32), 0.68))})
    G["fx"] = prep_fx(job["seed"])
    fx = G["fx"]; gs = {"foto": 14, "vhs": 12, "sketsa": 9}.get(job["gaya"], 6)
    fx["vig3"] = np.repeat(fx["vig"], 3, 2).astype(np.float32)
    fx["fogh"] = np.ascontiguousarray(np.clip(fx["fog"][::2, ::2] - 0.35, 0, 1))      # setengah resolusi
    tints = {"sketsa": (1.08, 0.98, 0.82)}
    base = tints.get(job["gaya"], (0.95, 1.0, 1.07))
    fx["vt"] = {False: fx["vig3"] * np.array(base, np.float32),
                True: fx["vig3"] * np.array((base[0] * 1.25, base[1] * 0.72, base[2] * 0.72), np.float32)}
    fx["grain3"] = [cv2.merge([cv2.resize(g, (W, H), interpolation=cv2.INTER_NEAREST) * gs] * 3) for g in fx["grain"]]
    hh, ww = H // 2, W // 2
    yy2, xx2 = np.mgrid[0:hh, 0:ww].astype(np.float32)
    G["uu2"], G["vv2"] = xx2 * 2 + 0.5, yy2 * 2 + 0.5
    # medan angin halus (dua oktaf), dipakai untuk menggoyang bagian atas/tengah gambar
    rng2 = np.random.default_rng(job["seed"] + 9)
    def nz(sz, blur):
        a = Image.fromarray((rng2.random(sz) * 255).astype(np.uint8)).resize((W // 2, H), Image.BICUBIC)
        return (np.asarray(a.filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255 - 0.5) * 2
    G["wind"] = (nz((24, 14), 18), nz((48, 28), 9))
    rng = np.random.default_rng(job["seed"] + 5)
    G["parts"] = rng.random((140, 4)).astype(np.float32)      # x, y, kedalaman, fase


def scene_at(t):
    st = G["st"]
    i = max(k for k in range(len(st)) if st[k] <= t + 1e-6)
    return i


def render_scene_img(i, t, k):
    sc = G["scenes"][i]; fxs = set(sc.get("fx", [])) | set(G.get("fx_all", []))
    a, b = G["st"][i], G["en"][i]
    p = (t - a) / max(0.1, b - a)
    shake = (0, 0)
    rng = np.random.default_rng(k * 7 + 1)
    if "shake" in fxs or (sc.get("hit") and t - a < 0.6):
        amp = 26 * (np.exp(-(t - a) * 4) if sc.get("hit") and "shake" not in fxs else 0.5)
        shake = (rng.normal(0, amp), rng.normal(0, amp))
    elif "handheld" in fxs or G["gaya"] in ("foto", "vhs"):
        shake = (6 * np.sin(t * 1.7) + 3 * np.sin(t * 4.3), 5 * np.cos(t * 1.3) + 2 * np.sin(t * 3.7))
    src = G["src"][i]; cam = sc.get("cam") or CAMS[i % len(CAMS)]
    if "clip" in src:                                         # klip video: ambil frame sesuai waktu (bolak-balik bila kurang)
        n = len(src["clip"]); j = int((t - a) * FPS)
        j = j % (2 * n - 2) if n > 1 else 0; j = j if j < n else 2 * n - 2 - j
        fr = cv2.cvtColor(cv2.imread(os.path.join(src["dir"], src["clip"][j])), cv2.COLOR_BGR2RGB)
        ih, iw = fr.shape[:2]
        (x0, y0, x1, y1), _, _, _ = cam_box("zoom_in" if cam != "zoom_out" else cam, p * 0.5, iw, ih, shake)
        out = cv2.resize(fr[int(y0):int(y1), int(x0):int(x1)], (W, H), interpolation=cv2.INTER_LINEAR)
        G["dep_now"] = None
        return out.astype(np.float32), fxs, t - a
    img, dep = src["img"], src["dep"]; ih, iw = dep.shape
    dur = b - a
    if dur > 4.2 and p > 0.55 and sc.get("potong", True):       # potongan close-up di paruh kedua scene panjang
        CLOSE["c"] = src["near"]; cam = "closeup"; p = (p - 0.55) / 0.45
    (x0, y0, x1, y1), cx, cy, z = cam_box(cam, p, iw, ih, shake)
    sc_ = (x1 - x0) / W
    sx = (x0 + G["uu2"] * sc_).astype(np.float32); sy = (y0 + G["vv2"] * sc_).astype(np.float32)   # setengah resolusi
    d = cv2.remap(dep, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    d = d - 0.35                                               # bidang fokus: yang lebih jauh bergeser berlawanan
    mx, my, mz = cam_mid(cam)
    g = float(sc.get("3d", G.get("depth3d", 1.0)))
    # gerak kamera menghasilkan geseran berbeda untuk dekat vs jauh (parallax) + ayunan halus agar selalu terasa 3D
    ox = (cx - mx) * iw * 0.9 * g + 32 * g * np.sin(t * 0.9 + i)
    oy = (cy - my) * ih * 0.9 * g + 20 * g * np.cos(t * 0.7 + i)
    sx = sx + d * ox; sy = sy + d * oy
    # kemiringan pelan + "napas" zoom agar gambar tidak pernah diam
    ang = np.deg2rad(1.3 * np.sin(t * 0.45 + i * 1.7)); br = 1 + 0.018 * np.sin(t * 1.6 + i)
    ccx, ccy = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = (sx - ccx) / br, (sy - ccy) / br
    sx = ccx + dx * np.cos(ang) - dy * np.sin(ang); sy = ccy + dx * np.sin(ang) + dy * np.cos(ang)
    if abs(z - mz) > 1e-3:                                    # zoom: yang dekat membesar lebih cepat (dolly)
        ccx, ccy = (x0 + x1) / 2, (y0 + y1) / 2
        f = 1 + 1.6 * g * d * (z - mz)
        sx = ccx + (sx - ccx) / f; sy = ccy + (sy - ccy) / f
    # angin: goyangan lembut yang mengalir (lebih kuat di atas & di benda tengah), seperti cinemagraph
    hh = sx.shape[0]; w1, w2 = G["wind"]
    o1 = int(t * 40) % (H - hh) if H > hh else 0; o2 = int(t * 85) % (H - hh) if H > hh else 0
    wy = np.linspace(1.0, 0.35, hh, dtype=np.float32)[:, None]
    amp = float(sc.get("angin", 1.0)) * 7.0 * sc_
    wobble = (w1[o1:o1 + hh] * 0.7 + w2[o2:o2 + hh] * 0.3) * wy * (0.5 + 0.5 * np.clip(d + 0.35, 0, 1))
    sx = sx + wobble * float(amp * np.sin(t * 1.3 + i)); sy = sy + wobble * float(amp * 0.35)
    G["dep_now"] = cv2.resize(np.clip(d + 0.35, 0, 1).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    sx = cv2.resize(sx.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    sy = cv2.resize(sy.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    out = cv2.remap(img, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if sc.get("elemen"):                                      # elemen bergerak, ikut posisi kamera
        bw, bh = x1 - x0, y1 - y0; lst = []
        for e in map(EL.norm, sc["elemen"]):
            e = dict(e)
            if "x" in e: e["x"] = (e["x"] * iw - x0) / bw
            if "y" in e: e["y"] = (e["y"] * ih - y0) / bh
            if e["tipe"] in ("sosok", "lentera"): e["besar"] = e["besar"] * ih / bh
            elif e["tipe"] in ("mata", "lilin", "gagak"): e["besar"] = e["besar"] * iw / bw
            lst.append({k: (float(v) if isinstance(v, (int, float, np.floating)) and not isinstance(v, bool) else v) for k, v in e.items()})
        pim = Image.fromarray(out); EL.draw(pim, lst, t, t - a, b - a); out = np.asarray(pim)
    return out.astype(np.float32), fxs, t - a


def particles(img, t, kind):
    d = ImageDraw.Draw(img, "RGBA")
    for x0, y0, z, ph in G["parts"]:
        if kind == "snow":
            y = (y0 * H + t * (60 + 180 * z)) % H; x = (x0 * W + 25 * z * np.sin(t * 0.9 + ph * 6)) % W
            r, col = 1.5 + 5 * z ** 2, (235, 240, 250)
        elif kind == "ash":
            y = (y0 * H - t * (30 + 90 * z)) % H; x = (x0 * W + 30 * np.sin(t * 0.7 + ph * 6)) % W
            r, col = 1.2 + 3 * z ** 2, (255, 150, 70)
        else:   # dust
            y = (y0 * H + 15 * np.sin(t * 0.4 + ph * 6)) % H; x = (x0 * W + t * (8 + 20 * z)) % W
            r, col = 1 + 2.5 * z ** 2, (230, 220, 200)
        al = int(60 + 150 * z)
        if r > 3: d.ellipse([x - r * 1.8, y - r * 1.8, x + r * 1.8, y + r * 1.8], fill=col + (al // 4,))
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (al,))


def sc_glow(fxs):
    return "nolampu" not in fxs


def grade(f, fxs, local_t, t, k):
    fx = G["fx"]; gaya = G["gaya"]
    f = f.astype(np.float32, copy=False)
    sat = {"noir": 0.0, "sketsa": 0.25, "foto": 0.75, "vhs": 0.85}.get(gaya, 0.82)
    lum = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)
    f = cv2.addWeighted(f, sat, cv2.merge([lum, lum, lum]), 1 - sat, 0)
    if gaya == "noir": f = cv2.convertScaleAbs(f, alpha=1.35, beta=118 - 128 * 1.35).astype(np.float32)
    if "fog" in fxs or gaya in ("lukisan", "manhwa"):
        off = int(t * 11) % (W // 2)
        fog = fx["fogh"][:, off:off + W // 2] * (0.32 if "fog" in fxs else 0.12)
        fog = cv2.resize(fog, (W, H), interpolation=cv2.INTER_LINEAR)
        dn = G.get("dep_now")
        if dn is not None: fog = fog * (1.25 - dn)                 # kabut lebih tebal di belakang, tipis di depan
        fog3 = cv2.merge([fog, fog, fog])
        f = f + cv2.multiply(200 - f, fog3)
    # cahaya hidup: bagian paling terang (lampu, api, bulan) berdenyut pelan
    if sc_glow(fxs):
        lum = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)
        m = cv2.GaussianBlur(np.clip((lum - 170) / 85, 0, 1), (0, 0), 9)
        fl = 0.1 * np.sin(t * 7.3) + 0.06 * np.sin(t * 13.1 + 1) + 0.04 * np.sin(t * 2.1)
        f = (f * (1 + cv2.merge([m, m, m]) * float(fl))).astype(np.float32)
    if "rain" in fxs:
        r = np.roll(np.roll(fx["rain"], int(t * 1400) % H, axis=0), int(t * 200) % W, axis=1) * 0.55
        f = f + cv2.multiply(220 - f, cv2.merge([r, r, r]))
    if "flicker" in fxs:
        rng = np.random.default_rng(k // 2)
        f = f * (0.35 if rng.random() < 0.18 else 1.0 - 0.08 * rng.random())
    f = cv2.multiply(f, fx["vt"]["red" in fxs])          # vinyet + rona warna sekaligus
    f = cv2.add(f, fx["grain3"][k % 4])
    if gaya == "vhs": f = f * fx["scan"]
    gl = "glitch" in fxs and (local_t < 0.22 or 1.4 < local_t < 1.55)
    if gl or (gaya == "vhs" and (k % 97) < 3):
        rng = np.random.default_rng(k)
        sft = int(rng.integers(12, 34))
        f[..., 0] = np.roll(f[..., 0], sft, 1); f[..., 2] = np.roll(f[..., 2], -sft, 1)
        for _ in range(6):
            y = int(rng.integers(0, H - 80)); hgt = int(rng.integers(10, 80))
            f[y:y + hgt] = np.roll(f[y:y + hgt], int(rng.integers(-90, 90)), 1)
    return f


def draw_text_center(d, txt, fnt, y, fill, stroke=8, sfill=(0, 0, 0)):
    w = d.textlength(txt, font=fnt)
    d.text(((W - w) / 2, y), txt, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=sfill)


def overlay(img, t, k):
    d = ImageDraw.Draw(img, "RGBA")
    S = G["S"]; total = G["total"]
    acc = tuple(G["accent"])
    # label berkas di atas + garis progres
    lab = f"{S.get('series', '').upper()}  ·  PART {S.get('part', 1)}"
    d.text((70, 150), lab, font=font(F_TYPE, 36), fill=(225, 220, 210, 200))
    d.rectangle([70, 205, 70 + (W - 140) * min(1, t / total), 211], fill=acc + (230,))
    if G["gaya"] == "vhs":
        if (k // 15) % 2 == 0: d.ellipse([W - 230, 158, W - 206, 182], fill=(230, 30, 30, 255))
        d.text((W - 196, 150), "REC", font=font(F_TYPE, 36), fill=(240, 240, 240, 230))
    # judul di 2,2 detik pertama
    c0 = G.get("cover_dur", 0); tt = t - c0
    if 0 <= tt < 2.4:
        a = int(255 * min(1, tt / 0.25, (2.4 - tt) / 0.3))
        lines = S["title"].upper().split("|")
        fnt = font(F_TITLE, 150); y = 520
        for ln in lines:
            draw_text_center(d, ln, fnt, y, acc + (a,), 10, (0, 0, 0, a)); y += 160
    # kata kunci besar
    i = scene_at(t); sc = G["scenes"][i]; lt = t - G["st"][i]
    if sc.get("kw") and 0.35 < lt < 1.9 and t > c0 + 2.4:
        a = int(255 * min(1, (lt - 0.35) / 0.12, (1.9 - lt) / 0.25))
        sz = int(130 * (1.15 - 0.15 * min(1, (lt - 0.35) / 0.2)))
        fnt = font(F_CAP, sz)
        while d.textlength(sc["kw"], font=fnt) > W - 120: sz -= 6; fnt = font(F_CAP, sz)
        draw_text_center(d, sc["kw"], fnt, 640, acc + (a,), 10, (0, 0, 0, a))
    # takarir per kata
    tv = t - LEAD + float(S.get("subtitle_geser", CAP_LEAD))   # teks muncul sedikit lebih awal dari suara
    for ch in G["chunks"]:
        if ch["a"] <= tv < ch["b"]:
            sz = 96; fnt = font(F_CAP, sz)
            words = [w.upper() for w, _, _ in ch["w"]]
            while d.textlength(" ".join(words), font=fnt) > W - 140 and sz > 60: sz -= 4; fnt = font(F_CAP, sz)
            x = (W - d.textlength(" ".join(words), font=fnt)) / 2; y = 1290
            for (w, ws, we), wu in zip(ch["w"], words):
                on = ws <= tv
                col = (255, 236, 150, 255) if on and tv < we + 0.15 else ((255, 255, 255, 255) if on else (255, 255, 255, 140))
                if on and w.strip(".,?!").lower() in ch["hl"]: col = acc + (255,)
                d.text((x, y), wu, font=fnt, fill=col, stroke_width=9, stroke_fill=(0, 0, 0, 255))
                x += d.textlength(wu + " ", font=fnt)
            break
    return img


def make_frame(k):
    t = k / FPS
    if t < G.get("cover_dur", 0):
        if "cover_bytes" not in G:
            G["cover_bytes"] = np.asarray(Image.open(G["cover_path"]).convert("RGB")).tobytes()
        return G["cover_bytes"]
    i = scene_at(t)
    f, fxs, lt = render_scene_img(i, t, k)
    # transisi masuk adegan
    if i > 0 and lt < 0.3 and not G["scenes"][i].get("hit"):
        g, _, _ = render_scene_img(i - 1, t, k)
        a = ease(lt / 0.3); f = f * a + g * (1 - a)
    if G["scenes"][i].get("hit") and lt < 0.3:                                   # blur zoom saat kaget
        acc = f.copy()
        for zf in (1.03, 1.07):
            big = cv2.resize(f, None, fx=zf, fy=zf, interpolation=cv2.INTER_LINEAR)
            yy0, xx0 = (big.shape[0] - H) // 2, (big.shape[1] - W) // 2
            acc += big[yy0:yy0 + H, xx0:xx0 + W]
        a = 1 - lt / 0.3; f = f * (1 - a) + acc / 3 * a
    f = grade(f, fxs, lt, t, k)
    if G["scenes"][i].get("hit") and lt < 0.12: f = f * 0.3 + 255 * 0.7          # kilat putih
    if G["scenes"][i].get("hit") and lt < 1.2:                                    # denyut merah di tepi
        pul = (1 - lt / 1.2) * (0.5 + 0.5 * np.sin(lt * 14))
        f = f + (1 - G["fx"]["vig3"]) * (np.array([170, 0, 10], np.float32) * pul * 0.8)
    if t > G["total"] - 0.6: f = f * max(0, (G["total"] - t) / 0.6)
    img = Image.fromarray(cv2.convertScaleAbs(f))
    sc = G["scenes"][i]; kinds = [x for x in ("snow", "ash", "dust") if x in set(sc.get("fx", [])) | set(G.get("fx_all", []))]
    for kd in kinds: particles(img, t, kd)
    return np.asarray(overlay(img, t, k).convert("RGB")).tobytes()


# ============================== AUDIO ==============================
def lp(x, n):
    return np.convolve(x, np.ones(n) / n, mode="same")


def musik(S, n, SR, V, t):
    """Backsound: "musik": path (default musik/default.mp3) atau "tanpa". Mulai "musik_mulai" detik (default 5),
    dari detik "musik_dari" lagu (default 0), volume "musik_volume" (default 1). Selalu di bawah suara narasi."""
    path = S.get("musik", "musik/default.mp3")
    if not path or path == "tanpa" or not os.path.exists(path):
        if path not in ("tanpa", None, ""): print(f"::warning::File musik {path} tidak ada, video tanpa backsound", flush=True)
        return None
    tmp = f"/tmp/musik_{os.getpid()}.wav"
    sh("ffmpeg", "-y", "-loglevel", "error", "-ss", str(S.get("musik_dari", 0)), "-i", path, "-ac", "1", "-ar", str(SR), tmp)
    m, _ = load_wav(tmp)
    start = int(float(S.get("musik_mulai", 5.0)) * SR)
    if start >= n or len(m) < SR: return None
    need = n - start
    m = np.tile(m, need // len(m) + 1)[:need]
    # keras musik diukur dari keras narasi: rata-rata 15 dB di bawah VO, turun lagi saat VO bicara
    act = np.abs(V) > 0.02
    vo_rms = np.sqrt(np.mean(V[act] ** 2)) if act.any() else 0.1
    m_rms = np.sqrt(np.mean(m ** 2)) + 1e-9
    m = m / m_rms * vo_rms * 10 ** (-15 / 20) * float(S.get("musik_volume", 1.0))
    talk = np.clip(lp(np.abs(V), 6000) * 8, 0, 1)[start:]
    m = m * (1 - 0.5 * talk)                                  # ducking ±6 dB saat narasi
    m = np.clip(m, -0.5 * np.abs(V).max(), 0.5 * np.abs(V).max())
    tt = np.arange(need) / SR
    m = m * np.clip(tt / 2.0, 0, 1) * np.clip((need / SR - tt) / 1.5, 0, 1)
    M = np.zeros(n); M[start:] = m
    return M


def mix_audio(S, vo_path, st, total, out):
    SR = 44100
    vo, sr = load_wav(vo_path)
    vo = np.interp(np.arange(int(len(vo) * SR / sr)) * sr / SR, np.arange(len(vo)), vo)
    n = int(total * SR); t = np.arange(n) / SR
    rng = np.random.default_rng(int(S.get("no", 1)))
    V = np.zeros(n); s0 = int(LEAD * SR); V[s0:s0 + len(vo)] = vo[:n - s0]
    V = V / (np.abs(V).max() + 1e-9) * 0.9
    # dengung gelap
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * t / 9.0)
    base = rng.choice([36.7, 41.2, 43.65, 46.25])
    drone = (np.sin(2 * np.pi * base * t) + 0.7 * np.sin(2 * np.pi * base * 1.5 * t + 1) +
             0.5 * np.sin(2 * np.pi * base * 1.06 * t + 2)) * lfo
    drone += lp(rng.standard_normal(n), 300) * 6 * lfo
    eerie = np.sin(2 * np.pi * (base * 16 + 6 * np.sin(2 * np.pi * 0.3 * t)) * t) * (0.5 + 0.5 * np.sin(2 * np.pi * t / 13)) ** 4
    bed = drone / (np.abs(drone).max() + 1e-9) * 0.22 + eerie * 0.035
    fx = np.zeros(n)
    def add(sig, at):
        a = int(at * SR); e = min(n, a + len(sig))
        if 0 <= a < n: fx[a:e] += sig[:e - a]
    for i, sc in enumerate(S["scenes"]):
        if i == 0: continue
        L = int(0.45 * SR); tt = np.arange(L) / SR
        add(lp(rng.standard_normal(L), 40) * np.sin(np.pi * tt / 0.45) ** 2 * 0.5, st[i] - 0.25)   # whoosh
        if sc.get("hit"):
            R = int(0.9 * SR); tr = np.arange(R) / SR
            add(lp(rng.standard_normal(R), 12) * (tr / 0.9) ** 3 * 0.6, st[i] - 0.9)              # riser
            L = int(1.8 * SR); tt = np.arange(L) / SR
            boom = np.sin(2 * np.pi * (34 + 70 * np.exp(-tt * 9)) * tt) * np.exp(-tt * 2.2)
            boom += lp(rng.standard_normal(L), 25) * np.exp(-tt * 7) * 1.5
            add(boom * 1.1, st[i])
        if "glitch" in sc.get("fx", []):
            for at in (st[i], st[i] + 1.4):
                L = int(0.18 * SR)
                add(np.sign(rng.standard_normal(L // 40 + 1)).repeat(40)[:L] * 0.18 * np.exp(-np.arange(L) / SR * 8), at)
    if S["scenes"][0].get("hit"): add(np.sin(2 * np.pi * (34 + 70 * np.exp(-np.arange(int(1.5 * SR)) / SR * 9)) * np.arange(int(1.5 * SR)) / SR) * np.exp(-np.arange(int(1.5 * SR)) / SR * 2.2), st[0])
    duck = 1 - 0.45 * np.clip(lp(np.abs(V), 4000) * 6, 0, 1)
    M = musik(S, n, SR, V, t)
    if M is not None: bed = bed * 0.45                       # ada musik: dengung dikecilkan agar tidak bertumpuk
    mix = V + bed * duck + fx * 0.5 + (M if M is not None else 0)
    mix *= np.minimum(1, np.minimum(t / 0.3, (total - t) / 0.8))
    mix = mix / (np.abs(mix).max() + 1e-9) * 0.95
    save_wav(out, mix, SR)


# ============================== COVER + CAPTION ==============================
def _cover_lines(txt):
    """'Kenapa mereka kabur|dari tenda [tanpa sepatu]?' -> [[(kata, sorot?), ...], ...]"""
    out = []
    for ln in txt.split("|"):
        words, hot = [], False
        for w in ln.split():
            if w.startswith("["): hot = True; w = w[1:]
            end = w.endswith("]") or w.endswith("]?") or w.endswith("]!") or w.endswith("],")
            w = w.replace("]", "")
            if hot and words and words[-1][1] and not words[-1][0].endswith("\x00"):
                words[-1] = (words[-1][0] + " " + w, True)          # kata sorot berurutan = satu blok
            else:
                words.append((w, hot))
            if end:
                hot = False
                if words[-1][1]: words[-1] = (words[-1][0] + "\x00", True)
        out.append([(w.replace("\x00", ""), h) for w, h in words])
    return out


def make_cover(S, img_path, accent, out):
    """Cover gaya thumbnail: gambar adegan penuh, hook gaya ngobrol besar di tengah atas, kata kunci diblok kuning."""
    im = Image.open(img_path).convert("RGB")
    s = max(W / im.width, H / im.height); im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    im = im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H))
    f = np.asarray(im, np.float32); lum = f.mean(2, keepdims=True); f = lum + (f - lum) * 0.85
    f = f * np.clip(1.25 - 0.5 * ((np.mgrid[0:H, 0:W][0] / H - 0.62) ** 2 * 4 + (np.mgrid[0:H, 0:W][1] / W - 0.5) ** 2 * 2), 0.35, 1.1)[..., None]
    shade = np.clip(1 - np.abs(np.linspace(-1, 1, H) + 0.25) * 0.0, 0, 1)
    top = np.clip((np.arange(H) - 200) / 900.0, 0, 1)[:, None, None]            # gelap di area teks agar terbaca
    f = f * (0.45 + 0.55 * top)
    img = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img, "RGBA")
    acc = tuple(accent); yellow = (255, 214, 0)
    # label kecil
    tag = S.get("cover_tag", "KISAH NYATA")
    ft = font(F_CAP, 46); tw = d.textlength(tag, font=ft)
    d.rounded_rectangle([70, 250, 70 + tw + 44, 320], 12, fill=acc + (255,))
    d.text((92, 254), tag, font=ft, fill=(255, 255, 255))
    pt = f"PART {S.get('part', 1)}"; fp = font(F_CAP, 46); pw = d.textlength(pt, font=fp)
    d.rounded_rectangle([W - 70 - pw - 44, 250, W - 70, 320], 12, fill=(0, 0, 0, 200), outline=(255, 255, 255, 230), width=3)
    d.text((W - 70 - pw - 22, 254), pt, font=fp, fill=(255, 255, 255))
    # hook besar
    lines = [[(w.upper(), h) for w, h in ln] for ln in _cover_lines(S.get("cover_text") or S["title"])]
    size = 150
    PAD = 22
    def width(ln, fn): return sum(d.textlength(w + " ", font=fn) + (2 * PAD if h else 0) for w, h in ln) - d.textlength(" ", font=fn)
    while size > 70 and max(width(ln, font(F_CAP, size)) for ln in lines) > W - 150: size -= 4
    fn = font(F_CAP, size); y = 400
    for ln in lines:
        x = (W - width(ln, fn)) / 2
        for w, hot in ln:
            wd = d.textlength(w, font=fn)
            if hot:
                x += PAD
                d.rounded_rectangle([x - PAD + 6, y + size * 0.04, x + wd + PAD - 6, y + size * 1.16], 12, fill=yellow)
                d.text((x, y), w, font=fn, fill=(15, 10, 10))
                x += PAD
            else:
                d.text((x, y), w, font=fn, fill=(255, 255, 255), stroke_width=10, stroke_fill=(0, 0, 0))
            x += wd + d.textlength(" ", font=fn)
        y += int(size * 1.28)
    # judul seri kecil di bawah hook
    d.text(((W - d.textlength(S.get("series", ""), font=font(F_TYPE, 40))) / 2, y + 20), S.get("series", ""),
           font=font(F_TYPE, 40), fill=(235, 230, 220), stroke_width=3, stroke_fill=(0, 0, 0))
    img.save(out, quality=93)


def write_caption(S, out):
    txt = S.get("caption", "").strip()
    if S.get("cta"): txt += "\n\n" + S["cta"].strip()
    if S.get("sumber"): txt += "\n\nSumber: " + "; ".join(S["sumber"])
    txt += "\n\n" + " ".join(S.get("hashtags", []))
    open(out, "w").write(txt.strip() + "\n")


# ============================== MAIN ==============================
ACCENTS = [(214, 40, 40), (230, 200, 90), (120, 200, 190), (190, 60, 120), (235, 120, 40)]


def main(path):
    S = json.load(open(path)); name = os.path.splitext(os.path.basename(path))[0]
    work, out = f"work/{name}", f"out/{name}"
    os.makedirs(work, exist_ok=True); os.makedirs(out, exist_ok=True)
    t0 = time.time()
    global LEAD
    cdur = float(S.get("cover_detik", 0.7))                 # cover tampil di awal video (jadi thumbnail otomatis)
    LEAD = 0.35 + cdur
    vo, words = make_vo(S, work, name)
    x, sr = load_wav(vo); vo_dur = len(x) / sr
    st, en, total = timeline(S, words, vo_dur)
    st = [float(v) for v in st]; en = [float(v) for v in en]; total = float(total)
    print(f"[vo] {vo_dur:.1f} dtk, video {total:.1f} dtk", flush=True)
    paths = IMG.get_images(S, name, work)
    dpaths, srcs = [], []
    for j, pth in enumerate(paths):
        if pth.endswith((".mp4", ".mov", ".webm")):
            cd = f"{work}/clip{j + 1:02d}"; os.makedirs(cd, exist_ok=True)
            if not os.listdir(cd):
                sh("ffmpeg", "-y", "-loglevel", "error", "-i", pth, "-an", "-vf",
                   f"fps={FPS},scale={int(W * 1.12)}:{int(H * 1.12)}:force_original_aspect_ratio=increase,crop={int(W * 1.12)}:{int(H * 1.12)}",
                   "-q:v", "3", f"{cd}/%05d.jpg")
            srcs.append(cd); dpaths.append(None)
        else:
            srcs.append(pth); dpaths.append(DEP.make(pth, f"{work}/img/{j + 1:02d}_depth.png"))
    paths = srcs
    print("[3d] peta kedalaman siap", flush=True)
    chunks = [{"w": c, "a": c[0][1] - 0.05, "b": 0, "hl": [x.lower() for x in S["scenes"][si].get("hl", [])]}
              for si, c in caption_chunks(words)]
    for j, c in enumerate(chunks):
        c["b"] = chunks[j + 1]["a"] if j + 1 < len(chunks) else c["w"][-1][2] + 0.6
        c["b"] = min(c["b"], c["w"][-1][2] + 0.9)
    hl = {w.lower() for sc in S["scenes"] for w in sc.get("hl", [])}
    accent = S.get("warna") or ACCENTS[(int(S.get("no", 1)) - 1) % len(ACCENTS)]
    job = {"S": S, "scenes": S["scenes"], "st": st, "en": en, "total": total, "img_paths": paths, "depth_paths": dpaths, "depth3d": S.get("3d", 1.0),
           "seed": int(S.get("no", 1)), "gaya": S.get("gaya", "lukisan"), "chunks": chunks, "hl": hl,
           "accent": list(accent), "fx_all": S.get("fx_semua", [])}
    cov = paths[S.get("cover_scene", 0)]
    if os.path.isdir(cov): cov = os.path.join(cov, sorted(os.listdir(cov))[len(os.listdir(cov)) // 2])
    make_cover(S, cov, accent, f"{out}/cover.jpg")
    job["cover_dur"] = cdur; job["cover_path"] = f"{out}/cover.jpg"
    mix = f"{work}/mix.wav"; mix_audio(S, vo, st, total, mix)
    nfr = int(total * FPS)
    mp4 = f"{out}/{name}.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", mix, "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-maxrate", "7M", "-bufsize", "14M",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4],
                          stdin=subprocess.PIPE)
    with Pool(os.cpu_count(), initializer=init_worker, initargs=(job,)) as pool:
        for k, fr in enumerate(pool.imap(make_frame, range(nfr), chunksize=8)):
            ff.stdin.write(fr)
            if k % (FPS * 10) == 0: print(f"[render] {k / FPS:.0f}/{total:.0f} dtk", flush=True)
    ff.stdin.close(); ff.wait()
    if ff.returncode: raise SystemExit("ffmpeg gagal")
    write_caption(S, f"{out}/caption.txt")
    IMG.flow_prompts(S, name, f"{out}/prompt-flow.txt")
    import zipfile
    with zipfile.ZipFile(f"{out}/gambar.zip", "w") as z:
        for j, pth in enumerate(job["img_paths"], 1):
            if not os.path.isdir(pth): z.write(pth, f"scene-{j:02d}.jpg")
    print(f"[selesai] {mp4} ({time.time() - t0:.0f} dtk)", flush=True)


if __name__ == "__main__":
    for p in sys.argv[1:]: main(p)
