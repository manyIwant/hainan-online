#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 3.6 — Annotated Defect Evidence Sheets & Executive Audit Board Generator.
Reads unmodified raw screenshots from `art-lab/review/round36/` (NEVER mutating raw files!)
and compiles crisp annotated evidence boards under `defects/` and `final/`.
"""

from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[2]
R36 = REPO_ROOT / "art-lab/review/round36"
DEFECTS_DIR = R36 / "defects"
FINAL_DIR = R36 / "final"


def fit_tile(path: Path, w: int, h: int) -> Image.Image:
    im = Image.open(path).convert("RGB")
    im = im.resize((w, h), Image.Resampling.LANCZOS)
    return im


def draw_panel(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    w: int,
    h: int,
    img_path: Path,
    defect_id: str,
    severity: str,
    title: str,
    finding: str,
    callouts: list[tuple[float, float, float, float, str]] | None = None,
) -> None:
    sev_colors = {
        "P0": (228, 62, 62),
        "P1": (236, 152, 42),
        "P2": (76, 168, 224),
        "OK": (56, 198, 128),
    }
    border_col = sev_colors.get(severity, (180, 180, 180))
    header_h = 56
    img_h = h - header_h
    draw.rectangle([x, y, x + w, y + h], fill=(18, 25, 34), outline=border_col, width=3)

    if img_path.exists():
        tile = fit_tile(img_path, w - 6, img_h - 4)
        canvas.paste(tile, (x + 3, y + header_h + 1))

    # Header bar
    draw.rectangle([x + 3, y + 3, x + w - 3, y + header_h], fill=(22, 31, 42))
    # Severity badge
    draw.rectangle([x + 10, y + 10, x + 56, y + 32], fill=border_col)
    draw.text((x + 22, y + 15), severity, fill=(255, 255, 255))
    draw.text((x + 66, y + 13), f"{defect_id}  |  {title}", fill=(246, 230, 170))
    draw.text((x + 12, y + 37), finding[:108], fill=(192, 212, 228))

    # Optional normalized callout boxes (u0, v0, u1, v1, label) inside the image area
    if callouts:
        ix0, iy0 = x + 3, y + header_h + 1
        iw, ih = w - 6, img_h - 4
        for u0, v0, u1, v1, lbl in callouts:
            bx0, by0 = int(ix0 + u0 * iw), int(iy0 + v0 * ih)
            bx1, by1 = int(ix0 + u1 * iw), int(iy0 + v1 * ih)
            draw.rectangle([bx0, by0, bx1, by1], outline=(255, 76, 76), width=3)
            tw = min(len(lbl) * 7 + 14, iw - 10)
            ly = max(iy0 + 4, by0 - 20)
            draw.rectangle([bx0, ly, bx0 + tw, ly + 18], fill=(180, 26, 26))
            draw.text((bx0 + 6, ly + 3), lbl, fill=(255, 255, 255))


def build_sheet(out_path: Path, banner_title: str, banner_sub: str, panels: list[dict]) -> None:
    W, H = 2400, 1520
    canvas = Image.new("RGB", (W, H), (11, 16, 23))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, W, 94], fill=(16, 23, 33))
    draw.text((34, 22), banner_title, fill=(248, 226, 152))
    draw.text((34, 54), banner_sub, fill=(168, 194, 216))

    cols, rows = 2, 2
    gap = 26
    pw = (W - gap * (cols + 1)) // cols
    ph = (H - 94 - gap * (rows + 1)) // rows

    for i, p in enumerate(panels[:4]):
        r, c = divmod(i, cols)
        px = gap + c * (pw + gap)
        py = 94 + gap + r * (ph + gap)
        draw_panel(
            canvas, draw, px, py, pw, ph,
            p["img"], p["id"], p["sev"], p["title"], p["finding"], p.get("callouts"),
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)
    print(f"[R36-BOARD] Saved {out_path}", flush=True)


def main() -> None:
    DEFECTS_DIR.mkdir(parents=True, exist_ok=True)
    FINAL_DIR.mkdir(parents=True, exist_ok=True)

    # Sheet 1: Characters & Vehicles Defects
    build_sheet(
        DEFECTS_DIR / "defect_sheet_01_chars_vehicles.png",
        "HAINAN ONLINE R3.6 — ANNOTATED DEFECT BOARD 01: CHARACTERS & VEHICLES (P0/P1 EVIDENCE)",
        "Forensics verified: 0 Armatures, 0 SkinnedMeshes, 0 PBR Image Textures, 0% Runtime UVs across all 38 R3.5 GLBs.",
        [
            {
                "id": "AUTH-CHAR-001", "sev": "P0",
                "title": "Sausage Mannequin Doll / Wrist Air Gaps / Zero Skinning",
                "finding": "Rigid sub-meshes on Empties (JS Math.sin); visible elbow cut rings, wrist air gaps, flat scalar clay.",
                "img": R36 / "characters/char_player_front.png",
                "callouts": [
                    (0.36, 0.42, 0.46, 0.56, "ELBOW CUT SEAM + WRIST AIR GAP"),
                    (0.42, 0.14, 0.58, 0.28, "NO SKIN/EYE TEXTURE"),
                ],
            },
            {
                "id": "AUTH-CHAR-002", "sev": "P0",
                "title": "Vendor Apron Sawtooth Z-Fighting & Identical Copy-Paste Base",
                "finding": "All 7 archetypes share identical doll proportions; vendor apron clips torso; 0% runtime UV coverage.",
                "img": R36 / "characters/char_vendor.png",
                "callouts": [
                    (0.41, 0.36, 0.59, 0.58, "Z-FIGHTING APRON / FLAT SCALAR"),
                ],
            },
            {
                "id": "AUTH-VEH-001/002", "sev": "P1",
                "title": "Soap-Bar Sedan (Zero Wheel Arches) & Floating Scooter Parts",
                "finding": "Sedan tires clip unbroken sill with no wheel well cutouts; scooter mirrors & seat hover detached.",
                "img": R36 / "vehicles/veh_scooter_hero.png",
                "callouts": [
                    (0.28, 0.14, 0.50, 0.32, "FLOATING MIRRORS (NO STEMS)"),
                    (0.48, 0.36, 0.72, 0.52, "HOVERING DETACHED SEAT"),
                ],
            },
            {
                "id": "AUTH-VEH-003", "sev": "P1",
                "title": "Route 8 Bus Cabin Floor Bulge Clipping Seats & Ghost Driver",
                "finding": "Puffed subsurf lower-body mesh pokes through interior aisle floor/seats; driverless cabin in live play.",
                "img": R36 / "vehicles/live_bus_cabin_aisle.png",
                "callouts": [
                    (0.20, 0.58, 0.80, 0.88, "PUFFED FLOOR BULGE CLIPPING AISLE"),
                    (0.38, 0.35, 0.62, 0.54, "GHOST DRIVERLESS SEAT"),
                ],
            },
        ],
    )

    # Sheet 2: Full-World Coverage Illusion, Legacy Boxes & Broken Trees
    build_sheet(
        DEFECTS_DIR / "defect_sheet_02_world_coverage_trees.png",
        "HAINAN ONLINE R3.6 — ANNOTATED DEFECT BOARD 02: 0.56% COVERAGE ILLUSION & BROKEN VEGETATION",
        "Only 4/715 GIS buildings (0.56%) mount R3.5 modular Qilou; 17/24 (71%) spatial grid samples sit in legacy boxes or sterile voids.",
        [
            {
                "id": "AUTH-WORLD-001", "sev": "P0",
                "title": "Showcase Strip vs Adjacent Legacy R2 Boxes (99.4% Unchanged)",
                "finding": "2m past Yefeng Storefront, street opens to flat concrete void & repeating painted-window R2 boxes.",
                "img": R36 / "architecture/arch_hero_vs_legacy_contrast.png",
                "callouts": [
                    (0.58, 0.08, 0.96, 0.68, "LEGACY R2 EXTRUDED BOXES (99.4%)"),
                    (0.05, 0.18, 0.52, 0.78, "ONLY 4 R3.5 HERO STOREFRONTS"),
                ],
            },
            {
                "id": "AUTH-WORLD-001B", "sev": "P0",
                "title": "Non-Showcase Expansion Zone S18 (Eastern Concrete Desert)",
                "finding": "Outside showcase corridor: sterile grey slab, zero sidewalks/curbs/shops/life; 16/24 points non-showcase.",
                "img": R36 / "random-world-sampling/sample_s18.png",
                "callouts": [
                    (0.08, 0.55, 0.92, 0.92, "ZERO ROAD/SIDEWALK/STREET LIFE"),
                ],
            },
            {
                "id": "AUTH-VEG-001", "sev": "P0",
                "title": "Broken Collapsed Banyan/Terminalia Canopy Sphere on Ground",
                "finding": "Instanced legacy trees collapse canopy matrix to (0,0,0), placing green blob at ground + bare grey sticks.",
                "img": R36 / "vegetation/veg_banyan_roots_closeup.png",
                "callouts": [
                    (0.32, 0.54, 0.58, 0.84, "COLLAPSED CANOPY ON GROUND"),
                    (0.62, 0.52, 0.78, 0.80, "CLIPPING NPCs"),
                ],
            },
            {
                "id": "AUTH-VEG-002 / ARCH-003", "sev": "P1",
                "title": "Double-Spawned Untextured R3.5 Palms & Floating Bridge Ramp",
                "finding": "Untextured grey R3.5 palm clips textured R2 palm; Phoenix Island bridge ends abruptly without road tie-in.",
                "img": R36 / "vegetation/veg_palm_closeup.png",
                "callouts": [
                    (0.50, 0.35, 0.62, 0.96, "UNTEXTURED R3.5 PALM OVERLAP"),
                    (0.33, 0.50, 0.56, 0.66, "DISCONNECTED BRIDGE ABUTMENT"),
                ],
            },
        ],
    )

    # Sheet 3: Interiors, Lighting Acne, Spawn Camera & First-Visit Offline Bug
    build_sheet(
        DEFECTS_DIR / "defect_sheet_03_interiors_lighting_ux.png",
        "HAINAN ONLINE R3.6 — ANNOTATED DEFECT BOARD 03: INTERIORS, SHADOW ACNE & SPAWN UX",
        "Direct live inspection exposes flat untextured rooms, diagonal plaster shadow acne, arch-blocked spawn, and NPC-car clipping.",
        [
            {
                "id": "AUTH-INT-001", "sev": "P1",
                "title": "Sparse Untextured Interiors & Floating Zero-Shadow Furniture",
                "finding": "Bare walls, blank grey rectangle 'elevator', low-poly dumpling lamps, zero contact shadows or clutter.",
                "img": R36 / "interiors/int_residence_hero.png",
                "callouts": [
                    (0.31, 0.34, 0.46, 0.62, "BLANK GREY BOX ELEVATOR"),
                    (0.73, 0.04, 0.89, 0.25, "FACETED DUMPLING LAMP"),
                ],
            },
            {
                "id": "AUTH-LIGHT-001 / NPC-001", "sev": "P1",
                "title": "Diagonal Plaster Shadow Acne, Empty Void & NPC-Car Clipping",
                "finding": "CSM shadow-acne moire bands stripe facade; bare void 1m right; NPC stands inside parked car hood on left.",
                "img": R36 / "lighting/07_rain.png",
                "callouts": [
                    (0.58, 0.08, 0.80, 0.48, "DIAGONAL SHADOW-ACNE STRIPING"),
                    (0.01, 0.52, 0.08, 0.66, "NPC INSIDE CAR"),
                    (0.80, 0.42, 0.99, 0.68, "BARREN GREY VOID"),
                ],
            },
            {
                "id": "AUTH-UX-001/002", "sev": "P1",
                "title": "Arch-Blocked Initial Spawn, Blank First-Frame Minimap & Stale Title",
                "finding": "New Game spawns inside arcade column blocking view; first-frame minimap blank; broken tree right ahead.",
                "img": R36 / "baseline/02_spawn_first_impression.png",
                "callouts": [
                    (0.02, 0.02, 0.22, 0.92, "ARCADE PIER BLOCKING VIEW"),
                    (0.02, 0.78, 0.14, 0.98, "BLANK MINIMAP"),
                ],
            },
            {
                "id": "AUTH-LIGHT-002", "sev": "P1",
                "title": "Nighttime Distant Uniform Window Grid & Muddy Flat Asphalt",
                "finding": "Warm store sign spill improved over R3, but distant R2 blocks keep identical yellow window wallpaper.",
                "img": R36 / "lighting/05_night.png",
                "callouts": [
                    (0.80, 0.42, 0.88, 0.56, "COPY-PASTE GLOWING GRID"),
                    (0.06, 0.64, 0.52, 0.94, "FLAT MUDDY ASPHALT SLAB"),
                ],
            },
        ],
    )

    # Executive Summary Board under final/
    build_sheet(
        FINAL_DIR / "r36_authenticity_executive_board.png",
        "HAINAN ONLINE · ROUND 3.6 PROJECT AUTHENTICITY — INDEPENDENT VERDICT EXECUTIVE BOARD",
        "4 Independent Scores (No Blending): Pure Art 46.5/100 | World Authenticity 43.0/100 | Gameplay UX 68.0/100 | Tech/Perf 71.0/100 | Apple M5: UNVERIFIED",
        [
            {
                "id": "FULL-CITY MAP", "sev": "P0",
                "title": "715 GIS Footprints vs 4 R3.5 Hero Storefronts (0.56%)",
                "finding": "Visual proof that Round 3.5 upgraded a 0.009 km2 showcase strip inside a 1.11 km2 legacy-box city.",
                "img": R36 / "random-world-sampling/city_quality_heatmap.png",
            },
            {
                "id": "PURE ART: 46.5/100", "sev": "P0",
                "title": "Real Gameplay 3P View: Doll Seams, Coarse Arches, Legacy Backdrop",
                "finding": "Clean Phone/HUD UI contrasts starkly with segmented mannequin player, stepped arches & boxy towers.",
                "img": R36 / "gameplay/ux_01_hud_exploration.png",
            },
            {
                "id": "GENUINE STRENGTH", "sev": "OK",
                "title": "Ocean Shader, Beach Edge & Phoenix Island Silhouette Worth Keeping",
                "finding": "Strong geographic frame & water/beach material — worth preserving as foundation for Route B rebuild.",
                "img": R36 / "vegetation/veg_sand_water_boundary.png",
            },
            {
                "id": "LOCAL WORLD AUDIT", "sev": "P1",
                "title": "Offline New Tab Works Post-Reload (2.75s), Fails Zero-Reload (9 JS 404s)",
                "finding": "10.91 MB true first load, 21.22 MB (2.1x) duplicate CacheStorage; zero remote backend deployed.",
                "img": R36 / "local-world/offline_new_tab_proof.png",
            },
        ],
    )


if __name__ == "__main__":
    main()
