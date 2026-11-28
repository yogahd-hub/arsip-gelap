"""Mix: semua suara yang "terekam di kaset" → out/mix.wav (48 kHz stereo). Tanpa musik latar (sesuai gaya).
Dengung TL 100 Hz / desis kaset / langkah di tegel / kain / klik AF / servo zoom / tink balast / suara operator dekat mik /
suara pemanggil (jauh bergema, lalu dekat & kering) / napas, tahan napas / SUNYI digital / bip baterai / kaset berhenti.
Semua waktu dari events.json (window.EV halaman), sumber yang sama dengan gambar."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get('LIB') or sys.exit('set LIB ke folder library Lemo-Opuscar')
sys.path.insert(0, LIB)
import numpy as np, soundfile as sf, soxr
from scipy.ndimage import uniform_filter1d
from core.audio.sfx import SR, bp, lp, hp, add, limit, compress
from core.audio import sampler as S

rng = np.random.default_rng(23)
E = json.load(open(os.path.join(HERE, 'events.json'))); DUR = E['dur']; EV = E['ev']; N = int(DUR * SR) + SR
ev = lambda ty: [e for e in EV if e['type'] == ty]
one = lambda ty: ev(ty)[0]
tt = np.arange(N) / SR
def nz(n): return rng.standard_normal(n)
def sec(d): return int(round(d * SR))
def env_ar(n, a, r):
    x = np.ones(n); na = min(n, sec(a)); x[:na] = np.linspace(0, 1, na)
    nr = min(n, sec(r)); x[n - nr:] *= np.exp(-np.linspace(0, 5, nr)); return x
def fade(n, fi=.01, fo=.01):
    x = np.ones(n); a, b = min(n, sec(fi)), min(n, sec(fo)); x[:a] = np.linspace(0, 1, a); x[n - b:] *= np.linspace(1, 0, b); return x
def bus(): return np.zeros((N, 2))
def put(b, x, t, g=1., pan=0.):
    if x.ndim == 2:
        i = sec(t); j = min(N, i + len(x))
        if i < N and j > i: b[i:j] += x[:j - i] * g
    else: add(b, x.astype(np.float64), t, g, pan)
def nrm(x): return x / (np.abs(x).max() + 1e-9)

TREC0 = one('recOn')['t'] + .25; TOFF = one('recOff')['t']; TEND = one('end')['t']
HUSH = one('hush'); HOLD = one('hold')
FL = [e['t'] + .03 for e in ev('flick')]
DIE = [e['t'] for e in ev('die')]
def glight(t):
    g = np.ones_like(t)
    for i, f in enumerate(FL):
        off = (t > f - .03) & (t < f + .1 + i * .02); g[off] = .025
        rec = (t >= f + .1 + i * .02) & (t < f + .2); g[rec] = np.minimum(g[rec], .55 + .45 * np.clip((t[rec] - f - .1) / .1, 0, 1))
    return g
G = glight(tt)
alive = ((tt > TREC0) & (tt < TOFF)).astype(float)
h0, h1 = HUSH['t'], HUSH['t'] + HUSH['d']

# ———— Suara ————
def load_voice(i):
    y, sr = sf.read(os.path.join(HERE, 'voices', i + '.wav'))
    if y.ndim > 1: y = y.mean(1)
    return soxr.resample(y, sr, SR)
def murmur(x, g_air=.35):
    """Operator: dekat mik — bass kedekatan + lapisan napas mengikuti selubung suara + kompresi"""
    x = nrm(x); envl = uniform_filter1d(np.abs(x), sec(.03))
    air = bp(nz(len(x)), 1400, 6000, 2) * envl * .9
    y = hp(x * .8 + lp(x, 260) * .9 + air * g_air, 70)
    return nrm(compress(nrm(y), .25, 3.0))
def far(x):
    """Pemanggil di ujung koridor: tipis, jauh, gema lorong panjang"""
    y = lp(bp(nrm(x), 250, 3200, 2), 2400)
    st = np.stack([y, y], 1); pad = sec(3.5)
    wet = S.room(np.pad(st, ((0, pad), (0, 0))).astype(np.float32), size=.85, mix=1.0, damp=.7)
    return np.pad(st, ((0, pad), (0, 0))) * .25 + wet * .9
def near(x):
    """Pemanggil tepat di belakang: kering, dekat, berdesis"""
    x = nrm(x); envl = uniform_filter1d(np.abs(x), sec(.02))
    y = hp(x * .55 + bp(nz(len(x)), 2500, 7500, 2) * envl * .7, 120)
    return nrm(compress(y, .3, 2.5))

os.makedirs(os.path.join(HERE, 'voices_fx'), exist_ok=True)
vo = bus()
for e in ev('line'):
    i, t, who = e['id'], e['t'], e['who']; x = load_voice(i)
    if who == 'ME': y = murmur(x); put(vo, y, t, .55, -.04)
    elif who == 'WH': y = murmur(x, .7); put(vo, y, t, .36, -.04)
    elif who == 'FAR': y2 = far(x); y2 = y2 / (np.abs(y2).max() + 1e-9); put(vo, y2, t, .2); y = y2[:, 0]
    else: y = near(x); put(vo, y, t, .3, -.55)
    sf.write(os.path.join(HERE, 'voices_fx', i + '.wav'), np.asarray(y, np.float32), SR)

# ———— Dengung TL 100 Hz + balast ————
wob = 1 + .004 * np.sin(2 * np.pi * .13 * tt) + .002 * np.sin(2 * np.pi * .71 * tt)
ph = 2 * np.pi * 100 * np.cumsum(wob) / SR
hum = sum(a * np.sin(k * ph + k * 1.3) for k, a in [(1, 1.), (2, .55), (3, .42), (4, .22), (5, .16), (7, .06)])
buzz = bp(np.sign(np.sin(ph)) * .3 + nz(N) * .05, 900, 3200, 2) * .5
whine = np.sin(2 * np.pi * 8700 * tt + .3 * np.sin(2 * np.pi * .2 * tt)) * .05
# setelah lampu ujung padam, dengung sedikit lebih tipis; setelah sunyi kembali serentak sedikit lebih keras
lvl = np.interp(tt, [0, DIE[0], DIE[-1] + .2, h1, h1 + .05, h1 + 3, DUR + 1], [1, 1, .85, .85, 1.25, 1.0, 1.0])
hum_bed = (hum * .1 + buzz * .05 + whine * .22) * G * lvl
for k in range(8):
    t0 = rng.uniform(3, 24); d = rng.uniform(.4, 1.1); n = sec(d)
    z = bp(nz(n), 1800, 4200, 2) * (rng.random(n // 480 + 1).repeat(480)[:n] > .5) * env_ar(n, .05, .2)
    a = sec(t0); hum_bed[a:a + n] += z * .016
hum_bed *= alive
hb = np.stack([hum_bed, np.roll(hum_bed, 37)], 1)

hiss = hp(nz(N), 3500, 2) * .006 * alive
hs = np.stack([hiss, np.roll(hiss, 91)], 1)

# ———— Dengung rendah: pita brown noise yang naik pelan sebelum sunyi ————
br_ = np.cumsum(nz(N)); br_ = hp(br_ - uniform_filter1d(br_, SR), 25)
drone = lp(br_, 140) * np.interp(tt, [0, 22, 24.4, h0 - .01, h0, DUR + 1], [0, 0, .0, 1, 0, 0])
drone += lp(br_, 120) * np.interp(tt, [h1, h1 + 2, TOFF, TOFF + .1, DUR + 1], [.5, .6, .8, 0, 0])
drone = drone / (np.abs(drone).max() + 1e-9) * .05 * alive
dr = np.stack([drone, np.roll(drone, 113)], 1)

# ———— Foley ————
fx = bus()
for e in ev('step'):   # sepatu pantofel di tegel: ketuk keras + decit karet sesekali
    n = sec(.16); t = np.arange(n) / SR; v = e['v'] * rng.uniform(.8, 1.1)
    tap = hp(nz(n), 1200) * np.exp(-t / .008) * .9 + np.sin(2 * np.pi * rng.uniform(95, 130) * t) * np.exp(-t / .03) * .6
    if rng.random() < .25:
        f = rng.uniform(1700, 2300); sq = np.sin(2 * np.pi * np.cumsum(f + 300 * t / t[-1]) / SR) * np.exp(-np.maximum(t - .03, 0) / .04) * (t > .03) * .25
        tap = tap + sq
    put(fx, tap * v, e['t'], .22, rng.uniform(-.12, .12))
for e in ev('rustle'):
    d = rng.uniform(.35, .6); n = sec(d)
    x = bp(nz(n), 1500, 6500, 2) * env_ar(n, d * .3, d * .5) * (.5 + .5 * np.abs(uniform_filter1d(nz(n), 300)) * 8)
    put(fx, x * e['v'], e['t'], .07, rng.uniform(-.3, .3))
def clack(n=.08):
    k = sec(n); t = np.arange(k) / SR
    return hp(nz(k), 1500) * np.exp(-t / .006) + np.sin(2 * np.pi * 180 * t) * np.exp(-t / .02) * .8
def motor(d, f0, f1):
    k = sec(d); t = np.arange(k) / SR; f = np.linspace(f0, f1, k); p = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(p) + .4 * np.sin(2 * p) + .2 * np.sin(3 * p)) * env_ar(k, .05, d * .6) * .3 + bp(nz(k), 800, 3000) * .05 * env_ar(k, .05, d * .6)
r0 = one('recOn')['t']; put(fx, clack(), r0, .18); put(fx, motor(.9, 90, 230), r0 + .05, .12)
put(fx, clack(), TOFF, .2); put(fx, motor(1.1, 230, 40), TOFF + .03, .16)   # baterai habis: motor kaset melambat lalu berhenti
for e in ev('zoom'):
    k = sec(e['d']); t = np.arange(k) / SR; p = 2 * np.pi * np.cumsum(1350 + 60 * np.sin(2 * np.pi * 11 * t)) / SR
    x = (np.sin(p) + .15 * np.sign(np.sin(p))) * fade(k, .06, .1) + bp(nz(k), 2000, 5000) * .15 * fade(k, .06, .1)
    put(fx, bp(x, 700, 5000), e['t'], .03)
for e in ev('af'):
    for j in range(rng.integers(3, 6)):
        k = sec(.012); c = hp(nz(k), 3000) * np.exp(-np.arange(k) / SR / .002); put(fx, c, e['t'] + j * rng.uniform(.04, .09), .08)
def tink(g):
    k = sec(.14); t = np.arange(k) / SR
    a = (np.sin(2 * np.pi * 3150 * t) + .6 * np.sin(2 * np.pi * 4720 * t)) * np.exp(-t / .03)
    z = bp(np.sign(np.sin(2 * np.pi * 100 * t)) + nz(k) * .3, 1500, 4000) * np.exp(-t / .04)
    return (a * .15 + z * .3) * g
for i, f in enumerate(FL):
    put(fx, tink(.5), f - .03, .22); put(fx, tink(.8), f + .1 + i * .02, .22)
for k, d in enumerate(DIE):   # lampu ujung padam: "tok" relai jauh + tink, makin dekat
    t = np.arange(sec(.25)) / SR
    thunk = lp(nz(len(t)), 300) * np.exp(-t / .03) + np.sin(2 * np.pi * 70 * t) * np.exp(-t / .05)
    put(fx, S.room(np.stack([thunk, thunk], 1).astype(np.float32), size=.7, mix=.6)[:len(t)], d, .12 + .05 * k)
    put(fx, tink(.5 + .2 * k), d + .02, .12)
for e in ev('batlow'):   # bip baterai lemah
    for j in range(3):
        k = sec(.07); t = np.arange(k) / SR; b = np.sin(2 * np.pi * 3800 * t) * fade(k, .004, .01)
        put(fx, b, e['t'] + j * .16, .05)

# ———— Napas dekat mik ————
br = bus()
def breath(tin, d_in, d_out, g):
    n1, n2 = sec(d_in), sec(d_out)
    a = bp(nz(n1), 900, 2800, 2) * np.sin(np.linspace(0, np.pi, n1)) ** 1.5
    b = bp(nz(n2), 400, 1900, 2) * np.sin(np.linspace(0, np.pi, n2)) ** 2 * .7
    put(br, a, tin, g); put(br, b, tin + d_in + .08, g)
hold0, hold1 = HOLD['t'], HOLD['t'] + HOLD['d']
talk = [(e['t'] - .5, e['t'] + 2.8) for e in ev('line') if e['who'] in ('ME', 'WH')]
t = 1.2
while t < TOFF - .4:
    if h0 - .3 < t < h1: t = h1 + .05; continue                 # sunyi: tidak ada apa pun
    if hold0 - .4 < t < hold1:                                   # tahan napas → satu hembusan panjang
        t = hold1 + .05; breath(t, .12, 1.4, .05); t += 1.8; continue
    if t < FL[0]: per, g = 3.8, .018
    elif t < 24.5: per, g = 2.6, .026
    else: per, g = 1.7, .04
    if not any(a < t < b for a, b in talk): breath(t, per * .3, per * .38, g * 1.5)
    t += per * rng.uniform(.92, 1.08)

# ———— Master ————
mix = hb * .9 + hs + dr + fx + br + vo
# SUNYI: nol digital, termasuk ekor gema
mix[(tt >= h0) & (tt < h1)] = 0
mix[tt > TOFF + .9] = 0
mix = limit(mix * .9, .9)
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
sf.write(os.path.join(HERE, 'out', 'mix.wav'), mix.astype(np.float32), SR)
print('mix.wav', mix.shape, 'peak', float(np.abs(mix).max()))
