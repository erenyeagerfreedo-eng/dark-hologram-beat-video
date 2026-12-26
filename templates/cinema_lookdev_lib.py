"""Self-contained v4.0 Cinema Look-Dev & 4-Tier Ground-Shatter library for Blender 4.2+.

ZERO external project imports (does NOT depend on common_3d.py).
Copy this file beside any scene script inside `work/build_blender/`.
Supports AUTO GPU backend selection: OPTIX -> CUDA -> HIP -> METAL -> CPU,
and enforces `sc.render.use_persistent_data = False` for multi-frame stability.
"""
import math
import os
import random
import time

import bmesh
import bpy
from mathutils import Vector

FPS = 24


# ── Timing, Easing & Animation Helpers ────────────────────────────────────────
def frame_to_t(local_frame, t_start=0.0):
    return t_start + (local_frame - 1) / FPS


def t_to_frame(t, t_start=0.0):
    return int(round((t - t_start) * FPS)) + 1


def beat_t(m, beat_p, beat_phi):
    return beat_phi + m * beat_p


def ease_out_expo(x):
    x = max(0.0, min(1.0, x))
    return 1.0 if x >= 1.0 else 1.0 - pow(2.0, -10.0 * x)


def ease_in_expo(x):
    x = max(0.0, min(1.0, x))
    return 0.0 if x <= 0.0 else pow(2.0, 10.0 * (x - 1.0))


def smoothstep(e0, e1, x):
    if e1 == e0:
        return 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def aim_obj(obj, target, roll_deg=0.0):
    direction = Vector(target) - obj.location
    eul = direction.to_track_quat('-Z', 'Y').to_euler()
    eul.rotate_axis('Z', math.radians(roll_deg))
    obj.rotation_euler = eul


def kf_obj(obj, frame, loc=None, rot=None, scale=None, hide=None):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert('location', frame=frame)
    if rot is not None:
        obj.rotation_euler = rot
        obj.keyframe_insert('rotation_euler', frame=frame)
    if scale is not None:
        obj.scale = scale
        obj.keyframe_insert('scale', frame=frame)
    if hide is not None:
        obj.hide_render = hide
        obj.hide_viewport = hide
        obj.keyframe_insert('hide_render', frame=frame)
        obj.keyframe_insert('hide_viewport', frame=frame)


def kf_tree(root_obj, frame, hide):
    """Recursively keyframe visibility (Blender does NOT inherit hide_render!)."""
    kf_obj(root_obj, frame, hide=hide)
    for ch in root_obj.children_recursive:
        kf_obj(ch, frame, hide=hide)


def set_constant_fcurves(id_block):
    if id_block and getattr(id_block, 'animation_data', None) and id_block.animation_data.action:
        for fc in id_block.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'


def parse_cli_args(argv):
    mode = 'hq'
    if '--lookdev' in argv:
        mode = 'lookdev'
    elif '--test' in argv:
        mode = 'test'
    elif '--preview' in argv:
        mode = 'preview'
    engine = 'AUTO'
    ranges = ''
    only = None
    for a in argv:
        if a.startswith('--engine='):
            engine = a.split('=', 1)[1].upper()
        elif a.startswith('--ranges='):
            ranges = a.split('=', 1)[1]
        elif a.startswith('--only='):
            only = int(a.split('=', 1)[1])
    return mode, engine, ranges, only


def parse_ranges(ranges_str, f_min, f_max):
    frames = []
    for seg in ranges_str.split(','):
        seg = seg.strip()
        if not seg:
            continue
        if '-' in seg:
            a_s, b_s = seg.split('-', 1)
            frames.extend(range(int(a_s), int(b_s) + 1))
        else:
            frames.append(int(seg))
    return sorted(set(f for f in frames if f_min <= f <= f_max))


# ── Scene, Auto GPU Backend, Reflection World & Anamorphic Compositor ─────────
def _enable_cycles_backend(sc, engine_pref='AUTO'):
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    order = ['OPTIX', 'CUDA', 'HIP', 'METAL'] if engine_pref == 'AUTO' else [engine_pref]
    if engine_pref == 'CPU':
        sc.cycles.device = 'CPU'
        print('[ENGINE] Cycles CPU')
        return
    for backend in order:
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            devs = [d for d in prefs.devices if d.type == backend]
            if devs:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                sc.cycles.device = 'GPU'
                print(f'[ENGINE] Cycles {backend} ({devs[0].name})')
                return
        except Exception:
            continue
    sc.cycles.device = 'CPU'
    print('[ENGINE] Fallback Cycles CPU (no supported GPU backend found)')


def setup_studio_reflection_world(sc, refl_strength=2.4):
    """Camera/diffuse rays see pure black; glossy/transmission rays see warm-gold & cool-cyan softboxes."""
    world = bpy.data.worlds.new('StudioReflAbyss')
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputWorld')
    mix = nt.nodes.new('ShaderNodeMixShader')
    bg_cam = nt.nodes.new('ShaderNodeBackground')
    bg_cam.inputs['Color'].default_value = (0.0002, 0.0003, 0.0006, 1.0)
    bg_cam.inputs['Strength'].default_value = 1.0
    bg_ref = nt.nodes.new('ShaderNodeBackground')
    bg_ref.inputs['Strength'].default_value = refl_strength

    lp = nt.nodes.new('ShaderNodeLightPath')
    lp_max = nt.nodes.new('ShaderNodeMath')
    lp_max.operation = 'MAXIMUM'
    nt.links.new(lp.outputs['Is Glossy Ray'], lp_max.inputs[0])
    nt.links.new(lp.outputs['Is Transmission Ray'], lp_max.inputs[1])
    nt.links.new(lp_max.outputs['Value'], mix.inputs['Fac'])
    nt.links.new(bg_cam.outputs['Background'], mix.inputs[1])
    nt.links.new(bg_ref.outputs['Background'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])

    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0.35, -0.25, 0.45)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])

    wy = nt.nodes.new('ShaderNodeTexWave')
    wy.wave_type = 'BANDS'; wy.bands_direction = 'Y'
    wy.inputs['Scale'].default_value = 1.6; wy.inputs['Distortion'].default_value = 0.0
    nt.links.new(mp.outputs['Vector'], wy.inputs['Vector'])
    ry = nt.nodes.new('ShaderNodeValToRGB')
    ry.color_ramp.elements[0].position = 0.72; ry.color_ramp.elements[0].color = (0, 0, 0, 1)
    ry.color_ramp.elements[1].position = 0.94; ry.color_ramp.elements[1].color = (1.0, 0.74, 0.32, 1)
    nt.links.new(wy.outputs['Fac'], ry.inputs['Fac'])

    wx = nt.nodes.new('ShaderNodeTexWave')
    wx.wave_type = 'BANDS'; wx.bands_direction = 'X'
    wx.inputs['Scale'].default_value = 1.2; wx.inputs['Distortion'].default_value = 0.0
    nt.links.new(mp.outputs['Vector'], wx.inputs['Vector'])
    rx = nt.nodes.new('ShaderNodeValToRGB')
    rx.color_ramp.elements[0].position = 0.80; rx.color_ramp.elements[0].color = (0, 0, 0, 1)
    rx.color_ramp.elements[1].position = 0.97; rx.color_ramp.elements[1].color = (0.28, 0.76, 1.0, 1)
    nt.links.new(wx.outputs['Fac'], rx.inputs['Fac'])

    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    z_sub = nt.nodes.new('ShaderNodeMath'); z_sub.operation = 'SUBTRACT'; z_sub.inputs[1].default_value = 0.18
    nt.links.new(sep.outputs['Z'], z_sub.inputs[0])
    z_abs = nt.nodes.new('ShaderNodeMath'); z_abs.operation = 'ABSOLUTE'
    nt.links.new(z_sub.outputs['Value'], z_abs.inputs[0])
    z_band = nt.nodes.new('ShaderNodeMapRange')
    z_band.inputs['From Min'].default_value = 0.0; z_band.inputs['From Max'].default_value = 0.06
    z_band.inputs['To Min'].default_value = 1.0; z_band.inputs['To Max'].default_value = 0.0; z_band.clamp = True
    nt.links.new(z_abs.outputs['Value'], z_band.inputs['Value'])
    hz = nt.nodes.new('ShaderNodeMix'); hz.data_type = 'RGBA'
    hz.inputs[6].default_value = (0, 0, 0, 1); hz.inputs[7].default_value = (1.0, 0.86, 0.48, 1)
    nt.links.new(z_band.outputs['Result'], hz.inputs['Factor'])

    add1 = nt.nodes.new('ShaderNodeMix'); add1.data_type = 'RGBA'; add1.blend_type = 'ADD'; add1.inputs['Factor'].default_value = 1.0
    nt.links.new(ry.outputs['Color'], add1.inputs[6]); nt.links.new(rx.outputs['Color'], add1.inputs[7])
    add2 = nt.nodes.new('ShaderNodeMix'); add2.data_type = 'RGBA'; add2.blend_type = 'ADD'; add2.inputs['Factor'].default_value = 1.0
    nt.links.new(add1.outputs[2], add2.inputs[6]); nt.links.new(hz.outputs[2], add2.inputs[7])
    nt.links.new(add2.outputs[2], bg_ref.inputs['Color'])
    sc.world = world


def setup_cycles_scene(total_frames, t_start=0.0, frame_start=1, beats=None,
                       mode='hq', engine_pref='AUTO', exposure=-0.16, distort=-0.022):
    beats = beats or []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start = frame_start
    sc.frame_end = frame_start + total_frames - 1
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'

    if mode == 'lookdev':
        res, spp, thr = (1920, 1080), 20, 0.042
    elif mode == 'test':
        res, spp, thr = (1280, 720), 10, 0.055
    elif mode == 'preview':
        res, spp, thr = (640, 360), 3, 0.08
    else:
        res, spp, thr = (1280, 720), 14, 0.055

    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.36
    sc.render.use_persistent_data = False  # Critical stability guard

    try:
        sc.view_settings.view_transform = 'AgX'
        try:
            sc.view_settings.look = 'AgX - Punchy'
        except Exception:
            sc.view_settings.look = 'None'
    except Exception:
        sc.view_settings.view_transform = 'Filmic'
        sc.view_settings.look = 'Very High Contrast'
    sc.view_settings.exposure = exposure
    sc.view_settings.gamma = 1.0

    _enable_cycles_backend(sc, engine_pref)
    sc.cycles.samples = spp
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = thr
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 5
    sc.cycles.transparent_max_bounces = 12
    sc.cycles.volume_bounces = 0
    sc.cycles.sample_clamp_indirect = 9.0

    setup_studio_reflection_world(sc, refl_strength=2.4)

    # Dual FOG_GLOW + Anamorphic horizontal STREAKS + beat-spiked Lensdist (Blender 4.2 indices [1]/[2])
    sc.use_nodes = True
    nt = sc.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new('CompositorNodeRLayers')
    g1 = nt.nodes.new('CompositorNodeGlare')
    g1.glare_type = 'FOG_GLOW'; g1.quality = 'HIGH'; g1.threshold = 1.85; g1.mix = -0.62; g1.size = 8
    g2 = nt.nodes.new('CompositorNodeGlare')
    g2.glare_type = 'FOG_GLOW'; g2.quality = 'HIGH'; g2.threshold = 5.5; g2.mix = -0.72; g2.size = 6
    sk = nt.nodes.new('CompositorNodeGlare')
    sk.glare_type = 'STREAKS'; sk.quality = 'HIGH'; sk.streaks = 2; sk.angle_offset = 0.0
    sk.fade = 0.88; sk.color_modulation = 0.18; sk.threshold = 5.2; sk.mix = -0.76
    lens = nt.nodes.new('CompositorNodeLensdist')
    lens.use_fit = True
    lens.inputs[1].default_value = distort
    comp = nt.nodes.new('CompositorNodeComposite')
    nt.links.new(rl.outputs['Image'], g1.inputs['Image'])
    nt.links.new(g1.outputs['Image'], g2.inputs['Image'])
    nt.links.new(g2.outputs['Image'], sk.inputs['Image'])
    nt.links.new(sk.outputs['Image'], lens.inputs['Image'])
    nt.links.new(lens.outputs['Image'], comp.inputs['Image'])

    for lf in range(1, total_frames + 1):
        gf = frame_start + lf - 1
        t = frame_to_t(lf, t_start)
        dv = bump_d = 0.0
        for bt, amp, dec, disp in beats:
            dt = t - bt
            if -0.01 <= dt < 0.16:
                k = max(0.0, 1.0 - max(0.0, dt) / 0.16) ** 2.0
                dv = max(dv, disp * k)
                bump_d = max(bump_d, -0.014 * (amp / 2.2) * k)
        lens.inputs[2].default_value = dv
        lens.inputs[1].default_value = distort + bump_d
        lens.inputs[2].keyframe_insert('default_value', frame=gf)
        lens.inputs[1].keyframe_insert('default_value', frame=gf)
    return sc


# ── Core Cinema Materials ─────────────────────────────────────────────────────
def make_pure_emit_mat(name, rgb, strength=12.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*rgb, 1.0)
    em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return mat


def make_obsidian_metal_title_mat(name, edge_rgb=(1.0, 0.72, 0.16), hot_rgb=(1.0, 0.95, 0.68),
                                  base_rgb=(0.022, 0.017, 0.011), edge_emit=8.4, face_emit=0.26, bevel_radius=0.044):
    """Dark brushed obsidian-titanium hero typography w/ razor ShaderNodeBevel edges."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (*base_rgb, 1.0)
    bsdf.inputs['Metallic'].default_value = 0.96
    bsdf.inputs['IOR'].default_value = 1.60
    bsdf.inputs['Coat Weight'].default_value = 0.45
    bsdf.inputs['Coat Roughness'].default_value = 0.10

    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (18.0, 2.2, 18.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    brush = nt.nodes.new('ShaderNodeTexNoise')
    brush.inputs['Scale'].default_value = 4.5; brush.inputs['Detail'].default_value = 10.0; brush.inputs['Roughness'].default_value = 0.68
    nt.links.new(mp.outputs['Vector'], brush.inputs['Vector'])
    rmap = nt.nodes.new('ShaderNodeMapRange')
    rmap.inputs['From Min'].default_value = 0.25; rmap.inputs['From Max'].default_value = 0.78
    rmap.inputs['To Min'].default_value = 0.12; rmap.inputs['To Max'].default_value = 0.28; rmap.clamp = True
    nt.links.new(brush.outputs['Fac'], rmap.inputs['Value'])
    nt.links.new(rmap.outputs['Result'], bsdf.inputs['Roughness'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.14; bump.inputs['Distance'].default_value = 0.012
    nt.links.new(brush.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    geom = nt.nodes.new('ShaderNodeNewGeometry')
    bev = nt.nodes.new('ShaderNodeBevel'); bev.samples = 4; bev.inputs['Radius'].default_value = bevel_radius
    dot = nt.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    nt.links.new(geom.outputs['Normal'], dot.inputs[0]); nt.links.new(bev.outputs['Normal'], dot.inputs[1])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(dot.outputs['Value'], inv.inputs[1])
    bmap = nt.nodes.new('ShaderNodeMapRange')
    bmap.inputs['From Min'].default_value = 0.015; bmap.inputs['From Max'].default_value = 0.22
    bmap.inputs['To Min'].default_value = 0.0; bmap.inputs['To Max'].default_value = 1.0; bmap.clamp = True
    nt.links.new(inv.outputs['Value'], bmap.inputs['Value'])
    bpow = nt.nodes.new('ShaderNodeMath'); bpow.operation = 'POWER'; bpow.inputs[1].default_value = 0.75; bpow.use_clamp = True
    nt.links.new(bmap.outputs['Result'], bpow.inputs[0])

    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.32
    nt.links.new(bump.outputs['Normal'], lw.inputs['Normal'])
    fp = nt.nodes.new('ShaderNodeMath'); fp.operation = 'POWER'; fp.inputs[1].default_value = 3.6; fp.use_clamp = True
    nt.links.new(lw.outputs['Facing'], fp.inputs[0])
    fm = nt.nodes.new('ShaderNodeMath'); fm.operation = 'MULTIPLY'; fm.inputs[1].default_value = 0.65
    nt.links.new(fp.outputs['Value'], fm.inputs[0])
    mask = nt.nodes.new('ShaderNodeMath'); mask.operation = 'MAXIMUM'; mask.use_clamp = True
    nt.links.new(bpow.outputs['Value'], mask.inputs[0]); nt.links.new(fm.outputs['Value'], mask.inputs[1])

    ecol = nt.nodes.new('ShaderNodeMix'); ecol.data_type = 'RGBA'
    ecol.inputs[6].default_value = (*edge_rgb, 1.0); ecol.inputs[7].default_value = (*hot_rgb, 1.0)
    nt.links.new(mask.outputs['Value'], ecol.inputs['Factor']); nt.links.new(ecol.outputs[2], bsdf.inputs['Emission Color'])
    emul = nt.nodes.new('ShaderNodeMath'); emul.operation = 'MULTIPLY'; emul.inputs[1].default_value = edge_emit
    nt.links.new(mask.outputs['Value'], emul.inputs[0])
    eadd = nt.nodes.new('ShaderNodeMath'); eadd.operation = 'ADD'; eadd.inputs[1].default_value = face_emit
    nt.links.new(emul.outputs['Value'], eadd.inputs[0]); nt.links.new(eadd.outputs['Value'], bsdf.inputs['Emission Strength'])
    return mat


def make_energy_crystal_title_mat(name, core_tint=(0.08, 0.06, 0.02), rim_rgb=(1.0, 0.80, 0.30),
                                  hot_rgb=(1.0, 0.96, 0.78), core_opacity=0.34, rim_emit=8.2, bevel_radius=0.040):
    """Deep translucent energy crystal for Latin/numerals/emblems (use obsidian metal for dense CJK)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    mix = nt.nodes.new('ShaderNodeMixShader')
    transp = nt.nodes.new('ShaderNodeBsdfTransparent')
    core = nt.nodes.new('ShaderNodeBsdfPrincipled')
    core.inputs['Base Color'].default_value = (*core_tint, 1.0)
    core.inputs['Metallic'].default_value = 0.85; core.inputs['Roughness'].default_value = 0.14
    core.inputs['Coat Weight'].default_value = 0.45; core.inputs['Coat Roughness'].default_value = 0.08
    emit = nt.nodes.new('ShaderNodeEmission')
    add_sh = nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(core.outputs['BSDF'], add_sh.inputs[0]); nt.links.new(emit.outputs['Emission'], add_sh.inputs[1])
    nt.links.new(transp.outputs['BSDF'], mix.inputs[1]); nt.links.new(add_sh.outputs['Shader'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])

    tc = nt.nodes.new('ShaderNodeTexCoord')
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.feature = 'F1'; vor.inputs['Scale'].default_value = 48.0
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    dust = nt.nodes.new('ShaderNodeValToRGB')
    dust.color_ramp.elements[0].position = 0.0; dust.color_ramp.elements[0].color = (1, 1, 1, 1)
    dust.color_ramp.elements[1].position = 0.22; dust.color_ramp.elements[1].color = (0, 0, 0, 1)
    nt.links.new(vor.outputs['Distance'], dust.inputs['Fac'])

    geom = nt.nodes.new('ShaderNodeNewGeometry')
    bev = nt.nodes.new('ShaderNodeBevel'); bev.samples = 4; bev.inputs['Radius'].default_value = bevel_radius
    dot = nt.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    nt.links.new(geom.outputs['Normal'], dot.inputs[0]); nt.links.new(bev.outputs['Normal'], dot.inputs[1])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(dot.outputs['Value'], inv.inputs[1])
    bmap = nt.nodes.new('ShaderNodeMapRange')
    bmap.inputs['From Min'].default_value = 0.014; bmap.inputs['From Max'].default_value = 0.20
    bmap.inputs['To Min'].default_value = 0.0; bmap.inputs['To Max'].default_value = 1.0; bmap.clamp = True
    nt.links.new(inv.outputs['Value'], bmap.inputs['Value'])

    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.36
    fp = nt.nodes.new('ShaderNodeMath'); fp.operation = 'POWER'; fp.inputs[1].default_value = 2.6; fp.use_clamp = True
    nt.links.new(lw.outputs['Facing'], fp.inputs[0])
    rim = nt.nodes.new('ShaderNodeMath'); rim.operation = 'MAXIMUM'; rim.use_clamp = True
    nt.links.new(bmap.outputs['Result'], rim.inputs[0]); nt.links.new(fp.outputs['Value'], rim.inputs[1])

    dop = nt.nodes.new('ShaderNodeMath'); dop.operation = 'MULTIPLY'; dop.inputs[1].default_value = 0.28
    nt.links.new(dust.outputs['Color'], dop.inputs[0])
    oadd = nt.nodes.new('ShaderNodeMath'); oadd.operation = 'ADD'; oadd.inputs[1].default_value = core_opacity
    nt.links.new(dop.outputs['Value'], oadd.inputs[0])
    omax = nt.nodes.new('ShaderNodeMath'); omax.operation = 'MAXIMUM'; omax.use_clamp = True
    nt.links.new(rim.outputs['Value'], omax.inputs[0]); nt.links.new(oadd.outputs['Value'], omax.inputs[1])
    nt.links.new(omax.outputs['Value'], mix.inputs['Fac'])

    cmix = nt.nodes.new('ShaderNodeMix'); cmix.data_type = 'RGBA'
    cmix.inputs[6].default_value = (*rim_rgb, 1.0); cmix.inputs[7].default_value = (*hot_rgb, 1.0)
    nt.links.new(rim.outputs['Value'], cmix.inputs['Factor']); nt.links.new(cmix.outputs[2], emit.inputs['Color'])
    dem = nt.nodes.new('ShaderNodeMath'); dem.operation = 'MULTIPLY'; dem.inputs[1].default_value = 0.42
    nt.links.new(dust.outputs['Color'], dem.inputs[0])
    esum = nt.nodes.new('ShaderNodeMath'); esum.operation = 'ADD'
    nt.links.new(rim.outputs['Value'], esum.inputs[0]); nt.links.new(dem.outputs['Value'], esum.inputs[1])
    estr = nt.nodes.new('ShaderNodeMath'); estr.operation = 'MULTIPLY'; estr.inputs[1].default_value = rim_emit
    nt.links.new(esum.outputs['Value'], estr.inputs[0]); nt.links.new(estr.outputs['Value'], emit.inputs['Strength'])
    return mat


def make_optical_filament_mat(name, rgb=(1.0, 0.80, 0.30), hot_rgb=(1.0, 0.96, 0.78),
                              strength=3.6, wave_scale=2.2, base_op=0.28):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    mix = nt.nodes.new('ShaderNodeMixShader')
    transp = nt.nodes.new('ShaderNodeBsdfTransparent')
    emit = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(transp.outputs['BSDF'], mix.inputs[1]); nt.links.new(emit.outputs['Emission'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])

    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.42
    fp = nt.nodes.new('ShaderNodeMath'); fp.operation = 'POWER'; fp.inputs[1].default_value = 1.6; fp.use_clamp = True
    nt.links.new(lw.outputs['Facing'], fp.inputs[0])
    oadd = nt.nodes.new('ShaderNodeMath'); oadd.operation = 'ADD'; oadd.inputs[1].default_value = base_op; oadd.use_clamp = True
    nt.links.new(fp.outputs['Value'], oadd.inputs[0]); nt.links.new(oadd.outputs['Value'], mix.inputs['Fac'])

    tc = nt.nodes.new('ShaderNodeTexCoord')
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'
    wv.inputs['Scale'].default_value = wave_scale; wv.inputs['Distortion'].default_value = 0.6
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    wmap = nt.nodes.new('ShaderNodeMapRange')
    wmap.inputs['From Min'].default_value = 0.15; wmap.inputs['From Max'].default_value = 0.95
    wmap.inputs['To Min'].default_value = 0.55; wmap.inputs['To Max'].default_value = 1.55; wmap.clamp = True
    nt.links.new(wv.outputs['Fac'], wmap.inputs['Value'])

    cmix = nt.nodes.new('ShaderNodeMix'); cmix.data_type = 'RGBA'
    cmix.inputs[6].default_value = (*rgb, 1.0); cmix.inputs[7].default_value = (*hot_rgb, 1.0)
    nt.links.new(fp.outputs['Value'], cmix.inputs['Factor']); nt.links.new(cmix.outputs[2], emit.inputs['Color'])
    m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'
    nt.links.new(oadd.outputs['Value'], m1.inputs[0]); nt.links.new(wmap.outputs['Result'], m1.inputs[1])
    m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = strength
    nt.links.new(m1.outputs['Value'], m2.inputs[0]); nt.links.new(m2.outputs['Value'], emit.inputs['Strength'])
    return mat


def make_wide_pulse_ground_mat(name='WidePulseGround', crack_rgb=(1.0, 0.62, 0.14), vor_scale=0.36, radial_fade=14.5):
    """Pitch-black matte basalt arena floor with dual-layer molten cracks & shockwave inputs."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.0001, 0.0001, 0.0002, 1.0)
    bsdf.inputs['Metallic'].default_value = 0.03; bsdf.inputs['IOR'].default_value = 1.48
    bsdf.inputs['Specular IOR Level'].default_value = 0.05
    bsdf.inputs['Coat Weight'].default_value = 0.02; bsdf.inputs['Coat Roughness'].default_value = 0.44

    tc = nt.nodes.new('ShaderNodeTexCoord')
    rn = nt.nodes.new('ShaderNodeTexNoise'); rn.inputs['Scale'].default_value = 6.2; rn.inputs['Detail'].default_value = 8.0; rn.inputs['Roughness'].default_value = 0.66
    nt.links.new(tc.outputs['Object'], rn.inputs['Vector'])
    rmap = nt.nodes.new('ShaderNodeMapRange')
    rmap.inputs['From Min'].default_value = 0.24; rmap.inputs['From Max'].default_value = 0.78
    rmap.inputs['To Min'].default_value = 0.48; rmap.inputs['To Max'].default_value = 0.70
    nt.links.new(rn.outputs['Fac'], rmap.inputs['Value']); nt.links.new(rmap.outputs['Result'], bsdf.inputs['Roughness'])
    brock = nt.nodes.new('ShaderNodeBump'); brock.inputs['Strength'].default_value = 0.34; brock.inputs['Distance'].default_value = 0.06
    nt.links.new(rn.outputs['Fac'], brock.inputs['Height'])

    wn = nt.nodes.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 1.15; wn.inputs['Detail'].default_value = 4.0
    nt.links.new(tc.outputs['Object'], wn.inputs['Vector'])
    vs = nt.nodes.new('ShaderNodeVectorMath'); vs.operation = 'SCALE'; vs.inputs['Scale'].default_value = 0.30
    nt.links.new(wn.outputs['Color'], vs.inputs[0])
    va = nt.nodes.new('ShaderNodeVectorMath'); va.operation = 'ADD'
    nt.links.new(tc.outputs['Object'], va.inputs[0]); nt.links.new(vs.outputs['Vector'], va.inputs[1])
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.feature = 'DISTANCE_TO_EDGE'; vor.inputs['Scale'].default_value = vor_scale
    nt.links.new(va.outputs['Vector'], vor.inputs['Vector'])

    cr_core = nt.nodes.new('ShaderNodeValToRGB')
    cr_core.color_ramp.elements[0].position = 0.0; cr_core.color_ramp.elements[0].color = (1, 1, 1, 1)
    cr_core.color_ramp.elements[1].position = 0.008; cr_core.color_ramp.elements[1].color = (0, 0, 0, 1)
    nt.links.new(vor.outputs['Distance'], cr_core.inputs['Fac'])
    cr_halo = nt.nodes.new('ShaderNodeValToRGB')
    cr_halo.color_ramp.elements[0].position = 0.0; cr_halo.color_ramp.elements[0].color = (0.72, 0.72, 0.72, 1)
    cr_halo.color_ramp.elements[1].position = 0.026; cr_halo.color_ramp.elements[1].color = (0, 0, 0, 1)
    nt.links.new(vor.outputs['Distance'], cr_halo.inputs['Fac'])

    invc = nt.nodes.new('ShaderNodeMath'); invc.operation = 'SUBTRACT'; invc.inputs[0].default_value = 1.0
    nt.links.new(cr_halo.outputs['Color'], invc.inputs[1])
    bt = nt.nodes.new('ShaderNodeBump'); bt.inputs['Strength'].default_value = 0.88; bt.inputs['Distance'].default_value = 0.18
    nt.links.new(invc.outputs['Value'], bt.inputs['Height']); nt.links.new(brock.outputs['Normal'], bt.inputs['Normal'])
    nt.links.new(bt.outputs['Normal'], bsdf.inputs['Normal'])

    hs = nt.nodes.new('ShaderNodeMath'); hs.operation = 'MULTIPLY'; hs.inputs[1].default_value = 0.55
    nt.links.new(cr_halo.outputs['Color'], hs.inputs[0])
    comb = nt.nodes.new('ShaderNodeMath'); comb.operation = 'MAXIMUM'
    nt.links.new(cr_core.outputs['Color'], comb.inputs[0]); nt.links.new(hs.outputs['Value'], comb.inputs[1])

    vlen = nt.nodes.new('ShaderNodeVectorMath'); vlen.operation = 'LENGTH'; nt.links.new(tc.outputs['Object'], vlen.inputs[0])
    rfade = nt.nodes.new('ShaderNodeMapRange')
    rfade.inputs['From Min'].default_value = 3.5; rfade.inputs['From Max'].default_value = radial_fade
    rfade.inputs['To Min'].default_value = 1.0; rfade.inputs['To Max'].default_value = 0.0; rfade.clamp = True
    nt.links.new(vlen.outputs['Value'], rfade.inputs['Value'])

    wave_r = nt.nodes.new('ShaderNodeValue'); wave_r.outputs[0].default_value = -5.0
    wave_amp = nt.nodes.new('ShaderNodeValue'); wave_amp.outputs[0].default_value = 0.0
    base_em = nt.nodes.new('ShaderNodeValue'); base_em.outputs[0].default_value = 1.25
    wsub = nt.nodes.new('ShaderNodeMath'); wsub.operation = 'SUBTRACT'
    nt.links.new(vlen.outputs['Value'], wsub.inputs[0]); nt.links.new(wave_r.outputs[0], wsub.inputs[1])
    wabs = nt.nodes.new('ShaderNodeMath'); wabs.operation = 'ABSOLUTE'; nt.links.new(wsub.outputs['Value'], wabs.inputs[0])
    wband = nt.nodes.new('ShaderNodeMapRange')
    wband.inputs['From Min'].default_value = 0.0; wband.inputs['From Max'].default_value = 2.4
    wband.inputs['To Min'].default_value = 1.0; wband.inputs['To Max'].default_value = 0.0; wband.clamp = True
    nt.links.new(wabs.outputs['Value'], wband.inputs['Value'])
    wmul = nt.nodes.new('ShaderNodeMath'); wmul.operation = 'MULTIPLY'
    nt.links.new(wband.outputs['Result'], wmul.inputs[0]); nt.links.new(wave_amp.outputs[0], wmul.inputs[1])
    eadd = nt.nodes.new('ShaderNodeMath'); eadd.operation = 'ADD'
    nt.links.new(base_em.outputs[0], eadd.inputs[0]); nt.links.new(wmul.outputs['Value'], eadd.inputs[1])
    c1 = nt.nodes.new('ShaderNodeMath'); c1.operation = 'MULTIPLY'
    nt.links.new(comb.outputs['Value'], c1.inputs[0]); nt.links.new(rfade.outputs['Result'], c1.inputs[1])
    cf = nt.nodes.new('ShaderNodeMath'); cf.operation = 'MULTIPLY'
    nt.links.new(c1.outputs['Value'], cf.inputs[0]); nt.links.new(eadd.outputs['Value'], cf.inputs[1])

    em_col = nt.nodes.new('ShaderNodeRGB'); em_col.outputs[0].default_value = (*crack_rgb, 1.0)
    cmix = nt.nodes.new('ShaderNodeMix'); cmix.data_type = 'RGBA'; cmix.inputs[7].default_value = (1.0, 0.96, 0.86, 1.0)
    nt.links.new(cr_core.outputs['Color'], cmix.inputs['Factor']); nt.links.new(em_col.outputs[0], cmix.inputs[6])
    nt.links.new(cmix.outputs[2], bsdf.inputs['Emission Color'])
    nt.links.new(cf.outputs['Value'], bsdf.inputs['Emission Strength'])
    return mat, em_col.outputs[0], base_em.outputs[0], wave_r.outputs[0], wave_amp.outputs[0]


def make_heaving_slab_mat(name, edge_rgb=(1.0, 0.68, 0.18), edge_emit=5.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.001, 0.001, 0.002, 1.0)
    bsdf.inputs['Metallic'].default_value = 0.22; bsdf.inputs['Roughness'].default_value = 0.46
    bsdf.inputs['Specular IOR Level'].default_value = 0.08; bsdf.inputs['Coat Weight'].default_value = 0.03
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    bev = nt.nodes.new('ShaderNodeBevel'); bev.samples = 4; bev.inputs['Radius'].default_value = 0.030
    dot = nt.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    nt.links.new(geom.outputs['Normal'], dot.inputs[0]); nt.links.new(bev.outputs['Normal'], dot.inputs[1])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(dot.outputs['Value'], inv.inputs[1])
    bmap = nt.nodes.new('ShaderNodeMapRange')
    bmap.inputs['From Min'].default_value = 0.05; bmap.inputs['From Max'].default_value = 0.36
    bmap.inputs['To Min'].default_value = 0.0; bmap.inputs['To Max'].default_value = 1.0; bmap.clamp = True
    nt.links.new(inv.outputs['Value'], bmap.inputs['Value'])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geom.outputs['Normal'], sep.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeMath'); nz.operation = 'MULTIPLY'; nz.inputs[1].default_value = -1.0
    nt.links.new(sep.outputs['Z'], nz.inputs[0])
    under = nt.nodes.new('ShaderNodeMapRange')
    under.inputs['From Min'].default_value = 0.35; under.inputs['From Max'].default_value = 0.92
    under.inputs['To Min'].default_value = 0.0; under.inputs['To Max'].default_value = 0.025; under.clamp = True
    nt.links.new(nz.outputs['Value'], under.inputs['Value'])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.use_clamp = True
    nt.links.new(bmap.outputs['Result'], mx.inputs[0]); nt.links.new(under.outputs['Result'], mx.inputs[1])
    em_col = nt.nodes.new('ShaderNodeRGB'); em_col.outputs[0].default_value = (*edge_rgb, 1.0)
    nt.links.new(em_col.outputs[0], bsdf.inputs['Emission Color'])
    emul = nt.nodes.new('ShaderNodeMath'); emul.operation = 'MULTIPLY'; emul.inputs[1].default_value = edge_emit
    nt.links.new(mx.outputs['Value'], emul.inputs[0]); nt.links.new(emul.outputs['Value'], bsdf.inputs['Emission Strength'])
    return mat, em_col.outputs[0]


def make_shatter_chunk_mat(name, rim_rgb=(1.0, 0.72, 0.24), rim_emit=5.2):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (0.003, 0.003, 0.004, 1.0)
    bsdf.inputs['Metallic'].default_value = 0.28; bsdf.inputs['Roughness'].default_value = 0.36
    bsdf.inputs['Specular IOR Level'].default_value = 0.18
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    bev = nt.nodes.new('ShaderNodeBevel'); bev.samples = 4; bev.inputs['Radius'].default_value = 0.028
    dot = nt.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    nt.links.new(geom.outputs['Normal'], dot.inputs[0]); nt.links.new(bev.outputs['Normal'], dot.inputs[1])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(dot.outputs['Value'], inv.inputs[1])
    bmap = nt.nodes.new('ShaderNodeMapRange')
    bmap.inputs['From Min'].default_value = 0.06; bmap.inputs['From Max'].default_value = 0.36
    bmap.inputs['To Min'].default_value = 0.0; bmap.inputs['To Max'].default_value = 1.0; bmap.clamp = True
    nt.links.new(inv.outputs['Value'], bmap.inputs['Value'])
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.34
    fp = nt.nodes.new('ShaderNodeMath'); fp.operation = 'POWER'; fp.inputs[1].default_value = 3.8
    nt.links.new(lw.outputs['Facing'], fp.inputs[0])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.use_clamp = True
    nt.links.new(bmap.outputs['Result'], mx.inputs[0]); nt.links.new(fp.outputs['Value'], mx.inputs[1])
    em_col = nt.nodes.new('ShaderNodeRGB'); em_col.outputs[0].default_value = (*rim_rgb, 1.0)
    nt.links.new(em_col.outputs[0], bsdf.inputs['Emission Color'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = rim_emit
    nt.links.new(mx.outputs['Value'], mul.inputs[0]); nt.links.new(mul.outputs['Value'], bsdf.inputs['Emission Strength'])
    return mat, em_col.outputs[0]


# ── Geometry & 4-Tier Multi-Scale Ground Shatter Builders ─────────────────────
def add_text_font(text, font_path, loc, rot, size, extrude, bevel, mat,
                  align_x='CENTER', align_y='CENTER', space_char=1.05, space_line=1.0, bevel_res=4):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    ob = bpy.context.object
    ob.data.body = text
    if font_path and os.path.isfile(font_path):
        ob.data.font = bpy.data.fonts.load(font_path, check_existing=True)
    ob.data.size = size
    ob.data.align_x = align_x; ob.data.align_y = align_y
    ob.data.extrude = extrude; ob.data.bevel_depth = bevel; ob.data.bevel_resolution = bevel_res
    ob.data.space_character = space_char; ob.data.space_line = space_line
    ob.data.materials.append(mat)
    return ob


def build_flat_wide_arena(name, mat, size=42.0, loc=(0.0, 0.4, 0.0), coll=None):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=84, y_subdivisions=84, size=size, location=loc)
    g = bpy.context.object; g.name = name
    for v in g.data.vertices:
        r = math.hypot(v.co.x, v.co.y)
        v.co.z = -0.44 * math.exp(-(r / 2.4) ** 2.4) + 0.16 * math.exp(-((r - 3.3) / 1.1) ** 2.0) + 0.025 * math.sin(v.co.x * 1.1) * math.cos(v.co.y * 1.0)
    g.data.update(); bpy.ops.object.shade_smooth(); g.data.materials.append(mat)
    if coll is not None:
        if g.name in bpy.context.scene.collection.objects:
            bpy.context.scene.collection.objects.unlink(g)
        coll.objects.link(g)
    return g


def build_atmo_glow_card(coll, loc=(0.0, 9.2, 2.4), scale=(26.0, 14.5, 1.0), rgb=(1.0, 0.68, 0.22), strength=0.16):
    mat = bpy.data.materials.new('AtmoGlowCardMat')
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    mix = nt.nodes.new('ShaderNodeMixShader')
    transp = nt.nodes.new('ShaderNodeBsdfTransparent')
    emit = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(transp.outputs['BSDF'], mix.inputs[1]); nt.links.new(emit.outputs['Emission'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sub = nt.nodes.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = (0.5, 0.5, 0.0)
    nt.links.new(tc.outputs['UV'], sub.inputs[0])
    vl = nt.nodes.new('ShaderNodeVectorMath'); vl.operation = 'LENGTH'; nt.links.new(sub.outputs['Vector'], vl.inputs[0])
    fall = nt.nodes.new('ShaderNodeMapRange')
    fall.inputs['From Min'].default_value = 0.0; fall.inputs['From Max'].default_value = 0.46
    fall.inputs['To Min'].default_value = 1.0; fall.inputs['To Max'].default_value = 0.0; fall.clamp = True
    nt.links.new(vl.outputs['Value'], fall.inputs['Value'])
    fp = nt.nodes.new('ShaderNodeMath'); fp.operation = 'POWER'; fp.inputs[1].default_value = 2.6
    nt.links.new(fall.outputs['Result'], fp.inputs[0])
    col = nt.nodes.new('ShaderNodeRGB'); col.outputs[0].default_value = (*rgb, 1.0)
    sv = nt.nodes.new('ShaderNodeValue'); sv.outputs[0].default_value = strength
    nt.links.new(col.outputs[0], emit.inputs['Color']); nt.links.new(sv.outputs[0], emit.inputs['Strength'])
    nt.links.new(fp.outputs['Value'], mix.inputs['Fac'])
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc, rotation=(math.pi * 0.5, 0.0, 0.0))
    card = bpy.context.object; card.name = 'AtmoGlowCard'; card.scale = scale; card.data.materials.append(mat)
    if card.name in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.unlink(card)
    coll.objects.link(card)
    return card, col.outputs[0], sv.outputs[0]


def make_rock_slab_mesh(name, seed, radius=1.0, thickness=0.22, jag=0.38):
    rng = random.Random(seed)
    bm = bmesh.new(); n = rng.randint(6, 9); top_v, bot_v = [], []
    for i in range(n):
        ang = (i / n) * math.tau + rng.uniform(-0.22, 0.22)
        rr = radius * rng.uniform(1.0 - jag, 1.0 + jag)
        x = math.cos(ang) * rr; y = math.sin(ang) * rr * rng.uniform(0.65, 1.15)
        zt = thickness * 0.5 * rng.uniform(0.75, 1.35); zb = -thickness * 0.5 * rng.uniform(0.75, 1.35)
        top_v.append(bm.verts.new((x, y, zt)))
        bot_v.append(bm.verts.new((x * rng.uniform(0.92, 1.08), y * rng.uniform(0.92, 1.08), zb)))
    bm.faces.new(top_v); bm.faces.new(list(reversed(bot_v)))
    for i in range(n):
        j = (i + 1) % n; bm.faces.new([top_v[i], top_v[j], bot_v[j], bot_v[i]])
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return me


def make_sharp_chunk_mesh(name, seed, radius=1.0, aspect=(1.0, 0.84, 0.62), jag=0.48):
    rng = random.Random(seed)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=radius)
    for v in bm.verts:
        f = rng.uniform(1.0 - jag, 1.0 + jag)
        v.co.x *= f * aspect[0]; v.co.y *= f * aspect[1]; v.co.z *= f * aspect[2]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return me


def add_4tier_shatter_burst(prefix, color_rgb, kick_times, t_start, frame_start, total_frames,
                           t_win_start, t_win_end, coll, pre_lead=0.020, center_xy=(0.0, 0.4), origin_z=0.06,
                           slab_count=28, heavy_n=24, splinter_n=48, spark_n=180, seed=101):
    """Build all 4 tiers of beat-synced ground shatter (heaving slabs + chunks + splinters + pinpoint sparks)."""
    slab_mat, _ = make_heaving_slab_mat(f'{prefix}_SlabM', edge_rgb=color_rgb, edge_emit=5.5)
    chunk_mat, _ = make_shatter_chunk_mat(f'{prefix}_ChunkM', rim_rgb=color_rgb, rim_emit=5.2)
    spark_rgb = tuple(min(1.0, c * 1.05 + 0.12) for c in color_rgb)
    spark_mat = make_pure_emit_mat(f'{prefix}_SparkM', spark_rgb, strength=18.5)

    # Tier 1: Heaving polygonal basalt slabs (keep front center camera corridor clear)
    rng = random.Random(seed)
    s_meshes = [make_rock_slab_mesh(f'{prefix}_SM{k}', seed + 20 + k) for k in range(6)]
    for m in s_meshes:
        m.materials.append(slab_mat)
    slabs = []
    n_in = min(12, slab_count // 2)
    for i in range(slab_count):
        ri = 0 if i < n_in else 1
        ang = (i / (n_in if ri == 0 else max(1, slab_count - n_in))) * math.tau + rng.uniform(-0.18, 0.18)
        if -math.pi * 0.72 < ang < -math.pi * 0.28:
            ang = -math.pi * 0.76 - rng.uniform(0.0, 0.22) if (i % 2 == 0) else -math.pi * 0.24 + rng.uniform(0.0, 0.22)
        rr = rng.uniform(2.7, 4.4) if ri == 0 else rng.uniform(4.6, 7.6)
        x = center_xy[0] + math.cos(ang) * rr; y = center_xy[1] + math.sin(ang) * rr * 0.78
        rad = rng.uniform(0.60, 1.24); thick = rng.uniform(0.16, 0.28) / 0.22
        z0 = origin_z - 0.18; z_up = z0 + rng.uniform(0.30, 0.72)
        tilt_max = math.radians(rng.uniform(18.0, 44.0))
        ob = bpy.data.objects.new(f'{prefix}_Slab_{i}', s_meshes[i % 6]); coll.objects.link(ob)
        slabs.append((ob, x, y, z0, z_up, tilt_max, Vector((math.cos(ang), math.sin(ang), 0.0)), rng.uniform(0, math.tau),
                      (rad, rad * rng.uniform(0.76, 1.16), thick), rng.uniform(0.0, 0.032) + (0.022 if ri == 1 else 0.0)))
    for lf in range(1, total_frames + 1):
        gf = frame_start + lf - 1; t = frame_to_t(lf, t_start)
        if not (t_win_start <= t <= t_win_end):
            for ob, *_ in slabs: kf_obj(ob, gf, hide=True)
            continue
        for ob, x, y, z0, z_up, tm, odir, yaw, scv, lag in slabs:
            kb = 0.0
            for kt in kick_times:
                dt = t - (kt - pre_lead + lag)
                if 0.0 <= dt < 0.48:
                    kb = max(kb, (dt / 0.06) if dt < 0.06 else max(0.0, 1.0 - (dt - 0.06) / 0.42) ** 1.45)
            tilt = tm * kb
            up_n = (odir * -math.sin(tilt) + Vector((0, 0, math.cos(tilt)))).normalized()
            eul = Vector((0, 0, 1)).rotation_difference(up_n).to_euler(); eul.rotate_axis('Z', yaw)
            kf_obj(ob, gf, loc=(x, y, z0 + (z_up - z0) * kb), rot=eul, scale=scv, hide=False)

    # Tiers 2 & 3: Heavy flying chunks & sharp splinters
    for label, cnt, sr, aspect, grav, life, sd in (
        ('Heavy', heavy_n, (0.20, 0.48), (1.0, 0.84, 0.62), 32.0, 0.45, seed + 31),
        ('Splinter', splinter_n, (0.065, 0.175), (1.35, 0.55, 0.42), 34.0, 0.44, seed + 67),
    ):
        rc = random.Random(sd)
        cm = [make_sharp_chunk_mesh(f'{prefix}_{label}M{k}', sd + k, aspect=aspect) for k in range(6)]
        for m in cm: m.materials.append(chunk_mat)
        items = []
        for ki, kt in enumerate(kick_times):
            for i in range(cnt):
                ang = rc.uniform(0, math.tau); rr = rc.uniform(1.2, 8.8)
                p0 = Vector((center_xy[0] + math.cos(ang) * rr, center_xy[1] + math.sin(ang) * rr * 0.72, origin_z + rc.uniform(0.0, 0.12)))
                vxy = rc.uniform(1.0, 4.8)
                vel = Vector((math.cos(ang) * vxy, math.sin(ang) * vxy * 0.78 - rc.uniform(0.3, 1.8), rc.uniform(7.5, 16.0)))
                ob = bpy.data.objects.new(f'{prefix}_{label}_{ki}_{i}', cm[(ki * 7 + i) % 6]); coll.objects.link(ob)
                items.append((ob, kt - pre_lead + rc.uniform(0.0, 0.02), p0, vel, rc.uniform(*sr),
                              Vector((rc.uniform(0, 6.28), rc.uniform(0, 6.28), rc.uniform(0, 6.28))),
                              Vector((rc.uniform(-14, 14), rc.uniform(-14, 14), rc.uniform(-14, 14)))))
        lf0 = max(1, t_to_frame(t_win_start, t_start)); lf1 = min(total_frames, max(lf0, t_to_frame(t_win_end, t_start)))
        for ob, *_ in items:
            kf_obj(ob, frame_start, hide=True)
            if lf0 > 1: kf_obj(ob, frame_start + lf0 - 2, hide=True)
        for lf in range(lf0, lf1 + 1):
            gf = frame_start + lf - 1; t = frame_to_t(lf, t_start)
            for ob, wt, p0, vel, rs, r0, sp in items:
                dt = t - wt
                if dt < 0.0 or dt > life:
                    kf_obj(ob, gf, scale=(0.0001,) * 3, hide=True)
                else:
                    pos = p0 + vel * dt + Vector((0, 0, -0.5 * grav * dt * dt))
                    if pos.z < origin_z - 0.12: kf_obj(ob, gf, scale=(0.0001,) * 3, hide=True)
                    else:
                        sc = rs * min(1.0, (life - dt) / 0.10)
                        kf_obj(ob, gf, loc=pos, rot=(r0.x + sp.x * dt, r0.y + sp.y * dt, r0.z + sp.z * dt), scale=(sc,) * 3, hide=False)
        if lf1 < total_frames:
            for ob, *_ in items: kf_obj(ob, frame_start + lf1, hide=True)

    # Tier 4: Pinpoint sparks (1.7x stretch + shutter motion blur, NO thick rice grains)
    rs = random.Random(seed + 97)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    me = bpy.data.meshes.new(f'{prefix}_SpM'); bm.to_mesh(me); bm.free(); me.materials.append(spark_mat)
    sp_items = []
    for ki, kt in enumerate(kick_times):
        for i in range(spark_n):
            ang = rs.uniform(0, math.tau); rr = rs.uniform(0.6, 8.8)
            p0 = Vector((center_xy[0] + math.cos(ang) * rr, center_xy[1] + math.sin(ang) * rr * 0.72, origin_z))
            vel = Vector((math.cos(ang) * rs.uniform(0.5, 4.0), math.sin(ang) * rs.uniform(0.4, 2.8) - rs.uniform(0.2, 1.8), rs.uniform(8.8, 19.2)))
            ob = bpy.data.objects.new(f'{prefix}_Sp_{ki}_{i}', me); coll.objects.link(ob)
            sp_items.append((ob, kt - pre_lead + rs.uniform(0.0, 0.02), p0, vel, rs.uniform(0.007, 0.021)))
    lf0 = max(1, t_to_frame(t_win_start, t_start)); lf1 = min(total_frames, max(lf0, t_to_frame(t_win_end, t_start)))
    for ob, *_ in sp_items:
        kf_obj(ob, frame_start, hide=True)
        if lf0 > 1: kf_obj(ob, frame_start + lf0 - 2, hide=True)
    for lf in range(lf0, lf1 + 1):
        gf = frame_start + lf - 1; t = frame_to_t(lf, t_start)
        for ob, wt, p0, vel, rad in sp_items:
            dt = t - wt
            if dt < 0.0 or dt > 0.40:
                kf_obj(ob, gf, scale=(0.0001,) * 3, hide=True)
            else:
                v_cur = vel + Vector((0, 0, -36.0 * dt))
                pos = p0 + vel * dt + Vector((0, 0, -18.0 * dt * dt))
                if pos.z < origin_z - 0.12: kf_obj(ob, gf, scale=(0.0001,) * 3, hide=True)
                else:
                    sc = rad * (0.45 + 0.65 * max(0.0, 1.0 - dt / 0.40))
                    kf_obj(ob, gf, loc=pos, rot=v_cur.normalized().to_track_quat('Z', 'Y').to_euler(), scale=(sc, sc, sc * 1.7), hide=False)
    if lf1 < total_frames:
        for ob, *_ in sp_items: kf_obj(ob, frame_start + lf1, hide=True)


def render_outputs(sc, out_dir, mode, ranges_str, only, frame_start, total_frames, lookdev_picks, test_picks, label='Act'):
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    if mode == 'lookdev':
        picks = [only] if only is not None else lookdev_picks
        print(f'[LOOKDEV] {label}: 1920x1080/20spp {picks}')
        for gf in picks:
            sc.frame_set(gf); sc.render.filepath = os.path.join(out_dir, f'lookdev_{gf:04d}.png')
            bpy.ops.render.render(write_still=True)
            print(f'[LOOKDEV] lookdev_{gf:04d}.png done ({time.time() - t0:.1f}s)')
    elif mode == 'test':
        print(f'[TEST] {label}: 1280x720/10spp {test_picks}')
        for gf in test_picks:
            sc.frame_set(gf); sc.render.filepath = os.path.join(out_dir, f'test_{gf:04d}.png')
            bpy.ops.render.render(write_still=True)
            print(f'[TEST] test_{gf:04d}.png done ({time.time() - t0:.1f}s)')
    elif ranges_str:
        f_list = parse_ranges(ranges_str, frame_start, frame_start + total_frames - 1)
        print(f'[PATCH] {label}: {len(f_list)} frames ({ranges_str})')
        for idx, gf in enumerate(f_list, start=1):
            sc.frame_set(gf); sc.render.filepath = os.path.join(out_dir, f'f_{gf:04d}.png')
            bpy.ops.render.render(write_still=True)
            if idx == 1 or idx % 12 == 0 or idx == len(f_list):
                print(f'[PATCH] {label} {idx}/{len(f_list)} (f={gf:04d}, {time.time() - t0:.1f}s)')
    else:
        f_a, f_b = frame_start, frame_start + total_frames - 1
        n = f_b - f_a + 1
        print(f'[RENDER] {label} ({mode}): {f_a}..{f_b} ({n} frames)')
        for idx, gf in enumerate(range(f_a, f_b + 1), start=1):
            sc.frame_set(gf); sc.render.filepath = os.path.join(out_dir, f'f_{gf:04d}.png')
            bpy.ops.render.render(write_still=True)
            if idx == 1 or idx % 24 == 0 or idx == n:
                print(f'[RENDER] {label} {idx}/{n} (f={gf:04d}, {time.time() - t0:.1f}s)')
    print(f'[DONE] {label} elapsed {time.time() - t0:.1f}s')
