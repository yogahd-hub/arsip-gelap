"""python render.py out W S n k | frames: python render.py out W S f 1.2,3.4"""
import sys, os, json, time, bpy, scenes as Z
out, W, S, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]; os.makedirs(out, exist_ok=True); FPS = 24; NF = int(Z.TOT * FPS)
FR = [round(float(x) * FPS) for x in b.split(',')] if a == 'f' else None
if FR is None:
    n, k = int(a), int(b); B = {'s2a': 1.3, 's2b': 1.3, 's3b': 1.4, 's4b': 1.3, 's5a': 1.3, 's5b': 1.2, 's7a': 1.6, 's7b': 1.2, 's8': 1.5}; cost = []
    for f in range(NF): cost.append(B.get(next(s for s, p, q in Z.SHOTS if p <= f / FPS < q), 1))
    tot = sum(cost); acc = 0; FR = []
    for f in range(NF):
        if int(acc / tot * n) == k: FR.append(f)
        acc += cost[f]
def setel():
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = S; c.use_adaptive_sampling = False; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO'; c.denoising_prefilter = 'NONE' if hasattr(c, 'denoising_prefilter') else c.denoising_prefilter; c.denoising_quality = 'FAST' if S < 6 else 'BALANCED'; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.min_transparent_bounces = 64; c.transparent_max_bounces = 16; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False; s.render.use_persistent_data = True
    s.render.resolution_x = W; s.render.resolution_y = W * 16 // 9; s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 96; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = .35
cur = None
for f in FR:
    t = f / FPS; n, p, q = next(x for x in Z.SHOTS if x[1] <= t + 1e-6 < x[2])
    if n != cur: t0 = time.time(); u = getattr(Z, n)(q - p); setel(); cur = n; print(n, 'bangun', round(time.time() - t0, 1), flush=True)
    t0 = time.time(); u(t - p); bpy.context.scene.cycles.seed = f % 7; bpy.context.scene.render.filepath = f'{out}/{f:05d}.jpg'; bpy.ops.render.render(write_still=True); print('F', f, round(time.time() - t0, 2), flush=True)
