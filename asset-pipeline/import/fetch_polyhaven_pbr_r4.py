#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 4 — CC0 1.0 Poly Haven PBR Material Library Importer.
Downloads verified CC0 1.0 Universal 1K Diffuse / Normal (nor_gl) / Roughness maps
from Poly Haven API, converts runtime derivatives to compact 512px/1024px WebP,
and writes full SHA-256 + URL + License provenance to `shared-assets/materials/PROVENANCE.json`.
"""

from __future__ import annotations

import hashlib
import io
import json
import time
import urllib.request
from pathlib import Path
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
MAT_DIR = REPO_ROOT / "shared-assets/materials"

# Curated Sanya architectural, street, natural, interior, and clothing PBR library (all CC0 1.0 Universal)
POLYHAVEN_ASSETS = [
    ("white_stucco",           "building_stucco_warm",   512, "Sanya coastal plaster / modern stucco exterior"),
    ("blue_plaster_weathered", "building_plaster_salt",  512, "Tropical salt-weathered painted plaster"),
    ("brushed_concrete_04",    "building_concrete_raw",  512, "Structural reinforced concrete & slabs"),
    ("anti_skid_tiles",        "building_ceramic_tile",  512, "1990s-2020s Sanya exterior ceramic wall/floor tile"),
    ("blue_floor_tiles_01",    "interior_tile_clean",    512, "Interior shop / eatery / lobby floor tile"),
    ("asphalt_02",             "road_asphalt_tropical",  512, "Tropical weathered asphalt road surface"),
    ("brick_pavement",         "sidewalk_paver_sanya",   512, "Sidewalk & promenade interlocking pavers"),
    ("palm_tree_bark",         "nature_palm_bark",       512, "Coconut palm ringed trunk bark"),
    ("bark_brown_01",          "nature_banyan_bark",     512, "Banyan / Terminalia tropical hardwood bark"),
    ("aerial_beach_03",        "nature_sanya_sand",      512, "Sanya Bay coastal beach sand"),
    ("cotton_jersey",          "char_fabric_cotton",     512, "Character casual shirt / T-shirt cotton weave"),
    ("denim_fabric",           "char_fabric_denim",      512, "Character trousers / shorts woven denim"),
    ("american_walnut_veneer", "interior_wood_warm",     512, "Interior counters, benches & tropical woodwork"),
    ("corrugated_iron",        "urban_metal_shutter",    512, "Shop roller shutters, roofs & utility metal"),
]


def fetch_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "HainanOnline-Round4-PBR/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    MAT_DIR.mkdir(parents=True, exist_ok=True)
    provenance = {
        "library": "Hainan Online Shared PBR Material Library (Round 4)",
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "license_summary": "All source PBR textures downloaded from Poly Haven under CC0 1.0 Universal (Public Domain Dedication) — safe for open & commercial distribution.",
        "materials": [],
    }
    total_bytes = 0

    for ph_id, local_name, target_res, usage in POLYHAVEN_ASSETS:
        out_sub = MAT_DIR / local_name
        out_sub.mkdir(parents=True, exist_ok=True)
        meta_url = f"https://api.polyhaven.com/files/{ph_id}"
        info = json.loads(fetch_bytes(meta_url).decode("utf-8"))

        entry = {
            "id": local_name,
            "polyhaven_id": ph_id,
            "source_page": f"https://polyhaven.com/a/{ph_id}",
            "license": "CC0 1.0 Universal",
            "usage": usage,
            "resolution": target_res,
            "maps": {},
        }

        channels = [
            ("albedo",    info.get("Diffuse", {}).get("1k", {}).get("jpg", {}).get("url"), 86, "RGB"),
            ("normal",    info.get("nor_gl",  {}).get("1k", {}).get("jpg", {}).get("url"), 90, "RGB"),
            ("roughness", info.get("Rough",   {}).get("1k", {}).get("jpg", {}).get("url"), 84, "L"),
        ]
        for ch_name, url, qual, mode in channels:
            if not url:
                continue
            webp_path = out_sub / f"{ch_name}.webp"
            png_path = out_sub / f"{ch_name}.png"
            raw_bytes = fetch_bytes(url)
            im = Image.open(io.BytesIO(raw_bytes)).convert(mode)
            if im.width != target_res or im.height != target_res:
                im = im.resize((target_res, target_res), Image.Resampling.LANCZOS)
            # Save runtime WebP + Blender-importable PNG (Blender 4.0.2 reliably packs PNG into GLB)
            im.save(webp_path, format="WEBP", quality=qual, method=5)
            im.save(png_path, format="PNG", optimize=True)
            wb = webp_path.read_bytes()
            total_bytes += len(wb)
            entry["maps"][ch_name] = {
                "source_url": url,
                "runtime_webp": f"shared-assets/materials/{local_name}/{ch_name}.webp",
                "source_png": f"shared-assets/materials/{local_name}/{ch_name}.png",
                "webp_bytes": len(wb),
                "webp_sha256": sha256_bytes(wb),
            }

        provenance["materials"].append(entry)
        print(f"[R4-PBR] Imported {local_name} <- PolyHaven:{ph_id} (CC0 1.0)", flush=True)

    provenance["total_runtime_webp_bytes"] = total_bytes
    provenance["total_runtime_webp_mb"] = round(total_bytes / (1024 * 1024), 3)
    (MAT_DIR / "PROVENANCE.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")
    print(f"[R4-PBR] COMPLETE! {len(provenance['materials'])} CC0 PBR material sets, runtime WebP total = {provenance['total_runtime_webp_mb']} MB", flush=True)


if __name__ == "__main__":
    main()
