#!/usr/bin/env python3
"""
Procedural PBR texture generator for Experiment B (runs inside Blender's bundled Python with numpy).
Generates all high-resolution textures into art-lab/experiments/B/assets/textures/:
  - palm_frond_{albedo,normal,roughness}.png (left: lush green pinnate frond, right: withered dead frond)
  - palm_trunk_{albedo,normal,roughness}.png (horizontal leaf-scar rings + municipal lower whitewash)
  - sidewalk_paver_{albedo,normal,roughness}.png (granite slab joints + tactile yellow blind path)
  - road_decal_{markings,patch,manhole,manhole_normal,sand_drift}.png (B1 lived-in decals)
  - b2_road_baked_{albedo,roughness}.png (B2 baked 3-lane carriageway)
  - b2_litter_{albedo,normal}.png, b2_roots_{albedo,normal}.png, b2_splat_weights.png (B2 splat shader)
  - b3_shadow_cookie.png (B3 stylized dappled tropical canopy cookie)
"""
import json
import math
from pathlib import Path

import bpy
import numpy as np

EXP_B_DIR = Path(__file__).resolve().parent
ASSETS_DIR = EXP_B_DIR / "assets"
TEX_DIR = ASSETS_DIR / "textures"


def save_rgba_png(path: Path, rgba_float_hw4: np.ndarray, is_srgb: bool = True):
    """Write an HxWx4 float32 [0..1] array (top-to-bottom row 0=top) to PNG via Blender image API."""
    h, w, c = rgba_float_hw4.shape
    assert c == 4
    # Flip vertically because Blender image pixels start at bottom-left
    flipped = np.flipud(np.clip(rgba_float_hw4, 0.0, 1.0)).astype(np.float32)
    img = bpy.data.images.new(name=path.stem, width=w, height=h, alpha=True, float_buffer=False)
    img.colorspace_settings.name = "sRGB" if is_srgb else "Non-Color"
    img.pixels.foreach_set(flipped.ravel())
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    print(f"[gen_textures] Saved {path.name} ({w}x{h})")


def hash_noise_2d(x: np.ndarray, y: np.ndarray, seed: int = 0) -> np.ndarray:
    """Fast smooth value noise in [0, 1] using numpy."""
    xi = np.floor(x).astype(np.int64)
    yi = np.floor(y).astype(np.int64)
    xf = x - xi
    yf = y - yi
    u = xf * xf * (3.0 - 2.0 * xf)
    v = yf * yf * (3.0 - 2.0 * yf)

    def h(ix, iy):
        n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFFFF) / float(0xFFFFFF)

    n00 = h(xi, yi)
    n10 = h(xi + 1, yi)
    n01 = h(xi, yi + 1)
    n11 = h(xi + 1, yi + 1)
    nx0 = n00 * (1.0 - u) + n10 * u
    nx1 = n01 * (1.0 - u) + n11 * u
    return nx0 * (1.0 - v) + nx1 * v


def fbm_tileable(h: int, w: int, freq_x: int, freq_y: int, octaves: int = 4, seed: int = 1) -> np.ndarray:
    """Tileable periodic fBm noise in [0, 1]."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = xx / w
    v = yy / h
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.5
    norm = 0.0
    for o in range(octaves):
        fx = freq_x * (1 << o)
        fy = freq_y * (1 << o)
        # Periodic grid interpolation
        gx = u * fx
        gy = v * fy
        xi = np.floor(gx).astype(np.int64) % fx
        yi = np.floor(gy).astype(np.int64) % fy
        x1 = (xi + 1) % fx
        y1 = (yi + 1) % fy
        xf = gx - np.floor(gx)
        yf = gy - np.floor(gy)
        sx = xf * xf * (3.0 - 2.0 * xf)
        sy = yf * yf * (3.0 - 2.0 * yf)

        def hv(ix, iy):
            n = (ix * 374761393 + iy * 668265263 + (seed + o * 97) * 1442695041) & 0xFFFFFFFF
            n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
            return ((n ^ (n >> 16)) & 0xFFFFFF) / float(0xFFFFFF)

        n00 = hv(xi, yi)
        n10 = hv(x1, yi)
        n01 = hv(xi, y1)
        n11 = hv(x1, y1)
        val = (n00 * (1 - sx) + n10 * sx) * (1 - sy) + (n01 * (1 - sx) + n11 * sx) * sy
        acc += val * amp
        norm += amp
        amp *= 0.5
    return acc / max(1e-6, norm)


def height_to_normal(height: np.ndarray, strength: float = 2.0) -> np.ndarray:
    """Convert HxW height field [0..1] to OpenGL-convention tangent-space normal RGBA [0..1]."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    # Note: row 0 is top -> +dy is downward (-Y in OpenGL UV), so ny = +dy
    nx = -dx
    ny = dy
    nz = np.ones_like(height)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgba = np.zeros((*height.shape, 4), dtype=np.float32)
    rgba[..., 0] = nx * inv_len * 0.5 + 0.5
    rgba[..., 1] = ny * inv_len * 0.5 + 0.5
    rgba[..., 2] = nz * inv_len * 0.5 + 0.5
    rgba[..., 3] = 1.0
    return rgba


def generate_palm_frond_atlas():
    """
    1024x1024 realistic Cocos nucifera pinnate frond atlas:
      - Left half [0..512): healthy tropical deep-emerald pinnate frond (56 pairs of sharp drooping leaflets)
      - Right half [512..1024): withered/dry golden-brown dead frond (broken & curled leaflets)
    """
    H, W = 1024, 1024
    albedo = np.zeros((H, W, 4), dtype=np.float32)
    height = np.zeros((H, W), dtype=np.float32)
    rough = np.full((H, W, 4), 0.5, dtype=np.float32)
    rough[..., 3] = 1.0

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # v goes 0 (base/stem at bottom row H-1) -> 1 (tip at top row 0)
    v = 1.0 - yy / (H - 1)

    for half_idx, is_dead in enumerate([False, True]):
        x0 = half_idx * 512
        x1 = x0 + 512
        # Local u in [-1, 1] across the half-width
        u = ((xx[:, x0:x1] - x0) / 511.0) * 2.0 - 1.0
        vv = v[:, x0:x1]

        # Subtle organic bend of rachis
        bend = 0.025 * np.sin(vv * math.pi * 1.4) * (1.0 if not is_dead else -1.8)
        u_rel = u - bend
        au = np.abs(u_rel)

        # Rachis (central stem): thick near base, tapers smoothly to tip
        rachis_w = (0.048 * (1.0 - 0.85 * vv) ** 1.2) * (1.0 if not is_dead else 0.92)
        rachis_mask = np.clip((rachis_w - au) * 140.0, 0.0, 1.0) * np.clip((0.985 - vv) * 80.0, 0.0, 1.0)

        # Frond silhouette envelope (narrow petiole base, broad middle, graceful pointed tip)
        env = np.maximum(0.0, np.sin(np.clip((vv - 0.04) / 0.94, 0.0, 1.0) * math.pi)) ** 0.58
        env *= np.clip((vv - 0.04) * 18.0, 0.0, 1.0)
        max_span = 0.95 * env

        # Pinnate leaflets: ~58 sharp distinct narrow pinnae per side!
        # Map (u_rel, vv) into slanted leaflet coordinate along angle sweeping toward tip and slightly curving down
        side = np.where(u_rel >= 0.0, 1.0, -1.0)
        # Leaflets emerge at ~48 deg near base, ~28 deg near tip, with gentle downward droop along length
        sweep = 0.28 + 0.14 * vv
        droop = 0.13 * (au ** 1.75) * (1.35 if is_dead else 1.0)
        v_origin = vv - sweep * au + droop

        # Frequency: 58 pairs along the frond length
        n_pairs = 58.0
        phase = v_origin * n_pairs
        idx_leaf = np.floor(phase)
        frac = phase - idx_leaf  # [0, 1) within each leaflet pitch

        # Per-leaflet deterministic variation (length, slight jitter, missing/broken on dead fronds)
        h1 = np.sin(idx_leaf * 12.9898 + (side + 2.0) * 78.233 + (19.0 if is_dead else 3.0)) * 43758.5453
        r1 = h1 - np.floor(h1)
        h2 = np.sin(idx_leaf * 41.13 + (side + 5.0) * 17.71 + (7.0 if is_dead else 1.0)) * 29143.13
        r2 = h2 - np.floor(h2)

        leaf_len_scale = (0.86 + 0.20 * r1) if not is_dead else (0.45 + 0.55 * r1)
        # On dead frond, ~22% of leaflets are broken/short
        if is_dead:
            leaf_len_scale = np.where(r2 < 0.24, leaf_len_scale * 0.35, leaf_len_scale)

        local_span = max_span * leaf_len_scale
        t_along = np.clip(au / np.maximum(0.02, local_span), 0.0, 1.2)

        # Each leaflet is a crisp tapered lance: widest near 25% of length, sharp tip at t_along=1
        # Width occupies ~0.52 of pitch at base -> 0.0 at tip, leaving crisp sky gaps between pinnae!
        center_offset = 0.5 + (r2 - 0.5) * (0.12 if not is_dead else 0.22)
        half_w = (0.45 if not is_dead else 0.36) * np.sin(np.clip(t_along, 0.0, 1.0) * math.pi * 0.85 + 0.15) * (1.0 - t_along ** 2.1)
        half_w = np.maximum(0.0, half_w)
        dist_from_center = np.abs(frac - center_offset)

        leaflet_mask = np.clip((half_w - dist_from_center) * 38.0, 0.0, 1.0)
        leaflet_mask *= (t_along < 1.0).astype(np.float32) * (v_origin > 0.05).astype(np.float32) * (v_origin < 0.96).astype(np.float32)

        alpha = np.clip(np.maximum(rachis_mask, leaflet_mask), 0.0, 1.0)

        # Fine striation noise along leaflets
        fine = hash_noise_2d(au * 40.0, vv * 60.0, seed=11 if not is_dead else 29)
        midrib_line = np.exp(-((dist_from_center / np.maximum(0.02, half_w + 1e-4)) ** 2) * 18.0)

        if not is_dead:
            # Tropical coconut frond: rich deep emerald green, warm sunlit yellow-green rachis & tips
            base_r = 0.075 + 0.068 * t_along + 0.032 * fine + 0.048 * midrib_line
            base_g = 0.235 + 0.115 * t_along + 0.045 * fine + 0.070 * midrib_line
            base_b = 0.045 + 0.018 * (1.0 - t_along) + 0.014 * fine
            # Slight sun-scorched golden tip on 15% of outer leaflets
            tip_gold = np.clip((t_along - 0.78) * 4.0, 0.0, 1.0) * (r1 > 0.68)
            base_r += 0.18 * tip_gold
            base_g += 0.08 * tip_gold
            # Rachis color: yellowish olive-green
            rr, rg, rb = 0.28 + 0.08 * vv, 0.36 + 0.06 * vv, 0.11
            r_ch = base_r * (1.0 - rachis_mask) + rr * rachis_mask
            g_ch = base_g * (1.0 - rachis_mask) + rg * rachis_mask
            b_ch = base_b * (1.0 - rachis_mask) + rb * rachis_mask
            rough_val = 0.42 + 0.12 * fine + 0.10 * tip_gold
        else:
            # Withered dry brown / straw coconut frond
            base_r = 0.34 + 0.14 * r1 + 0.08 * fine - 0.06 * t_along
            base_g = 0.24 + 0.09 * r1 + 0.05 * fine - 0.07 * t_along
            base_b = 0.10 + 0.04 * r1 + 0.02 * fine
            rr, rg, rb = 0.28, 0.20, 0.11
            r_ch = base_r * (1.0 - rachis_mask) + rr * rachis_mask
            g_ch = base_g * (1.0 - rachis_mask) + rg * rachis_mask
            b_ch = base_b * (1.0 - rachis_mask) + rb * rachis_mask
            rough_val = 0.78 + 0.14 * fine

        # Bleed RGB outward slightly into transparent area to avoid black alpha-test halos
        albedo[:, x0:x1, 0] = r_ch
        albedo[:, x0:x1, 1] = g_ch
        albedo[:, x0:x1, 2] = b_ch
        albedo[:, x0:x1, 3] = alpha

        # Height for normal map: convex rachis + V-ridged leaflets
        h_leaf = (1.0 - np.clip(dist_from_center / np.maximum(0.03, half_w + 1e-4), 0.0, 1.0)) * 0.45 * leaflet_mask
        h_rachis = np.sqrt(np.clip(1.0 - (au / np.maximum(0.005, rachis_w)) ** 2, 0.0, 1.0)) * 0.95 * rachis_mask
        height[:, x0:x1] = np.maximum(h_leaf, h_rachis)

        rough[:, x0:x1, 0] = rough_val
        rough[:, x0:x1, 1] = rough_val
        rough[:, x0:x1, 2] = rough_val

    normal = height_to_normal(height, strength=3.2)
    save_rgba_png(TEX_DIR / "palm_frond_albedo.png", albedo, is_srgb=True)
    save_rgba_png(TEX_DIR / "palm_frond_normal.png", normal, is_srgb=False)
    save_rgba_png(TEX_DIR / "palm_frond_roughness.png", rough, is_srgb=False)


def generate_palm_trunk_textures():
    """
    512x1024 coconut palm trunk PBR:
      - Horizontal leaf-scar rings along trunk height
      - Fibrous vertical fissures
      - Authentic Sanya municipal lime whitewash on lower 15% of trunk (sanya_bay_02.jpg)
    """
    H, W = 1024, 512
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xx / W
    v = 1.0 - yy / (H - 1)  # 0 at root base -> 1 at crownshaft

    n_macro = fbm_tileable(H, W, 4, 8, octaves=4, seed=31)
    n_fibers = fbm_tileable(H, W, 24, 4, octaves=3, seed=47)
    n_fine = fbm_tileable(H, W, 32, 32, octaves=3, seed=61)

    # Leaf scar rings: ~46 rings over a 11m trunk (spacing ~0.24m), wavy around circumference
    ring_phase = v * 46.0 + (n_macro - 0.5) * 0.55 + 0.15 * np.sin(u * math.tau * 2.0)
    ring_frac = ring_phase - np.floor(ring_phase)
    # Sharp dark groove at bottom of each scar, slightly bulging ridge above it
    ring_ridge = np.sin(ring_frac * math.pi) ** 0.6
    ring_groove = np.exp(-((ring_frac - 0.12) / 0.08) ** 2)

    height = 0.52 * ring_ridge - 0.35 * ring_groove + 0.22 * n_fibers + 0.10 * n_fine

    # Base coconut trunk color: warm weathered grey-brown (darker in grooves, lighter weathered ridges)
    r = 0.25 + 0.13 * ring_ridge - 0.11 * ring_groove + 0.06 * n_macro + 0.04 * n_fibers
    g = 0.21 + 0.11 * ring_ridge - 0.09 * ring_groove + 0.05 * n_macro + 0.03 * n_fibers
    b = 0.17 + 0.09 * ring_ridge - 0.07 * ring_groove + 0.04 * n_macro + 0.02 * n_fibers

    # Subtle coastal lichen/salt weathering mid-trunk
    salt = np.clip((n_macro - 0.62) * 2.5, 0.0, 1.0) * 0.08
    r += salt * 1.1
    g += salt * 1.05
    b += salt * 0.95

    # Municipal whitewash on bottom 14% (~1.2m on 9-12m palm), ragged brush top & dirty soil splash at very bottom
    wash_top = 0.145 + (n_macro - 0.5) * 0.022
    wash_mask = np.clip((wash_top - v) * 90.0, 0.0, 1.0)
    # Peeling/flaking reveals grooves underneath
    peel = np.clip(1.0 - ring_groove * 0.38 - (n_fine > 0.72) * 0.25, 0.45, 1.0)
    wash_mask *= peel
    # Slight soil splash near v < 0.025
    dirt_base = np.clip((0.028 - v) * 45.0, 0.0, 1.0) * (0.4 + 0.6 * n_fine)

    wr, wg, wb = 0.84 - 0.22 * dirt_base, 0.82 - 0.24 * dirt_base, 0.77 - 0.28 * dirt_base
    r = r * (1.0 - wash_mask) + wr * wash_mask
    g = g * (1.0 - wash_mask) + wg * wash_mask
    b = b * (1.0 - wash_mask) + wb * wash_mask

    albedo = np.stack([r, g, b, np.ones_like(r)], axis=-1)
    normal = height_to_normal(height, strength=4.2)
    rough_v = np.clip(0.84 - 0.08 * wash_mask + 0.10 * ring_groove - 0.06 * n_fibers, 0.55, 0.96)
    rough = np.stack([rough_v, rough_v, rough_v, np.ones_like(rough_v)], axis=-1)

    save_rgba_png(TEX_DIR / "palm_trunk_albedo.png", albedo, is_srgb=True)
    save_rgba_png(TEX_DIR / "palm_trunk_normal.png", normal, is_srgb=False)
    save_rgba_png(TEX_DIR / "palm_trunk_roughness.png", rough, is_srgb=False)


def generate_sidewalk_paver_textures():
    """
    1024x512 4m-wide Sanya Bay sidewalk texture (u across 4m width, v along 4m length):
      - Warm sandstone/granite 0.5m x 0.5m large pavers with subtle per-tile tone variation & joints
      - Crisp tactile blind path (盲道) strip at u in [0.46, 0.61] (0.6m wide) with 4 raised guide ribs
    """
    H, W = 512, 1024  # W = across 4m sidewalk (u), H = along 4m (v)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xx / W  # 0 = road curb edge, 1 = grove edge
    v = yy / H

    grain = fbm_tileable(H, W, 24, 12, octaves=4, seed=73)
    stain = fbm_tileable(H, W, 4, 4, octaves=3, seed=89)

    # 8 tiles across 4m (0.5m each), 8 tiles along 4m
    tx = u * 8.0
    ty = v * 8.0
    ix = np.floor(tx).astype(np.int64)
    iy = np.floor(ty).astype(np.int64)
    fx = tx - ix
    fy = ty - iy

    # Per-tile subtle warm variation
    tile_h = ((ix * 73856093 ^ iy * 19349663) & 0xFFFF) / 65535.0
    # Tile joint grooves
    joint = (np.minimum(fx, 1.0 - fx) < 0.022) | (np.minimum(fy, 1.0 - fy) < 0.022)
    joint_f = joint.astype(np.float32)

    # Warm cream/sandy granite pavers matching sanya_bay_02.jpg
    r = 0.62 + 0.07 * tile_h + 0.05 * grain - 0.06 * stain
    g = 0.55 + 0.06 * tile_h + 0.04 * grain - 0.06 * stain
    b = 0.44 + 0.05 * tile_h + 0.03 * grain - 0.05 * stain

    # Tactile blind path strip at u in [0.46, 0.61] (0.6m wide)
    in_blind = (u >= 0.46) & (u <= 0.61)
    u_b = (u - 0.46) / 0.15
    # 5 parallel longitudinal raised guide bars
    bar_wave = np.sin(u_b * math.pi * 10.0)
    bar_ridge = np.clip(bar_wave * 1.4, 0.0, 1.0) * in_blind
    # Transverse tile seams every 0.33m along blind strip
    blind_seam = (np.abs((v * 12.0) % 1.0 - 0.5) > 0.47) & in_blind

    # Warm ochre-buff granite blind path color
    br = 0.72 + 0.05 * bar_ridge + 0.03 * grain
    bg = 0.61 + 0.04 * bar_ridge + 0.03 * grain
    bb = 0.37 + 0.03 * bar_ridge + 0.02 * grain

    r = np.where(in_blind, br, r)
    g = np.where(in_blind, bg, g)
    b = np.where(in_blind, bb, b)

    # Darken joints
    seam_all = np.where(in_blind, blind_seam.astype(np.float32), joint_f)
    r *= (1.0 - 0.35 * seam_all)
    g *= (1.0 - 0.35 * seam_all)
    b *= (1.0 - 0.35 * seam_all)

    height = 0.5 + 0.10 * grain - 0.32 * seam_all + 0.38 * bar_ridge
    albedo = np.stack([r, g, b, np.ones_like(r)], axis=-1)
    normal = height_to_normal(height, strength=3.5)
    rough_v = np.clip(0.76 - 0.08 * grain + 0.14 * seam_all, 0.55, 0.95)
    rough = np.stack([rough_v, rough_v, rough_v, np.ones_like(rough_v)], axis=-1)

    save_rgba_png(TEX_DIR / "sidewalk_paver_albedo.png", albedo, is_srgb=True)
    save_rgba_png(TEX_DIR / "sidewalk_paver_normal.png", normal, is_srgb=False)
    save_rgba_png(TEX_DIR / "sidewalk_paver_roughness.png", rough, is_srgb=False)


def generate_b1_decals():
    """Generate B1 lived-in road decals: worn lane markings, asphalt repair patch, manhole, sand drift."""
    # 1. Worn lane markings decal strip (1024x1024 RGBA) covering 10.5m width x 24m length
    H, W = 1024, 1024
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xx / W  # 0..1 across 10.5m (3 lanes of 3.5m)
    v = yy / H  # 0..1 along 24m

    wear = fbm_tileable(H, W, 16, 16, octaves=4, seed=101)
    scuff = fbm_tileable(H, W, 6, 32, octaves=3, seed=107)

    alpha = np.zeros((H, W), dtype=np.float32)
    col_r = np.full((H, W), 0.90, dtype=np.float32)
    col_g = np.full((H, W), 0.89, dtype=np.float32)
    col_b = np.full((H, W), 0.84, dtype=np.float32)

    # Inner median yellow edge line (u ~ 0.025)
    m_yellow = (np.abs(u - 0.024) < 0.010)
    col_r = np.where(m_yellow, 0.92, col_r)
    col_g = np.where(m_yellow, 0.68, col_g)
    col_b = np.where(m_yellow, 0.14, col_b)
    alpha = np.maximum(alpha, m_yellow.astype(np.float32))

    # Outer curb white solid line (u ~ 0.972)
    m_edge = (np.abs(u - 0.972) < 0.009)
    alpha = np.maximum(alpha, m_edge.astype(np.float32))

    # 2 dashed lane dividers at u = 1/3 and u = 2/3 (6m paint, 6m gap -> 2 dashes per 24m)
    dash_v = ((v * 2.0) % 1.0) < 0.45
    m_dash1 = (np.abs(u - 0.333) < 0.0085) & dash_v
    m_dash2 = (np.abs(u - 0.667) < 0.0085) & dash_v
    alpha = np.maximum(alpha, (m_dash1 | m_dash2).astype(np.float32))

    # Forward directional lane arrow in center lane pointing along +s (note: row 0 = top -> v=0 is top = +s ahead!)
    au_c = np.abs(u - 0.50)
    arrow_shaft = (au_c < 0.014) & (v >= 0.30) & (v <= 0.46)
    arrow_head = (v >= 0.22) & (v < 0.30) & (au_c < 0.058 * ((v - 0.22) / 0.08))
    alpha = np.maximum(alpha, (arrow_shaft | arrow_head).astype(np.float32) * 0.92)

    # Realistic tire wear & chipped paint edges
    paint_keep = np.clip((wear * 0.75 + scuff * 0.45 - 0.24) * 3.2, 0.0, 1.0)
    alpha *= paint_keep

    # Subtle dark tire-track streaks in lane centers (u = 0.16, 0.50, 0.83)
    tire = (
        np.exp(-((u - 0.11) / 0.032) ** 2) + np.exp(-((u - 0.22) / 0.032) ** 2) +
        np.exp(-((u - 0.44) / 0.032) ** 2) + np.exp(-((u - 0.56) / 0.032) ** 2) +
        np.exp(-((u - 0.77) / 0.032) ** 2) + np.exp(-((u - 0.89) / 0.032) ** 2)
    )
    tire_a = np.clip(tire * 0.24 * (0.6 + 0.5 * scuff), 0.0, 0.32)
    is_tire = (alpha < 0.05) & (tire_a > 0.02)
    col_r = np.where(is_tire, 0.09, col_r)
    col_g = np.where(is_tire, 0.09, col_g)
    col_b = np.where(is_tire, 0.095, col_b)
    alpha = np.where(is_tire, tire_a, alpha)

    save_rgba_png(TEX_DIR / "road_decal_markings.png", np.stack([col_r, col_g, col_b, alpha], axis=-1), is_srgb=True)

    # 2. Asphalt repair patch decal (512x512 RGBA) with dark tar seam outline
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    ux = (xx / S) * 2.0 - 1.0
    uy = (yy / S) * 2.0 - 1.0
    n_p = fbm_tileable(S, S, 8, 8, octaves=4, seed=113)
    n_g = fbm_tileable(S, S, 32, 32, octaves=3, seed=119)
    # Slightly irregular rounded rectangle
    d_box = np.maximum(np.abs(ux) - 0.74, np.abs(uy) - 0.74) + (n_p - 0.5) * 0.14
    in_patch = np.clip((-d_box) * 24.0, 0.0, 1.0)
    tar_seam = np.exp(-((d_box + 0.02) / 0.035) ** 2)
    pr = 0.11 + 0.05 * n_g - 0.07 * tar_seam
    pg = 0.115 + 0.05 * n_g - 0.07 * tar_seam
    pb = 0.125 + 0.05 * n_g - 0.07 * tar_seam
    pa = np.clip(np.maximum(in_patch * 0.88, tar_seam * 0.92), 0.0, 1.0)
    save_rgba_png(TEX_DIR / "road_decal_patch.png", np.stack([pr, pg, pb, pa], axis=-1), is_srgb=True)

    # 3. Cast-iron municipal manhole cover (512x512 RGBA + normal)
    r_rad = np.sqrt(ux * ux + uy * uy)
    ang = np.arctan2(uy, ux)
    in_disk = np.clip((0.88 - r_rad) * 32.0, 0.0, 1.0)
    outer_ring = (r_rad > 0.76) & (r_rad <= 0.88)
    inner_lid = r_rad <= 0.76
    # Waffle/radial tread pattern on iron lid
    tread = ((np.sin(r_rad * 42.0) > 0.15) & (np.sin(ang * 16.0) > 0.0) & (r_rad > 0.18) & inner_lid).astype(np.float32)
    center_ring = ((np.abs(r_rad - 0.18) < 0.025) | (np.abs(r_rad - 0.74) < 0.025)).astype(np.float32)
    mh_h = 0.4 + 0.25 * tread + 0.30 * center_ring + 0.08 * n_g
    # Weathered cast iron with slight coastal rust
    rust = np.clip((n_p - 0.52) * 2.4, 0.0, 1.0)
    mr = np.where(outer_ring, 0.42 + 0.08 * n_g, 0.18 + 0.14 * rust + 0.05 * tread)
    mg = np.where(outer_ring, 0.41 + 0.08 * n_g, 0.17 + 0.07 * rust + 0.05 * tread)
    mb = np.where(outer_ring, 0.39 + 0.08 * n_g, 0.16 + 0.03 * rust + 0.05 * tread)
    save_rgba_png(TEX_DIR / "road_decal_manhole.png", np.stack([mr, mg, mb, in_disk], axis=-1), is_srgb=True)
    save_rgba_png(TEX_DIR / "road_decal_manhole_normal.png", height_to_normal(mh_h, strength=4.0), is_srgb=False)

    # 4. Wind-blown coastal sand encroachment drift decal (512x512 RGBA)
    n_s = fbm_tileable(S, S, 6, 6, octaves=4, seed=131)
    ripple = 0.5 + 0.5 * np.sin((ux * 14.0 + uy * 4.0) + n_s * 5.0)
    # Soft organic tongue shape fading smoothly to transparent
    d_ell = np.sqrt((ux * 0.95) ** 2 + (uy * 1.15) ** 2) + (n_s - 0.5) * 0.48
    sa = np.clip((0.78 - d_ell) * 2.2, 0.0, 1.0) ** 1.35 * 0.92
    sr = 0.76 + 0.06 * ripple + 0.04 * n_g
    sg = 0.67 + 0.05 * ripple + 0.04 * n_g
    sb = 0.50 + 0.04 * ripple + 0.03 * n_g
    save_rgba_png(TEX_DIR / "road_decal_sand_drift.png", np.stack([sr, sg, sb, sa], axis=-1), is_srgb=True)


def generate_b2_road_and_splat():
    """
    Generate B2 textures:
      - b2_road_baked_{albedo,roughness}.png (all lane markings & subtle wear baked into road texture)
      - b2_litter_{albedo,normal}.png (fallen palm fronds, dried leaves & humus)
      - b2_roots_{albedo,normal}.png (exposed roots & shaded dark palm-base soil)
      - b2_splat_weights.png (1024x512 world-space RGBA splat weights driven by layout_B2.json 468 trees!)
    """
    # 1. B2 baked 3-lane carriageway (1024x1024)
    H, W = 1024, 1024
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = xx / W
    v = yy / H
    n_agg = fbm_tileable(H, W, 32, 32, octaves=4, seed=201)
    n_mac = fbm_tileable(H, W, 4, 8, octaves=3, seed=207)

    # Base sun-bleached tropical grey asphalt
    ar = 0.20 + 0.06 * n_agg + 0.04 * n_mac
    ag = 0.205 + 0.06 * n_agg + 0.04 * n_mac
    ab = 0.215 + 0.06 * n_agg + 0.04 * n_mac
    rough = 0.78 + 0.10 * n_agg - 0.08 * n_mac

    # Subtle tire polish tracks
    tire = (
        np.exp(-((u - 0.11) / 0.035) ** 2) + np.exp(-((u - 0.22) / 0.035) ** 2) +
        np.exp(-((u - 0.44) / 0.035) ** 2) + np.exp(-((u - 0.56) / 0.035) ** 2) +
        np.exp(-((u - 0.77) / 0.035) ** 2) + np.exp(-((u - 0.89) / 0.035) ** 2)
    )
    ar -= 0.035 * tire
    ag -= 0.035 * tire
    ab -= 0.032 * tire
    rough -= 0.14 * tire

    # Edge coastal dust/sand near outer curb (u > 0.90)
    curb_sand = np.clip((u - 0.88) / 0.12, 0.0, 1.0) ** 1.6 * (0.5 + 0.5 * n_mac)
    ar = ar * (1 - curb_sand * 0.45) + 0.65 * curb_sand * 0.45
    ag = ag * (1 - curb_sand * 0.45) + 0.58 * curb_sand * 0.45
    ab = ab * (1 - curb_sand * 0.45) + 0.45 * curb_sand * 0.45

    # Baked lane markings
    dash = ((v * 2.0) % 1.0) < 0.46
    w_line = ((np.abs(u - 0.333) < 0.008) | (np.abs(u - 0.667) < 0.008)) & dash
    w_edge = np.abs(u - 0.968) < 0.009
    y_edge = np.abs(u - 0.026) < 0.010
    wear_m = np.clip(0.55 + 0.65 * n_agg, 0.35, 1.0)

    wm = (w_line | w_edge).astype(np.float32) * wear_m
    ym = y_edge.astype(np.float32) * wear_m
    ar = ar * (1 - wm) + 0.88 * wm
    ag = ag * (1 - wm) + 0.87 * wm
    ab = ab * (1 - wm) + 0.82 * wm
    ar = ar * (1 - ym) + 0.90 * ym
    ag = ag * (1 - ym) + 0.67 * ym
    ab = ab * (1 - ym) + 0.16 * ym

    save_rgba_png(TEX_DIR / "b2_road_baked_albedo.png", np.stack([ar, ag, ab, np.ones_like(ar)], axis=-1), is_srgb=True)
    rough_c = np.clip(rough, 0.35, 0.95)
    save_rgba_png(TEX_DIR / "b2_road_baked_roughness.png", np.stack([rough_c, rough_c, rough_c, np.ones_like(rough_c)], axis=-1), is_srgb=False)

    # 2. B2 Fallen palm leaf litter & twigs texture (512x512)
    S = 512
    n1 = fbm_tileable(S, S, 10, 10, octaves=4, seed=223)
    n2 = fbm_tileable(S, S, 24, 24, octaves=3, seed=229)
    # Scattered crisp dried leaflet slivers
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    slivers = np.zeros((S, S), dtype=np.float32)
    rng = np.random.default_rng(227)
    for _ in range(380):
        cx = rng.uniform(0, S)
        cy = rng.uniform(0, S)
        ang = rng.uniform(0, math.pi)
        ln = rng.uniform(18, 52)
        wd = rng.uniform(2.0, 4.5)
        dx = ((xx - cx + S * 0.5) % S) - S * 0.5
        dy = ((yy - cy + S * 0.5) % S) - S * 0.5
        rx = dx * math.cos(ang) + dy * math.sin(ang)
        ry = -dx * math.sin(ang) + dy * math.cos(ang)
        m = ((np.abs(rx) < ln * 0.5) & (np.abs(ry) < wd * 0.5 * (1.0 - (np.abs(rx) / (ln * 0.5)) ** 2))).astype(np.float32)
        slivers = np.maximum(slivers, m * rng.uniform(0.55, 1.0))

    lr = 0.22 + 0.10 * n1 + 0.22 * slivers + 0.04 * n2
    lg = 0.17 + 0.07 * n1 + 0.14 * slivers + 0.03 * n2
    lb = 0.10 + 0.04 * n1 + 0.06 * slivers + 0.02 * n2
    lh = 0.35 + 0.25 * n1 + 0.45 * slivers
    save_rgba_png(TEX_DIR / "b2_litter_albedo.png", np.stack([lr, lg, lb, np.ones_like(lr)], axis=-1), is_srgb=True)
    save_rgba_png(TEX_DIR / "b2_litter_normal.png", height_to_normal(lh, strength=4.2), is_srgb=False)

    # 3. B2 Exposed fibrous roots & shaded palm soil (512x512)
    r_ang = np.arctan2(yy - S * 0.5, xx - S * 0.5)
    root_strands = np.sin(r_ang * 18.0 + n1 * 8.0) * 0.5 + 0.5
    root_strands *= (fbm_tileable(S, S, 16, 16, octaves=3, seed=241) > 0.38)
    rr = 0.16 + 0.08 * n1 + 0.16 * root_strands
    rg = 0.13 + 0.06 * n1 + 0.11 * root_strands
    rb = 0.09 + 0.04 * n1 + 0.07 * root_strands
    rh = 0.30 + 0.22 * n1 + 0.48 * root_strands
    save_rgba_png(TEX_DIR / "b2_roots_albedo.png", np.stack([rr, rg, rb, np.ones_like(rr)], axis=-1), is_srgb=True)
    save_rgba_png(TEX_DIR / "b2_roots_normal.png", height_to_normal(rh, strength=4.5), is_srgb=False)

    # 4. B2 World-space Splat Weight Map (1024x512 RGBA) covering s in [-180, 180], u in [16, 58]
    # R=Sand, G=Patchy Grass, B=Fallen Litter, A=Roots/Dark Base Soil
    layout_b2 = json.loads((ASSETS_DIR / "layout_B2.json").read_text(encoding="utf-8"))
    SW, SH = 1024, 512  # X = s in [-180, 180], Y(top->bottom) = u in [16, 58]
    gy, gx = np.mgrid[0:SH, 0:SW].astype(np.float32)
    s_grid = -180.0 + (gx / (SW - 1)) * 360.0
    u_grid = 16.0 + (gy / (SH - 1)) * 42.0  # 16m (grove edge) -> 58m (waterline)

    n_patch = fbm_tileable(SH, SW, 18, 6, octaves=4, seed=251)
    n_patch2 = fbm_tileable(SH, SW, 40, 14, octaves=3, seed=257)

    # Base sand vs patchy coastal grass across u
    # Beach u > 35.5 is sand; inside grove u in [16, 35.5] is mottled grass + sand patches!
    beach_t = np.clip((u_grid - 33.0 + (n_patch - 0.5) * 4.5) / 4.5, 0.0, 1.0)
    sand_w = np.clip(beach_t + (1.0 - beach_t) * np.clip((n_patch - 0.48) * 1.9 + (n_patch2 - 0.5) * 0.5, 0.0, 0.72), 0.0, 1.0)
    grass_w = np.clip((1.0 - beach_t) * (1.0 - sand_w * 0.75) * (0.55 + 0.65 * n_patch2), 0.0, 1.0)
    litter_w = np.zeros((SH, SW), dtype=np.float32)
    roots_w = np.zeros((SH, SW), dtype=np.float32)

    # Stamp every B2 palm tree's litter ring & exposed root crown into the world-space splat map!
    for t in layout_b2["trees"]:
        ts = float(t["s"])
        tu = float(t["u"])
        if tu < 14.0 or tu > 40.0:
            continue
        # Only update bounding box around each tree for speed
        px0 = max(0, int(((ts - 5.5 + 180.0) / 360.0) * (SW - 1)))
        px1 = min(SW, int(((ts + 5.5 + 180.0) / 360.0) * (SW - 1)) + 1)
        py0 = max(0, int(((tu - 5.5 - 16.0) / 42.0) * (SH - 1)))
        py1 = min(SH, int(((tu + 5.5 - 16.0) / 42.0) * (SH - 1)) + 1)
        if px0 >= px1 or py0 >= py1:
            continue
        ds = s_grid[py0:py1, px0:px1] - ts
        du = u_grid[py0:py1, px0:px1] - tu
        d2 = ds * ds + du * du
        litter_w[py0:py1, px0:px1] = np.maximum(litter_w[py0:py1, px0:px1], np.exp(-d2 / (3.1 * 3.1)) * 0.92)
        roots_w[py0:py1, px0:px1] = np.maximum(roots_w[py0:py1, px0:px1], np.exp(-d2 / (1.35 * 1.35)) * 0.96)

    litter_w *= (0.55 + 0.65 * n_patch2)
    # Normalize weights so R+G+B+A = 1
    total_w = np.maximum(1e-5, sand_w + grass_w + litter_w + roots_w)
    splat_rgba = np.stack([
        sand_w / total_w,
        grass_w / total_w,
        litter_w / total_w,
        roots_w / total_w,
    ], axis=-1)
    save_rgba_png(TEX_DIR / "b2_splat_weights.png", splat_rgba, is_srgb=False)


def generate_b3_shadow_cookie():
    """
    1024x1024 tileable organic dappled tropical canopy shadow cookie (B3):
    Uses multi-octave foliage cluster noise + serrated palm frond fans for natural leafy shade dapples.
    White = full sun (1.0), Dark = cool canopy shade (0.30).
    """
    S = 1024
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    n_macro = fbm_tileable(S, S, 5, 5, octaves=4, seed=307)
    n_mid = fbm_tileable(S, S, 16, 16, octaves=4, seed=313)
    n_leaf = fbm_tileable(S, S, 48, 48, octaves=3, seed=319)

    # Organic leafy canopy clumps with crisp sunlit dappled pinholes (no geometric circles!)
    canopy = np.clip((n_macro * 0.62 + n_mid * 0.38 - 0.36) * 2.8, 0.0, 1.0)
    leaf_detail = np.clip((n_leaf - 0.36) * 3.4, 0.0, 1.0)
    shade = canopy * (0.42 + 0.58 * leaf_detail)

    # Overlay crisp pinnate palm frond fan rays (serrated palm leaf silhouettes)
    rng = np.random.default_rng(303)
    for _ in range(42):
        cx = rng.uniform(0, S)
        cy = rng.uniform(0, S)
        base_ang = rng.uniform(0, math.tau)
        ln = rng.uniform(110.0, 210.0)
        wd = rng.uniform(26.0, 46.0)
        dx = ((xx - cx + S * 0.5) % S) - S * 0.5
        dy = ((yy - cy + S * 0.5) % S) - S * 0.5
        rx = dx * math.cos(base_ang) + dy * math.sin(base_ang)
        ry = -dx * math.sin(base_ang) + dy * math.cos(base_ang)
        t = rx / ln
        in_len = (t > 0.02) & (t < 0.98)
        env = np.maximum(0.0, np.sin(np.clip(t, 0.0, 1.0) * math.pi)) ** 0.7 * wd
        # Fine curved pinnate teeth
        serrate = np.clip(np.sin(t * 72.0 - np.abs(ry) * 0.16) * 2.2 + 0.35, 0.0, 1.0)
        midrib = (np.abs(ry) < 2.2).astype(np.float32)
        frond_s = (in_len & (np.abs(ry) < env)).astype(np.float32) * np.maximum(midrib, serrate)
        shade = np.maximum(shade, frond_s * 0.82)

    # Sunlit pinholes breaking up dense canopy
    pinholes = np.clip((n_mid * 0.5 + n_leaf * 0.5 - 0.57) * 5.2, 0.0, 1.0)
    shade = np.clip(shade * (1.0 - 0.55 * pinholes), 0.0, 1.0)

    trans = 1.0 - shade * 0.66
    rgba = np.stack([trans, trans, trans, np.ones_like(trans)], axis=-1)
    save_rgba_png(TEX_DIR / "b3_shadow_cookie.png", rgba, is_srgb=False)


def main():
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    generate_palm_frond_atlas()
    generate_palm_trunk_textures()
    generate_sidewalk_paver_textures()
    generate_b1_decals()
    generate_b2_road_and_splat()
    generate_b3_shadow_cookie()
    print("[gen_textures] All Experiment B procedural textures generated successfully.")


if __name__ == "__main__":
    main()
