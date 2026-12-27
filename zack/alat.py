"""Alat umum untuk semua video 3D: kamera, tulisan, getar, kedip lampu, tangan meraih titik (IK), tempel benda ke tulang."""
import bpy, math, random
from mathutils import Vector
from kit import link, noise1
class Cam:
    def __init__(s, lens, parent=None, fstop=None):
        d = bpy.data.cameras.new('cam'); d.lens = lens; d.sensor_fit = 'VERTICAL'; d.sensor_height = 36; d.clip_start = .01; d.clip_end = 400; s.o = bpy.data.objects.new('cam', d); bpy.context.scene.collection.objects.link(s.o); s.o.parent = parent; bpy.context.scene.camera = s.o; s.d = d
        if fstop: d.dof.use_dof = True; d.dof.aperture_fstop = fstop
    def at(s, loc, tgt, focus=None): s.o.location = loc; v = Vector(tgt) - Vector(loc); s.o.rotation_euler = (math.pi / 2 + math.atan2(v.z, math.hypot(v.x, v.y)), 0, math.atan2(-v.x, v.y)); s.d.dof.focus_distance = focus or (Vector(tgt) - Vector(loc)).length
def teks(t, size, m, parent, loc, rot=(math.pi / 2, 0, 0)):
    c = bpy.data.curves.new('teks', 'FONT'); c.body = t; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .002; c.offset = size * .018; o = link(bpy.data.objects.new('teks', c), parent, m); o.location = loc; o.rotation_euler = rot; return o
def shake(t, a): return a * noise1(t * 1.6, 1), a * noise1(t * 1.4, 2)
def kedip(t, seed=0, p=.22): r = random.Random(int(t * 15) * 31 + seed).random(); return .15 if r < p * .5 else .5 if r < p else 1
def terang(m, k): next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength'].default_value = k
def titik(m, tulang, ujung=True):
    p = m.r.pose.bones[tulang]; return m.r.matrix_world @ (p.tail if ujung else p.head)
def masuk_badan(m, k):
    """Seberapa dalam (m) siku, lengan bawah, dan pergelangan masuk ke batang tubuh. 0 = aman."""
    a, b = titik(m, 'pelvis', False), titik(m, 'neck_01', False); d = b - a; e, w = titik(m, 'lowerarm_' + k, False), titik(m, 'hand_' + k, False); n = 0
    for p, r in ((e, .185), (e.lerp(w, .33), .19), (e.lerp(w, .67), .185), (w, .16)): t = max(0, min(1, (p - a).dot(d) / d.dot(d))); n += max(0, r * m.S - (p - a - d * t).length)
    return n
def raih(m, k, target, tulang='index_03', awal=(-40, 0, -40, 0), siku=.0008):
    """Arahkan lengan k ('l'/'r') sampai ujung jari tepat di target. Kembalikan sudut (atas x, atas y, bawah x, bawah y) untuk pasang()."""
    T = Vector(target); sg = 1 if k == 'l' else -1
    def nilai(v): pasang(m, k, v); bpy.context.view_layer.update(); return (titik(m, f'{tulang}_{k}') - T).length + siku * (abs(v[1] - m.ln * sg) + .5 * abs(v[3])) + (.01 * max(0, v[2])) + 6 * masuk_badan(m, k)
    v = [awal[0], awal[1] or m.ln * sg, awal[2], awal[3]]; b = nilai(v); st = 24.0
    while st > .4:
        maju = False
        for i in range(4):
            for q in (st, -st):
                w = list(v); w[i] += q; n = nilai(w)
                if n < b - 1e-6: v, b, maju = w, n, True; break
        if not maju: st *= .5
    m.sisa = (titik(m, f'{tulang}_{k}') - T).length; return v
def pasang(m, k, v): m.putar('upperarm_' + k, v[0], v[1]); m.putar('lowerarm_' + k, v[2], v[3])
def campur(a, b, q): return [x + (y - x) * q for x, y in zip(a, b)]
def tempel(m, tulang, o):
    """Benda ikut tulang. Panggil setelah pose; posisi benda dibuat dalam ruang badan saat berdiri diam."""
    p = m.r.pose.bones[tulang]; o.matrix_world = m.r.matrix_world @ p.matrix @ p.bone.matrix_local.inverted()
def duduk(m, x, y, z, rz=0, maju=8, buka=5, lutut=88):
    """Duduk dengan permukaan kursi setinggi z, pinggul di (x, y)."""
    B = m.r.data.bones; m.r.rotation_euler.z = rz; m.r.location = (x, y, z + .098 * m.S - B['thigh_l'].head_local.z); m.z = m.r.location.z
    for k, q in (('l', 1), ('r', -1)): m.putar('thigh_' + k, -lutut, 0, buka * q); m.putar('calf_' + k, lutut); m.putar('foot_' + k)
    m.putar('spine_01', maju); m.putar('spine_02', maju * .5)
def berlutut(m, x, y, rz=0, maju=0):
    B = m.r.data.bones; m.r.rotation_euler.z = rz; m.z = .080 * m.S - B['calf_l'].head_local.z; m.r.location = (x, y, m.z)
    for k, q in (('l', 1), ('r', -1)): m.putar('thigh_' + k, 0, 4 * q); m.putar('calf_' + k, 88); m.putar('foot_' + k, 55)
    m.putar('spine_01', maju * .5); m.putar('spine_02', maju * .3); m.putar('spine_03', maju * .2)
