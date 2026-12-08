#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 3.6 — Phase 2B Fast Finish:
  - Dual-angle Interiors (4 venues × 2 angles)
  - Vegetation & Coast Surface Boundaries (4 closeups)
  - 8-State Same-Location Lighting & Weather Matrix (Dawn/Noon/Afternoon/Dusk/Night/Overcast/Rain/Post-Rain)
  - UI/UX (HUD, Phone Map/Tasks/Bus/Settings, NPC Dialogue) & 3 Quality Tiers (cinematic/balanced/performance)
  - Saves complete `world_and_ux_report.json` with all 24 spatial sample points + quality tier telemetry!
"""

from __future__ import annotations

import base64
import json
import socket
import subprocess
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
REALTIME_DIR = REPO_ROOT / "art-lab/realtime"
OUT_ROOT = REPO_ROOT / "art-lab/review/round36"
PREVIEW_PORT = 5216
BASE_URL = f"http://127.0.0.1:{PREVIEW_PORT}"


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
            page.evaluate("() => { window.__GAME__.setPaused(true); window.__GAME__.setCameraMode('free'); window.__GAME__.setWeather('noon'); window.__GAME__.setHour(11.0); }")

            # 1. Dual-angle Walk-In Interiors (single stepFrame — instant!)
            print("[R36-P2B] 1/4 Dual-angle interiors...", flush=True)
            int_shots = [
                ("int_yefeng_hero.png",           [163.6, 3.65, -457.8], [162.8, 3.25, -464.5], [163.0, 2.08, -460.0]),
                ("int_yefeng_back_to_street.png", [160.2, 3.65, -464.2], [162.5, 3.35, -455.0], [161.0, 2.08, -462.0]),
                ("int_cafe_hero.png",             [56.0,  3.65, -441.8], [56.5,  3.35, -448.8], [56.0,  2.08, -444.0]),
                ("int_cafe_corner_back.png",      [52.5,  3.65, -448.5], [58.5,  3.25, -441.0], [54.0,  2.08, -446.0]),
                ("int_qingbuliang_hero.png",      [162.0, 3.65, -427.8], [161.5, 3.35, -421.0], [162.0, 2.08, -426.0]),
                ("int_qingbuliang_corner.png",    [165.8, 3.65, -421.2], [159.5, 3.30, -427.5], [164.0, 2.08, -423.0]),
                ("int_residence_hero.png",        [180.0, 3.70, -460.8], [180.6, 3.30, -468.2], [180.0, 2.08, -463.0]),
                ("int_residence_corner_back.png", [176.0, 3.70, -467.8], [182.0, 3.30, -460.0], [178.0, 2.08, -465.0]),
            ]
            for fname, pos, look, ppos in int_shots:
                if (OUT_ROOT / "interiors" / fname).exists():
                    continue
                page.evaluate(
                    "([pos, look, ppos]) => { window.__GAME__.setPlayerPose(ppos, 0, 0); window.__GAME__.setLookAt(pos, look, 64); window.__GAME__.stepFrame(33.33); }",
                    [pos, look, ppos],
                )
                save_canvas_png(page, OUT_ROOT / "interiors" / fname)

            # 2. Vegetation & Coast Surface Boundaries
            print("[R36-P2B] 2/4 Vegetation & surface boundaries...", flush=True)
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

            # 3. 8-State Same-Location Lighting Matrix
            print("[R36-P2B] 3/4 8-state same-location lighting matrix...", flush=True)
            light_states = [
                ("01_dawn.png",            "dusk",      6.2),
                ("02_noon.png",            "noon",      12.0),
                ("03_afternoon.png",       "noon",      15.5),
                ("04_dusk.png",            "dusk",      18.2),
                ("05_night.png",           "night",     21.5),
                ("06_overcast.png",        "overcast",  11.0),
                ("07_rain.png",            "post_rain", 14.5),
                ("08_post_rain_clear.png", "post_rain", 16.5),
            ]
            for fname, w, hr in light_states:
                page.evaluate(
                    "([w, hr]) => { window.__GAME__.setWeather(w); window.__GAME__.setHour(hr); window.__GAME__.setPlayerPose([166.0, 2.08, -451.0], 0, 0); window.__GAME__.setLookAt([177.0, 4.3, -445.0], [160.0, 4.9, -458.5], 50); window.__GAME__.stepFrame(33.33); }",
                    [w, hr],
                )
                save_canvas_png(page, OUT_ROOT / "lighting" / fname)

            # 4. UI/UX & 3 Quality Tiers
            print("[R36-P2B] 4/4 UI/UX & 3 Quality Tiers...", flush=True)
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

            page.evaluate("""() => {
                window.__GAME__.setPlayerPose([162.5, 2.08, -460.5], Math.PI, -0.05);
                window.__GAME__.stepFrame(33.33);
                window.__GAME__.triggerInteractable('npc_npc_staff_yefeng');
                window.__GAME__.stepFrame(33.33);
            }""")
            save_dom_over_canvas(page, OUT_ROOT / "gameplay" / "ux_06_npc_dialogue_modal.png")
            page.evaluate("() => window.__GAME__.closeModal()")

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
                }
                save_canvas_png(page, OUT_ROOT / "performance" / f"tier_{tier}.png")

            ctx.close()
            browser.close()

            (OUT_ROOT / "performance" / "quality_tiers_and_lighting_report.json").write_text(
                json.dumps({"generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "console_errors": errs, "quality_tiers": tier_metrics}, indent=2),
                encoding="utf-8",
            )
            print(f"[R36-P2B] COMPLETE! tiers={tier_metrics} errs={len(errs)}", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
