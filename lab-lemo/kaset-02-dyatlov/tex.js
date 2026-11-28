// Tekstur prosedural (Canvas2D, deterministik): plafon, kisi lampu TL, kertas tata tertib, papan nama kelas, tanda pintu darurat
import * as THREE from 'three';
import { mulberry } from '/core/lib.js';

const cv = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
function tex(c, { srgb = true, repeat = true, aniso = 8 } = {}) {
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = aniso; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter;
  return t;
}
function grain(x, w, h, n, a, R, cols) {
  for (let i = 0; i < n; i++) {
    x.fillStyle = cols[Math.floor(R() * cols.length)]; x.globalAlpha = a * (0.3 + R() * 0.7);
    const s = 1 + R() * 2; x.fillRect(R() * w, R() * h, s, s);
  }
  x.globalAlpha = 1;
}

// Plafon gipsum/eternit 0,6 × 1,2 m + rangka
export function ceiling() {
  const S = 512, c = cv(S, S), x = c.getContext('2d'), R = mulberry(31);
  x.fillStyle = '#dcd8c4'; x.fillRect(0, 0, S, S);
  grain(x, S, S, 26000, 0.1, R, ['#aaa58d', '#f1eedf', '#c9c3a8']);
  x.fillStyle = '#e8e5d6';
  x.fillRect(0, 0, S, 5); x.fillRect(0, S - 5, S, 5); x.fillRect(0, 0, 5, S); x.fillRect(S - 5, 0, 5, S); x.fillRect(S / 2 - 5, 0, 10, S);
  x.fillStyle = 'rgba(70,64,46,.55)';
  x.fillRect(0, 5, S, 1); x.fillRect(0, S - 6, S, 1); x.fillRect(5, 0, 1, S); x.fillRect(S - 6, 0, 1, S); x.fillRect(S / 2 - 6, 0, 1, S); x.fillRect(S / 2 + 5, 0, 1, S);
  return tex(c);
}

// Kisi lampu TL dua tabung (0,6 × 1,2 m)
export function troffer() {
  const W = 128, H = 256, c = cv(W, H), x = c.getContext('2d'), R = mulberry(41);
  x.fillStyle = '#9a9786'; x.fillRect(0, 0, W, H);
  x.fillStyle = '#fbfaf0'; x.fillRect(7, 7, W - 14, H - 14);
  for (let i = 7; i < W - 7; i += 4) { x.fillStyle = 'rgba(180,180,160,.25)'; x.fillRect(i, 7, 1, H - 14); }
  for (let j = 7; j < H - 7; j += 4) { x.fillStyle = 'rgba(180,180,160,.25)'; x.fillRect(7, j, W - 14, 1); }
  const g1 = x.createLinearGradient(7, 0, W - 7, 0);
  g1.addColorStop(0, 'rgba(255,255,255,0)'); g1.addColorStop(.3, 'rgba(255,255,255,.5)'); g1.addColorStop(.36, 'rgba(255,255,255,0)');
  g1.addColorStop(.64, 'rgba(255,255,255,0)'); g1.addColorStop(.7, 'rgba(255,255,255,.5)'); g1.addColorStop(1, 'rgba(255,255,255,0)');
  x.fillStyle = g1; x.fillRect(7, 7, W - 14, H - 14);
  for (let i = 0; i < 4; i++) { x.fillStyle = 'rgba(60,55,40,.35)'; x.beginPath(); x.ellipse(15 + R() * (W - 30), 20 + R() * (H - 40), 2 + R() * 3, 1 + R() * 2, R() * 3, 0, 7); x.fill(); }
  return tex(c, { repeat: false });
}

function wrap(x, text, maxW) {
  const words = text.split(' '), lines = []; let cur = '';
  for (const w of words) { const t = cur ? cur + ' ' + w : w; if (x.measureText(t).width > maxW && cur) { lines.push(cur); cur = w; } else cur = t; }
  if (cur) lines.push(cur); return lines;
}
export const FACTS = [
  ['1–2 Feb 1959', 'Ural Utara, Uni Soviet.'],
  ['9 pendaki', 'tewas dalam satu malam.'],
  ['Tenda', 'dirobek dari dalam.'],
  ['Sepatu', 'tertinggal di tenda. Suhu di bawah −25 °C.'],
  ['1959', 'penyebab: "kekuatan alam yang tak tertahankan".'],
  ['2020', 'kejaksaan Rusia: longsoran salju.'],
];
// Lembar ringkasan berkas: potret 0,34 × 0,46 m, ketikan fotokopi menguning
export function notice({ age = 0.8, seed = 9 } = {}) {
  const W = 1020, H = 1380, c = cv(W, H), x = c.getContext('2d'), R = mulberry(seed);
  x.fillStyle = '#ebe2c2'; x.fillRect(0, 0, W, H);
  const eg = x.createRadialGradient(W / 2, H / 2, H * 0.3, W / 2, H / 2, H * 0.75);
  eg.addColorStop(0, 'rgba(0,0,0,0)'); eg.addColorStop(1, `rgba(150,120,50,${0.18 + age * 0.2})`);
  x.fillStyle = eg; x.fillRect(0, 0, W, H);
  grain(x, W, H, 30000, 0.06, R, ['#8c7c55', '#fff9e6']);
  const ink = '#1d1b17', M = 80;
  x.fillStyle = ink; x.textBaseline = 'alphabetic';
  x.font = "700 30px 'IBM Plex Sans Condensed'"; x.fillText('RINGKASAN BERKAS', M, 118);
  const fr = 'NO. 01 / 1959'; x.fillText(fr, W - M - x.measureText(fr).width, 118);
  x.fillRect(M, 136, W - 2 * M, 5);
  x.font = "700 96px 'IBM Plex Sans Condensed'";
  x.fillText('CELAH', M, 256); x.fillText('DYATLOV', M, 352);
  x.font = "400 32px 'IBM Plex Sans'"; x.fillStyle = '#3a362d';
  x.fillText('Rombongan pendaki Igor Dyatlov.', M, 410);
  x.fillStyle = ink; x.fillRect(M, 440, W - 2 * M, 2);
  let y = 520;
  for (const [k, v] of FACTS) {
    x.font = "700 40px 'IBM Plex Sans'"; x.fillText(k, M, y);
    x.font = "500 40px 'IBM Plex Sans'";
    for (const ln of wrap(x, v, W - 2 * M - 290)) { x.fillText(ln, M + 290, y); y += 50; }
    y += 34;
  }
  x.fillRect(M, H - 150, W - 2 * M, 2);
  x.font = "400 28px 'IBM Plex Sans'"; x.fillStyle = '#3a362d';
  x.fillText('Status: diperdebatkan sampai hari ini.', M, H - 100);
  // stempel merah pudar
  x.save(); x.translate(W - 250, H - 260); x.rotate(-.18); x.strokeStyle = 'rgba(150,30,25,.55)'; x.lineWidth = 7; x.strokeRect(-150, -46, 300, 92);
  x.fillStyle = 'rgba(150,30,25,.55)'; x.font = "700 52px 'IBM Plex Sans Condensed'"; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('DIARSIPKAN', 0, 4); x.restore();
  for (let i = 0; i < 90; i++) { x.fillStyle = `rgba(30,30,30,${R() * 0.25})`; x.fillRect(R() * W, R() * H, 1 + R() * 3, 1 + R() * 2); }
  return tex(c, { repeat: false, aniso: 16 });
}

// Papan nama kelas di atas pintu: pelat putih kusam, huruf hitam
export function classSign(label, seed = 3) {
  const W = 512, H = 160, c = cv(W, H), x = c.getContext('2d'), R = mulberry(seed);
  x.fillStyle = '#e9e5d6'; x.fillRect(0, 0, W, H);
  grain(x, W, H, 5000, 0.12, R, ['#a39d86', '#ffffff']);
  x.strokeStyle = '#2a2822'; x.lineWidth = 8; x.strokeRect(10, 10, W - 20, H - 20);
  x.fillStyle = '#1e1c18'; x.font = "700 78px 'IBM Plex Sans Condensed'"; x.textAlign = 'center'; x.textBaseline = 'middle';
  x.fillText(label, W / 2, H / 2 + 6);
  return tex(c, { repeat: false });
}

// Lampu tanda RUANG ARSIP: amber menyala, satu-satunya warna jenuh di film
export function exitSign() {
  const W = 640, H = 220, c = cv(W, H), x = c.getContext('2d');
  x.fillStyle = '#ffb21a'; x.fillRect(0, 0, W, H);
  x.fillStyle = '#2a1a05'; x.fillRect(12, 12, W - 24, H - 24);
  x.fillStyle = '#ffb21a'; x.font = "700 92px 'IBM Plex Sans Condensed'"; x.textAlign = 'center'; x.textBaseline = 'middle';
  x.fillText('RUANG ARSIP', W / 2 + 20, H / 2 + 6);
  x.beginPath(); x.moveTo(30, H / 2); x.lineTo(70, H / 2 - 36); x.lineTo(70, H / 2 + 36); x.closePath(); x.fill();
  return tex(c, { repeat: false });
}
