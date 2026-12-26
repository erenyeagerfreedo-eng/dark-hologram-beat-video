"""Reusable single-act scene template using self-contained cinema_lookdev_lib.py.

Usage (inside Blender):
  blender -b --python scene_act_template.py -- --lookdev --engine=AUTO
  blender -b --python scene_act_template.py -- --test --engine=AUTO
  blender -b --python scene_act_template.py -- --hq --engine=AUTO
  blender -b --python scene_act_template.py -- --hq --ranges=1-12,48-60 --engine=AUTO
"""
import math
import os
import sys
import time

import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import cinema_lookdev_lib as cl

# ── PROJECT CONFIG (Edit these values per act / project) ──────────────────────
ACT_LABEL = 'Act1_Sample'
T_START = 0.00
FRAME_START = 1
TOTAL_FRAMES = 72  # 3.0s @ 24fps

# Constant Beat Master Clock (copy from scripts/extract_beat_clock.py output)
BEAT_P = 0.50700
BEAT_PHI = 0.3750
PRE_LEAD = 0.020
KICK_INDICES = [0, 1, 2, 3, 4]  # beat indices m falling in this act

# Theme Palette (e.g., Gold, Crimson-Gold, Emerald-Cyan)
CRACK_RGB = (1.0, 0.62, 0.14)
EDGE_RGB = (1.0, 0.72, 0.16)
HOT_RGB = (1.0, 0.95, 0.68)
BASE_RGB = (0.022, 0.017, 0.011)

# Fonts (override with paths reported by scripts/check_env.py)
FONT_MAIN = r'C:\Windows\Fonts\Source Han Serif SC Heavy (TrueType).ttf'
FONT_NUM = r'C:\Windows\Fonts\cambriab.ttf'

OUT_DIR = os.path.join(SCRIPT_DIR, 'out_frames', ACT_LABEL)


def build_scene():
    t_b0 = time.time()
    mode, engine, ranges_str, only = cl.parse_cli_args(sys.argv)
    kicks = [cl.beat_t(m, BEAT_P, BEAT_PHI) for m in KICK_INDICES]
    beats = [(kt - PRE_LEAD, 2.4 if i == 1 else 1.5, 0.24, 0.014) for i, kt in enumerate(kicks)]

    sc = cl.setup_cycles_scene(
        total_frames=TOTAL_FRAMES, t_start=T_START, frame_start=FRAME_START,
        beats=beats, mode=mode, engine_pref=engine, exposure=-0.16, distort=-0.022,
    )

    cam_data = bpy.data.cameras.new('MainCam')
    cam_data.clip_start = 0.05; cam_data.clip_end = 180.0; cam_data.dof.use_dof = True
    cam = bpy.data.objects.new('MainCam', cam_data)
    sc.collection.objects.link(cam); sc.camera = cam

    c_main = bpy.data.collections.new('Main'); sc.collection.children.link(c_main)
    c_fx = bpy.data.collections.new('FX'); sc.collection.children.link(c_fx)

    # 1. Pitch-black dual-layer molten basalt arena + radial ultra-dark haze
    arena_mat, _, _, wr_in, wa_in = cl.make_wide_pulse_ground_mat('ArenaMat', crack_rgb=CRACK_RGB)
    cl.build_flat_wide_arena('ArenaFloor', arena_mat, size=42.0, loc=(0.0, 0.4, 0.0), coll=c_main)
    cl.build_atmo_glow_card(c_main, loc=(0.0, 9.6, 2.3), rgb=CRACK_RGB, strength=0.16)

    # 2. Hero brushed obsidian-titanium title + crystal numeral
    hero_mat = cl.make_obsidian_metal_title_mat('HeroMetal', EDGE_RGB, HOT_RGB, BASE_RGB, edge_emit=8.4, face_emit=0.28)
    crys_mat = cl.make_energy_crystal_title_mat('CrystalNum', (0.08, 0.06, 0.02), EDGE_RGB, HOT_RGB, core_opacity=0.34, rim_emit=8.4)
    title_ob = cl.add_text_font('核心标题', FONT_MAIN, (0.0, 0.2, 2.25), (math.pi * 0.5, 0, 0), 2.35, 0.24, 0.030, hero_mat, bevel_res=4)
    num_ob = cl.add_text_font('01', FONT_NUM, (4.8, -1.2, 2.35), (math.pi * 0.5, 0, math.radians(10)), 2.20, 0.16, 0.022, crys_mat, bevel_res=4)
    for ob in (title_ob, num_ob):
        if ob.name in sc.collection.objects:
            sc.collection.objects.unlink(ob)
        c_main.objects.link(ob)

    # 3. 4-tier multi-scale beat-synced ground shatter
    cl.add_4tier_shatter_burst(
        'HeroShatter', CRACK_RGB, kicks, T_START, FRAME_START, TOTAL_FRAMES,
        t_win_start=T_START, t_win_end=T_START + TOTAL_FRAMES / cl.FPS,
        coll=c_fx, pre_lead=PRE_LEAD, center_xy=(0.0, 0.4), origin_z=0.06,
        slab_count=28, heavy_n=24, splinter_n=48, spark_n=180, seed=101,
    )

    # 4. Studio key/rim lights + narrow sweeping AREA highlight light
    ld_key = bpy.data.lights.new('KeySide', type='POINT'); ld_key.energy = 1280.0; ld_key.color = EDGE_RGB; ld_key.shadow_soft_size = 2.4
    pt_key = bpy.data.objects.new('KeySide', ld_key); pt_key.location = (-8.0, -3.6, 6.8); sc.collection.objects.link(pt_key)
    ld_rim = bpy.data.lights.new('RimBack', type='POINT'); ld_rim.energy = 1080.0; ld_rim.color = HOT_RGB; ld_rim.shadow_soft_size = 2.6
    pt_rim = bpy.data.objects.new('RimBack', ld_rim); pt_rim.location = (7.2, 6.8, 5.5); sc.collection.objects.link(pt_rim)
    ld_sw = bpy.data.lights.new('SweepArea', type='AREA'); ld_sw.shape = 'RECTANGLE'; ld_sw.size = 1.8; ld_sw.size_y = 7.0; ld_sw.energy = 2400.0; ld_sw.color = EDGE_RGB
    pt_sw = bpy.data.objects.new('SweepArea', ld_sw); pt_sw.rotation_euler = (math.radians(82), math.radians(24), math.radians(-18)); sc.collection.objects.link(pt_sw)

    # 5. Per-frame animation locked to exact constant beat clock
    for lf in range(1, TOTAL_FRAMES + 1):
        gf = FRAME_START + lf - 1
        t = cl.frame_to_t(lf, T_START)
        k_prog = (lf - 1) / max(1, TOTAL_FRAMES - 1)
        pt_sw.location = (-7.5 + 15.0 * k_prog, -3.4, 2.7)
        pt_sw.keyframe_insert('location', frame=gf)

        wr_val, wa_val = -5.0, 0.0
        kick_z = kick_lens = kick_roll = 0.0
        for ki, kt in enumerate(kicks):
            dt = t - (kt - PRE_LEAD)
            if 0.0 <= dt < 0.40:
                wr_val = 0.5 + (dt / 0.40) * 14.2
                wa_val = 9.2 * (1.0 - dt / 0.40) ** 1.15
            if 0.0 <= dt < 0.22:
                p = math.exp(-dt * 19.0)
                kick_z -= 0.42 * p * math.cos(dt * 42.0)
                kick_lens += 2.2 * p
                kick_roll += (2.0 if ki % 2 == 0 else -2.0) * p * math.cos(dt * 36.0)
        wr_in.default_value = wr_val; wa_in.default_value = wa_val
        wr_in.keyframe_insert('default_value', frame=gf); wa_in.keyframe_insert('default_value', frame=gf)

        cam.location = Vector((0.0, -11.8 + 1.4 * k_prog, 1.35 + kick_z))
        cl.aim_obj(cam, Vector((0.0, 0.4, 2.0 + kick_z * 0.45)), roll_deg=kick_roll)
        cam.data.lens = max(14.0, 22.0 + kick_lens)
        cam.data.dof.focus_distance = (Vector((0.0, 0.4, 2.0)) - cam.location).length
        cam.data.dof.aperture_fstop = 2.4
        cam.keyframe_insert('location', frame=gf); cam.keyframe_insert('rotation_euler', frame=gf)
        cam.data.keyframe_insert('lens', frame=gf)
        cam.data.dof.keyframe_insert('focus_distance', frame=gf); cam.data.dof.keyframe_insert('aperture_fstop', frame=gf)

    os.makedirs(OUT_DIR, exist_ok=True)
    blend_path = os.path.join(OUT_DIR, f'{ACT_LABEL}.blend')
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f'[SAVED] {blend_path} ({time.time() - t_b0:.1f}s)')

    lookdev_picks = [FRAME_START + 4, FRAME_START + TOTAL_FRAMES // 2, FRAME_START + TOTAL_FRAMES - 8]
    cl.render_outputs(sc, OUT_DIR, mode, ranges_str, only, FRAME_START, TOTAL_FRAMES,
                      lookdev_picks=lookdev_picks, test_picks=lookdev_picks, label=ACT_LABEL)


if __name__ == '__main__':
    build_scene()
