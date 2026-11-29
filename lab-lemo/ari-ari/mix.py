"""Mix gaya tradisi: narasi bersih + musik gamelan lembut buatan kode (slendro, bonang + gong + pad) + suasana malam/pagi → out/mix.wav"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get('LIB') or sys.exit('set LIB')
sys.path.insert(0, LIB)
import numpy as np, soundfile as sf, soxr
from scipy.ndimage import uniform_filter1d
from core.audio.sfx import SR, bp, lp, hp, add, limit, compress

rng = np.random.default_rng(7)
E = json.load(open(os.path.join(HERE, 'events.json'))); DUR = E['dur']; EV = E['ev']; N = int(DUR * SR) + SR
ev = lambda ty: [e for e in EV if e['type'] == ty]
tt = np.arange(N) / SR
nz = lambda n: rng.standard_normal(n); sec = lambda d: int(round(d * SR))
nrm = lambda v: v / (np.abs(v).max() + 1e-9)
def put(b, v, t, g=1., pan=0.):
    add(b, v.astype(np.float64), t, g, pan)

# narasi
vo = np.zeros((N, 2)); act = np.zeros(N)
for e in ev('line'):
    y, sr = sf.read(os.path.join(HERE, 'voices', e['id'] + '.wav')); y = y.mean(1) if y.ndim > 1 else y
    y = nrm(compress(nrm(hp(soxr.resample(y, sr, SR), 70)), .3, 2.5)); put(vo, y, e['t'], .7); a = sec(e['t']); act[a:a + len(y)] = 1
duck = 1 - .45 * np.clip(uniform_filter1d(act, sec(.4)) * 1.3, 0, 1)

# gamelan lembut (laras slendro kira-kira), tempo pelan
base = 220.0; sl = [1, 1.1487, 1.3195, 1.5157, 1.7411, 2]
def bonang(f, d=2.4):
    n = sec(d); t = np.arange(n) / SR
    v = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (d * k)) for r, a, k in ((1, 1, .35), (2.76, .35, .12), (5.4, .12, .05)))
    return v * np.minimum(1, t / .004)
def gong(f=55, d=7):
    n = sec(d); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 2.01 * t) * np.exp(-t / 1.5)) * np.exp(-t / 2.6) * (1 + .3 * np.sin(2 * np.pi * 3.2 * t)) * np.minimum(1, t / .02)
mus = np.zeros((N, 2)); beat = 60 / 52; t = 1.0; k = 0
pat = [0, 2, 3, 2, 4, 3, 2, 0, 1, 2, 4, 5, 4, 2, 3, 2]
while t < DUR - 2:
    i = pat[k % len(pat)]; put(mus, nrm(bonang(base * sl[i])), t, .16, rng.uniform(-.4, .4))
    if k % 2 == 1: put(mus, nrm(bonang(base * 2 * sl[pat[(k + 3) % len(pat)]], 1.6)), t + beat / 2, .06, rng.uniform(-.6, .6))
    if k % 16 == 0: put(mus, nrm(gong()), t, .3)
    t += beat; k += 1
pad = sum(np.sin(2 * np.pi * base / 2 * r * tt + p) for r, p in ((1, 0), (1.3195, 1), (1.5157, 2)))
pad = lp(pad * (.6 + .4 * np.sin(2 * np.pi * .05 * tt)), 900)
mus += np.stack([pad, np.roll(pad, 300)], 1) * .025
mus *= np.clip(tt / 2.5, 0, 1)[:, None] * duck[:, None]

# suasana: jangkrik untuk scene malam
night = np.zeros(N)
for e in ev('scene'):
    night[sec(e['t']):] = 1 if ('fireflies' in e['fx'] or 'mist' in e['fx']) else 0
night = uniform_filter1d(night, sec(.8))
chirp = bp(nz(N), 4200, 5200) * (np.sin(2 * np.pi * 28 * tt) > .3) * (np.sin(2 * np.pi * .9 * tt) > -.2)
amb = nrm(chirp) * .035 * night + nrm(lp(nz(N), 300)) * .012

# transisi: desir halus
fx = np.zeros((N, 2))
for e in ev('scene'):
    if e['i'] > 0:
        n = sec(.8); tw = np.arange(n) / SR; put(fx, bp(nz(n), 800, 3000) * np.sin(np.pi * tw / .8) ** 2, e['t'] - .4, .02, rng.uniform(-.3, .3))
end = ev('end')[0]['t']; put(fx, nrm(gong(49, 6)), end, .35)

mix = vo + mus + np.stack([amb, np.roll(amb, 157)], 1) + fx
fade = np.clip((DUR - tt) / 1.5, 0, 1); mix *= fade[:, None]
mix = limit(mix * .9, .9)
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
sf.write(os.path.join(HERE, 'out', 'mix.wav'), mix.astype(np.float32), SR)
print('mix.wav ok', mix.shape)
