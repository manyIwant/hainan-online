"""
HAINAN ONLINE Art Direction Lab — Round 1 Experiment D (Phoenix Island Landmark & Urban Skyline)
Blender 5.2.3 LTS Asset Builder, Meshopt GLB Exporter, D2 Impostor Atlas Baker, and Cycles Metal GPU Renderer.

Usage:
  1) Export shared meshopt GLBs + D2 impostor atlas:
     blender -b -P art-lab/blender/exp_D.py -- --export-assets
  2) Render Cycles Metal GPU plates (run via art-lab/tools/lock.sh):
     blender -b -P art-lab/blender/exp_D.py -- --variant D1 --cam all --light noon --samples 64
     blender -b -P art-lab/blender/exp_D.py -- --variant D2 --cam all --light noon --samples 64
     blender -b -P art-lab/blender/exp_D.py -- --variant D3 --cam all --light noon --samples 64
     blender -b -P art-lab/blender/exp_D.py -- --variant D3 --cam drive --light dusk --samples 64 --out-file art-lab/out/round1/D/D3/blender_dusk.png
     blender -b -P art-lab/blender/exp_D.py -- --variant D3 --cam drive --light night --samples 64 --out-file art-lab/out/round1/D/D3/blender_night.png
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import common  # noqa: E402

EXP_D_DIR = common.ART_LAB_ROOT / "experiments" / "D"
SCENE_DATA_PATH = EXP_D_DIR / "scene_data.json"
ASSETS_DIR = EXP_D_DIR / "assets"
D2_DIR = EXP_D_DIR / "D2"
TEX_DIR = common.REPO_ROOT / "assets" / "textures"


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1 :] if "--" in argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--export-assets", action="store_true")
    p.add_argument("--variant", default="D1", choices=["D1", "D2", "D3"])
    p.add_argument("--cam", default="all")
    p.add_argument("--light", default="noon")
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--out-dir", default="")
    p.add_argument("--out-file", default="")
    return p.parse_args(argv)


# ---------------------------------------------------------------------------
# Coordinate helpers: glTF (X=East, Y=Up, Z=South) -> Blender (X=East, Y=North, Z=Up)
# ---------------------------------------------------------------------------
def g2b(x, y, z):
    return Vector((float(x), float(-z), float(y)))


def g2b_xy(x, z):
    return (float(x), float(-z))


# ---------------------------------------------------------------------------
# Phoenix Island Hero Tower Profile (Calibrated to phoenix_island_01.jpg & 02.jpg)
# ---------------------------------------------------------------------------
def phoenix_profile_scale(t: float) -> float:
    """True blunt ovoid / bullet silhouette measured at 1px precision from phoenix_island_01.jpg.
    Stays broad (0.92..1.00) up to t=0.70, then curves via superellipse into a rounded dome (NO sharp cone!).
    """
    t = max(0.0, min(1.0, t))
    if t <= 0.44:
        return 0.87 + 0.13 * math.sin((t / 0.44) * (math.pi * 0.5))
    u = (t - 0.44) / 0.56
    val = max(0.0, 1.0 - (u ** 2.35))
    return max(0.08, val ** 0.47)


# ---------------------------------------------------------------------------
# Materials (Shared PBR + D2 Impostor + D3 LED Media Facade)
# ---------------------------------------------------------------------------
def _make_mat(name, rgb, rough=0.5, metal=0.0, spec=0.5, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if emission is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def _make_led_media_material(name: str, light_mode: str):
    """D3 UV-driven LED Media Facade material:
    - noon: crisp architectural pearl-white composite (fair daylight parity with D1/D2!)
    - dusk / night: vibrant flowing tropical turquoise, coral-gold, and magenta-violet LED wave ribbons!
    """
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = (0.86, 0.88, 0.90, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Metallic"].default_value = 0.08

    if light_mode == "noon":
        return mat

    # Procedural UV-driven wave color ramp for dusk/night
    uv = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])

    # Compute wave phase: sin(u * 2pi * 2.0 + v * 7.0) * 0.35 + v
    mul_u = nt.nodes.new("ShaderNodeMath")
    mul_u.operation = "MULTIPLY"
    mul_u.inputs[1].default_value = 12.566
    nt.links.new(sep.outputs["X"], mul_u.inputs[0])

    mul_v = nt.nodes.new("ShaderNodeMath")
    mul_v.operation = "MULTIPLY"
    mul_v.inputs[1].default_value = 6.5
    nt.links.new(sep.outputs["Y"], mul_v.inputs[0])

    add_ph = nt.nodes.new("ShaderNodeMath")
    add_ph.operation = "ADD"
    nt.links.new(mul_u.outputs["Value"], add_ph.inputs[0])
    nt.links.new(mul_v.outputs["Value"], add_ph.inputs[1])

    sin_n = nt.nodes.new("ShaderNodeMath")
    sin_n.operation = "SINE"
    nt.links.new(add_ph.outputs["Value"], sin_n.inputs[0])

    mul_amp = nt.nodes.new("ShaderNodeMath")
    mul_amp.operation = "MULTIPLY"
    mul_amp.inputs[1].default_value = 0.28
    nt.links.new(sin_n.outputs["Value"], mul_amp.inputs[0])

    add_ramp = nt.nodes.new("ShaderNodeMath")
    add_ramp.operation = "ADD"
    nt.links.new(sep.outputs["Y"], add_ramp.inputs[0])
    nt.links.new(mul_amp.outputs["Value"], add_ramp.inputs[1])

    wrap_n = nt.nodes.new("ShaderNodeMath")
    wrap_n.operation = "FRACT"
    nt.links.new(add_ramp.outputs["Value"], wrap_n.inputs[0])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.04, 0.72, 1.0, 1.0)    # Tropical cyan
    cr.elements[1].position = 0.35
    cr.elements[1].color = (1.0, 0.56, 0.14, 1.0)    # Sunset gold
    e2 = cr.elements.new(0.68)
    e2.color = (0.92, 0.18, 0.52, 1.0)               # Coral magenta
    e3 = cr.elements.new(0.92)
    e3.color = (0.12, 0.92, 0.82, 1.0)               # Seafoam turquoise
    nt.links.new(wrap_n.outputs["Value"], ramp.inputs["Fac"])

    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 6.5 if light_mode == "night" else 3.2
    bsdf.inputs["Base Color"].default_value = (0.72, 0.76, 0.80, 1.0)
    return mat


def _make_water_material(light_mode: str):
    """Physical tropical Sanya Bay sea water with multi-scale wave bump & turquoise depth tint."""
    mat = bpy.data.materials.new(name="Mat_SanyaWater")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if light_mode == "night":
        base_col = (0.008, 0.024, 0.048)
        rough = 0.12
    elif light_mode == "dusk":
        base_col = (0.015, 0.055, 0.085)
        rough = 0.10
    else:
        base_col = (0.014, 0.125, 0.155)  # Sanya Bay deep teal-turquoise
        rough = 0.13

    bsdf.inputs["Base Color"].default_value = (*base_col, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = 0.0
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.333
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.28
        bsdf.inputs["Coat Roughness"].default_value = 0.08

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise1 = nt.nodes.new("ShaderNodeTexNoise")
    noise1.inputs["Scale"].default_value = 0.032
    noise1.inputs["Detail"].default_value = 7.0
    noise1.inputs["Roughness"].default_value = 0.62
    nt.links.new(tex_coord.outputs["Object"], noise1.inputs["Vector"])

    noise2 = nt.nodes.new("ShaderNodeTexNoise")
    noise2.inputs["Scale"].default_value = 0.18
    noise2.inputs["Detail"].default_value = 5.0
    nt.links.new(tex_coord.outputs["Object"], noise2.inputs["Vector"])

    mix_n = nt.nodes.new("ShaderNodeMath")
    mix_n.operation = "ADD"
    nt.links.new(noise1.outputs["Fac"], mix_n.inputs[0])
    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    mul2.inputs[1].default_value = 0.42
    nt.links.new(noise2.outputs["Fac"], mul2.inputs[0])
    nt.links.new(mul2.outputs["Value"], mix_n.inputs[1])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.40
    nt.links.new(mix_n.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_skyline_facade_material(name: str, layer_id: int, light_mode: str, is_d3: bool):
    """Modular coastal Sanya apartment/hotel facade with explicit depth-layer aerial tint & D3 night windows."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Depth-stratified atmospheric tint (ensuring >=3 clear depth color steps!)
    # Layer 1 Near: warm sunlit tropical ivory/sand plaster
    # Layer 2 Mid:  cooler pale coastal blue-ivory with ~28% atmospheric scatter
    # Layer 3 Far:  soft misty azure-grey silhouette with ~55% atmospheric scatter
    if light_mode == "night":
        layer_wall = {1: (0.14, 0.15, 0.18), 2: (0.10, 0.12, 0.16), 3: (0.07, 0.09, 0.14)}[layer_id]
        layer_win = (0.03, 0.05, 0.08)
    elif light_mode == "dusk":
        layer_wall = {1: (0.58, 0.45, 0.36), 2: (0.44, 0.38, 0.40), 3: (0.32, 0.30, 0.38)}[layer_id]
        layer_win = (0.08, 0.12, 0.18)
    else:
        layer_wall = {1: (0.74, 0.64, 0.52), 2: (0.42, 0.56, 0.68), 3: (0.28, 0.45, 0.63)}[layer_id]
        layer_win = {1: (0.06, 0.12, 0.18), 2: (0.14, 0.27, 0.38), 3: (0.21, 0.37, 0.52)}[layer_id]

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    # Brick texture creates clean floor-band + window-bay grid!
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = 0.18
    brick.inputs["Row Height"].default_value = 0.065
    brick.inputs["Mortar Size"].default_value = 0.022
    brick.inputs["Mortar Smooth"].default_value = 0.02
    brick.inputs["Color1"].default_value = (*layer_win, 1.0)
    brick.inputs["Color2"].default_value = (layer_win[0] * 1.15, layer_win[1] * 1.15, layer_win[2] * 1.15, 1.0)
    brick.inputs["Mortar"].default_value = (*layer_wall, 1.0)
    nt.links.new(tc.outputs["UV"], brick.inputs["Vector"])

    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.55 if layer_id == 1 else (0.72 if layer_id == 2 else 0.86)

    # D3 dusk/night randomized emissive windows!
    if is_d3 and light_mode in ("dusk", "night"):
        # Per-window hash via Voronoi/WhiteNoise on quantized UV cell
        mul_cell = nt.nodes.new("ShaderNodeVectorMath")
        mul_cell.operation = "MULTIPLY"
        mul_cell.inputs[1].default_value = (5.55, 15.38, 1.0)
        nt.links.new(tc.outputs["UV"], mul_cell.inputs[0])

        flr = nt.nodes.new("ShaderNodeVectorMath")
        flr.operation = "FLOOR"
        nt.links.new(mul_cell.outputs["Vector"], flr.inputs[0])

        wn = nt.nodes.new("ShaderNodeTexWhiteNoise")
        nt.links.new(flr.outputs["Vector"], wn.inputs["Vector"])

        # Mask out mortar (wall) using brick Fac (brick Fac=1 on mortar, 0 on window!)
        inv_mortar = nt.nodes.new("ShaderNodeMath")
        inv_mortar.operation = "SUBTRACT"
        inv_mortar.inputs[0].default_value = 1.0
        nt.links.new(brick.outputs["Fac"], inv_mortar.inputs[1])

        thresh = nt.nodes.new("ShaderNodeMath")
        thresh.operation = "GREATER_THAN"
        thresh.inputs[1].default_value = 0.54 if light_mode == "night" else 0.64
        nt.links.new(wn.outputs["Value"], thresh.inputs[0])

        lit_mask = nt.nodes.new("ShaderNodeMath")
        lit_mask.operation = "MULTIPLY"
        nt.links.new(inv_mortar.outputs["Value"], lit_mask.inputs[0])
        nt.links.new(thresh.outputs["Value"], lit_mask.inputs[1])

        em_ramp = nt.nodes.new("ShaderNodeValToRGB")
        em_ramp.color_ramp.elements[0].position = 0.0
        em_ramp.color_ramp.elements[0].color = (1.0, 0.68, 0.30, 1.0)  # 2700K warm amber
        em_ramp.color_ramp.elements[1].position = 0.72
        em_ramp.color_ramp.elements[1].color = (1.0, 0.92, 0.76, 1.0)  # 4000K warm white
        e_cool = em_ramp.color_ramp.elements.new(0.95)
        e_cool.color = (0.76, 0.88, 1.0, 1.0)                          # 5500K cool office
        nt.links.new(wn.outputs["Color"], em_ramp.inputs["Fac"])

        nt.links.new(em_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        em_str = nt.nodes.new("ShaderNodeMath")
        em_str.operation = "MULTIPLY"
        em_str.inputs[1].default_value = 4.2 if light_mode == "night" else 2.2
        nt.links.new(lit_mask.outputs["Value"], em_str.inputs[0])
        nt.links.new(em_str.outputs["Value"], bsdf.inputs["Emission Strength"])

    return mat


def _make_impostor_material(name: str, atlas_path: Path, layer_id: int, light_mode: str):
    """D2 Baked Impostor Card material with alpha cutout + explicit 3-depth-layer aerial perspective tint."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(atlas_path), check_existing=True)
    tex.image = img

    # Explicit 3-tier aerial perspective haze blend!
    haze_color = (0.56, 0.72, 0.85, 1.0) if light_mode == "noon" else (0.72, 0.48, 0.36, 1.0)
    haze_fac = {1: 0.04, 2: 0.32, 3: 0.58}[layer_id]

    mix_haze = nt.nodes.new("ShaderNodeMix")
    mix_haze.data_type = "RGBA"
    mix_haze.inputs[0].default_value = haze_fac
    nt.links.new(tex.outputs["Color"], mix_haze.inputs[6])
    mix_haze.inputs[7].default_value = haze_color

    nt.links.new(mix_haze.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.75 + 0.07 * layer_id
    return mat


def create_material_library(variant: str, light_mode: str) -> dict:
    is_d3 = variant == "D3"
    is_night = light_mode == "night"
    is_dusk = light_mode == "dusk"

    mats = {
        "phoenix_white": _make_mat("Mat_PhoenixWhite", (0.86, 0.87, 0.89), rough=0.30, metal=0.04),
        "phoenix_soffit": _make_mat("Mat_PhoenixSoffit", (0.52, 0.54, 0.58), rough=0.55, metal=0.0),
        "phoenix_glass": _make_mat(
            "Mat_PhoenixGlass",
            (0.035, 0.095, 0.145) if not is_night else (0.02, 0.05, 0.09),
            rough=0.06,
            metal=0.22,
            spec=0.92,
        ),
        "phoenix_podium": _make_mat("Mat_PhoenixPodium", (0.68, 0.62, 0.52), rough=0.62, metal=0.0),
        "phoenix_led": _make_led_media_material("Mat_PhoenixLED", light_mode if is_d3 else "noon"),
        "seawall_concrete": _make_mat("Mat_SeawallConcrete", (0.46, 0.45, 0.43), rough=0.82),
        "coastal_rock": _make_mat("Mat_CoastalRock", (0.28, 0.27, 0.25), rough=0.90),
        "plaza_travertine": _make_mat("Mat_PlazaTravertine", (0.66, 0.62, 0.54), rough=0.70),
        "concrete_apron": _make_mat("Mat_ConcreteApron", (0.52, 0.53, 0.52), rough=0.78),
        "asphalt": _make_mat("Mat_Asphalt", (0.14, 0.145, 0.155), rough=0.84),
        "road_marking": _make_mat("Mat_RoadMarking", (0.85, 0.82, 0.72), rough=0.65),
        "lawn_grass": _make_mat("Mat_TropicalGrass", (0.15, 0.30, 0.11), rough=0.88),
        "pool_water": _make_mat("Mat_PoolWater", (0.04, 0.46, 0.58), rough=0.08, spec=0.85),
        "wood_pier": _make_mat("Mat_WoodPier", (0.34, 0.24, 0.16), rough=0.76),
        "yacht_hull": _make_mat("Mat_YachtHull", (0.88, 0.89, 0.91), rough=0.18, spec=0.8),
        "lowrise_plaster": _make_mat("Mat_LowrisePlaster", (0.76, 0.71, 0.62), rough=0.72),
        "lowrise_roof": _make_mat("Mat_LowriseRoof", (0.42, 0.26, 0.19), rough=0.76),
        "lowrise_glass": _make_mat(
            "Mat_LowriseGlass",
            (0.06, 0.12, 0.16),
            rough=0.12,
            metal=0.1,
            emission=(1.0, 0.75, 0.42) if (is_d3 and (is_dusk or is_night)) else None,
            emission_strength=1.8 if (is_d3 and is_night) else (0.9 if (is_d3 and is_dusk) else 0.0),
        ),
        "palm_trunk": _make_mat("Mat_PalmTrunk", (0.28, 0.22, 0.17), rough=0.88),
        "palm_frond": _make_mat("Mat_PalmFrond", (0.11, 0.27, 0.08), rough=0.68),
        "bridge_white": _make_mat("Mat_BridgeWhite", (0.84, 0.85, 0.87), rough=0.36, metal=0.15),
        "bridge_led": _make_mat(
            "Mat_BridgeLED",
            (0.85, 0.88, 0.92),
            rough=0.25,
            emission=(0.12, 0.82, 1.0) if (is_d3 and (is_dusk or is_night)) else None,
            emission_strength=5.0 if (is_d3 and is_night) else (2.4 if (is_d3 and is_dusk) else 0.0),
        ),
        "coastal_sand": _make_mat("Mat_CoastalSand", (0.68, 0.61, 0.47), rough=0.88),
        "hills_foliage": _make_mat(
            "Mat_HillsFoliage",
            (0.11, 0.21, 0.12) if not is_night else (0.04, 0.06, 0.07),
            rough=0.92,
        ),
        "water": _make_water_material(light_mode),
    }

    for lid in (1, 2, 3):
        mats[f"skyline_L{lid}"] = _make_skyline_facade_material(f"Mat_Skyline_L{lid}", lid, light_mode, is_d3)
    return mats


# ---------------------------------------------------------------------------
# D2 Impostor Atlas Generator (1024x512 RGBA PNG — 8 Sanya Coastal Facade Archetypes)
# ---------------------------------------------------------------------------
def bake_d2_impostor_atlas() -> Path:
    """Bake a crisp 1024x512 RGBA impostor facade atlas with 8 Sanya Bay architectural archetypes
    (white/cream/sand coastal apartments, cantilevered balconies, dark recessed windows, roof silhouettes).
    """
    D2_DIR.mkdir(parents=True, exist_ok=True)
    out_path = D2_DIR / "skyline_impostor_atlas.png"

    W, H = 1024, 512
    # RGBA float32 [0..1], bottom-up for Blender Image.pixels
    arr = np.zeros((H, W, 4), dtype=np.float32)

    archetypes = [
        # (wall_rgb, accent_rgb, win_rgb, cols, floors, crown_kind)
        ((0.88, 0.85, 0.79), (0.94, 0.93, 0.90), (0.14, 0.24, 0.32), 6, 20, "stepped"),
        ((0.84, 0.79, 0.71), (0.91, 0.89, 0.85), (0.12, 0.21, 0.29), 5, 18, "parapet"),
        ((0.90, 0.88, 0.84), (0.75, 0.79, 0.82), (0.10, 0.20, 0.30), 7, 22, "crown_fin"),
        ((0.82, 0.76, 0.67), (0.89, 0.86, 0.80), (0.13, 0.20, 0.26), 6, 15, "flat"),
        ((0.86, 0.86, 0.88), (0.94, 0.95, 0.96), (0.11, 0.23, 0.34), 8, 24, "stepped"),
        ((0.85, 0.78, 0.68), (0.68, 0.56, 0.45), (0.14, 0.22, 0.28), 5, 16, "penthouse"),
        ((0.89, 0.87, 0.83), (0.80, 0.83, 0.85), (0.12, 0.24, 0.32), 6, 19, "crown_fin"),
        ((0.83, 0.81, 0.77), (0.92, 0.91, 0.88), (0.15, 0.23, 0.30), 7, 14, "parapet"),
    ]

    cell_w = W // 8
    for idx, (wall, acc, win, n_cols, n_fl, crown) in enumerate(archetypes):
        x0 = idx * cell_w + 6
        x1 = (idx + 1) * cell_w - 6
        bw = x1 - x0
        y0 = 4
        y1 = H - 36

        # Fill main facade body
        arr[y0:y1, x0:x1, :3] = wall
        arr[y0:y1, x0:x1, 3] = 1.0

        # Subtle vertical height shading (darker base grounding, brighter sunlit upper floors)
        ys = np.linspace(0.76, 1.03, y1 - y0, dtype=np.float32)[:, None, None]
        arr[y0:y1, x0:x1, :3] = np.clip(arr[y0:y1, x0:x1, :3] * ys, 0.0, 1.0)

        # Horizontal floor balcony bands + recessed windows
        fl_h = (y1 - y0 - 24) / n_fl
        col_w = bw / n_cols
        for f in range(n_fl):
            fy0 = int(y0 + 20 + f * fl_h)
            fy1 = int(y0 + 20 + (f + 1) * fl_h)
            # Crisp white balcony slab band at bottom of floor
            slab_h = max(3, int(fl_h * 0.28))
            arr[fy0 : fy0 + slab_h, x0:x1, :3] = acc
            # Recessed shadow line under balcony slab
            arr[max(y0, fy0 - 2) : fy0, x0:x1, :3] *= 0.62
            # Window openings
            wy0 = fy0 + slab_h + 1
            wy1 = max(wy0 + 2, fy1 - 2)
            for c in range(n_cols):
                wx0 = int(x0 + c * col_w + 3)
                wx1 = int(x0 + (c + 1) * col_w - 3)
                if wx1 > wx0 and wy1 > wy0:
                    # Slight sky reflection gradient inside each window
                    arr[wy0:wy1, wx0:wx1, :3] = win
                    if wy1 - wy0 >= 4:
                        arr[wy1 - 2 : wy1, wx0:wx1, :3] = np.array(win) * 1.45

        # Ground podium arcade
        arr[y0 : y0 + 20, x0:x1, :3] = np.array(wall) * 0.72
        for c in range(n_cols):
            ax0 = int(x0 + c * col_w + 4)
            ax1 = int(x0 + (c + 1) * col_w - 4)
            arr[y0 + 2 : y0 + 16, ax0:ax1, :3] = (0.09, 0.12, 0.15)

        # Crown silhouette (unique per archetype!)
        if crown == "stepped":
            arr[y1 : y1 + 20, x0 + 14 : x1 - 14, :3] = acc
            arr[y1 : y1 + 20, x0 + 14 : x1 - 14, 3] = 1.0
            arr[y1 + 20 : y1 + 30, x0 + 30 : x1 - 30, :3] = wall
            arr[y1 + 20 : y1 + 30, x0 + 30 : x1 - 30, 3] = 1.0
        elif crown == "crown_fin":
            arr[y1 : y1 + 24, x0 + 8 : x1 - 8, :3] = acc
            arr[y1 : y1 + 24, x0 + 8 : x1 - 8, 3] = 1.0
            arr[y1 + 6 : y1 + 18, x0 + 18 : x1 - 18, :3] = win
        elif crown == "penthouse":
            arr[y1 : y1 + 18, x0 + 20 : x1 - 20, :3] = acc
            arr[y1 : y1 + 18, x0 + 20 : x1 - 20, 3] = 1.0
        else:
            arr[y1 : y1 + 10, x0:x1, :3] = acc
            arr[y1 : y1 + 10, x0:x1, 3] = 1.0

    img = bpy.data.images.new("SkylineImpostorAtlas", width=W, height=H, alpha=True)
    img.pixels.foreach_set(arr.ravel())
    img.filepath_raw = str(out_path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    print(f"[exp_D.py] Baked D2 impostor atlas: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return out_path


# ---------------------------------------------------------------------------
# BMesh Helpers
# ---------------------------------------------------------------------------
def _bm_extrude_poly(bm, pts_2d, z0, z1, mat_side=0, mat_top=0, uv_scale=0.05):
    if len(pts_2d) < 3:
        return
    # Ensure CCW winding
    area = 0.0
    for i in range(len(pts_2d)):
        x1, y1 = pts_2d[i]
        x2, y2 = pts_2d[(i + 1) % len(pts_2d)]
        area += x1 * y2 - x2 * y1
    pts = list(pts_2d) if area >= 0 else list(reversed(pts_2d))

    uv_layer = bm.loops.layers.uv.verify()
    n = len(pts)
    bot = [bm.verts.new(Vector((x, y, z0))) for x, y in pts]
    top = [bm.verts.new(Vector((x, y, z1))) for x, y in pts]
    u_acc = 0.0
    for i in range(n):
        j = (i + 1) % n
        seg_l = math.hypot(pts[j][0] - pts[i][0], pts[j][1] - pts[i][1])
        try:
            f = bm.faces.new((bot[i], bot[j], top[j], top[i]))
            f.material_index = mat_side
            u0 = u_acc * uv_scale
            u1 = (u_acc + seg_l) * uv_scale
            v0 = 0.0
            v1 = (z1 - z0) * uv_scale
            for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                lp[uv_layer].uv = uv
        except ValueError:
            pass
        u_acc += seg_l
    try:
        ft = bm.faces.new(top)
        ft.material_index = mat_top
        for lp in ft.loops:
            lp[uv_layer].uv = (lp.vert.co.x * uv_scale, lp.vert.co.y * uv_scale)
    except ValueError:
        pass


def _bm_add_box(bm, cx, cy, cz, sx, sy, sz, rot_z=0.0, mat_idx=0, uv_scale=0.1):
    uv_layer = bm.loops.layers.uv.verify()
    c, s = math.cos(rot_z), math.sin(rot_z)
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    local = [
        (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
        (-hx, -hy, hz),  (hx, -hy, hz),  (hx, hy, hz),  (-hx, hy, hz),
    ]
    verts = []
    for lx, ly, lz in local:
        wx = cx + lx * c - ly * s
        wy = cy + lx * s + ly * c
        wz = cz + lz
        verts.append(bm.verts.new(Vector((wx, wy, wz))))
    faces_idx = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    for fi in faces_idx:
        try:
            f = bm.faces.new([verts[k] for k in fi])
            f.material_index = mat_idx
            for lp in f.loops:
                p = lp.vert.co
                lp[uv_layer].uv = (p.x * uv_scale, (p.y + p.z) * uv_scale)
        except ValueError:
            pass


# ---------------------------------------------------------------------------
# 1. Hero Phoenix Island 5 Towers (Exact OSM Positions + Blunt Ovoid Profile)
# ---------------------------------------------------------------------------
def build_phoenix_tower_obj(tower_spec: dict, mats: dict, with_led_strips: bool = False):
    """Build one architecturally faithful Phoenix Island tower:
    - Elliptical plan from exact OSM PCA axes (major ~54m, minor ~34m)
    - Blunt ovoid dome profile calibrated to phoenix_island_01.jpg & 02.jpg (NO sharp cone!)
    - 28 continuous crisp white cantilevered balcony ribbons + dark recessed ocean-blue glass core
    - Twin sweeping curved white vertical side-edge arch spines at +/- major tips
    - Open curved top crown lattice pergola (top 12% letting sky show through!)
    - Travertine 2-storey colonnade resort podium
    - Optional UV-mapped LED outer strips for D3
    """
    name = f"HeroTower_{tower_spec['name']}"
    h = float(tower_spec["height_m"])  # 99.8m (documented-secondary)
    floors = int(tower_spec["floors"])  # 28
    rx0 = float(tower_spec["rx_m"])     # ~27.1m
    ry0 = float(tower_spec["ry_m"])     # ~16.9m
    phase = float(tower_spec["phase_rad"])
    t_idx = int(tower_spec["index"])

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    segs = 32
    podium_h = 6.2
    crown_base_z = h * 0.875  # ~87.3m (top 12.5% = open curved crown pergola lattice!)
    floor_h = (crown_base_z - podium_h) / floors

    def ellipse_pts(rx, ry, wave_amp, fl_idx):
        pts = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            wave = 1.0 + wave_amp * math.sin(2.0 * ang + fl_idx * 0.28 + phase)
            pts.append((rx * math.cos(ang) * wave, ry * math.sin(ang) * wave))
        return pts

    def add_ring_wall(pts_bot, pts_top, z0, z1, mat_idx, smooth=True, u_offset=0.0):
        vb = [bm.verts.new(Vector((x, y, z0))) for x, y in pts_bot]
        vt = [bm.verts.new(Vector((x, y, z1))) for x, y in pts_top]
        v0 = z0 / h
        v1 = z1 / h
        for i in range(segs):
            j = (i + 1) % segs
            u0 = i / segs + u_offset
            u1 = (i + 1) / segs + u_offset
            try:
                f = bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
                f.material_index = mat_idx
                f.smooth = smooth
                for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass

    def add_balcony_ring(in_pts, out_pts, z0, z1, mat_outer, mat_top, mat_soffit, u_offset=0.0):
        ob = [bm.verts.new(Vector((x, y, z0))) for x, y in out_pts]
        ot = [bm.verts.new(Vector((x, y, z1))) for x, y in out_pts]
        ib = [bm.verts.new(Vector((x, y, z0))) for x, y in in_pts]
        it = [bm.verts.new(Vector((x, y, z1))) for x, y in in_pts]
        v0, v1 = z0 / h, z1 / h
        for i in range(segs):
            j = (i + 1) % segs
            u0 = i / segs + u_offset
            u1 = (i + 1) / segs + u_offset
            # Outer crisp fascia (or LED band in D3!)
            try:
                fo = bm.faces.new((ob[i], ob[j], ot[j], ot[i]))
                fo.material_index = mat_outer
                fo.smooth = True
                for lp, uv in zip(fo.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass
            # Balcony top deck
            try:
                ft = bm.faces.new((it[i], ot[i], ot[j], it[j]))
                ft.material_index = mat_top
                ft.smooth = False
            except ValueError:
                pass
            # Shaded underside soffit
            try:
                fb = bm.faces.new((ob[i], ib[i], ib[j], ob[j]))
                fb.material_index = mat_soffit
                fb.smooth = False
            except ValueError:
                pass

    # Material slot indices:
    # 0: phoenix_white, 1: phoenix_glass, 2: phoenix_soffit, 3: phoenix_podium, 4: phoenix_led (if D3)
    outer_balc_mat = 4 if with_led_strips else 0
    u_off = t_idx * 0.21

    # 1) Ground resort travertine podium + recessed lobby glazing + podium canopy
    s0 = phoenix_profile_scale(0.0)
    pod_glass = ellipse_pts(rx0 * s0 * 0.84, ry0 * s0 * 0.82, 0.01, 0)
    add_ring_wall(pod_glass, pod_glass, 0.0, podium_h, mat_idx=1, smooth=True)
    # Travertine colonnade columns around podium perimeter
    n_cols = 18
    for c in range(n_cols):
        ang = 2.0 * math.pi * c / n_cols
        px = rx0 * s0 * 0.96 * math.cos(ang)
        py = ry0 * s0 * 0.96 * math.sin(ang)
        _bm_add_box(bm, px, py, podium_h * 0.5, 1.35, 1.35, podium_h, rot_z=ang, mat_idx=3)
    pod_in = ellipse_pts(rx0 * s0 * 0.82, ry0 * s0 * 0.80, 0.01, 0)
    pod_out = ellipse_pts(rx0 * s0 * 1.03, ry0 * s0 * 1.04, 0.02, 0)
    add_balcony_ring(pod_in, pod_out, podium_h - 0.95, podium_h + 0.15, mat_outer=3, mat_top=0, mat_soffit=2)

    # 2) All 28 sculpted floors: deeply recessed reflective glass + crisp white cantilevered balcony bands
    spine_pos = []
    spine_neg = []
    for fl in range(floors):
        z0 = podium_h + fl * floor_h
        z1 = z0 + floor_h
        t0 = z0 / h
        t1 = z1 / h
        sc0 = phoenix_profile_scale(t0)
        sc1 = phoenix_profile_scale(t1)

        # Recessed dark ocean-blue glass curtain wall (sloped smoothly between floors)
        g_bot = ellipse_pts(rx0 * sc0 * 0.83, ry0 * sc0 * 0.81, 0.012, fl)
        g_top = ellipse_pts(rx0 * sc1 * 0.83, ry0 * sc1 * 0.81, 0.012, fl + 1)
        add_ring_wall(g_bot, g_top, z0, z1, mat_idx=1, smooth=True, u_offset=u_off)

        # Crisp sweeping white cantilevered balcony ribbon (parapet + slab fascia ~1.05m tall -> strong zebra stripes!)
        b_in = ellipse_pts(rx0 * sc0 * 0.82, ry0 * sc0 * 0.80, 0.012, fl)
        b_out = ellipse_pts(rx0 * sc0 * 1.03, ry0 * sc0 * 1.04, 0.028, fl)
        slab_h = 1.05
        add_balcony_ring(b_in, b_out, z0, z0 + slab_h, mat_outer=outer_balc_mat, mat_top=0, mat_soffit=2, u_offset=u_off)

        # Track twin curved vertical architectural edge blades at +/- X tips (sleek architectural profile)
        spine_pos.append((Vector((rx0 * sc0 * 1.04, 0.0, z0 + slab_h * 0.5)), 1.05 * sc0 + 0.35))
        spine_neg.append((Vector((-rx0 * sc0 * 1.04, 0.0, z0 + slab_h * 0.5)), 1.05 * sc0 + 0.35))

    # 3) Open Curved Crown Pergola / Lattice Dome (top 12.5% — lets sky show through just like phoenix_island_02.jpg!)
    # Small recessed rooftop mechanical/sky-lounge drum inside the lower crown
    sc_cb = phoenix_profile_scale(crown_base_z / h)
    sc_cm = phoenix_profile_scale((crown_base_z + 4.8) / h)
    core_bot = ellipse_pts(rx0 * sc_cb * 0.62, ry0 * sc_cb * 0.60, 0.01, floors)
    core_top = ellipse_pts(rx0 * sc_cm * 0.46, ry0 * sc_cm * 0.44, 0.01, floors)
    add_ring_wall(core_bot, core_top, crown_base_z, crown_base_z + 4.8, mat_idx=1, smooth=True)
    # Cap inner penthouse roof
    cap_v = [bm.verts.new(Vector((x, y, crown_base_z + 4.8))) for x, y in core_top]
    try:
        fc = bm.faces.new(cap_v)
        fc.material_index = 2
    except ValueError:
        pass

    # 5 spaced open structural crown rings following the exact superellipse dome to z = 99.8m!
    crown_fracs = [0.875, 0.905, 0.935, 0.962, 0.986]
    crown_ring_pts = []
    for ci, tf in enumerate(crown_fracs):
        cz = h * tf
        sc = phoenix_profile_scale(tf)
        c_out = ellipse_pts(rx0 * sc * 1.02, ry0 * sc * 1.03, 0.015, floors + ci)
        c_in = ellipse_pts(rx0 * sc * 0.88, ry0 * sc * 0.88, 0.012, floors + ci)
        add_balcony_ring(c_in, c_out, cz, cz + 0.72, mat_outer=outer_balc_mat, mat_top=0, mat_soffit=2, u_offset=u_off)
        crown_ring_pts.append((cz + 0.36, sc))
        spine_pos.append((Vector((rx0 * sc * 1.03, 0.0, cz + 0.36)), 1.35 * sc + 0.35))
        spine_neg.append((Vector((-rx0 * sc * 1.03, 0.0, cz + 0.36)), 1.35 * sc + 0.35))

    # Apex blunt dome cap ring at z = 99.8m
    apex_pts = ellipse_pts(rx0 * 0.14, ry0 * 0.14, 0.0, floors + 5)
    apex_in = ellipse_pts(rx0 * 0.05, ry0 * 0.05, 0.0, floors + 5)
    add_balcony_ring(apex_in, apex_pts, h - 0.55, h, mat_outer=0, mat_top=0, mat_soffit=2)

    # 12 curved vertical meridian lattice ribs stitching the open crown dome together
    for r_i in range(12):
        ang = 2.0 * math.pi * r_i / 12.0
        ca, sa = math.cos(ang), math.sin(ang)
        prev_q = None
        rib_samples = [(crown_base_z, sc_cb)] + crown_ring_pts + [(h - 0.1, 0.10)]
        for rz, sc in rib_samples:
            pt = Vector((rx0 * sc * 0.98 * ca, ry0 * sc * 0.98 * sa, rz))
            rad = Vector((ca, sa, 0.0)) * 0.45
            tan = Vector((-sa, ca, 0.0)) * 0.38
            q = [
                bm.verts.new(pt + rad - tan),
                bm.verts.new(pt + rad + tan),
                bm.verts.new(pt - rad + tan),
                bm.verts.new(pt - rad - tan),
            ]
            if prev_q is not None:
                for k in range(4):
                    kn = (k + 1) % 4
                    try:
                        f = bm.faces.new((prev_q[k], prev_q[kn], q[kn], q[k]))
                        f.material_index = 0
                        f.smooth = True
                    except ValueError:
                        pass
            prev_q = q

    # 4) Build the twin sweeping curved white vertical side-edge arch spines (signature feature in phoenix_island_02.jpg!)
    for chain in (spine_pos, spine_neg):
        prev_q = None
        for pt, w_rib in chain:
            q = [
                bm.verts.new(pt + Vector((0.80, -w_rib, 0.0))),
                bm.verts.new(pt + Vector((0.80, w_rib, 0.0))),
                bm.verts.new(pt + Vector((-0.80, w_rib, 0.0))),
                bm.verts.new(pt + Vector((-0.80, -w_rib, 0.0))),
            ]
            if prev_q is not None:
                for k in range(4):
                    kn = (k + 1) % 4
                    try:
                        f = bm.faces.new((prev_q[k], prev_q[kn], q[kn], q[k]))
                        f.material_index = 0
                        f.smooth = True
                    except ValueError:
                        pass
            prev_q = q

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mats["phoenix_white"])   # 0
    obj.data.materials.append(mats["phoenix_glass"])   # 1
    obj.data.materials.append(mats["phoenix_soffit"])  # 2
    obj.data.materials.append(mats["phoenix_podium"])  # 3
    if with_led_strips:
        obj.data.materials.append(mats["phoenix_led"]) # 4

    cx, cy_up, cz = tower_spec["center_gltf"]
    obj.location = g2b(cx, cy_up, cz)
    obj.rotation_euler = (0.0, 0.0, float(tower_spec["angle_enu_rad"]))
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# 2. Phoenix Island Bridge (三亚湾大桥 osm_r145743176)
# ---------------------------------------------------------------------------
def build_phoenix_bridge(bridge_spec: dict, mats: dict) -> bpy.types.Object:
    pts_g = bridge_spec["points_gltf"]
    p0 = g2b(pts_g[0][0], 0.0, pts_g[0][1])
    p1 = g2b(pts_g[-1][0], 0.0, pts_g[-1][1])
    span_vec = p1 - p0
    length = span_vec.length
    fwd = span_vec.normalized()
    right = Vector((fwd.y, -fwd.x, 0.0)).normalized()
    yaw = math.atan2(fwd.y, fwd.x)

    width = float(bridge_spec.get("width_m", 15.0))
    bm = bmesh.new()
    # Mats: 0=asphalt, 1=bridge_white, 2=seawall_concrete, 3=road_marking, 4=bridge_led

    def deck_z(t):
        # Smooth navigation arch rising from 3.2m at approaches to 12.2m at mid-span
        return 3.2 + 9.0 * math.sin(math.pi * t) ** 1.15

    def sweep_strip(pts_center, half_w, half_h, mat_idx):
        """Sweep a smooth continuous rectangular tube along a 3D centerline (zero stair-stepping!)."""
        prev_ring = None
        for pt in pts_center:
            r0 = bm.verts.new(pt - right * half_w + Vector((0.0, 0.0, -half_h)))
            r1 = bm.verts.new(pt + right * half_w + Vector((0.0, 0.0, -half_h)))
            r2 = bm.verts.new(pt + right * half_w + Vector((0.0, 0.0,  half_h)))
            r3 = bm.verts.new(pt - right * half_w + Vector((0.0, 0.0,  half_h)))
            ring = [r0, r1, r2, r3]
            if prev_ring is not None:
                for k in range(4):
                    kn = (k + 1) % 4
                    try:
                        f = bm.faces.new((prev_ring[k], prev_ring[kn], ring[kn], ring[k]))
                        f.material_index = mat_idx
                        f.smooth = False
                    except ValueError:
                        pass
            prev_ring = ring

    n_segs = 40
    ts = [i / n_segs for i in range(n_segs + 1)]
    deck_pts = [p0 + fwd * (t * length) + Vector((0.0, 0.0, deck_z(t))) for t in ts]
    # Continuous smooth asphalt roadbed, white concrete deck skirt, center road line & side railings + LED strips!
    sweep_strip(deck_pts, width * 0.40, 0.45, mat_idx=0)
    sweep_strip([p + Vector((0.0, 0.0, -0.55)) for p in deck_pts], width * 0.50, 0.38, mat_idx=1)
    sweep_strip([p + Vector((0.0, 0.0,  0.48)) for p in deck_pts], 0.18, 0.03, mat_idx=3)
    for side in (-1.0, 1.0):
        off_r = right * (side * width * 0.48)
        sweep_strip([p + off_r + Vector((0.0, 0.0,  0.95)) for p in deck_pts], 0.20, 0.52, mat_idx=1)
        sweep_strip([p + off_r + Vector((0.0, 0.0, -0.22)) for p in deck_pts], 0.22, 0.16, mat_idx=4)

    # Support piers every 1/6 span
    for k in range(1, 6):
        tk = k / 6.0
        zk = deck_z(tk)
        pk = p0 + fwd * (tk * length)
        for side in (-1.0, 1.0):
            pp = pk + right * (side * (width * 0.32))
            _bm_add_box(bm, pp.x, pp.y, (zk - 4.0) * 0.5, 2.8, 2.8, zk + 4.0, rot_z=yaw, mat_idx=2)

    # Iconic twin smooth curved white steel arch ribs across central 3 spans + vertical hanger cables!
    arches = [
        (0.10, 0.34, 13.0),
        (0.34, 0.66, 22.0),
        (0.66, 0.90, 13.0),
    ]
    for ta, tb, arch_h in arches:
        n_a = 24
        for side in (-1.0, 1.0):
            arch_pts = []
            for s in range(n_a + 1):
                u = s / n_a
                t = ta + (tb - ta) * u
                za = deck_z(t) + arch_h * math.sin(math.pi * u)
                pt = p0 + fwd * (t * length) + right * (side * (width * 0.46)) + Vector((0.0, 0.0, za))
                arch_pts.append(pt)
                if 0 < s < n_a and s % 2 == 0:
                    zd = deck_z(t)
                    ch = za - zd
                    if ch > 1.0:
                        _bm_add_box(bm, pt.x, pt.y, zd + ch * 0.5, 0.16, 0.16, ch, rot_z=yaw, mat_idx=1)
            sweep_strip(arch_pts, 0.48, 0.58, mat_idx=1)
            sweep_strip([p + Vector((0.0, 0.0, -0.62)) for p in arch_pts], 0.26, 0.16, mat_idx=4)

    mesh = bpy.data.meshes.new("Landmark_PhoenixBridge")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Landmark_PhoenixBridge", mesh)
    for mkey in ("asphalt", "bridge_white", "seawall_concrete", "road_marking", "bridge_led"):
        obj.data.materials.append(mats[mkey])
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# 3. Phoenix Island Platform, Plazas, Roads, Cruise Terminal, Marina, Low-Rise & Palms
# ---------------------------------------------------------------------------
def build_phoenix_island_env(sdata: dict, mats: dict) -> list:
    objs = []
    pi = sdata["phoenix_island"]
    feats = sdata["island_features"]
    deck_z = float(feats["deck_elevation_m"])
    ring_bl = [g2b_xy(p[0], p[1]) for p in pi["ring_gltf"]]

    # 3A. Island Platform + Tiered Seawall + Rock Revetment + Perimeter Promenade + Plazas + Pools + Spine Road
    bm_plat = bmesh.new()
    # Materials: 0=lawn_grass, 1=seawall_concrete, 2=coastal_rock, 3=plaza_travertine,
    #            4=concrete_apron, 5=asphalt, 6=pool_water, 7=wood_pier, 8=road_marking
    # Main island platform top (lawn base) & concrete seawall sides
    _bm_extrude_poly(bm_plat, ring_bl, -2.5, deck_z, mat_side=1, mat_top=0, uv_scale=0.04)

    # Outer coastal rock revetment apron (expanded 5m outward at z=-2.5..0.85m)
    cx_b = sum(p[0] for p in ring_bl) / len(ring_bl)
    cy_b = sum(p[1] for p in ring_bl) / len(ring_bl)
    rock_ring = []
    for x, y in ring_bl:
        vx, vy = x - cx_b, y - cy_b
        vl = math.hypot(vx, vy) + 1e-6
        rock_ring.append((x + vx / vl * 6.5, y + vy / vl * 6.5))
    _bm_extrude_poly(bm_plat, rock_ring, -3.5, 0.85, mat_side=2, mat_top=2, uv_scale=0.06)

    # Perimeter waterfront boardwalk promenade (11m wide along entire island rim!)
    n_r = len(ring_bl)
    for i in range(n_r):
        ax, ay = ring_bl[i]
        bx, by = ring_bl[(i + 1) % n_r]
        seg_l = math.hypot(bx - ax, by - ay)
        if seg_l < 1.0:
            continue
        ang = math.atan2(by - ay, bx - ax)
        # Inward normal toward island center
        nx, ny = -(by - ay) / seg_l, (bx - ax) / seg_l
        mx, my = (ax + bx) * 0.5, (ay + by) * 0.5
        if (cx_b - mx) * nx + (cy_b - my) * ny < 0:
            nx, ny = -nx, -ny
        px, py = mx + nx * 6.0, my + ny * 6.0
        _bm_add_box(bm_plat, px, py, deck_z + 0.08, seg_l + 3.0, 12.0, 0.22, rot_z=ang, mat_idx=3)
        # Low seawall parapet edge
        _bm_add_box(bm_plat, mx + nx * 0.6, my + ny * 0.6, deck_z + 0.45, seg_l + 1.0, 0.9, 0.85, rot_z=ang, mat_idx=1)

    # 5 Major Hardscape Plazas & Cruise Port Concrete Apron
    for pz in feats["plazas"]:
        bx, by = g2b_xy(pz["cx"], pz["cz"])
        mat_i = 3 if pz["kind"] == "travertine_plaza" else 4
        _bm_add_box(bm_plat, bx, by, deck_z + 0.14, pz["sx"], pz["sz"], 0.24, rot_z=pz["rot_y"], mat_idx=mat_i)

    # Main Spine Road (asphalt + crisp lane markings)
    road_bl = [g2b_xy(p[0], p[1]) for p in feats["spine_road_gltf"]]
    rw = float(feats["spine_road_width_m"])
    for i in range(len(road_bl) - 1):
        ax, ay = road_bl[i]
        bx, by = road_bl[i + 1]
        seg_l = math.hypot(bx - ax, by - ay)
        ang = math.atan2(by - ay, bx - ax)
        mx, my = (ax + bx) * 0.5, (ay + by) * 0.5
        _bm_add_box(bm_plat, mx, my, deck_z + 0.22, seg_l + 4.0, rw, 0.16, rot_z=ang, mat_idx=5)
        _bm_add_box(bm_plat, mx, my, deck_z + 0.31, seg_l, 0.35, 0.04, rot_z=ang, mat_idx=8)

    # 4 Resort Infinity Pools
    for pl in feats["pools"]:
        bx, by = g2b_xy(pl["cx"], pl["cz"])
        _bm_add_box(bm_plat, bx, by, deck_z + 0.24, pl["sx"] + 6.0, pl["sz"] + 6.0, 0.25, rot_z=pl["rot_y"], mat_idx=3)
        _bm_add_box(bm_plat, bx, by, deck_z + 0.34, pl["sx"], pl["sz"], 0.12, rot_z=pl["rot_y"], mat_idx=6)

    # 3 Yacht Marina Piers + Finger Slips extending into sheltered bay
    for mp in feats["marina_piers"]:
        bx, by = g2b_xy(mp["cx"], mp["cz"])
        _bm_add_box(bm_plat, bx, by, 1.35, mp["len_m"], mp["wid_m"], 0.75, rot_z=mp["rot_y"], mat_idx=7)
        # Finger slips perpendicular to main pier
        ca, sa = math.cos(mp["rot_y"]), math.sin(mp["rot_y"])
        for u in (-0.32, 0.0, 0.32):
            fx = bx + ca * (u * mp["len_m"])
            fy = by + sa * (u * mp["len_m"])
            _bm_add_box(bm_plat, fx, fy, 1.25, 2.4, 26.0, 0.55, rot_z=mp["rot_y"], mat_idx=7)

    mesh_plat = bpy.data.meshes.new("PhoenixIsland_Platform")
    bm_plat.to_mesh(mesh_plat)
    bm_plat.free()
    obj_plat = bpy.data.objects.new("PhoenixIsland_Platform", mesh_plat)
    for mkey in (
        "lawn_grass", "seawall_concrete", "coastal_rock", "plaza_travertine",
        "concrete_apron", "asphalt", "pool_water", "wood_pier", "road_marking",
    ):
        obj_plat.data.materials.append(mats[mkey])
    bpy.context.scene.collection.objects.link(obj_plat)
    objs.append(obj_plat)

    # 3B. Island Low-Rise Buildings (51 real OSM footprints + Sculpted Cruise Terminal + Marina Yachts)
    bm_low = bmesh.new()
    # Mats: 0=lowrise_plaster, 1=lowrise_roof, 2=lowrise_glass, 3=phoenix_white, 4=yacht_hull
    for lb in sdata["island_lowrise"]:
        fp_bl = [g2b_xy(p[0], p[1]) for p in lb["footprint_gltf"]]
        bh = float(lb["height_m"])
        _bm_extrude_poly(bm_low, fp_bl, deck_z, deck_z + bh, mat_side=0, mat_top=1, uv_scale=0.08)
        # Subtle recessed window band & overhanging tropical roof cap
        cx_l = sum(p[0] for p in fp_bl) / len(fp_bl)
        cy_l = sum(p[1] for p in fp_bl) / len(fp_bl)
        roof_pts = [(cx_l + (x - cx_l) * 1.07, cy_l + (y - cy_l) * 1.07) for x, y in fp_bl]
        _bm_extrude_poly(bm_low, roof_pts, deck_z + bh - 0.4, deck_z + bh + 0.75, mat_side=3, mat_top=1, uv_scale=0.08)
        win_pts = [(cx_l + (x - cx_l) * 1.015, cy_l + (y - cy_l) * 1.015) for x, y in fp_bl]
        _bm_extrude_poly(bm_low, win_pts, deck_z + bh * 0.32, deck_z + bh * 0.68, mat_side=2, mat_top=2, uv_scale=0.1)

    # International Cruise Terminal Pavilion on SW quay (curved sculpted wave roof!)
    ct = feats["cruise_terminal"]
    ctx, cty = g2b_xy(ct["cx"], ct["cz"])
    _bm_add_box(bm_low, ctx, cty, deck_z + ct["height_m"] * 0.46, ct["length_m"] * 0.88, ct["width_m"] * 0.80, ct["height_m"] * 0.92, rot_z=ct["rot_y"], mat_idx=2)
    _bm_add_box(bm_low, ctx, cty, deck_z + ct["height_m"], ct["length_m"], ct["width_m"], 1.8, rot_z=ct["rot_y"], mat_idx=3)
    # Boarding canopy & pier bollards
    _bm_add_box(bm_low, ctx, cty, deck_z + 1.4, ct["length_m"] * 0.94, ct["width_m"] * 0.88, 2.8, rot_z=ct["rot_y"], mat_idx=0)

    # 12 stylized moored luxury yachts along the 3 marina piers
    for mp in feats["marina_piers"]:
        bx, by = g2b_xy(mp["cx"], mp["cz"])
        ca, sa = math.cos(mp["rot_y"]), math.sin(mp["rot_y"])
        nx, ny = -sa, ca
        for u in (-0.28, 0.16):
            for side in (-1.0, 1.0):
                yx = bx + ca * (u * mp["len_m"]) + nx * (side * 12.0)
                yy = by + sa * (u * mp["len_m"]) + ny * (side * 12.0)
                _bm_add_box(bm_low, yx, yy, 1.2, 16.5, 4.6, 2.4, rot_z=mp["rot_y"], mat_idx=4)
                _bm_add_box(bm_low, yx - ca * 1.5, yy - sa * 1.5, 3.0, 9.5, 3.4, 1.8, rot_z=mp["rot_y"], mat_idx=2)
                _bm_add_box(bm_low, yx - ca * 2.0, yy - sa * 2.0, 4.2, 7.2, 2.8, 0.6, rot_z=mp["rot_y"], mat_idx=4)

    mesh_low = bpy.data.meshes.new("PhoenixIsland_LowRiseComplex")
    bm_low.to_mesh(mesh_low)
    bm_low.free()
    obj_low = bpy.data.objects.new("PhoenixIsland_LowRiseComplex", mesh_low)
    for mkey in ("lowrise_plaster", "lowrise_roof", "lowrise_glass", "phoenix_white", "yacht_hull"):
        obj_low.data.materials.append(mats[mkey])
    bpy.context.scene.collection.objects.link(obj_low)
    objs.append(obj_low)

    # 3C. Tropical Coconut Palms (240 sculpted 3D curved trunks + multi-frond arching crowns!)
    bm_palm = bmesh.new()
    # Mats: 0=palm_trunk, 1=palm_frond
    for pm in sdata["palms"]:
        px, py = g2b_xy(pm["x"], pm["z"])
        ph = float(pm["h"])
        lean = float(pm["lean"])
        yaw = float(pm["yaw"])
        ca, sa = math.cos(yaw), math.sin(yaw)

        # 4-segment curving trunk (tapered box/prism)
        n_seg = 4
        prev_ring = None
        top_pt = Vector((px, py, deck_z))
        for si in range(n_seg + 1):
            u = si / n_seg
            curve = (u ** 1.6) * lean * ph
            r = 0.28 * (1.0 - 0.55 * u)
            cx_s = px + ca * curve
            cy_s = py + sa * curve
            cz_s = deck_z + u * ph
            top_pt = Vector((cx_s, cy_s, cz_s))
            ring = [
                bm_palm.verts.new(Vector((cx_s + r * math.cos(2 * math.pi * k / 5), cy_s + r * math.sin(2 * math.pi * k / 5), cz_s)))
                for k in range(5)
            ]
            if prev_ring is not None:
                for k in range(5):
                    kn = (k + 1) % 5
                    try:
                        f = bm_palm.faces.new((prev_ring[k], prev_ring[kn], ring[kn], ring[k]))
                        f.material_index = 0
                        f.smooth = True
                    except ValueError:
                        pass
            prev_ring = ring

        # 9 gracefully arching lush tropical palm fronds (3-segment drooping diamond blades)
        n_fronds = 9
        for fi in range(n_fronds):
            fang = yaw + 2.0 * math.pi * fi / n_fronds + (fi % 2) * 0.14
            fca, fsa = math.cos(fang), math.sin(fang)
            flen = 3.6 + (fi % 3) * 0.55
            pitch_up = 0.42 if fi % 2 == 0 else 0.15
            p0 = top_pt
            p1 = top_pt + Vector((fca * flen * 0.45, fsa * flen * 0.45, flen * (pitch_up + 0.12)))
            p2 = top_pt + Vector((fca * flen * 0.82, fsa * flen * 0.82, flen * (pitch_up - 0.12)))
            p3 = top_pt + Vector((fca * flen, fsa * flen, flen * (pitch_up - 0.48)))
            side_v = Vector((-fsa, fca, -0.18)) * 0.82
            v0 = bm_palm.verts.new(p0)
            v1l = bm_palm.verts.new(p1 + side_v * 0.85)
            v1r = bm_palm.verts.new(p1 - side_v * 0.85)
            v2l = bm_palm.verts.new(p2 + side_v * 0.55)
            v2r = bm_palm.verts.new(p2 - side_v * 0.55)
            v3 = bm_palm.verts.new(p3)
            for tri_q in [(v0, v1l, v1r), (v1l, v2l, v2r, v1r), (v2l, v3, v2r)]:
                try:
                    f = bm_palm.faces.new(tri_q)
                    f.material_index = 1
                except ValueError:
                    pass

    mesh_palm = bpy.data.meshes.new("PhoenixIsland_Palms")
    bm_palm.to_mesh(mesh_palm)
    bm_palm.free()
    obj_palm = bpy.data.objects.new("PhoenixIsland_Palms", mesh_palm)
    obj_palm.data.materials.append(mats["palm_trunk"])
    obj_palm.data.materials.append(mats["palm_frond"])
    bpy.context.scene.collection.objects.link(obj_palm)
    objs.append(obj_palm)

    return objs


# ---------------------------------------------------------------------------
# 4. Sanya Bay Mainland Coast, Copernicus DEM Hills & Ocean Plane
# ---------------------------------------------------------------------------
def build_sanya_bay_environment(sdata: dict, mats: dict):
    # Ocean plane spanning 36km x 36km at z = 0 (cleanly extends past horizon at aerial elevation!)
    bpy.ops.mesh.primitive_plane_add(size=36000.0, location=(-600.0, 200.0, 0.0))
    ocean = bpy.context.active_object
    ocean.name = "SanyaBay_Ocean"
    ocean.data.materials.append(mats["water"])

    # Copernicus DEM GLO-30 Smoothed Mainland & Luhuitou Mountain Backdrop
    dem = sdata["dem_hills"]
    xs = dem["xs_gltf"]
    zs = dem["zs_gltf"]
    hs = dem["heights_m"]
    nr, nc = dem["rows"], dem["cols"]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    grid = []
    for r in range(nr):
        row_v = []
        for c in range(nc):
            v = bm.verts.new(g2b(xs[c], hs[r][c], zs[r]))
            row_v.append(v)
        grid.append(row_v)

    for r in range(nr - 1):
        for c in range(nc - 1):
            v00, v01 = grid[r][c], grid[r][c + 1]
            v10, v11 = grid[r + 1][c], grid[r + 1][c + 1]
            avg_h = 0.25 * (hs[r][c] + hs[r][c + 1] + hs[r + 1][c] + hs[r + 1][c + 1])
            if avg_h < -2.6:
                continue
            try:
                f = bm.faces.new((v00, v10, v11, v01))
                f.smooth = True
                # Coastal sand near shoreline (h < 5m), lush tropical mountain foliage above!
                f.material_index = 0 if avg_h < 5.5 else 1
                for lp in f.loops:
                    lp[uv_layer].uv = (lp.vert.co.x * 0.005, lp.vert.co.y * 0.005)
            except ValueError:
                pass

    mesh_dem = bpy.data.meshes.new("SanyaBay_MainlandDEM")
    bm.to_mesh(mesh_dem)
    bm.free()
    obj_dem = bpy.data.objects.new("SanyaBay_MainlandDEM", mesh_dem)
    obj_dem.data.materials.append(mats["coastal_sand"])
    obj_dem.data.materials.append(mats["hills_foliage"])
    bpy.context.scene.collection.objects.link(obj_dem)
    return [ocean, obj_dem]


# ---------------------------------------------------------------------------
# 5. Sanya Bay 56-Building Urban Skyline:
#    - D1 & D3: Full 3D extruded OSM buildings with modular facade & roof parapets
#    - D2:      3 Explicit Depth Layers of Baked Impostor Billboard Cards + Aerial Perspective!
# ---------------------------------------------------------------------------
def build_skyline_full_3d(sdata: dict, mats: dict):
    """D1 & D3: Full 3D extruded real OSM Sanya Bay coastal skyline across 3 depth layers."""
    bms = {1: bmesh.new(), 2: bmesh.new(), 3: bmesh.new()}
    for b in sdata["skyline_buildings"]:
        lid = int(b["depth_layer"])
        bm = bms[lid]
        fp_bl = [g2b_xy(p[0], p[1]) for p in b["footprint_gltf"]]
        bh = float(b["height_m"])
        _bm_extrude_poly(bm, fp_bl, 0.0, bh, mat_side=0, mat_top=1, uv_scale=0.035)
        # Crown parapet / rooftop mechanical penthouse
        cx = sum(p[0] for p in fp_bl) / len(fp_bl)
        cy = sum(p[1] for p in fp_bl) / len(fp_bl)
        inner = [(cx + (x - cx) * 0.65, cy + (y - cy) * 0.65) for x, y in fp_bl]
        _bm_extrude_poly(bm, inner, bh, bh + min(4.2, bh * 0.08), mat_side=1, mat_top=1, uv_scale=0.04)

    objs = []
    for lid in (1, 2, 3):
        mesh = bpy.data.meshes.new(f"Skyline3D_Layer{lid}")
        bms[lid].to_mesh(mesh)
        bms[lid].free()
        obj = bpy.data.objects.new(f"Skyline3D_Layer{lid}", mesh)
        obj.data.materials.append(mats[f"skyline_L{lid}"])
        obj.data.materials.append(mats["concrete_apron"])
        bpy.context.scene.collection.objects.link(obj)
        objs.append(obj)
    return objs


def build_skyline_d2_impostors(sdata: dict, atlas_path: Path, light_mode: str):
    """D2: 3 explicit depth layers of ultra-light crossed impostor cards (2 quads per building!)
    mapped to the baked skyline_impostor_atlas.png with 3-tier aerial perspective shader.
    """
    bms = {1: bmesh.new(), 2: bmesh.new(), 3: bmesh.new()}
    uv_layers = {lid: bms[lid].loops.layers.uv.verify() for lid in (1, 2, 3)}
    pi_cen = g2b(*sdata["phoenix_island"]["centroid_gltf"])

    for idx, b in enumerate(sdata["skyline_buildings"]):
        lid = int(b["depth_layer"])
        bm = bms[lid]
        uvl = uv_layers[lid]
        pos = g2b(*b["centroid_gltf"])
        bh = float(b["height_m"])
        bw = max(18.0, float(b["major_m"]) * 1.05)

        # Face card toward Phoenix Island + secondary crossed card at 90 deg for aerial/oblique fullness!
        to_pi = Vector((pi_cen.x - pos.x, pi_cen.y - pos.y, 0.0))
        if to_pi.length < 1e-3:
            to_pi = Vector((-1.0, 0.0, 0.0))
        to_pi.normalize()
        tangent = Vector((-to_pi.y, to_pi.x, 0.0))

        arch = idx % 8
        u0 = arch / 8.0 + 0.004
        u1 = (arch + 1) / 8.0 - 0.004

        for axis in (tangent, to_pi):
            half = axis * (bw * 0.5)
            v0 = bm.verts.new(Vector((pos.x - half.x, pos.y - half.y, 0.0)))
            v1 = bm.verts.new(Vector((pos.x + half.x, pos.y + half.y, 0.0)))
            v2 = bm.verts.new(Vector((pos.x + half.x, pos.y + half.y, bh)))
            v3 = bm.verts.new(Vector((pos.x - half.x, pos.y - half.y, bh)))
            try:
                f = bm.faces.new((v0, v1, v2, v3))
                f.material_index = 0
                for lp, uv in zip(f.loops, [(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)]):
                    lp[uvl].uv = uv
            except ValueError:
                pass

    objs = []
    for lid in (1, 2, 3):
        mesh = bpy.data.meshes.new(f"SkylineImpostor_Layer{lid}")
        bms[lid].to_mesh(mesh)
        bms[lid].free()
        obj = bpy.data.objects.new(f"SkylineImpostor_Layer{lid}", mesh)
        mat = _make_impostor_material(f"Mat_Impostor_L{lid}", atlas_path, lid, light_mode)
        obj.data.materials.append(mat)
        bpy.context.scene.collection.objects.link(obj)
        objs.append(obj)
    return objs


# ---------------------------------------------------------------------------
# Night World Lighting for D3 Showcase
# ---------------------------------------------------------------------------
def setup_night_light():
    """Deep tropical Sanya coastal night sky (rich cobalt twilight gradient + subtle moon rim light)."""
    for obj in list(bpy.data.objects):
        if obj.name.startswith("StandardSun") or obj.name.startswith("NightMoon"):
            bpy.data.objects.remove(obj, do_unlink=True)

    world = bpy.data.worlds.new("SanyaNightWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.42

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    neg = nt.nodes.new("ShaderNodeVectorMath")
    neg.operation = "SCALE"
    neg.inputs["Scale"].default_value = -1.0
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Incoming"], neg.inputs[0])
    nt.links.new(neg.outputs["Vector"], sep.inputs["Vector"])

    clamp_z = nt.nodes.new("ShaderNodeClamp")
    nt.links.new(sep.outputs["Z"], clamp_z.inputs["Value"])

    pow_z = nt.nodes.new("ShaderNodeMath")
    pow_z.operation = "POWER"
    pow_z.inputs[1].default_value = 0.45
    nt.links.new(clamp_z.outputs["Result"], pow_z.inputs[0])

    mix_sky = nt.nodes.new("ShaderNodeMix")
    mix_sky.data_type = "RGBA"
    mix_sky.inputs[6].default_value = (0.045, 0.085, 0.165, 1.0)  # Horizon marine glow
    mix_sky.inputs[7].default_value = (0.008, 0.018, 0.055, 1.0)  # Deep tropical zenith
    nt.links.new(pow_z.outputs["Value"], mix_sky.inputs[0])
    nt.links.new(mix_sky.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Soft moonlight directional rim
    moon_data = bpy.data.lights.new("NightMoon", type="SUN")
    moon_data.color = (0.68, 0.80, 1.0)
    moon_data.energy = 0.24
    moon_data.angle = math.radians(1.2)
    moon_obj = bpy.data.objects.new("NightMoon", moon_data)
    moon_dir = common.sun_dir_from_angles_blender(28.0, 220.0)
    moon_obj.location = moon_dir * 40.0
    moon_obj.rotation_mode = "QUATERNION"
    moon_obj.rotation_quaternion = (-moon_dir).to_track_quat("-Z", "Y")
    bpy.context.scene.collection.objects.link(moon_obj)


# ---------------------------------------------------------------------------
# Export Shared Meshopt GLB Assets (Hero Towers D1/D3, Bridge, Island Env)
# ---------------------------------------------------------------------------
def export_shared_assets(sdata: dict):
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    results = {}

    # 0. Bake D2 impostor atlas PNG
    atlas_path = bake_d2_impostor_atlas()
    results["d2_impostor_atlas"] = {"filepath": str(atlas_path), "bytes": atlas_path.stat().st_size}

    # Preserve exact material & hero tower names for runtime shader/cubemap/CC0-texture binding
    preserve_args = ["--palette", "false", "--join-named", "false"]

    # 1. Hero 5 Phoenix Island Towers (D1/D2 clean architectural shell + recessed glass)
    common.clear_scene()
    mats_d1 = create_material_library("D1", "noon")
    for t in sdata["towers"]:
        build_phoenix_tower_obj(t, mats_d1, with_led_strips=False)
    results["phoenix_towers_d1"] = common.export_glb(str(ASSETS_DIR / "phoenix_towers_d1.glb"), optimize=True, extra_args=preserve_args)

    # 2. Hero 5 Phoenix Island Towers (D3 with UV-mapped LED outer balcony strips)
    common.clear_scene()
    mats_d3 = create_material_library("D3", "noon")
    for t in sdata["towers"]:
        build_phoenix_tower_obj(t, mats_d3, with_led_strips=True)
    results["phoenix_towers_d3"] = common.export_glb(str(ASSETS_DIR / "phoenix_towers_d3.glb"), optimize=True, extra_args=preserve_args)

    # 3. Phoenix Island Bridge
    common.clear_scene()
    mats_br = create_material_library("D1", "noon")
    build_phoenix_bridge(sdata["bridge"], mats_br)
    results["phoenix_bridge"] = common.export_glb(str(ASSETS_DIR / "phoenix_bridge.glb"), optimize=True, extra_args=preserve_args)

    # 4. Phoenix Island Environment (Platform, Seawall, Plazas, Pools, Cruise Terminal, Marina, 51 Low-Rise, 320 Palms)
    common.clear_scene()
    mats_env = create_material_library("D1", "noon")
    build_phoenix_island_env(sdata, mats_env)
    results["phoenix_island_env"] = common.export_glb(str(ASSETS_DIR / "phoenix_island_env.glb"), optimize=True, extra_args=preserve_args)

    manifest_path = ASSETS_DIR / "export_manifest.json"
    manifest_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"[exp_D.py] Exported all meshopt assets! Manifest: {manifest_path}")
    for k, v in results.items():
        fb = v.get("final_bytes", v.get("bytes", 0))
        print(f"  {k:22s}: {fb / 1024:7.1f} KB  exts={v.get('final_extensions', [])}")


# ---------------------------------------------------------------------------
# Full Scene Assembly & Cycles Metal GPU Render
# ---------------------------------------------------------------------------
def build_render_scene(sdata: dict, variant: str, light_mode: str):
    common.clear_scene()
    scene = common.setup_render_engine(width=1600, height=900, samples=64)

    if light_mode == "night":
        setup_night_light()
    else:
        common.setup_standard_light(light_mode)

    mats = create_material_library(variant, light_mode)

    # 1. Hero 5 Phoenix Island Towers
    for t in sdata["towers"]:
        build_phoenix_tower_obj(t, mats, with_led_strips=(variant == "D3"))

    # 2. Phoenix Bridge + Full Island Environment
    build_phoenix_bridge(sdata["bridge"], mats)
    build_phoenix_island_env(sdata, mats)

    # 3. Sanya Bay Ocean + Copernicus DEM Mainland & Hills
    build_sanya_bay_environment(sdata, mats)

    # 4. Sanya Bay 56-Building Urban Skyline (D1/D3 = Full 3D, D2 = 3-Layer Baked Impostors!)
    if variant == "D2":
        atlas_path = D2_DIR / "skyline_impostor_atlas.png"
        if not atlas_path.exists():
            atlas_path = bake_d2_impostor_atlas()
        build_skyline_d2_impostors(sdata, atlas_path, light_mode)
    else:
        build_skyline_full_3d(sdata, mats)

    # Count total triangles for verification
    total_tris = 0
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            for p in obj.data.polygons:
                total_tris += max(1, len(p.vertices) - 2)
    print(f"[exp_D.py] Built variant={variant} light={light_mode} | total_tris={total_tris:,}")
    return scene


def main():
    args = parse_args()
    sdata = json.loads(SCENE_DATA_PATH.read_text(encoding="utf-8"))

    if args.export_assets:
        export_shared_assets(sdata)
        return

    scene = build_render_scene(sdata, args.variant, args.light)
    scene.cycles.samples = args.samples
    cams = common.setup_cameras("D")

    out_dir = Path(args.out_dir) if args.out_dir else (common.ART_LAB_ROOT / "out" / "round1" / "D" / args.variant)
    out_dir.mkdir(parents=True, exist_ok=True)

    target_cams = list(cams.keys()) if args.cam == "all" else [args.cam]
    for cam_id in target_cams:
        if cam_id not in cams:
            raise KeyError(f"Unknown camera '{cam_id}' in D.json; available={list(cams.keys())}")
        scene.camera = cams[cam_id]
        if args.out_file and len(target_cams) == 1:
            out_path = Path(args.out_file)
            out_path.parent.mkdir(parents=True, exist_ok=True)
        elif args.light in ("dusk", "night"):
            out_path = out_dir / f"blender_{args.light}.png"
        else:
            out_path = out_dir / f"blender_{cam_id}.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"[exp_D.py] Rendered {out_path}")


if __name__ == "__main__":
    main()
