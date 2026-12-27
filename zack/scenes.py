import bpy, math, random, json, numpy as np
from mathutils import Vector
import kit
from kit import *
from manusia import Manusia
from alat import Cam, teks, tempel, terang
kit.FOG['k'] = 0
_C = Cam
class Cam(_C):
    def at(s, loc, tgt, f=None): super().at(loc, tgt, (Vector(loc) - Vector(f)).length if f else None)
def lerp(a, b, t): return a + (b - a) * t
def mixv(a, b, t): return tuple(lerp(x, y, t) for x, y in zip(a, b))
def seg(t, a, b): return ease((t - a) / (b - a))
def dunia(c=(.09, .30, .72), k=1.0, sun=4.2, rot=(50, 0, 35), warna=(1, .93, .80)):
    reset(); bg = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (*c, 1); bg.inputs[1].default_value = k
    if sun: d = bpy.data.lights.new('sun', 'SUN'); d.energy = sun; d.color = warna; d.angle = .03; o = link(bpy.data.objects.new('sun', d)); o.rotation_euler = [math.radians(q) for q in rot]
class Bld:
    """kumpulan balok & batang, digabung per material"""
    def __init__(s): s.d = {}
    def _a(s, m, v, f): V, F = s.d.setdefault(m, ([], [])); n = len(V); V += [tuple(q) for q in v]; F += [tuple(i + n for i in q) for q in f]
    def box(s, m, c, z):
        x, y, h = [q / 2 for q in z]; s._a(m, [(c[0] + a, c[1] + b, c[2] + d) for a in (-x, x) for b in (-y, y) for d in (-h, h)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    def bar(s, m, a, b, r, n=8, r2=None):
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); r2 = r if r2 is None else r2
        s._a(m, [p + (u * math.cos(i / n * 6.2832) + w * math.sin(i / n * 6.2832)) * q for p, q in ((a, r), (b, r2)) for i in range(n)], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))])
    def jadi(s, parent=None, bevel=.025):
        for m, (v, f) in s.d.items():
            o = mesh('b', v, f, m, parent, False)
            if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
M = lambda n, c, **k: mat(n, c, **k)
def bahan():
    return dict(merah=M('merah', (.62, .09, .05), rough=.38, coat=.3), kuning=M('kuning', (.85, .47, .04), rough=.4, coat=.2), baja=M('baja', (.20, .23, .26), rough=.35, metal=.8), putih=M('putih', (.75, .73, .68), rough=.5), gelap=M('gelap', (.03, .035, .04), rough=.5), hijau=M('hijau', (.05, .28, .22), rough=.45), kayu=M('kayu', (.30, .17, .08), rough=.8, bump=.2, bscale=14, color2=(.20, .10, .05), nscale=4))
def rig(par, tinggi=9):
    m = bahan(); b = Bld(); b.box(m['merah'], (0, 0, 1.6), (7, 5.4, .5))
    for x in (-3, 3):
        for y in (-2.2, 2.2): b.bar(m['baja'], (x, y, -3), (x, y, 1.6), .2)
    n = 6; h = tinggi; lv = lambda i: (1.85 + i * h / n, lerp(1.4, .42, i / n)); C = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for i in range(n):
        (a, p), (c, q) = lv(i), lv(i + 1)
        for k in range(4):
            u, v = C[k], C[(k + 1) % 4]; b.bar(m['kuning'], (u[0] * p, u[1] * p, a), (u[0] * q, u[1] * q, c), .085); b.bar(m['kuning'], (u[0] * p, u[1] * p, a), (v[0] * q, v[1] * q, c), .045); b.bar(m['kuning'], (u[0] * q, u[1] * q, c), (v[0] * q, v[1] * q, c), .05)
    b.box(m['baja'], (0, 0, 1.95 + h), (1.1, 1.1, .4)); b.box(m['putih'], (-2.4, 1.3, 2.75), (1.8, 1.9, 1.8)); b.box(m['hijau'], (-2.4, 1.3, 3.72), (2, 2.1, .16)); b.box(m['gelap'], (-2.4, .33, 2.9), (.7, .06, .7)); b.box(m['baja'], (2.5, 1.5, 2.3), (1.3, 1.3, .9)); b.bar(m['hijau'], (2.4, -.2, 1.85), (2.4, -.2, 2.9), .38, 16); b.bar(m['merah'], (2.4, .75, 1.85), (2.4, .75, 2.75), .34, 16)
    for z in (2.35, 2.85):
        for q in ((-3.4, -2.6, 3.4, -2.6), (-3.4, 2.6, 3.4, 2.6), (3.4, -2.6, 3.4, 2.6)): b.bar(m['putih'], (q[0], q[1], z), (q[2], q[3], z), .03)
    for x in np.linspace(-3.4, 3.4, 6): b.bar(m['putih'], (x, -2.6, 1.8), (x, -2.6, 2.85), .035)
    b.jadi(par)
def orang(n, par, loc, rz=0, baju=(.04, .22, .32), helm=(.85, .45, .03), lampu=False):
    e = empty('e_' + n, loc, par); m = Manusia('tokoh.blend', n, rz=rz, parent=e, warna={'baju': baju, 'celana': (.05, .07, .12), 'sepatu': (.05, .03, .02)}); m.e = e; h = m.r.data.bones['head']; top = (m.r.matrix_world.inverted() @ m.r.matrix_world @ h.tail_local.to_4d()).z if False else h.tail_local.z; c = h.head_local; k = M('helm%.2f%.2f' % helm[:2], helm, rough=.28, coat=.5)
    V, F = [], []; R = [(1, 0), (.98, .35), (.86, .62), (.6, .85), (.3, .97), (.02, 1)]; N = 24; cy = c.y - .012; cz = top - .085
    for r, z in [(1.28, -.02), (1.27, .03)] + R:
        for i in range(N): a = i / N * 6.2832; V.append((c.x + math.cos(a) * r * .112, cy + math.sin(a) * r * .135 - (.03 if r > 1.1 and math.sin(a) < 0 else 0), cz + z * .135))
    for j in range(len(R) + 1):
        for i in range(N): F.append((j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i))
    m.h = mesh('helm', V, F, k)
    if lampu: m.l = ball((c.x, cy - .145, cz + .05), (.028, .02, .028), M('ltop', (1, 1, .9), emit=(1, .9, .65), power=9), sub=2)
    return m
def pasca(m, t=0):
    m.rambut(t, .1); bpy.context.view_layer.update(); tempel(m, 'head', m.h)
    if hasattr(m, 'l'):
        p = m.r.pose.bones['head']; 
        if not hasattr(m, 'l0'): m.l0 = m.l.matrix_world.copy()
        m.l.matrix_world = m.r.matrix_world @ p.matrix @ p.bone.matrix_local.inverted() @ m.l0
def angkat(m, a=1, b=1, x=-150, sk=-25, sg=0):
    for k, q in (('l', a), ('r', b)): s = 1 if k == 'l' else -1; m.putar('upperarm_' + k, x * q, lerp(m.ln, -24, q) * s); m.putar('lowerarm_' + k, sk * q, 0)
class Bola:
    """banyak bola dalam satu mesh; posisi diperbarui tiap frame"""
    def __init__(s, n, m, par=None, sub=2):
        o = ball((0, 0, 0), (1, 1, 1), None, sub=sub); dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh(); v = np.array([q.co for q in me.vertices]); f = [tuple(p.vertices) for p in me.polygons]; v /= np.abs(v).max(); bpy.data.objects.remove(o); s.v = v; s.n = n; s.o = mesh('bola', np.zeros((n * len(v), 3)), [tuple(i + k * len(v) for i in q) for k in range(n) for q in f], m, par); r = np.random.RandomState(5); s.r = r.rand(n, 6)
    def set(s, C, R): s.o.data.vertices.foreach_set('co', (s.v[None] * np.asarray(R).reshape(-1, 1, 1) + np.asarray(C)[:, None]).ravel().astype('f')); s.o.data.update()
def air(n='air', c=(.03, .30, .36), a=1, r=.07): return M(n, c, rough=r, bump=.12, bscale=3.2, coat=.6, alpha=a)
def busa(): return M('busa', (.72, .86, .90), rough=.45, sss=.1)
GARAM = dict(rough=.75, bump=.45, bscale=5, color2=(.46, .43, .42), nscale=2.2)
def truk(par, loc, rz=0):
    m = bahan(); e = empty('truk', loc, par); e.rotation_euler.z = rz; b = Bld(); b.box(m['merah'], (0, 0, .75), (2.6, 1.3, .55)); b.box(m['kuning'], (.85, 0, 1.4), (.85, 1.2, .85)); b.box(m['gelap'], (1.29, 0, 1.5), (.03, .95, .45)); b.box(m['baja'], (-.45, 0, 1.25), (1.6, 1.35, .5))
    for x in (-.8, .8):
        for y in (-.65, .65): b.bar(m['gelap'], (x, y - .14, .4), (x, y + .14, .4), .4, 20)
    b.jadi(e); return e
def cincin(R, w=.05, warna=(1, .03, .01), p=14): return torus(R, w, M('neon%.1f' % warna[0], warna, emit=warna, power=p), axis='Z')
# ===== set potongan tanah
def potong(org=True):
    dunia(rot=(52, 0, 28)); m = bahan(); L = [(-2.4, -4.6, (.30, .17, .08)), (-4.6, -6.6, (.42, .25, .11)), (-6.6, -8.4, (.24, .17, .13)), (-8.4, -11.2, (.72, .67, .62))]; rs = np.random.RandomState(3)
    for i, (a, b, c) in enumerate(L):
        q = M('lap%d' % i, c, rough=.9, bump=.6, bscale=3, color2=tuple(x * .7 for x in c), nscale=1.4); box((-8.3, 6, (a + b) / 2), (15.8, 12, a - b), q, bevel=.05); box((8.3, 6, (a + b) / 2), (15.8, 12, a - b), q, bevel=.05); box((0, 6.5, (a + b) / 2), (.9, 11, a - b), q, bevel=0)
        for j in range(12): ball((rs.uniform(-15, 15), -.02, rs.uniform(b + .3, a - .3)), (rs.uniform(.1, .28), .12, rs.uniform(.08, .2)), q, sub=2)
    g = M('garam', (.70, .66, .63), **GARAM)
    for x, w in ((-14, 4), (14, 4), (-6.5, 2), (6.5, 2)): box((x, 6, -13.6), (w, 12, 4.8), g, bevel=.08)
    box((0, 11.6, -13.6), (32, .8, 4.8), g, bevel=0); box((0, 6, -17), (32, 12, 2), g, bevel=.05)
    r = M('rumput', (.10, .26, .05), rough=.95, bump=.6, bscale=9, color2=(.06, .17, .03), nscale=2)
    for s in (-1, 1): box((s * 13.6, 6, -.95), (5.2, 12, 2.9), r, bevel=.12); [pohon((s * (12.2 + rs.rand() * 3), 1.5 + i * 2.2, .5), .8 + rs.rand() * .5) for i in range(5)]
    for x in (-3.6, 3.6): light('POINT', (x, 4, -11.8), 260, (1, .72, .38), .2)
    return m
def pohon(p, s=1, par=None):
    b = M('batang', (.16, .09, .05), rough=.9); d = M('daun', (.07, .24, .04), rough=.85, bump=.8, bscale=6, color2=(.04, .14, .03), nscale=3); e = empty('ph', p, par); e.scale = (s, s, s); tube([(0, 0, -.3), (0, 0, 2)], .13, b, e); ball((0, 0, 2.6), (1, 1, .95), d, e, 3); ball((.5, .2, 3.3), (.7, .7, .65), d, e, 3); ball((-.5, -.2, 3.1), (.65, .65, .6), d, e, 3); return e
def danau(top=-.15): o = box((0, 6, 0), (22, 12, 1), air('airp', (.03, .33, .42), .72), bevel=0); o.scale.z = top + 2.4; o.location.z = (top - 2.4) / 2; return o
def s1b(D):
    potong(); w = danau(); rg = empty('rg', (0, 3, 0)); rig(rg); j = tube([(0, .3, -2), (0, .3, -16)], .36, air('jet', (.10, .50, .62), 1, .15)); b = Bola(90, busa()); c = Cam(32)
    def u(t):
        k = t / D; z = lerp(-.15, -1.7, ease(k)); w.scale.z = z + 2.4; w.location.z = (z - 2.4) / 2; h = 14 * seg(t, 0, .5); j.scale.z = 1; R = b.r; q = (t * (.9 + R[:, 0]) + R[:, 1]) % 1; jt = R[:, 2] < .55; a = R[:, 3] * 6.283
        C = np.stack([np.where(jt, np.cos(a) * .4, np.cos(a) * (.4 + q * 3.4)), np.where(jt, .3 - np.abs(np.sin(a)) * .4, 1 + np.sin(a) * (.4 + q * 3)), np.where(jt, -2.4 - q * 13, -15.8 + np.sin(q * 3.14) * 1.3)], 1); b.set(C, (.1 + R[:, 4] * .24) * (1 - .5 * q)); rg.rotation_euler.y = .10 * ease(k)
        c.at((lerp(5, 3.5, k), lerp(-30, -26, k), lerp(-3, -6, k)), (0, 2, lerp(-5.5, -7.5, k)))
    return u
def s3a(D):
    m = potong(); danau(); rg = empty('rg', (0, 3, 0)); rig(rg); tube([(0, -.05, 3), (0, -.05, -4.2)], .13, m['baja']); g = M('hij', (.05, 1, .2), emit=(.05, 1, .2), power=5); e = empty('pn', (-5.6, -.4, 0)); b = Bld(); b.bar(g, (0, 0, -.5), (0, 0, -2.0), .07); b.bar(g, (0, 0, -.6), (0, 0, -.12), .24, 12, 0); b.bar(g, (0, 0, -1.95), (0, 0, -2.42), .24, 12, 0); b.jadi(e, 0); tx = teks('10 FT', 1.25, g, e, (.1, -.1, 1.0)); c = Cam(38)
    def u(t): k = t / D; q = ease(t / .35) * (1 + .12 * math.sin(min(t, .6) * 5)); e.scale = (q, q, q) if q > .02 else (.02,) * 3; c.at((lerp(-9, -5, k), lerp(-17, -14.5, k), lerp(2.6, 1.6, k)), (lerp(-3.2, -2.6, k), 1, .4))
    return u
def s3b(D):
    m = potong(); danau(); rg = empty('rg', (0, 3, 0)); rig(rg); p = tube([(0, -.05, 3), (0, -.05, -8.4)], .13, m['baja']); bt = Bld(); bt.bar(m['kuning'], (0, -.05, -8.3), (0, -.05, -9.1), .32, 10, .03); bt.jadi(None, .02); truk(None, (-3.2, 3, -16), .3); O = [orang('hank', None, (.6, 2.2, -16), .4, lampu=True), orang('ray', None, (2.0, 2.8, -16), -.5, (.5, .10, .04), lampu=True), orang('luis', None, (3.3, 2.2, -16), -.9, lampu=True)]; c = Cam(34); P = []
    def u(t):
        k = seg(t, .1, D * .72); c.at((lerp(3, 1.6, k), lerp(-22, -6.6, k) , lerp(0, -13.6, k)), (lerp(0, .8, k), 2, lerp(-1, -14.2, k)))
        for i, o in enumerate(O): o.diam(t + i); o.kepala(z=22 * math.sin(t * 1.3 + i * 2), x=6); o.putar('upperarm_r', -28 - 12 * math.sin(t * 3 + i), -o.ln); pasca(o, t)
    return u
def s7b(D):
    potong(); w = box((0, 5.8, -15.6), (31.5, 11.4, 1), air('airb', (.03, .28, .36), 1), bevel=0); g = M('hij', (.05, 1, .2), emit=(.05, 1, .2), power=4); b = Bld()
    for x in (-1.0, 1.0): b.bar(g, (x, -.25, -16), (x, -.25, 1.2), .06)
    b.jadi(None, 0); box((0, -.02, -7.6), (1.9, .12, 17), M('lubang', (.015, .015, .02), rough=1), bevel=0); e = empty('kr', (0, -.75, -13)); sangkar(e, .95, .8, 2.2); O = [orang('luis', e, (-.4, 0, .06), .2, lampu=True), orang('carl', e, (.42, .05, .06), -.2, (.5, .10, .04), lampu=True)]; c = Cam(36); light('POINT', (0, -4, -8), 300, (1, .85, .6), .5, e)
    def u(t):
        k = t / D; z = lerp(-14.2, -1.6, ease(k * .92)); e.location.z = z; w.location.z = lerp(-15.9, -13.4, k); c.at((2.4, -8.2, z + 1.5), (.05, 0, z + 1.0))
        for i, o in enumerate(O): o.diam(t + i); o.kepala(x=-16, z=6 * math.sin(t * 2 + i)); o.ekspresi(takut=.5, kaget=.2); pasca(o, t)
    return u
def sangkar(e, x, y, h):
    m = bahan(); b = Bld(); b.box(m['baja'], (0, 0, .03), (2 * x, 2 * y, .08)); b.box(m['kuning'], (0, 0, h), (2 * x, 2 * y, .1))
    for a in (-x, x):
        for q in (-y, y): b.bar(m['kuning'], (a, q, 0), (a, q, h), .045)
    for a in np.linspace(-x, x, 7): b.bar(m['baja'], (a, y, 0), (a, y, h), .018)
    for z in (.5, 1.0): b.bar(m['kuning'], (-x, -y, z), (x, -y, z), .025); b.bar(m['kuning'], (-x, -y, z), (-x, y, z), .025); b.bar(m['kuning'], (x, -y, z), (x, y, z), .025)
    b.bar(m['baja'], (0, 0, h), (0, 0, h + 14), .04); b.jadi(e, .01)
# ===== bor di dasar
def bor(D, macet):
    dunia((.02, .20, .30) if not macet else (.05, .03, .025), 1.0 if not macet else .5, 2.5 if not macet else 0, (25, 0, 40)); m = bahan(); p = empty('bor'); b = Bld(); b.bar(m['baja'], (0, 0, 1.1), (0, 0, 14), .22, 16)
    for i in range(3): a = i * 2.094; b.bar(m['kuning'], (math.cos(a) * .2, math.sin(a) * .2, 1.0), (math.cos(a) * .12, math.sin(a) * .12, 0), .30, 14, .10)
    b.bar(m['kuning'], (0, 0, .85), (0, 0, 1.5), .5, 18, .3); b.jadi(p, .02)
    for i in range(3):
        for j in range(5): a = i * 2.094 + (j - 2) * .28; ball((math.cos(a) * (.42 - .05 * abs(j - 2)), math.sin(a) * (.42 - .05 * abs(j - 2)), .72 - .11 * j), (.055,) * 3, m['putih'], p, 2)
    V, F, N = [], [], 90; rs = np.random.RandomState(2); q = M('dasar', (.40, .27, .14) if not macet else (.55, .48, .43), rough=.92, bump=.7, bscale=6, color2=(.24, .15, .08) if not macet else (.32, .26, .23), nscale=2)
    for i in range(N + 1):
        for j in range(N + 1): x, y = (i / N - .5) * 24, (j / N - .5) * 24; d = math.hypot(x, y); V.append((x, y, .18 * noise1(x * .9, 1) + .15 * noise1(y * 1.1, 2) + .28 * math.exp(-((d - .95) / .35) ** 2) - .75 * math.exp(-(d / .62) ** 4)))
    F = [(i * (N + 1) + j, (i + 1) * (N + 1) + j, (i + 1) * (N + 1) + j + 1, i * (N + 1) + j + 1) for i in range(N) for j in range(N)]; mesh('tanah', V, F, q)
    for i in range(26): a, d = rs.rand() * 6.28, 1.5 + rs.rand() * 5; ball((math.cos(a) * d, math.sin(a) * d, .08), (.1 + rs.rand() * .3, .1 + rs.rand() * .25, .08 + rs.rand() * .2), q, sub=2)
    R = cincin(1.05, .035); de = Bola(110, q); c = Cam(35, fstop=2.8); light('AREA', (3, -4, 5), 420 if not macet else 260, (.7, .95, 1) if not macet else (1, .55, .3), 2.5, target=(0, 0, .5)); light('AREA', (-4, 2, 3), 160, (.3, .7, 1) if not macet else (1, .2, .08), 2, target=(0, 0, .5))
    def u(t):
        k = t / D; z = lerp(1.3, -.35, seg(t, 0, D * .45)) if not macet else -.42; go = 0 if not macet else (1 if t < .45 else 0); p.location = (.03 * math.sin(t * 90) * macet, .03 * math.cos(t * 77) * macet, z); p.rotation_euler.z = t * 11 if not macet else (t * 10 if t < .45 else 4.5 + .06 * math.sin(t * 70)); r = de.r; hit = t - D * .3 if not macet else 1; q = np.clip((t * (1.1 + r[:, 0]) + r[:, 1]) % 1, 0, 1); a = r[:, 3] * 6.283; e = .5 + q * (1 + 1.8 * r[:, 2]); A = 1.0 if (hit > 0 and (not macet or t < .6)) else 0
        de.set(np.stack([np.cos(a) * e, np.sin(a) * e, .05 + np.sin(q * 3.14) * (.4 + r[:, 4] * 1.1)], 1), (.02 + .07 * r[:, 5]) * A + 1e-4); s = (1 + .10 * math.sin(t * 14)) * (seg(t, D * .3, D * .5) if not macet else seg(t, .4, .6)) + .001; R.scale = (s, s, s); R.location.z = .22
        x, y = (.05 * noise1(t * 9, 1), .05 * noise1(t * 9, 2)); c.at((lerp(2.6, 1.7, k) + x, lerp(-4.6, -3.3, k), lerp(.8, 1.15, k) + y), (0, 0, .75), (0, 0, .5))
    return u
s1a = lambda D: bor(D, False); s4a = lambda D: bor(D, True)
# ===== permukaan danau
def permukaan():
    dunia(rot=(48, 0, 50)); box((0, 40, -.5), (240, 240, .4), air('airl', (.03, .27, .36), 1, .1), bevel=0); r = M('rumput', (.10, .26, .05), rough=.95, bump=.6, bscale=2, color2=(.06, .17, .03), nscale=1); box((0, 96, 0), (240, 40, 1.4), r, bevel=.4); rs = np.random.RandomState(4)
    for i in range(34): pohon((-60 + i * 3.6 + rs.rand() * 2, 78 + rs.rand() * 6, .6), 1.8 + rs.rand() * 1.6)
def s2a(D):
    permukaan(); g = empty('g'); rig(g); O = [orang('hank', g, (-1.5, -1.9, 1.85), .5), orang('ray', g, (1.1, -1.9, 1.85), -.4, (.5, .10, .04))]; b = bahan(); pp = tube([(0, 0, 11), (0, 0, -3)], .13, b['baja'], g); c = Cam(26)
    def u(t):
        k = t / D; c.at((lerp(-9, -4.5, k), lerp(-13, -11, k), lerp(.7, 1.5, k)), (0, 0, lerp(5.2, 4.4, k)))
        for i, o in enumerate(O): o.diam(t + i); o.kepala(z=[35, -30][i], x=-6); o.putar('upperarm_r', -55 - 9 * math.sin(t * 5 + i), -o.ln); o.putar('lowerarm_r', -30); pasca(o, t)
    return u
def s2b(D):
    permukaan(); g = empty('g'); rig(g); o = orang('hank', g, (.95, -1.2, 1.85), .15); b = bahan(); pp = empty('p', (0, -.6, 0), g); tube([(0, 0, 11), (0, 0, 1)], .13, b['baja'], pp); bb = Bld(); [bb.box(b['kuning'], (math.cos(a) * .2, math.sin(a) * .2, 3.0), (.16, .16, .3)) for a in (0, 1.57, 3.14, 4.71)]; bb.jadi(pp); c = Cam(48, fstop=3.5)
    def u(t):
        k = t / D; pp.rotation_euler.z = t * 7 * (1 if t < D * .7 else .15); o.diam(t); q = seg(t, D * .55, D * .8); o.kepala(z=-lerp(6, 26, q), x=lerp(2, 12, q)); o.ekspresi(kaget=.4 * q, takut=.35 * q, senyum=.35 * (1 - q)); o.putar('upperarm_r', -40, -o.ln); o.putar('lowerarm_r', -50); pasca(o, t); c.at((lerp(1.6, 1.1, k), lerp(-4.7, -3.9, k), 3.55), (lerp(.55, .7, k), -1.2, 3.35), (.9, -1.3, 3.45))
    return u
def s4b(D):
    permukaan(); g = empty('g', (0, 16, 0)); rig(g); b = bahan(); d = Bld(); [d.box(b['kayu'], (0, -9 + i * .52, -.06), (2.6, .47, .1)) for i in range(42)]; [d.bar(b['kayu'], (s * 1.25, y, -2), (s * 1.25, y, .75), .11) for s in (-1, 1) for y in range(-8, 13, 4)]; d.jadi(None, .02); O = [orang('hank', None, (-.45, 0, 0), 0), orang('ray', None, (.55, 0, 0), 0, (.5, .10, .04))]; f = Bola(70, busa()); c = Cam(28)
    def u(t):
        k = t / D; g.rotation_euler = (.05 * k, .42 * ease(k), 0); g.location.z = -1.6 * ease(k); r = f.r; q = (t * (.8 + r[:, 0]) + r[:, 1]) % 1; a = r[:, 3] * 6.283; f.set(np.stack([2.6 + np.cos(a) * (1 + q * 3), 14 + np.sin(a) * (1 + q * 2.5), -.4 + np.sin(q * 3.14) * 1.4 * r[:, 2]], 1), .08 + .3 * r[:, 4] * (1 - q))
        for i, o in enumerate(O): y = [7.2, 9.0][i] - 4.3 * t; o.e.location.y = y; o.langkah(4.3 * t + i * .8, 1); o.kepala(x=-4, z=[10, -14][i]); o.ekspresi(takut=.8, teriak=.45); pasca(o, t)
        y = 7.2 - 4.3 * t; c.at((.25 + .04 * noise1(t * 8, 1), y - 4.4, 1.25 + .05 * noise1(t * 8, 3)), (.05, y + 3, 2.3))
    return u
# ===== tambang
def tambang():
    dunia((.05, .07, .11), .55, 0); g = M('garam', (.60, .55, .52), **GARAM); box((0, 0, -.25), (30, 30, .5), g, bevel=0); box((0, 0, 7.4), (30, 30, .8), g, bevel=0); box((0, 11, 3.5), (30, 1, 7.5), g, bevel=0)
    for x in (-13, 13): box((x, 0, 3.5), (1, 30, 7.5), g, bevel=0)
    for x, y in ((-6.5, 5), (6.5, 5), (-8.5, -3), (8.5, -3)): box((x, y, 3.5), (3, 3, 7.5), g, bevel=.25)
    for x, y in ((-3.6, 1), (3.6, 1), (0, 7)): light('AREA', (x, y, 6.7), 330, (1, .68, .36), .7, target=(x, y, 0), cam=False); ball((x, y, 6.75), (.14, .14, .14), M('bohlam', (1, .8, .4), emit=(1, .75, .4), power=12), sub=2)
    light('AREA', (0, -9, 4), 260, (.45, .65, 1), 5, target=(0, 2, 2))
def semprot(x, y, top=7.1):
    N, K = 28, 30; V = [(0, 0, 0)] * (N * K); F = [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(K - 1) for i in range(N)]; o = mesh('jet', V, F, air('jet', (.16, .55, .66), 1, .18)); b = Bola(170, busa()); I, J = np.meshgrid(np.arange(N), np.arange(K)); a = I / N * 6.2832
    def u(t, R, zf=0):
        L = top - zf; z = top - J / (K - 1) * L * min(1, max(.02, t / .3)); r = R * (1 + .35 * J / K) * (1 + .13 * np.sin(a * 3 + z * 2.2 + t * 21) + .09 * np.sin(a * 5 - z * 3.1 + t * 33)); o.data.vertices.foreach_set('co', np.stack([x + np.cos(a) * r, y + np.sin(a) * r, z], -1).ravel().astype('f')); o.data.update(); q = b.r; k = (t * (1 + q[:, 0]) + q[:, 1]) % 1; an = q[:, 3] * 6.283; jt = q[:, 2] < .35; e = np.where(jt, R * (1.1 + .5 * k), R + k * (1 + 3.2 * q[:, 4])); on = 1.0 if t > .3 else 0
        b.set(np.stack([x + np.cos(an) * e, y + np.sin(an) * e, np.where(jt, top - k * k * L, zf + np.sin(k * 3.14) * (.5 + 1.7 * q[:, 5]))], 1), (.05 + .24 * q[:, 4]) * (1 - .55 * k) * on + 1e-4)
    return u
def s5a(D):
    tambang(); truk(None, (-4.2, 3.4, 0), .5); s = semprot(.4, 3.2); w = box((0, 0, 0), (28, 24, .1), air('airt', (.04, .30, .36), 1, .06), bevel=0); O = [orang('ray', None, (-1.0, -.7, 0), math.pi - .35, (.5, .10, .04), lampu=True), orang('luis', None, (1.55, -.2, 0), math.pi + .45, lampu=True)]; c = Cam(24)
    def u(t):
        k = t / D; s(max(0, t - .25), .28 + .3 * k); w.location.z = lerp(-.12, .16, k)
        for i, o in enumerate(O): q = seg(t, .35 + i * .12, .75 + i * .12); o.diam(t); o.putar('spine_01', 9 * q); o.kepala(x=-18 * q); angkat(o, q, q * .85, -105, -70); o.e.location.y = [-.7, -.2][i] - .8 * q; pasca(o, t)
        h = .10 * math.exp(-max(0, t - .3) * 2) * (t > .3) + .015; c.at((lerp(1.6, .9, k) + h * math.sin(t * 60), -6.4 + .5 * k, 1.15 + h * math.cos(t * 51)), (.2, 1.5, lerp(3.6, 3.0, k)))
    return u
def s5b(D):
    tambang(); hl = ball((0, 3, 7.05), (1, 1, .35), M('lubang', (.01, .012, .015), rough=1), sub=4); s = semprot(0, 3); R = cincin(1, .045); g = M('garam', (.60, .55, .52), **GARAM); rs = np.random.RandomState(8); B = [(box((0, 0, 0), tuple(.25 + rs.rand(3) * .6), g, bevel=.06), rs.rand(4)) for _ in range(14)]; w = box((0, 0, .3), (28, 24, .1), air('airt', (.04, .30, .36), 1, .06), bevel=0); c = Cam(24)
    def u(t):
        k = t / D; r = lerp(.55, 1.9, ease(k)); hl.scale = (r * 1.12,) * 2 + (1,); s(1 + t, r * .8, .3); q = r * 1.25 + .06 * math.sin(t * 13); R.scale = (q, q, 1); R.location = (0, 3, 6.95)
        for o, z in B: a = z[0] * 6.28; T = (t * .8 + z[1]) % 1; o.location = (math.cos(a) * (r + .3 + T * .5), 3 + math.sin(a) * (r + .3 + T * .5), 6.9 - 6.6 * T * T); o.rotation_euler = (T * 5 * z[2], T * 6, z[3] * 6)
        c.at((lerp(3.2, 2.2, k), lerp(-3.8, -2.6, k), .95), (0, 2.8, 5.0 + .05 * noise1(t * 9)))
    return u
def s7a(D):
    tambang(); w = box((0, 0, 0), (28, 24, .1), air('airt', (.04, .30, .36), 1, .06), bevel=0); e = empty('kr', (0, 3, 0)); sangkar(e, 1.35, .85, 2.35); O = [orang('hank', e, (-.85, .1, .07), .25, lampu=True), orang('luis', e, (0, -.1, .07), 0, (.05, .26, .20), lampu=True), orang('carl', e, (.85, .15, .07), -.25, (.5, .10, .04), lampu=True)]; rn = orang('ray', None, (-1.2, -1.8, 0), math.pi - .3, (.5, .10, .04), lampu=True); light('AREA', (0, .6, 3.2), 120, (1, .85, .6), 1, target=(0, 3, 1.3)); b = Bola(60, busa()); c = Cam(27)
    def u(t):
        k = t / D; w.location.z = lerp(.02, .34, k)
        for i, o in enumerate(O): o.diam(t + i); o.kepala(z=[-14, 0, 14][i] + 5 * math.sin(t * 2 + i), x=4); o.ekspresi(takut=.75, kaget=.25); pasca(o, t)
        q = O[1]; q.putar('upperarm_r', -78, -14); q.putar('lowerarm_r', -12 - 16 * math.sin(t * 9)); pasca(q, t); rn.e.location = (lerp(-1.5, -.55, k), lerp(-.9, 1.2, k), 0); rn.langkah(4.0 * t, .8); pasca(rn, t); r = b.r; j = (t * 1.6 + r[:, 1]) % 1; b.set(np.stack([rn.e.location.x + (r[:, 0] - .5) * (1 + j), rn.e.location.y - .2 + (r[:, 2] - .5) * .9, .2 + np.sin(j * 3.14) * .5 * r[:, 4]], 1), .015 + .045 * r[:, 5]); c.at((lerp(1.3, .5, k), lerp(-2.3, -1.0, k), 1.5), (lerp(0, .05, k), 3, 1.3))
    return u
# ===== pusaran
def pusar():
    dunia(rot=(55, 0, 60)); n, K = 220, 150; rr = .05 + 95 * (np.arange(K) / (K - 1)) ** 2.3; A, R = np.meshgrid(np.arange(n) / n * 2 * np.pi, rr); F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(K - 1) for i in range(n)]; m = M('pusar', (.03, .27, .35), rough=.12, coat=.5); o = mesh('air', np.zeros((n * K, 3)), F, m); at = o.data.color_attributes.new('busa', 'FLOAT_COLOR', 'POINT'); nt = m.node_tree; p = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED'); v = nt.nodes.new('ShaderNodeVertexColor'); v.layer_name = 'busa'
    for l in list(p.inputs['Base Color'].links): nt.links.remove(l)
    nt.links.new(v.outputs[0], p.inputs['Base Color'])
    def fz(d, k): return -9 * k * np.exp(-(d / 5.2) ** 1.4)
    def u(t, k):
        s = np.sin(A * 3 + np.log(R + 1) * 7 + t * 4); f = np.sin(A * 8 + np.log(R + 1) * 13 + t * 5 + np.sin(A * 5)); w = np.clip((s - .72) / .28, 0, 1) * np.exp(-R / 34) + .5 * np.clip((f - .75) / .25, 0, 1) * np.exp(-R / 22); w = np.clip(w, 0, 1); z = fz(R, k) + (.32 * s * np.exp(-R / 14) + .07 * f * np.exp(-R / 30)) * np.minimum(1, R / 2); o.data.vertices.foreach_set('co', np.stack([np.cos(A) * R, np.sin(A) * R, z], -1).ravel().astype('f')); d = np.exp(-(R / 3.2) ** 2) * k; c = np.stack([.03 + .75 * w, .27 + .58 * w, .35 + .53 * w, np.ones_like(w)], -1); c[..., :3] *= (1 - .8 * d)[..., None]; at.data.foreach_set('color', c.ravel().astype('f')); o.data.update()
    return u, fz
def tongkang(i):
    b = bahan(); e = empty('tk'); g = Bld(); g.box(b[['merah', 'baja', 'hijau'][i % 3]], (0, 0, .2), (5, 2.1, .9)); [g.box(b[['kuning', 'putih', 'hijau', 'merah'][(i + j) % 4]], (-1.5 + j * 1.5, 0, .98), (1.25, 1.6, .7)) for j in range(3)]; g.jadi(e, .05); return e
def s6a(D):
    U, fz = pusar(); g = empty('g'); rig(g); T = [tongkang(i) for i in range(5)]; r = M('rumput', (.10, .26, .05), rough=.95, bump=.6, bscale=2, color2=(.06, .17, .03), nscale=1); rs = np.random.RandomState(1); [pohon((math.cos(a) * (40 + rs.rand() * 5), math.sin(a) * (40 + rs.rand() * 5), 0), 2 + rs.rand()) for a in np.linspace(0, 6.2, 46)]; b = Bola(70, busa()); c = Cam(27)
    def u(t):
        k = t / D; q = lerp(.55, 1, ease(k)); U(t, q); s = ease(k); g.location = (lerp(5.6, 3.0, s), 1, float(fz(lerp(5.6, 3.0, s), q)) - 2.6 * s); g.rotation_euler = (.1, -.75 * s - .12, .3)
        for i, o in enumerate(T): a = i * 1.257 + .6 + t * (.62 - .05 * i); d = lerp(10.5 + 1.7 * i, 7.6 + 1.7 * i, k); o.location = (math.cos(a) * d, math.sin(a) * d, float(fz(d, q)) + .15); o.rotation_euler = (.12 * math.sin(t * 3 + i), .1 + .22 * math.exp(-(d - 7) / 3), a + 1.57)
        r = b.r; j = (t * .8 + r[:, 1]) % 1; a = r[:, 3] * 6.283 + t * 2; e = 2 + 3 * r[:, 2]; b.set(np.stack([np.cos(a) * e, np.sin(a) * e, fz(e, q) + j * 1.5], 1), .1 + .25 * r[:, 4] * (1 - j)); x = -.9 + .16 * t; c.at((math.cos(x) * lerp(27, 22, k), math.sin(x) * lerp(27, 22, k), lerp(19, 23, k)), (0, 0, -1))
    return u
def s6b(D):
    U, fz = pusar(); t1, t2 = tongkang(0), tongkang(1); r = M('tebing', (.22, .15, .08), rough=.95, bump=.8, bscale=3, color2=(.10, .20, .05), nscale=1.2); P = []
    for i in range(6): a = 1.15 + i * .2; e = empty('tb'); box((0, 0, 0), (2.7, 2.9, 2.2), r, e, bevel=.25); pohon((0, 0, 1.0), 1.25, e); P.append((e, a, i))
    b = Bola(120, busa()); c = Cam(27)
    def u(t):
        k = t / D; U(t + 3, 1)
        for o, a0, d0, d1 in ((t1, -.35, 6.2, 2.6), (t2, .55, 9, 6.6)): d = lerp(d0, d1, ease(k)); a = a0 + t * .55; o.location = (math.cos(a) * d, math.sin(a) * d, float(fz(d, 1)) + .3); o.rotation_euler = (0, .25 + .85 * ease(k) * (d1 < 4) + .15, a)
        for e, a, i in P: q = seg(t, .15 + .16 * i, 1.6 + .16 * i); d = lerp(10.2, 6.0, q); e.location = (math.cos(a) * d, math.sin(a) * d, float(fz(d, 1)) + .35 - 1.6 * q); e.rotation_euler = (0, .75 * q, a + math.pi); e.rotation_euler = (0, -.8 * q, a)
        z = b.r; j = (t * 1.1 + z[:, 1]) % 1; a = 1.0 + z[:, 3] * 1.4; e = 5.5 + 3 * z[:, 2]; b.set(np.stack([np.cos(a) * e, np.sin(a) * e, fz(e, 1) + np.sin(j * 3.14) * 1.6 * z[:, 5]], 1), .06 + .24 * z[:, 4] * (1 - j)); c.at((lerp(-3.5, -2.2, k), lerp(-14.5, -13, k), lerp(5.6, 6.6, k)), (1.2, 3, lerp(-.6, -1.4, k)))
    return u
def s8(D):
    dunia(rot=(46, 0, -30), sun=4.8); r = M('rumput', (.10, .26, .05), rough=.95, bump=.6, bscale=9, color2=(.06, .17, .03), nscale=2); box((0, 20, -.5), (120, 80, 1), r, bevel=0); b = bahan(); g = Bld()
    for x in (-1.6, 1.6):
        for y in (0, 3): g.bar(b['kuning'], (x * 1.6, 9 + y, 0), (x * .7, 9.8 + y * .5, 9), .14)
    for z in (2.5, 5, 7.5): [g.bar(b['kuning'], (-1.6 * (1.6 - z * .1), 9 + y, z), (1.6 * (1.6 - z * .1), 9 + y, z), .08) for y in (0, 3)]
    g.bar(b['baja'], (-.2, 10.5, 9.2), (.2, 10.5, 9.2), 1.1, 28); g.box(b['merah'], (6, 11, 1.8), (5, 4, 3.6)); g.box(b['putih'], (6, 11, 3.75), (5.4, 4.4, .3)); g.jadi(); [pohon((x, 17 + (x * 7 % 5), 0), 1.7) for x in range(-20, 21, 4)]; O = [orang('hank', None, (-1.12, .4, 0), .2, lampu=True), orang('ray', None, (-.38, -.1, 0), .05, (.5, .10, .04), lampu=True), orang('luis', None, (.40, -.1, 0), -.05, (.05, .26, .20), lampu=True), orang('carl', None, (1.14, .4, 0), -.2, lampu=True)]; c = Cam(33); light('AREA', (0, -6, 4), 380, (1, .95, .85), 4, target=(0, 0, 1.3))
    def u(t):
        k = t / D
        for i, o in enumerate(O): q = seg(t, 1.25 + .1 * i, 1.65 + .1 * i); o.diam(t + i); o.e.location.z = .10 * abs(math.sin(t * 6 + i)) * q; o.kepala(z=[18, -10, 12, -18][i] * (1 - q), x=6 * (1 - q) - 8 * q); angkat(o, q * [1, .0, 1, 1][i], q * [1, 1, 0, 1][i], -158, -18, 6); o.ekspresi(tertawa=.75 * q, senyum=.2 + .5 * q); pasca(o, t)
        c.at((lerp(.4, 0, k), lerp(-5.6, -4.5, ease(k)), 1.3), (0, 0, lerp(1.35, 1.5, k)))
    return u
TOT = 40.0
SHOTS = [('s1a', 0), ('s1b', 1.65), ('s2a', 3.25), ('s2b', 5.7), ('s3a', 7.85), ('s3b', 10.75), ('s4a', 15.8), ('s4b', 17.35), ('s5a', 20.25), ('s5b', 22.75), ('s6a', 25.2), ('s6b', 28.05), ('s7a', 31.05), ('s7b', 33.8), ('s8', 36.55)]
SHOTS = [(n, a, (SHOTS + [('', TOT)])[i + 1][1]) for i, (n, a) in enumerate(SHOTS)]
