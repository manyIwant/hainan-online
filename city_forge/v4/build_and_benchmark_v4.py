#!/usr/bin/env python3
"""
CITY FORGE V4 — Unified 4-Experiment Build, Export, Editable .blend & Standardized 8-Panel QA Benchmark.

Builds ALL 4 independent modeling experiments (A, B, C, D) on the exact same real Sanya building
(`osm_w548104592` — 三亚解放路步行街临街商住楼 Unit A), exports LOD0/1/2 GLBs + editable `.blend`,
and renders identical-camera, identical-lighting 8-view comparison sheets (including Real Ref Photo,
Front, Oblique 3/4, Side/Back, 1.7m Eye-Level, Detail Close-Up, Pure White Clay, and True Wireframe!).
"""
import sys
import json
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import bpy
from PIL import Image, ImageDraw
from city_forge.config import BLEND_DIR, GLB_DIR, RENDERS_DIR
from city_forge.v4.materials_v4 import build_v4_building_materials
from city_forge.v4.exp_ad_precision_hybrid import build_jiefang_hero_building
from city_forge.v4.exp_b_image_recon import build_exp_b_image_recon
from city_forge.v4.exp_c_grammar_proc import build_exp_c_grammar_proc
from city_forge.pipeline.build_all import (
    clear_scene,
    get_or_make_collection,
    link_only,
    export_objects_glb,
    save_blend,
    count_tris,
)
from city_forge.pipeline.render_qa import configure_cycles, setup_tropical_world, set_camera


def count_verts(obj):
    return len(obj.data.vertices) if obj.type == "MESH" else 0


def make_wireframe_copy(src_obj, col):
    """Create a crisp dark-wireframe-over-clay duplicate for genuine topology inspection."""
    wf_obj = src_obj.copy()
    wf_obj.data = src_obj.data.copy()
    wf_obj.name = src_obj.name + "_Wireframe"
    link_only(wf_obj, col)
    wf_mat = bpy.data.materials.get("V4_WireInk")
    if wf_mat is None:
        wf_mat = bpy.data.materials.new("V4_WireInk")
        wf_mat.use_nodes = True
        wf_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.04, 0.14, 0.24, 1.0)
        wf_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    wf_obj.data.materials.clear()
    wf_obj.data.materials.append(wf_mat)
    mod = wf_obj.modifiers.new("Wire", "WIREFRAME")
    mod.thickness = 0.032
    mod.use_replace = True
    mod.offset = 0.015
    return wf_obj


def main():
    clear_scene()
    mats = build_v4_building_materials()
    out_glb_dir = GLB_DIR / "v4_experiments"
    out_glb_dir.mkdir(parents=True, exist_ok=True)
    out_ren_dir = RENDERS_DIR / "v4"
    out_ren_dir.mkdir(parents=True, exist_ok=True)

    experiments = [
        ("exp_a", "Experiment A: Precision Geometry Modeling", lambda lod: build_jiefang_hero_building(mats, mode="exp_a", lod=lod)),
        ("exp_b", "Experiment B: Image-Driven 3D Reconstruction", lambda lod: build_exp_b_image_recon(mats, lod=lod)),
        ("exp_c", "Experiment C: Reference Split-Grammar Procedural", lambda lod: build_exp_c_grammar_proc(mats, lod=lod)),
        ("exp_d", "Experiment D: AAA Game Hybrid (Trim+Atlas+Decals)", lambda lod: build_jiefang_hero_building(mats, mode="exp_d", lod=lod)),
    ]

    col_studio = get_or_make_collection("V4_StudioGround")
    col_lods = get_or_make_collection("V4_TempLODs")
    hero_objs = {}
    metrics = {}

    for key, label, builder in experiments:
        col_exp = get_or_make_collection(f"V4_{key.upper()}")
        t0 = time.perf_counter()
        o0 = builder(0)
        dt = time.perf_counter() - t0
        link_only(o0, col_exp)
        o0.location = (0, 0, 0)
        o0.asset_mark()
        export_objects_glb([o0], out_glb_dir / f"sanya_jiefang_{key}_lod0.glb")

        o1 = builder(1)
        link_only(o1, col_lods)
        t1 = count_tris(o1)
        export_objects_glb([o1], out_glb_dir / f"sanya_jiefang_{key}_lod1.glb")
        bpy.data.objects.remove(o1, do_unlink=True)

        o2 = builder(2)
        link_only(o2, col_lods)
        t2 = count_tris(o2)
        export_objects_glb([o2], out_glb_dir / f"sanya_jiefang_{key}_lod2.glb")
        bpy.data.objects.remove(o2, do_unlink=True)

        hero_objs[key] = (label, o0)
        metrics[key] = {
            "label": label,
            "build_sec": round(dt, 3),
            "lod0_tris": count_tris(o0),
            "lod0_verts": count_verts(o0),
            "lod1_tris": t1,
            "lod2_tris": t2,
            "material_slots": len(o0.data.materials),
            "glb_lod0": f"assets/glb/v4_experiments/sanya_jiefang_{key}_lod0.glb",
            "glb_lod1": f"assets/glb/v4_experiments/sanya_jiefang_{key}_lod1.glb",
            "glb_lod2": f"assets/glb/v4_experiments/sanya_jiefang_{key}_lod2.glb",
        }
        print(f"[V4 {key.upper()}] LOD0: {metrics[key]['lod0_tris']:,} tris ({metrics[key]['lod0_verts']:,} verts) | LOD1: {t1:,} | LOD2: {t2:,} | mats: {metrics[key]['material_slots']} | {dt:.2f}s")

    # Save editable side-by-side .blend comparing all 4 experiments cleanly!
    for idx, (key, _, _) in enumerate(experiments):
        hero_objs[key][1].location = ((idx - 1.5) * 30.0, 0.0, 0.0)
    save_blend(BLEND_DIR / "sanya_v4_4experiments.blend")
    # Reset all 4 back to exact origin (0,0,0) for identical-camera unified benchmark rendering!
    for key, _, _ in experiments:
        hero_objs[key][1].location = (0.0, 0.0, 0.0)

    # Neutral sunlit Sanya pedestrian street ground plane
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -0.01))
    gnd = bpy.context.active_object
    gmat = bpy.data.materials.new("V4_StreetGround")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.41, 0.39, 1.0)
    gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
    gnd.data.materials.append(gmat)
    link_only(gnd, col_studio)

    clay_mat = bpy.data.materials.new("V4_PureClay")
    clay_mat.use_nodes = True
    clay_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.76, 0.76, 0.76, 1.0)
    clay_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85

    configure_cycles(640, 400, samples=10)
    bpy.context.scene.cycles.transparent_max_bounces = 24
    setup_tropical_world("tropical_sunny", sun_elev_deg=38, sun_az_deg=136, sun_energy=4.2)

    cam_suite = [
        ("2. Front Elevation (PBR)",          (0.0,  -36.0, 11.5), (0.0,   0.0, 11.2), 34.0, "pbr"),
        ("3. Oblique 3/4 Street View (PBR)",  (-24.0, -32.0, 9.5), (0.5,   0.0, 11.2), 34.0, "pbr"),
        ("4. Rear & Side Fire-Wall (PBR)",    (24.0,  30.0, 12.0), (0.0,   0.0, 11.0), 34.0, "pbr"),
        ("5. 1.7m First-Person Street (PBR)", (-14.5, -20.5, 1.70),(1.5,  -4.0, 6.2),  28.0, "pbr"),
        ("6. Close-Up: Balconies & Cornice",  (-9.5,  -19.5, 14.8),(-2.0, -6.5, 15.2), 45.0, "pbr"),
        ("7. Pure White Clay (No Textures!)", (-24.0, -32.0, 9.5), (0.5,   0.0, 11.2), 34.0, "clay"),
        ("8. Wireframe Topology Check",       (-24.0, -32.0, 9.5), (0.5,   0.0, 11.2), 34.0, "wire"),
    ]

    reuse_ab = "--reuse-ab" in sys.argv
    ref_photo_im = Image.open(REPO_ROOT / "assets" / "v4_reference" / "photos" / "ref_01_jiefang_pedestrian_oblique.jpg").convert("RGB").resize((640, 400))
    summary_obliques = []
    summary_clays = []
    summary_closeups = []

    for key, label, _ in experiments:
        for k2, (_, o2) in hero_objs.items():
            o2.hide_render = (k2 != key)
            o2.hide_viewport = (k2 != key)
        target_obj = hero_objs[key][1]
        wf_obj = make_wireframe_copy(target_obj, col_lods)
        wf_obj.hide_render = True

        panels = [("1. Real Ref Photo (osm_w548104592)", ref_photo_im)]
        for c_idx, (clbl, pos, tgt, lens, mode_r) in enumerate(cam_suite):
            pth = f"/tmp/v4_{key}_{c_idx}.png"
            if not (reuse_ab and key in ("exp_a", "exp_b") and Path(pth).exists()):
                set_camera(pos, tgt, lens=lens)
                if mode_r == "clay":
                    bpy.context.scene.view_layers[0].material_override = clay_mat
                    wf_obj.hide_render = True
                elif mode_r == "wire":
                    bpy.context.scene.view_layers[0].material_override = None
                    orig_mats = list(target_obj.data.materials)
                    target_obj.data.materials.clear()
                    target_obj.data.materials.append(clay_mat)
                    wf_obj.hide_render = False
                else:
                    bpy.context.scene.view_layers[0].material_override = None
                    wf_obj.hide_render = True

                bpy.context.scene.render.filepath = pth
                bpy.ops.render.render(write_still=True)

                if mode_r == "wire":
                    target_obj.data.materials.clear()
                    for om in orig_mats:
                        target_obj.data.materials.append(om)
                    wf_obj.hide_render = True

            im = Image.open(pth).convert("RGB").resize((640, 400))
            panels.append((clbl, im))
            if c_idx == 1:
                summary_obliques.append((f"{key.upper()} — {metrics[key]['lod0_tris']:,} tris (Oblique PBR)", im))
            elif c_idx == 4:
                summary_closeups.append((f"{key.upper()} — Architectural Close-Up", im))
            elif c_idx == 5:
                summary_clays.append((f"{key.upper()} — Pure White Clay", im))

        bpy.data.objects.remove(wf_obj, do_unlink=True)

        # Compose 4x2 8-panel standardized sheet for this experiment!
        canvas = Image.new("RGB", (2560, 860), (14, 18, 24))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, 2560, 28], fill=(10, 14, 20))
        draw.text((14, 8), f"{label}  |  LOD0: {metrics[key]['lod0_tris']:,} tris  |  LOD1: {metrics[key]['lod1_tris']:,}  |  LOD2: {metrics[key]['lod2_tris']:,}  |  Subject: Sanya Jiefang Rd (osm_w548104592)", fill=(56, 189, 248))
        for i, (plbl, pim) in enumerate(panels):
            r, c = i // 4, i % 4
            x, y = c * 640, 28 + r * 416 + 16
            canvas.paste(pim, (x, y))
            draw.rectangle([x, y - 16, x + 640, y], fill=(22, 28, 36))
            draw.text((x + 8, y - 13), plbl, fill=(238, 242, 248))
        out_sheet = out_ren_dir / f"v4_{key}_8view_benchmark.png"
        canvas.save(out_sheet)
        print(f"[DONE] Saved 8-view benchmark -> {out_sheet}")

    # Compose Head-to-Head 4x3 Master Comparison Matrix (Row1: Oblique PBR, Row2: Detail Close-Up, Row3: Pure White Clay!)
    master = Image.new("RGB", (2560, 1280), (14, 18, 24))
    mdraw = ImageDraw.Draw(master)
    mdraw.rectangle([0, 0, 2560, 32], fill=(10, 14, 20))
    mdraw.text((14, 10), "CITY FORGE V4 — HEAD-TO-HEAD 4-PIPELINE COMPARISON (Exp A Precision Geo | Exp B Image Recon | Exp C Split-Grammar | Exp D AAA Hybrid)", fill=(56, 189, 248))
    for row_i, row_items in enumerate((summary_obliques, summary_closeups, summary_clays)):
        for col_i, (lbl, im) in enumerate(row_items):
            x, y = col_i * 640, 32 + row_i * 416 + 16
            master.paste(im, (x, y))
            mdraw.rectangle([x, y - 16, x + 640, y], fill=(22, 28, 36))
            mdraw.text((x + 8, y - 13), lbl, fill=(240, 244, 248))
    master.save(out_ren_dir / "v4_4pipeline_master_comparison.png")
    print(f"[DONE] Saved Master Comparison -> {out_ren_dir / 'v4_4pipeline_master_comparison.png'}")

    (REPO_ROOT / "assets" / "v4_reference" / "v4_experiments_metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
