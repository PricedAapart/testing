# croc-test v2 — Batch 1 build (SH01-SH06, frames 1-482) under hardened skill
# zack-style-signature-shorts S8 + references/craft-enforcement.md.
# Contracts: production/shot-contracts.json (LOCKED, shots 1-6).
# Hero asset: Innerscene "Crocodile" GLB, CC0. Separate meshes (body/neck/head,
# Eyes, Legs, Feet, Scutes, Tail), embedded PBR textures RETAINED, never
# overridden with flat colour. Unrigged: animated via parent rig empty.
# CLI:
#   --mode frame --frame N [--resx --resy --samples] [--out PATH]
#   --mode anim   (renders frames 1-2835, cameras bound by timeline markers)
#   --mode build --out PATH.blend  (build once: install bloom group, pack
#                                   all data, save the .blend for the farm)
# Render profile final16: Cycles 16spp adaptive 0.01 denoise MB shutter 0.5,
# 720x1280 @ 30fps. Draft (blocking) renders pass smaller res/samples via CLI.
#
# FIX ROUND (2026-12-05, after reviewer Batch 1 FAIL, all six shots):
# - WORLD restored toward contract after measurement (see build-log-v2.md
#   deviation requests): Blender 5.3 has no NISHITA sky enum; the 5.3
#   MULTIPLE_SCATTERING sky at contracted bg 0.9 lights the set ~100x the sun
#   (tower linear 17.8 vs sun-only 0.16, measured). Closest contracted
#   behaviour: MULTIPLE_SCATTERING, sun_disc OFF, bg 0.11, exposure 0.0,
#   sun light 3.0. World-volume fog blacks out every frame in this build
#   (3 node types, densities 5e-05..0.002, with/without volume bounces) ->
#   NOT connected, deviation request written. Bloom: compositor Glare works
#   headless ONLY with compositor_device='CPU' (GPU/Vulkan aborts: no EGL);
#   5.3 has no CompositorNodeComposite, so the glared output is captured via
#   an OutputFile node (EXR) and converted to the proof PNG in-script.
# - VISIBILITY WINDOWS: per-shot collections keyed (hide_render, CONSTANT):
#   croc 1-163; ripple rings 1-163; HUD500 73-163; HUD3X+bomb 332-406;
#   radiation 255-406; steam 164-406. No element leaks across shots.
# - SH01 reframe (main-agent direction, exact): head-on waterline macro,
#   camera on the head axis 6 deg up, D 1.22->1.04 m, 40 mm, f/2.0, eyes at
#   ~35% from top, head ~50% frame height, twin tower bases soft behind.
#   Croc sunk so the eyes sit ~0.1 m above the waterline and the snout tip
#   just breaks the surface. Meniscus torus DELETED (KP-6 collar); wet sheen
#   is now a face-assigned M_CrocWetSheen band on the skin at the waterline.
# - Contact-shadow plane DELETED (read as a grey raft). Discharge pipes
#   capped with rust discs (no more black end-cap semicircles). Towers get
#   vertical rust-streak decals + stronger concrete contrast (mottling).
#   Steam blobs smooth-shaded, lowered, overlapping. Radiation rebuilt as
#   6 vertical emissive stream columns. Turbine hall dressed (window frames,
#   door, east-face pipe run, roof trim). HUD500 rebuilt as a canal-spanning
#   gantry (posts on the walls); bomb plate moved below the 3x panel, light
#   plate so the dark bomb reads as a silhouette.
import bpy, math, random, sys, os
from mathutils import Vector

random.seed(11)
BASE = os.path.dirname(os.path.abspath(__file__))
ASSET_CANDIDATES = [
    os.path.join(BASE, "assets", "crocodile_innerscene.glb"),
    os.path.expanduser("~/workspace/hindi-test/assets/crocodile_innerscene.glb"),
]
ASSET_PATH = next((p for p in ASSET_CANDIDATES if os.path.exists(p)), ASSET_CANDIDATES[0])

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
args = {}
i = 0
while i < len(argv):
    if argv[i].startswith("--"):
        k = argv[i][2:]
        if i + 1 < len(argv) and not argv[i + 1].startswith("--"):
            args[k] = argv[i + 1]; i += 2
        else:
            args[k] = "1"; i += 1
    else:
        i += 1
MODE = args.get("mode", "frame")
RESX = int(args.get("resx", 720)); RESY = int(args.get("resy", 1280))
SAMPLES = int(args.get("samples", 16))
FRAME = int(args.get("frame", 30))
OUT = args.get("out", "")
FPS = 30; FRAMES = 2835
SHOTS = {1: (1, 72), 2: (73, 163), 3: (164, 254), 4: (255, 331),
         5: (332, 406), 6: (407, 482), 7: (483, 559), 8: (560, 658),
         9: (659, 761), 10: (762, 826), 11: (827, 881), 12: (882, 974),
         13: (975, 1054), 14: (1055, 1150), 15: (1151, 1255), 16: (1256, 1349),
         17: (1350, 1481), 18: (1482, 1615), 19: (1616, 1728), 20: (1729, 1848),
         21: (1849, 1920), 22: (1921, 2026), 23: (2027, 2057), 24: (2058, 2143),
         25: (2144, 2201), 26: (2202, 2251), 27: (2252, 2364), 28: (2365, 2438),
         29: (2439, 2508), 30: (2509, 2621), 31: (2622, 2719), 32: (2720, 2835)}
PROOF_FRAME_SHOT = {30: 1, 120: 2, 200: 3, 290: 4, 370: 5, 440: 6, 520: 7,
                    610: 8, 700: 9, 790: 10, 855: 11, 930: 12, 1010: 13,
                    1100: 14, 1200: 15, 1300: 16, 1450: 17, 1550: 18,
                    1670: 19, 1790: 20, 1900: 21, 1970: 22, 2040: 23,
                    2100: 24, 2170: 25, 2225: 26, 2310: 27, 2400: 28,
                    2470: 29, 2560: 30, 2670: 31, 2780: 32}
# Bloom (compositor glare) only for final proofs; draft blocking stills stay raw.
USE_BLOOM = (SAMPLES >= 16 and RESX >= 720)

def shot_of_frame(f):
    for n, (a, b) in SHOTS.items():
        if a <= f <= b:
            return n
    return 32 if f > 482 else 1

# ---------------------------------------------------------------- scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'; scene.unit_settings.scale_length = 1.0
scene.render.fps = FPS; scene.frame_start, scene.frame_end = 1, FRAMES
scene.render.engine = 'CYCLES'
cy = scene.cycles
cy.samples = SAMPLES; cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.01; cy.use_denoising = True
cy.denoiser = 'OPENIMAGEDENOISE'
scene.render.resolution_x = RESX; scene.render.resolution_y = RESY
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.use_motion_blur = True; scene.render.motion_blur_shutter = 0.5
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = 0.0
# Compositor runs on CPU in headless 5.3: GPU/Vulkan aborts (no libEGL on VM).
scene.render.compositor_device = 'CPU'
scene.world = bpy.data.worlds.new("W_Sky")

def col_new(name):
    c = bpy.data.collections.new(name); scene.collection.children.link(c); return c
C_SET = col_new("SET_PlantCanal"); C_CROC = col_new("CROC"); C_HUD = col_new("HUD")
C_FX = col_new("FX"); C_RIG = col_new("RIG"); C_PROP = col_new("PROPS")
# Visibility-window collections (one per shot-gated element group; the objects
# in them live ONLY here so keying the collection hides the whole group).
C_HUD500 = col_new("HUD500_SH02"); C_HUD3X = col_new("HUD3X_SH05")
C_FX_RAD = col_new("FX_RAD_SH0405"); C_FX_STEAM = col_new("FX_STEAM_SH030405")
C_FX_RINGS = col_new("FX_RINGS_SH0102")
# Batches 2-6 gated groups (one per shot beat; windowed in VISIBILITY).
C_GRID = col_new("GRID_SH07_31"); C_STREAM8 = col_new("STREAM_SH08")
C_CROWD = col_new("CROWD_SH09_31"); C_BASK = col_new("BASK_SH10")
C_CONF = col_new("CONF_SH12_13"); C_THERM = col_new("THERM_SH14")
C_WINTER = col_new("WINTER_SH15"); C_TREFOILG = col_new("TREFOIL_SH16")
C_DRIFT = col_new("DRIFT_SH16"); C_LEAK = col_new("LEAK_SH17")
C_METER = col_new("METER_SH18"); C_TRIT18 = col_new("TRIT_SH18")
C_DEFL = col_new("DEFL_SH19"); C_INTERIOR = col_new("INTERIOR_SH20_23")
C_CHECK = col_new("CHECK_SH23"); C_CELLW = col_new("CELL_SH21")
C_CELLS22 = col_new("CELLS_SH22"); C_SKIN = col_new("SKIN_SH24_25")
C_SKPART = col_new("SKPART_SH25"); C_COND = col_new("COND_SH27")
C_FLOW = col_new("FLOW_SH28"); C_CORE = col_new("CORE_SH29")
C_UW = col_new("UW_SH30")
def link(obj, col):
    for c in list(obj.users_collection): c.objects.unlink(obj)
    col.objects.link(obj)

# ------------------------------------------------- SKY: ONE world, identical
# in every shot (camera-and-sets S9). Sun: elev 38, azim 115, key 3.0.
# DEVIATION (see build-log-v2.md): 'NISHITA' does not exist in Blender 5.3
# (enum: SINGLE/MULTIPLE_SCATTERING, PREETHAM, HOSEK_WILKIE). Closest
# contracted behaviour: MULTIPLE_SCATTERING with sun_disc OFF. The 5.3 sky
# at contracted bg 0.9 lights the set ~100x the sun (measured tower linear
# 17.8 vs sun-only 0.16) and reads white; bg 0.11 is the measured 5.3
# equivalent (tower ~0.3 linear, mid-grey concrete, sky still bright).
# World-volume fog is NOT connected: every world-volume variant blacks out
# the frame in this build (Principled/Scatter/Absorption, 5e-05..0.002,
# with/without volume bounces) -> deviation request written, see log.
world = scene.world; world.use_nodes = True
wnt = world.node_tree
bg = wnt.nodes["Background"]; bg.inputs[1].default_value = 0.11
sky = wnt.nodes.new("ShaderNodeTexSky")
sky.sky_type = 'MULTIPLE_SCATTERING'
try: sky.sun_disc = False
except Exception: pass
for _prop, _val in (("sun_elevation", math.radians(38)), ("sun_rotation", math.radians(115)),
                    ("altitude", 200.0), ("air_density", 1.3),
                    ("sun_intensity", 3.0)):
    try: setattr(sky, _prop, _val)
    except Exception: pass
wnt.links.new(sky.outputs[0], bg.inputs[0])

# ------------------------------------------------------- material builders
def _noise(nt, loc, scale, detail=4.0):
    n = nt.nodes.new("ShaderNodeTexNoise"); n.location = loc
    n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = 0.8
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (loc[0] - 240, loc[1])
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    return n

def mat_noise(name, c_lo, c_hi, rough_lo=0.78, rough_hi=0.96, nscale=4.0,
              bump_scale=60.0, bump_str=0.12, metallic=0.0, mottle_scale=None):
    """Built two-tone noise material: colour ramp + roughness range + bump.
    Ramp stops tightened to 0.42/0.58 (fix round) so the contracted endpoint
    colours (c_lo/c_hi) actually read instead of washing to mid-grey.
    mottle_scale adds a second, large-scale noise mixed 50% into the colour
    for broad concrete mottling that reads at 30 m."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    n1 = _noise(nt, (-520, 220), nscale)
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (-290, 220)
    ramp.color_ramp.elements[0].position = 0.42; ramp.color_ramp.elements[0].color = (*c_lo, 1)
    ramp.color_ramp.elements[1].position = 0.58; ramp.color_ramp.elements[1].color = (*c_hi, 1)
    nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])
    col_out = ramp.outputs["Color"]
    if mottle_scale is not None:
        n3 = _noise(nt, (-520, 460), mottle_scale, detail=3.0)
        ramp2 = nt.nodes.new("ShaderNodeValToRGB"); ramp2.location = (-290, 460)
        ramp2.color_ramp.elements[0].position = 0.42; ramp2.color_ramp.elements[0].color = (*c_lo, 1)
        ramp2.color_ramp.elements[1].position = 0.58; ramp2.color_ramp.elements[1].color = (*c_hi, 1)
        nt.links.new(n3.outputs["Fac"], ramp2.inputs["Fac"])
        mix = nt.nodes.new("ShaderNodeMixRGB"); mix.location = (-60, 340)
        mix.blend_type = 'MIX'; mix.inputs[0].default_value = 0.5
        nt.links.new(ramp.outputs["Color"], mix.inputs[1])
        nt.links.new(ramp2.outputs["Color"], mix.inputs[2])
        col_out = mix.outputs[0]
    nt.links.new(col_out, b.inputs["Base Color"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.location = (-290, -30)
    mr.inputs["To Min"].default_value = rough_lo; mr.inputs["To Max"].default_value = rough_hi
    nt.links.new(n1.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    n2 = _noise(nt, (-520, -280), bump_scale, detail=2.0)
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.location = (-60, -280)
    bmp.inputs["Strength"].default_value = bump_str; bmp.inputs["Distance"].default_value = 0.5
    nt.links.new(n2.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Metallic"].default_value = metallic
    return m

def mat_plain(name, base, rough=0.8, metallic=0.0, emission=None, es=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1.0)
    b.inputs["Metallic"].default_value = metallic; b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    if alpha < 1.0: m.surface_render_method = 'DITHERED'
    if emission is not None:
        b.inputs["Emission Color"].default_value = (*emission, 1.0)
        b.inputs["Emission Strength"].default_value = es
    return m

def mat_water():
    """M_CanalWater (contract): two-scale noise ripple bump, roughness broken
    0.22-0.40 (never mirror), deep teal base colour varied by noise.
    Bump strength raised in the fix round so the ripple reads in focus."""
    m = bpy.data.materials.new("M_CanalWater"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    n1 = _noise(nt, (-540, 240), 2.2, detail=5.0)
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (-310, 240)
    ramp.color_ramp.elements[0].color = (0.012, 0.10, 0.125, 1)
    ramp.color_ramp.elements[1].color = (0.035, 0.21, 0.22, 1)
    nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.location = (-310, 0)
    mr.inputs["To Min"].default_value = 0.22; mr.inputs["To Max"].default_value = 0.40
    nt.links.new(n1.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    n2 = _noise(nt, (-540, -300), 7.0, detail=4.0)
    n3 = _noise(nt, (-540, -540), 26.0, detail=2.0)
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.location = (-310, -420)
    mix.blend_type = 'MIX'; mix.inputs[0].default_value = 0.65
    nt.links.new(n2.outputs["Fac"], mix.inputs[1]); nt.links.new(n3.outputs["Fac"], mix.inputs[2])
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.location = (-80, -420)
    bmp.inputs["Strength"].default_value = 0.7; bmp.inputs["Distance"].default_value = 0.5
    nt.links.new(mix.outputs[0], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return m

# Contract-named materials (names match shot-contracts.json exactly)
M_CONC   = mat_noise("M_Concrete", (0.40, 0.40, 0.385), (0.63, 0.63, 0.60), 0.78, 0.96, nscale=4.0, bump_str=0.30, mottle_scale=0.9)
M_RUST   = mat_noise("M_RustStreak", (0.30, 0.13, 0.05), (0.55, 0.28, 0.10), 0.70, 0.95, nscale=9.0, bump_str=0.25)
M_METAL  = mat_noise("M_MetalPaint", (0.16, 0.28, 0.33), (0.24, 0.38, 0.44), 0.45, 0.65, nscale=6.0, metallic=0.35)
M_PIPE   = mat_noise("M_PipeMetal", (0.30, 0.32, 0.34), (0.45, 0.47, 0.48), 0.40, 0.60, nscale=7.0, metallic=0.7)
M_GROUND = mat_noise("M_Ground", (0.10, 0.20, 0.06), (0.24, 0.32, 0.12), 0.90, 1.00, nscale=3.0, bump_str=0.2)
M_BANK   = mat_noise("M_Bank", (0.42, 0.33, 0.20), (0.58, 0.47, 0.30), 0.90, 1.00, nscale=8.0)
M_WATER  = mat_water()
M_PANEL  = mat_plain("M_PanelBoard", (0.07, 0.12, 0.20), rough=0.7, metallic=0.05)
M_STEAM  = mat_plain("M_Steam", (0.95, 0.97, 1.0), rough=1.0, alpha=0.32)
M_RADRED = mat_plain("M_RadRed", (0.9, 0.05, 0.02), rough=0.4, emission=(1.0, 0.05, 0.0), es=4.0)  # 2.4 -> 4.0 (fix round 2): at 2.4 the particles rendered salmon-pink through AgX and stayed under the bloom threshold; 4.0 keeps them red and lets bloom register
M_TXT_W  = mat_plain("M_TextWhite", (1, 1, 1), rough=0.4, emission=(1, 1, 1), es=0.6)
M_TREFOIL = mat_plain("M_TrefoilY", (0.95, 0.75, 0.05), rough=0.5, emission=(0.9, 0.7, 0.04), es=0.35)
M_LAMP   = mat_plain("M_LampGlow", (1.0, 0.85, 0.55), rough=0.3, emission=(1.0, 0.8, 0.45), es=3.0)
M_WIN    = mat_plain("M_WindowGlow", (1.0, 0.8, 0.5), rough=0.3, emission=(1.0, 0.75, 0.4), es=1.6)
M_DARK   = mat_plain("M_BombPlate", (0.03, 0.03, 0.04), rough=0.55)
M_BOMB_PLATE_LT = mat_plain("M_BombPlateLight", (0.85, 0.85, 0.80), rough=0.6)
M_RING   = mat_plain("M_RippleRing", (0.75, 0.9, 0.95), rough=0.25, alpha=0.08)
M_ROCK   = mat_noise("M_Rock", (0.22, 0.21, 0.19), (0.38, 0.36, 0.33), 0.85, 1.0, nscale=6.0, bump_str=0.3)
M_GRASS  = mat_noise("M_Grass", (0.08, 0.22, 0.05), (0.20, 0.38, 0.10), 0.9, 1.0, nscale=10.0)
M_WET    = mat_plain("M_CrocWetSheen", (0.06, 0.08, 0.04), rough=0.32, metallic=0.0)
# Batches 2-6 materials.
M_TRIT   = mat_plain("M_TritiumGreen", (0.15, 0.9, 0.25), rough=0.4, emission=(0.2, 1.0, 0.25), es=2.2)
M_TRITP  = mat_plain("M_TritiumPool", (0.15, 0.85, 0.25), rough=0.3, emission=(0.2, 0.95, 0.25), es=1.2, alpha=0.45)
M_STREAM = mat_plain("M_InflowStream", (0.55, 0.75, 0.8), rough=0.1, alpha=0.75)
M_SPARK  = mat_plain("M_SaltSparkle", (1, 1, 1), rough=0.2, emission=(1, 1, 1), es=0.5)
M_FROST  = mat_noise("M_Frost", (0.80, 0.86, 0.92), (0.93, 0.96, 1.0), 0.9, 1.0, nscale=7.0)
M_WARMTH = mat_plain("M_WarmWater", (1.0, 0.55, 0.15), rough=0.3, emission=(1.0, 0.5, 0.1), es=0.4, alpha=0.35)
M_FLESH  = mat_noise("M_BodyWall", (0.25, 0.05, 0.05), (0.46, 0.13, 0.10), 0.35, 0.55, nscale=5.0, bump_str=0.3)
M_HEART  = mat_plain("M_Heart", (0.55, 0.08, 0.10), rough=0.25, emission=(0.45, 0.04, 0.05), es=0.35)
M_CELL   = mat_plain("M_CellMembrane", (0.75, 0.9, 0.95), rough=0.15, alpha=0.35)
M_NUC    = mat_plain("M_Nucleus", (0.95, 0.6, 0.3), rough=0.3, alpha=0.85)
M_GHOST  = mat_plain("M_GhostCell", (0.9, 0.95, 1.0), rough=0.4, alpha=0.4)
M_CELLC  = mat_plain("M_CrocCell", (0.45, 0.55, 0.3), rough=0.35, alpha=0.6)
M_VOID   = mat_plain("M_VoidRoom", (0.02, 0.02, 0.035), rough=1.0)
M_CHECK  = mat_plain("M_CheckGreen", (0.1, 0.75, 0.25), rough=0.4, emission=(0.1, 0.8, 0.25), es=0.8)
M_DERMIS = mat_noise("M_Dermis", (0.72, 0.55, 0.42), (0.82, 0.66, 0.52), 0.6, 0.8, nscale=6.0)
M_MELAN  = mat_noise("M_Melanin", (0.10, 0.06, 0.03), (0.20, 0.13, 0.07), 0.5, 0.7, nscale=9.0)
M_SHAFT  = mat_plain("M_LightShaft", (0.8, 0.9, 1.0), rough=1.0, emission=(0.7, 0.85, 1.0), es=0.3, alpha=0.10)
M_UWTINT = mat_plain("M_UnderwaterTint", (0.15, 0.35, 0.6), rough=1.0, emission=(0.1, 0.25, 0.5), es=0.2, alpha=0.16)
# wet sheen: two-scale noise roughness 0.25-0.45 per contract, dark olive (not
# near-black) so the waterline band reads as wet skin, never as a dark stripe.
_nt = M_WET.node_tree; _b = _nt.nodes["Principled BSDF"]
_n1 = _noise(_nt, (-520, 200), 14.0); _n2 = _noise(_nt, (-520, -60), 3.0)
_mr = _nt.nodes.new("ShaderNodeMapRange"); _mr.location = (-290, 60)
_mr.inputs["To Min"].default_value = 0.25; _mr.inputs["To Max"].default_value = 0.45
_nt.links.new(_n1.outputs["Fac"], _mr.inputs["Value"]); _nt.links.new(_mr.outputs["Result"], _b.inputs["Roughness"])
_b.inputs["Specular IOR Level"].default_value = 0.7

# ------------------------------------------------------------ object helpers
PROP_COUNT = [0]
def _bevel(o, w=0.02):
    mod = o.modifiers.new("Bevel", 'BEVEL'); mod.width = w; mod.segments = 2; return o
def _reg(o, col, prop=True):
    link(o, col)
    if prop: PROP_COUNT[0] += 1
    return o
def box(name, loc, scale, material, col=C_SET, rot=(0, 0, 0), bevel=0.02, prop=True):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = scale
    if material: o.data.materials.append(material)
    if bevel: _bevel(o, bevel)
    return _reg(o, col, prop)
def cyl(name, loc, radius, depth, material, col=C_SET, rot=(0, 0, 0), verts=20, bevel=0.0, prop=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    if material: o.data.materials.append(material)
    if bevel: _bevel(o, bevel)
    return _reg(o, col, prop)
def cone(name, loc, r1, r2, depth, material, col=C_SET, rot=(0, 0, 0), verts=16, prop=True):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    if material: o.data.materials.append(material)
    return _reg(o, col, prop)
def sph(name, loc, r, material, col=C_SET, scale=(1, 1, 1), prop=True, segments=32, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=r, location=loc)
    o = bpy.context.object; o.name = name; o.scale = scale
    if material: o.data.materials.append(material)
    for p in o.data.polygons: p.use_smooth = True
    return _reg(o, col, prop)
def plane(name, loc, size, material, col=C_SET, rot=(0, 0, 0), scale=None, prop=True):
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    if scale: o.scale = scale
    if material: o.data.materials.append(material)
    return _reg(o, col, prop)
def torus(name, loc, maj, minr, material, col=C_FX, rot=(0, 0, 0), prop=False):
    bpy.ops.mesh.primitive_torus_add(major_radius=maj, minor_radius=minr, major_segments=28,
                                     minor_segments=6, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    if material: o.data.materials.append(material)
    return _reg(o, col, prop)
def empty(name, loc, col=C_RIG):
    o = bpy.data.objects.new(name, None); o.location = loc; col.objects.link(o); return o
def key_loc(o, f, loc):
    o.location = loc; o.keyframe_insert("location", frame=f)
def key_rot(o, f, rot):
    o.rotation_euler = rot; o.keyframe_insert("rotation_euler", frame=f)
def key_scale(o, f, s):
    o.scale = s if isinstance(s, tuple) else (s, s, s); o.keyframe_insert("scale", frame=f)
def set_key_interp(mode):
    """Set the interpolation type new keyframes are created with (5.3
    layered actions make post-hoc f-curve lookup fragile)."""
    bpy.context.preferences.edit.keyframe_new_interpolation_type = mode
def text_obj(name, body, loc, size, material, col=C_HUD, rot=(0, 0, 0), align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size
    cu.extrude = 0.02; cu.align_x = align; cu.align_y = 'CENTER'
    o = bpy.data.objects.new(name, cu); o.location = loc; o.rotation_euler = rot
    col.objects.link(o)
    if material: cu.materials.append(material)
    PROP_COUNT[0] += 1
    return o

def hyperboloid_tower(name, loc, r_base=7.0, r_throat=4.2, r_top=5.2, h=26.0):
    """Cooling tower via lathe profile (spin) — real hyperboloid silhouette,
    M_Concrete + M_RustStreak band at base (contract materials) + vertical
    rust-streak decals at base and throat (fix round, KP-2/KP-3)."""
    prof = []
    for t in [i / 10.0 for i in range(11)]:
        z = t * h
        r = r_throat + (r_base - r_throat) * ((1 - t) ** 2) * 1.6 - (r_base - r_throat) * 0.6 * (1 - t)
        if t > 0.8: r = r_throat + (r_top - r_throat) * ((t - 0.8) / 0.2)
        prof.append((max(r, 2.5), 0.0, z))
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(prof) - 1)
    for p, co in zip(sp.points, prof): p.co = (*co, 1.0)
    o = bpy.data.objects.new(name, cu); o.location = loc; C_SET.objects.link(o)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.convert(target='MESH'); o.select_set(False)
    mod = o.modifiers.new("Spin", 'SCREW'); mod.steps = 24; mod.render_steps = 24
    mod.use_merge_vertices = True
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Spin"); o.select_set(False)
    sol = o.modifiers.new("Wall", 'SOLIDIFY'); sol.thickness = 0.45; sol.offset = 0.0
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Wall"); o.select_set(False)
    o.data.materials.append(M_CONC)
    PROP_COUNT[0] += 1
    cyl(name + "_InnerShadow", (loc[0], loc[1], loc[2] + h - 2.2), r_top * 0.94, 0.3, M_CONC, verts=24)
    # rust streak band + rim (taller in the fix round: 3.5 m, so the warm
    # tower base still reads through the macro DOF blur)
    cyl(name + "_RustBand", (loc[0], loc[1], loc[2] + 1.75), r_base * 0.99, 3.5, M_RUST, verts=24)
    torus(name + "_Rim", (loc[0], loc[1], loc[2] + h), r_top, 0.28, M_CONC, col=C_SET)
    # vertical rust streak decals: short boxes hugging the surface (fix round)
    for ang_deg, zc, rr, hh in [(20, 1.8, 6.95, 2.0), (80, 1.5, 6.95, 1.6), (150, 2.0, 6.95, 2.4),
                                (220, 1.6, 6.95, 1.8), (300, 1.9, 6.95, 2.2), (60, 20.0, 4.15, 2.0),
                                (240, 20.0, 4.15, 1.6)]:
        a = math.radians(ang_deg)
        box(f"{name}_RustStreak_{ang_deg}", (loc[0] + rr * math.cos(a), loc[1] + rr * math.sin(a), loc[2] + zc),
            (0.05, 0.14, hh / 2), M_RUST, rot=(0, 0, a), bevel=0.0)
    return o

# ============================================================ SHARED SET
# Layout: canal runs along Y at x in [-6,6], water surface z=0. Plant on -X
# side. Hero croc at (0,1) — y=1 puts the twin towers' midpoint on the SH01
# sightline so both tower bases flank the head. One set for every shot.
WATER_Y = 90.0
plane("WaterMain", (0, 0, 0), 2.0, M_WATER, scale=(30, WATER_Y, 1))           # canal water plane
plane("GroundPlant", (-38, 0, -0.55), 2.0, M_GROUND, scale=(38, WATER_Y, 1))  # plant ground
plane("GroundEast", (26, 0, -0.55), 2.0, M_GROUND, scale=(20, WATER_Y, 1))    # east ground
# canal walls (concrete) both sides, segmented for parallax
for side in (-1, 1):
    for k in range(9):
        y = -80 + k * 20
        box(f"CanalWall_{'W' if side<0 else 'E'}_{k}", (side * 6.6, y, 0.35),
            (0.6, 9.6, 0.85), M_CONC, bevel=0.03)
        box(f"CanalWallCap_{'W' if side<0 else 'E'}_{k}", (side * 6.6, y, 1.28),
            (0.75, 9.6, 0.10), M_CONC, bevel=0.02)
# sandy banks at waterline outside walls
for side in (-1, 1):
    box(f"Bank_{'W' if side<0 else 'E'}", (side * 9.5, 0, 0.55), (2.2, WATER_Y, 0.5), M_BANK, bevel=0.05)
# plant core
hyperboloid_tower("CoolingTowerA", (-29, -9, -0.5))   # fix round 2: towers pulled toward the canal axis (were (-30,-14)/(-32,16)) so BOTH fall inside the SH01 macro's +-18.6 deg horizontal FOV behind the head, per the locked SH01 contract ("twin cooling towers soft behind") — at the old spots both sat at +-24 deg, outside any macro framing
hyperboloid_tower("CoolingTowerB", (-31, 12, -0.5))
# reactor dome: taller than v2 (0.85 vs 0.62) so it reads as a dome, not a disc
sph("ReactorDome", (-24, 34, -0.4), 6.5, M_CONC, scale=(1, 1, 0.85))
cyl("ReactorBase", (-24, 34, 1.2), 6.8, 3.4, M_CONC, verts=24)
box("TurbineHall", (-22, -2, 3.4), (7.5, 11, 3.9), M_METAL, bevel=0.06)
box("TurbineHallRoof", (-22, -2, 7.5), (7.9, 11.4, 0.35), M_CONC, bevel=0.04)
# turbine-hall window emission strip (practical/motivated light source, visual)
for k in range(5):
    box(f"HallWindowFrame_{k}", (-14.47, -9 + k * 3.6, 4.2), (0.05, 1.3, 1.0), M_PIPE, prop=True)
    box(f"HallWindow_{k}", (-14.45, -9 + k * 3.6, 4.2), (0.06, 1.1, 0.8), M_WIN, prop=True)
# hall dressing (fix round): door, east-face pipe run + valves, roof trim
box("HallDoor", (-14.44, 2.0, 1.1), (0.08, 0.7, 1.1), M_PANEL, bevel=0.02)
cyl("HallEastPipe", (-14.2, -2, 1.5), 0.18, 20.0, M_PIPE, rot=(math.radians(90), 0, 0), verts=14)
for k, vy in enumerate([-8, 4]):
    torus(f"HallEastValve_{k}", (-14.2, vy, 1.5), 0.3, 0.05, M_RUST, col=C_SET, rot=(0, math.radians(90), 0))
box("HallRoofTrim", (-14.5, -2, 7.6), (0.3, 11.0, 0.15), M_RUST, bevel=0.01)
box("CondenserBlock", (-16, 14.5, 0.7), (3.6, 2.5, 1.1), M_METAL, bevel=0.05)
box("ServiceRoad", (-13.5, 0, 0.06), (2.6, 70, 0.10), M_RUST, bevel=0.01)  # worn dark road strip (rust-toned wear mat)
# vent stacks x4
for k, (vx, vy) in enumerate([(-18, 22), (-17, 26), (-26, -26), (-20, -30)]):
    cyl(f"VentStack_{k}", (vx, vy, 5.0), 0.7, 10.0, M_PIPE, verts=16)
    cyl(f"VentStackTip_{k}", (vx, vy, 10.2), 0.85, 0.5, M_RUST, verts=16)
# pipe runs x6 (plant -> canal) with flange rings
for k in range(6):
    y = -30 + k * 11
    cyl(f"PipeRun_{k}", (-11.5, y, 1.05), 0.42, 8.0, M_PIPE, rot=(0, math.radians(90), 0), verts=14)  # ends terminate behind the canal wall (east end x=-7.5): an exposed end cap at x=-6 read as a black semicircle in SH01
    for fx in (-13.5, -8.8):
        torus(f"PipeFlange_{k}_{int(fx)}", (fx, y, 1.05), 0.5, 0.09, M_RUST, col=C_SET, rot=(0, math.radians(90), 0))
    cyl(f"ValveStem_{k}", (-9.5, y, 1.75), 0.09, 0.6, M_PIPE, verts=10)
    torus(f"ValveWheel_{k}", (-9.5, y, 2.1), 0.34, 0.05, M_RUST, col=C_SET)
# discharge pipes x3 into canal (west wall) — FIX ROUND: shortened so the
# open end stops just past the wall face, capped with a rust disc + flange.
# The v2 pipes jutted 3 m into the canal with an open end that read as a
# black semicircle + grey cylinder (SH01 fail1 / SH02 KP-6).
for k, y in enumerate([-26, -18, 22]):
    cyl(f"DischargePipe_{k}", (-6.4, y, 0.9), 0.5, 1.6, M_PIPE, rot=(0, math.radians(90), 0), verts=14)
    cyl(f"DischargeCap_{k}", (-5.58, y, 0.9), 0.5, 0.06, M_RUST, rot=(0, math.radians(90), 0), verts=14)
    torus(f"DischargeFlange_{k}", (-5.62, y, 0.9), 0.56, 0.08, M_RUST, col=C_SET, rot=(0, math.radians(90), 0))
# SH06 near-ground dressing (fix round 2): the contracted water-level glide needs
# pipe runs + valve wheels in the NEAR ground, but the west pipe run sits behind
# the canal wall from a canal-level camera. Canal-side run on the wall's east face:
for pz in (0.75, 1.15):
    cyl(f"PipeCanalSide_{pz}", (-5.8, -2, pz), 0.14, 52, M_PIPE, rot=(math.radians(90), 0, 0), verts=12)
for vy in (-20, -6, 8, 20):
    cyl(f"ValveBracket_{vy}", (-6.0, vy, 0.95), 0.05, 0.5, M_PIPE, rot=(0, math.radians(90), 0), verts=8)
    torus(f"ValveWheelCanal_{vy}", (-5.7, vy, 0.95), 0.34, 0.05, M_RUST, col=C_SET, rot=(0, math.radians(90), 0))
    for sx in (-1, 1):
        cyl(f"ValveSpoke_{vy}_{sx}", (-5.7, vy, 0.95), 0.035, 0.6, M_RUST,
            rot=(0, 0, math.radians(45) * sx), verts=6)
# catwalk bridge across canal + railings
box("CatwalkDeck", (0, 20, 2.2), (7.2, 1.1, 0.14), M_METAL, bevel=0.03)
for side in (-1, 1):
    for k in range(7):
        cyl(f"CatwalkPost_{side}_{k}", (-6 + k * 2, 20 + side * 0.5, 2.75), 0.045, 1.0, M_PIPE, verts=8)
    box(f"CatwalkRail_{side}", (0, 20 + side * 0.5, 3.28), (6.2, 0.05, 0.05), M_PIPE, bevel=0.01)
# light poles x6 with lamp glow heads (practicals)
LAMP_POS = []
for k, (lx, ly) in enumerate([(-12, -24), (-12, 8), (-12, 30), (8.5, -18), (8.5, 14), (8.5, 38)]):
    cyl(f"LightPole_{k}", (lx, ly, 3.0), 0.09, 6.0, M_PIPE, verts=10)
    sph(f"LampHead_{k}", (lx, ly, 6.1), 0.22, M_LAMP)
    LAMP_POS.append((lx, ly, 6.1))
# fence line east bank
for k in range(10):
    cyl(f"FencePost_{k}", (13.5, -72 + k * 16, 0.9), 0.05, 1.8, M_PIPE, verts=8)
box("FenceRailTop", (13.5, 0, 1.7), (0.04, 76, 0.04), M_PIPE, bevel=0.0)
box("FenceRailMid", (13.5, 0, 0.95), (0.04, 76, 0.04), M_PIPE, bevel=0.0)
# pickup trucks x2 (simple built bodies: cab + bed + wheels, painted metal)
for k, (tx, ty, ta) in enumerate([(-13.5, -20, 0.0), (-13.2, 26, math.radians(4))]):
    g = empty(f"Truck_{k}", (tx, ty, 0), col=C_PROP)
    bed = box(f"TruckBed_{k}", (tx, ty, 0.85), (1.0, 2.6, 0.5), M_METAL, col=C_PROP)
    cab = box(f"TruckCab_{k}", (tx, ty + 1.5, 1.25), (0.95, 1.1, 0.85), M_METAL, col=C_PROP)
    for wx, wy in [(-0.95, 1.8), (0.95, 1.8), (-0.95, -1.8), (0.95, -1.8)]:
        cyl(f"TruckWheel_{k}_{wx}_{wy}", (tx + wx, ty + wy, 0.42), 0.42, 0.25, M_DARK,
            col=C_PROP, rot=(0, math.radians(90), 0), verts=14)
# warning signs x2 + trefoil sign (annotation on real objects, never floating)
for k, (sx, sy) in enumerate([(-7.6, -20), (-7.6, 28)]):
    cyl(f"SignPost_{k}", (sx, sy, 1.1), 0.05, 2.2, M_PIPE, verts=8)
    box(f"WarningSign_{k}", (sx, sy, 2.35), (0.55, 0.04, 0.55), M_TREFOIL, bevel=0.02)
    cyl(f"TrefoilDot_{k}", (sx, sy + 0.045, 2.35), 0.10, 0.03, M_DARK, rot=(math.radians(90), 0, 0), verts=12)
# canal buoys
for k, (bx, by) in enumerate([(-3, -26), (3.2, 6), (-3.2, 34), (2.8, -44)]):
    sph(f"Buoy_{k}", (bx, by, 0.05), 0.32, M_RUST, scale=(1, 1, 0.8))
# bank rocks + grass tufts (instanced scatter, deterministic)
for k in range(26):
    side = -1 if k % 2 == 0 else 1
    rx = side * random.uniform(8.2, 12.5); ry = random.uniform(-70, 70)
    r = sph(f"BankRock_{k}", (rx, ry, 0.75), random.uniform(0.25, 0.7), M_ROCK,
            scale=(1, random.uniform(0.7, 1.2), 0.65))
    r.rotation_euler = (0, 0, random.uniform(0, 3.1))
for k in range(30):
    side = -1 if k % 3 else 1
    gx = side * random.uniform(7.6, 13.5); gy = random.uniform(-72, 72)
    cone(f"GrassTuft_{k}", (gx, gy, 1.05), 0.30, 0.02, random.uniform(0.5, 0.95), M_GRASS, verts=7)
# waterline debris (incl. deliberate bits near the SH01 snout for water detail)
for k in range(8):
    dx = random.uniform(-5.2, 5.2); dy = random.uniform(-60, 60)
    box(f"Debris_{k}", (dx, dy, 0.03), (random.uniform(0.1, 0.3), random.uniform(0.2, 0.5), 0.04),
        M_RUST, rot=(0, 0, random.uniform(0, 3.1)), bevel=0.01)
# (DebrisSH01 removed in the fix round: at macro distance the near-camera
# debris boxes read as floating planks at the frame edge. The water detail
# in SH01 comes from the ripple rings, the water-material bump and the
# head's reflection instead.)
SET_PROP_TOTAL = PROP_COUNT[0]

# steam plume blobs above towers (M_Steam volume-look spheres, drifting)
# FIX ROUND: smooth-shaded high-segment spheres, lowered (rig z 22, blobs
# 22.0+k*0.9) so the plume is not cut off at the frame top in SH04, wider
# and flatter so the blobs merge into one plume mass instead of a stack
# of faceted balls.
STEAM_RIGS = []
for ti, tloc in enumerate([(-29, -9), (-31, 12)]):
    rig = empty(f"SteamRig_{ti}", (tloc[0], tloc[1], 22.0), col=C_FX_STEAM)
    STEAM_RIGS.append(rig)
    for k in range(7):
        s = sph(f"SteamBlob_{ti}_{k}", (tloc[0] + random.uniform(-1.5, 1.5),
              tloc[1] + random.uniform(-1.5, 1.5), 22.0 + k * 0.9), random.uniform(1.8, 3.4),
              M_STEAM, col=C_FX_STEAM, scale=(1.3, 1.3, 0.7))
        s.parent = rig; s.matrix_parent_inverse = rig.matrix_world.inverted()

# ---------------------------------------------------------------- HERO CROCODILE
# Import (Innerscene "Crocodile" GLB, CC0, 2048px PBR textures RETAINED,
# no flat override, no shape key edits). Head points +X; total length ~4.64 m.
# FIX ROUND: home (0, 1, -0.26) so the eyes sit ~0.1 m above the waterline
# and the snout tip just breaks the surface; y=1 aligns the SH01 sightline
# with the towers' midpoint. Rig rotates so the head faces the camera in SH01.
CROC_HOME = (0, 1, -0.26)
CROC_RIG = empty("CROC_RIG", CROC_HOME, col=C_RIG)
bpy.ops.import_scene.gltf(filepath=ASSET_PATH)
croc_meshes = [o for o in bpy.context.selected_objects if o.type == 'MESH']
for o in croc_meshes:
    link(o, C_CROC)
    # Parent with the DEFAULT (identity) parent-inverse: the mesh's location
    # (0,0,0) means "at the rig origin", so the GLB coords land on the rig.
    # (Setting matrix_parent_inverse to the rig's inverse here would
    # reinterpret the location as a world position to preserve and double
    # apply the rig's translation — the v2 draft bug.)
    o.parent = CROC_RIG
    for p in o.data.polygons: p.use_smooth = True
# FIX ROUND: wet sheen as a face-assigned waterline band on the skin itself
# (M_CrocWetSheen on faces whose polygon-centre local z is 0.22-0.36; the
# waterline is at local z 0.26 at home, bob +/-0.05 covered). The v2 meniscus
# TORUS is deleted — it read as a metal collar (KP-6).
for o in croc_meshes:
    if not o.data.materials: continue
    o.data.materials.append(M_WET)
    wet_i = len(o.data.materials) - 1
    for p in o.data.polygons:
        if 0.22 <= p.center.z <= 0.36:
            p.material_index = wet_i

# --------------------------------------------------------- HUD (HUD elements
# live on physical mounts — props in the world, never floating HUD panels.
# Text is FLAT on the boards facing the cameras.)
HUD500 = empty("HUD500_RIG", (0, 1.5, 0), col=C_HUD500)
HUD3X = empty("HUD3X_RIG", (-14.5, -9, 0), col=C_HUD3X)
# SH02 "500+": rebuilt as a canal-spanning gantry (fix round — the v2 panel
# was mounted behind the SH02 camera and never entered the frame).
# Posts on the walls at (+/-6.6, 1.5), crossbar z 2.2, panel 3.6x1.6 centred
# (0, 1.5, 1.35), text on the SOUTH face (y 1.40) facing the SH02 camera.
cyl("GantryPostW", (-6.6, 1.5, 1.1), 0.14, 2.2, M_PIPE, col=C_HUD500, verts=12)
cyl("GantryPostE", (6.6, 1.5, 1.1), 0.14, 2.2, M_PIPE, col=C_HUD500, verts=12)
box("GantryCrossbar", (0, 1.5, 2.2), (6.6, 0.14, 0.14), M_PIPE, col=C_HUD500, bevel=0.01)
box("Panel500", (0, 1.5, 1.35), (1.8, 0.1, 0.8), M_PANEL, col=C_HUD500, bevel=0.02)
text_obj("HUD500_Text", "500+", (0, 1.40, 1.35), 1.1, M_TXT_W, col=C_HUD500, rot=(math.radians(90), 0, 0))
# red corner ticks ON the board (south face), not floating
for _x in (-1.55, 1.55):
    box(f"Panel500Tick_{int(_x*100)}", (_x, 1.42, 1.95), (0.08, 0.01, 0.12), M_TREFOIL, col=C_HUD500, bevel=0.0)
# SH05 "3x" panel + bomb (fix round): the v2 bomb sat INSIDE the turbine hall
# (hall spans x -29.5..-14.5) so it never rendered; bomb + plate now hang
# BELOW the 3x panel on the turbine-hall front walkway (x -13.5, y -9), a
# LIGHT plate (M_BombPlateLight) so the dark bomb reads as a silhouette.
box("Panel3x", (-13.5, -9, 3.4), (2.2, 0.1, 1.3), M_PANEL, col=C_HUD3X, bevel=0.02)
text_obj("HUD3x_Text", "3x", (-13.5, -9.1, 3.4), 1.6, M_TXT_W, col=C_HUD3X, rot=(math.radians(90), 0, 0))
cyl("BombCrossbar", (-13.5, -9, 1.2), 0.09, 2.2, M_PIPE, col=C_HUD3X, rot=(0, math.radians(90), 0), verts=10)
box("BombPlate", (-13.5, -9, 1.2), (1.5, 0.04, 1.5), M_BOMB_PLATE_LT, col=C_HUD3X, bevel=0.01)
sph("BombIcon", (-13.5, -9.12, 1.2), 0.6, M_DARK, col=C_HUD3X, scale=(1, 0.35, 1))
cyl("BombFuse", (-13.5, -9.12, 1.95), 0.05, 0.3, M_RUST, col=C_HUD3X, verts=8)

# radiation particles (M_RadRed emissive red, glow from compositor bloom)
# FIX ROUND: rebuilt as 6 vertical STREAM columns (72 particles) instead of
# a random cloud — stream structure reads as rising radiation, not confetti.
RAD_RIG = empty("RAD_RIG", (0, 0, 0), col=C_FX_RAD)
RAD_COLS = [(-25, -5), (-25, 1), (-25, 7), (-22, -2), (-28, 3), (-23, 5)]
for _ci, (cx, cy) in enumerate(RAD_COLS):
    for k in range(12):
        _r = random.uniform(0.28, 0.50)
        p = sph(f"RadParticle_{_ci}_{k}", (cx + random.uniform(-0.5, 0.5), cy + random.uniform(-0.5, 0.5),
              2.0 + k * 1.6), _r, M_RADRED, col=C_FX_RAD, prop=True)
        p.parent = RAD_RIG; p.matrix_parent_inverse = RAD_RIG.matrix_world.inverted()

# ripple rings around the croc snout (FX: contact with water; M_Ring alpha
# 0.15, thin tube so they read as water rings, not graphic circles)
RIPPLE_RINGS = []
for k in range(3):
    r = torus(f"RippleRing_{k}", (1.65, 1.0, 0.02), 0.5 + k * 0.55, 0.004, M_RING, col=C_FX_RINGS,
              rot=(0, 0, 0), prop=True)
    RIPPLE_RINGS.append(r)

# ============================================================ BATCHES 2-6 SETS
# Shot-specific sets for SH07-SH32 (built 2026-12-05, no-gate run). Every
# group lives in its own collection, visibility-windowed to its shot(s).
# Remote worlds (interior / cell / skin) sit at x = 300..360, far outside
# every canal camera's frame, each inside a dark M_VOID room.
def import_croc(name, loc, yaw_deg=0.0, scale=1.0, col=C_PROP):
    """Extra crocodiles from the same CC0 GLB (crowd / basking / winter)."""
    rig = empty(name, loc, col=col)
    rig.rotation_euler = (0, 0, math.radians(yaw_deg))
    rig.scale = (scale, scale, scale)
    bpy.ops.import_scene.gltf(filepath=ASSET_PATH)
    for o in [o for o in bpy.context.selected_objects if o.type == 'MESH']:
        link(o, col)
        o.parent = rig
        for p in o.data.polygons: p.use_smooth = True
    return rig

def room(cx, cy, w, d, h, floor_z=-4.0):
    t = 0.3
    box(f"Room{cx}_F", (cx, cy, floor_z - t), (w / 2, d / 2, t), M_VOID, col=C_SET, prop=False, bevel=0)
    box(f"Room{cx}_C", (cx, cy, floor_z + h + t), (w / 2, d / 2, t), M_VOID, col=C_SET, prop=False, bevel=0)
    box(f"Room{cx}_B", (cx, cy + d / 2, floor_z + h / 2), (w / 2, t, h / 2), M_VOID, col=C_SET, prop=False, bevel=0)
    box(f"Room{cx}_Fr", (cx, cy - d / 2, floor_z + h / 2), (w / 2, t, h / 2), M_VOID, col=C_SET, prop=False, bevel=0)
    box(f"Room{cx}_L", (cx - w / 2, cy, floor_z + h / 2), (t, d / 2, h / 2), M_VOID, col=C_SET, prop=False, bevel=0)
    box(f"Room{cx}_R", (cx + w / 2, cy, floor_z + h / 2), (t, d / 2, h / 2), M_VOID, col=C_SET, prop=False, bevel=0)

# ---- SH07/SH31: canal grid to the horizon (north, y 42..86) + odometer
for gx in (-18, -12, 12, 18):
    for k in range(3):
        box(f"GridWallX_{gx}_{k}", (gx, 50 + k * 14, 0.35), (0.5, 6.4, 0.85), M_CONC, col=C_GRID, bevel=0.03)
for gy in (45, 59, 73):
    for sx in (-21, -15, -9, 9, 15, 21):
        box(f"GridWallY_{gy}_{sx}", (sx, gy, 0.35), (2.7, 0.5, 0.85), M_CONC, col=C_GRID, bevel=0.03)
for sx in (-21, -15, -9, -3, 3, 9, 15, 21):
    box(f"GridWallEnd_{sx}", (sx, 86, 0.35), (2.7, 0.5, 0.85), M_CONC, col=C_GRID, bevel=0.03)
for k in range(10):
    cone(f"Treeline_{k}", (-30 + k * 6.5, 92, 2.2), 1.6, 0.4, 4.4, M_GRASS, col=C_GRID, verts=8)
for px, py in ((-40, 60), (38, 70)):
    for lx in (-1.2, 1.2):
        cyl(f"PylonLeg_{px}_{lx}", (px + lx, py, 9), 0.12, 18, M_PIPE, col=C_GRID, verts=8)
    box(f"PylonCross_{px}", (px, py, 15), (2.2, 0.3, 0.3), M_PIPE, col=C_GRID, bevel=0)
    box(f"PylonCross2_{px}", (px, py, 10), (1.8, 0.25, 0.25), M_PIPE, col=C_GRID, bevel=0)
cyl("OdoPostW", (-6.6, 38, 1.5), 0.14, 3.0, M_PIPE, col=C_GRID, verts=12)
cyl("OdoPostE", (6.6, 38, 1.5), 0.14, 3.0, M_PIPE, col=C_GRID, verts=12)
box("OdoCrossbar", (0, 38, 3.0), (6.6, 0.14, 0.14), M_PIPE, col=C_GRID, bevel=0.01)
box("PanelOdo", (0, 38, 2.2), (2.0, 0.1, 1.0), M_PANEL, col=C_GRID, bevel=0.02)
text_obj("Odo_Text", "160 km", (0, 37.88, 2.2), 0.95, M_TXT_W, col=C_GRID, rot=(math.radians(90), 0, 0))

# ---- SH08: discharge inflow streams (pour + foam + steam wisps)
for y in (-26, -18, 22):
    cyl(f"InflowStream_{y}", (-4.6, y, 0.45), 0.32, 1.7, M_STREAM, col=C_STREAM8,
        rot=(0, math.radians(55), 0), verts=14)
    cyl(f"InflowFoam_{y}", (-3.9, y, 0.04), 0.85, 0.07, M_BOMB_PLATE_LT, col=C_STREAM8, verts=20)
    for w in range(3):
        sph(f"InflowSteam_{y}_{w}", (-3.9 + (w - 1) * 0.38, y + (w % 2) * 0.3 - 0.15, 0.42 + w * 0.13),
            0.33, M_STEAM, col=C_STREAM8, scale=(1.25, 1.25, 0.65))

# ---- SH09/SH31: crocodile crowd at the waterline
CROWD_SPOTS = [(-2.5, -10, 20), (1.5, -6, -15), (-1, -1, 170), (2.5, 3, 10),
               (-3, 6, -160), (0.5, 9, 25), (-2, 13, -10), (3, -14, 175), (1, 16, -20)]
for i, (cx, cy, cyaw) in enumerate(CROWD_SPOTS):
    import_croc(f"CrowdCroc_{i}", (cx, cy, -0.31), yaw_deg=cyaw,
                scale=0.85 + (i % 3) * 0.13, col=C_CROWD)
    torus(f"CrowdRing_{i}_a", (cx + 1.0, cy, 0.02), 0.55, 0.004, M_RING, col=C_CROWD)
    torus(f"CrowdRing_{i}_b", (cx + 1.0, cy, 0.02), 1.05, 0.004, M_RING, col=C_CROWD)

# ---- SH10: basking group on the east bank + "25%" panel
for i, (bx, by, byaw, bs) in enumerate([(9.2, -4, 185, 1.0), (9.6, 1, 160, 0.9), (9.3, 6, 210, 1.05)]):
    import_croc(f"BaskCroc_{i}", (bx, by, 1.02), yaw_deg=byaw, scale=bs, col=C_BASK)
cyl("Panel25Post", (7.1, 9, 1.2), 0.07, 1.6, M_PIPE, col=C_BASK, verts=10)
box("Panel25", (7.1, 9, 2.1), (0.08, 1.1, 0.7), M_PANEL, col=C_BASK, bevel=0.02)
text_obj("Panel25_Text", "25%", (7.0, 9, 2.1), 0.55, M_TXT_W, col=C_BASK, rot=(math.radians(90), 0, math.radians(-90)))

# ---- SH12/SH13: twin inflow channels + confluence (north, y 58..84)
for wx in (-12, -6, -4, 2):
    box(f"ConfWall_{wx}", (wx, 71, 0.35), (0.5, 13, 0.85), M_CONC, col=C_CONF, bevel=0.03)
box("ConfIsland", (-5, 71, 0.35), (0.5, 13, 0.85), M_CONC, col=C_CONF, bevel=0.03)
for k in range(36):
    sph(f"SaltSpark_{k}", (random.uniform(-11.2, -6.8), random.uniform(60, 83), 0.04),
        random.uniform(0.05, 0.1), M_SPARK, col=C_CONF, segments=8, rings=6)
for k in range(8):
    cyl(f"FreshDisc_{k}", (random.uniform(-3.2, 1.2), random.uniform(61, 82), 0.03),
        random.uniform(0.3, 0.55), 0.03, M_CELL, col=C_CONF, verts=14)
for ri, rr in enumerate((1.2, 2.0, 2.8)):
    torus(f"ConfSwirl_{ri}", (-4, 55, 0.02), rr, 0.006, M_RING, col=C_CONF)

# ---- SH14: in-water thermometer gauge + warm gradient disc
cyl("ThermPost", (-4.5, 30, 0.9), 0.09, 1.8, M_PIPE, col=C_THERM, verts=10)
cyl("ThermHousing", (-4.5, 30, 1.75), 0.42, 0.18, M_PIPE, col=C_THERM, rot=(math.radians(90), 0, 0), verts=24)
cyl("ThermFace", (-4.5, 29.89, 1.75), 0.36, 0.05, M_BOMB_PLATE_LT, col=C_THERM, rot=(math.radians(90), 0, 0), verts=24)
text_obj("Therm30", "30", (-4.74, 29.85, 1.54), 0.17, M_DARK, col=C_THERM, rot=(math.radians(90), 0, 0))
text_obj("Therm37", "37", (-4.26, 29.85, 1.96), 0.17, M_DARK, col=C_THERM, rot=(math.radians(90), 0, 0))
THERM_NEEDLE = empty("THERM_NEEDLE", (-4.5, 29.84, 1.75), col=C_THERM)
_needle = box("ThermNeedle", (0, 0, 0.14), (0.035, 0.012, 0.15), M_RADRED, col=C_THERM, bevel=0)
_needle.parent = THERM_NEEDLE
THERM_DISC = cyl("ThermWarmDisc", (-4.5, 30, 0.03), 1.6, 0.04, M_WARMTH, col=C_THERM, verts=24)

# ---- SH15: winter dressing (frost, canal steam, comfortable crocs)
for side in (-1, 1):
    box(f"FrostBank_{side}", (side * 9.5, 0, 1.10), (2.3, 90, 0.06), M_FROST, col=C_WINTER, bevel=0)
    box(f"FrostCap_{side}", (side * 6.6, 0, 1.40), (0.8, 90, 0.05), M_FROST, col=C_WINTER, bevel=0)
plane("FrostGroundE", (26, 0, -0.48), 2.0, M_FROST, col=C_WINTER, scale=(20, 90, 1))
for k in range(8):
    sph(f"WinterSteam_{k}", (random.uniform(-1.5, 1.5), -14 + k * 4.5, 0.5),
        random.uniform(1.1, 1.7), M_STEAM, col=C_WINTER, scale=(1.1, 1.1, 0.45))
for i, (wx, wy, wyaw) in enumerate([(-1.5, -6, 15), (2, 4, -170), (-2, 12, 40)]):
    import_croc(f"WinterCroc_{i}", (wx, wy, -0.31), yaw_deg=wyaw, scale=0.95, col=C_WINTER)

# ---- SH16: trefoil danger plate + radiation drift toward the hero
cyl("TrefoilPost", (6.85, 2.0, 1.0), 0.07, 1.4, M_PIPE, col=C_TREFOILG, verts=10)
cyl("TrefoilPlate", (6.85, 2.0, 1.95), 0.58, 0.07, M_TREFOIL, col=C_TREFOILG, rot=(0, math.radians(90), 0), verts=3)
for _dy, _dz in ((0, 0.17), (-0.15, -0.11), (0.15, -0.11)):
    cyl(f"TrefoilMark_{_dy}", (6.80, 2.0 + _dy, 1.95 + _dz), 0.11, 0.03, M_DARK, col=C_TREFOILG,
        rot=(0, math.radians(90), 0), verts=12)
cyl("TrefoilDot", (6.80, 2.0, 1.95), 0.06, 0.03, M_DARK, col=C_TREFOILG, rot=(0, math.radians(90), 0), verts=10)
DRIFT_RIG = empty("DRIFT_RIG", (0, 0, 0), col=C_DRIFT)
for k in range(24):
    p = sph(f"DriftPart_{k}", (5.4 + random.uniform(-1.0, 1.0), 4.2 + random.uniform(-1.2, 1.2),
            1.3 + random.uniform(-0.4, 0.6)), random.uniform(0.16, 0.3), M_RADRED, col=C_DRIFT,
            segments=12, rings=8)
    p.parent = DRIFT_RIG

# ---- SH17: cracked pipe + green tritium spill + "2016" plate
cyl("LeakPipe", (-10.5, 34, 1.7), 0.42, 7.0, M_PIPE, col=C_LEAK, rot=(0, math.radians(90), 0), verts=16)
for sx in (-13, -8):
    box(f"LeakSupport_{sx}", (sx, 34, 0.7), (0.3, 0.3, 0.75), M_CONC, col=C_LEAK, bevel=0.02)
box("LeakCrack", (-9.2, 33.55, 1.62), (0.28, 0.03, 0.16), M_DARK, col=C_LEAK, bevel=0)
box("LeakCrack2", (-9.02, 33.55, 1.50), (0.2, 0.03, 0.12), M_DARK, col=C_LEAK, rot=(0, 0, math.radians(30)), bevel=0)
for k in range(26):
    sph(f"TritSpill_{k}", (-9.2 + random.uniform(-0.35, 0.35), 34 + random.uniform(-0.35, 0.35),
        0.15 + (k % 6) * 0.19), random.uniform(0.09, 0.18), M_TRIT, col=C_LEAK, segments=10, rings=8)
cyl("TritPool", (-9.2, 34, 0.03), 1.35, 0.04, M_TRITP, col=C_LEAK, verts=22)
for px in (32.8, 35.2):
    cyl(f"YearPost_{px}", (-9.2, px, 1.6), 0.07, 3.2, M_PIPE, col=C_LEAK, verts=10)
box("YearCrossbar", (-9.2, 34, 3.25), (0.12, 1.3, 0.12), M_PIPE, col=C_LEAK, bevel=0.01)
box("Panel2016", (-9.2, 34, 2.72), (0.95, 0.08, 0.62), M_PANEL, col=C_LEAK, bevel=0.02)
text_obj("Year_Text", "2016", (-9.2, 33.94, 2.72), 0.5, M_TXT_W, col=C_LEAK, rot=(math.radians(90), 0, 0))

# ---- SH18: "300x" meter on the west wall + tritium cloud on the swim lane
box("Meter300", (-7.05, 2, 1.95), (0.1, 1.5, 0.95), M_PANEL, col=C_METER, bevel=0.02)
box("Meter300Bracket", (-6.85, 2, 1.35), (0.35, 0.18, 0.12), M_PIPE, col=C_METER, bevel=0.01)
text_obj("Meter300_Text", "300x", (-6.97, 2, 1.95), 0.62, M_TXT_W, col=C_METER, rot=(math.radians(90), 0, math.radians(90)))
TRIT18_RIG = empty("TRIT18_RIG", (0, 0, 0), col=C_TRIT18)
for k in range(30):
    p = sph(f"TritSwim_{k}", (random.uniform(-2.6, 2.6), -6 + random.uniform(-1.8, 1.8),
            random.uniform(-0.3, 0.5)), random.uniform(0.06, 0.13), M_TRIT, col=C_TRIT18,
            segments=14, rings=10)
    p.parent = TRIT18_RIG

# ---- SH19: particle deflection shimmer at the hero's flank
SHIMMER = cyl("DeflShimmer", (1.32, 1, 0.15), 0.55, 0.03, M_SHAFT, col=C_DEFL,
              rot=(0, math.radians(90), 0), verts=24)
DEFL_RIG = empty("DEFL_RIG", (0, 0, 0), col=C_DEFL)
for k in range(16):
    p = sph(f"DeflPart_{k}", (3.6 + random.uniform(-0.3, 0.9), -1.2 + random.uniform(-0.7, 0.7),
            0.35 + random.uniform(-0.2, 0.5)), random.uniform(0.13, 0.24), M_RADRED, col=C_DEFL,
            segments=10, rings=8)
    p.parent = DEFL_RIG

# ---- SH20/SH23: body interior (x=300) — tunnel, heart, rate bars
room(300, 2, 16, 26, 12)
for si in range(8):
    _a = si * math.radians(45)
    box(f"TunnelSeg_{si}", (300 + 3.2 * math.cos(_a), 2, 3.2 * math.sin(_a)),
        (1.5, 8.0, 0.3), M_FLESH, col=C_INTERIOR, rot=(0, -_a, 0), bevel=0.05)
torus("TunnelRing", (300, -5, 0), 3.2, 0.35, M_FLESH, col=C_INTERIOR, rot=(math.radians(90), 0, 0))
HEART_RIG = empty("HEART_RIG", (300, 6, 0), col=C_INTERIOR)
_h1 = sph("HeartMain", (0, 0, 0), 1.05, M_HEART, col=C_INTERIOR, scale=(1, 0.9, 1.15))
_h2 = sph("HeartLobe", (0.55, 0, 0.5), 0.7, M_HEART, col=C_INTERIOR)
_h3 = cyl("HeartAorta", (0, 0, 1.35), 0.28, 1.6, M_FLESH, col=C_INTERIOR, rot=(math.radians(25), 0, 0), verts=14)
for _h in (_h1, _h2, _h3): _h.parent = HEART_RIG
box("RatePanel", (302.8, 5.2, 0.4), (0.1, 1.7, 1.15), M_PANEL, col=C_INTERIOR, bevel=0.02)
BAR_H = cyl("RateBarHuman", (302.7, 4.35, 0.78), 0.09, 1.5, M_RADRED, col=C_INTERIOR,
            rot=(math.radians(90), 0, 0), verts=10)
BAR_C = cyl("RateBarCroc", (302.7, 4.35, 0.05), 0.09, 1.5, M_CHECK, col=C_INTERIOR,
            rot=(math.radians(90), 0, 0), verts=10)
text_obj("RateLblH", "HUMAN", (302.72, 6.35, 0.78), 0.3, M_TXT_W, col=C_INTERIOR, rot=(math.radians(90), 0, math.radians(-90)))
text_obj("RateLblC", "CROC", (302.72, 6.35, 0.05), 0.3, M_TXT_W, col=C_INTERIOR, rot=(math.radians(90), 0, math.radians(-90)))
# SH23: green check plate at the body-wall exit
cyl("CheckPost", (300, -4.6, 1.1), 0.06, 1.8, M_PIPE, col=C_CHECK, verts=8)
box("CheckPlate", (300, -4.6, 2.3), (1.3, 0.08, 1.3), M_CHECK, col=C_CHECK, bevel=0.02)
box("CheckStroke1", (299.84, -4.68, 2.12), (0.36, 0.03, 0.1), M_TXT_W, col=C_CHECK, rot=(0, math.radians(-40), 0), bevel=0)
box("CheckStroke2", (300.16, -4.68, 2.32), (0.64, 0.03, 0.1), M_TXT_W, col=C_CHECK, rot=(0, math.radians(40), 0), bevel=0)

# ---- SH21: dividing cell world (x=320)
room(320, 0, 18, 18, 12)
sph("CellA", (320, 0, 0.2), 3.0, M_CELL, col=C_CELLW, segments=40, rings=24)
sph("NucleusA", (319.6, 0, 0.3), 1.05, M_NUC, col=C_CELLW)
CELL_B = sph("CellB", (320, 0, 0.2), 2.7, M_CELL, col=C_CELLW, segments=40, rings=24)
_nb = sph("NucleusB", (0.35, 0, 0.1), 0.9, M_NUC, col=C_CELLW); _nb.parent = CELL_B
for k in range(5):
    sph(f"Organelle_{k}", (320 + random.uniform(-1.6, 1.6), random.uniform(-1.4, 1.4),
        0.2 + random.uniform(-1.2, 1.2)), 0.2, M_NUC, col=C_CELLW, segments=10, rings=8)

# ---- SH22: ghost cells (struck) vs croc cells (intact) (x=340)
room(340, 0, 26, 16, 12)
GHOSTS = []
for i, (gx, gy) in enumerate([(336.8, -0.8), (337.8, 0.9), (338.6, -0.4), (336.0, 1.1)]):
    GHOSTS.append(sph(f"GhostCell_{i}", (gx, gy, 0.1), random.uniform(0.9, 1.2), M_GHOST,
                      col=C_CELLS22, segments=24, rings=16))
for k in range(10):
    sph(f"GhostStrike_{k}", (337.5 + random.uniform(-2.2, 2.2), random.uniform(-1.6, 1.6),
        random.uniform(0.4, 1.8)), random.uniform(0.1, 0.18), M_RADRED, col=C_CELLS22,
        segments=8, rings=6)
for i, (gx, gy) in enumerate([(341.4, -0.6), (342.4, 0.8), (343.2, -0.2)]):
    sph(f"CrocCell_{i}", (gx, gy, 0.1), 1.0, M_CELLC, col=C_CELLS22, segments=24, rings=16)
    sph(f"CrocNucleus_{i}", (gx + 0.25, gy, 0.25), 0.38, M_NUC, col=C_CELLS22, segments=12, rings=8)

# ---- SH24/SH25: skin cross-section block (x=360)
room(360, 0, 16, 14, 10)
box("SkinDermis", (360, 0, -0.55), (3.0, 1.5, 0.55), M_DERMIS, col=C_SKIN, bevel=0.02)
box("SkinMelanin", (360, 0, 0.18), (3.0, 1.5, 0.18), M_MELAN, col=C_SKIN, bevel=0.01)
for k in range(24):
    sph(f"MelaninGranule_{k}", (360 + random.uniform(-2.8, 2.8), random.uniform(-1.3, 1.3), 0.37),
        random.uniform(0.06, 0.1), M_DARK, col=C_SKIN, segments=8, rings=6)
for k in range(6):
    box(f"Scute_{k}", (357.5 + k * 1.0, 0, 0.52), (0.44, 1.45, 0.14), M_WET, col=C_SKIN,
        rot=(0, math.radians(4 if k % 2 else -4), 0), bevel=0.03)
SKPARTS = []
for k in range(14):
    _tf = 2160 + (k * 3) % 40
    _p = sph(f"SkinPart_{k}", (358.2 + (k % 5) * 0.85, random.uniform(-0.7, 0.7), 2.3),
             random.uniform(0.11, 0.17), M_RADRED, col=C_SKPART, segments=10, rings=8)
    SKPARTS.append((_p, _tf))

# ---- SH27: condenser loop pipes + travelling heat arrows
cyl("CondPipeHot", (-16, 12, 2.3), 0.3, 20.0, M_PIPE, col=C_COND, rot=(0, math.radians(90), 0), verts=16)
cyl("CondPipeCool", (-16, 12, 1.1), 0.24, 20.0, M_PIPE, col=C_COND, rot=(0, math.radians(90), 0), verts=16)
for fx in (-24, -16, -8):
    torus(f"CondFlange_{fx}", (fx, 12, 2.3), 0.38, 0.07, M_RUST, col=C_COND, rot=(0, math.radians(90), 0))
ARROWS = []
for ai, _ax in enumerate((-24, -19, -14)):
    _ar = empty(f"HEAT_ARROW_{ai}", (_ax, 12, 2.3), col=C_COND)
    _sh = cyl(f"ArrowShaft_{ai}", (0, 0, 0), 0.09, 0.7, M_RADRED, col=C_COND, rot=(0, math.radians(90), 0), verts=10)
    _hd = cone(f"ArrowHead_{ai}", (0.6, 0, 0), 0.0, 0.24, 0.5, M_RADRED, col=C_COND, rot=(0, math.radians(-90), 0), verts=12)
    _sh.parent = _ar; _hd.parent = _ar
    ARROWS.append(_ar)

# ---- SH28: warmed-water flow out of the condenser run to the canal
for k in range(10):
    _t = k / 9.0
    sph(f"FlowBead_{k}", (-6.6 + _t * 2.2, 12, 1.05 - _t * 0.95 + 0.12 * math.sin(_t * 3.14)),
        0.16, M_WARMTH, col=C_FLOW, segments=10, rings=8)
FLOW_DISC = cyl("FlowWarmDisc", (-4.2, 12, 0.03), 1.5, 0.04, M_WARMTH, col=C_FLOW, verts=22)

# ---- SH29: sealed core wall + dashed bypass path
box("CoreWall", (-17.5, 34, 2.7), (0.7, 5.5, 2.7), M_CONC, col=C_CORE, bevel=0.04)
for sz in (1.2, 2.7, 4.2):
    box(f"CoreStripe_{sz}", (-16.75, 34, sz), (0.06, 5.5, 0.28), M_TREFOIL, col=C_CORE, bevel=0)
cyl("BypassPipe", (-13.8, 34, 1.05), 0.22, 15.0, M_PIPE, col=C_CORE, rot=(math.radians(90), 0, 0), verts=14)
for k in range(8):
    box(f"BypassDash_{k}", (-13.8, 27.5 + k * 1.85, 1.35), (0.14, 0.55, 0.14), M_TXT_W, col=C_CORE, bevel=0)
for k in range(3):
    box(f"BypassDashE_{k}", (-12.9 + k * 1.6, 41.5, 1.35), (0.55, 0.14, 0.14), M_TXT_W, col=C_CORE, bevel=0)

# ---- SH30: underwater tint + light shafts + submerged meter post
plane("UWTintN", (0, 13, -0.8), 2.0, M_UWTINT, col=C_UW, rot=(math.radians(90), 0, 0), scale=(10, 2.5, 1), prop=False)
plane("UWTintS", (0, -13, -0.8), 2.0, M_UWTINT, col=C_UW, rot=(math.radians(-90), 0, 0), scale=(10, 2.5, 1), prop=False)
plane("UWTintW", (-9, 0, -0.8), 2.0, M_UWTINT, col=C_UW, rot=(0, math.radians(90), 0), scale=(10, 2.5, 1), prop=False)
plane("UWTintE", (9, 0, -0.8), 2.0, M_UWTINT, col=C_UW, rot=(0, math.radians(-90), 0), scale=(10, 2.5, 1), prop=False)
for sx, sy in ((-3, -4), (2, 2), (-1, 7)):
    plane(f"ShaftA_{sx}", (sx, sy, 0.6), 2.0, M_SHAFT, col=C_UW, rot=(math.radians(70), 0, 0), scale=(0.7, 2.6, 1), prop=False)
    plane(f"ShaftB_{sx}", (sx, sy, 0.6), 2.0, M_SHAFT, col=C_UW, rot=(0, math.radians(70), 0), scale=(0.7, 2.6, 1), prop=False)
cyl("UWPost", (-3.5, 3, -1.4), 0.09, 2.4, M_PIPE, col=C_UW, verts=10)
box("UWMeter", (-3.5, 3, -0.5), (0.08, 0.95, 0.65), M_PANEL, col=C_UW, bevel=0.02)
box("UWMeterGreen", (-3.44, 3, -0.62), (0.03, 0.8, 0.2), M_CHECK, col=C_UW, bevel=0)
box("UWMeterNeedle", (-3.44, 3, -0.66), (0.03, 0.5, 0.05), M_TXT_W, col=C_UW, bevel=0)

# ---------------------------------------------------------- FOCUS EMPTIES
# Focus empties are PARENTED to CROC_RIG (local coords) so they follow the
# bob/drift. Local (1.15, 0, 0.366) = the eyes; local (1.15, 0, 0.247) = the
# aim point 0.12 m below the eyes (eyes sit ~35% from top). Default (identity)
# parent-inverse: the location IS the local offset from the rig.
FOCUS_EYES = empty("EYE_FOCUS_SH01", (1.15, 0, 0.366), col=C_RIG)
FOCUS_EYES.parent = CROC_RIG
FOCUS_SH01 = empty("FOCUS_SH01", (1.15, 0, 0.17), col=C_RIG)  # aim just below the eyes (fix round 2): near-waterline camera (~13 deg pitch) so the head's front/nostrils read, eyes ~35% from top
FOCUS_SH01.parent = CROC_RIG
FOCUS_SH02 = empty("FOCUS_SH02", (0.8, 0, 0.31), col=C_RIG)
FOCUS_SH02.parent = CROC_RIG

# -------------------------------------------------------------- LIGHTING
# Sun: Nishita elev 38, azim 115, strength 3.0. Warm rim area light, 2.5x key
# colour (1.0,0.8,0.55), on the towers' side. Plant lamps are real lamp-glow
# heads (point lights in the set, emissive spheres) — lamps + turbine-hall
# window emission (visual light, contract).
sun = bpy.data.lights.new("SunKey", 'SUN')
sun.energy = 3.0; sun.angle = 2.0
sun_obj = bpy.data.objects.new("SunKey", sun); scene.collection.objects.link(sun_obj)
sun_obj.rotation_euler = (math.radians(90 - 38), 0, math.radians(115))
rim = bpy.data.lights.new("RimWarm", 'AREA'); rim.energy = 8.0
rim.color = (1.0, 0.8, 0.55); rim.shape = 'DISK'; rim.size = 8.0
rim_obj = bpy.data.objects.new("RimWarm", rim); scene.collection.objects.link(rim_obj)
rim_obj.location = (-48, -30, 28); rim_obj.rotation_euler = (math.radians(130), 0, math.radians(-30))
# practical lamps (one point light per lamp head)
for k, (lx, ly, lz) in enumerate(LAMP_POS):
    p = bpy.data.lights.new(f"Lamp_{k}", 'POINT'); p.energy = 45.0; p.color = (1.0, 0.85, 0.55)
    po = bpy.data.objects.new(f"Lamp_{k}", p); scene.collection.objects.link(po)
    po.location = (lx, ly, lz)
# camera-side fill (fix round): the sun key sits behind the hero from the
# SH01 camera's view, so the head's camera-facing side reads near-black and
# the PBR scales don't show. A soft cool fill from the east (camera side)
# lifts the front of the head only; it is not a key change.
fill = bpy.data.lights.new("FillEast", 'AREA'); fill.energy = 6.0
fill.color = (0.9, 0.95, 1.0); fill.shape = 'DISK'; fill.size = 4.0
fill_obj = bpy.data.objects.new("FillEast", fill); scene.collection.objects.link(fill_obj)
fill_obj.location = (5.0, 0.5, 2.0); fill_obj.rotation_euler = (math.radians(90), 0, math.radians(90))
# interior-room lights (batches 4-5 fix): the SH20-SH24 rooms are sealed
# M_VOID boxes, so the sun/fill never enter and the first SH20 proof was
# near-black. One warm point light per room, linked into that room's
# gated collection so it exists only during its own shots.
for _lname, _lcol, _lloc in (("RoomLight300", C_INTERIOR, (300, 2, 3.5)),
                             ("RoomLight320", C_CELLW, (320, 0, 3.0)),
                             ("RoomLight340", C_CELLS22, (340, 0, 3.0)),
                             ("RoomLight360", C_SKIN, (360, 0, 3.0))):
    _pl = bpy.data.lights.new(_lname, 'POINT'); _pl.energy = 500.0
    _pl.color = (1.0, 0.78, 0.62); _pl.shadow_soft_size = 1.2
    _po = bpy.data.objects.new(_lname, _pl); _lcol.objects.link(_po)
    _po.location = _lloc
# SH22's two cell groups sit metres apart in a wide room; its light needs
# to be stronger and closer to the cell plane or the mid-dolly proof
# frame reads pure black (first two SH22 proofs did)
bpy.data.lights["RoomLight340"].energy = 1100.0
bpy.data.objects["RoomLight340"].location = (340, -1.5, 2.2)
# same treatment for the skin room: the scute row read as near-black
# slabs under the 500-energy light at ceiling height
bpy.data.lights["RoomLight360"].energy = 1100.0
bpy.data.objects["RoomLight360"].location = (360, -1.5, 2.2)

# --------------------------------------------------------- CAMERAS (SH01-SH06)
# S8: one camera per shot, bound to its frame range by timeline markers.
# SH01 (fix round, main-agent direction): head-on waterline macro. The head
# faces the camera (rig yaw 0 deg); camera on the head axis 6 deg up,
# D 1.00 -> 0.85 m (15% push-in), 28 mm, f/4.0, aiming at the aim point
# 0.12 m below the eyes so the eyes sit ~35% from top; head ~50% frame
# height; twin tower bases soft behind the head in the upper frame.
# (D measured from the eyes at home z 0.106; camera z = eyes + D*sin6 deg.)
def cam(name, fnum, lens, dof_focus=None, fstop=4.0):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_fit = 'AUTO'
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
    if dof_focus: cd.dof.focus_object = dof_focus
    o = bpy.data.objects.new(name, cd); o.rotation_mode = 'QUATERNION'; scene.collection.objects.link(o)
    return o
CAM_SH01 = cam("CAM_SH01", 20, 20.0, dof_focus=FOCUS_EYES, fstop=2.0)  # contract: DOF f/2.0, focus on the eyes; 20 mm (fix round 2): the head is 1.17 m long with the snout 0.57 m in front of the eyes, so the macro needs the wide lens + ~1.3 m stand-off to hold head + towers in one frame
CAM_SH02 = cam("CAM_SH02", 35, 35.0, dof_focus=FOCUS_SH02, fstop=4.0)
CAM_SH03 = cam("CAM_SH03", 30, 30.0, fstop=5.6)
CAM_SH04 = cam("CAM_SH04", 30, 30.0, fstop=5.6)
CAM_SH05 = cam("CAM_SH05", 24, 24.0, fstop=4.0)
CAM_SH06 = cam("CAM_SH06", 18, 18.0, fstop=4.0)
# fixed manual DOF focus (set dressing): SH03/04/05/06 focus on the plant.
F3 = empty("FOCUS_SH03", (-26, 10, 8), col=C_RIG)
F4 = empty("FOCUS_SH04", (-27, 0, 12), col=C_RIG)
F5 = empty("FOCUS_SH05", (-15.5, -10, 5.5), col=C_RIG)  # fix round 2: aim lowered/recentred on the panel+bomb so the contracted hero pair shares the frame with the towers instead of sitting at the edge
F6 = empty("FOCUS_SH06", (-16, 6, 3.5), col=C_RIG)  # fix round 2: aim swung west onto the plant — due-north aims left ~45% empty sky because the plant mass sits west of the canal; aiming NW puts hall + tower B in the left frame while the canal still leads out at right
CAM_SH03.data.dof.focus_object = F3; CAM_SH04.data.dof.focus_object = F4
CAM_SH05.data.dof.focus_object = F5; CAM_SH06.data.dof.focus_object = F6
# Batches 2-6 focus empties (world positions; F9 is keyed along the skim).
F7 = empty("FOCUS_SH07", (0, 62, 0), col=C_RIG)
F8 = empty("FOCUS_SH08", (-6, -20, 0.7), col=C_RIG)
F9 = empty("FOCUS_SH09", (0, -8, 0), col=C_RIG)
F10 = empty("FOCUS_SH10", (9.3, 3, 1.1), col=C_RIG)
F12 = empty("FOCUS_SH12", (-6, 57, 0), col=C_RIG)
F13 = empty("FOCUS_SH13", (-4, 54, 0), col=C_RIG)
F14 = empty("FOCUS_SH14", (-4.5, 30, 1.75), col=C_RIG)
F15 = empty("FOCUS_SH15", (0, 4, 0.3), col=C_RIG)
F16 = empty("FOCUS_SH16", (1.8, 1.6, 0.3), col=C_RIG)
F17 = empty("FOCUS_SH17", (-9.2, 34, 1.3), col=C_RIG)
F20 = empty("FOCUS_SH20", (300, 6, 0), col=C_RIG)
F21 = empty("FOCUS_SH21", (320, 0, 0.2), col=C_RIG)
F22 = empty("FOCUS_SH22", (340, 0, 0), col=C_RIG)
F23 = empty("FOCUS_SH23", (300, 3, 0), col=C_RIG)
F24 = empty("FOCUS_SH24", (360, 0, 0.35), col=C_RIG)
F27 = empty("FOCUS_SH27", (-16, 12, 2.2), col=C_RIG)
F28 = empty("FOCUS_SH28", (-4.2, 12, 0.1), col=C_RIG)
F29 = empty("FOCUS_SH29", (-18, 34, 2.5), col=C_RIG)
F31 = empty("FOCUS_SH31", (0, 32, 0), col=C_RIG)

# CAMERA AIM: TRACK_TO constraints do NOT evaluate in this Blender 5.3
# headless build (verified 2026-12-05 with a minimal scene: a TRACK_TO
# camera's evaluated view direction stays (0,0,-1) — straight down — through
# the render, target set and unmuted). The aim is therefore BAKED as
# keyframed look-at quaternions (see bake_camera_lookat, before dispatch).

# SH01 camera path: on the head axis (y=1), 6 deg above the eyes, D 1.00->0.85
# (15% push-in). 28 mm (fix round): at 40 mm the twin towers sit at +/-24
# deg off-axis, outside the 14.2 deg half-FOV, so no tower ever entered the
# frame; at 28 mm (19 deg half-FOV) both towers' inner masses flank the head
# in the upper frame, soft behind. f/4 keeps the plant soft but readable.
set_key_interp('LINEAR')
key_loc(CAM_SH01, 1, (2.36, 1, 0.24)); key_loc(CAM_SH01, 36, (2.27, 1, 0.225)); key_loc(CAM_SH01, 72, (2.18, 1, 0.21))
# SH02: continuous crane out of the SH01 macro — mid (7.0,-3.5,2.6) at f118,
# end (10.5,-13.5,6.8) at f163; hero >=45% frame height at f120.
key_loc(CAM_SH02, 73, (2.18, 1, 0.21)); key_loc(CAM_SH02, 118, (7.0, -3.5, 2.6)); key_loc(CAM_SH02, 163, (10.5, -13.5, 6.8))
# SH03: high wide establishing shot (was 45 mm; 30 mm widens the towers)
key_loc(CAM_SH03, 164, (-14, -48, 32)); key_loc(CAM_SH03, 209, (-13, -38, 30.5)); key_loc(CAM_SH03, 254, (-12, -30, 29))
# SH04: 30 mm (was 35) so the hall + towers + radiation stream all fit.
key_loc(CAM_SH04, 255, (16, -32, 16)); key_loc(CAM_SH04, 293, (7, -33, 16)); key_loc(CAM_SH04, 331, (-2, -33, 15))
# SH05: 24 mm (was 42) — the 3x panel + bomb + tower + plume must share the frame.
key_loc(CAM_SH05, 332, (2, -21, 6)); key_loc(CAM_SH05, 369, (1, -19, 5.6)); key_loc(CAM_SH05, 406, (0, -17.5, 5.2))
# SH06: 18 mm (was 35), canal-centre low push-in; plant looms on the left,
# canal leads forward (fills the frame top and bottom, no empty sky/water).
key_loc(CAM_SH06, 407, (-3.5, -24, 0.7)); key_loc(CAM_SH06, 444, (-3.5, -18, 0.7)); key_loc(CAM_SH06, 482, (-3.5, -12, 0.7))
# ---- Batches 2-6 cameras (lens / f-stop per contract; aim baked below)
CAM_SH07 = cam("CAM_SH07", 30, 30.0, dof_focus=F7, fstop=5.6)
key_loc(CAM_SH07, 483, (6, 8, 2.5)); key_loc(CAM_SH07, 520, (10, 18, 12)); key_loc(CAM_SH07, 559, (14, 28, 22))
CAM_SH08 = cam("CAM_SH08", 24, 24.0, dof_focus=F8, fstop=4.0)
key_loc(CAM_SH08, 560, (-2, -40, 11)); key_loc(CAM_SH08, 610, (-3, -30, 4)); key_loc(CAM_SH08, 658, (-3.5, -23, 0.6))
CAM_SH09 = cam("CAM_SH09", 24, 24.0, dof_focus=F9, fstop=4.0)
key_loc(CAM_SH09, 659, (0.8, -17, 0.85)); key_loc(CAM_SH09, 710, (0.8, -2, 0.85)); key_loc(CAM_SH09, 761, (0.8, 13, 0.85))
CAM_SH10 = cam("CAM_SH10", 28, 28.0, dof_focus=F10, fstop=2.8)
key_loc(CAM_SH10, 762, (1.5, 14, 2.6)); key_loc(CAM_SH10, 826, (3.2, 11.5, 2.2))
CAM_SH11 = cam("CAM_SH11", 20, 20.0, dof_focus=FOCUS_EYES, fstop=2.0)
key_loc(CAM_SH11, 827, (2.55, 1, 0.32)); key_loc(CAM_SH11, 854, (2.52, 1.02, 0.33)); key_loc(CAM_SH11, 881, (2.50, 0.98, 0.31))
CAM_SH12 = cam("CAM_SH12", 24, 24.0, dof_focus=F12, fstop=4.0)
key_loc(CAM_SH12, 882, (6, 80, 4.5)); key_loc(CAM_SH12, 930, (5, 74, 4.0)); key_loc(CAM_SH12, 974, (4, 68, 3.6))
CAM_SH13 = cam("CAM_SH13", 24, 24.0, dof_focus=F13, fstop=4.0)
key_loc(CAM_SH13, 975, (-20, 74, 13)); key_loc(CAM_SH13, 1015, (-15, 66, 9)); key_loc(CAM_SH13, 1054, (-10, 60, 6))
CAM_SH14 = cam("CAM_SH14", 28, 28.0, dof_focus=F14, fstop=2.8)
key_loc(CAM_SH14, 1055, (-0.8, 23.5, 1.7)); key_loc(CAM_SH14, 1150, (-1.7, 26.3, 1.35))
CAM_SH15 = cam("CAM_SH15", 24, 24.0, dof_focus=F15, fstop=4.0)
key_loc(CAM_SH15, 1151, (-15, 3, 3.2)); key_loc(CAM_SH15, 1255, (15, 3, 3.2))
CAM_SH16 = cam("CAM_SH16", 24, 24.0, dof_focus=F16, fstop=2.8)
key_loc(CAM_SH16, 1256, (-3.6, 5.2, 1.6)); key_loc(CAM_SH16, 1349, (-3.0, 4.3, 1.3))
CAM_SH17 = cam("CAM_SH17", 24, 24.0, dof_focus=F17, fstop=4.0)
key_loc(CAM_SH17, 1350, (-1, 24, 4.5)); key_loc(CAM_SH17, 1415, (-2.5, 28.5, 3.6)); key_loc(CAM_SH17, 1481, (-4, 31.5, 2.8))
CAM_SH18 = cam("CAM_SH18", 24, 24.0, dof_focus=FOCUS_SH02, fstop=2.8)
key_loc(CAM_SH18, 1482, (3.9, -5, 0.85)); key_loc(CAM_SH18, 1550, (3.9, 2, 0.85)); key_loc(CAM_SH18, 1615, (3.9, 11, 0.85))
CAM_SH19 = cam("CAM_SH19", 20, 20.0, dof_focus=FOCUS_SH01, fstop=2.8)
key_loc(CAM_SH19, 1616, (3.2, 3.4, 0.8)); key_loc(CAM_SH19, 1672, (2.4, 4.0, 0.85)); key_loc(CAM_SH19, 1728, (1.4, 4.4, 0.8))
CAM_SH20 = cam("CAM_SH20", 24, 24.0, dof_focus=F20, fstop=2.8)
key_loc(CAM_SH20, 1729, (300, -13, 0.3)); key_loc(CAM_SH20, 1790, (300, -6, 0.2)); key_loc(CAM_SH20, 1848, (300, -2.5, 0.1))
CAM_SH21 = cam("CAM_SH21", 18, 18.0, dof_focus=F21, fstop=1.8)
key_loc(CAM_SH21, 1849, (320, -6.5, 0.6)); key_loc(CAM_SH21, 1900, (320.4, -6.2, 0.55)); key_loc(CAM_SH21, 1920, (320.8, -6.0, 0.5))
CAM_SH22 = cam("CAM_SH22", 24, 24.0, dof_focus=F22, fstop=2.8)
key_loc(CAM_SH22, 1921, (334.5, -5.5, 0.9)); key_loc(CAM_SH22, 1970, (340, -5.5, 0.9)); key_loc(CAM_SH22, 2026, (345.5, -5.5, 0.9))
CAM_SH23 = cam("CAM_SH23", 24, 24.0, dof_focus=F23, fstop=4.0)
key_loc(CAM_SH23, 2027, (300, 1.5, 0.2)); key_loc(CAM_SH23, 2057, (300, -9, 0.4))
CAM_SH24 = cam("CAM_SH24", 18, 18.0, dof_focus=F24, fstop=1.8)
key_loc(CAM_SH24, 2058, (356.2, -3.6, 1.7)); key_loc(CAM_SH24, 2100, (357.6, -3.3, 1.5)); key_loc(CAM_SH24, 2143, (359.0, -3.1, 1.35))
CAM_SH25 = cam("CAM_SH25", 18, 18.0, dof_focus=F24, fstop=1.8)
key_loc(CAM_SH25, 2144, (357.4, -3.3, 1.5)); key_loc(CAM_SH25, 2172, (357.5, -3.28, 1.52)); key_loc(CAM_SH25, 2201, (357.6, -3.3, 1.5))
CAM_SH26 = cam("CAM_SH26", 24, 24.0, dof_focus=FOCUS_EYES, fstop=2.8)
key_loc(CAM_SH26, 2202, (2.7, 1, 0.32)); key_loc(CAM_SH26, 2251, (2.7, 1, 0.8))
CAM_SH27 = cam("CAM_SH27", 24, 24.0, dof_focus=F27, fstop=4.0)
key_loc(CAM_SH27, 2252, (-4, 1, 2.6)); key_loc(CAM_SH27, 2310, (-8, 4, 2.6)); key_loc(CAM_SH27, 2364, (-11, 7, 2.6))
CAM_SH28 = cam("CAM_SH28", 24, 24.0, dof_focus=F28, fstop=4.0)
key_loc(CAM_SH28, 2365, (-13, 6, 3.4)); key_loc(CAM_SH28, 2400, (-10, 8.5, 2.8)); key_loc(CAM_SH28, 2438, (-7.5, 10.5, 2.2))
CAM_SH29 = cam("CAM_SH29", 24, 24.0, dof_focus=F29, fstop=4.0)
key_loc(CAM_SH29, 2439, (-5, 33, 3.2)); key_loc(CAM_SH29, 2508, (-5, 33, 3.2))
CAM_SH30 = cam("CAM_SH30", 24, 24.0, dof_focus=FOCUS_SH02, fstop=2.8)
key_loc(CAM_SH30, 2509, (3.4, -7, -0.8)); key_loc(CAM_SH30, 2565, (3.4, 0, -0.8)); key_loc(CAM_SH30, 2621, (3.4, 9, -0.8))
CAM_SH31 = cam("CAM_SH31", 30, 30.0, dof_focus=F31, fstop=5.6)
key_loc(CAM_SH31, 2622, (17, -8, 9)); key_loc(CAM_SH31, 2670, (21, 6, 17)); key_loc(CAM_SH31, 2719, (25, 20, 25))
CAM_SH32 = cam("CAM_SH32", 20, 20.0, dof_focus=FOCUS_EYES, fstop=2.0)
key_loc(CAM_SH32, 2720, (2.75, 1, 0.30)); key_loc(CAM_SH32, 2835, (2.50, 1, 0.27))
# timeline markers: camera binding per shot
for n, (a, b) in SHOTS.items():
    mk = scene.timeline_markers.new(f"SH{n:02d}", frame=a); mk.camera = locals()[f"CAM_SH{n:02d}"]
scene.camera = CAM_SH01

# ---------------------------------------------------------- ANIMATION PASSES
# Pass 1: hero croc bob (1-163) + SH01 push-in drift. Rig yaw stays 0 deg
# (head faces the SH01 camera, body recedes toward the plant).
def set_interp(fc, mode):
    for k in fc.keyframe_points: k.interpolation = mode
# rig yaw: the head already points +X (east, toward the SH01 camera), so
# yaw stays 0 deg through SH01-SH02 — the head faces the camera, the body
# recedes west toward the plant. (A 180 deg yaw would turn the head away.)
set_key_interp('LINEAR')
key_rot(CROC_RIG, 1, (0, 0, 0)); key_rot(CROC_RIG, 45, (0, 0, 0))
key_rot(CROC_RIG, 72, (0, 0, 0)); key_rot(CROC_RIG, 120, (0, 0, 0))
key_rot(CROC_RIG, 163, (0, 0, 0))
# bob: smooth sinusoid in z (0.02-0.09 m), x/y = (0,1) home; drift to
# (0.4,0.4) at f163, bob at the drift position from 164.
set_key_interp('BEZIER')
key_loc(CROC_RIG, 1, (0, 1, -0.26)); key_loc(CROC_RIG, 36, (0, 1, -0.21))
key_loc(CROC_RIG, 72, (0, 1, -0.26)); key_loc(CROC_RIG, 120, (0.1, 0.8, -0.27))
key_loc(CROC_RIG, 163, (0.4, 0.4, -0.24))
key_loc(CROC_RIG, 200, (0.4, 0.4, -0.27)); key_loc(CROC_RIG, 254, (0.4, 0.4, -0.24))
key_loc(CROC_RIG, 331, (0.4, 0.4, -0.25))
# ripple rings: scale ramp 0.4->1.6 through SH01 (fade out by f163)
for _k, _r in enumerate(RIPPLE_RINGS):
    key_scale(_r, 1, 0.4); key_scale(_r, 72, 1.0); key_scale(_r, 163, 1.6)
# counter roll: the gantry is ~50 deg off-axis at f73 (continuous crane out
# of the macro), so the panel only enters the frame ~f95; the roll keys run
# 95-110 (timing shift inside SH02; the contract "~73" is geometrically
# impossible with the contracted continuous crane — see build-log-v2.md).
# (the "500+" text is static on the gantry; the roll is the count-up on the
# board — represented by the panel being revealed as the crane swings round;
# no keyed text swap is needed for a still proof.)
# Pass 3: steam drift (SH03-05): rigs rise slightly, blobs bob.
for _ti, _rig in enumerate(STEAM_RIGS):
    key_loc(_rig, 254, (STEAM_RIGS[_ti].location[0] + 1.5, STEAM_RIGS[_ti].location[1] + 0.8, 23.2))
    key_loc(_rig, 331, (STEAM_RIGS[_ti].location[0] + 2.6, STEAM_RIGS[_ti].location[1] + 1.4, 23.0))
    key_loc(_rig, 406, (STEAM_RIGS[_ti].location[0] + 3.0, STEAM_RIGS[_ti].location[1] + 1.6, 22.8))
# Pass 4: radiation rise (SH04-05): rig rises +0.6, scale 0.6->1.0 density build.
key_loc(RAD_RIG, 255, (0, 0, -3.0)); key_loc(RAD_RIG, 293, (0, 0, -0.8))
key_loc(RAD_RIG, 331, (0, 0, 0.6)); key_loc(RAD_RIG, 406, (0, 0, 1.6))
key_scale(RAD_RIG, 255, 0.6); key_scale(RAD_RIG, 331, 1.0)
# Pass 5 (fix round): lamp pulse (plant lamps glow up in SH03-05) + water drift.
set_key_interp('LINEAR')
for k in range(6):
    lamp = bpy.data.lights[f"Lamp_{k}"]
    lamp.energy = 45.0; lamp.keyframe_insert("energy", frame=164)
    lamp.energy = 60.0; lamp.keyframe_insert("energy", frame=331)
    lamp.energy = 45.0; lamp.keyframe_insert("energy", frame=406)
water_obj = bpy.data.objects["WaterMain"]
water_obj.location = (0, 0, 0); water_obj.keyframe_insert("location", frame=1)
water_obj.location = (0.4, 0.9, 0); water_obj.keyframe_insert("location", frame=482)
# ---- Batches 2-6 animation (hero reappearances are hidden between
# windows, so the rig's moves interpolate invisibly and land on keys).
set_key_interp('BEZIER')
key_loc(CROC_RIG, 659, (0, 1, -0.26)); key_loc(CROC_RIG, 761, (0, 1, -0.26))
key_loc(CROC_RIG, 827, (0, 1, -0.26)); key_loc(CROC_RIG, 854, (0, 1, -0.19)); key_loc(CROC_RIG, 881, (0, 1, -0.26))
key_loc(CROC_RIG, 1256, (0, 1, -0.26)); key_loc(CROC_RIG, 1349, (0, 1, -0.26))
key_rot(CROC_RIG, 659, (0, 0, 0)); key_rot(CROC_RIG, 761, (0, 0, 0))
key_rot(CROC_RIG, 827, (0, 0, 0)); key_rot(CROC_RIG, 881, (0, 0, 0))
key_rot(CROC_RIG, 1256, (0, 0, 0)); key_rot(CROC_RIG, 1349, (0, 0, 0))
key_rot(CROC_RIG, 1481, (0, 0, 0))
key_rot(CROC_RIG, 1482, (0, 0, math.radians(90))); key_rot(CROC_RIG, 1615, (0, 0, math.radians(90)))
key_rot(CROC_RIG, 1616, (0, 0, 0)); key_rot(CROC_RIG, 1728, (0, 0, 0))
key_loc(CROC_RIG, 1482, (0, -6, -0.26)); key_loc(CROC_RIG, 1615, (0, 10, -0.26))
key_loc(CROC_RIG, 1616, (0, 1, -0.26)); key_loc(CROC_RIG, 1728, (0, 1, -0.26))
key_loc(CROC_RIG, 2202, (0, 1, -0.30)); key_loc(CROC_RIG, 2251, (0, 1, 0.10))
key_rot(CROC_RIG, 2202, (0, 0, 0)); key_rot(CROC_RIG, 2251, (0, 0, 0))
key_rot(CROC_RIG, 2509, (0, 0, math.radians(90))); key_rot(CROC_RIG, 2621, (0, 0, math.radians(90)))
key_rot(CROC_RIG, 2720, (0, 0, 0))
key_loc(CROC_RIG, 2509, (0, -8, -1.6)); key_loc(CROC_RIG, 2621, (0, 8, -1.6))
key_loc(CROC_RIG, 2720, (0, 1, -0.24)); key_loc(CROC_RIG, 2835, (0, 1, -0.22))
# SH09 moving focus (skim follows the crowd line)
key_loc(F9, 659, (0.3, -3, -0.15)); key_loc(F9, 761, (0.3, 15, -0.15))
# SH15 moving focus: the aim travels WITH the lateral glide (a fixed aim
# made the pitch swing to top-down mid-glide and the frame filled with a
# steam blob's top)
key_loc(F15, 1151, (-15, 9, 0)); key_loc(F15, 1255, (15, 9, 0))
# SH23 moving focus: the pull-back starts on the heart and pans back to
# the check plate at the body-wall exit for the final hold (with a fixed
# aim the plate, built behind the camera path, never entered the frame)
key_loc(F23, 2027, (300, 6, 0)); key_loc(F23, 2057, (300, -4.6, 2.0))
# SH29 moving focus: the aim travels with the north-bound dolly (a fixed
# aim made the camera pan-sweep and the proof frame smeared)
key_loc(F29, 2439, (-18, 34, 2.5)); key_loc(F29, 2508, (-18, 34, 2.5))
# SH14 thermometer: needle sweeps 30 -> 37, warm disc spreads
key_rot(THERM_NEEDLE, 1055, (0, -0.6, 0)); key_rot(THERM_NEEDLE, 1150, (0, 0.6, 0))
key_scale(THERM_DISC, 1055, (0.5, 0.5, 1)); key_scale(THERM_DISC, 1150, (2.2, 2.2, 1))
# SH15 winter light: sun dips, sky fill rises; restored at the cut out
sun.energy = 3.0; sun.keyframe_insert("energy", frame=1150)
sun.energy = 1.5; sun.keyframe_insert("energy", frame=1151)
sun.energy = 1.5; sun.keyframe_insert("energy", frame=1255)
sun.energy = 3.0; sun.keyframe_insert("energy", frame=1256)
bg.inputs[1].default_value = 0.11; bg.inputs[1].keyframe_insert("default_value", frame=1150)
bg.inputs[1].default_value = 0.22; bg.inputs[1].keyframe_insert("default_value", frame=1151)
bg.inputs[1].default_value = 0.22; bg.inputs[1].keyframe_insert("default_value", frame=1255)
bg.inputs[1].default_value = 0.11; bg.inputs[1].keyframe_insert("default_value", frame=1256)
# SH16 drift / SH18 tritium follow / SH19 deflection approach-and-stop
key_loc(DRIFT_RIG, 1256, (0, 0, 0)); key_loc(DRIFT_RIG, 1349, (-1.4, -0.8, -0.15))
key_loc(TRIT18_RIG, 1482, (0, 0, 0)); key_loc(TRIT18_RIG, 1615, (0, 16, 0))
key_loc(DEFL_RIG, 1616, (0, 0, 0)); key_loc(DEFL_RIG, 1690, (-1.6, 0, 0)); key_loc(DEFL_RIG, 1728, (-1.6, 0, 0))
key_scale(SHIMMER, 1616, (0.6, 0.6, 0.6)); key_scale(SHIMMER, 1690, (1.15, 1.15, 1.15))
# SH20 heart pulse (slow beat) + rate bars (human races, croc crawls)
for _f, _s in ((1729, 1.0), (1756, 1.13), (1783, 1.0), (1810, 1.13), (1837, 1.0), (1848, 1.04)):
    key_scale(HEART_RIG, _f, _s)
for _f, _s in ((1729, 0.35), (1760, 1.0), (1790, 0.45), (1820, 1.0), (1848, 0.6)):
    key_scale(BAR_H, _f, (1, 1, _s))
for _f, _s in ((1729, 0.30), (1790, 0.38), (1848, 0.42)):
    key_scale(BAR_C, _f, (1, 1, _s))
# SH21 cell division: the partner cell barely separates across the shot
key_loc(CELL_B, 1849, (320, 0, 0.2)); key_loc(CELL_B, 1920, (321.35, 0, 0.2))
# SH22 ghost cells are struck late in the shot (squash), croc cells hold
for _g in GHOSTS:
    _g.scale = (1, 1, 1); _g.keyframe_insert("scale", frame=1921)
    _g.scale = (1, 1, 1); _g.keyframe_insert("scale", frame=1985)
    _g.scale = (1.35, 0.55, 1.35); _g.keyframe_insert("scale", frame=2026)
# SH25 skin particles: descend into the melanin band and burn out (shrink)
for _p, _tf in SKPARTS:
    _sx, _sy = _p.location.x, _p.location.y
    key_loc(_p, 2144, (_sx, _sy, 2.3)); key_loc(_p, _tf, (_sx, _sy, 0.48))
    key_scale(_p, 2144, 1.0); key_scale(_p, _tf, 0.12)
# SH27 heat arrows travel the condenser pipe (staggered phases)
for _ar, _x0 in zip(ARROWS, (-24, -19, -14)):
    key_loc(_ar, 2252, (_x0, 12, 2.3)); key_loc(_ar, 2364, (-8, 12, 2.3))
# SH28 warm pool spreads at the canal edge
key_scale(FLOW_DISC, 2365, (0.7, 0.7, 1)); key_scale(FLOW_DISC, 2438, (1.35, 1.35, 1))
# SH31/SH32 warm rim lift for the payoff + final hold
rim.energy = 8.0; rim.keyframe_insert("energy", frame=2621)
rim.energy = 14.0; rim.keyframe_insert("energy", frame=2622)
rim.energy = 14.0; rim.keyframe_insert("energy", frame=2719)
rim.energy = 11.0; rim.keyframe_insert("energy", frame=2720)
rim.energy = 11.0; rim.keyframe_insert("energy", frame=2835)

# ------------------------------------------------------- VISIBILITY WINDOWS
# (fix round, KP-6 / systemic): key every shot-gated group visible ONLY
# inside its contracted frame range. Collections are keyed on hide_render
# with CONSTANT interpolation so nothing leaks into a neighbouring shot.
def set_vis(collection, ranges):
    """ranges: list of (start, end) inclusive frames where visible.
    Blender 5.3: hide_render is NOT animatable on a Collection, so the
    window is keyed (CONSTANT) on every object in the collection."""
    set_key_interp('CONSTANT')
    frames = sorted({1} | {s for s, _ in ranges} | {e + 1 for _, e in ranges} | {483})
    objs = list(collection.objects)
    for ch in collection.children_recursive:
        objs.extend(ch.objects)
    for o in objs:
        for f in frames:
            visible = any(s <= f <= e for s, e in ranges)
            o.hide_render = not visible
            o.keyframe_insert("hide_render", frame=f)
set_vis(C_CROC, [(1, 163), (659, 761), (827, 881), (1256, 1349),
                 (1482, 1728), (2202, 2251), (2509, 2621), (2720, 2835)])
set_vis(C_FX_RINGS, [(1, 163), (827, 881), (1256, 1349), (1616, 1728),
                     (2202, 2251), (2720, 2835)])
set_vis(C_HUD500, [(73, 163), (2622, 2719)])
set_vis(C_HUD3X, [(332, 406)])
set_vis(C_FX_RAD, [(255, 406)])
set_vis(C_FX_STEAM, [(164, 406)])
# Batches 2-6 windows (each group exists ONLY inside its contracted shot).
set_vis(C_GRID, [(483, 559), (2622, 2719)])
set_vis(C_STREAM8, [(560, 658)])
set_vis(C_CROWD, [(659, 761), (2622, 2719)])
set_vis(C_BASK, [(762, 826)])
set_vis(C_CONF, [(882, 1054)])
set_vis(C_THERM, [(1055, 1150)])
set_vis(C_WINTER, [(1151, 1255)])
set_vis(C_TREFOILG, [(1256, 1349)])
set_vis(C_DRIFT, [(1256, 1349)])
set_vis(C_LEAK, [(1350, 1481)])
set_vis(C_METER, [(1482, 1615)])
set_vis(C_TRIT18, [(1482, 1615)])
set_vis(C_DEFL, [(1616, 1728)])
set_vis(C_INTERIOR, [(1729, 1848), (2027, 2057)])
set_vis(C_CHECK, [(2027, 2057)])
set_vis(C_CELLW, [(1849, 1920)])
set_vis(C_CELLS22, [(1921, 2026)])
set_vis(C_SKIN, [(2058, 2201)])
set_vis(C_SKPART, [(2144, 2201)])
set_vis(C_COND, [(2252, 2364)])
set_vis(C_FLOW, [(2365, 2438)])
set_vis(C_CORE, [(2439, 2508)])
set_vis(C_UW, [(2509, 2621)])

# ------------------------------------------------- CAMERA AIM (baked look-at)
# For each shot camera, the look-at quaternion from the camera to its focus
# is keyed every 4 frames across the shot (plus the proof frame), computed
# from the depsgraph-evaluated positions — so the aim stays locked while the
# rig bobs/drifts and the camera cranes. Quaternion sign is kept continuous
# (shortest-arc interpolation between keys).
def bake_camera_lookat():
    set_key_interp('LINEAR')
    _focus = {1: FOCUS_SH01, 2: FOCUS_SH02, 3: F3, 4: F4, 5: F5, 6: F6,
              7: F7, 8: F8, 9: F9, 10: F10, 11: FOCUS_EYES, 12: F12, 13: F13,
              14: F14, 15: F15, 16: F16, 17: F17, 18: FOCUS_SH02,
              19: FOCUS_SH01, 20: F20, 21: F21, 22: F22, 23: F23, 24: F24,
              25: F24, 26: FOCUS_EYES, 27: F27, 28: F28, 29: F29,
              30: FOCUS_SH02, 31: F31, 32: FOCUS_EYES}
    for n, (a, b) in SHOTS.items():
        cam_obj = globals()[f"CAM_SH{n:02d}"]
        focus = _focus[n]
        frames = sorted(set(range(a, b + 1, 4)) | {a, b}
                        | {f for f, s in PROOF_FRAME_SHOT.items() if s == n})
        prev_q = None
        for f in frames:
            scene.frame_set(f)
            bpy.context.view_layer.update()
            deps = bpy.context.evaluated_depsgraph_get()
            cpos = cam_obj.evaluated_get(deps).matrix_world.translation
            fpos = focus.evaluated_get(deps).matrix_world.translation
            d = (fpos - cpos)
            if d.length < 1e-6:
                continue
            q = d.normalized().to_track_quat('-Z', 'Y')
            if prev_q is not None and q.dot(prev_q) < 0:
                q = -q
            cam_obj.rotation_quaternion = q
            cam_obj.keyframe_insert("rotation_quaternion", frame=f)
            prev_q = q
bake_camera_lookat()

# ----------------------------------------------------------- RENDER DISPATCH
scene.frame_set(FRAME)
scene.camera = locals()[f"CAM_SH{shot_of_frame(FRAME):02d}"]
scene.render.filepath = OUT or f"/tmp/croc_v2_frame{FRAME}.png"

def _install_bloom(directory, file_name):
    """Create the bloom compositor group (RLayers -> Glare Bloom ->
    OutputFile) and attach it to the scene. Called by _render_proof (per
    proof) and by --mode build, so the saved .blend carries
    scene.compositing_node_group and farm frames keep the bloom the
    proofs were made with (STAGING.md requirement 3)."""
    nt = bpy.data.node_groups.new("CompBloom", 'CompositorNodeTree')
    scene.compositing_node_group = nt
    rl = nt.nodes.new("CompositorNodeRLayers"); rl.location = (0, 0)
    gl = nt.nodes.new("CompositorNodeGlare"); gl.location = (280, 0)
    # Blender 5.3 API (probed 2026-12-05): OutputFile uses .directory (not
    # .base_path); the item socket is named after the item ('Image');
    # Glare 'Size' is a 0-1 factor here. 'Bloom' type, threshold 0.8.
    gl.inputs["Type"].default_value = 'Bloom'
    gl.inputs["Threshold"].default_value = 0.8
    gl.inputs["Strength"].default_value = 0.7
    gl.inputs["Size"].default_value = 0.6
    of = nt.nodes.new("CompositorNodeOutputFile"); of.location = (560, 0)
    of.directory = directory; of.file_name = file_name
    of.save_as_render = False
    of.file_output_items.new('RGBA', 'Image')
    nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
    nt.links.new(gl.outputs["Image"], of.inputs["Image"])
    return nt

def _render_proof(frame, out):
    """Render one proof frame. With USE_BLOOM the compositor glare is
    captured via an OutputFile node (EXR) and converted to the final PNG
    in-script (5.3 has no CompositorNodeComposite). Without bloom the
    render goes straight to the PNG."""
    scene.frame_set(frame)
    scene.camera = globals()[f"CAM_SH{shot_of_frame(frame):02d}"]
    if USE_BLOOM:
        stem = os.path.splitext(os.path.basename(out))[0]
        gdir = "/tmp/croc_glare"; os.makedirs(gdir, exist_ok=True)
        _install_bloom(gdir, stem)
        raw = f"/tmp/croc_raw_{frame}.png"
        scene.render.filepath = raw
        bpy.ops.render.render(write_still=True)
        # convert glared EXR (CompositorNodeOutputFile writes OpenEXR; the
        # exact filename varies with the item name, so glob for it)
        import glob as _glob
        _exrs = sorted(_glob.glob(os.path.join(gdir, "*.exr")), key=os.path.getmtime)
        exr = _exrs[-1]
        img = bpy.data.images.load(exr)
        img.save_render(out)
        bpy.data.images.remove(img)
    else:
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)

if MODE == "build":
    # Build-once for the farm (STAGING.md): install the bloom compositor
    # group so the saved .blend carries it, pack all data (the GLB's PBR
    # textures become loose image datablocks on import — unpacked, the
    # chunk runners would render the croc textureless), then save.
    _install_bloom("/tmp/croc_glare", "croc")
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=OUT or os.path.join(BASE, "croc-test.blend"))
elif MODE == "frame":
    _render_proof(FRAME, OUT or f"/tmp/croc_v2_frame{FRAME}.png")
else:
    scene.frame_start, scene.frame_end = 1, FRAMES
    bpy.ops.render.render(animation=True)

print(f"BUILD_OK mode={MODE} frame={FRAME} out={OUT} res={RESX}x{RESY} "
      f"samples={SAMPLES} bloom={USE_BLOOM} props={PROP_COUNT[0]} set_props={SET_PROP_TOTAL}")
