"""Kit Blender (bpy) Arsip Gelap 3D: material, kabut murah, bentuk organik, hantu."""
import bpy, math, random
import numpy as np
from mathutils import Vector, Matrix

FOG = {'color': (0.012, 0.03, 0.026), 'k': 0.028}

def reset(seed=3):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(seed); np.random.seed(seed)
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.004, 0.009, 0.010, 1); bg.inputs[1].default_value = 1

# ---------- material ----------
def _fog_wrap(m, shader):
    nt = m.node_tree; N = nt.nodes; L = nt.links
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    cd = N.new('ShaderNodeCameraData')
    a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; a.inputs[1].default_value = -FOG['k']
    e = N.new('ShaderNodeMath'); e.operation = 'EXPONENT'
    s = N.new('ShaderNodeMath'); s.operation = 'SUBTRACT'; s.inputs[0].default_value = 1
    em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (*FOG['color'], 1)
    mx = N.new('ShaderNodeMixShader')
    L.new(cd.outputs['View Distance'], a.inputs[0]); L.new(a.outputs[0], e.inputs[0]); L.new(e.outputs[0], s.inputs[1])
    L.new(s.outputs[0], mx.inputs[0]); L.new(shader, mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs[0])

def mat(name, color=(.5, .5, .5), rough=.5, metal=0, emit=None, power=0, bump=0, bscale=40, sss=0,
        color2=None, nscale=3, stretch=(1, 1, 1), attr=False, fog=True, coat=0, wet=False, moss=False, alpha=1, orco=None, pola=None):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); nt = m.node_tree; N = nt.nodes; L = nt.links
    p = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None) or N.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = (*color, 1); p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal; p.inputs['Coat Weight'].default_value = coat; p.inputs['Alpha'].default_value = alpha
    if emit:
        p.inputs['Emission Color'].default_value = (*emit, 1); p.inputs['Emission Strength'].default_value = power
        m.cycles.emission_sampling = 'NONE'
    if sss:
        p.inputs['Subsurface Weight'].default_value = sss; p.inputs['Subsurface Radius'].default_value = (.02, .008, .005)
        p.inputs['Subsurface Scale'].default_value = .5
    geo = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch
    L.new(geo.outputs['Generated' if orco else 'Object'], mp.inputs[0])     # orco=(x,y,z) ukuran benda: tekstur ikut badan saat bergerak
    if orco: mp.inputs['Scale'].default_value = tuple(a * b for a, b in zip(orco, stretch))
    def noise(sc, det=3.5, r=.6):
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det
        n.inputs['Roughness'].default_value = r; L.new(mp.outputs[0], n.inputs['Vector']); return n
    def ramp(src, a, b, ca=(0, 0, 0, 1), cb=(1, 1, 1, 1)):
        r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = a; r.color_ramp.elements[1].position = b
        r.color_ramp.elements[0].color = ca; r.color_ramp.elements[1].color = cb; L.new(src, r.inputs[0]); return r
    col = None
    if color2:
        col = ramp(noise(nscale).outputs[0], .35, .68, (*color, 1), (*color2, 1)).outputs[0]
    if pola:   # ('kotak'|'garis'|'loreng'|'titik', warna, ukuran meter)
        jn, c2, uk = pola; sx = N.new('ShaderNodeSeparateXYZ'); L.new(mp.outputs[0], sx.inputs[0])
        def pita(o, duty=.5):
            a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; a.inputs[1].default_value = 1 / uk; f = N.new('ShaderNodeMath'); f.operation = 'FRACT'; g = N.new('ShaderNodeMath'); g.operation = 'LESS_THAN'; g.inputs[1].default_value = duty; L.new(o, a.inputs[0]); L.new(a.outputs[0], f.inputs[0]); L.new(f.outputs[0], g.inputs[0]); return g.outputs[0]
        if jn == 'garis': fk = pita(sx.outputs[2], .42)
        elif jn == 'kotak':
            q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY_ADD'; q.inputs[1].default_value = .42; L.new(pita(sx.outputs[2], .4), q.inputs[0]); w = N.new('ShaderNodeMath'); w.operation = 'MULTIPLY'; w.inputs[1].default_value = .42; L.new(pita(sx.outputs[0], .4), w.inputs[0]); L.new(w.outputs[0], q.inputs[2]); fk = q.outputs[0]
        else: v = noise(1 / uk if jn == 'loreng' else 2 / uk, 1); fk = ramp(v.outputs[0], .50, .54).outputs[0]
        mm = N.new('ShaderNodeMix'); mm.data_type = 'RGBA'; L.new(fk, mm.inputs[0]); mm.inputs[6].default_value = (*color, 1); mm.inputs[7].default_value = (*c2, 1)
        if col: L.new(col, mm.inputs[6])
        col = mm.outputs[2]
    if attr:
        at = N.new('ShaderNodeAttribute'); at.attribute_name = 'col'
        if col:
            mm = N.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs[0].default_value = 1
            L.new(col, mm.inputs[6]); L.new(at.outputs[0], mm.inputs[7]); col = mm.outputs[2]
        else: col = at.outputs[0]
    if moss:   # lembap & lumut di bawah dinding
        sx = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Object'], sx.inputs[0])
        ad = N.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 3.0; ad.inputs[2].default_value = -1.0
        L.new(noise(1.3).outputs[0], ad.inputs[0])
        gt = N.new('ShaderNodeMath'); gt.operation = 'SUBTRACT'; L.new(ad.outputs[0], gt.inputs[0]); L.new(sx.outputs[2], gt.inputs[1])
        r = ramp(gt.outputs[0], .0, .9)
        mm = N.new('ShaderNodeMix'); mm.data_type = 'RGBA'; L.new(r.outputs[0], mm.inputs[0]); L.new(col, mm.inputs[6])
        mm.inputs[7].default_value = (.018, .035, .012, 1); col = mm.outputs[2]
    if col: L.new(col, p.inputs['Base Color'])
    if wet:    # aspal basah: genangan mengilap
        r = ramp(noise(.95, 4, .62).outputs[0], .38, .56, (.035, .035, .035, 1), (.50, .50, .50, 1))
        L.new(r.outputs[0], p.inputs['Roughness'])
    if bump:
        b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = .02
        L.new(noise(bscale, 2.5, .6).outputs[0], b.inputs['Height']); L.new(b.outputs[0], p.inputs['Normal'])
        if wet: L.new(r.outputs[0], b.inputs['Strength'])
    if fog: _fog_wrap(m, p.outputs[0])
    return m

# ---------- mesh dasar ----------
def link(ob, parent=None, m=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent: ob.parent = parent
    if m: ob.data.materials.append(m)
    return ob

def mesh(name, v, f, m=None, parent=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in v], [], [tuple(x) for x in f]); me.update()
    if smooth: me.shade_smooth()
    return link(bpy.data.objects.new(name, me), parent, m)

def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); o.location = loc
    bpy.context.scene.collection.objects.link(o); o.parent = parent; return o

def box(c, s, m, parent=None, bevel=.01, rot=(0, 0, 0), seg=2):
    x, y, z = [q / 2 for q in s]
    v = [(a, b, d) for a in (-x, x) for b in (-y, y) for d in (-z, z)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh('box', v, f, m, parent, False); o.location = c; o.rotation_euler = rot
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; o.data.shade_smooth()
        o.modifiers.new('w', 'WEIGHTED_NORMAL')
    return o

def tube(pts, r, m, parent=None, res=12, taper=None):
    """Pipa sepanjang titik (kurva halus)."""
    c = bpy.data.curves.new('tube', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = res // 4; c.use_fill_caps = True
    s = c.splines.new('POLY' if len(pts) == 2 else 'NURBS'); s.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        s.points[i].co = (*p, 1); s.points[i].radius = taper[i] if taper else 1
    if len(pts) > 2: s.use_endpoint_u = True; s.order_u = min(4, len(pts)); s.resolution_u = 8
    return link(bpy.data.objects.new('tube', c), parent, m)

def torus(R, r, m, parent=None, loc=(0, 0, 0), axis='X', a=64, b=14, sq=1):
    v = []; f = []
    for i in range(a):
        t = 2 * math.pi * i / a
        for j in range(b):
            p = 2 * math.pi * j / b; q = R + r * math.cos(p); h = r * sq * math.sin(p)
            v.append({'X': (h, q * math.cos(t), q * math.sin(t)), 'Y': (q * math.cos(t), h, q * math.sin(t)), 'Z': (q * math.cos(t), q * math.sin(t), h)}[axis])
            f.append((i * b + j, ((i + 1) % a) * b + j, ((i + 1) % a) * b + (j + 1) % b, i * b + (j + 1) % b))
    o = mesh('torus', v, f, m, parent); o.location = loc; return o

def ball(c, s, m, parent=None, sub=4):
    import bmesh
    me = bpy.data.meshes.new('ball'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); bm.to_mesh(me); bm.free()
    me.shade_smooth(); o = link(bpy.data.objects.new('ball', me), parent, m); o.location = c; o.scale = s if hasattr(s, '__len__') else (s,) * 3
    return o

def organic(parts, voxel, m, parent=None, smooth=8, name='org', attr=None):
    """parts: ('c',a,b,ra,rb) kapsul meruncing | ('s',pusat,(rx,ry,rz)). Digabung jadi satu badan halus."""
    V = []; F = []
    def add(vs, fs):
        o = len(V); V.extend(vs); F.extend([tuple(i + o for i in q) for q in fs])
    U, W = 20, 12
    for p in parts:
        if p[0] == 's':
            c = np.array(p[1], float); r = np.array(p[2], float)
            pts = lambda th, ph: c + r * np.array([math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph)])
        else:
            a, b = np.array(p[1], float), np.array(p[2], float); ra, rb = p[3], p[4]
            d = b - a; L = np.linalg.norm(d) or 1e-6; d = d / L
            u = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(d, u)
            def pts(th, ph, a=a, b=b, ra=ra, rb=rb, d=d, u=u, w=w):
                z = math.cos(ph); top = z >= 0; R = rb if top else ra
                return (b if top else a) + d * z * R + (u * math.cos(th) + w * math.sin(th)) * math.sin(ph) * R
        phs = [math.pi * (i / (W - 1)) for i in range(W)]
        if p[0] == 'c': phs = [math.pi * i / 12 for i in range(6)] + [math.pi / 2 - 1e-6, math.pi / 2 + 1e-6] + [math.pi * i / 12 for i in range(7, 13)]
        n = len(phs)
        vs = [pts(2 * math.pi * j / U, ph) for ph in phs for j in range(U)]
        fs = [(i * U + j, (i + 1) * U + j, (i + 1) * U + (j + 1) % U, i * U + (j + 1) % U) for i in range(n - 1) for j in range(U)]
        add(vs, fs)
    o = mesh(name, V, F, m, parent)
    w = o.modifiers.new('weld', 'WELD'); w.merge_threshold = 1e-5
    r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel; r.use_smooth_shade = True
    if smooth:
        s = o.modifiers.new('s', 'SMOOTH'); s.factor = .5; s.iterations = smooth
    return o

def light(kind, loc, power, color=(1, 1, 1), size=.2, parent=None, target=None, sy=None, angle=60, blend=.5, cam=False, gl=True):
    d = bpy.data.lights.new(kind, kind); d.energy = power; d.color = color
    if kind == 'AREA':
        d.size = size
        if sy: d.shape = 'RECTANGLE'; d.size_y = sy
    elif kind == 'SPOT': d.spot_size = math.radians(angle); d.spot_blend = blend; d.shadow_soft_size = size
    else: d.shadow_soft_size = size
    o = bpy.data.objects.new(kind, d); bpy.context.scene.collection.objects.link(o); o.parent = parent; o.location = loc
    if target is not None: o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = cam; o.visible_glossy = gl
    return o

def noise1(t, s=0):
    """goyangan halus semi-acak -1..1"""
    return (math.sin(t * 1.7 + s * 5.1) + .6 * math.sin(t * 3.1 + s * 2.3 + 1) + .35 * math.sin(t * 6.7 + s * 7.7 + 2)) / 1.95

def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)

# ---------- hantu ----------
def head(name, m, parent, skin, dark, mouth=1.0, seed=0):
    """Kepala pucat (menghadap -Y). Titik asal = tengah kepala."""
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=7, radius=1); bm.to_mesh(me); bm.free()
    n = len(me.vertices); P = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype(float)
    D = P.copy()
    x, y, z = D.T; front = np.clip(-y * 1.6, 0, 1)
    P = D * np.array([.074, .094, .112])
    jaw = np.clip((-z - .15) / .85, 0, 1)
    P[:, 0] *= 1 - .36 * jaw ** 1.3; P[:, 1] -= .012 * jaw * front
    X, Y, Z = P.T
    g = lambda cx, cz, sx, sz: np.exp(-((X - cx) / sx) ** 2 - ((Z - cz) / sz) ** 2) * front
    sock = g(.031, .012, .0165, .0135) + g(-.031, .012, .0165, .0135)
    brow = g(.032, .034, .024, .008) + g(-.032, .034, .024, .008)
    cheek = g(.044, -.016, .017, .013) + g(-.044, -.016, .017, .013)
    hollow = g(.040, -.046, .015, .022) + g(-.040, -.046, .015, .022)
    nose = g(0, -.008, .0062, .022) * .7 + g(0, -.022, .0105, .009)
    nos = g(.0062, -.029, .0032, .0028) + g(-.0062, -.029, .0032, .0028)
    mw, mh = .019, .0065 + .017 * mouth; mz = -.058 - .004 * mouth
    q = ((X / mw) ** 2 + ((Z - mz) / mh) ** 2); hole = 1 / (1 + np.exp(np.clip((q - 1) * 7, -50, 50))) * front
    lips = np.exp(-((np.sqrt(q) - 1.22) / .2) ** 2) * front
    P[:, 1] += .021 * sock - .006 * brow - .008 * cheek + .011 * hollow - .019 * nose + .006 * nos + .030 * hole - .0035 * lips
    rng = np.random.default_rng(seed); wob = sum(np.sin(D @ rng.normal(0, 9 + 5 * i, 3) + i) for i in range(6)) / 6
    P += D * (wob * .0011)[:, None]
    me.vertices.foreach_set('co', P.astype(np.float32).ravel())
    ring = np.exp(-(((np.abs(X) - .031) / .026) ** 2 + ((Z - .008) / .024) ** 2)) * front
    dk = np.clip(1.15 * sock + .62 * ring + 1.6 * hole + .55 * lips + 1.2 * nos + .35 * hollow, 0, 1)
    # urat gelap
    vein = np.zeros(n)
    for i in range(9):
        a = rng.uniform(0, 6.28); k = rng.normal(0, 1, 3); k /= np.linalg.norm(k)
        vein += np.exp(-(np.abs(np.sin((D @ k) * 5 + 1.6 * np.sin((D @ np.roll(k, 1)) * 9 + a) + a)) / .035) ** 2)
    dk = np.clip(dk + .22 * np.clip(vein, 0, 1), 0, 1)[:, None]
    C = np.concatenate([np.array(skin) * (1 - dk) + np.array(dark) * dk, np.ones((n, 1))], 1)
    ca = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', C.astype(np.float32).ravel())
    me.shade_smooth(); me.update()
    return link(bpy.data.objects.new(name, me), parent, m)

def lathe_update(me, fn, U, W):
    th = np.linspace(0, 2 * np.pi, U, endpoint=False); s = np.linspace(0, 1, W)
    S, T = np.meshgrid(s, th, indexing='ij'); me.vertices.foreach_set('co', fn(S, T).astype(np.float32).ravel()); me.update()

def lathe(name, fn, U, W, m, parent, thick=.004, keep=None):
    F = [(i * U + j, i * U + (j + 1) % U, (i + 1) * U + (j + 1) % U, (i + 1) * U + j) for i in range(W - 1) for j in range(U) if keep is None or keep(i / (W - 1), 2 * math.pi * j / U)]
    o = mesh(name, np.zeros((U * W, 3)), F, m, parent); lathe_update(o.data, fn, U, W)
    if thick:
        q = o.modifiers.new('t', 'SOLIDIFY'); q.thickness = thick
    return o

class Kunti:
    """Kuntilanak: kepala, rambut (hair curves), gaun robek, lengan & kuku. Menghadap -Y, tinggi ±1,65 m."""
    def __init__(s, loc, rotz=0, hair=9000, mouth=.5, eye=6, reach=0, seed=1, wind=1.0, tunjuk=False):
        s.root = empty('kunti', loc); s.root.rotation_euler.z = rotz; s.wind = wind; s.reach = reach
        skin = mat('kulit', (1, 1, 1), .48, sss=.12, attr=True, bump=.18, bscale=160, coat=.12)
        kain = mat('gaun', (.52, .52, .47), .85, color2=(.20, .17, .12), nscale=5, stretch=(1, 1, .35), bump=.25, bscale=90)
        nail = mat('kuku', (.012, .010, .010), .22)
        s.hd = empty('hd', (0, -.01, 1.50), s.root)
        s.head = head('muka', skin, s.hd, (.60, .62, .56), (.022, .010, .010), mouth, seed)
        em = mat('mata', (.75, .72, .66), .12, coat=1); ir = mat('iris', (.25, .01, .01), .2, emit=(1, .06, .03), power=eye); pu = mat('pupil', (0, 0, 0), .1)
        for sx in (-1, 1):
            ball((.031 * sx, -.0635, .011), .0135, em, s.hd, 3)
            ball((.0305 * sx, -.0752, .0105), (.0046, .0022, .0046), ir, s.hd, 3); ball((.0304 * sx, -.0771, .0105), (.0017, .0008, .0017), pu, s.hd, 2)
        tooth = mat('gigi', (.34, .29, .17), .35)
        for i in range(7):
            a = (i - 3) * .0043; ball((a, -.0800 + abs(i - 3) * .0009, -.0475 - .009 * mouth + .0008 * abs(i - 3) + .006 * (1 - mouth)), (.0021, .0018, .0042), tooth, s.hd, 2)
        organic([('c', (0, 0, 1.44), (0, .005, 1.33), .040, .046)], .006, skin, s.root, 4)
        rng = np.random.default_rng(seed); s.ph = rng.uniform(0, 6.28, 12); s.hem = rng.uniform(0, 6.28, 6)
        s.gown = lathe('gaun', lambda S, T: s._gown(S, T, 0), 240, 130, kain, s.root)
        # lengan
        s.arms = []
        for sx in (-1, 1):
            piv = empty('bahu', (.150 * sx, 0, 1.325), s.root); s.arms.append(piv)
            slv = lathe('lengan', lambda S, T, sx=sx: s._sleeve(S, T, sx), 60, 50, kain, piv, .003)
            hand = [('c', (0, 0, -.44), (0, -.01, -.60), .020, .016), ('c', (0, -.01, -.60), (0, -.014, -.665), .024, .028)]
            nails = []
            for k in range(4):
                bx = (k - 1.5) * .0165; l = [.052, .062, .058, .045][k]
                p0 = np.array([bx, -.016, -.675]); p1 = p0 + [bx * .35, -.010, -l * .62]; p2 = p1 + [bx * .1, .002, -l * .55]; p3 = p2 + [0, .010, -l * .36]
                lipat = tunjuk and sx == 1 and k != 1
                if lipat: p1 = p0 + [0, -.016, -.030]; p2 = p1 + [0, .034, -.010]; p3 = p2 + [0, .012, .022]
                hand += [('c', p0, p1, .0085, .0070), ('c', p1, p2, .0076, .0060), ('c', p2, p3, .0062, .0048)]
                if not lipat: nails.append((p3 + [0, -.002, .006], p3 + [0, .006, -.020], p3 + [0, .018, -.046]))
            t0 = np.array([-.024 * sx, -.02, -.63]); t1 = t0 + [-.026 * sx, -.016, -.036]; t2 = t1 + [-.008 * sx, -.004, -.034]
            hand += [('c', t0, t1, .0105, .0080), ('c', t1, t2, .0080, .0056)]; nails.append((t2, t2 + [0, .002, -.018], t2 + [.004 * sx, .008, -.036]))
            h = organic(hand, .0028, mat('kulit_tangan', (.44, .46, .41), .5, color2=(.16, .13, .12), nscale=14, sss=.1, bump=.25, bscale=120), piv, 3)
            for a in nails: tube(a, .0044, nail, piv, 8, [1, .75, .08])
        # rambut
        s.N, s.K = hair, 18
        hc = bpy.data.hair_curves.new('rambut'); hc.add_curves([s.K] * hair)
        s.hair = link(bpy.data.objects.new('rambut', hc), s.root, mat('rambut', (.007, .006, .006), .34, coat=.25))
        a = rng.uniform(0, 2 * np.pi, hair); cz = rng.uniform(.18, 1, hair) ** .8; sr = np.sqrt(1 - cz ** 2)
        frontmost = (np.sin(a) < -.55) & (cz < .62); a = np.where(frontmost, -a, a)
        s.rootdir = np.stack([sr * np.cos(a), sr * np.sin(a), cz], 1)
        s.side = np.where(s.rootdir[:, 0] + rng.normal(0, .12, hair) > .10, 1, -1)       # belahan rambut
        s.len = rng.uniform(.78, 1.14, hair); s.rj = rng.normal(0, 1, (hair, 4)); s.clump = rng.integers(0, 90, hair); s.cr = rng.normal(0, 1, (90, 4))
        rad = np.tile(np.linspace(1, .25, s.K) ** .7, hair) * .00062
        ra = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', rad.astype(np.float32))
        s.update(0)
    def _gown(s, S, T, t):
        z = 1.40 - S * 1.36; c, d = np.cos(T), np.sin(T)
        rx = np.interp(S, [0, .035, .08, .30, .45, .75, 1], [.052, .135, .178, .150, .160, .235, .315]); ry = np.interp(S, [0, .035, .08, .30, .45, .75, 1], [.050, .075, .100, .098, .118, .190, .265])
        am = np.clip((S - .10) / .9, 0, 1) ** 1.1
        fold = (np.sin(7 * T + s.ph[0] + 1.2 * np.sin(2 * T + S * 3)) * .5 + np.sin(13 * T + s.ph[1] + S * 2.2) * .32 + np.sin(23 * T + s.ph[2] - S * 4) * .15)
        k = 1 + .17 * am * fold + .02 * np.sin(31 * T + 9 * S) * am
        w = s.wind; low = am ** 1.7
        x = rx * k * c + w * low * (.045 * np.sin(t * 1.3 + S * 2.2) + .022 * np.sin(t * 2.9 + 3 * T + S * 5)); y = ry * k * d + w * low * (.03 * np.sin(t * 1.1 + 1 + S * 2) + .02 * np.sin(t * 2.3 + 2 * T))
        z = z + low * (.07 * np.sin(5 * T + s.hem[0]) + .05 * np.sin(11 * T + s.hem[1]) + .035 * np.sin(29 * T + s.hem[2])) * np.clip((S - .8) / .2, 0, 1) + .01 * am * np.sin(t * 1.6 + 4 * T)
        return np.stack([x, y, z], -1).reshape(-1, 3)
    def _sleeve(s, S, T, sx, t=0):
        r = np.interp(S, [0, .1, .5, 1], [.012, .050, .056, .088]); f = 1 + .16 * S * np.sin(5 * T + s.ph[3] + sx) + .08 * S * np.sin(11 * T + s.ph[4])
        return np.stack([r * f * np.cos(T) + .02 * S * np.sin(t * 1.7 + sx), r * f * np.sin(T) * .85 + .02 * S * np.sin(t * 1.4), .045 - .52 * S - .05 * S * np.sin(3 * T + 1) - .02 * S * np.sin(9 * T)], -1).reshape(-1, 3)
    def update(s, t, twitch=0, reach=None, tilt=0):
        lathe_update(s.gown.data, lambda S, T: s._gown(S, T, t), 240, 130)
        s.hd.rotation_euler = (.10 + .03 * math.sin(t * .9) + twitch * .10, tilt + .05 * math.sin(t * .7) + twitch * .22, .05 * math.sin(t * .5) + twitch * .18)
        R = s.reach if reach is None else reach
        for sx, p in zip((-1, 1), s.arms): p.rotation_euler = (-R * 1.75 + .03 * math.sin(t * 1.2 + sx), sx * (-.045 - .02 * math.sin(t)) * (1 - R), 0)
        # rambut
        M = np.array(s.hd.rotation_euler.to_matrix()); D = s.rootdir; base = D * np.array([.079, .098, .117]) + [0, .004, .004]
        K = s.K; u = np.linspace(0, 1, K)[None, :]; L = s.len[:, None]; cr = s.cr[s.clump]; sd = s.side[:, None]
        fr = np.clip(-D[:, 1], 0, 1)[:, None]                                            # helai depan
        outx = np.where(np.abs(D[:, :1]) < .75, sd * .082, D[:, :1] * .098); outy = np.where(D[:, 1:2] < 0, D[:, 1:2] * .092 - .012, D[:, 1:2] * .112 + .01)
        drop = np.clip(u / .16, 0, 1); dd = np.sin(drop * np.pi / 2)
        x = base[:, :1] * (1 - dd) + outx * dd + (cr[:, :1] * .020 + s.rj[:, :1] * .009) * u + sd * .035 * u
        y = base[:, 1:2] * (1 - dd) + outy * dd + (cr[:, 1:2] * .016 + s.rj[:, 1:2] * .007) * u - .035 * u * fr
        z = base[:, 2:3] + .012 * np.sin(drop * np.pi) - L * np.clip(u - .05, 0, 1) ** 1.05
        # sebagian helai jatuh tepat di wajah
        over = ((s.clump % 23 == 0) | ((s.clump % 5 == 0) & (D[:, 0] < -.05)))[:, None] & (fr > .25)
        x = np.where(over, base[:, :1] * (1 - dd) + (cr[:, 2:3] * .016 - .034) * dd + s.rj[:, :1] * .006 * u, x); y = np.where(over, np.minimum(y, -.104 * dd - .01 * u), y)
        x += .006 * np.sin(u * 16 + cr[:, 3:4] * 3) * u; w = s.wind * u ** 1.6
        x = x + w * (.055 * np.sin(t * 1.5 + cr[:, :1] * .8 + u * 2) + .02 * np.sin(t * 3.7 + cr[:, 1:2] * 2)); y += w * .035 * np.sin(t * 1.2 + cr[:, 1:2] + u * 2.4)
        P = np.stack(np.broadcast_arrays(x, y, z), -1).reshape(-1, 3) @ M.T + np.array(s.hd.location)
        S = (1.40 - P[:, 2]) / 1.36; q = S > .012; Q = P[q]; S = S[q]; xs = [0, .035, .08, .30, .45, .75, 1]; rx = np.interp(S, xs, [.052, .135, .178, .150, .160, .235, .315]); ry = np.interp(S, xs, [.050, .075, .100, .098, .118, .190, .265]); T = np.arctan2(Q[:, 1] / ry, Q[:, 0] / rx)
        G = s._gown(S, T, t); k = np.linalg.norm(G[:, :2], axis=1) + .012; d = np.linalg.norm(Q[:, :2], axis=1); f = np.where(d < k, k / np.maximum(d, 1e-6), 1); Q[:, :2] *= f[:, None]; P[q] = Q
        at = s.hair.data.attributes['position']; at.data.foreach_set('vector', P.astype(np.float32).ravel()); s.hair.data.update_tag()

class Pocong:
    """Pocong: kafan terlilit, simpul kepala, wajah abu dengan rongga mata hitam. Menghadap -Y, tinggi ±1,75 m."""
    def __init__(s, loc, rotz=0, parent=None, seed=4, eye=0):
        s.root = empty('pocong', loc, parent); s.root.rotation_euler.z = rotz
        skin = mat('kulit', (1, 1, 1), .48, sss=.12, attr=True, bump=.18, bscale=160, coat=.12)
        kafan = mat('kafan', (.62, .60, .53), .9, color2=(.25, .20, .13), nscale=4, stretch=(1, 1, .5), bump=.35, bscale=110)
        tali = mat('tali', (.40, .36, .27), .9, bump=.4, bscale=200)
        rng = np.random.default_rng(seed); s.ph = rng.uniform(0, 6.28, 10)
        s.fz = 1.50
        s.hd = empty('hd', (0, -.012, s.fz), s.root); s.head = head('muka_pocong', skin, s.hd, (.34, .35, .31), (.006, .005, .005), .35, seed)
        blk = mat('rongga', (.002, .002, .002), .3); ir = mat('iris2', (.2, .1, .02), .2, emit=(1, .55, .25), power=eye or .01)
        for sx in (-1, 1):
            ball((.031 * sx, -.070, .012), (.0165, .0095, .0135), blk, s.hd, 3)
            if eye: ball((.031 * sx, -.0785, .011), (.0022, .0016, .0022), ir, s.hd, 2)
        zof = lambda S: 1.92 - S * 1.90
        U, W = 260, 300
        inn = lambda i, j: math.sin(2 * math.pi * j / U) < 0 and (.155 * math.cos(2 * math.pi * j / U) / .062) ** 2 + ((zof(i / (W - 1)) - s.fz + .006) / .093) ** 2 < 1
        def keep(a, b):
            i = round(a * (W - 1)); j = round(b / 2 / math.pi * U)
            return not all(inn(p, q) for p in (i, i + 1) for q in (j, j + 1))
        def fn(S, T):
            z = zof(S)
            u = .155 * np.cos(T) / .062; v = (z - s.fz + .006) / .093; q = np.sqrt(u * u + v * v) + 1e-9
            hit = (np.sin(T) < 0) & (q < 1)
            T = np.where(hit, -np.arccos(np.clip(u / q * .062 / .155, -1, 1)), T); z = np.where(hit, v / q * .093 + s.fz - .006, z); zz = [0, .04, .13, .16, .22, .34, .45, .52, .58, .82, .98, 1.05, 1.12, 1.36, 1.46, 1.56, 1.64, 1.70, 1.735, 1.80, 1.86, 1.92]
            rr = [.10, .13, .115, .098, .118, .150, .142, .128, .150, .180, .176, .160, .182, .205, .160, .126, .112, .070, .030, .058, .085, .100]
            r = np.interp(z, zz, rr); c, d = np.cos(T), np.sin(T)
            hz = np.clip(1 - np.abs(z - 1.735) / .30, 0, 1); body = np.clip((1.45 - z) / .1, 0, 1)
            pl = .30 * hz ** 2 * np.sin(11 * T + s.ph[0]) + .10 * hz * np.sin(19 * T + s.ph[1]) + .035 * np.sin(6 * T + z * 9 + s.ph[2]) + .028 * np.sin(14 * T - z * 14 + s.ph[3])
            wrap = .007 * np.abs(np.sin(z * 17 + T + .8 * np.sin(2 * T + s.ph[4]))) * body
            for zt in (.16, .52, 1.05): pl = pl + .10 * np.exp(-((z - zt) / .06) ** 2) * np.sin(17 * T + s.ph[5] + zt * 9)
            r = r * (1 + pl) + wrap
            return np.stack([r * c * 1.05, r * d * np.interp(z, [0, 1.3, 1.5, 1.7], [.75, .78, .98, 1]), z], -1).reshape(-1, 3)
        s.shroud = lathe('kafan', fn, U, W, kafan, s.root, .006, keep)
        for zt, r in ((.16, .100), (.52, .130), (1.05, .163), (1.735, .030)):
            for k in range(2 if zt < 1.7 else 3):
                o = torus(r + .013, .0085, tali, s.root, (0, 0, zt + .012 * (k - .5)), 'Z', 48, 8); o.scale = (1.05, .79 if zt < 1.3 else 1, 1)
        for sx in (-1, 1): tube([(0, -.034, 1.735), (.03 * sx, -.055, 1.72), (.05 * sx, -.07, 1.66), (.045 * sx, -.075, 1.60)], .006, tali, s.root)
    def update(s, t, tilt=0):
        s.root.rotation_euler.y = tilt + .02 * math.sin(t * 1.3); s.hd.rotation_euler = (.06, .03 * math.sin(t), 0)

class KuntiDuduk(Kunti):
    """Kuntilanak duduk menyamping: gaun ditekuk di pinggul dan lutut."""
    HIP, PAHA = .84, .40
    def _gown(s, S, T, t):
        P = Kunti._gown(s, S, T, t); a = np.linspace(-.05, .95, 300); sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
        ph = 1.42 * (sm((a + .02) / .14) - sm((a - s.PAHA + .06) / .14)); da = a[1] - a[0]
        cy = -np.cumsum(np.sin(ph)) * da; cz = s.HIP + .05 - np.cumsum(np.cos(ph)) * da
        q = s.HIP - P[:, 2]; m = q > -.05; k = np.interp(q[m], a, ph); f = np.interp(q[m], [0, .4, .86], [.85, .62, .75]); o = P[m, 1] * f
        P[m, 0] *= f; P[m, 1] = np.interp(q[m], a, cy) + o * np.cos(k); P[m, 2] = np.interp(q[m], a, cz) - o * np.sin(k)
        return P
