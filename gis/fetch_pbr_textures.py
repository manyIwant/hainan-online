#!/usr/bin/env python3
"""
Hainan Online · Sanya — Reproducible CC0 PBR Texture & HDRI Acquisition from Poly Haven.

All downloaded materials and HDRIs are 100% CC0 1.0 Universal (Public Domain),
with full asset IDs, URLs, and licenses recorded in assets/textures/PROVENANCE.json.
"""

import json
import time
from pathlib import Path
import requests

REPO_ROOT = Path(__file__).resolve().parents[1]
TEX_DIR = REPO_ROOT / "assets" / "textures"
TEX_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "HainanOnline-Sanya-CityForge/1.0"}

# Curated Poly Haven CC0 textures tailored to Sanya's tropical coastal urban palette
POLYHAVEN_TEXTURES = {
    "asphalt_road": "asphalt_02",
    "coastal_sand": "aerial_sand",
    "tropical_plaster": "plastered_wall",
    "weathered_concrete": "concrete_wall_004",
    "sidewalk_paving": "paving_stones_08",
    "coastal_rock": "aerial_rocks_02",
    "palm_bark": "bark_brown_02",
    "boardwalk_wood": "wood_planks",
    "tropical_grass": "aerial_grass_rock",
}

POLYHAVEN_HDRIS = {
    "tropical_sunny": "aristea_wreck_puresky",
    "phoenix_sunset": "belfast_sunset_puresky",
}


def download_file(url: str, dst: Path):
    if dst.exists() and dst.stat().st_size > 1000:
        return dst.stat().st_size
    r = requests.get(url, headers=HEADERS, timeout=60)
    r.raise_for_status()
    dst.write_bytes(r.content)
    return len(r.content)


def fetch_texture_set(slot_name: str, asset_id: str, res="1k"):
    meta_url = f"https://api.polyhaven.com/files/{asset_id}"
    r = requests.get(meta_url, headers=HEADERS, timeout=30)
    if not r.ok:
        print(f"[PolyHaven] WARN asset {asset_id} returned {r.status_code}")
        return None
    files = r.json()
    slot_dir = TEX_DIR / slot_name
    slot_dir.mkdir(parents=True, exist_ok=True)
    saved = {}
    for map_key, out_name in [("Diffuse", "albedo"), ("nor_gl", "normal"), ("Rough", "roughness")]:
        node = files.get(map_key, {}).get(res, {})
        fmt_node = node.get("jpg") or node.get("png")
        if not fmt_node:
            continue
        ext = "jpg" if "jpg" in node else "png"
        dst = slot_dir / f"{out_name}.{ext}"
        sz = download_file(fmt_node["url"], dst)
        saved[out_name] = {
            "file": str(dst.relative_to(REPO_ROOT)),
            "url": fmt_node["url"],
            "bytes": sz,
        }
    print(f"[PolyHaven] {slot_name} ({asset_id}): downloaded {list(saved.keys())}")
    return {
        "slot": slot_name,
        "polyhaven_id": asset_id,
        "source": "Poly Haven",
        "url": f"https://polyhaven.com/a/{asset_id}",
        "license": "CC0 1.0 Universal",
        "resolution": res,
        "maps": saved,
    }


def fetch_hdri(slot_name: str, asset_id: str, res="1k"):
    meta_url = f"https://api.polyhaven.com/files/{asset_id}"
    r = requests.get(meta_url, headers=HEADERS, timeout=30)
    if not r.ok:
        print(f"[PolyHaven] WARN HDRI {asset_id} returned {r.status_code}")
        return None
    files = r.json()
    node = files.get("hdri", {}).get(res, {})
    fmt_node = node.get("hdr") or node.get("exr")
    if not fmt_node:
        return None
    ext = "hdr" if "hdr" in node else "exr"
    hdri_dir = TEX_DIR / "hdri"
    hdri_dir.mkdir(parents=True, exist_ok=True)
    dst = hdri_dir / f"{slot_name}.{ext}"
    sz = download_file(fmt_node["url"], dst)
    print(f"[PolyHaven] HDRI {slot_name} ({asset_id}): {sz / 1e6:.2f} MB")
    return {
        "slot": slot_name,
        "polyhaven_id": asset_id,
        "source": "Poly Haven",
        "url": f"https://polyhaven.com/a/{asset_id}",
        "license": "CC0 1.0 Universal",
        "resolution": res,
        "file": str(dst.relative_to(REPO_ROOT)),
        "download_url": fmt_node["url"],
        "bytes": sz,
    }


def main():
    provenance = {
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "license_summary": "All PBR textures and HDRIs listed here are CC0 1.0 Universal (Public Domain) from Poly Haven.",
        "textures": [],
        "hdris": [],
    }
    for slot, pid in POLYHAVEN_TEXTURES.items():
        rec = fetch_texture_set(slot, pid, res="1k")
        if rec:
            provenance["textures"].append(rec)
        time.sleep(0.2)

    for slot, pid in POLYHAVEN_HDRIS.items():
        rec = fetch_hdri(slot, pid, res="1k")
        if rec:
            provenance["hdris"].append(rec)
        time.sleep(0.2)

    prov_path = TEX_DIR / "PROVENANCE.json"
    with open(prov_path, "w", encoding="utf-8") as f:
        json.dump(provenance, f, indent=2, ensure_ascii=False)
    print(f"\n[DONE] Saved {len(provenance['textures'])} CC0 PBR sets + {len(provenance['hdris'])} HDRIs -> {prov_path}")


if __name__ == "__main__":
    main()
