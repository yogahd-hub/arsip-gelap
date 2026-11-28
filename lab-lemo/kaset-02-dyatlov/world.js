// Ruang: koridor arsip bawah tanah lurus (x ∈ [-1.5, 1.5], ke utara = -z) + dua lorong samping gelap; pencahayaan ratusan lampu TL dari satu DataTexture
// Teknik pencahayaan/kabut diadaptasi dari demo Liminal Found Footage (Lemo-Opuscar, MIT)
import * as THREE from 'three';
import { mulberry, hash } from '/core/lib.js';
import * as TX from './tex.js';

export const H = 3.0;                 // plafon sekolah lebih tinggi
export const LX = 2.4, LZ = 2.4, LOX = 0.0, LOZ = 1.2;
const WT = 0.16, LN = 128, LOFF = 64;
export const CW = 1.5;                // setengah lebar koridor

// —— Denah ——
export const WALLS = [];
const wx = (z, x0, x1) => WALLS.push({ a: 'x', c: z, s0: Math.min(x0, x1), s1: Math.max(x0, x1) });
const wz = (x, z0, z1) => WALLS.push({ a: 'z', c: x, s0: Math.min(z0, z1), s1: Math.max(z0, z1) });
// Lorong samping: barat di z ∈ [-27.4, -25.0], timur di z ∈ [-40.6, -38.2]
export const SIDE_W = { z0: -27.4, z1: -25.0 }, SIDE_E = { z0: -40.6, z1: -38.2 };
wz(-CW, 4, SIDE_W.z1); wz(-CW, SIDE_W.z0, -140);
wz(CW, 4, SIDE_E.z1); wz(CW, SIDE_E.z0, -140);
wx(4, -CW, CW);
wx(SIDE_W.z1, -CW, -14); wx(SIDE_W.z0, -CW, -14); wz(-14, SIDE_W.z0, SIDE_W.z1);
wx(SIDE_E.z1, CW, 14); wx(SIDE_E.z0, CW, 14); wz(14, SIDE_E.z0, SIDE_E.z1);
const inCorr = (x, z) => (Math.abs(x) < CW && z < 4 && z > -140) || (x < -CW && x > -14 && z > SIDE_W.z0 && z < SIDE_W.z1) || (x > CW && x < 14 && z > SIDE_E.z0 && z < SIDE_E.z1);

// —— Lampu ——
export const lightData = new Float32Array(LN * LN * 4);
export const lightTex = new THREE.DataTexture(lightData, LN, LN, THREE.RGBAFormat, THREE.FloatType);
lightTex.magFilter = lightTex.minFilter = THREE.NearestFilter;
export const LIGHTS = [];
export const FIG_Z = -50;
{
  const R = mulberry(97);
  for (let i = -LOFF; i < LOFF; i++) for (let j = -LOFF; j < LOFF; j++) {
    const x = LX * i + LOX, z = LZ * j + LOZ;
    if (!inCorr(x, z) || Math.abs(x) > 13 || z > 3) continue;
    const r = R(), warm = (R() - .5) * 0.14, green = 0.02 + R() * 0.08;
    let kind = r < 0.04 ? 'dead' : r < 0.07 ? 'flicker' : 'ok';
    if (Math.abs(x) > CW) kind = Math.abs(x) > 6 ? 'dead' : (r < .5 ? 'dim' : 'dead');   // lorong samping: hampir gelap
    if (Math.abs(x) < .5 && z > -36 && kind !== 'ok') kind = 'ok';                         // rute dijamin terang
    if (Math.abs(x) < .5 && z <= -44 && z > -56) kind = 'dead';                            // ujung koridor: di sanalah ia berdiri
    if (Math.abs(x) < .5 && z <= -56 && z > -70) kind = 'back';                            // redup di belakangnya: sosok terbaca sebagai lubang di cahaya
    if (Math.abs(x) < .5 && z <= -70) kind = 'dim';
    const base = kind === 'dead' ? 0 : kind === 'back' ? 0.45 + R() * 0.06 : kind === 'dim' ? 0.1 + R() * 0.08 : 0.85 + R() * 0.3;
    LIGHTS.push({ i, j, x, z, base, col: [1 + warm, 1 + green, 0.86 - warm * 0.6], kind, ph: R() * 100 });
  }
}
export function updateLights(t, g = 1, extra = null) {
  lightData.fill(0);
  for (const L of LIGHTS) {
    let k = L.base;
    if (L.kind === 'flicker') {
      const s = Math.floor(t * 24 + L.ph), h1 = hash(s * 1.7 + L.ph), h2 = hash(Math.floor(t * 1.3 + L.ph));
      k *= h2 < 0.35 ? (h1 < 0.5 ? 0.15 : 0.9) : 1.0;
    }
    if (extra) k *= extra(L, t);
    const o = ((L.j + LOFF) * LN + (L.i + LOFF)) * 4;
    lightData[o] = L.col[0] * k * g; lightData[o + 1] = L.col[1] * k * g; lightData[o + 2] = L.col[2] * k * g; lightData[o + 3] = 1;
  }
  lightTex.needsUpdate = true;
}

// —— Shader ——
export const SIGN = { x: -CW + .3, y: 2.55, z: -30 };
export const U = {
  uLights: { value: lightTex }, uAmb: { value: 0.16 }, uI: { value: 2.4 },
  uExitPos: { value: new THREE.Vector3(SIGN.x, SIGN.y - .15, SIGN.z) }, uExitI: { value: 0.0 },
  uFogCol: { value: new THREE.Color(0.11, 0.13, 0.14) }, uFogD: { value: 0.03 }, uFogG: { value: 1 },
  uTime: { value: 0 },
};
const VS = `
varying vec3 vW; varying vec3 vN; varying vec2 vUv;
void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); vUv = uv;
  gl_Position = projectionMatrix * viewMatrix * w; }`;
const COMMON = `
uniform sampler2D uLights; uniform float uAmb, uI, uExitI, uFogD, uFogG, uTime; uniform vec3 uExitPos, uFogCol;
varying vec3 vW; varying vec3 vN; varying vec2 vUv;
float h21(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
  return mix(mix(h21(i), h21(i+vec2(1,0)), f.x), mix(h21(i+vec2(0,1)), h21(i+vec2(1,1)), f.x), f.y); }
float fbm(vec2 p){ float a = .5, s = 0.; for (int k = 0; k < 5; k++){ s += a * vn(p); p = p * 2.03 + 17.1; a *= .5; } return s; }
void lightAt(vec3 P, vec3 N, vec3 V, float shin, out vec3 dif, out vec3 spc, out vec3 amb){
  dif = vec3(0); spc = vec3(0); amb = vec3(0);
  float gi = floor((P.x - ${LOX.toFixed(2)}) / ${LX.toFixed(2)} + .5), gj = floor((P.z - ${LOZ.toFixed(2)}) / ${LZ.toFixed(2)} + .5);
  for (int di = -2; di <= 2; di++) for (int dj = -2; dj <= 2; dj++) {
    float i = gi + float(di), j = gj + float(dj);
    vec4 L = texture2D(uLights, (vec2(i, j) + ${LOFF}.5) / ${LN}.);
    if (L.a < .5) continue;
    vec3 lp = vec3(i * ${LX.toFixed(2)} + ${LOX.toFixed(2)}, ${(H - 0.02).toFixed(2)}, j * ${LZ.toFixed(2)} + ${LOZ.toFixed(2)});
    vec3 d = lp - P; float d2 = dot(d, d); vec3 l = d * inversesqrt(d2);
    float emit = .3 + .7 * max(l.y, 0.);
    float ndl = max(dot(N, l), 0.);
    dif += L.rgb * ndl * emit / (d2 + .3);
    if (shin > 0.) { vec3 hv = normalize(l + V); spc += L.rgb * pow(max(dot(N, hv), 0.), shin) * emit / (d2 + .3); }
    vec2 dh = d.xz; amb += L.rgb / (dot(dh, dh) + 3.);
  }
  dif *= uI; spc *= uI; amb *= uAmb;
  if (uExitI > 0.) { vec3 d = uExitPos - P; float d2 = dot(d, d); vec3 l = d * inversesqrt(d2);
    dif += vec3(1., .55, .08) * uExitI * (max(dot(N, l), 0.) * .9 + .05) / (d2 + .15); }
}
vec3 fog(vec3 c, vec3 P){ float d = length(P - cameraPosition); float f = 1. - exp(-d * uFogD); return mix(c, uFogCol * uFogG, f); }
vec3 fogA(vec3 c, vec3 P, vec3 a){ float d = length(P - cameraPosition); float f = 1. - exp(-d * uFogD);
  float k = clamp(dot(a, vec3(.333)) / (.2 * uAmb / .16), .12, 1.25); return mix(c, uFogCol * uFogG * k, f); }
`;
function mat(frag, extraU = {}) { return new THREE.ShaderMaterial({ uniforms: { ...U, ...extraU }, vertexShader: VS, fragmentShader: COMMON + frag }); }

// Dinding cat dua warna khas sekolah: lambri hijau tua di bawah, hijau pucat di atas, lis gelap, bekas gesekan & noda
const WALL_FS = `
void main(){
  vec3 N = normalize(vN); vec3 V = normalize(cameraPosition - vW);
  float u = abs(N.x) > .5 ? vW.z * sign(N.x) : -vW.x * sign(N.z);
  vec3 up = vec3(.66, .71, .72), lo = vec3(.36, .42, .45), trim = vec3(.2, .23, .25);
  vec3 alb = vW.y < 1.05 ? lo : up;
  if (abs(vW.y - 1.075) < .03) alb = trim;
  alb *= .94 + .1 * fbm(vec2(u * .6, vW.y * .8) + 3.);                         // cat tidak rata
  alb *= mix(vec3(1.), vec3(.86, .84, .66), smoothstep(.58, .8, fbm(vec2(u * .9, vW.y * 1.2) + 9.)) * .6);   // noda kuning
  float sc = smoothstep(.7, .82, fbm(vec2(u * 4., vW.y * 9.) + 21.)) * step(vW.y, 1.0) * step(.35, vW.y);
  alb *= 1. - .22 * sc;                                                         // gesekan sepatu/tas di lambri
  float wet = .08 + .25 * fbm(vec2(u * .5, 7.)), wm = smoothstep(.5, .66, fbm(vec2(u * .21, 5.)));
  alb *= mix(vec3(1.), vec3(.7, .66, .5), smoothstep(wet + .04, wet - .05, vW.y) * wm * .6);   // rembesan di kaki dinding
  alb *= mix(vec3(1.), vec3(.82, .8, .62), smoothstep(${(H - 0.4).toFixed(2)}, ${H.toFixed(2)}, vW.y) * .55);
  float chip = smoothstep(.9, .93, vn(vec2(u * 6., vW.y * 6.) + 40.)) * step(1.15, vW.y);
  alb = mix(alb, vec3(.86, .84, .78), chip * .7);                               // cat mengelupas, plester terlihat
  if (vW.y < .12) alb = vec3(.15, .17, .18);                                     // plint
  vec3 d, s, a; lightAt(vW + N * .02, N, V, vW.y < 1.05 ? 18. : 0., d, s, a);
  vec3 c = alb * (d + a) + s * (vW.y < 1.05 ? .03 : 0.);
  gl_FragColor = vec4(fogA(c, vW, a), 1.);
}`;
// Lantai tegel 30 cm: warna krem-cokelat, nat gelap, bintik teraso, mengilap (memantulkan lampu)
const FLOOR_FS = `
void main(){
  vec3 N = vec3(0, 1, 0); vec3 V = normalize(cameraPosition - vW);
  vec2 q = vW.xz / .3; vec2 tile = floor(q), f = fract(q);
  vec3 alb = vec3(.66, .6, .49) * (.9 + .16 * h21(tile));
  alb *= .9 + .16 * vn(vW.xz * 22.) ;
  float sp = step(.82, h21(floor(vW.xz * 140.))); alb = mix(alb, vec3(.3, .28, .24), sp * .35);
  float sp2 = step(.9, h21(floor(vW.xz * 90.) + 7.)); alb = mix(alb, vec3(.86, .83, .76), sp2 * .3);
  float g = min(min(f.x, 1. - f.x), min(f.y, 1. - f.y));
  alb *= mix(.45, 1., smoothstep(.0, .025, g));
  float dirt = smoothstep(.55, .8, fbm(vW.xz * .7 + 2.)); alb *= 1. - .18 * dirt;
  alb *= 1. - .25 * smoothstep(1.1, 1.5, abs(vW.x)) * step(abs(vW.x), 1.6);    // lebih kotor dekat dinding
  vec3 d, s, a; lightAt(vW, N, V, 60., d, s, a);
  float shine = (1. - dirt * .7) * smoothstep(.0, .03, g);
  vec3 c = alb * (d + a * .7) + s * .07 * shine;
  gl_FragColor = vec4(fogA(c, vW, a), 1.);
}`;
const CEIL_FS = `
uniform sampler2D map;
void main(){
  vec3 N = vec3(0, -1, 0); vec3 V = normalize(cameraPosition - vW);
  vec2 q = vec2((vW.x + .3) / 1.2, (vW.z - .6) / 1.2);
  vec3 alb = texture2D(map, q).rgb;
  vec2 tile = floor(vec2((vW.x + .3) / .6, (vW.z - .6) / 1.2));
  float hs = h21(tile); alb *= .95 + .08 * hs;
  vec2 f0 = fract(vec2((vW.x + .3) / .6, (vW.z - .6) / 1.2));
  if (hs > .9) { vec2 f = f0 - .5; f.x *= .5; float r = length(f + (vec2(h21(tile + 3.), h21(tile + 5.)) - .5) * .3);
    alb *= mix(vec3(1.), vec3(.74, .6, .38), smoothstep(.22, .17, r) * .8); }     // noda bocor atap
  bool missing = h21(tile + 71.) > .993 && f0.x > .03 && f0.x < .97 && f0.y > .015 && f0.y < .985;
  vec3 d, s, a; lightAt(vW - vec3(0, .05, 0), N, V, 0., d, s, a);
  vec3 c = alb * (d * .55 + a * 1.05);
  if (missing) c = vec3(.01);
  gl_FragColor = vec4(fogA(c, vW, a), 1.);
}`;
const TROF_FS = `
uniform sampler2D map; uniform float uEmit;
void main(){
  vec2 cell = vec2(floor((vW.x - ${LOX.toFixed(2)}) / ${LX.toFixed(2)} + .5), floor((vW.z - ${LOZ.toFixed(2)}) / ${LZ.toFixed(2)} + .5));
  vec4 L = texture2D(uLights, (cell + ${LOFF}.5) / ${LN}.);
  vec3 tx = texture2D(map, vUv).rgb;
  float glow = smoothstep(.75, .95, dot(tx, vec3(.33)));
  vec3 c = mix(tx * .25 * (L.rgb * .3 + .05), tx * L.rgb * uEmit, glow);
  gl_FragColor = vec4(fog(c, vW), 1.);
}`;
const PAINT_FS = `
uniform sampler2D map; uniform vec3 color; uniform float useMap, shin, spec, emit;
void main(){
  vec3 N = normalize(vN); if (!gl_FrontFacing) N = -N; vec3 V = normalize(cameraPosition - vW);
  vec3 alb = color; if (useMap > .5) alb *= texture2D(map, vUv).rgb;
  vec3 d, s, a; lightAt(vW + N * .02, N, V, shin, d, s, a);
  vec3 c = alb * (d + a) + s * spec + alb * emit;
  gl_FragColor = vec4(fogA(c, vW, a), 1.);
}`;
const SIL_FS = `
uniform sampler2D map;
void main(){
  vec4 tx = texture2D(map, vUv); if (tx.a < .5) discard;
  vec3 N = normalize(vN); vec3 V = normalize(cameraPosition - vW);
  vec3 d, s, a; lightAt(vW + N * .05, N, V, 0., d, s, a);
  vec3 c = vec3(.012, .011, .009) * (d + a);
  gl_FragColor = vec4(fogA(c, vW, a), 1.);
}`;
export function silhouetteMat(map) { const m = mat(SIL_FS, { map: { value: map } }); m.side = THREE.DoubleSide; return m; }
export function paint(o = {}) {
  return mat(PAINT_FS, {
    map: { value: o.map || null }, color: { value: new THREE.Color(o.color ?? '#ffffff') }, useMap: { value: o.map ? 1 : 0 },
    shin: { value: o.shin ?? 0 }, spec: { value: o.spec ?? 0 }, emit: { value: o.emit ?? 0 },
  });
}

function boxInto(pos, nor, uv, x0, y0, z0, x1, y1, z1) {
  const g = new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0); g.translate((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
  const ni = g.toNonIndexed();
  pos.push(...ni.attributes.position.array); nor.push(...ni.attributes.normal.array); uv.push(...ni.attributes.uv.array);
}
function merged(pos, nor, uv) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  return g;
}

export function buildWorld(scene) {
  const T = { ceil: TX.ceiling(), trof: TX.troffer() };
  const P = [], N = [], UV = [];
  for (const w of WALLS) {
    if (w.a === 'x') boxInto(P, N, UV, w.s0, 0, w.c - WT / 2, w.s1, H, w.c + WT / 2);
    else boxInto(P, N, UV, w.c - WT / 2, 0, w.s0, w.c + WT / 2, H, w.s1);
  }
  // Ambang di atas mulut lorong samping
  boxInto(P, N, UV, -CW - WT / 2, 2.4, SIDE_W.z0, -CW + WT / 2, H, SIDE_W.z1);
  boxInto(P, N, UV, CW - WT / 2, 2.4, SIDE_E.z0, CW + WT / 2, H, SIDE_E.z1);
  scene.add(new THREE.Mesh(merged(P, N, UV), mat(WALL_FS)));
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(240, 240), mat(FLOOR_FS));
  floor.rotation.x = -Math.PI / 2; floor.position.set(0, 0, -40); scene.add(floor);
  const ceil = new THREE.Mesh(new THREE.PlaneGeometry(240, 240), mat(CEIL_FS, { map: { value: T.ceil } }));
  ceil.rotation.x = Math.PI / 2; ceil.position.set(0, H, -40); scene.add(ceil);
  const tp = [], tn = [], tu = [];
  for (const L of LIGHTS) {
    const x0 = L.x - .3, x1 = L.x + .3, z0 = L.z - .6, z1 = L.z + .6, y = H - .004;
    tp.push(x0, y, z0, x1, y, z0, x1, y, z1, x0, y, z0, x1, y, z1, x0, y, z1);
    for (let k = 0; k < 6; k++) tn.push(0, -1, 0);
    tu.push(0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1);
  }
  const trofMat = mat(TROF_FS, { map: { value: T.trof }, uEmit: { value: 5.0 } });
  scene.add(new THREE.Mesh(merged(tp, tn, tu), trofMat));
  return { trofMat };
}

// Pintu kelas (dinding timur), jendela gelap (dinding barat), kertas tata tertib, tanda PINTU DARURAT
export const DOORS = [{ z: -8, label: 'BERKAS 1959', lock: true }, { z: -19, label: 'BERKAS 1960' }, { z: -31, label: 'BERKAS 1961' }, { z: -46, label: 'BERKAS 1962' }, { z: -58, label: 'BERKAS 1963' }, { z: -70, label: 'BERKAS 1964' }];
export const NOTICE = { z: -16 };
export function buildProps(scene) {
  const out = {};
  const wood = paint({ color: '#5d6566', shin: 50, spec: .12 }), frameM = paint({ color: '#3d3024', shin: 20, spec: .04 });
  const metal = paint({ color: '#8d8a80', shin: 80, spec: .5 }), glassD = paint({ color: '#07090a', shin: 120, spec: .7 });
  DOORS.forEach((d, k) => {
    const g = new THREE.Group(); g.position.set(CW - WT / 2 - .002, 0, d.z); g.rotation.y = -Math.PI / 2;   // menghadap -x (ke koridor)
    const leaf = new THREE.Mesh(new THREE.BoxGeometry(.9, 2.1, .04), wood); leaf.position.set(0, 1.05, .0);
    const win = new THREE.Mesh(new THREE.PlaneGeometry(.36, .5), glassD); win.position.set(0, 1.62, .021);
    const fl = new THREE.Mesh(new THREE.BoxGeometry(.08, 2.18, .07), frameM); fl.position.set(-.49, 1.09, 0);
    const fr = fl.clone(); fr.position.x = .49;
    const ft = new THREE.Mesh(new THREE.BoxGeometry(1.06, .08, .07), frameM); ft.position.set(0, 2.18, 0);
    const knob = new THREE.Mesh(new THREE.SphereGeometry(.03, 12, 8), metal); knob.position.set(.34, 1.0, .05);
    const sign = new THREE.Mesh(new THREE.PlaneGeometry(.5, .156), paint({ map: TX.classSign(d.label, 3 + k) })); sign.position.set(0, 2.42, .01);
    g.add(leaf, win, fl, fr, ft, knob, sign);
    if (d.lock) {   // gembok + grendel
      const hasp = new THREE.Mesh(new THREE.BoxGeometry(.16, .035, .02), metal); hasp.position.set(.3, 1.18, .035);
      const body = new THREE.Mesh(new THREE.BoxGeometry(.06, .07, .025), paint({ color: '#9a7a2e', shin: 70, spec: .45 })); body.position.set(.36, 1.12, .05);
      const shack = new THREE.Mesh(new THREE.TorusGeometry(.02, .005, 6, 16, Math.PI), metal); shack.position.set(.36, 1.155, .05);
      g.add(hasp, body, shack);
    }
    scene.add(g);
  });
  // Jendela nako gelap di dinding barat: di luar tidak ada apa-apa
  for (let z = -2; z > -90; z -= 4.8) {
    if (Math.abs(z - NOTICE.z) < 1.6 || (z < SIDE_W.z1 + .8 && z > SIDE_W.z0 - .8) || Math.abs(z - (-30)) < 1) continue;
    const g = new THREE.Group(); g.position.set(-CW + WT / 2 + .003, 0, z); g.rotation.y = Math.PI / 2;
    const pane = new THREE.Mesh(new THREE.PlaneGeometry(1.6, .95), glassD); pane.position.set(0, 1.75, 0);
    g.add(pane);
    for (let s = 0; s < 7; s++) { const bl = new THREE.Mesh(new THREE.BoxGeometry(1.6, .012, .01), metal); bl.position.set(0, 1.3 + s * .15, .01); g.add(bl); }
    const fr = new THREE.Mesh(new THREE.BoxGeometry(1.7, .05, .03), frameM); fr.position.set(0, 1.25, .01); g.add(fr);
    const fr2 = fr.clone(); fr2.position.y = 2.25; g.add(fr2);
    scene.add(g);
  }
  // Kertas tata tertib di papan triplek (dinding barat)
  {
    const g = new THREE.Group(); g.position.set(-CW + WT / 2, 0, NOTICE.z); g.rotation.y = Math.PI / 2;
    const board = new THREE.Mesh(new THREE.BoxGeometry(.8, .64, .02), paint({ color: '#8a6a44' })); board.position.set(0, 1.42, .01);
    const sheet = new THREE.Mesh(new THREE.PlaneGeometry(.34, .46), paint({ map: TX.notice() })); sheet.position.set(.04, 1.42, .022); sheet.rotation.z = -.012;
    const memo = new THREE.Mesh(new THREE.PlaneGeometry(.13, .1), paint({ color: '#e7dfa0' })); memo.position.set(-.27, 1.6, .021); memo.rotation.z = .07;
    g.add(board, sheet, memo);
    for (const [px, py] of [[-.12, 1.64], [.2, 1.64], [-.27, 1.645]]) { const pin = new THREE.Mesh(new THREE.SphereGeometry(.009, 8, 6), paint({ color: '#2b5fb3', shin: 40, spec: .3 })); pin.position.set(px, py, .03); g.add(pin); }
    scene.add(g);
  }
  // Tanda PINTU DARURAT: menjorok dari dinding barat, dua muka (utara & selatan)
  {
    const g = new THREE.Group(); g.position.set(SIGN.x, SIGN.y, SIGN.z);
    const box = new THREE.Mesh(new THREE.BoxGeometry(.56, .2, .07), paint({ color: '#d9d4c4' }));
    const st = TX.exitSign();
    for (const s of [1, -1]) { const face = new THREE.Mesh(new THREE.PlaneGeometry(.52, .18), paint({ map: st, color: '#ffffff', emit: 6 })); face.position.z = s * .0355; face.rotation.y = s > 0 ? 0 : Math.PI; g.add(face); }
    const arm = new THREE.Mesh(new THREE.BoxGeometry(.04, .3, .04), metal); arm.position.set(-.26, .22, 0);
    g.add(box, arm); scene.add(g); out.sign = g;
  }
  return out;
}
