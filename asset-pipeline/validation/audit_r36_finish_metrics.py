#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 3.6 — Finish Remaining Metrics, UX Modal, Quality Tiers,
Raw Flat-Light Ablation, and Upgraded 715-Building GIS City Quality Heatmap.
Strictly read-only against the audited commit 6733601f5597c439e3a828380184794ad4364ba3.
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
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
REALTIME_DIR = REPO_ROOT / "art-lab/realtime"
OUT_ROOT = REPO_ROOT / "art-lab/review/round36"
PREVIEW_PORT = 5218
BASE_URL = f"http://127.0.0.1:{PREVIEW_PORT}"

SAMPLE_POINTS = [
    ("S01", "Guangming St Hero Qilou (Yefeng)", True,  (166.0, 2.08, -448.0), (162.0, 4.5, -459.0), "core_showcase"),
    ("S02", "Guangming St Residence & Bus Lane", True, (186.0, 2.08, -448.0), (180.0, 4.5, -462.0), "core_showcase"),
    ("S03", "Guangming St South (Qingbuliang)", True,  (162.0, 2.08, -438.0), (162.0, 4.2, -425.0), "core_showcase"),
    ("S04", "Coastal Gateway (Haifeng Cafe)", True,    (56.0,  2.08, -435.0), (56.0,  4.2, -446.0), "core_showcase"),
    ("S05", "Sanya Bay Palm Promenade", True,          (-12.0, 2.08, -415.0), (-30.0, 3.8, -390.0), "coast_promenade"),
    ("S06", "Sightseeing Yacht Pier & Beach", True,    (-28.0, 2.08, -392.0), (-85.0, 4.5, -355.0), "coast_promenade"),
    ("S07", "Guangming x Shengli Intersection", True,  (248.0, 2.08, -446.0), (220.0, 5.5, -465.0), "core_commercial"),
    ("S08", "Sanya Bay Rd Mid-Corridor", True,         (15.0,  2.08, -330.0), (45.0,  6.0, -350.0), "core_coast_road"),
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

HERO_CENTERS = [
    (162.0, -461.0),  # Yefeng Convenience
    (180.0, -464.0),  # Residence Lobby
    (162.0, -424.0),  # Qingbuliang Eatery
    (56.0,  -445.0),  # Haifeng Cafe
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


def save_canvas_png(page, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    data_url = page.evaluate("() => document.querySelector('#app canvas').toDataURL('image/png')")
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
    page.wait_for_timeout(120)
    page.screenshot(path=str(out_path), timeout=25000, animations="disabled")
    page.evaluate("""() => {
        document.getElementById('__r36_shot_bg')?.remove();
        document.getElementById('__r36_shot_css')?.remove();
        const c = document.querySelector('#app canvas');
        if (c) c.style.visibility = 'visible';
    }""")


def classify_tier(sid: str, dist_m: float, zone: str) -> str:
    if sid in ("S01", "S02", "S03", "S04"):
        return "T1_R35_HERO"
    if sid in ("S05", "S06", "S08"):
        return "T2_COAST_UPGRADED"
    if sid in ("S13", "S19", "S23", "S24"):
        return "T4_SPARSE_EDGE"
    return "T3_LEGACY_R2_BOX"


def render_upgraded_heatmap(sample_rows: list[dict]) -> None:
    """Plot ALL 715 GIS building footprints (`footprint_xz`), 4 R3.5 hero storefronts, and all 24 spatial sampling points."""
    W, H = 1920, 1440
    img = Image.new("RGB", (W, H), (14, 21, 30))
    draw = ImageDraw.Draw(img)

    x_min, x_max = -140.0, 780.0
    z_min, z_max = -700.0, 240.0
    pad_l, pad_t, pad_r, pad_b = 70, 120, 440, 70
    mw = W - pad_l - pad_r
    mh = H - pad_t - pad_b

    def to_px(wx: float, wz: float) -> tuple[int, int]:
        u = (wx - x_min) / (x_max - x_min)
        v = (wz - z_min) / (z_max - z_min)
        return (int(pad_l + u * mw), int(pad_t + v * mh))

    # Ocean on west
    ox0, oy0 = to_px(x_min, z_min)
    ox1, oy1 = to_px(-30.0, z_max)
    draw.rectangle([ox0, oy0, ox1, oy1], fill=(18, 44, 68))

    # Expansion bounds & R2 core bounds
    ex0, ey0 = to_px(-80.0, -680.0)
    ex1, ey1 = to_px(760.0, 220.0)
    draw.rectangle([ex0, ey0, ex1, ey1], outline=(76, 102, 126), width=2)

    cx0, cy0 = to_px(-80.0, -500.0)
    cx1, cy1 = to_px(320.0, -200.0)
    draw.rectangle([cx0, cy0, cx1, cy1], fill=(22, 34, 46), outline=(88, 152, 198), width=3)

    # Plot ALL 715 GIS building footprints!
    bldg_count = 0
    for cf in sorted(glob.glob(str(REPO_ROOT / "art-lab/round2/data/chunks/chunk_*.json"))):
        d = json.loads(Path(cf).read_text(encoding="utf-8"))
        for b in d.get("buildings", []):
            fp = b.get("footprint_xz") or []
            if len(fp) >= 3:
                pts = [to_px(pt[0], pt[1]) for pt in fp]
                h = b.get("height_m") or 12
                col = (146, 114, 72) if h > 24 else (92, 106, 122)
                draw.polygon(pts, fill=col, outline=(52, 62, 74))
                bldg_count += 1

    # Highlight the tiny ~0.009 km2 R3.5 hero storefront strip
    hx0, hy0 = to_px(44.0, -474.0)
    hx1, hy1 = to_px(196.0, -412.0)
    draw.rectangle([hx0, hy0, hx1, hy1], outline=(56, 232, 158), width=4)
    for hx, hz in HERO_CENTERS:
        px, py = to_px(hx, hz)
        draw.rectangle([px - 9, py - 9, px + 9, py + 9], fill=(56, 232, 158), outline=(255, 255, 255), width=2)

    tier_colors = {
        "T1_R35_HERO": (56, 232, 158),
        "T2_COAST_UPGRADED": (68, 186, 246),
        "T3_LEGACY_R2_BOX": (244, 178, 62),
        "T4_SPARSE_EDGE": (238, 86, 86),
    }

    for r in sample_rows:
        px, py = to_px(r["pos"][0], r["pos"][2])
        col = tier_colors[r["tier"]]
        draw.ellipse([px - 10, py - 10, px + 10, py + 10], fill=col, outline=(12, 16, 22), width=2)
        draw.text((px + 13, py - 7), f"{r['id']} ({r['draw_calls']}dc)", fill=(238, 244, 248))

    # Title & Legend
    draw.text((70, 32), "HAINAN ONLINE R3.6 — FULL-CITY 24-POINT ART QUALITY & 715-BUILDING GIS HEATMAP (1.11 km2)", fill=(246, 224, 156))
    draw.text((70, 62), f"Plotted {bldg_count} GIS footprints: ONLY 4 buildings (0.56%, green squares) mount R3.5 sculpted Qilou GLBs; 711/715 (99.4%) remain legacy R2 boxes.", fill=(164, 192, 214))

    lx = W - pad_r + 28
    y = 140
    draw.text((lx, y), "COVERAGE TIERS (24 SAMPLES)", fill=(246, 224, 156))
    y += 34
    counts = {k: sum(1 for r in sample_rows if r["tier"] == k) for k in tier_colors}
    legend = [
        ("T1_R35_HERO", f"R3.5 Hero Qilou Strip: {counts['T1_R35_HERO']}/24 (17%)"),
        ("T2_COAST_UPGRADED", f"Coast / Palms Promenade: {counts['T2_COAST_UPGRADED']}/24 (12%)"),
        ("T3_LEGACY_R2_BOX", f"Legacy R2 Extruded Boxes: {counts['T3_LEGACY_R2_BOX']}/24 (54%)"),
        ("T4_SPARSE_EDGE", f"Sparse Expansion / Void: {counts['T4_SPARSE_EDGE']}/24 (17%)"),
    ]
    for k, label in legend:
        draw.rectangle([lx, y, lx + 18, y + 18], fill=tier_colors[k])
        draw.text((lx + 28, y + 2), label, fill=(228, 236, 242))
        y += 32

    y += 24
    draw.text((lx, y), "GIS FOOTPRINTS (715 TOTAL)", fill=(246, 224, 156))
    y += 30
    draw.rectangle([lx, y, lx + 18, y + 18], fill=(56, 232, 158), outline=(255, 255, 255))
    draw.text((lx + 28, y + 2), "4 R3.5 G4 Hero Storefronts (0.56%)", fill=(228, 236, 242))
    y += 28
    draw.rectangle([lx, y, lx + 18, y + 18], fill=(146, 114, 72))
    draw.text((lx + 28, y + 2), "Legacy R2 High-Rise (>24m) Boxes", fill=(228, 236, 242))
    y += 28
    draw.rectangle([lx, y, lx + 18, y + 18], fill=(92, 106, 122))
    draw.text((lx + 28, y + 2), "Legacy R2 Mid/Low-Rise Boxes", fill=(228, 236, 242))

    y += 38
    draw.text((lx, y), "KEY AUDIT FINDINGS", fill=(246, 224, 156))
    y += 28
    notes = [
        "- 16/24 (66.7%) outside R3.5 showcase",
        "- 17/24 (70.8%) in Legacy Box / Void",
        "- Green Hero Strip: ~0.009 km2 (0.8%)",
        "- Blue R2 Core Slice: 0.12 km2 (10.8%)",
        "- Gray Full World: 1.11 km2 (100%)",
        "- Ground DrawCalls: 43 .. 1,512",
    ]
    for line in notes:
        draw.text((lx, y), line, fill=(190, 210, 226))
        y += 24

    out = OUT_ROOT / "random-world-sampling" / "city_quality_heatmap.png"
    img.save(out)
    print(f"[R36-FIN] Saved upgraded heatmap with {bldg_count} GIS footprints -> {out}", flush=True)


def main() -> None:
    proc = subprocess.Popen(
        ["npx", "vite", "preview", "--host", "127.0.0.1", "--port", str(PREVIEW_PORT), "--strictPort"],
        cwd=str(REALTIME_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    wait_port(PREVIEW_PORT)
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

            page.goto(f"{BASE_URL}/living.html?autostart=1&clean=1", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_function("() => window.__GAME__ && window.__GAME__.ready === true", timeout=180000)
            page.evaluate("() => { window.__GAME__.setPaused(true); window.__GAME__.setCameraMode('free'); }")

            # 1. Finish lighting/08_post_rain_clear.png + raw flat-light long-view comparison (09 & 10)
            print("[R36-FIN] 1/4 Lighting ablation & post-rain clear...", flush=True)
            if not (OUT_ROOT / "lighting" / "08_post_rain_clear.png").exists():
                page.evaluate("() => { window.__GAME__.setWeather('post_rain'); window.__GAME__.setHour(16.5); window.__GAME__.setPlayerPose([166.0, 2.08, -451.0], 0, 0); window.__GAME__.setLookAt([177.0, 4.3, -445.0], [160.0, 4.9, -458.5], 50); window.__GAME__.stepFrame(33.33); }")
                save_canvas_png(page, OUT_ROOT / "lighting" / "08_post_rain_clear.png")

            # Long-view skyline ablation: Noon (clear sun) vs Overcast (raw flat diffuse without sun/shadow drama)
            page.evaluate("() => { window.__GAME__.setWeather('noon'); window.__GAME__.setHour(12.2); window.__GAME__.setPlayerPose([166.0, 2.08, -451.0], 0, 0); window.__GAME__.setLookAt([140.0, 14.0, -430.0], [260.0, 12.0, -455.0], 56); window.__GAME__.stepFrame(33.33); }")
            save_canvas_png(page, OUT_ROOT / "lighting" / "09_long_view_clear_noon.png")
            page.evaluate("() => { window.__GAME__.setWeather('overcast'); window.__GAME__.setHour(12.2); window.__GAME__.setLookAt([140.0, 14.0, -430.0], [260.0, 12.0, -455.0], 56); window.__GAME__.stepFrame(33.33); }")
            save_canvas_png(page, OUT_ROOT / "lighting" / "10_long_view_overcast_flat_ablation.png")

            # 2. NPC Dialogue Modal (ux_06)
            print("[R36-FIN] 2/4 NPC Dialogue Modal...", flush=True)
            page.evaluate("""() => {
                window.__GAME__.setCleanUi(false);
                window.__GAME__.setWeather('noon'); window.__GAME__.setHour(10.8);
                window.__GAME__.setCameraMode('third_person');
                window.__GAME__.setPlayerPose([162.5, 2.08, -460.5], Math.PI, -0.05);
                window.__GAME__.stepFrame(33.33);
                window.__GAME__.triggerInteractable('npc_npc_staff_yefeng');
                window.__GAME__.stepFrame(33.33);
            }""")
            save_dom_over_canvas(page, OUT_ROOT / "gameplay" / "ux_06_npc_dialogue_modal.png")
            page.evaluate("() => window.__GAME__.closeModal()")

            # 3. 3 Quality Tiers (cinematic / balanced / performance)
            print("[R36-FIN] 3/4 3 Quality Tiers...", flush=True)
            tier_metrics = {}
            page.evaluate("""() => {
                window.__GAME__.setCleanUi(true);
                window.__GAME__.setCameraMode('free');
                window.__GAME__.setWeather('noon'); window.__GAME__.setHour(10.8);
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
                }
                save_canvas_png(page, OUT_ROOT / "performance" / f"tier_{tier}.png")

            page.evaluate("() => window.__GAME__.setQualityTier('balanced')")

            # 4. Log exact telemetry across all 24 spatial sampling points
            print("[R36-FIN] 4/4 Collecting exact 24-point telemetry...", flush=True)
            sample_rows = []
            for sid, name, is_show, pos, look, zone in SAMPLE_POINTS:
                page.evaluate(
                    "([pos, look]) => { window.__GAME__.setPlayerPose(pos, 0, 0); window.__GAME__.setLookAt([pos[0], pos[1]+1.55, pos[2]], look, 54); window.__GAME__.stepFrame(33.33); }",
                    [list(pos), list(look)],
                )
                m = page.evaluate("() => window.__GAME__.metrics(0)")
                min_dist = min(math.hypot(pos[0] - hx, pos[2] - hz) for hx, hz in HERO_CENTERS)
                tier = classify_tier(sid, min_dist, zone)
                sample_rows.append({
                    "id": sid,
                    "name": name,
                    "in_showcase_corridor": is_show,
                    "zone": zone,
                    "pos": list(pos),
                    "look": list(look),
                    "dist_to_nearest_r35_hero_m": round(min_dist, 1),
                    "tier": tier,
                    "draw_calls": m["draw_calls"],
                    "triangles": m["triangles"],
                    "vram_est_mb": m["vram_est_mb"],
                    "screenshot": f"art-lab/review/round36/random-world-sampling/sample_{sid.lower()}.png",
                })

            ctx.close()
            browser.close()

            # Write JSON reports + upgraded heatmap
            (OUT_ROOT / "performance" / "quality_tiers_and_lighting_report.json").write_text(
                json.dumps({
                    "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "console_errors": errs,
                    "quality_tiers": tier_metrics,
                }, indent=2),
                encoding="utf-8",
            )
            dc_vals = [r["draw_calls"] for r in sample_rows]
            tri_vals = [r["triangles"] for r in sample_rows]
            (OUT_ROOT / "random-world-sampling" / "world_and_ux_report.json").write_text(
                json.dumps({
                    "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "total_samples": len(sample_rows),
                    "non_showcase_samples": sum(1 for r in sample_rows if not r["in_showcase_corridor"]),
                    "non_showcase_pct": round(100.0 * sum(1 for r in sample_rows if not r["in_showcase_corridor"]) / len(sample_rows), 1),
                    "tier_breakdown": {
                        t: sum(1 for r in sample_rows if r["tier"] == t)
                        for t in ["T1_R35_HERO", "T2_COAST_UPGRADED", "T3_LEGACY_R2_BOX", "T4_SPARSE_EDGE"]
                    },
                    "draw_calls_min": min(dc_vals),
                    "draw_calls_median": sorted(dc_vals)[len(dc_vals) // 2],
                    "draw_calls_max": max(dc_vals),
                    "triangles_min": min(tri_vals),
                    "triangles_max": max(tri_vals),
                    "samples": sample_rows,
                }, indent=2),
                encoding="utf-8",
            )
            render_upgraded_heatmap(sample_rows)
            print(f"[R36-FIN] ALL COMPLETE! tiers={tier_metrics} dc_range={min(dc_vals)}..{max(dc_vals)} errs={len(errs)}", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
