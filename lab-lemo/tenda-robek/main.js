// Mesin "storyboard Flow → video" Arsip Gelap (dibangun di atas alat render Lemo-Opuscar).
// Masukan: storyboard.json + gambar/NN.jpg + voices/dur.json. Keluaran: window.render(t) 1080×1920, deterministik.
import { clamp, seg, ss, lerp, mulberry, hash, vnoise, eio } from '/core/lib.js';

const W = innerWidth || 1080, H = innerHeight || 1920;
const cv = document.getElementById('c'); cv.width = W; cv.height = H; const x = cv.getContext('2d');
const J = async (p, d) => { try { const r = await fetch(p); return r.ok ? await r.json() : d; } catch { return d; } };
const SB = await J('storyboard.json', null), DURS = await J('voices/dur.json', {}), WORDS = await J('voices/words.json', null);
await Promise.all(["400 40px Anton", "400 40px 'Special Elite'"].map(f => document.fonts.load(f)));
const IMG = await Promise.all(SB.scenes.map(s => new Promise(r => { const i = new Image(); i.onload = () => r(i); i.onerror = () => r(null); i.src = 'gambar/' + s.img; })));

// —— Linimasa: tiap scene mulai saat narasinya mulai ——
const GAP = .38, T0 = 1.0, XF = .35;
const SC = []; { let t = T0; SB.scenes.forEach((s, i) => { const id = `s${String(i + 1).padStart(2, '0')}`, d = DURS[id] || Math.max(2.5, s.text.length / 13); SC.push({ ...s, i, id, v0: t, v1: t + d }); t += d + GAP; }); }
SC.forEach((s, i) => { s.a = i ? SC[i].v0 - .25 : 0; s.b = i < SC.length - 1 ? SC[i + 1].v0 - .25 : SC[i].v1 + 1.6; });
const ENDC = SC.at(-1).b, DUR = ENDC + 3.2;

// —— Kata per kata: waktu dari whisper bila jumlah kata cocok, kalau tidak dibagi menurut panjang huruf ——
const clean = w => w.toLowerCase().replace(/[^\p{L}\p{N}-]/gu, '');
SC.forEach(s => {
  const ws = s.sub.split(/\s+/).filter(Boolean), d = s.v1 - s.v0, wj = WORDS && WORDS[s.id];
  if (wj && wj.length === ws.length) s.words = ws.map((w, k) => ({ w, t: s.v0 + wj[k][1] - .04 }));
  else { const tot = ws.reduce((a, w) => a + w.length + 2, 0); let acc = 0; s.words = ws.map(w => { const t = s.v0 + acc / tot * d * .97; acc += w.length + 2; return { w, t }; }); }
  const hl = new Set((s.hl || []).map(clean)); s.words.forEach(o => o.hl = hl.has(clean(o.w)));
});

// —— Kamera per scene ——
function cam(s, u) {
  const e = eio(u);
  switch (s.cam) {
    case 'push': return { z: lerp(1.04, 1.2, e), dx: 0, dy: 0 };
    case 'zoom_out': return { z: lerp(1.22, 1.04, e), dx: 0, dy: 0 };
    case 'pan_lr': return { z: 1.18, dx: lerp(-60, 60, e), dy: 0 };
    case 'pan_down': return { z: 1.16, dx: 0, dy: lerp(-110, 90, e) };
    case 'pan_up': return { z: 1.16, dx: 0, dy: lerp(90, -110, e) };
    default: return { z: 1.06 + .015 * Math.sin(u * 3), dx: 0, dy: 0 };
  }
}
function plate(s, t, alpha) {
  const im = IMG[s.i]; if (!im) return;
  const u = seg(t, s.a, s.b), c = cam(s, u);
  let shake = 0; if (s.hit) shake = Math.max(0, 1 - (t - s.v0 + .05) / .45) * (t > s.v0 - .05 ? 1 : 0);
  const sx = (vnoise(t * 1.3) - .5) * 6 + (hash(Math.floor(t * 30)) - .5) * 22 * shake;
  const sy = (vnoise(t * 1.1 + 9) - .5) * 6 + (hash(Math.floor(t * 30) + 3) - .5) * 22 * shake;
  const base = Math.max(W / im.width, H / im.height), sc = base * c.z * (1 + .04 * shake);
  const w = im.width * sc, h = im.height * sc;
  let k = 1; if ((s.fx || []).includes('flicker')) k = .86 + .14 * vnoise(t * 7) - (hash(Math.floor(t * 12)) < .06 ? .35 : 0);
  x.globalAlpha = alpha; x.filter = k !== 1 ? `brightness(${k})` : 'none';
  x.drawImage(im, (W - w) / 2 + c.dx + sx, (H - h) / 2 + c.dy + sy, w, h);
  x.filter = 'none';
  fx(s, t, alpha, u);
  x.globalAlpha = 1;
}

// —— Efek partikel & cahaya (deterministik) ——
const R = mulberry(77), FLAKES = Array.from({ length: 220 }, () => ({ x: R(), y: R(), z: .3 + R() * .9, p: R() * 9 }));
const EMB = Array.from({ length: 40 }, () => ({ x: R(), y: R(), p: R() * 9, v: .5 + R() }));
function fx(s, t, a, u) {
  const F = s.fx || [];
  if (F.includes('snow')) for (const f of FLAKES) {
    const sp = 90 + 220 * f.z, X = (f.x * W + Math.sin(t * .9 + f.p) * 30 * f.z + t * 60 * f.z) % W, Y = (f.y * H + t * sp) % H;
    x.globalAlpha = a * (.25 + .55 * f.z); x.fillStyle = '#e8eef5'; x.beginPath(); x.arc(X, Y, 1.4 + 3.4 * f.z * f.z, 0, 7); x.fill();
  }
  if (F.includes('fog')) for (let k = 0; k < 4; k++) {
    const X = ((t * (18 + k * 9) + k * 400) % (W + 900)) - 450, Y = H * (.45 + k * .12);
    const g = x.createRadialGradient(X, Y, 20, X, Y, 520); g.addColorStop(0, 'rgba(190,205,220,.16)'); g.addColorStop(1, 'rgba(190,205,220,0)');
    x.globalAlpha = a; x.fillStyle = g; x.fillRect(X - 520, Y - 520, 1040, 1040);
  }
  if (F.includes('embers')) for (const e of EMB) {
    const life = (t * .35 * e.v + e.p) % 1, X = W * (.55 + (e.x - .5) * .35) + Math.sin(t * 2 + e.p) * 20, Y = H * .66 - life * 520;
    x.globalAlpha = a * (1 - life) * .9; x.fillStyle = '#ff8a3a'; x.beginPath(); x.arc(X, Y, 2 + 2 * (1 - life), 0, 7); x.fill();
  }
  if (F.includes('flashlight')) {
    const X = W * (.42 + .1 * Math.sin(t * .8)), Y = H * (.68 + .03 * Math.sin(t * 1.3));
    const g = x.createRadialGradient(X, Y, 10, X, Y, 360); g.addColorStop(0, 'rgba(255,240,200,.28)'); g.addColorStop(1, 'rgba(255,240,200,0)');
    x.globalAlpha = a; x.globalCompositeOperation = 'screen'; x.fillStyle = g; x.fillRect(0, 0, W, H); x.globalCompositeOperation = 'source-over';
  }
  if (F.includes('smoke')) for (let k = 0; k < 5; k++) {
    const life = (t * .12 + k / 5) % 1, X = W * .18 + Math.sin(t * .7 + k) * 40 + life * 60, Y = H * .42 - life * 500;
    const g = x.createRadialGradient(X, Y, 5, X, Y, 90 + life * 160); g.addColorStop(0, 'rgba(210,210,215,.12)'); g.addColorStop(1, 'rgba(210,210,215,0)');
    x.globalAlpha = a * (1 - life); x.fillStyle = g; x.fillRect(X - 260, Y - 260, 520, 520);
  }
  if (F.includes('geiger')) {
    const p = GEIGER.some(c => t >= c && t < c + .09) ? 1 : 0, X = W * .43, Y = H * .52;
    const g = x.createRadialGradient(X, Y, 10, X, Y, 300); g.addColorStop(0, `rgba(80,255,170,${.18 + .3 * p})`); g.addColorStop(1, 'rgba(80,255,170,0)');
    x.globalAlpha = a; x.globalCompositeOperation = 'screen'; x.fillStyle = g; x.fillRect(0, 0, W, H); x.globalCompositeOperation = 'source-over';
  }
  if (F.includes('glitch') && hash(Math.floor(t * 8) * 1.7) < .18) {
    for (let k = 0; k < 6; k++) { const y0 = hash(Math.floor(t * 24) + k) * H, hh = 8 + hash(k + Math.floor(t * 24) * 3) * 60, off = (hash(k * 7 + Math.floor(t * 24)) - .5) * 70;
      x.globalAlpha = a; x.drawImage(cv, 0, y0, W, hh, off, y0, W, hh); }
  }
}
const GEIGER = []; { const s = SC.find(s => (s.fx || []).includes('geiger')); if (s) { const r = mulberry(5); let t = s.a + .2; while (t < s.b) { GEIGER.push(t); t += .05 + r() * r() * .55; } } }

// —— Teks ——
function stroke(txt, X, Y, size, fill, font = 'Anton', sw = .09) {
  x.font = `400 ${size}px ${font}`; x.lineJoin = 'round'; x.lineWidth = size * sw; x.strokeStyle = '#000'; x.strokeText(txt, X, Y); x.fillStyle = fill; x.fillText(txt, X, Y);
}
function label(s, t) {
  const a = ss(seg(t, s.a + .1, s.a + .45)) * (1 - ss(seg(t, s.b - .3, s.b)));
  if (a <= 0) return;
  x.save(); x.globalAlpha = a; x.translate(-30 * (1 - a), 0); x.textAlign = 'left'; x.textBaseline = 'alphabetic';
  x.fillStyle = "#b0412e"; x.fillRect(56, 160, 10, 138);
  stroke(s.kicker, 88, 200, 40, '#e9d9a8', "'Special Elite'", .12);
  stroke(s.label, 88, 286, 88, '#ffffff');
  x.restore();
}
function words(s, t) {
  if (t < s.v0 - .05 || t > s.v1 + .35) return;
  let k = -1; s.words.forEach((o, i) => { if (t >= o.t) k = i; }); if (k < 0) return;
  const o = s.words[k], age = t - o.t, pop = 1 + .14 * Math.max(0, 1 - age / .1);
  x.save(); x.translate(W / 2, H * .7); x.scale(pop, pop); x.textAlign = 'center'; x.textBaseline = 'middle';
  let size = 128, txt = o.w.replace(/[.,!?"]+$/g, '').replace(/^"/, '').toUpperCase(); x.font = `400 ${size}px Anton`; while (x.measureText(txt).width > W * .86) { size -= 6; x.font = `400 ${size}px Anton`; }
  stroke(txt, 0, 0, size, o.hl ? '#ffd23a' : '#ffffff', 'Anton', .12);
  x.restore();
}
function cover(t) {
  const a = 1 - ss(seg(t, T0 + .3, T0 + .9)); if (a <= 0) return;
  x.save(); x.globalAlpha = a * .55; x.fillStyle = '#000'; x.fillRect(0, 0, W, H); x.globalAlpha = a;
  const tag = SB.cover_tag; x.font = "400 40px 'Special Elite'"; const tw = x.measureText(tag).width + 40;
  x.fillStyle = '#b0412e'; x.fillRect((W - tw) / 2, 560, tw, 62); x.fillStyle = '#fff'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(tag, W / 2, 593);
  const lines = SB.cover_text.split('|'); let y = 760;
  for (const ln of lines) {
    const parts = ln.split(/(\[[^\]]+\])/).filter(Boolean); x.font = '400 92px Anton';
    const segs = parts.map(p => ({ t: p.replace(/[\[\]]/g, ''), hl: p.startsWith('[') })), tot = segs.reduce((q, p) => q + x.measureText(p.t).width, 0);
    let X = (W - tot) / 2;
    for (const p of segs) { const w = x.measureText(p.t).width; if (p.hl) { x.fillStyle = '#ffd23a'; x.fillRect(X - 8, y - 58, w + 16, 112); }
      x.textAlign = 'left'; x.fillStyle = p.hl ? '#111' : '#fff'; if (!p.hl) { x.lineWidth = 10; x.strokeStyle = '#000'; x.strokeText(p.t, X, y); } x.fillText(p.t, X, y); X += w; }
    y += 130;
  }
  x.restore();
}
function endCard(t) {
  const a = ss(seg(t, ENDC, ENDC + .6)); if (a <= 0) return;
  x.save(); x.globalAlpha = a; x.fillStyle = '#05070a'; x.fillRect(0, 0, W, H); x.textAlign = 'center'; x.textBaseline = 'middle';
  stroke('BERSAMBUNG', W / 2, 820, 120, '#ffffff'); stroke('PART 2 · TEORI SATU PER SATU', W / 2, 940, 46, '#ffd23a', "'Special Elite'", .1);
  stroke('Menurutmu apa yang terjadi malam itu?', W / 2, 1080, 40, '#d8d4c8', "'Special Elite'", .1);
  x.restore();
}
function grade() {
  const g = x.createRadialGradient(W / 2, H / 2, H * .3, W / 2, H / 2, H * .75); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,.55)');
  x.fillStyle = g; x.fillRect(0, 0, W, H);
  const top = x.createLinearGradient(0, 0, 0, 420); top.addColorStop(0, 'rgba(0,0,0,.6)'); top.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = top; x.fillRect(0, 0, W, 420);
}

function render(t) {
  x.fillStyle = '#000'; x.fillRect(0, 0, W, H);
  for (const s of SC) {
    if (t < s.a - XF || t > s.b + XF) continue;
    const a = s.i === 0 ? (t < s.b ? 1 : 1 - seg(t, s.b, s.b + XF)) : ss(seg(t, s.a - XF, s.a)) * (s.i === SC.length - 1 ? 1 : 1 - seg(t, s.b, s.b + XF));
    plate(s, t, a);
  }
  grade();
  const s = SC.find(s => t >= s.a && t < s.b);
  if (s && t > T0 + .6) label(s, t);
  for (const q of SC) words(q, t);
  // kilat saat hit
  for (const q of SC) if (q.hit && t > q.v0 - .06 && t < q.v0 + .35) { x.globalAlpha = .85 * (1 - seg(t, q.v0 - .06, q.v0 + .35)); x.fillStyle = '#f4f6ff'; x.fillRect(0, 0, W, H); x.globalAlpha = 1; }
  cover(t);
  x.globalAlpha = .45; x.font = "400 26px 'Special Elite'"; x.textAlign = 'center'; x.fillStyle = '#d8d4c8'; x.fillText('ARSIP GELAP', W / 2, H - 70); x.globalAlpha = 1;
  endCard(t);
}

// —— Event untuk mixer & takarir ——
const EV = [];
SC.forEach(s => { EV.push({ t: s.v0, type: 'line', id: s.id, suara: s.suara, scene: s.i }); EV.push({ t: s.a, type: 'scene', i: s.i, fx: s.fx || [] }); if (s.hit) EV.push({ t: s.v0 - .05, type: 'hit' });
  EV.push({ t: s.v0, type: 'cap', t1: s.v1 + .3, text: s.sub }); });
GEIGER.forEach(t => EV.push({ t, type: 'geiger' }));
EV.push({ t: 0, type: 'cover' }, { t: ENDC, type: 'end' });
EV.sort((a, b) => a.t - b.t);
window.DUR = DUR; window.EV = EV; window.render = render;
render(0); window.READY = true;
