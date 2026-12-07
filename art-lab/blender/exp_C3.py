"""
Experiment C3 (F3 · Stylized Banded Water):
4 quantized soft-edged depth color bands (translucent shallow Band 1 revealing sunlit seabed sand
within 5-10m), continuous stylized cartoon wave contour ribbons, and noise-thresholded Voronoi
sparkle glints concentrated along the sun reflection path.
Usage:
  blender -b -P art-lab/blender/exp_C3.py -- --cam eye --light noon --samples 64
"""
import math
import sys
from pathlib import Path

import bpy

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import exp_C_common as c_common  # noqa: E402


def create_c3_stylized_water(light_name: str, light_info: dict):
    xs = c_common.build_adaptive_axis([
        (-4500.0, 750.0),
        (-1600.0, 260.0),
        (-600.0, 40.0),
        (-160.0, 7.0),
        (-60.0, 2.5),
        (16.0, 1.6),
    ])
    zs = c_common.build_adaptive_axis([
        (-4500.0, 750.0),
        (-1600.0, 260.0),
        (-400.0, 24.0),
        (-180.0, 3.8),
        (180.0, 3.8),
        (400.0, 24.0),
        (1600.0, 260.0),
        (4500.0, 750.0),
    ])

    nx, nz = len(xs), len(zs)
    verts = []
    sdfs = []
    depths = []
    rock_proxs = []

    for wz in zs:
        for wx in xs:
            sc = c_common.coast_sdf(wx, wz)
            sh = c_common.headland_sdf(wx, wz)
            d = c_common.water_depth_from_sdf(sc)
            verts.append((wx, -wz, 0.0))
            sdfs.append(sc)
            depths.append(d)
            rock_proxs.append(1.0 - c_common.smoothstep(-1.0, 14.0, sh))

    faces = []
    for iz in range(nz - 1):
        for ix in range(nx - 1):
            a = iz * nx + ix
            b = a + 1
            c = a + nx
            d = c + 1
            faces.append((a, c, d, b))

    mesh = bpy.data.meshes.new("C3_StylizedWaterMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True

    for name, vals in [
        ("coast_sdf", sdfs),
        ("water_depth", depths),
        ("rock_prox", rock_proxs),
    ]:
        attr = mesh.attributes.new(name=name, type="FLOAT", domain="POINT")
        attr.data.foreach_set("value", vals)

    obj = bpy.data.objects.new("C3_StylizedWater", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(build_c3_water_material(light_name, light_info))
    return obj


def build_c3_water_material(light_name: str, light_info: dict):
    is_dusk = light_name.lower() in ("dusk", "golden", "sunset")
    sun_dir_bl = light_info["sun_dir_blender"]

    mat = bpy.data.materials.new("Mat_C3_StylizedBandedWater")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    cam_data = nt.nodes.new("ShaderNodeCameraData")

    attr_sdf = nt.nodes.new("ShaderNodeAttribute")
    attr_sdf.attribute_name = "coast_sdf"
    attr_depth = nt.nodes.new("ShaderNodeAttribute")
    attr_depth.attribute_name = "water_depth"
    attr_rock = nt.nodes.new("ShaderNodeAttribute")
    attr_rock.attribute_name = "rock_prox"

    # ------------------------------------------------------------------
    # 1. QUANTIZED 4-BAND DEPTH PALETTE WITH SOFT FEATHERED EDGES
    # ------------------------------------------------------------------
    warp_noise = nt.nodes.new("ShaderNodeTexNoise")
    warp_noise.inputs["Scale"].default_value = 0.06
    warp_noise.inputs["Detail"].default_value = 3.0
    nt.links.new(geom.outputs["Position"], warp_noise.inputs["Vector"])

    warp_sub = nt.nodes.new("ShaderNodeMath")
    warp_sub.operation = "SUBTRACT"
    warp_sub.inputs[1].default_value = 0.5
    nt.links.new(warp_noise.outputs["Fac"], warp_sub.inputs[0])

    warp_mul = nt.nodes.new("ShaderNodeMath")
    warp_mul.operation = "MULTIPLY"
    warp_mul.inputs[1].default_value = 0.55
    nt.links.new(warp_sub.outputs["Value"], warp_mul.inputs[0])

    d_warped = nt.nodes.new("ShaderNodeMath")
    d_warped.operation = "ADD"
    nt.links.new(attr_depth.outputs["Fac"], d_warped.inputs[0])
    nt.links.new(warp_mul.outputs["Value"], d_warped.inputs[1])

    # Normalize depth [0..9m] -> [0..1] for 4 soft-stepped bands
    d_norm = nt.nodes.new("ShaderNodeMapRange")
    d_norm.inputs["From Min"].default_value = 0.0
    d_norm.inputs["From Max"].default_value = 9.0
    nt.links.new(d_warped.outputs["Value"], d_norm.inputs["Value"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "EASE"
    if not is_dusk:
        b1 = (0.18, 0.74, 0.68, 1.0)
        b2 = (0.035, 0.44, 0.49, 1.0)
        b3 = (0.016, 0.19, 0.39, 1.0)
        b4 = (0.008, 0.065, 0.22, 1.0)
    else:
        b1 = (0.28, 0.48, 0.46, 1.0)
        b2 = (0.09, 0.27, 0.35, 1.0)
        b3 = (0.045, 0.12, 0.26, 1.0)
        b4 = (0.020, 0.048, 0.14, 1.0)

    # Pairs of close stops create distinct flat bands with soft feathered borders!
    cr.elements[0].position = 0.00
    cr.elements[0].color = b1
    cr.elements[1].position = 0.07
    cr.elements[1].color = b1
    for pos, col in [
        (0.11, b2),
        (0.24, b2),
        (0.30, b3),
        (0.56, b3),
        (0.66, b4),
        (1.00, b4),
    ]:
        el = cr.elements.new(pos)
        el.color = col
    nt.links.new(d_norm.outputs["Result"], ramp.inputs["Fac"])

    # Stylized water BSDF
    sty_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(ramp.outputs["Color"], sty_bsdf.inputs["Base Color"])
    sty_bsdf.inputs["Roughness"].default_value = 0.14 if is_dusk else 0.18
    if "Specular IOR Level" in sty_bsdf.inputs:
        sty_bsdf.inputs["Specular IOR Level"].default_value = 0.65

    # ------------------------------------------------------------------
    # 2. ANIMATED-STYLE CARTOON WAVE LINES (Shore Ribbons + Offshore Voronoi Rings)
    # ------------------------------------------------------------------
    # Continuous ribbon 0 right along waterline (sdf 0.1 .. 0.9m)
    line_warp = nt.nodes.new("ShaderNodeTexNoise")
    line_warp.inputs["Scale"].default_value = 0.22
    line_warp.inputs["Detail"].default_value = 3.0
    nt.links.new(geom.outputs["Position"], line_warp.inputs["Vector"])

    lw_sub = nt.nodes.new("ShaderNodeMath")
    lw_sub.operation = "SUBTRACT"
    lw_sub.inputs[1].default_value = 0.5
    nt.links.new(line_warp.outputs["Fac"], lw_sub.inputs[0])
    lw_mul = nt.nodes.new("ShaderNodeMath")
    lw_mul.operation = "MULTIPLY"
    lw_mul.inputs[1].default_value = 0.9
    nt.links.new(lw_sub.outputs["Value"], lw_mul.inputs[0])

    sdf_l = nt.nodes.new("ShaderNodeMath")
    sdf_l.operation = "ADD"
    nt.links.new(attr_sdf.outputs["Fac"], sdf_l.inputs[0])
    nt.links.new(lw_mul.outputs["Value"], sdf_l.inputs[1])

    # 3 crisp continuous parallel cartoon surf ribbons (at 0.4m, 4.6m, 10.2m)
    def make_ribbon(center, half_w):
        sub = nt.nodes.new("ShaderNodeMath")
        sub.operation = "SUBTRACT"
        sub.inputs[1].default_value = center
        nt.links.new(sdf_l.outputs["Value"], sub.inputs[0])
        ab = nt.nodes.new("ShaderNodeMath")
        ab.operation = "ABSOLUTE"
        nt.links.new(sub.outputs["Value"], ab.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Min"].default_value = half_w * 0.45
        mr.inputs["From Max"].default_value = half_w
        mr.inputs["To Min"].default_value = 1.0
        mr.inputs["To Max"].default_value = 0.0
        nt.links.new(ab.outputs["Value"], mr.inputs["Value"])
        return mr.outputs["Result"]

    r0 = make_ribbon(0.42, 0.48)
    r1 = make_ribbon(4.6, 0.46)
    r2 = make_ribbon(10.5, 0.42)

    # Headland cartoon ring
    rock_r = make_ribbon(2.4, 0.55)
    mul_rr = nt.nodes.new("ShaderNodeMath")
    mul_rr.operation = "MULTIPLY"
    nt.links.new(rock_r, mul_rr.inputs[0])
    nt.links.new(attr_rock.outputs["Fac"], mul_rr.inputs[1])

    # Offshore stylized Voronoi web lines
    vor_web = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_web.feature = "DISTANCE_TO_EDGE"
    vor_web.inputs["Scale"].default_value = 0.16
    nt.links.new(geom.outputs["Position"], vor_web.inputs["Vector"])

    web_line = nt.nodes.new("ShaderNodeMapRange")
    web_line.interpolation_type = "SMOOTHSTEP"
    web_line.inputs["From Min"].default_value = 0.015
    web_line.inputs["From Max"].default_value = 0.05
    web_line.inputs["To Min"].default_value = 0.34
    web_line.inputs["To Max"].default_value = 0.0
    nt.links.new(vor_web.outputs["Distance"], web_line.inputs["Value"])

    # Combine cartoon wave lines
    mx1 = nt.nodes.new("ShaderNodeMath")
    mx1.operation = "MAXIMUM"
    nt.links.new(r0, mx1.inputs[0])
    nt.links.new(r1, mx1.inputs[1])
    mx2 = nt.nodes.new("ShaderNodeMath")
    mx2.operation = "MAXIMUM"
    nt.links.new(mx1.outputs["Value"], mx2.inputs[0])
    nt.links.new(r2, mx2.inputs[1])
    mx3 = nt.nodes.new("ShaderNodeMath")
    mx3.operation = "MAXIMUM"
    nt.links.new(mx2.outputs["Value"], mx3.inputs[0])
    nt.links.new(mul_rr.outputs["Value"], mx3.inputs[1])
    mx4 = nt.nodes.new("ShaderNodeMath")
    mx4.operation = "MAXIMUM"
    nt.links.new(mx3.outputs["Value"], mx4.inputs[0])
    nt.links.new(web_line.outputs["Result"], mx4.inputs[1])

    # ------------------------------------------------------------------
    # 3. NOISE-THRESHOLDED VORONOI SPARKLE GLINTS ALONG SUN PATH!
    # ------------------------------------------------------------------
    vor_sp = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_sp.feature = "F1"
    vor_sp.inputs["Scale"].default_value = 1.45 if not is_dusk else 1.25
    nt.links.new(geom.outputs["Position"], vor_sp.inputs["Vector"])

    # Sparkle dot peak = 1 at cell center
    sp_peak = nt.nodes.new("ShaderNodeMapRange")
    sp_peak.interpolation_type = "SMOOTHSTEP"
    sp_peak.inputs["From Min"].default_value = 0.0
    sp_peak.inputs["From Max"].default_value = 0.24
    sp_peak.inputs["To Min"].default_value = 1.0
    sp_peak.inputs["To Max"].default_value = 0.0
    nt.links.new(vor_sp.outputs["Distance"], sp_peak.inputs["Value"])

    # Align sparkles to sun reflection half-vector H = normalize(V + L)
    # In Cycles, Geometry.Incoming points FROM surface TO camera (= V)!
    sun_vec = nt.nodes.new("ShaderNodeCombineXYZ")
    sun_vec.inputs["X"].default_value = float(sun_dir_bl.x)
    sun_vec.inputs["Y"].default_value = float(sun_dir_bl.y)
    sun_vec.inputs["Z"].default_value = float(sun_dir_bl.z)

    # Horizontal corridor dot(-V_xy, sun_xy) for blazing dusk sunset glint highway!
    neg_v = nt.nodes.new("ShaderNodeVectorMath")
    neg_v.operation = "SCALE"
    neg_v.inputs["Scale"].default_value = -1.0
    nt.links.new(geom.outputs["Incoming"], neg_v.inputs[0])

    sep_v = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(neg_v.outputs["Vector"], sep_v.inputs["Vector"])
    v_xy = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep_v.outputs["X"], v_xy.inputs["X"])
    nt.links.new(sep_v.outputs["Y"], v_xy.inputs["Y"])
    v_xy_norm = nt.nodes.new("ShaderNodeVectorMath")
    v_xy_norm.operation = "NORMALIZE"
    nt.links.new(v_xy.outputs["Vector"], v_xy_norm.inputs[0])

    s_xy = nt.nodes.new("ShaderNodeCombineXYZ")
    s_xy.inputs["X"].default_value = float(sun_dir_bl.x)
    s_xy.inputs["Y"].default_value = float(sun_dir_bl.y)
    s_xy_norm = nt.nodes.new("ShaderNodeVectorMath")
    s_xy_norm.operation = "NORMALIZE"
    nt.links.new(s_xy.outputs["Vector"], s_xy_norm.inputs[0])

    corridor_dot = nt.nodes.new("ShaderNodeVectorMath")
    corridor_dot.operation = "DOT_PRODUCT"
    nt.links.new(v_xy_norm.outputs["Vector"], corridor_dot.inputs[0])
    nt.links.new(s_xy_norm.outputs["Vector"], corridor_dot.inputs[1])

    corr_clamp = nt.nodes.new("ShaderNodeClamp")
    nt.links.new(corridor_dot.outputs["Value"], corr_clamp.inputs["Value"])

    corr_pow = nt.nodes.new("ShaderNodeMath")
    corr_pow.operation = "POWER"
    corr_pow.inputs[1].default_value = 14.0 if is_dusk else 4.0
    nt.links.new(corr_clamp.outputs["Result"], corr_pow.inputs[0])

    # Noise-thresholded sparkle gate
    sp_score = nt.nodes.new("ShaderNodeMath")
    sp_score.operation = "MULTIPLY"
    nt.links.new(sp_peak.outputs["Result"], sp_score.inputs[0])

    corr_bias = nt.nodes.new("ShaderNodeMath")
    corr_bias.operation = "ADD"
    corr_bias.inputs[1].default_value = 0.12 if is_dusk else 0.42
    nt.links.new(corr_pow.outputs["Value"], corr_bias.inputs[0])
    nt.links.new(corr_bias.outputs["Value"], sp_score.inputs[1])

    sp_thresh = nt.nodes.new("ShaderNodeMapRange")
    sp_thresh.interpolation_type = "SMOOTHSTEP"
    sp_thresh.inputs["From Min"].default_value = 0.56 if is_dusk else 0.72
    sp_thresh.inputs["From Max"].default_value = 0.66 if is_dusk else 0.80
    nt.links.new(sp_score.outputs["Value"], sp_thresh.inputs["Value"])

    # Sparkle emission color (warm golden-amber in dusk, crisp diamond-white in noon)
    sp_emit = nt.nodes.new("ShaderNodeEmission")
    sp_emit.inputs["Color"].default_value = (1.0, 0.72, 0.28, 1.0) if is_dusk else (1.0, 0.99, 0.94, 1.0)
    sp_emit.inputs["Strength"].default_value = 6.5 if is_dusk else 2.6

    # Cartoon line shader
    line_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    line_bsdf.inputs["Base Color"].default_value = (0.96, 0.99, 1.0, 1.0) if not is_dusk else (1.0, 0.84, 0.68, 1.0)
    line_bsdf.inputs["Roughness"].default_value = 0.55

    # Mix stylized water + cartoon lines
    mix_lines = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mx4.outputs["Value"], mix_lines.inputs["Fac"])
    nt.links.new(sty_bsdf.outputs["BSDF"], mix_lines.inputs[1])
    nt.links.new(line_bsdf.outputs["BSDF"], mix_lines.inputs[2])

    # Mix sparkles on top
    mix_sp = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(sp_thresh.outputs["Result"], mix_sp.inputs["Fac"])
    nt.links.new(mix_lines.outputs["Shader"], mix_sp.inputs[1])
    nt.links.new(sp_emit.outputs["Emission"], mix_sp.inputs[2])

    # ------------------------------------------------------------------
    # 4. TRANSLUCENT SHALLOW BAND 1 (See sunlit sand within 5-10m!) + SEAMLESS HORIZON FADE
    # ------------------------------------------------------------------
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")

    # Shallow translucency: alpha ramps smoothly 0.0 -> 0.98 across depth 0.0 .. 1.05m
    # So within 5-10m nearshore (depth 0.2..0.55m), real seabed sand is vividly visible!
    shallow_alpha = nt.nodes.new("ShaderNodeMapRange")
    shallow_alpha.interpolation_type = "SMOOTHSTEP"
    shallow_alpha.inputs["From Min"].default_value = 0.02
    shallow_alpha.inputs["From Max"].default_value = 1.15
    shallow_alpha.inputs["To Min"].default_value = 0.14
    shallow_alpha.inputs["To Max"].default_value = 0.98
    nt.links.new(attr_depth.outputs["Fac"], shallow_alpha.inputs["Value"])

    # Keep cartoon shoreline ribbons opaque even in shallow water!
    alpha_with_lines = nt.nodes.new("ShaderNodeMath")
    alpha_with_lines.operation = "MAXIMUM"
    nt.links.new(shallow_alpha.outputs["Result"], alpha_with_lines.inputs[0])
    nt.links.new(mx4.outputs["Value"], alpha_with_lines.inputs[1])

    # Shore edge feathering (sdf < 0 -> transparent)
    shore_mask = nt.nodes.new("ShaderNodeMapRange")
    shore_mask.interpolation_type = "SMOOTHSTEP"
    shore_mask.inputs["From Min"].default_value = -0.22
    shore_mask.inputs["From Max"].default_value = 0.18
    nt.links.new(attr_sdf.outputs["Fac"], shore_mask.inputs["Value"])

    op1 = nt.nodes.new("ShaderNodeMath")
    op1.operation = "MULTIPLY"
    nt.links.new(alpha_with_lines.outputs["Value"], op1.inputs[0])
    nt.links.new(shore_mask.outputs["Result"], op1.inputs[1])

    mix_water = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(op1.outputs["Value"], mix_water.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_water.inputs[1])
    nt.links.new(mix_sp.outputs["Shader"], mix_water.inputs[2])

    # Seamless atmospheric horizon mist (zero hard sea-sky line, zero seabed peek!)
    mist_emit = nt.nodes.new("ShaderNodeEmission")
    mist_emit.inputs["Color"].default_value = (0.74, 0.56, 0.44, 1.0) if is_dusk else (0.58, 0.72, 0.84, 1.0)
    mist_emit.inputs["Strength"].default_value = 0.85 if is_dusk else 0.92

    horiz_fade = nt.nodes.new("ShaderNodeMapRange")
    horiz_fade.interpolation_type = "SMOOTHSTEP"
    horiz_fade.inputs["From Min"].default_value = 1150.0
    horiz_fade.inputs["From Max"].default_value = 3900.0
    horiz_fade.inputs["To Min"].default_value = 0.0
    horiz_fade.inputs["To Max"].default_value = 0.88
    nt.links.new(cam_data.outputs["View Z Depth"], horiz_fade.inputs["Value"])

    mix_final = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(horiz_fade.outputs["Result"], mix_final.inputs["Fac"])
    nt.links.new(mix_water.outputs["Shader"], mix_final.inputs[1])
    nt.links.new(mist_emit.outputs["Emission"], mix_final.inputs[2])
    nt.links.new(mix_final.outputs["Shader"], out.inputs["Surface"])

    return mat


def main():
    c_common.render_experiment_c_variant("C3", create_c3_stylized_water, caustics_strength=0.0, stylized=True)


if __name__ == "__main__":
    main()
