#!/usr/bin/env python3
"""
Hainan Online · Sanya — Reproducible Multi-Source GIS Data Fetcher.

Sources fetched (all legally open & documented):
  1. OpenStreetMap API v0.6 (ODbL 1.0) — buildings, roads, bridges, coastline, POIs
  2. Overture Maps (CDLA-Permissive-2.0 / ODbL 1.0) — buildings, transportation segments, water, land_cover, land_use, places
  3. Copernicus DEM GLO-30 (ESA Copernicus Free License) — 30m digital elevation model for Sanya & Luhuitou mountain terrain
  4. GlobalBuildingAtlas metadata check (audited for availability & CC BY-NC 4.0 license boundary; NOT mixed into publishable runtime)
"""

import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
import requests
import rasterio
from rasterio.windows import from_bounds

REPO_ROOT = Path(__file__).resolve().parents[1]
CITY_CFG_PATH = REPO_ROOT / "world" / "cities" / "sanya" / "city.config.json"
RAW_DIR = REPO_ROOT / "data" / "raw"
PROC_DIR = REPO_ROOT / "data" / "processed"

RAW_DIR.mkdir(parents=True, exist_ok=True)
PROC_DIR.mkdir(parents=True, exist_ok=True)


def load_city_config():
    with open(CITY_CFG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def fetch_osm_tiled(bbox, out_path, tile_grid=(2, 2)):
    """Fetch OpenStreetMap XML via tiled API v0.6 requests and merge nodes/ways/relations cleanly."""
    west, south, east, north = bbox["west"], bbox["south"], bbox["east"], bbox["north"]
    nx, ny = tile_grid
    dx = (east - west) / nx
    dy = (north - south) / ny

    merged_nodes = {}
    merged_ways = {}
    merged_rels = {}

    headers = {"User-Agent": "HainanOnline-Sanya-CityForge/1.0 (https://github.com/manyIwant/hainan-online)"}

    for ix in range(nx):
        for iy in range(ny):
            tw = west + ix * dx
            te = west + (ix + 1) * dx
            ts = south + iy * dy
            tn = south + (iy + 1) * dy
            url = f"https://api.openstreetmap.org/api/0.6/map?bbox={tw:.6f},{ts:.6f},{te:.6f},{tn:.6f}"
            print(f"[OSM] Fetching tile ({ix},{iy}): {tw:.5f},{ts:.5f},{te:.5f},{tn:.5f}")
            resp = requests.get(url, headers=headers, timeout=60)
            resp.raise_for_status()
            root = ET.fromstring(resp.content)
            for el in root:
                if el.tag == "node":
                    merged_nodes[el.attrib["id"]] = el
                elif el.tag == "way":
                    merged_ways[el.attrib["id"]] = el
                elif el.tag == "relation":
                    merged_rels[el.attrib["id"]] = el
            time.sleep(0.5)

    out_root = ET.Element("osm", version="0.6", generator="HainanOnline-fetch_sanya_gis")
    ET.SubElement(
        out_root,
        "bounds",
        minlat=f"{south:.6f}",
        minlon=f"{west:.6f}",
        maxlat=f"{north:.6f}",
        maxlon=f"{east:.6f}",
    )
    for nid in sorted(merged_nodes.keys(), key=int):
        out_root.append(merged_nodes[nid])
    for wid in sorted(merged_ways.keys(), key=int):
        out_root.append(merged_ways[wid])
    for rid in sorted(merged_rels.keys(), key=int):
        out_root.append(merged_rels[rid])

    tree = ET.ElementTree(out_root)
    tree.write(out_path, encoding="utf-8", xml_declaration=True)
    stats = {
        "nodes": len(merged_nodes),
        "ways": len(merged_ways),
        "relations": len(merged_rels),
        "bytes": out_path.stat().st_size,
    }
    print(f"[OSM] Saved {out_path.name}: {stats}")
    return stats


def fetch_overture_layer(bbox, layer_type, out_path):
    """Download a single Overture Maps feature type as GeoJSON for the specified bbox."""
    bbox_str = f"{bbox['west']},{bbox['south']},{bbox['east']},{bbox['north']}"
    print(f"[Overture] Downloading type={layer_type} bbox={bbox_str} -> {out_path.name}")
    cmd = [
        "overturemaps",
        "download",
        f"--bbox={bbox_str}",
        "-f",
        "geojson",
        f"--type={layer_type}",
        "-o",
        str(out_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if res.returncode != 0:
        print(f"[Overture] WARN type={layer_type} failed: {res.stderr.strip()[:300]}")
        return {"status": "error", "error": res.stderr.strip()[:300]}
    with open(out_path, "r", encoding="utf-8") as f:
        gj = json.load(f)
    count = len(gj.get("features", []))
    print(f"[Overture] Saved {out_path.name}: {count} features")
    return {"status": "ok", "features": count, "bytes": out_path.stat().st_size}


def fetch_copernicus_dem(macro_bbox):
    """Download Copernicus DEM GLO-30 tile N18_00_E109_00 from AWS Open Data S3 and crop to Sanya macro area."""
    tile_url = (
        "https://copernicus-dem-30m.s3.eu-central-1.amazonaws.com/"
        "Copernicus_DSM_COG_10_N18_00_E109_00_DEM/"
        "Copernicus_DSM_COG_10_N18_00_E109_00_DEM.tif"
    )
    tif_path = RAW_DIR / "Copernicus_DSM_COG_10_N18_00_E109_00_DEM.tif"
    if not tif_path.exists():
        print(f"[DEM] Downloading Copernicus GLO-30 tile: {tile_url}")
        with requests.get(tile_url, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(tif_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=1 << 20):
                    if chunk:
                        f.write(chunk)
        print(f"[DEM] Downloaded {tif_path.stat().st_size / 1e6:.2f} MB")
    else:
        print(f"[DEM] Using cached {tif_path.name}")

    with rasterio.open(tif_path) as src:
        win = from_bounds(
            macro_bbox["west"],
            macro_bbox["south"],
            macro_bbox["east"],
            macro_bbox["north"],
            src.transform,
        )
        win = win.round_offsets().round_lengths()
        elev = src.read(1, window=win).astype(np.float32)
        win_transform = src.window_transform(win)
        nodata = src.nodata
        if nodata is not None:
            elev[elev == nodata] = 0.0

        rows, cols = elev.shape
        # Compute exact lon/lat bounds of the cropped raster
        west_c, north_c = win_transform * (0, 0)
        east_c, south_c = win_transform * (cols, rows)

    npz_path = PROC_DIR / "sanya_dem_macro.npz"
    np.savez_compressed(
        npz_path,
        elevation=elev,
        bounds=np.array([west_c, south_c, east_c, north_c], dtype=np.float64),
    )
    meta = {
        "source": "Copernicus DEM GLO-30 Public (AWS Open Data S3)",
        "tile": "Copernicus_DSM_COG_10_N18_00_E109_00_DEM",
        "license": "ESA Copernicus Free License (DOI: 10.5270/ESA-c5d3d65)",
        "crs": "EPSG:4326",
        "rows": int(rows),
        "cols": int(cols),
        "bounds_wgs84": [float(west_c), float(south_c), float(east_c), float(north_c)],
        "min_elev_m": float(np.min(elev)),
        "max_elev_m": float(np.max(elev)),
        "mean_land_elev_m": float(np.mean(elev[elev > 0.5])) if np.any(elev > 0.5) else 0.0,
    }
    with open(PROC_DIR / "sanya_dem_meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print(f"[DEM] Cropped macro DEM ({rows}x{cols}), elev range: {meta['min_elev_m']:.1f}m .. {meta['max_elev_m']:.1f}m")
    return meta


def audit_global_building_atlas():
    """Verify GlobalBuildingAtlas tile availability for Sanya & record strict license boundary."""
    url = "https://huggingface.co/datasets/zhu-xlab/GBA.LoD1/resolve/main/representative/lod1.geojson"
    audit = {
        "dataset": "GlobalBuildingAtlas (TUM zhu-xlab)",
        "paper_doi": "10.5194/essd-17-6647-2025",
        "checked_url": url,
        "sanya_tiles": [],
        "license_boundary": {
            "GBA.ODbLPolygon": "ODbL 1.0 (OSM + Microsoft ML Building Footprints)",
            "GBA.Polygon": "CC BY-NC 4.0 (Non-Commercial)",
            "GBA.Height": "CC BY-NC 4.0 (Non-Commercial, 3m x 3m PlanetScope ML height)",
            "GBA.LoD1": "CC BY-NC 4.0 (Non-Commercial)",
        },
        "hainan_online_policy": (
            "Audited for coverage and benchmark reference ONLY. Excluded from publishable game runtime "
            "assets because GBA.Height and GBA.LoD1 carry a CC BY-NC 4.0 restriction that conflicts with "
            "open commercializable game publishing and ODbL Share-Alike fusion."
        ),
    }
    try:
        r = requests.get(url, timeout=20)
        if r.ok:
            gj = r.json()
            for ft in gj.get("features", []):
                ring = ft.get("geometry", {}).get("coordinates", [[]])[0]
                if not ring:
                    continue
                xs = [p[0] for p in ring]
                ys = [p[1] for p in ring]
                if min(xs) <= 109.50 <= max(xs) and min(ys) <= 18.24 <= max(ys):
                    audit["sanya_tiles"].append(ft.get("properties"))
            audit["status"] = "verified_available"
    except Exception as exc:
        audit["status"] = f"check_failed: {exc}"

    with open(PROC_DIR / "gba_audit.json", "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2, ensure_ascii=False)
    print(f"[GBA] Audited Sanya coverage: {audit['sanya_tiles']}")
    return audit


def main():
    cfg = load_city_config()
    core_bbox = cfg["bounds"]["showcase_core_wgs84"]
    bench_bbox = cfg["bounds"]["benchmark_block_wgs84"]
    macro_bbox = cfg["bounds"]["macro_terrain_wgs84"]

    manifest = {"fetched_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "sources": {}}

    # 1. OpenStreetMap core + benchmark block
    manifest["sources"]["osm_core"] = fetch_osm_tiled(
        core_bbox, RAW_DIR / "sanya_core.osm", tile_grid=(2, 2)
    )
    manifest["sources"]["osm_benchmark_block"] = fetch_osm_tiled(
        bench_bbox, RAW_DIR / "sanya_benchmark_block.osm", tile_grid=(1, 1)
    )

    # 2. Overture Maps layers for core
    ov_stats = {}
    for layer in ["building", "segment", "water", "land_cover", "land_use", "place", "infrastructure"]:
        ov_stats[layer] = fetch_overture_layer(
            core_bbox, layer, RAW_DIR / f"overture_{layer}.geojson"
        )
    # Also fetch macro water & land for clean coastline/Luhuitou backdrop
    ov_stats["macro_water"] = fetch_overture_layer(
        macro_bbox, "water", RAW_DIR / "overture_macro_water.geojson"
    )
    manifest["sources"]["overture_maps"] = ov_stats

    # 3. Copernicus DEM GLO-30
    manifest["sources"]["copernicus_dem"] = fetch_copernicus_dem(macro_bbox)

    # 4. GlobalBuildingAtlas availability & license audit
    manifest["sources"]["global_building_atlas_audit"] = audit_global_building_atlas()

    with open(PROC_DIR / "fetch_manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print("\n[DONE] Sanya GIS acquisition complete. Manifest written to data/processed/fetch_manifest.json")


if __name__ == "__main__":
    main()
