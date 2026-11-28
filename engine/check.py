"""Cek naskah sebelum render. Pesan error ditulis supaya bisa ditempel ke AI untuk diperbaiki."""
import json, re, sys

GAYA = {"lukisan", "manhwa", "foto", "vhs", "sketsa", "noir", "kartun3d"}
EKSPRESI = {"diam", "takut", "seringai", "menoleh", "teriak"}
CAM = {"zoom_in", "zoom_out", "push", "pan_left", "pan_right", "pan_up", "pan_down", "drift"}
FX = {"fog", "rain", "flicker", "glitch", "shake", "handheld", "red", "snow", "ash", "dust"}

def check(p):
    err = []
    try:
        S = json.load(open(p))
    except Exception as e:
        return [f"JSON rusak: {e}"]
    for k in ("no", "series", "part", "title", "scenes", "caption", "hashtags"):
        if k not in S: err.append(f"kolom '{k}' tidak ada")
    if S.get("gaya", "lukisan") not in GAYA: err.append(f"gaya '{S.get('gaya')}' tidak dikenal; pilih {sorted(GAYA)}")
    for ln in str(S.get("title", "")).split("|"):
        if len(ln) > 16: err.append(f"baris judul '{ln}' > 16 huruf, pecah dengan |")
    import os
    m = S.get("musik", "musik/default.mp3")
    if m not in ("tanpa", None, "") and not os.path.exists(m): err.append(f"file musik '{m}' tidak ada di repo (upload ke folder musik/)")
    ct = S.get("cover_text", "")
    if not ct: err.append("cover_text kosong (hook cover gaya ngobrol, baris dipisah |, kata sorot pakai [ ])")
    elif not 2 <= len(ct.split("|")) <= 4: err.append("cover_text harus 2-4 baris (pisahkan dengan |)")
    elif len(ct.replace("[", "").replace("]", "").split()) > 12: err.append("cover_text maks 12 kata")
    sc = S.get("scenes", [])
    if not 8 <= len(sc) <= 24: err.append(f"jumlah scene {len(sc)} (harus 8-24)")
    words = 0
    for i, s in enumerate(sc, 1):
        t = s.get("text", "").strip(); words += len(t.split())
        if not t: err.append(f"scene {i}: text kosong")
        elif t[-1] not in ".?!": err.append(f"scene {i}: text harus diakhiri . ? atau !")
        if re.search(r"\d", t): err.append(f"scene {i}: angka di text harus ditulis dengan huruf")
        if not s.get("img") and not s.get("gambar_sendiri"): err.append(f"scene {i}: 'img' (prompt gambar, bahasa Inggris) kosong")
        for w in s.get("hl", []):
            if w.lower() not in t.lower(): err.append(f"scene {i}: hl '{w}' tidak ada di text")
        if s.get("kw") and len(s["kw"]) > 18: err.append(f"scene {i}: kw > 18 huruf")
        if s.get("suara", "normal") not in ("normal", "bisik", "dalam", "gema", "radio"): err.append(f"scene {i}: suara '{s['suara']}' tidak dikenal; pilih normal/bisik/dalam/gema/radio")
        for el in s.get("elemen", []):
            tp = el if isinstance(el, str) else el.get("tipe")
            if tp not in ("sosok", "mata", "gagak", "lilin", "lentera", "kilat", "bayangan", "tangan"):
                err.append(f"scene {i}: elemen '{tp}' tidak dikenal")
        for e in str(s.get("ekspresi", "")).split(",") if s.get("ekspresi") else []:
            if e.strip() not in EKSPRESI: err.append(f"scene {i}: ekspresi '{e}' tidak dikenal; pilih {sorted(EKSPRESI)}")
        if s.get("cam") and s["cam"] not in CAM: err.append(f"scene {i}: cam '{s['cam']}' tidak dikenal; pilih {sorted(CAM)}")
        for f in s.get("fx", []):
            if f not in FX: err.append(f"scene {i}: fx '{f}' tidak dikenal; pilih {sorted(FX)}")
    if not 120 <= words <= 320: err.append(f"total narasi {words} kata (harus 130-300 agar 1-2 menit)")
    return err

bad = 0
for p in sys.argv[1:]:
    e = check(p)
    if e:
        bad = 1
        for x in e: print(f"::error file={p}::{x}")
    else:
        print(f"{p}: ok")
sys.exit(bad)
