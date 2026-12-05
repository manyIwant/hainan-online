#!/usr/bin/env python3
"""
CITY FORGE V4 — Idempotent Asset Registry Updater.

Preserves all 85 existing V3 assets untouched and adds/updates the 4 V4 Building
Reconstruction Experiments (osm_w548104592) and 3 V4 Hero Tropical Flora species
into world/cities/sanya/registry/asset_registry.json.
"""
import json
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
REG_PATH = REPO_ROOT / "world" / "cities" / "sanya" / "registry" / "asset_registry.json"


def _kb(rel_path: str) -> float:
    p = REPO_ROOT / rel_path
    return round(p.stat().st_size / 1024.0, 1) if p.exists() else 0.0


def main():
    reg = json.loads(REG_PATH.read_text(encoding="utf-8"))
    assets = [a for a in reg.get("assets", []) if a.get("version") != "V4"]

    v4_entries = [
        {
            "id": "sanya_jiefang_exp_a",
            "name": "三亚解放路商住楼 · Exp A（精细手建/结构基准）",
            "category": "V4 Experiments",
            "group": "Jiefang Rd osm_w548104592",
            "version": "V4",
            "license": "Self-Authored (CITY FORGE V4) + CC0 PBR Textures",
            "source": "OSM osm_w548104592 (18.2495855N, 109.5025642E) + Wikimedia CC Ref",
            "blend": "assets/blend/sanya_v4_4experiments.blend",
            "glb_lod0": "assets/glb/v4_experiments/sanya_jiefang_exp_a_lod0.glb",
            "glb_lod1": "assets/glb/v4_experiments/sanya_jiefang_exp_a_lod1.glb",
            "glb_lod2": "assets/glb/v4_experiments/sanya_jiefang_exp_a_lod2.glb",
            "glb_v3_baseline": "assets/glb/archetypes/arch_04_oldtown_shop_lod0.glb",
            "ref_photo": "assets/v4_reference/photos/ref_01_jiefang_pedestrian_oblique.jpg",
            "ref_caption": "Sanya Jiefang Road Pedestrian Street (Wikimedia CC BY-SA 3.0)",
            "size_kb": _kb("assets/glb/v4_experiments/sanya_jiefang_exp_a_lod0.glb"),
        },
        {
            "id": "sanya_jiefang_exp_b",
            "name": "三亚解放路商住楼 · Exp B（实景图像投影重建）",
            "category": "V4 Experiments",
            "group": "Jiefang Rd osm_w548104592",
            "version": "V4",
            "license": "Self-Authored (CITY FORGE V4) + Wikimedia CC BY-SA 3.0",
            "source": "OpenCV Projective Homography + Photometric Relief-to-Mesh + COLMAP Audit",
            "blend": "assets/blend/sanya_v4_4experiments.blend",
            "glb_lod0": "assets/glb/v4_experiments/sanya_jiefang_exp_b_lod0.glb",
            "glb_lod1": "assets/glb/v4_experiments/sanya_jiefang_exp_b_lod1.glb",
            "glb_lod2": "assets/glb/v4_experiments/sanya_jiefang_exp_b_lod2.glb",
            "glb_v3_baseline": "assets/glb/archetypes/arch_04_oldtown_shop_lod0.glb",
            "ref_photo": "assets/v4_reference/photos/ref_01_jiefang_pedestrian_oblique.jpg",
            "ref_caption": "Sanya Jiefang Road Pedestrian Street (Wikimedia CC BY-SA 3.0)",
            "size_kb": _kb("assets/glb/v4_experiments/sanya_jiefang_exp_b_lod0.glb"),
        },
        {
            "id": "sanya_jiefang_exp_c",
            "name": "三亚解放路商住楼 · Exp C（真实立面语法程序化）",
            "category": "V4 Experiments",
            "group": "Jiefang Rd osm_w548104592",
            "version": "V4",
            "license": "Self-Authored (CITY FORGE V4) + CC0 PBR Textures",
            "source": "Split-Grammar Compiler Driven by OpenCV facade_grammar_spec.json",
            "blend": "assets/blend/sanya_v4_4experiments.blend",
            "glb_lod0": "assets/glb/v4_experiments/sanya_jiefang_exp_c_lod0.glb",
            "glb_lod1": "assets/glb/v4_experiments/sanya_jiefang_exp_c_lod1.glb",
            "glb_lod2": "assets/glb/v4_experiments/sanya_jiefang_exp_c_lod2.glb",
            "glb_v3_baseline": "assets/glb/archetypes/arch_04_oldtown_shop_lod0.glb",
            "ref_photo": "assets/v4_reference/photos/ref_01_jiefang_pedestrian_oblique.jpg",
            "ref_caption": "Sanya Jiefang Road Pedestrian Street (Wikimedia CC BY-SA 3.0)",
            "size_kb": _kb("assets/glb/v4_experiments/sanya_jiefang_exp_c_lod0.glb"),
        },
        {
            "id": "sanya_jiefang_exp_d",
            "name": "三亚解放路商住楼 · Exp D（AAA 混合资产推荐方案）",
            "category": "V4 Experiments",
            "group": "Jiefang Rd osm_w548104592",
            "version": "V4",
            "license": "Self-Authored (CITY FORGE V4) + CC0 PBR Textures",
            "source": "Precision Geo + 16-Room Interior Atlas + CJK Signage + RGBA Monsoon Decals",
            "blend": "assets/blend/sanya_v4_4experiments.blend",
            "glb_lod0": "assets/glb/v4_experiments/sanya_jiefang_exp_d_lod0.glb",
            "glb_lod1": "assets/glb/v4_experiments/sanya_jiefang_exp_d_lod1.glb",
            "glb_lod2": "assets/glb/v4_experiments/sanya_jiefang_exp_d_lod2.glb",
            "glb_v3_baseline": "assets/glb/archetypes/arch_04_oldtown_shop_lod0.glb",
            "ref_photo": "assets/v4_reference/photos/ref_01_jiefang_pedestrian_oblique.jpg",
            "ref_caption": "Sanya Jiefang Road Pedestrian Street (Wikimedia CC BY-SA 3.0)",
            "size_kb": _kb("assets/glb/v4_experiments/sanya_jiefang_exp_d_lod0.glb"),
        },
        {
            "id": "v4_coconut_palm",
            "name": "三亚海岸椰子树 V4（羽状 Alpha-Cutout 叶片）",
            "category": "Flora V4",
            "group": "Palms",
            "version": "V4",
            "license": "Self-Authored (CITY FORGE V4) + CC0 Bark PBR",
            "source": "Curved Ringed Trunk + 3D V-Folded Feathered Alpha-Clip Fronds",
            "blend": "assets/blend/sanya_flora_v4_hero.blend",
            "glb_lod0": "assets/glb/v4_flora/v4_coconut_palm_lod0.glb",
            "glb_lod1": "assets/glb/v4_flora/v4_coconut_palm_lod1.glb",
            "glb_lod2": "assets/glb/v4_flora/v4_coconut_palm_lod2.glb",
            "glb_v3_baseline": "assets/glb/flora_v3/flora_coconut_tall_lod0.glb",
            "size_kb": _kb("assets/glb/v4_flora/v4_coconut_palm_lod0.glb"),
        },
        {
            "id": "v4_terminalia_mantaly",
            "name": "三亚行道小叶榄仁 V4（分层伞冠枝叶卡片）",
            "category": "Flora V4",
            "group": "Street Trees",
            "version": "V4",
            "license": "Self-Authored (CITY FORGE V4) + CC0 Bark PBR",
            "source": "4-Tier Whorled Branch Skeleton + Radiating Alpha-Clip Leaf Spray Cards",
            "blend": "assets/blend/sanya_flora_v4_hero.blend",
            "glb_lod0": "assets/glb/v4_flora/v4_terminalia_mantaly_lod0.glb",
            "glb_lod1": "assets/glb/v4_flora/v4_terminalia_mantaly_lod1.glb",
            "glb_lod2": "assets/glb/v4_flora/v4_terminalia_mantaly_lod2.glb",
            "glb_v3_baseline": "assets/glb/flora_v3/flora_terminalia_mantaly_lod0.glb",
            "size_kb": _kb("assets/glb/v4_flora/v4_terminalia_mantaly_lod0.glb"),
        },
        {
            "id": "v4_royal_palm",
            "name": "三亚大王椰子 V4（纺锤干+绿冠茎+羽状叶冠）",
            "category": "Flora V4",
            "group": "Palms",
            "version": "V4",
            "license": "Self-Authored (CITY FORGE V4) + CC0 Bark PBR",
            "source": "Bottle-Swelled Concrete-Grey Trunk + Green Crownshaft + Plumose Alpha Fronds",
            "blend": "assets/blend/sanya_flora_v4_hero.blend",
            "glb_lod0": "assets/glb/v4_flora/v4_royal_palm_lod0.glb",
            "glb_lod1": "assets/glb/v4_flora/v4_royal_palm_lod1.glb",
            "glb_lod2": "assets/glb/v4_flora/v4_royal_palm_lod2.glb",
            "glb_v3_baseline": "assets/glb/flora_v3/flora_royal_palm_lod0.glb",
            "size_kb": _kb("assets/glb/v4_flora/v4_royal_palm_lod0.glb"),
        },
    ]

    all_assets = assets + v4_entries
    cats = dict(sorted(Counter(a["category"] for a in all_assets).items()))
    reg["schema_version"] = "4.0.0"
    reg["project"] = "HAINAN ONLINE · CITY FORGE V4"
    reg["total_registered_assets"] = len(all_assets)
    reg["categories"] = cats
    reg["assets"] = all_assets

    REG_PATH.write_text(json.dumps(reg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[Registry V4] Updated {REG_PATH.name}: {len(all_assets)} assets ({cats})")


if __name__ == "__main__":
    main()
