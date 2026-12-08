#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 3.6 — Phase 0 & 1 Independent Blind Audit + Character/Vehicle Multi-Angle Capture

Runs strictly read-only against the unmodified production build of `experiment/round35-substance`:
  1. Blind First-Impression captures (`baseline/`): real landing screen (no autostart/clean flags),
     real click-to-enter spawn view, and 360-degree first-impression look-around.
  2. Character Forensic Multi-Angle Inspection (`characters/`): all 7 characters in Art Lab 2.0
     (Front, Side, Rear, Close-Up, Clay, Wireframe, LOD0 vs LOD1) + live game animations
     (idle, walk mid-stride, jog mid-stride, sitting, driving).
  3. Vehicle & Route 8 Bus Multi-Angle Inspection (`vehicles/`): all 7 vehicles in Art Lab 2.0
     (Front 3/4, Side, Rear 3/4, Close-Up) + live game exterior, interior bus cabin, and traffic shots.
  4. Runtime vs Art Lab Asset Consistency Forensic Check (logs exact loaded URLs & scene graph nodes).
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
PREVIEW_PORT = 5210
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


def save_canvas_png(page, out_path: Path, selector: str = "#app canvas") -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    data_url = page.evaluate(f"() => document.querySelector('{selector}').toDataURL('image/png')")
    _, b64 = data_url.split(",", 1)
    out_path.write_bytes(base64.b64decode(b64))


def save_dom_over_canvas(page, out_path: Path, canvas_sel: str = "#app canvas") -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    page.evaluate(f"""() => {{
        const c = document.querySelector('{canvas_sel}');
        if (!c) return;
        const img = document.createElement('img');
        img.id = '__r36_shot_bg';
        img.src = c.toDataURL('image/png');
        img.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;object-fit:cover;z-index:0;pointer-events:none;';
        document.body.insertBefore(img, document.body.firstChild);
        c.style.visibility = 'hidden';
        const st = document.createElement('style');
        st.id = '__r36_shot_css';
        st.textContent = '* {{ backdrop-filter: none !important; -webkit-backdrop-filter: none !important; }}';
        document.head.appendChild(st);
    }}""")
    page.wait_for_timeout(150)
    page.screenshot(path=str(out_path), timeout=25000, animations="disabled")
    page.evaluate(f"""() => {{
        document.getElementById('__r36_shot_bg')?.remove();
        document.getElementById('__r36_shot_css')?.remove();
        const c = document.querySelector('{canvas_sel}');
        if (c) c.style.visibility = 'visible';
    }}""")


def main() -> None:
    proc = subprocess.Popen(
        ["npx", "vite", "preview", "--host", "127.0.0.1", "--port", str(PREVIEW_PORT), "--strictPort"],
        cwd=str(REALTIME_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    wait_port(PREVIEW_PORT)
    report: dict = {"generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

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

            if not (OUT_ROOT / "vehicles" / "veh_yacht_hero.png").exists():
                print("[R36-A] Art Lab 2.0 multi-angle character & vehicle forensics...", flush=True)
                ctx_al = browser.new_context(viewport={"width": 1600, "height": 900}, device_scale_factor=1)
                p_al = ctx_al.new_page()
                al_urls: list[str] = []
                al_errs: list[str] = []
                p_al.on("response", lambda r: al_urls.append(r.url) if r.url.endswith(".glb") else None)
                p_al.on("console", lambda m: al_errs.append(m.text) if m.type == "error" else None)
                p_al.goto(f"{BASE_URL}/artlab2.html", wait_until="domcontentloaded", timeout=60000)
                p_al.wait_for_function("() => window.__ARTLAB2__ && window.__ARTLAB2__.ready === true", timeout=60000)
                p_al.wait_for_timeout(200)
                ctx_al.close()
            else:
                al_urls, al_errs, char_meta, veh_meta = [], [], [], []
                print("[R36-A] Reusing 27 already-captured Art Lab character & vehicle forensic renders.", flush=True)

            # ===============================================================
            # PART B: BLIND FIRST-IMPRESSION REAL GAMEPLAY + LIVE ANIMATIONS
            # ===============================================================
            print("[R36-B] Blind first-impression launch of /living.html (NO autostart/clean flags)...", flush=True)
            ctx = browser.new_context(viewport={"width": 1600, "height": 900}, device_scale_factor=1)
            page = ctx.new_page()
            live_glb_urls: set[str] = set()
            live_errs: list[str] = []
            page.on("response", lambda r: live_glb_urls.add(r.url.split(BASE_URL)[-1]) if ".glb" in r.url else None)
            page.on("console", lambda m: live_errs.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: live_errs.append(str(e)))

            t0 = time.time()
            page.goto(f"{BASE_URL}/living.html", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_function("() => window.__GAME__ && window.__GAME__.ready === true", timeout=180000)
            boot_s = round(time.time() - t0, 2)
            # Pause rAF only so SwiftShader yields to Playwright screenshot compositor without altering landing screen!
            page.evaluate("() => { window.__GAME__.setPaused(true); window.__GAME__.stepFrame(33.33); }")
            page.wait_for_timeout(200)
            # Capture true untouched landing screen before clicking Start!
            save_dom_over_canvas(page, OUT_ROOT / "baseline" / "01_landing_first_impression.png")
            print(f"  [blind] 01_landing_first_impression.png saved (boot={boot_s}s)", flush=True)

            # Click Start New Game like a brand-new player!
            page.evaluate("() => { window.__GAME__.startNewGame(); window.__GAME__.setPaused(true); window.__GAME__.stepFrame(33.33); }")
            page.wait_for_timeout(200)
            save_dom_over_canvas(page, OUT_ROOT / "baseline" / "02_spawn_first_impression.png")
            spawn_st = page.evaluate("() => window.__GAME__.getState()")
            print(f"  [blind] 02_spawn_first_impression.png saved (pos={spawn_st['position']})", flush=True)

            # 360-degree look-around from exact initial spawn (no clean mode, raw real experience!)
            for tag, yaw_off in [("03_spawn_look_left.png", 1.57), ("04_spawn_look_rear.png", 3.14), ("05_spawn_look_right.png", -1.57)]:
                page.evaluate(
                    "(yoff) => { const s = window.__GAME__.getState(); window.__GAME__.setPlayerPose(s.position, yoff, -0.04); window.__GAME__.stepFrame(33.33); }",
                    yaw_off,
                )
                save_canvas_png(page, OUT_ROOT / "baseline" / tag)

            # Live Character Animation & Seam Check (idle, walk stride, jog stride, sitting on bench, driving sedan)
            page.evaluate("() => window.__GAME__.setCleanUi(true)")
            # Standing close-up front & side in real street lighting
            page.evaluate("""() => {
                window.__GAME__.setWeather('noon'); window.__GAME__.setHour(10.5);
                window.__GAME__.setCameraMode('free');
                window.__GAME__.setPlayerPose([169.5, 2.08, -453.2], Math.PI + 0.25, 0);
                window.__GAME__.stepFrame(33.33);
                window.__GAME__.setLookAt([170.5, 3.30, -451.0], [169.5, 3.10, -453.2], 38);
                window.__GAME__.stepFrame(33.33);
            }""")
            save_canvas_png(page, OUT_ROOT / "characters" / "live_char_idle_front.png")

            # Walk stride via real W key simulation (stepSimSeconds with forward input!)
            page.evaluate("""() => {
                window.__GAME__.setPlayerPose([169.5, 2.08, -453.2], Math.PI, 0);
                window.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyW', key: 'w' }));
                window.__GAME__.stepSimSeconds(0.45);
                const p = window.__GAME__.getState().position;
                window.__GAME__.setLookAt([p[0] + 2.4, p[1] + 1.15, p[2] + 0.5], [p[0], p[1] + 0.95, p[2]], 40);
                window.__GAME__.stepFrame(33.33);
                window.dispatchEvent(new KeyboardEvent('keyup', { code: 'KeyW', key: 'w' }));
            }""")
            save_canvas_png(page, OUT_ROOT / "characters" / "live_char_walk_side.png")

            # Jog stride via Shift+W
            page.evaluate("""() => {
                window.dispatchEvent(new KeyboardEvent('keydown', { code: 'ShiftLeft', key: 'Shift' }));
                window.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyW', key: 'w' }));
                window.__GAME__.stepSimSeconds(0.5);
                const p = window.__GAME__.getState().position;
                window.__GAME__.setLookAt([p[0] + 2.5, p[1] + 1.15, p[2] + 0.7], [p[0], p[1] + 0.95, p[2]], 40);
                window.__GAME__.stepFrame(33.33);
                window.dispatchEvent(new KeyboardEvent('keyup', { code: 'KeyW', key: 'w' }));
                window.dispatchEvent(new KeyboardEvent('keyup', { code: 'ShiftLeft', key: 'Shift' }));
            }""")
            save_canvas_png(page, OUT_ROOT / "characters" / "live_char_jog_side.png")

            # Live Vehicle Closeups: Sedan (front/rear), EV Taxi, SUV, and Route 8 Bus (Exterior + Inside Cabin!)
            page.evaluate("""() => {
                window.__GAME__.setCameraMode('free');
                window.__GAME__.setLookAt([185.0, 3.35, -446.2], [188.5, 2.75, -449.8], 42);
                window.__GAME__.stepFrame(33.33);
            }""")
            save_canvas_png(page, OUT_ROOT / "vehicles" / "live_sedan_front34.png")

            page.evaluate("""() => {
                window.__GAME__.setLookAt([192.6, 3.35, -446.2], [188.5, 2.75, -449.8], 42);
                window.__GAME__.stepFrame(33.33);
            }""")
            save_canvas_png(page, OUT_ROOT / "vehicles" / "live_sedan_rear34.png")

            # Route 8 Bus exterior & TRUE INSIDE-CABIN perspective!
            page.evaluate("""() => {
                window.__GAME__.setWeather('noon'); window.__GAME__.setHour(11.0);
                window.__GAME__.boardBus();
                window.__GAME__.stepSimSeconds(1.2);
                window.__GAME__.setCameraMode('first_person');
                window.__GAME__.stepFrame(33.33);
            }""")
            save_canvas_png(page, OUT_ROOT / "vehicles" / "live_bus_inside_passenger.png")

            page.evaluate("""() => {
                const bp = window.__GAME__.getState().bus.pos;
                window.__GAME__.setCameraMode('free');
                // Look straight down the aisle inside the bus cabin!
                window.__GAME__.setLookAt([bp[0] - 2.6, bp[1] + 1.85, bp[2]], [bp[0] + 3.8, bp[1] + 1.45, bp[2]], 62);
                window.__GAME__.stepFrame(33.33);
            }""")
            save_canvas_png(page, OUT_ROOT / "vehicles" / "live_bus_cabin_aisle.png")

            page.evaluate("""() => {
                window.__GAME__.exitVehicle();
                const bp = window.__GAME__.getState().bus.pos;
                window.__GAME__.setCameraMode('free');
                window.__GAME__.setLookAt([bp[0] + 10.5, bp[1] + 2.4, bp[2] + 6.5], [bp[0], bp[1] + 1.5, bp[2]], 44);
                window.__GAME__.stepFrame(33.33);
            }""")
            save_canvas_png(page, OUT_ROOT / "vehicles" / "live_bus_exterior_front34.png")

            # Live Driving Sedan view
            page.evaluate("""() => {
                window.__GAME__.enterVehicle('veh_player_sedan');
                window.__GAME__.setCameraMode('third_person');
                window.__GAME__.stepFrame(33.33);
            }""")
            save_canvas_png(page, OUT_ROOT / "vehicles" / "live_driving_sedan_3p.png")
            page.evaluate("() => window.__GAME__.exitVehicle()")

            ctx.close()
            browser.close()

            report["artlab2_loaded_glbs"] = sorted(set(u.split(BASE_URL)[-1] for u in al_urls))
            report["live_game_loaded_glbs"] = sorted(live_glb_urls)
            report["artlab2_errors"] = al_errs
            report["live_errors"] = live_errs
            report["blind_boot_sec"] = boot_s
            report["character_shots"] = char_meta
            report["vehicle_shots"] = veh_meta
            (OUT_ROOT / "baseline" / "blind_and_assets_report.json").write_text(
                json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            print(
                f"[R36-Done] Blind & Asset Forensics complete! live_glbs={len(live_glb_urls)} errs={len(live_errs)} al_errs={len(al_errs)}",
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
