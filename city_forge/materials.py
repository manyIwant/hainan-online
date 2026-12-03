"""
CITY FORGE — Unified PBR Material Library for Blender 4.2 LTS & glTF 2.0 Export.

Uses genuine CC0 1.0 PBR texture maps downloaded from Poly Haven & ambientCG
(recorded in assets/textures/PROVENANCE.json) with physically accurate roughness,
metallic, normal mapping, and glTF 2.0 Principled BSDF compliance.
"""
import bpy
from pathlib import Path
from city_forge.config import TEX_DIR

from PIL import Image as PILImage

def _load_image(path: Path, colorspace: str = "sRGB", max_dim: int = 512):
    if not path.exists():
        return None
    # Create/reuse a compact 512px JPG copy so 100+ GLB chunks stay super lightweight for browser streaming!
    compact_path = path.with_name(f"{path.stem}_{max_dim}.jpg")
    if not compact_path.exists():
        im = PILImage.open(path)
        if max(im.size) > max_dim:
            im.thumbnail((max_dim, max_dim), PILImage.Resampling.LANCZOS)
        if im.mode != "RGB":
            im = im.convert("RGB")
        im.save(compact_path, format="JPEG", quality=78, optimize=True)
    img = bpy.data.images.load(str(compact_path), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def get_or_create_pbr_material(
    name: str,
    base_color=(0.8, 0.8, 0.8, 1.0),
    roughness: float = 0.75,
    metallic: float = 0.0,
    tex_slot: str = None,
    uv_scale=(1.0, 1.0),
    tint_strength: float = 0.45,
    normal_strength: float = 0.65,
    emission_color=None,
    emission_strength: float = 0.0,
    alpha: float = 1.0,
    double_sided: bool = False,
):
    """Create or retrieve a clean glTF-compatible Principled BSDF PBR material."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = (
        base_color[0], base_color[1], base_color[2],
        base_color[3] if len(base_color) == 4 else 1.0,
    )
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 0.999:
        bsdf.inputs["Alpha"].default_value = alpha
        mat.blend_method = "BLEND"

    if emission_color is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (
            emission_color[0], emission_color[1], emission_color[2], 1.0
        )
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    if tex_slot:
        slot_dir = TEX_DIR / tex_slot
        albedo_p = slot_dir / "albedo.jpg"
        normal_p = slot_dir / "normal.jpg"
        rough_p = slot_dir / "roughness.jpg"

        tex_coord = nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-780, 0)
        mapping = nodes.new("ShaderNodeMapping")
        mapping.location = (-580, 0)
        mapping.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
        links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

        img_a = _load_image(albedo_p, "sRGB")
        if img_a:
            tex_a = nodes.new("ShaderNodeTexImage")
            tex_a.image = img_a
            tex_a.location = (-320, 220)
            links.new(mapping.outputs["Vector"], tex_a.inputs["Vector"])
            if tint_strength > 0.0:
                mix = nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                mix.blend_type = "MULTIPLY"
                mix.location = (-40, 220)
                mix.inputs["Factor"].default_value = tint_strength
                mix.inputs[7].default_value = (base_color[0], base_color[1], base_color[2], 1.0)
                links.new(tex_a.outputs["Color"], mix.inputs[6])
                links.new(mix.outputs[2], bsdf.inputs["Base Color"])
            else:
                links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])

        img_r = _load_image(rough_p, "Non-Color")
        if img_r:
            tex_r = nodes.new("ShaderNodeTexImage")
            tex_r.image = img_r
            tex_r.location = (-320, -40)
            links.new(mapping.outputs["Vector"], tex_r.inputs["Vector"])
            links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

        img_n = _load_image(normal_p, "Non-Color")
        if img_n:
            tex_n = nodes.new("ShaderNodeTexImage")
            tex_n.image = img_n
            tex_n.location = (-320, -320)
            links.new(mapping.outputs["Vector"], tex_n.inputs["Vector"])
            nmap = nodes.new("ShaderNodeNormalMap")
            nmap.location = (-40, -320)
            nmap.inputs["Strength"].default_value = normal_strength
            links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
            links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def build_core_material_library():
    """Populate the standardized Sanya PBR material library."""
    lib = {}

    # Terrain & Coastal Surfaces (Real CC0 Poly Haven textures)
    lib["asphalt_road"] = get_or_create_pbr_material(
        "M_Sanya_AsphaltRoad", base_color=(0.30, 0.31, 0.33), roughness=0.82,
        tex_slot="asphalt_road", uv_scale=(0.18, 0.18), tint_strength=0.35, normal_strength=0.6
    )
    lib["road_marking_white"] = get_or_create_pbr_material(
        "M_Sanya_RoadMarkingWhite", base_color=(0.90, 0.90, 0.88), roughness=0.65
    )
    lib["road_marking_yellow"] = get_or_create_pbr_material(
        "M_Sanya_RoadMarkingYellow", base_color=(0.92, 0.68, 0.12), roughness=0.62
    )
    lib["sidewalk_concrete"] = get_or_create_pbr_material(
        "M_Sanya_Sidewalk", base_color=(0.74, 0.72, 0.68), roughness=0.82,
        tex_slot="weathered_concrete", uv_scale=(0.35, 0.35), tint_strength=0.35, normal_strength=0.45
    )
    lib["beach_sand"] = get_or_create_pbr_material(
        "M_Sanya_BeachSand", base_color=(0.94, 0.85, 0.67), roughness=0.88,
        tex_slot="coastal_sand", uv_scale=(0.06, 0.06), tint_strength=0.35, normal_strength=0.55
    )
    lib["tropical_grass"] = get_or_create_pbr_material(
        "M_Sanya_TropicalGrass", base_color=(0.30, 0.48, 0.22), roughness=0.86,
        tex_slot="tropical_grass", uv_scale=(0.05, 0.05), tint_strength=0.55, normal_strength=0.5
    )
    lib["mountain_forest"] = get_or_create_pbr_material(
        "M_Sanya_LuhuitouForest", base_color=(0.16, 0.34, 0.14), roughness=0.90,
        tex_slot="tropical_grass", uv_scale=(0.015, 0.015), tint_strength=0.65, normal_strength=0.6
    )
    lib["coastal_rock"] = get_or_create_pbr_material(
        "M_Sanya_CoastalRock", base_color=(0.48, 0.45, 0.41), roughness=0.86,
        tex_slot="coastal_rock", uv_scale=(0.4, 0.4), tint_strength=0.3, normal_strength=0.85
    )
    lib["boardwalk_wood"] = get_or_create_pbr_material(
        "M_Sanya_BoardwalkWood", base_color=(0.64, 0.46, 0.30), roughness=0.72,
        tex_slot="boardwalk_wood", uv_scale=(0.4, 0.4), tint_strength=0.45, normal_strength=0.65
    )
    lib["seawall_stone"] = get_or_create_pbr_material(
        "M_Sanya_SeawallStone", base_color=(0.76, 0.74, 0.70), roughness=0.78,
        tex_slot="weathered_concrete", uv_scale=(0.2, 0.2), tint_strength=0.4, normal_strength=0.6
    )

    # Architectural Core Materials
    lib["glass_curtain"] = get_or_create_pbr_material(
        "M_Sanya_GlassCurtain", base_color=(0.10, 0.24, 0.32), roughness=0.07, metallic=0.22
    )
    lib["glass_window"] = get_or_create_pbr_material(
        "M_Sanya_GlassWindow", base_color=(0.12, 0.19, 0.24), roughness=0.10, metallic=0.15
    )
    lib["glass_shopfront"] = get_or_create_pbr_material(
        "M_Sanya_GlassShopfront", base_color=(0.24, 0.22, 0.18), roughness=0.12, metallic=0.10,
        emission_color=(1.0, 0.85, 0.62), emission_strength=0.22
    )
    lib["metal_aluminum"] = get_or_create_pbr_material(
        "M_Sanya_Aluminum", base_color=(0.78, 0.80, 0.82), roughness=0.30, metallic=0.85
    )
    lib["metal_dark"] = get_or_create_pbr_material(
        "M_Sanya_DarkMetal", base_color=(0.16, 0.18, 0.20), roughness=0.38, metallic=0.78
    )
    lib["concrete_trim"] = get_or_create_pbr_material(
        "M_Sanya_ConcreteTrim", base_color=(0.82, 0.81, 0.78), roughness=0.76,
        tex_slot="weathered_concrete", uv_scale=(0.25, 0.25), tint_strength=0.4, normal_strength=0.35
    )
    lib["rooftop_concrete"] = get_or_create_pbr_material(
        "M_Sanya_RooftopConcrete", base_color=(0.56, 0.55, 0.52), roughness=0.88,
        tex_slot="weathered_concrete", uv_scale=(0.2, 0.2), tint_strength=0.45, normal_strength=0.4
    )
    lib["ac_unit"] = get_or_create_pbr_material(
        "M_Sanya_ACUnit", base_color=(0.86, 0.85, 0.82), roughness=0.45, metallic=0.15
    )
    lib["terracotta_roof"] = get_or_create_pbr_material(
        "M_Sanya_TerracottaRoof", base_color=(0.48, 0.14, 0.06), roughness=0.68,
        tex_slot="oldtown_tile", uv_scale=(0.8, 0.8), tint_strength=0.88, normal_strength=0.60
    )

    # Phoenix Island Hero Landmark Materials
    lib["phoenix_shell"] = get_or_create_pbr_material(
        "M_Phoenix_WhiteShell", base_color=(0.95, 0.94, 0.92), roughness=0.24, metallic=0.06
    )
    lib["phoenix_glass"] = get_or_create_pbr_material(
        "M_Phoenix_OceanGlass", base_color=(0.07, 0.26, 0.36), roughness=0.05, metallic=0.28
    )
    lib["phoenix_warm_accent"] = get_or_create_pbr_material(
        "M_Phoenix_WarmAccent", base_color=(0.88, 0.76, 0.56), roughness=0.32, metallic=0.45,
        emission_color=(1.0, 0.78, 0.45), emission_strength=0.35
    )
    lib["bridge_arch_white"] = get_or_create_pbr_material(
        "M_Bridge_ArchWhite", base_color=(0.92, 0.93, 0.94), roughness=0.32, metallic=0.35
    )

    # Tropical Flora Materials (deep realistic linear-calibrated tropical greens under bright AgX/ACES sun)
    lib["palm_trunk"] = get_or_create_pbr_material(
        "M_Flora_PalmTrunk", base_color=(0.48, 0.41, 0.34), roughness=0.88,
        tex_slot="palm_bark", uv_scale=(1.5, 4.0), tint_strength=0.45, normal_strength=0.85
    )
    lib["palm_frond"] = get_or_create_pbr_material(
        "M_Flora_PalmFrond", base_color=(0.055, 0.21, 0.045), roughness=0.52, metallic=0.0,
        double_sided=True
    )
    lib["palm_frond_sunlit"] = get_or_create_pbr_material(
        "M_Flora_PalmFrondSunlit", base_color=(0.11, 0.29, 0.055), roughness=0.48, metallic=0.0,
        double_sided=True
    )
    lib["coconut_husk"] = get_or_create_pbr_material(
        "M_Flora_Coconut", base_color=(0.24, 0.34, 0.08), roughness=0.62
    )
    lib["banyan_bark"] = get_or_create_pbr_material(
        "M_Flora_BanyanBark", base_color=(0.34, 0.29, 0.24), roughness=0.92,
        tex_slot="palm_bark", uv_scale=(1.2, 2.5), tint_strength=0.60, normal_strength=0.85
    )
    lib["banyan_leaf"] = get_or_create_pbr_material(
        "M_Flora_BanyanLeaf", base_color=(0.042, 0.165, 0.038), roughness=0.62, double_sided=True
    )
    lib["bougainvillea_flower"] = get_or_create_pbr_material(
        "M_Flora_Bougainvillea", base_color=(0.58, 0.045, 0.24), roughness=0.60, double_sided=True
    )

    # Sanya Water (for Blender Cycles preview renders; Three.js uses custom animated shader)
    lib["sanya_ocean"] = get_or_create_pbr_material(
        "M_Sanya_OceanPreview", base_color=(0.04, 0.32, 0.40), roughness=0.06, metallic=0.08
    )

    # Street Light & Signal Emissives
    lib["lamp_glow"] = get_or_create_pbr_material(
        "M_Street_LampGlow", base_color=(1.0, 0.96, 0.86), roughness=0.2,
        emission_color=(1.0, 0.93, 0.78), emission_strength=3.0
    )
    lib["signal_red"] = get_or_create_pbr_material(
        "M_Street_SignalRed", base_color=(0.95, 0.12, 0.08), roughness=0.2,
        emission_color=(1.0, 0.15, 0.08), emission_strength=4.0
    )
    lib["signal_green"] = get_or_create_pbr_material(
        "M_Street_SignalGreen", base_color=(0.10, 0.88, 0.36), roughness=0.2,
        emission_color=(0.12, 0.95, 0.42), emission_strength=4.0
    )

    return lib


def get_facade_material(typology: str, variant_idx: int, base_rgb):
    """Cached per-typology stucco or tile facade material with real CC0 normal/roughness."""
    name = f"M_Facade_{typology}_{variant_idx}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    tex_slot = "oldtown_tile" if typology == "old_town" else "tropical_plaster"
    uv_scale = (0.35, 0.35) if typology == "old_town" else (0.16, 0.16)
    rough = 0.62 if typology == "old_town" else 0.78
    return get_or_create_pbr_material(
        name=name,
        base_color=base_rgb,
        roughness=rough,
        tex_slot=tex_slot,
        uv_scale=uv_scale,
        tint_strength=0.68,
        normal_strength=0.45,
    )
