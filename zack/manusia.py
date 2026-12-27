"""Memakai tokoh dari tokoh.blend: bahan, pose, jalan/lari, ekspresi, rambut helai yang tidak menembus badan. Tidak butuh MPFB."""
import bpy, math, json, random
import numpy as np
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree
from kit import mat
KAIN = [(.55, .54, .50), (.03, .03, .035), (.05, .08, .16), (.28, .05, .05), (.08, .13, .08), (.34, .24, .10), (.30, .32, .34), (.10, .20, .24), (.26, .12, .20), (.42, .34, .22)]
CELANA = [(.025, .035, .065), (.025, .025, .03), (.16, .13, .09), (.09, .10, .11), (.06, .045, .03)]
class Manusia:
    """m = Manusia('tokoh.blend', 'emma', loc, rz, warna={'baju': (r,g,b)}, pola={'baju': ('kotak', (r,g,b), .06)}). Tanpa putaran menghadap -Y."""
    def __init__(s, berkas, nama, loc=(0, 0, 0), rz=0, warna=None, pola=None, parent=None, rambut=1.0):
        with bpy.data.libraries.load(berkas) as (a, b): b.objects = [o for o in a.objects if o == nama or o.startswith(nama + '.')]
        s.n = nama; s.r = next(o for o in b.objects if o.type == 'ARMATURE'); s.m = json.loads(s.r['meta']); g = random.Random(nama); s.o = {}
        W = {'baju': g.choice(KAIN), 'celana': g.choice(CELANA), 'bawahan': g.choice(KAIN), 'topi': g.choice(KAIN), 'kerudung': g.choice(KAIN), 'sepatu': g.choice([(.02, .02, .022), (.45, .44, .42), (.10, .05, .025)]), 'sol': (.40, .39, .36), 'tali': (.05, .03, .02), 'kacamata': (.015, .012, .012), 'kancing': (.5, .48, .42)}; W.update(warna or {})
        if {'gaun', 'gamis'} & set(s.m['pakai']) and 'bawahan' not in (warna or {}): W['bawahan'] = W['baju']
        W.setdefault('kerah', W['baju']); W.setdefault('lidah', W['topi']); W.setdefault('laras', W['sepatu']); pola = pola or {}
        if 'kerah' not in pola and 'baju' in pola: pola = {**pola, 'kerah': pola['baju']}
        for o in b.objects:
            bpy.context.scene.collection.objects.link(o)
            if o is s.r: continue
            k = o.name.split('.')[1]; s.o[k] = o; o.data.materials.clear(); d = tuple(o.dimensions); K = f'{nama}_{k}'; j = k.split('_')[0]; c = tuple(W.get(j, (.5, .5, .5)))
            if k == 'kulit': c = s.m['kulit']; M = mat(K, c, .46, color2=tuple(q * .84 for q in c), nscale=22, sss=.12, attr=True, bump=.14, bscale=230, coat=.08, orco=d)
            elif k == 'mata': M = mat(K, (.60, .57, .53), .1, coat=1)
            elif k == 'gigi': M = mat(K, (.46, .40, .33), .35)
            elif k == 'iris': M = mat(K, s.m['mata'], .1, coat=1)
            elif k == 'pupil': M = mat(K, (.002, .002, .002), .05, coat=1)
            elif k == 'bulumata': M = mat(K, (.008, .006, .005), .6)
            elif j in ('sepatu', 'laras', 'tali'): M = mat(K, c, .42, bump=.12, bscale=160, orco=d)
            elif j == 'sol': M = mat(K, c, .7)
            elif k in ('kacamata', 'kancing'): M = mat(K, c, .25, coat=.6)
            else: M = mat(K, c, .86, color2=tuple(q * .66 for q in c), nscale=7, bump=.28, bscale=38, orco=d, pola=pola.get(k))
            o.data.materials.append(M)
        s.r.hide_render = True; s.r.location = (loc[0], loc[1], loc[2] + s.m['sol']); s.r.rotation_euler.z = rz; s.r.parent = parent; s.z = loc[2] + s.m['sol']; s.B = {}; s.S = s.m['S']
        for p in s.r.pose.bones: p.rotation_mode = 'QUATERNION'; s.B[p.name] = p.bone.matrix_local.to_quaternion()
        up = s.r.data.bones['upperarm_l'].head_local; s.ln = math.degrees(math.asin(max(-.3, min(.5, (s.m['pinggul'] + .080 * s.S - up.x) / (.50 * s.S))))); s.ln = 41 - max(3, s.ln); s.diam(); s._siap_rambut(rambut)
    # ---------- pose
    def putar(s, tulang, x=0, y=0, z=0):
        """Derajat terhadap sumbu badan: x- = ayun ke depan, z = menoleh."""
        q = Quaternion((0, 0, 1), math.radians(z)) @ Quaternion((0, 1, 0), math.radians(y)) @ Quaternion((1, 0, 0), math.radians(x)); b = s.B[tulang]; s.r.pose.bones[tulang].rotation_quaternion = b.inverted() @ q @ b
    def diam(s, t=0):
        for q, k in ((1, 'l'), (-1, 'r')): s.putar('upperarm_' + k, 4, s.ln * q); s.putar('lowerarm_' + k, 14, 6 * q); s.putar('thigh_' + k, 0, 4 * q); s.putar('calf_' + k); s.putar('foot_' + k, 0, -3 * q); s.jari(k, 20)
        s.putar('spine_03', -1.2 * math.sin(t * 1.6)); s.putar('spine_01', .8 * math.sin(t * .7))
    def jari(s, k, a):
        for j in ('index', 'middle', 'ring', 'pinky'):
            for n in ('01', '02', '03'): s.putar(f'{j}_{n}_{k}', a)
    def kepala(s, z=0, x=0, y=0): s.putar('neck_01', x * .4, y * .4, z * .4); s.putar('head', x * .6, y * .6, z * .6)
    def langkah(s, jarak, lari=0, ayun=1):
        """jarak = meter ditempuh; lari 0 (jalan) .. 1 (lari)."""
        f = jarak / ((1.15 + 1.1 * lari) * s.S) * 2 * math.pi; A = (22 + 20 * lari) * (.62 if {'sarung', 'rok', 'gaun', 'gamis'} & set(s.m['pakai']) else 1)
        for i, k in enumerate('lr'):
            q = f + i * math.pi; sg = 1 if k == 'l' else -1; t = math.sin(q); fl = max(0, math.cos(q)); lt = 8 + 38 * fl ** 1.2 * (1 + .9 * lari); s.putar('thigh_' + k, -A * t - 6 - 10 * lari - 6 * fl, 4 * sg); s.putar('calf_' + k, lt); s.putar('foot_' + k, A * t * .35 - lt * .30 + 4, -3 * sg)
            s.putar('upperarm_' + k, 4 + ayun * (16 + 26 * lari) * t, (s.ln - 3 - 5 * lari) * sg); s.putar('lowerarm_' + k, -8 - 55 * lari - ayun * 6 * t, 6 * sg); s.jari(k, 20 + 25 * lari)
        s.putar('spine_01', -3 - 9 * lari, 0, 4 * math.sin(f)); s.putar('spine_03', 0, 0, -8 * math.sin(f) * ayun); s.r.location.z = s.z - .012 + .020 * abs(math.cos(f)) * (1 + 1.5 * lari); s.napak(.055 * lari * abs(math.cos(f)))
    def napak(s, lompat=0):
        """Kaki penopang selalu menapak lantai (z=0); lompat = melayang sesaat waktu lari."""
        bpy.context.view_layer.update(); lo = 9; B = s.r.data.bones; sol = s.m['sol']
        for k in 'lr':
            a, b = B['foot_' + k], B['ball_' + k]
            for n, y in (('foot_' + k, a.head_local.y + .065 * s.S), ('ball_' + k, b.tail_local.y - .02 * s.S), ('ball_' + k, b.head_local.y)): p = s.r.pose.bones[n]; lo = min(lo, (p.matrix @ B[n].matrix_local.inverted() @ Vector((a.head_local.x, y, -sol))).z)
        s.r.location.z = -lo + lompat
    def ekspresi(s, **k):
        """m.ekspresi(kaget=1) | teriak takut marah sedih senyum tertawa kedip bicara jijik, boleh dicampur 0..1"""
        for n in ('kulit', 'gigi', 'bulumata'):
            if n in s.o and s.o[n].data.shape_keys:
                for q in s.o[n].data.shape_keys.key_blocks[1:]: q.value = max(0, min(1, k.get(q.name, 0)))
        s.muka = k
    def bicara(s, t, **k): s.ekspresi(bicara=max(0, .55 * math.sin(t * 17) + .45 * math.sin(t * 29 + 1)) ** .7, kedip=1 if (t * .37) % 1 < .04 else 0, **k)
    # ---------- rambut helai
    def _siap_rambut(s, rapat):
        m = s.m; s.hr = []; g = np.random.default_rng(3); gy = m['gaya']; warna = m['rambut']; pr = max(warna); M = mat(s.n + '_rambut', warna, .34 if pr < .1 else .42, coat=.2 if pr < .1 else .05, color2=tuple(q * .62 for q in warna), nscale=30)
        def objek(n, K, tebal):
            hc = bpy.data.hair_curves.new('rambut'); hc.add_curves([K] * n); ob = bpy.data.objects.new(s.n + '.helai', hc); bpy.context.scene.collection.objects.link(ob); ob.parent = s.r; hc.materials.append(M); a = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', (np.tile(np.linspace(1, .35, K) ** .6, n) * tebal).astype(np.float32)); return ob
        X, N = np.array(m['akar']), np.array(m['normal'])
        if len(X):
            if rapat < 1: k = int(len(X) * rapat); X, N = X[:k], N[:k]
            n = len(X); lama = gy in ('panjang', 'gelombang', 'keriting', 'bob', 'kuncir'); K = 20 if lama else 7; h = dict(j='kepala', X=X, N=N, K=K, lama=lama, gy=gy, e=g.normal(0, 1, (n, 3)), l=g.uniform(.82, 1.08, n), ph=g.uniform(0, 6.28, n))
            if lama:   # helai pemandu + pengikut
                G = 380; gi = g.choice(n, G, replace=False); d = ((X[:, None, :2] - X[None, gi, :2]) ** 2).sum(-1) + ((X[:, None, 2] - X[None, gi, 2]) ** 2); d += 1e3 * (np.sign(X[:, None, 0] + .012) != np.sign(X[None, gi, 0] + .012)); h.update(gi=gi, cl=d.argmin(1), gph=g.uniform(0, 6.28, G), gl=g.uniform(.9, 1.08, G))
            h['ob'] = objek(n, K, .00055 if lama else .00050 / max(rapat, .3) ** .5); s.hr.append(h)
        for j in ('janggut', 'kumis'):
            X = np.array(m[j])
            if len(X): n = len(X); s.hr.append(dict(j=j, X=X, N=np.array(m['n' + j]), K=5, e=g.normal(0, 1, (n, 3)), l=g.uniform(.6, 1.1, n), ob=objek(n, 5, .00045)))
        s.rambut(0)
    def rambut(s, t=0, angin=.3):
        """Panggil tiap frame SETELAH pose dan ekspresi. angin 0..2"""
        if not s.hr: return
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); pb = s.r.pose.bones['head']; T = np.array(pb.matrix @ pb.bone.matrix_local.inverted()); R, L0 = T[:3, :3], T[:3, 3]; m = s.m; c = np.array([0, m['cy'], m['ez'] + .008 * m['hS']]); E = np.array([m['a'], m['b'], m['top'] - c[2] + .004]); hS = m['hS']
        for h in s.hr:
            X, N, K = h['X'], h['N'], h['K']; u = np.linspace(0, 1, K)
            if h['j'] != 'kepala':
                ln = (.020 if h['j'] == 'janggut' else .012) * hS * h['l']; D = N * .45 + [0, -.05, -.8] + h['e'] * .16; D[:, 0] += np.sign(X[:, 0]) * (.55 if h['j'] == 'kumis' else .05); D /= np.linalg.norm(D, axis=1)[:, None]; W = X + N * -.001; dz = 0
                if s.__dict__.get('muka'): dz = -.018 * hS * (s.muka.get('teriak', 0) + .5 * s.muka.get('kaget', 0) + .45 * s.muka.get('tertawa', 0) + .3 * s.muka.get('bicara', 0)) * (h['j'] == 'janggut') * np.clip((m['mz'] - X[:, 2]) / .015, 0, 1)
                P = W[:, None] + (N * .35)[:, None] * (ln[:, None, None] * np.sin(u * 3.14)[None, :, None]) * .5 + D[:, None] * (u[None, :, None] * ln[:, None, None]); P[..., 2] += np.reshape(dz, (-1, 1)) if np.ndim(dz) else dz
            elif not h['lama']:
                gy = h['gy']; e = h['e']
                if gy == 'afro': q = X[:, None] + N[:, None] * (u[None, :, None] * .058 * hS * h['l'][:, None, None]); w = u * 26; q = q + .0055 * np.stack([np.sin(w[None] + h['ph'][:, None]), np.cos(w[None] * 1.1 + h['ph'][:, None] * 2), np.sin(w[None] * .9 + h['ph'][:, None] * 3)], -1) * np.minimum(1, u * 4)[None, :, None]; P = q
                else:
                    if gy == 'cepak': ln = .010; V = N + e * .25 + [0, -.1, .1]
                    else:   # disisir menyusuri kepala
                        ln = .050 if gy == 'pendek' else .066; sd = np.where(X[:, 0] > -.022 * hS, 1, -1) if gy == 'belah' else np.sign(X[:, 0]) * np.minimum(1, np.abs(X[:, 0]) / .03); at = np.clip((X[:, 2] - m['ez'] - .03) / .06, 0, 1); V = np.stack([sd * (.95 if gy == 'belah' else .45) * at, (-.55 if gy == 'pendek' else .25) * at + .25 * (1 - at), -1.0 * (1 - at) - .10 * at], 1) + e * .14; V -= N * (V * N).sum(1)[:, None]; ln = ln * (.45 + .55 * at)
                    V /= np.linalg.norm(V, axis=1)[:, None]; ln = np.reshape(ln * h['l'] * hS, (-1, 1, 1)); P = X[:, None] + V[:, None] * (u[None, :, None] * ln) + N[:, None] * (np.sin(np.minimum(u * 2.4, 1.75))[None, :, None] * (.0 if gy == 'cepak' else .007 * hS) * (1 + .4 * e[:, 0])[:, None, None]); q = (P - c) / E; rr = np.linalg.norm(q, axis=-1); r0 = np.linalg.norm((X - c) / E, axis=1)[:, None]; lo = r0 + .015 + (.05 if gy != 'cepak' else 0) * u; P = np.where((rr < lo)[..., None], c + (P - c) * (lo / rr)[..., None], P)
            else:
                P = s._panjang(h, t, angin, u, c, E, R, L0, dg); at = h['ob'].data.attributes['position']; at.data.foreach_set('vector', P.astype(np.float32).ravel()); h['ob'].data.update_tag(); continue
            P = P @ R.T + L0; at = h['ob'].data.attributes['position']; at.data.foreach_set('vector', P.reshape(-1, 3).astype(np.float32).ravel()); h['ob'].data.update_tag()
    def _panjang(s, h, t, angin, u, c, E, R, L0, dg):
        """Helai pemandu: menyusuri kepala lalu jatuh oleh gravitasi, didorong keluar dari badan & baju; helai lain mengikuti."""
        gy, m, hS, K = h['gy'], s.m, s.m['hS'], h['K']; X, gi = h['X'], h['gi']; Q = X[gi]; q = (Q - c) / E; r0 = np.linalg.norm(q, axis=1); ph0 = np.arctan2(q[:, 0], -q[:, 1]); th0 = np.arccos(np.clip(q[:, 2] / r0, -1, 1)); sd = np.where(Q[:, 0] > -.012, 1, -1); A = 8; G = len(gi)
        if gy == 'kuncir': ph1 = sd * math.radians(176); th1 = np.full(G, math.radians(66))
        else: ph1 = np.where(np.abs(ph0) < math.radians(98), sd * math.radians(98) + (np.abs(ph0) - math.radians(98)) * sd * .13, ph0); th1 = np.maximum(th0 + .15, math.radians(100))
        ls = .06 + .10 * np.clip(1 - th0 / 1.5, 0, 1); P = np.zeros((G, K, 3)); w = np.linspace(0, 1, A)
        q0 = q / r0[:, None]; tb = np.array([0, math.sin(th1[0]), math.cos(th1[0])]); om = np.arccos(np.clip(q0 @ tb, -1, .9999))[:, None]
        for k in range(A):
            v = w[k]; e = v * v * (3 - 2 * v); th = th0 + (th1 - th0) * v; f = ph0 + (ph1 - ph0) * (1 - (1 - v) ** 2 if gy != 'kuncir' else e); rr = r0 + (np.maximum(r0, 1) + ls * (1 if gy != 'kuncir' else .5) - r0) * min(1, v * 2.2); P[:, k] = c + E * np.stack([np.sin(th) * np.sin(f), -np.sin(th) * np.cos(f), np.cos(th)], 1) * rr[:, None]
            if gy == 'kuncir': P[:, k] = c + E * ((np.sin((1 - v) * om) * q0 + np.sin(v * om) * tb) / np.sin(om)) * (r0 + (np.maximum(r0, 1) + .035 + .10 * v ** 4 - r0) * min(1, v * 2.2))[:, None]
        P[:, :A] = P[:, :A] @ R.T + L0
        LN = (m['panjang'] or {'bob': .085, 'kuncir': .30, 'keriting': .22}.get(gy, .30)) * hS; st = (LN * h['gl'] / (K - A))[:, None]
        if not hasattr(s, 'tabrak'):   # salinan tanpa ketebalan kain: permukaan luar saja yang menahan rambut
            s.tabrak = []
            for n in ('kulit', 'baju', 'bawahan'):
                if n in s.o:
                    o = s.o[n].copy(); bpy.context.scene.collection.objects.link(o); o.name = s.n + '.tabrak'; o.hide_render = True; s.tabrak.append(o)
                    for x in list(o.modifiers):
                        if x.type == 'SOLIDIFY': o.modifiers.remove(x)
                        elif x.type == 'SUBSURF': x.levels = 1
            bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        tr = [BVHTree.FromObject(o, dg) for o in s.tabrak]; pd = s.r.pose.bones['spine_03']; T3 = np.array(pd.matrix @ pd.bone.matrix_local.inverted()); T3i = np.linalg.inv(T3); na, nb, ny, nf = m['leher']; NN = np.zeros((G, K, 3)); DD = np.full((G, K), .2); D = P[:, A - 1] - P[:, A - 2]; D /= np.linalg.norm(D, axis=1)[:, None]; mg = .013
        def dorong(p, k):
            if nf:   # kerah / tudung: rambut jatuh di luarnya
                q = p @ T3i[:3, :3].T + T3i[:3, 3]; x, y = q[:, 0] / (na * nf), (q[:, 1] - ny) / (nb * nf); d = np.sqrt(x * x + y * y) + 1e-9; w = np.clip((m['leh'] + .045 * m['S'] - q[:, 2]) / (.05 * m['S']), 0, 1) * (q[:, 2] > m['leh'] - .09 * m['S']); f = np.where(d < 1, 1 + (1 / d - 1) * w, 1); q[:, 0] *= f; q[:, 1] = ny + (q[:, 1] - ny) * f; p = q @ T3[:3, :3].T + T3[:3, 3]
            for i in range(G):
                for b in tr:
                    a = b.find_nearest(p[i], .09)
                    if a[0] is None: continue
                    n = np.array(a[1]); d = float((p[i] - np.array(a[0])) @ n)
                    if d < mg: p[i] = np.array(a[0]) + n * mg; d = mg
                    if d < DD[i, k]: DD[i, k] = d; NN[i, k] = n
            return p
        for k in range(4, A): P[:, k] = dorong(P[:, k], k)
        for k in range(A, K):
            v = (k - A + 1) / (K - A); wn = angin * v * .55; a = np.stack([wn * np.sin(t * 1.7 + h['gph'] * .35 + v * 2.2), wn * .7 * np.sin(t * 1.3 + 1 + h['gph'] * .3 + v * 2) + .10, np.full(G, -1.0)], 1); D = D * .38 + a * .62; D /= np.linalg.norm(D, axis=1)[:, None]; p = dorong(P[:, k - 1] + D * st, k); D = p - P[:, k - 1]; D /= np.linalg.norm(D, axis=1)[:, None] + 1e-9; P[:, k] = p
        cl = h['cl']; O0 = (X - Q[cl]) @ R.T; e = h['e']; n = len(X); U = P[cl]; a = np.clip(u * 2.2, 0, 1); sp = {'keriting': .016, 'gelombang': .0095, 'kuncir': .0065}.get(gy, .0075) * hS; O = O0[:, None] * (1 - .80 * a)[None, :, None] + e[:, None] * (sp * a * (1 - .35 * u))[None, :, None]
        if gy in ('gelombang', 'keriting'): f, am = (13, .010) if gy == 'gelombang' else (38, .013); g = np.clip((u - .22) * 3, 0, 1) * am * hS; z = u[None] * f + h['gph'][cl][:, None] + e[:, :1] * .25; O = O + np.stack([np.sin(z), np.cos(z), 0 * z], -1) * g[None, :, None]
        nn = NN[cl]; dd = DD[cl]; dt = (O * nn).sum(-1); kr = np.where(dd < .19, np.maximum(0, .003 - (dd + dt)), 0); O = O + nn * kr[..., None]; V = U + O; V[:, 0] = X @ R.T + L0; q = ((V[:, :A + 2] - L0) @ R - c) / E; rr = np.linalg.norm(q, axis=-1); lo = np.minimum(1.0, np.linalg.norm((X - c) / E, axis=1)[:, None] + np.linspace(0, .06, A + 2)[None]); k2 = np.maximum(1, lo / rr); k2 = np.where(q[..., 2] > -.2, k2, 1); V[:, :A + 2] = ((c + q * E * k2[..., None])) @ R.T + L0; return V.reshape(-1, 3)
