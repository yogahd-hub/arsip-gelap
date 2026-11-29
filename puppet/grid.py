"""Potong gambar grid (mis. 2x2) dari Google Flow menjadi latar 1080x1920 terpisah."""
import cv2
import numpy as np

W, H = 1080, 1920


def _dark_runs(profile, lo, hi, thr=25):
    """Cari garis pemisah gelap di rentang [lo, hi) -> titik tengah garis."""
    idx = [i for i in range(lo, hi) if profile[i] < thr]
    if not idx:
        return None
    runs, cur = [], [idx[0]]
    for i in idx[1:]:
        if i == cur[-1] + 1:
            cur.append(i)
        else:
            runs.append(cur); cur = [i]
    runs.append(cur)
    r = max(runs, key=len)
    return r[0], r[-1]


def _trim_border(g):
    rows, cols = g.mean(1), g.mean(0)
    t = 0
    while t < len(rows) // 10 and rows[t] < 20: t += 1
    b = len(rows) - 1
    while b > len(rows) * 0.9 and rows[b] < 20: b -= 1
    l = 0
    while l < len(cols) // 10 and cols[l] < 20: l += 1
    r = len(cols) - 1
    while r > len(cols) * 0.9 and cols[r] < 20: r -= 1
    return t, b + 1, l, r + 1


def split_grid(path, rows=2, cols=2):
    img = cv2.imread(path)
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    t, b, l, r = _trim_border(g)
    img, g = img[t:b, l:r], g[t:b, l:r]
    h, w = g.shape
    xs, ys = [0], [0]
    for k in range(1, cols):
        c = int(w * k / cols); run = _dark_runs(g.mean(0), c - w // 12, c + w // 12)
        xs += [run[0], run[1] + 1] if run else [c, c]
    xs.append(w)
    for k in range(1, rows):
        c = int(h * k / rows); run = _dark_runs(g.mean(1), c - h // 12, c + h // 12)
        ys += [run[0], run[1] + 1] if run else [c, c]
    ys.append(h)
    panels = []
    for i in range(rows):
        for j in range(cols):
            y0, y1 = ys[2 * i] + 3, ys[2 * i + 1] - 3
            x0, x1 = xs[2 * j] + 3, xs[2 * j + 1] - 3
            p = img[y0:y1, x0:x1]
            ph, pw = p.shape[:2]
            # potong tengah ke 9:16
            if pw / ph > W / H:
                nw = int(ph * W / H); o = (pw - nw) // 2; p = p[:, o:o + nw]
            else:
                nh = int(pw * H / W); o = (ph - nh) // 2; p = p[o:o + nh]
            p = cv2.resize(p, (W, H), interpolation=cv2.INTER_LANCZOS4)
            blur = cv2.GaussianBlur(p, (0, 0), 1.2)
            p = cv2.addWeighted(p, 1.35, blur, -0.35, 0)  # pertajam garis setelah diperbesar
            panels.append(p)
    return panels


if __name__ == "__main__":
    import sys, os
    ps = split_grid(sys.argv[1])
    for i, p in enumerate(ps, 1):
        out = os.path.splitext(sys.argv[1])[0] + f"-panel{i}.jpg"
        cv2.imwrite(out, p); print(out)
