// Kaset 02 · Celah Dyatlov — film uji gaya Liminal Found Footage, vertikal 1080×1920
// three.js (720×540, 4:3) → GTAO + depth of field (autofocus berburu) + bloom → shader VHS → bingkai 4:3 di layar 9:16
import * as THREE from 'three';
import { makePost } from '/core/three/post.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { clamp, seg, ss, lerp, hash, vnoise, env } from '/core/lib.js';
import { DUR, T, LINES, POS, YAW, PITCH, CAMH, FOV, FOCUS, APER, FEAR, HOLD, clock, battery } from './story.js';
import { buildWorld, buildProps, updateLights, U, FIG_Z } from './world.js';
import { makeLegs, makeThing } from './figures.js';
import { VHS } from './vhs.js';
import { drawOSD, text as osdText, width as osdW } from './osd.js';
import { buildCaps, drawCaps } from './subs.js';

const Q = new URLSearchParams(location.search);
const NOSUB = Q.has('nosub');
for (const f of ["700 30px 'IBM Plex Sans Condensed'", "600 30px 'IBM Plex Sans Condensed'", "400 30px 'IBM Plex Sans'", "600 30px 'IBM Plex Sans'", "700 30px 'IBM Plex Sans'", "600 30px 'IBM Plex Mono'", "500 30px 'IBM Plex Mono'"]) await document.fonts.load(f);

const W = innerWidth || 1080, H = innerHeight || 1920, SW = 720, SH = 540, BOX_TOP = 520, BOX_H = W * .75;
const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H);
renderer.toneMapping = THREE.NeutralToneMapping; renderer.toneMappingExposure = 0.85;
document.getElementById('stage').appendChild(renderer.domElement);
const ov = document.getElementById('ov'); ov.width = W; ov.height = H; const ox = ov.getContext('2d');
const scene = new THREE.Scene(); scene.background = new THREE.Color(0, 0, 0);
const camera = new THREE.PerspectiveCamera(40, 4 / 3, .03, 160); camera.rotation.order = 'YXZ';
const post = makePost(renderer, scene, camera, SW, SH, { ssaa: 1, ao: true, aoRadius: .55, aoThickness: 1.2, aoScale: 1.6, aoAmt: .75 });
post.bloom.strength = .55; post.bloom.radius = .55; post.bloom.threshold = 1.1;
post.vig.uniforms.amt.value = 0; post.vig.uniforms.contrast.value = 0; post.vig.uniforms.sat.value = 1;
post.dof.maxCoc = 14;
const osdCv = document.createElement('canvas'); osdCv.width = SW; osdCv.height = SH;
const osdTex = new THREE.CanvasTexture(osdCv); osdTex.minFilter = osdTex.magFilter = THREE.LinearFilter; osdTex.generateMipmaps = false;
const vhs = new ShaderPass(VHS);
vhs.uniforms.tOSD.value = osdTex; vhs.uniforms.res.value = [W, H]; vhs.uniforms.src.value = [SW, SH]; vhs.uniforms.boxTop.value = BOX_TOP;
post.composer.addPass(vhs);

buildWorld(scene);
buildProps(scene);
const legs = makeLegs(scene);
const thing = makeThing(scene); thing.position.set(0.25, 0, FIG_Z); thing.visible = false;

const fetchJ = async (p, d) => { try { const r = await fetch(p); return r.ok ? await r.json() : d; } catch { return d; } };
const DURS = await fetchJ('voices/dur.json', {});
const CAPS = buildCaps(DURS);

// —— Langkah: fase dari jarak tempuh (satu langkah per 0,72 m) ——
const DT = 1 / 240, NS = Math.ceil(DUR / DT) + 2, DIST = new Float32Array(NS);
for (let k = 1; k < NS; k++) { const a = POS((k - 1) * DT), b = POS(k * DT); DIST[k] = DIST[k - 1] + Math.hypot(b[0] - a[0], b[1] - a[1]); }
const distAt = t => { const f = clamp(t / DT, 0, NS - 1.001), i = Math.floor(f); return lerp(DIST[i], DIST[i + 1], f - i); };
const speedAt = t => (distAt(t + .15) - distAt(t - .15)) / .3;
const STRIDE = .72;

// —— Cahaya global: tiga kedipan ——
function gLight(t) {
  let g = 1;
  T.flick.forEach((f, i) => {
    if (t > f - .03 && t < f + .1 + i * .02) g = .025;
    else if (t >= f + .1 + i * .02 && t < f + .2) g = Math.min(g, .55 + .45 * seg(t, f + .1, f + .2));
  });
  return g;
}
// Lampu ujung koridor padam satu per satu (yang terjauh dulu), mendekati kamera
const DIE = [[-43.8, T.dieSeq[0]], [-41.4, T.dieSeq[1]], [-39.0, T.dieSeq[2]]];
function lightExtra(L, t) {
  if (Math.abs(L.x) < .5) for (const [z, td] of DIE) if (Math.abs(L.z - z) < .5 && t > td) return t < td + .06 ? 1.6 : 0;
  return 1;
}
function darkMem(t) { let s = 0, w = 0; for (let k = 0; k < 40; k++) { const d = k * .03, e = Math.exp(-d / .45); s += (1 - gLight(t - d)) * e; w += e; } return s / w; }

// —— Kamera tangan ——
const nz = (t, f, s) => vnoise(t * f + s * 17.3) - .5;
function camPose(t) {
  const [x, z] = POS(t); let yaw = YAW(t), pitch = PITCH(t), roll = 0;
  const sp = speedAt(t), amp = clamp(sp / 1.25), ph = distAt(t) / STRIDE * Math.PI, fear = FEAR(t);
  const hold = 1 - env(t, T.hold[0] - .12, T.hold[1] + .3, .1, .35);
  let y = 1.56 + CAMH(t);
  y += .032 * amp * (Math.abs(Math.sin(ph)) - .6);
  const sway = .018 * amp * Math.sin(ph), br = Math.sin(t * Math.PI * 2 * .27);
  pitch += (nz(t, 1.1, 1) * .016 + nz(t, 3.7, 2) * .005 * (1 + 2 * fear) + nz(t, 9.5, 3) * .0022 * fear + br * .006) * hold;
  yaw += (nz(t, .9, 4) * .018 + nz(t, 3.3, 5) * .005 * (1 + 2 * fear) + .011 * amp * Math.sin(ph)) * hold;
  roll = (nz(t, .6, 6) * .035 + .014 * amp * Math.sin(ph) + nz(t, 7, 7) * .003 * fear) * hold + .01;
  y += br * .006 * hold;
  const down = clamp(-pitch - .4, 0, 1);
  const rx = Math.cos(yaw), rz = -Math.sin(yaw), fx = -Math.sin(yaw), fz = -Math.cos(yaw), reach = down * .22;
  return { x: x + rx * sway * hold + fx * reach, y: y - down * .16, z: z + rz * sway * hold + fz * reach, yaw, pitch, roll, amp, ph, bx: x, bz: z };
}

const TOPLBL = ['ARSIP GELAP', 'KASET 02  ·  REKONSTRUKSI FIKSI'];
function render(t) {
  const tv = Math.min(t, T.recOff + .02);
  const cp = camPose(tv);
  camera.position.set(cp.x, cp.y, cp.z); camera.rotation.set(cp.pitch, cp.yaw, cp.roll);
  const hf = FOV(tv) * Math.PI / 180; camera.fov = 2 * Math.atan(Math.tan(hf / 2) / (4 / 3)) * 180 / Math.PI; camera.updateProjectionMatrix();
  camera.updateMatrixWorld();
  legs.pose({ x: cp.bx, z: cp.bz, yaw: cp.yaw, phase: cp.ph, amp: cp.amp, stance: .02 });
  thing.visible = tv >= T.figOn[0] && tv < T.figOn[1];
  if (thing.visible) { thing.pose(.55 * ss(seg(tv, 25.9, 26.8)), tv * Math.PI * 2 / 4.2, .32); thing.rotation.y = Math.atan2(cp.x - thing.position.x, cp.z - thing.position.z); }
  const g = gLight(tv);
  updateLights(tv, g, lightExtra);
  U.uExitI.value = .5 * (0.96 + .04 * Math.sin(tv * 90)) * (g > .5 ? 1 : .6);
  U.uFogG.value = .35 + .65 * g;
  scene.background.copy(U.uFogCol.value).multiplyScalar(U.uFogG.value * .15);
  post.dof.focus = FOCUS(tv); post.dof.aper = APER(tv);
  const u = vhs.uniforms, dm = darkMem(tv), f = Math.floor(t * 30);
  u.frame.value = f;
  const awb = ss(seg(t, T.rollIn, T.rollIn + 1.8));
  u.tint.value = [lerp(.8, 1.0, awb), lerp(.92, 1.02, awb), lerp(1.4, .94, awb) * (1 + .04 * Math.sin(t * .31))];
  u.expo.value = (1 + .45 * dm) * (0.97 + .03 * Math.sin(t * .47));
  const zoomed = seg(FOV(tv), 52, 20);
  u.gain.value = .032 + .08 * dm + .025 * zoomed + .012 * FEAR(tv);
  let track = 0, roll = 0;
  if (t < T.rollIn + .5) { const k = 1 - seg(t, T.rollIn, T.rollIn + .5); track = k; roll = k * k * .4; }
  if (t > T.recOff - .5 && t < T.recOff) track = Math.max(track, .25 * seg(t, T.recOff - .5, T.recOff));   // baterai sekarat: gambar goyah
  if (t > T.recOff) track = Math.max(track, seg(t, T.recOff, T.recOff + .15));
  u.track.value = track; u.roll.value = roll;
  u.off.value = t < T.rollIn ? 1 : t > T.recOff + .22 ? 1 : 0;
  drawOSD(osdCv, {
    hide: t < T.rollIn || t > T.recOff + .22, t, rec: t >= T.rollIn && t < T.recOff,
    clock: clock(t), date: 'FEB.02.1997', bat: battery(t), batBlink: t >= T.batBlink,
    title: t >= T.title[0] && t < T.title[1] ? ['BERKAS 01', 'DYATLOV'] : null, titleN: Math.floor((t - T.title[0]) * 14),
  });
  osdTex.needsUpdate = true;
  U.uTime.value = t;
  post.composer.render();
  ox.clearRect(0, 0, W, H);
  // Label arsip di bidang hitam atas
  if (t < T.endCard[0]) {
    const a = ss(seg(t, .2, 1.0));
    ox.globalAlpha = a; ox.textAlign = 'center'; ox.textBaseline = 'middle';
    ox.font = "600 40px 'IBM Plex Mono'"; ox.fillStyle = '#d8d6cc'; ox.fillText(TOPLBL[0], W / 2, 390);
    ox.font = "500 28px 'IBM Plex Mono'"; ox.fillStyle = '#8f8c80'; ox.fillText(TOPLBL[1], W / 2, 444);
    ox.globalAlpha = 1; ox.textAlign = 'left';
  }
  if (!NOSUB) drawCaps(ox, CAPS, t, W);
  if (t >= T.endCard[0]) endCard(t);
}
function endCard(t) {
  const a = ss(seg(t, T.endCard[0], T.endCard[0] + .6));
  ox.globalAlpha = a; ox.fillStyle = '#000'; ox.fillRect(0, 0, W, H);
  const s1 = 9, l1 = 'CELAH DYATLOV'; osdText(ox, l1, (W - osdW(l1, s1)) / 2, 700, s1, '#ecece4', false);
  const s2 = 4, l2 = 'ARSIP GELAP  KASET 02'; osdText(ox, l2, (W - osdW(l2, s2)) / 2, 840, s2, '#b9b39a', false);
  ox.textAlign = 'center'; ox.textBaseline = 'middle';
  ox.font = "600 40px 'IBM Plex Mono'"; ox.fillStyle = '#e2ded0';
  ox.fillText('2020: kejaksaan Rusia', W / 2, 990); ox.fillText('menyimpulkan longsoran salju.', W / 2, 1046);
  ox.fillStyle = '#ffb21a'; ox.fillText('Tidak semua orang percaya.', W / 2, 1130);
  ox.font = "500 28px 'IBM Plex Mono'"; ox.fillStyle = '#8f8b7c';
  ox.fillText('Kisah nyata 1959. Rekaman ini rekonstruksi fiksi.', W / 2, 1250);
  ox.textAlign = 'left'; ox.globalAlpha = 1;
}
window.TEXTS = t => {
  const out = [];
  if (t >= T.title[0] + .8 && t < T.title[1]) out.push({ id: 'title', text: 'BERKAS 01 DYATLOV', x0: 0, y0: 520, x1: W, y1: 1330, pass: true });
  if (t >= T.endCard[0] + .6) out.push({ id: 'end', text: 'CELAH DYATLOV ARSIP GELAP KASET 02 2020: kejaksaan Rusia menyimpulkan longsoran salju. Tidak semua orang percaya.', x0: 60, y0: 680, x1: W - 60, y1: 1160 });
  return out;
};

// —— Event suara & takarir → events.json ——
const EV = [];
LINES.forEach(l => EV.push({ t: l.t, type: 'line', id: l.id, who: l.who }));
T.flick.forEach(f => EV.push({ t: f - .03, type: 'flick' }));
T.dieSeq.forEach(d => EV.push({ t: d, type: 'die' }));
{ let last = 0; for (let t = 0; t < T.recOff; t += 1 / 120) { const n = Math.floor(distAt(t) / STRIDE); if (n > last) { last = n; EV.push({ t, type: 'step', v: clamp(speedAt(t) / 1.3, .4, 1.1) }); } } }
EV.push({ t: T.rollIn - .25, type: 'recOn' }, { t: T.recOff, type: 'recOff' });
EV.push({ t: T.hush[0], type: 'hush', d: T.hush[1] - T.hush[0] }, { t: T.hold[0], type: 'hold', d: T.hold[1] - T.hold[0] });
EV.push({ t: T.zoom[0], type: 'zoom', d: T.zoom[1] - T.zoom[0] }, { t: T.unzoom[0], type: 'zoom', d: T.unzoom[1] - T.unzoom[0] });
for (const a of [0.8, 7.6, 17.4, 25.4, 25.9, 27.4, 30.0]) EV.push({ t: a, type: 'af' });
EV.push({ t: T.batBlink, type: 'batlow' }, { t: T.endCard[0], type: 'end' });
for (const [t, v] of [[T.door[0], .6], [T.door[1], .5], [16.3, .7], [T.rise[0], .7], [T.lookDown[0], 1.0], [T.hold[1] + .1, .5]]) EV.push({ t, type: 'rustle', v });
CAPS.forEach(c => EV.push({ t: c.t0, type: 'cap', t1: c.t1, text: c.rows.join(' ') }));
EV.sort((a, b) => a.t - b.t);

window.DUR = DUR; window.EV = EV; window.render = render; window.CAPS = CAPS;
render(0);
window.READY = true;
