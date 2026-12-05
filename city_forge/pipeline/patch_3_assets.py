#!/usr/bin/env python3
"""
CITY FORGE V3 — Rebuild the 3 patched assets (arch_06_tropical_resort, mod_balc_enclosed, mod_att_stair_penthouse)
so every GLB on disk has zero coplanar z-fighting!
"""
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from city_forge.config import GLB_DIR
from city_forge.materials import build_core_material_library
from city_forge.modular.kit_factory import build_modular_component
from city_forge.buildings.archetypes_v3 import build_archetype_v3
from city_forge.pipeline.build_all import clear_scene, get_or_make_collection, link_only, export_objects_glb

clear_scene()
mats = build_core_material_library()
col = get_or_make_collection("PatchV3")

for mid in ("mod_balc_enclosed", "mod_att_stair_penthouse"):
    o = build_modular_component(mid, mats)
    link_only(o, col)
    export_objects_glb([o], GLB_DIR / "modular" / f"{mid}_lod0.glb")
    print(f"[Patch] Exported {mid}_lod0.glb")

for var, suf in (("A", ""), ("B", "_varB")):
    for lod in ((0, 1, 2) if var == "A" else (0,)):
        o = build_archetype_v3("arch_06_tropical_resort", mats, variant=var, lod=lod)
        link_only(o, col)
        export_objects_glb([o], GLB_DIR / "archetypes" / f"arch_06_tropical_resort{suf}_lod{lod}.glb")
        print(f"[Patch] Exported arch_06_tropical_resort{suf}_lod{lod}.glb")
