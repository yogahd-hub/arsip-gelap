// Mesin "storyboard Flow → video" gaya tradisi (hangat, caption per kata, label kiri atas) + PARALLAX 2.5D.
// Gambar per scene: NN_bg.jpg (latar, tokoh sudah dihapus) + NN_fg.webp (tokoh transparan) bila px=true; NN.jpg bila px=false.
// Masukan: storyboard.json + gambar/ + voices/dur.json. Keluaran: window.render(t) 1080×1920, deterministik.
import { clamp, seg, ss, lerp, mulberry, hash, vnoise, eio } from '/core/lib.js';

const W = innerWidth || 1080, H = innerHeight || 1920;
const cv = document.getElementById('c'); cv.width = W; cv.height = H; const x = cv.getContext('2d');
const J = async (p, d) => { try { const r = await fetch(p); return r.ok ? await r.json() : d; } catch { return d; } };
const SB = await J('storyboard.json', null), DURS = await J('voices/dur.json', {}), WORDS = await J('voices/words.json', null);
await document.fonts.load('700 40px Poppins');
const load = src => new Promise(r => { const i = new Image(); i.onload = () => i.decode().then(() => r(i), () => r(i)); i.onerror = () => r(null); i.src = 'gambar/' + src; });
const IMG = await Promise.all(SB.scenes.map(async s => s.px
  ? { bg: await load(s.img + '_bg.jpg'), fg: await load(s.img + '_fg.webp') }
  : { bg: await load(s.img + '.jpg'), fg: null }));

// —— Linimasa: tiap scene mulai saat narasinya mulai ——
const GAP = .38, T0 = .9, XF = .45;
const SC = []; { let t = T0; SB.scenes.forEach((s, i) => { const id = `s${String(i + 1).padStart(2, '0')}`, d = DURS[id] || Math.max(2.5, s.text.length / 13); SC.push({ ...s, i, id, v0: t, v1: t + d }); t += d + GAP; }); }
SC.forEach((s, i) => { s.a = i ? SC[i].v0 - .3 : 0; s.b = i < SC.length - 1 ? SC[i + 1].v0 - .3 : SC[i].v1 + 1.4; });
const ENDC = SC.at(-1).b, DUR = ENDC + 3.2;

// —— Kata per kata ——
const clean = w => w.toLowerCase().replace(/[^\p{L}\p{N}-]/gu, '');
SC.forEach(s => {
  const ws = s.sub.split(/\s+/).filter(Boolean), d = s.v1 - s.v0, wj = WORDS && WORDS[s.id];
  if (wj && wj.length === ws.length) s.words = ws.map((w, k) => ({ w, t: s.v0 + wj[k][1] - .04 }));
  else { const tot = ws.reduce((a, w) => a + w.length + 2, 0); let acc = 0; s.words = ws.map(w => { const t = s.v0 + acc / tot * d * .97; acc += w.length + 2; return { w, t }; }); }
  const hl = new Set((s.hl || []).map(clean)); s.words.forEach(o => o.hl = hl.has(clean(o.w)));
});

// —— Kamera per scene (latar). Tokoh bergerak lebih jauh = kesan kedalaman ——
function cam(s, u) {
  const e = eio(u);
  switch (s.cam) {
    case 'push': return { z: lerp(1.05, 1.17, e), dx: 0, dy: 0 };
    case 'zoom_out': return { z: lerp(1.19, 1.05, e), dx: 0, dy: 0 };
    case 'pan_lr': return { z: 1.15, dx: lerp(-45, 45, e), dy: 0 };
    case 'pan_down': return { z: 1.15, dx: 0, dy: lerp(-80, 70, e) };
    case 'pan_up': return { z: 1.15, dx: 0, dy: lerp(70, -80, e) };
    default: return { z: 1.07 + .012 * Math.sin(u * 3), dx: 0, dy: 0 };
  }
}
// gambar dengan transformasi; kembalikan fungsi peta koordinat gambar → layar
function draw(im, z, dx, dy, ref) {
  const base = Math.max(W / ref.width, H / ref.height), sc = base * z, w = ref.width * sc, h = ref.height * sc;
  const X = (W - w) / 2 + dx, Y = (H - h) / 2 + dy; if (im) x.drawImage(im, X, Y, w, h);
  return (u, v) => [X + u * w, Y + v * h, sc];
}
function plate(s, t, alpha) {
  const L = IMG[s.i]; if (!L || !L.bg) return;
  const u = seg(t, s.a, s.b), c = cam(s, u), e = eio(u);
  const sx = (vnoise(t * .9) - .5) * 5, sy = (vnoise(t * .8 + 9) - .5) * 5;
  x.globalAlpha = alpha;
  // latar
  const map = draw(L.bg, c.z, c.dx + sx, c.dy + sy, L.bg);
  // tokoh: zoom & geser lebih besar (parallax), plus napas halus berpusat di bawah
  if (L.fg) {
    const zf = c.z * lerp(1.0, 1.035, e) + (s.cam === 'zoom_out' ? -.02 * e : 0);
    const k = 1.75, br = 1 + .006 * Math.sin(t * 2.1 + s.i);
    const base = Math.max(W / L.fg.width, H / L.fg.height), sc = base * zf, w = L.fg.width * sc, h = L.fg.height * sc * br;
    const X = (W - w) / 2 + c.dx * k + sx * 1.6 + lerp(-8, 8, e), Y = (H - L.fg.height * base * zf) / 2 + c.dy * k + sy * 1.6 - (h - L.fg.height * sc);
    x.drawImage(L.fg, X, Y, w, h);
  }
  fx(s, t, alpha, u, map);
  x.globalAlpha = 1;
}

// —— Efek (deterministik) ——
const R = mulberry(77);
const FF = Array.from({ length: 46 }, () => ({ x: R(), y: R(), p: R() * 9, s: .5 + R() }));
const SP = Array.from({ length: 70 }, () => ({ x: R(), y: R(), p: R() * 9, v: .4 + R() }));
const PT = Array.from({ length: 26 }, () => ({ x: R(), y: R(), p: R() * 9, v: .5 + R(), c: R() }));
const DU = Array.from({ length: 60 }, () => ({ x: R(), y: R(), p: R() * 9 }));
function glow(X, Y, r, col, a) {
  const g = x.createRadialGradient(X, Y, 2, X, Y, r); g.addColorStop(0, `rgba(${col},${a})`); g.addColorStop(1, `rgba(${col},0)`);
  x.globalCompositeOperation = 'screen'; x.fillStyle = g; x.fillRect(X - r, Y - r, 2 * r, 2 * r); x.globalCompositeOperation = 'source-over';
}
function fx(s, t, a, u, map) {
  const F = s.fx || [];
  if ((F.includes('lamp') || F.includes('orb')) && s.lamp) {
    const [X, Y] = map(s.lamp[0], s.lamp[1]), fl = .75 + .25 * vnoise(t * 6 + s.i) + .1 * Math.sin(t * 17);
    x.globalAlpha = a; const orb = F.includes('orb');
    glow(X, Y, (orb ? 230 : 300) * (orb ? 1 + .12 * Math.sin(t * 2.4) : fl), orb ? '255,235,170' : '255,170,80', orb ? .55 : .42 * fl);
    glow(X, Y, 70, '255,230,180', .6 * fl);
  }
  if (F.includes('fireflies')) for (const f of FF) {
    const X = (f.x * W + Math.sin(t * .6 * f.s + f.p) * 60) % W, Y = H * (.35 + f.y * .55) + Math.cos(t * .5 * f.s + f.p * 2) * 40;
    const b = Math.max(0, Math.sin(t * 1.7 * f.s + f.p)); x.globalAlpha = a * b; glow(X, Y, 22, '230,255,140', .9);
  }
  if (F.includes('sparkle')) for (const p of SP) {
    const life = (t * .16 * p.v + p.p) % 1, X = W * (.15 + p.x * .7) + Math.sin(t + p.p) * 25, Y = H * (.85 - life * .7);
    x.globalAlpha = a * Math.sin(Math.PI * life) * (.5 + .5 * Math.sin(t * 6 + p.p * 3)); x.fillStyle = '#ffe7a0';
    x.beginPath(); x.arc(X, Y, 1.5 + 2.5 * p.v, 0, 7); x.fill();
  }
  if (F.includes('dust')) for (const p of DU) {
    const X = (p.x * W + t * 14 + Math.sin(t * .7 + p.p) * 20) % W, Y = (p.y * H + Math.sin(t * .4 + p.p) * 30);
    x.globalAlpha = a * .35 * (.5 + .5 * Math.sin(t * 2 + p.p)); x.fillStyle = '#ffe2b0'; x.beginPath(); x.arc(X, Y, 2, 0, 7); x.fill();
  }
  if (F.includes('petals')) for (const p of PT) {
    const life = (t * .09 * p.v + p.p) % 1, X = (p.x * W + Math.sin(t * 1.2 + p.p) * 70 + life * 120) % W, Y = -40 + life * (H + 80);
    x.save(); x.globalAlpha = a * .85; x.translate(X, Y); x.rotate(t * 1.5 * p.v + p.p); x.scale(1, .55 + .45 * Math.sin(t * 3 + p.p));
    x.fillStyle = p.c < .4 ? '#f3f0e6' : p.c < .75 ? '#e8486a' : '#f4b23c'; x.beginPath(); x.ellipse(0, 0, 14, 8, 0, 0, 7); x.fill(); x.restore();
  }
  if (F.includes('mist')) for (let k = 0; k < 4; k++) {
    const X = ((t * (14 + k * 7) + k * 380) % (W + 900)) - 450, Y = H * (.62 + k * .09);
    const g = x.createRadialGradient(X, Y, 20, X, Y, 480); g.addColorStop(0, 'rgba(200,210,230,.13)'); g.addColorStop(1, 'rgba(200,210,230,0)');
    x.globalAlpha = a; x.fillStyle = g; x.fillRect(X - 480, Y - 480, 960, 960);
  }
  if (F.includes('steam')) for (let k = 0; k < 5; k++) {
    const life = (t * .15 + k / 5) % 1, X = W * .42 + Math.sin(t * .8 + k) * 30, Y = H * .4 - life * 380;
    const g = x.createRadialGradient(X, Y, 5, X, Y, 60 + life * 120); g.addColorStop(0, 'rgba(255,245,230,.14)'); g.addColorStop(1, 'rgba(255,245,230,0)');
    x.globalAlpha = a * (1 - life); x.fillStyle = g; x.fillRect(X - 200, Y - 200, 400, 400);
  }
  if (F.includes('pulse')) { const p = Math.pow(Math.max(0, Math.sin(t * 2 * Math.PI * 1.1)), 6); x.globalAlpha = a; glow(W * .5, H * .45, 620, '255,120,90', .12 + .22 * p); }
  if (F.includes('rays')) {
    x.save(); x.globalAlpha = a * (.5 + .15 * Math.sin(t * .8)); x.globalCompositeOperation = 'screen'; x.translate(W * .7, -80);
    for (let k = 0; k < 6; k++) { x.rotate(.12); const g = x.createLinearGradient(0, 0, 0, H * 1.1); g.addColorStop(0, 'rgba(255,225,160,.22)'); g.addColorStop(1, 'rgba(255,225,160,0)');
      x.fillStyle = g; const wd = 40 + 30 * Math.sin(t * .5 + k); x.fillRect(-wd / 2, 0, wd, H * 1.1); }
    x.restore();
  }
  if (F.includes('birds')) for (let k = 0; k < 5; k++) {
    const X = ((t * 55 + k * 140) % (W + 300)) - 150, Y = H * (.2 + .03 * k) + Math.sin(t + k) * 12, f = Math.sin(t * 9 + k) * 9;
    x.globalAlpha = a * .7; x.strokeStyle = '#3a2a22'; x.lineWidth = 3; x.beginPath(); x.moveTo(X - 14, Y - f); x.quadraticCurveTo(X - 6, Y - 4, X, Y); x.quadraticCurveTo(X + 6, Y - 4, X + 14, Y - f); x.stroke();
  }
}

// —— Teks ——
const RED = '#ff4d4d';
function stroke(txt, X, Y, size, fill, sw = .1) {
  x.font = `700 ${size}px Poppins`; x.lineJoin = 'round'; x.lineWidth = size * sw; x.strokeStyle = 'rgba(0,0,0,.92)'; x.strokeText(txt, X, Y); x.fillStyle = fill; x.fillText(txt, X, Y);
}
function label(s, t) {
  if (!s.label) return;
  const a = ss(seg(t, s.a + .15, s.a + .5)) * (1 - ss(seg(t, s.b - .3, s.b)));
  if (a <= 0) return;
  x.save(); x.globalAlpha = a; x.translate(-24 * (1 - a), 0); x.textAlign = 'left'; x.textBaseline = 'alphabetic';
  x.shadowColor = 'rgba(0,0,0,.55)'; x.shadowBlur = 14;
  stroke(s.label, 60, 150, 66, '#ffffff', .07);
  stroke(s.kicker, 62, 198, 32, RED, .12);
  x.restore();
}
function words(s, t) {
  if (t < s.v0 - .05 || t > s.v1 + .3) return;
  let k = -1; s.words.forEach((o, i) => { if (t >= o.t) k = i; }); if (k < 0) return;
  const o = s.words[k], age = t - o.t, pop = 1 + .16 * Math.max(0, 1 - age / .12);
  x.save(); x.translate(W / 2, H * .72); x.scale(pop, pop); x.textAlign = 'center'; x.textBaseline = 'middle';
  let size = 92, txt = o.w.replace(/^"/, '').replace(/"$/, '').toUpperCase(); x.font = `700 ${size}px Poppins`; while (x.measureText(txt).width > W * .84) { size -= 4; x.font = `700 ${size}px Poppins`; }
  x.shadowColor = 'rgba(0,0,0,.5)'; x.shadowBlur = 18;
  stroke(txt, 0, 0, size, o.hl ? RED : '#ffffff', .13);
  x.restore();
}
function cover(t) {
  const a = 1 - ss(seg(t, T0 + .3, T0 + .9)); if (a <= 0) return;
  x.save(); x.globalAlpha = a * .5; x.fillStyle = '#120804'; x.fillRect(0, 0, W, H); x.globalAlpha = a;
  const tag = SB.cover_tag; x.font = '700 38px Poppins'; const tw = x.measureText(tag).width + 48;
  x.fillStyle = RED; x.fillRect((W - tw) / 2, 590, tw, 64); x.fillStyle = '#fff'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(tag, W / 2, 624);
  const lines = SB.cover_text.split('|'); let y = 790;
  for (const ln of lines) {
    const parts = ln.split(/(\[[^\]]+\])/).filter(Boolean); let size = 96; x.font = `700 ${size}px Poppins`;
    let segs = parts.map(p => ({ t: p.replace(/[\[\]]/g, ''), hl: p.startsWith('[') })), tot = () => segs.reduce((q, p) => q + x.measureText(p.t).width, 0);
    while (tot() > W * .88) { size -= 4; x.font = `700 ${size}px Poppins`; }
    let X = (W - tot()) / 2; x.textAlign = 'left';
    for (const p of segs) { const w = x.measureText(p.t).width; x.lineWidth = size * .12; x.strokeStyle = '#000'; x.strokeText(p.t, X, y); x.fillStyle = p.hl ? RED : '#fff'; x.fillText(p.t, X, y); X += w; }
    y += size * 1.25;
  }
  x.restore();
}
function endCard(t) {
  const a = ss(seg(t, ENDC, ENDC + .6)); if (a <= 0) return;
  x.save(); x.globalAlpha = a * .72; x.fillStyle = '#140904'; x.fillRect(0, 0, W, H); x.globalAlpha = a; x.textAlign = 'center'; x.textBaseline = 'middle';
  const L = SB.cta || []; L.forEach((ln, i) => stroke(ln, W / 2, 860 + i * 92, i === L.length - 1 ? 50 : 62, i === L.length - 1 ? RED : '#ffffff', .1));
  x.restore();
}
function grade() {
  const g = x.createRadialGradient(W / 2, H / 2, H * .35, W / 2, H / 2, H * .78); g.addColorStop(0, 'rgba(20,8,0,0)'); g.addColorStop(1, 'rgba(20,8,0,.42)');
  x.fillStyle = g; x.fillRect(0, 0, W, H);
  const top = x.createLinearGradient(0, 0, 0, 300); top.addColorStop(0, 'rgba(0,0,0,.35)'); top.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = top; x.fillRect(0, 0, W, 300);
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
  cover(t);
  if (SB.brand) { x.globalAlpha = .5; x.font = '700 26px Poppins'; x.textAlign = 'center'; x.fillStyle = '#fff'; x.fillText(SB.brand, W / 2, H - 70); x.globalAlpha = 1; }
  endCard(t);
}

// —— Event untuk mixer & takarir ——
const EV = [];
SC.forEach(s => { EV.push({ t: s.v0, type: 'line', id: s.id, suara: 'normal', scene: s.i }); EV.push({ t: s.a, type: 'scene', i: s.i, fx: s.fx || [] });
  EV.push({ t: s.v0, type: 'cap', t1: s.v1 + .3, text: s.sub }); });
EV.push({ t: 0, type: 'cover' }, { t: ENDC, type: 'end' });
EV.sort((a, b) => a.t - b.t);
window.DUR = DUR; window.EV = EV; window.render = render;
render(0); window.READY = true;
