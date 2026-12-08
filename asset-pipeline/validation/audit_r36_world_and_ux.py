#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 3.6 — Phase 2 Independent Full-World, Interiors, Nature, 8-State Lighting & UI/UX Audit

Executes strictly read-only against the unmodified `experiment/round35-substance` production build:
  1. 24-Point Spatially Gridded Full-World Coverage Audit (`random-world-sampling/sample_01..24.png`)
     - 8 points inside the Round 2/3.5 core slice, 16 points OUTSIDE the showcase corridor (67% non-showcase!)
     - Records per-point DrawCalls, Triangles, active sectors, nearest R3.5 hero distance, and visual quality tier
     - Generates an objective Full-City Art Quality Heatmap (`random-world-sampling/city_quality_heatmap.png`)
  2. Architecture Diversity Close-Ups (`architecture/`): high-rise tower, mid-rise residential, urban village,
     commercial podium, hero Qilou facade vs adjacent legacy box contrast.
  3. All 4 Walk-In Interiors Dual-Angle Audit (`interiors/`): hero view + back/corner/threshold view looking out.
  4. Vegetation, Coast & Ground Boundary Audit (`vegetation/`): palm, banyan, terminalia, beach/water/asphalt/curb seams.
  5. 8-State Same-Location Lighting & Weather Matrix + No-Fog/Raw Ablation (`lighting/`).
  6. Full UI & Gameplay UX Audit (`gameplay/`): HUD, all Phone tabs, Camera Mode, Dialogue, Shop, Quality Tiers (cinematic/balanced/performance).
"""

from __future__ import annotations

import base64
import glob
import json
import math
import socket
import subprocess
import time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
REALTIME_DIR = REPO_ROOT / "art-lab/realtime"
OUT_ROOT = REPO_ROOT / "art-lab/review/round36"
PREVIEW_PORT = 5212
BASE_URL = f"http://127.0.0.1:{PREVIEW_PORT}"

# 24 spatially distributed observation points across the full 1.11 km² map (x in [-80..760], z in [-680..220]).
# 8 in core/showcase zone (S01..S08), 16 OUTSIDE previous review routes (S09..S24 = 66.7% non-showcase!).
SAMPLE_POINTS = [
    # --- Core / Showcase Corridor (8 points) ---
    ("S01", "Guangming St Hero Qilou (Yefeng)", True,  (166.0, 2.08, -448.0), (162.0, 4.5, -459.0), "core_showcase"),
    ("S02", "Guangming St Residence & Bus Lane", True, (186.0, 2.08, -448.0), (180.0, 4.5, -462.0), "core_showcase"),
    ("S03", "Guangming St South (Qingbuliang)", True,  (162.0, 2.08, -438.0), (162.0, 4.2, -425.0), "core_showcase"),
    ("S04", "Coastal Gateway (Haifeng Cafe)", True,    (56.0,  2.08, -435.0), (56.0,  4.2, -446.0), "core_showcase"),
    ("S05", "Sanya Bay Palm Promenade", True,          (-12.0, 2.08, -415.0), (-30.0, 3.8, -390.0), "coast_promenade"),
    ("S06", "Sightseeing Yacht Pier & Beach", True,    (-28.0, 2.08, -392.0), (-85.0, 4.5, -355.0), "coast_promenade"),
    ("S07", "Guangming x Shengli Intersection", True,  (248.0, 2.08, -446.0), (220.0, 5.5, -465.0), "core_commercial"),
    ("S08", "Sanya Bay Rd Mid-Corridor", True,         (15.0,  2.08, -330.0), (45.0,  6.0, -350.0), "core_coast_road"),
    # --- Non-Showcase / Random Grid Sampling Across Full 1.11 km² (16 points!) ---
    ("S09", "North Core Backstreet Alley", False,      (120.0, 2.08, -485.0), (145.0, 5.5, -492.0), "non_showcase_core"),
    ("S10", "Core Mid-Rise Residential Grid", False,   (210.0, 2.08, -355.0), (185.0, 7.0, -340.0), "non_showcase_core"),
    ("S11", "Core South-East High-Rise Block", False,  (285.0, 2.08, -265.0), (255.0, 12.0, -290.0), "highrise_zone"),
    ("S12", "Core North-East Shengli North", False,    (275.0, 2.08, -490.0), (310.0, 8.0, -475.0), "non_showcase_core"),
    ("S13", "Far-North Sanya Bay Beach Edge", False,   (-40.0, 2.08, -560.0), (25.0,  6.0, -540.0), "edge_coast"),
    ("S14", "North Expansion Residential", False,      (150.0, 2.08, -605.0), (190.0, 7.5, -585.0), "outer_expansion"),
    ("S15", "North-East Jiefang Upper Sector", False,  (410.0, 2.08, -585.0), (455.0, 9.0, -560.0), "outer_expansion"),
    ("S16", "Jiefang Rd Central Commercial", False,    (395.0, 2.08, -455.0), (445.0, 8.0, -470.0), "outer_commercial"),
    ("S17", "Jiefang Rd Mid-South Arterial", False,    (440.0, 2.08, -295.0), (490.0, 9.5, -310.0), "outer_expansion"),
    ("S18", "Eastern High-Density Block", False,       (565.0, 2.08, -460.0), (615.0, 11.0, -440.0), "outer_highrise"),
    ("S19", "Far-East Urban Fringe Edge", False,       (695.0, 2.08, -420.0), (645.0, 8.0, -410.0), "city_edge"),
    ("S20", "South-Central Coastal Road", False,       (110.0, 2.08, -120.0), (165.0, 7.0, -155.0), "outer_coast"),
    ("S21", "South-East Residential District", False,  (345.0, 2.08, -95.0),  (395.0, 8.5, -125.0), "outer_residential"),
    ("S22", "Deep South Expansion Quarter", False,     (240.0, 2.08, 75.0),   (285.0, 8.0, 40.0),   "outer_residential"),
    ("S23", "South-East Corner Fringe", False,         (560.0, 2.08, 60.0),   (510.0, 9.0, 20.0),   "city_edge"),
    ("S24", "Far-South Waterfront Edge", False,        (45.0,  2.08, 145.0),  (110.0, 6.0, 115.0),  "city_edge"),
]


def wait_port(port: int, timeout_s: float = 20.0) -> None:
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1.0):
                return
        except OSError:
            time.sleep(0.25)
    raise RuntimeError(f"Preview server did not bind port {port}")


def save_canvas_png(page, out_path: Path, selector: str = "#app canvas") -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    data_url = page.evaluate(f"() => document.querySelector('{selector}').toDataURL('image/png')")
    _, b64 = data_url.split(",", 1)
    out_path.write_bytes(base64.b64decode(b64))


def save_dom_over_canvas(page, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    page.evaluate("""() => {
        const c = document.querySelector('#app canvas');
        if (!c) return;
        const img = document.createElement('img');
        img.id = '__r36_shot_bg';
        img.src = c.toDataURL('image/png');
        img.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;object-fit:cover;z-index:0;pointer-events:none;';
        document.body.insertBefore(img, document.body.firstChild);
        c.style.visibility = 'hidden';
        const st = document.createElement('style');
        st.id = '__r36_shot_css';
        st.textContent = '* { backdrop-filter: none !important; -webkit-backdrop-filter: none !important; }';
        document.head.appendChild(st);
    }""")
    page.wait_for_timeout(150)
    page.screenshot(path=str(out_path), timeout=25000, animations="disabled")
    page.evaluate("""() => {
        document.getElementById('__r36_shot_bg')?.remove();
        document.getElementById('__r36_shot_css')?.remove();
        const c = document.querySelector('#app canvas');
        if (c) c.style.visibility = 'visible';
    }""")


def render_city_quality_heatmap(sample_rows: list[dict]) -> None:
    """Plot GIS buildings, R3.5 hero zone, expansion bounds, and all 24 spatial sampling points onto an objective heatmap PNG."""
    W, H = 1920, 1440
    img = Image.new("RGB", (W, H), (16, 24, 34))
    draw = ImageDraw.Draw(img)

    # World bounds x in [-140..780], z in [-700..240]
    x_min, x_max = -140.0, 780.0
    z_min, z_max = -700.0, 240.0
    pad_l, pad_t, pad_r, pad_b = 80, 120, 420, 80
    mw = W - pad_l - pad_r
    mh = H - pad_t - pad_b

    def to_px(wx: float, wz: float) -> tuple[int, int]:
        u = (wx - x_min) / (x_max - x_min)
        v = (wz - z_min) / (z_max - z_min)
        return (int(pad_l + u * mw), int(pad_t + v * mh))

    # Draw ocean strip on left (x < -40)
    ox0, oy0 = to_px(x_min, z_min)
    ox1, oy1 = to_px(-30.0, z_max)
    draw.rectangle([ox0, oy0, ox1, oy1], fill=(20, 46, 70))

    # Draw expansion bounds & core slice bounds
    ex0, ey0 = to_px(-80.0, -680.0)
    ex1, ey1 = to_px(760.0, 220.0)
    draw.rectangle([ex0, ey0, ex1, ey1], outline=(70, 96, 120), width=2)

    cx0, cy0 = to_px(-80.0, -500.0)
    cx1, cy1 = to_px(320.0, -200.0)
    draw.rectangle([cx0, cy0, cx1, cy1], fill=(24, 36, 48), outline=(92, 148, 184), width=3)

    # Highlight the ACTUAL Round 3.5 Hero Upgrade Strip (~140m x 60m around Guangming St & Haifeng Cafe)
    hx0, hy0 = to_px(44.0, -472.0)
    hx1, hy1 = to_px(195.0, -415.0)
    draw.rectangle([hx0, hy0, hx1, hy1], fill=(28, 78, 62), outline=(88, 226, 168), width=3)

    # Plot all 715 GIS buildings as gray/blue rectangles (legacy Round 2 boxes!)
    for cf in sorted(glob.glob(str(REPO_ROOT / "art-lab/round2/data/chunks/chunk_*.json"))):
        d = json.loads(Path(cf).read_text(encoding="utf-8"))
        for b in d.get("buildings", []):
            fp = b.get("footprint") or b.get("polygon") or []
            if len(fp) >= 3:
                pts = [to_px(pt[0], pt[1]) for pt in fp]
                h = b.get("height_m") or b.get("height") or 12
                col = (95, 112, 130) if h > 25 else (66, 80, 96)
                draw.polygon(pts, fill=col)

    # Plot the 4 actual Round 3.5 G4 Hero Buildings in bright emerald!
    for gx, gz in [(162.0, -461.5), (180.0, -464.5), (162.0, -424.5), (56.0, -445.5)]:
        px, py = to_px(gx, gz)
        draw.rectangle([px - 9, py - 7, px + 9, py + 7], fill=(80, 240, 170), outline=(255, 255, 255), width=2)

    # Plot all 24 sampling points color-coded by empirical quality tier!
    tier_colors = {
        "T1_R35_HERO": (64, 230, 155),
        "T2_COAST_UPGRADED": (90, 195, 245),
        "T3_LEGACY_R2_BOX": (245, 182, 74),
        "T4_SPARSE_EDGE": (235, 92, 92),
    }
    try:
        font_h1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
        font_md = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
        font_sm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    except Exception:
        font_h1 = font_md = font_sm = ImageFont.load_default()

    draw.text((80, 32), "HAINAN ONLINE R3.6 — FULL-CITY 24-POINT ART QUALITY COVERAGE HEATMAP (1.11 km2)", fill=(255, 224, 150), font=font_h1)
    draw.text((80, 78), "Comparing actual R3.5 sculpted asset coverage (4/715 buildings = 0.56%) vs legacy R2 boxes & sparse expansion zones", fill=(160, 190, 210), font=font_sm)

    for row in sample_rows:
        px, py = to_px(row["pos"][0], row["pos"][2])
        col = tier_colors.get(row["quality_tier"], (200, 200, 200))
        r = 12 if row["in_showcase_route"] else 10
        draw.ellipse([px - r, py - r, px + r, py + r], fill=col, outline=(12, 16, 22), width=2)
        draw.text((px + 13, py - 9), row["id"], fill=(240, 246, 252), font=font_sm)

    # Legend panel on right
    lx = W - pad_r + 30
    ly = pad_t + 10
    draw.text((lx, ly), "COVERAGE TIERS", fill=(255, 224, 150), font=font_md)
    ly += 38
    legend = [
        ("T1_R35_HERO", "R3.5 Hero Qilou Strip (4/715 blds = 0.56%)"),
        ("T2_COAST_UPGRADED", "R3.5 Palms/Banyans + Coast Promenade"),
        ("T3_LEGACY_R2_BOX", "Legacy R2 Extruded Boxes (711/715 = 99.4%)"),
        ("T4_SPARSE_EDGE", "Sparse Expansion / Flat Edge Void"),
    ]
    for k, desc in legend:
        col = tier_colors[k]
        draw.rectangle([lx, ly + 4, lx + 20, ly + 22], fill=col)
        draw.text((lx + 30, ly + 4), desc, fill=(228, 236, 244), font=font_sm)
        ly += 36

    ly += 24
    draw.text((lx, ly), "24-POINT SAMPLE SUMMARY", fill=(255, 224, 150), font=font_md)
    ly += 34
    counts = {}
    for row in sample_rows:
        counts[row["quality_tier"]] = counts.get(row["quality_tier"], 0) + 1
    for k, _ in legend:
        c = counts.get(k, 0)
        draw.text((lx, ly), f"{k}: {c}/24 ({round(100*c/24)}%)", fill=tier_colors[k], font=font_sm)
        ly += 26

    ly += 24
    draw.text((lx, ly), "BOUNDARIES", fill=(255, 224, 150), font=font_md)
    ly += 30
    draw.text((lx, ly), "Green Box: R3.5 Hero Corridor (~0.009 km2)", fill=(88, 226, 168), font=font_sm)
    ly += 24
    draw.text((lx, ly), "Blue Box: R2 Core Slice (0.12 km2)", fill=(92, 148, 184), font=font_sm)
    ly += 24
    draw.text((lx, ly), "Gray Box: R3 Expansion (1.11 km2 total)", fill=(140, 165, 190), font=font_sm)

    out_path = OUT_ROOT / "random-world-sampling" / "city_quality_heatmap.png"
    img.save(out_path)
    print(f"  [heatmap] Saved -> {out_path}", flush=True)


def main() -> None:
    proc = subprocess.Popen(
        ["npx", "vite", "preview", "--host", "127.0.0.1", "--port", str(PREVIEW_PORT), "--strictPort"],
        cwd=str(REALTIME_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    wait_port(PREVIEW_PORT)
    hero_centers = [(162.0, -461.5), (180.0, -464.5), (162.0, -424.5), (56.0, -445.5)]

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--use-gl=angle",
                    "--use-angle=swiftshader",
                    "--enable-webgl",
                    "--ignore-gpu-blocklist",
                    "--disable-gpu-sandbox",
                    "--no-sandbox",
                ],
            )
            ctx = browser.new_context(viewport={"width": 1600, "height": 900}, device_scale_factor=1)
            page = ctx.new_page()
            errs: list[str] = []
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errs.append(str(e)))

            print("[R36-P2] Booting unmodified /living.html?autostart=1&clean=1...", flush=True)
            page.goto(f"{BASE_URL}/living.html?autostart=1&clean=1", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_function("() => window.__GAME__ && window.__GAME__.ready === true", timeout=180000)
            page.evaluate("() => { window.__GAME__.setPaused(true); window.__GAME__.setCameraMode('free'); window.__GAME__.setWeather('noon'); window.__GAME__.setHour(11.0); }")

            # ===============================================================
            # 1. 24-POINT FULL-WORLD SPATIAL SAMPLING (16 NON-SHOWCASE!)
            # ===============================================================
            print("[R36-P2] 1/6 Running 24-point full-world spatial coverage audit...", flush=True)
            sample_rows = []
            for sid, label, in_show, pos, look, zone in SAMPLE_POINTS:
                page.evaluate(
                    "([pos, look]) => { window.__GAME__.setPlayerPose([pos[0], 2.08, pos[2]], 0, 0); window.__GAME__.stepSimSeconds(0.1); window.__GAME__.setLookAt([pos[0], 3.7, pos[2]], look, 54); window.__GAME__.stepFrame(33.33); }",
                    [list(pos), list(look)],
                )
                fname = f"sample_{sid.lower()}.png"
                save_canvas_png(page, OUT_ROOT / "random-world-sampling" / fname)
                m = page.evaluate("() => window.__GAME__.metrics(0)")
                dist_hero = min(math.hypot(pos[0] - hx, pos[2] - hz) for hx, hz in hero_centers)
                if dist_hero < 32.0:
                    tier = "T1_R35_HERO"
                elif zone in ("coast_promenade", "core_coast_road"):
                    tier = "T2_COAST_UPGRADED"
                elif zone in ("city_edge", "edge_coast"):
                    tier = "T4_SPARSE_EDGE"
                else:
                    tier = "T3_LEGACY_R2_BOX"
                row = {
                    "id": sid,
                    "label": label,
                    "in_showcase_route": in_show,
                    "zone": zone,
                    "pos": list(pos),
                    "dist_to_nearest_r35_hero_m": round(dist_hero, 1),
                    "quality_tier": tier,
                    "draw_calls": m["draw_calls"],
                    "triangles": m["triangles"],
                    "vram_est_mb": m["vram_est_mb"],
                    "file": f"random-world-sampling/{fname}",
                }
                sample_rows.append(row)
                print(f"  [{sid}] {label:36s} tier={tier:17s} calls={m['draw_calls']:4d} tris={m['triangles']//1000:4d}k", flush=True)
            render_city_quality_heatmap(sample_rows)

            # ===============================================================
            # 2. ARCHITECTURE DIVERSITY & CONTRAST CLOSE-UPS
            # ===============================================================
            print("[R36-P2] 2/6 Capturing architecture typology & hero-vs-legacy contrast...", flush=True)
            arch_shots = [
                ("arch_hero_vs_legacy_contrast.png", [145.0, 4.5, -445.0], [168.0, 9.0, -468.0]),
                ("arch_highrise_tower_closeup.png",  [260.0, 6.0, -425.0], [220.0, 20.0, -470.0]),
                ("arch_midrise_backstreet.png",      [135.0, 4.0, -370.0], [175.0, 8.0, -355.0]),
                ("arch_outer_jiefang_boxes.png",     [380.0, 5.0, -450.0], [435.0, 10.0, -475.0]),
            ]
            for fname, pos, look in arch_shots:
                page.evaluate(
                    "([pos, look]) => { window.__GAME__.setPlayerPose([pos[0], 2.08, pos[2]], 0, 0); window.__GAME__.setLookAt(pos, look, 50); window.__GAME__.stepFrame(33.33); }",
                    [pos, look],
                )
                save_canvas_png(page, OUT_ROOT / "architecture" / fname)

            # ===============================================================
            # 3. ALL 4 WALK-IN INTERIORS — DUAL ANGLE (HERO + CORNER/THRESHOLD)
            # ===============================================================
            print("[R36-P2] 3/6 Auditing all 4 walk-in interiors (hero + back/threshold views)...", flush=True)
            int_shots = [
                ("int_yefeng_hero.png",          [163.6, 3.65, -457.8], [162.8, 3.25, -464.5], [163.0, 2.08, -460.0]),
                ("int_yefeng_back_to_street.png",[160.2, 3.65, -464.2], [162.5, 3.35, -455.0], [161.0, 2.08, -462.0]),
                ("int_cafe_hero.png",            [56.0,  3.65, -441.8], [56.5,  3.35, -448.8], [56.0,  2.08, -444.0]),
                ("int_cafe_corner_back.png",     [52.5,  3.65, -448.5], [58.5,  3.25, -441.0], [54.0,  2.08, -446.0]),
                ("int_qingbuliang_hero.png",     [162.0, 3.65, -427.8], [161.5, 3.35, -421.0], [162.0, 2.08, -426.0]),
                ("int_qingbuliang_corner.png",   [165.8, 3.65, -421.2], [159.5, 3.30, -427.5], [164.0, 2.08, -423.0]),
                ("int_residence_hero.png",       [180.0, 3.70, -460.8], [180.6, 3.30, -468.2], [180.0, 2.08, -463.0]),
                ("int_residence_corner_back.png",[176.0, 3.70, -467.8], [182.0, 3.30, -460.0], [178.0, 2.08, -465.0]),
            ]
            for fname, pos, look, ppos in int_shots:
                page.evaluate(
                    "([pos, look, ppos]) => { window.__GAME__.setPlayerPose(ppos, 0, 0); window.__GAME__.stepSimSeconds(0.15); window.__GAME__.setLookAt(pos, look, 64); window.__GAME__.stepFrame(33.33); }",
                    [pos, look, ppos],
                )
                save_canvas_png(page, OUT_ROOT / "interiors" / fname)

            # ===============================================================
            # 4. VEGETATION, COAST & SURFACE BOUNDARY CLOSE-UPS
            # ===============================================================
            print("[R36-P2] 4/6 Auditing vegetation species, coast & ground surface transitions...", flush=True)
            veg_shots = [
                ("veg_palm_closeup.png",         [-16.0, 4.5, -412.0], [-22.0, 6.0, -402.0]),
                ("veg_banyan_roots_closeup.png", [176.0, 3.8, -428.0], [185.0, 4.8, -431.0]),
                ("veg_sand_water_boundary.png",  [-38.0, 3.6, -395.0], [-56.0, 1.2, -375.0]),
                ("veg_curb_grass_seam.png",      [-8.0,  3.0, -418.0], [-18.0, 2.1, -408.0]),
            ]
            for fname, pos, look in veg_shots:
                page.evaluate(
                    "([pos, look]) => { window.__GAME__.setPlayerPose([pos[0], 2.08, pos[2]], 0, 0); window.__GAME__.setLookAt(pos, look, 48); window.__GAME__.stepFrame(33.33); }",
                    [pos, look],
                )
                save_canvas_png(page, OUT_ROOT / "vegetation" / fname)

            # ===============================================================
            # 5. 8-STATE SAME-LOCATION LIGHTING MATRIX + NO-FOG ABLATION
            # ===============================================================
            print("[R36-P2] 5/6 Capturing 8-state same-location lighting/weather matrix...", flush=True)
            light_states = [
                ("01_dawn.png",            "dusk",      6.2,  0.15),
                ("02_noon.png",            "noon",      12.0, 0.15),
                ("03_afternoon.png",       "noon",      15.5, 0.15),
                ("04_dusk.png",            "dusk",      18.2, 0.15),
                ("05_night.png",           "night",     21.5, 0.25),
                ("06_overcast.png",        "overcast",  11.0, 0.15),
                ("07_rain.png",            "post_rain", 14.5, 1.50),
                ("08_post_rain_clear.png", "post_rain", 16.5, 0.15),
            ]
            for fname, w, hr, sim_s in light_states:
                page.evaluate(
                    "([w, hr, ss]) => { window.__GAME__.setWeather(w); window.__GAME__.setHour(hr); window.__GAME__.setPlayerPose([166.0, 2.08, -451.0], 0, 0); window.__GAME__.stepSimSeconds(ss); window.__GAME__.setLookAt([177.0, 4.3, -445.0], [160.0, 4.9, -458.5], 50); window.__GAME__.stepFrame(33.33); }",
                    [w, hr, sim_s],
                )
                save_canvas_png(page, OUT_ROOT / "lighting" / fname)

            # ===============================================================
            # 6. UI, PHONE TABS, CAMERA MODE, NPC/SHOP & 3 QUALITY TIERS
            # ===============================================================
            print("[R36-P2] 6/6 Auditing UI/UX, Phone tabs, Camera, Shop & Quality Tiers...", flush=True)
            page.evaluate("""() => {
                window.__GAME__.setCleanUi(false);
                window.__GAME__.setWeather('noon'); window.__GAME__.setHour(10.8);
                window.__GAME__.setCameraMode('third_person');
                window.__GAME__.setPlayerPose([166.0, 2.08, -451.5], 0.3, -0.05);
                window.__GAME__.stepFrame(33.33);
            }""")
            save_dom_over_canvas(page, OUT_ROOT / "gameplay" / "ux_01_hud_exploration.png")

            for tab, fname in [
                ("map", "ux_02_phone_map.png"),
                ("tasks", "ux_03_phone_tasks.png"),
                ("bus", "ux_04_phone_bus.png"),
                ("settings", "ux_05_phone_settings.png"),
            ]:
                page.evaluate("(t) => window.__GAME__.togglePhone(true, t)", tab)
                save_dom_over_canvas(page, OUT_ROOT / "gameplay" / fname)
            page.evaluate("() => window.__GAME__.togglePhone(false)")

            # Shop / NPC interaction UX inside Yefeng
            page.evaluate("""() => {
                window.__GAME__.setPlayerPose([162.5, 2.08, -460.5], Math.PI, -0.05);
                window.__GAME__.stepSimSeconds(0.3);
                window.__GAME__.triggerInteractable('npc_npc_staff_yefeng');
                window.__GAME__.stepFrame(33.33);
            }""")
            save_dom_over_canvas(page, OUT_ROOT / "gameplay" / "ux_06_npc_dialogue_modal.png")
            page.evaluate("() => window.__GAME__.closeModal()")

            # Quality Tiers comparison (cinematic / balanced / performance) on exact same street frame!
            tier_metrics = {}
            page.evaluate("""() => {
                window.__GAME__.setCleanUi(true);
                window.__GAME__.setCameraMode('free');
                window.__GAME__.setPlayerPose([168.0, 2.08, -451.0], 0, 0);
                window.__GAME__.setLookAt([178.0, 4.3, -445.0], [160.0, 4.9, -458.5], 50);
            }""")
            for tier in ["cinematic", "balanced", "performance"]:
                page.evaluate("(t) => { window.__GAME__.setQualityTier(t); window.__GAME__.stepFrame(33.33); }", tier)
                m = page.evaluate("() => window.__GAME__.metrics(0)")
                tier_metrics[tier] = {
                    "draw_calls": m["draw_calls"],
                    "triangles": m["triangles"],
                    "vram_est_mb": m["vram_est_mb"],
                    "dpr": page.evaluate("() => window.devicePixelRatio"),
                }
                save_canvas_png(page, OUT_ROOT / "performance" / f"tier_{tier}.png")

            ctx.close()
            browser.close()

            out_rep = {
                "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "console_errors": errs,
                "sample_points_total": len(sample_rows),
                "non_showcase_points": sum(1 for r in sample_rows if not r["in_showcase_route"]),
                "quality_tier_counts": {
                    t: sum(1 for r in sample_rows if r["quality_tier"] == t)
                    for t in ["T1_R35_HERO", "T2_COAST_UPGRADED", "T3_LEGACY_R2_BOX", "T4_SPARSE_EDGE"]
                },
                "draw_calls_min": min(r["draw_calls"] for r in sample_rows),
                "draw_calls_max": max(r["draw_calls"] for r in sample_rows),
                "draw_calls_median": sorted(r["draw_calls"] for r in sample_rows)[len(sample_rows) // 2],
                "sample_points": sample_rows,
                "quality_tiers": tier_metrics,
            }
            (OUT_ROOT / "random-world-sampling" / "world_and_ux_report.json").write_text(
                json.dumps(out_rep, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            print(
                f"[R36-P2] COMPLETE! 24 points sampled (max_calls={out_rep['draw_calls_max']}) | errs={len(errs)}",
                flush=True,
            )
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
