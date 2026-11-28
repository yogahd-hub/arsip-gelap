// Takarir gaya kaset (CEA-608): huruf mono putih, satu kotak hitam per baris. Versi vertikal: di bidang hitam di bawah bingkai 4:3.
// Operator = miring; suara lingkungan dalam kurung siku; detik paling sunyi = "[SUNYI]"
import { T, LINES } from './story.js';

export const COLS = 32;
function wrap(s) {
  const out = []; let cur = '';
  for (const w of s.split(' ')) { const t = cur ? cur + ' ' + w : w; if (t.length > COLS && cur) { out.push(cur); cur = w; } else cur = t; }
  if (cur) out.push(cur); return out;
}
export function buildCaps(dur) {
  const L = Object.fromEntries(LINES.map(l => [l.id, l.t]));
  const end = (id, pad = .65, min = 1.9) => L[id] + Math.max(min, (dur[id] || 2.4) + pad);
  const C = [
    { t0: .7, t1: 2.35, text: '[DENGUNG LAMPU NEON]' },
    { t0: L.o1, t1: end('o1'), text: 'Ruang arsip. Berkas tahun 1959.', it: true },
    { t0: L.o2, t1: end('o2'), text: 'Celah Dyatlov. 9 pendaki tewas dalam satu malam.', it: true },
    { t0: L.o3, t1: end('o3'), text: 'Tenda mereka dirobek dari dalam.', it: true },
    { t0: T.flick[0] - .05, t1: T.flick[0] + 1.9, text: '[LAMPU BERKEDIP]' },
    { t0: L.o4, t1: end('o4', .8), text: 'Mereka lari tanpa sepatu. Di bawah minus 25 derajat.', it: true },
    { t0: T.dieSeq[0] - .05, t1: T.hush[0], text: '[LAMPU DI UJUNG PADAM]' },
    { t0: T.hush[0], t1: T.hush[1] + .05, text: '[SUNYI]' },
    { t0: L.c1, t1: end('c1', .9, 2.2), rows: ['[DARI UJUNG KORIDOR]', 'Pak Darto...'] },
    { t0: L.o5, t1: end('o5', .7), text: '(berbisik) Jangan dijawab.', it: true },
    { t0: L.c2, t1: Math.min(end('c2', .9, 2.0), T.recOff), rows: ['[DEKAT SEKALI]', 'Pak Darto.'] },
  ];
  C.sort((a, b) => a.t0 - b.t0);
  for (let k = 0; k < C.length - 1; k++) C[k].t1 = Math.min(C[k].t1, C[k + 1].t0);
  C.forEach(c => { if (!c.rows) c.rows = wrap(c.text); c.text = c.text || c.rows.join(' '); });
  return C;
}
// Digambar di kanvas overlay 1080×1920, di bawah bingkai (bingkai: y 520–1330)
export function drawCaps(x, caps, t, W = 1080) {
  const c = caps.find(c => t >= c.t0 && t < c.t1); if (!c) return;
  const fs = 44, cw = fs * .6, rh = 60, cx = W / 2;
  x.font = `600 ${fs}px 'IBM Plex Mono'`; x.textBaseline = 'middle';
  const y0 = 1480;
  c.rows.forEach((r, i) => {
    const y = y0 + i * rh, w = (r.length + 2) * cw, x0 = Math.round(cx - w / 2);
    x.fillStyle = '#000'; x.fillRect(x0, y - rh / 2, w, rh);
    x.fillStyle = '#f2f2f2';
    x.save();
    if (c.it && !r.startsWith('[') && !r.startsWith('(')) { x.translate(x0 + cw, y); x.transform(1, 0, -.2, 1, 0, 0); x.fillText(r, 0, 2); }
    else x.fillText(r, x0 + cw, y + 2);
    x.restore();
  });
}
