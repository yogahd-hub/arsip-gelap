"""Mix "storyboard Flow": narasi (normal/bisik/dalam/radio) + angin + dengung rendah + backsound Arsip Gelap + efek → out/mix.wav"""
import sys, os, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get('LIB') or sys.exit('set LIB')
sys.path.insert(0, LIB)
import numpy as np, soundfile as sf, soxr
from scipy.ndimage import uniform_filter1d
from core.audio.sfx import SR, bp, lp, hp, add, limit, compress
from core.audio import sampler as S

rng = np.random.default_rng(11)
E = json.load(open(os.path.join(HERE, 'events.json'))); DUR = E['dur']; EV = E['ev']; N = int(DUR * SR) + SR
SB = json.load(open(os.path.join(HERE, 'storyboard.json')))
ev = lambda ty: [e for e in EV if e['type'] == ty]
tt = np.arange(N) / SR
nz = lambda n: rng.standard_normal(n); sec = lambda d: int(round(d * SR))
nrm = lambda v: v / (np.abs(v).max() + 1e-9)
def bus(): return np.zeros((N, 2))
def put(b, v, t, g=1., pan=0.):
    if v.ndim == 2:
        i = sec(t); j = min(N, i + len(v))
        if i < N and j > i: b[i:j] += v[:j - i] * g
    else: add(b, v.astype(np.float64), t, g, pan)
def env_ar(n, a, r):
    e = np.ones(n); na = min(n, sec(a)); e[:na] = np.linspace(0, 1, na); nr = min(n, sec(r)); e[n - nr:] *= np.exp(-np.linspace(0, 5, nr)); return e

def voice(i):
    y, sr = sf.read(os.path.join(HERE, 'voices', i + '.wav')); y = y.mean(1) if y.ndim > 1 else y
    return soxr.resample(y, sr, SR)
def proc(v, kind):
    v = nrm(v)
    if kind == 'bisik':
        envl = uniform_filter1d(np.abs(v), sec(.02)); v = hp(v, 180) * .7 + bp(nz(len(v)), 2000, 7000) * envl * .8
    elif kind == 'dalam':
        st = np.stack([v, v], 1); wet = S.room(np.pad(st, ((0, sec(1.5)), (0, 0))).astype(np.float32), size=.45, mix=1., damp=.6)
        v = np.pad(v, (0, sec(1.5))) + .3 * wet[:, 0]; v = v + .5 * lp(v, 220)
    elif kind == 'radio':
        v = np.tanh(3 * bp(v, 350, 3000, 3)) + bp(nz(len(v)), 1500, 5000) * .03
    v = compress(nrm(hp(v, 60)), .25, 3.)
    return nrm(v)
vo = bus(); act = np.zeros(N)
for e in ev('line'):
    y = proc(voice(e['id']), e['suara']); put(vo, y, e['t'], .62); a = sec(e['t']); act[a:a + len(y)] = 1
duck = 1 - .55 * np.clip(uniform_filter1d(act, sec(.3)) * 1.3, 0, 1)

# angin bergelombang
w = lp(nz(N), 500) * (.6 + .4 * np.sin(2 * np.pi * .07 * tt) ** 2) + bp(nz(N), 900, 2400) * .25 * (.5 + .5 * np.sin(2 * np.pi * .11 * tt + 1) ** 4)
wind = nrm(w) * .05
snowy = np.zeros(N)
for e in ev('scene'):
    if 'snow' in e['fx'] or 'fog' in e['fx']: snowy[sec(e['t']):] = 1
    else: snowy[sec(e['t']):] = .25
snowy = uniform_filter1d(snowy, sec(.6)); wind *= snowy
# dengung rendah
br = np.cumsum(nz(N)); br = hp(br - uniform_filter1d(br, SR), 25)
drone = nrm(lp(br, 110)) * .06 * np.clip(tt / 6, 0, 1)
# backsound milik Arsip Gelap (musik/default.mp3), mulai detik ke-5, di bawah narasi
mus = np.zeros((N, 2)); mp = os.path.normpath(os.path.join(HERE, SB.get('musik', '')))
if os.path.exists(mp):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout
    m = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64); m = m / (np.abs(m).max() + 1e-9)
    t0 = SB.get('musik_mulai', 5); a = sec(t0); n = min(N - a, len(m)); mus[a:a + n] = m[:n] * .2
    mus[a:a + sec(2)] *= np.linspace(0, 1, sec(2))[:, None]
mus *= duck[:, None]

fx = bus()
def boom():
    n = sec(1.6); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (48 * np.exp(-t * 1.5) + 30) * t) * np.exp(-t / .5) + lp(nz(n), 180) * np.exp(-t / .2) * .6
def whoosh(d=.7):
    n = sec(d); t = np.arange(n) / SR; f = np.linspace(400, 2600, n)
    return sum(bp(nz(n), fc * .8, fc * 1.2) for fc in (600, 1400)) * np.sin(np.pi * t / d) ** 2
for e in ev('hit'): put(fx, nrm(boom()), e['t'], .55); put(fx, nrm(whoosh(.5)), e['t'] - .4, .15)
for e in ev('scene'):
    if e['i'] > 0: put(fx, nrm(whoosh()), e['t'] - .35, .07, rng.uniform(-.4, .4))
for e in ev('geiger'):
    n = sec(.006); put(fx, hp(nz(n), 2500) * np.exp(-np.arange(n) / SR / .0012), e['t'], .25)
c = [e for e in ev('cover')]
if c: put(fx, nrm(boom()), .05, .45)
end = ev('end')[0]['t']; n = sec(1.8); t = np.arange(n) / SR
put(fx, nrm(np.sin(2 * np.pi * 55 * t) * np.exp(-t / .6)), end, .4)

mix = vo + np.stack([wind, np.roll(wind, 211)], 1) + np.stack([drone, drone], 1) + mus + fx
fade = np.clip((DUR - tt) / 1.2, 0, 1); mix *= fade[:, None]
mix = limit(mix * .9, .9)
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
sf.write(os.path.join(HERE, 'out', 'mix.wav'), mix.astype(np.float32), SR)
print('mix.wav ok', mix.shape)
