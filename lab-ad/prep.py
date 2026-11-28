"""Potong tokoh dari latar (rembg, MIT) lalu taruh di kanvas putih, seperti gambar di kertas,
karena AnimatedDrawings dilatih dengan gambar di kertas putih."""
import sys
from PIL import Image
from rembg import remove

src, out_white, out_rgba = sys.argv[1:4]
im = Image.open(src).convert("RGB")
s = 2                                     # perbesar supaya detail tubuh lebih jelas untuk deteksi
im = im.resize((im.width * s, im.height * s), Image.LANCZOS)
cut = remove(im)                          # RGBA, latar transparan
cut.save(out_rgba)
pad = int(max(cut.size) * 0.15)
canvas = Image.new("RGB", (cut.width + 2 * pad, cut.height + 2 * pad), (255, 255, 255))
canvas.paste(cut, (pad, pad), cut)
canvas.save(out_white)
print("ok", canvas.size)
