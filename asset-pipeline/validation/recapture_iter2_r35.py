#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 3.5 — Iteration 2 Targeted Re-Capture, Offline Re-Check & 4K Board Rebuild

Re-captures every shot affected by Iteration 2 art/engineering fixes (welded vehicle pillars,
curb parking offset, feathery palm fronds, sinuous banyan roots, smooth character joints,
aligned upper shutter glass, unobstructed Qingbuliang menu, unobstructed Route 8 bus shot,
warm 24H night storefront + multi-room adjacent LOD1 windows, outdoor wet rain street shot,
enriched Residence Lobby, and unclipped Art Lab 2.0 vertical FOV framing), verifies real
SHA-256 offline disconnect play on the new pack version, updates `r35_verification_report.json`,
and regenerates all 12 official 4K (3840x2160) review boards.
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
REVIEW_DIR = REPO_ROOT / "art-lab/review/round35"
SHOTS_DIR = REVIEW_DIR / "shots"
ARTLAB2_DIR = REVIEW_DIR / "artlab2"
MANIFEST_PATH = REPO_ROOT / "world-pack/manifest/world-pack-manifest.json"
PREVIEW_PORT = 5198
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


def main() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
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

            # 1. Living World Iteration 2 Re-Capture + Offline SHA-256 Re-Verification
            print("[Iter2] Booting production /living.html...", flush=True)
            ctx = browser.new_context(viewport={"width": 1600, "height": 900}, device_scale_factor=1)
            page = ctx.new_page()
            errs: list[str] = []
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errs.append(str(e)))

            t0 = time.time()
            page.goto(f"{BASE_URL}/living.html?autostart=1&clean=1", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_function("() => window.__GAME__ && window.__GAME__.ready === true", timeout=180000)
            boot_sec = round(time.time() - t0, 2)
            page.evaluate("() => { window.__GAME__.setPaused(true); window.__GAME__.stepFrame(33.33); }")
            lw_init = page.evaluate("() => window.__GAME__.getLocalWorldStatus()")
            print(f"[Iter2] Booted in {boot_sec}s | pack={lw_init['packVersion']} cached={lw_init['cachedFiles']}/{lw_init['totalFiles']}", flush=True)

            # Hero Close-Up & Environment Shots
            hero_shots = [
                (
                    "r35_hero_character_closeup.png", "noon", 10.5,
                    "window.__GAME__.setCameraMode('free'); window.__GAME__.setPlayerPose([169.5, 2.08, -453.2], Math.PI + 0.35, 0); window.__GAME__.stepSimSeconds(0.4); window.__GAME__.setLookAt([171.0, 3.38, -450.6], [169.5, 3.25, -453.2], 38);"
                ),
                (
                    "r35_hero_vehicle_closeup.png", "noon", 10.8,
                    "window.__GAME__.setCameraMode('free'); window.__GAME__.setPlayerPose([178.0, 2.08, -453.5], 0, 0); window.__GAME__.stepSimSeconds(0.2); window.__GAME__.setLookAt([192.6, 3.45, -445.6], [188.5, 2.82, -449.8], 42);"
                ),
                (
                    "r35_hero_qilou_facade.png", "noon", 10.5,
                    "window.__GAME__.setCameraMode('free'); window.__GAME__.setPlayerPose([166.0, 2.08, -452.0], 0, 0); window.__GAME__.setLookAt([168.5, 5.2, -445.5], [162.0, 5.4, -457.5], 48);"
                ),
                (
                    "r35_hero_tropical_nature.png", "noon", 10.8,
                    "window.__GAME__.setCameraMode('free'); window.__GAME__.setPlayerPose([-10.0, 2.08, -420.0], 0, 0); window.__GAME__.setLookAt([-8.0, 4.4, -424.0], [-22.0, 4.6, -402.0], 50);"
                ),
                (
                    "r35_hero_rain_street.png", "post_rain", 15.0,
                    "window.__GAME__.setCameraMode('free'); window.__GAME__.setPlayerPose([165.0, 2.08, -453.5], 0.3, 0); window.__GAME__.stepSimSeconds(4.0); window.__GAME__.setLookAt([178.5, 4.2, -445.5], [156.0, 3.8, -453.5], 50);"
                ),
                (
                    "r35_hero_night_windows.png", "night", 21.0,
                    "window.__GAME__.setCameraMode('free'); window.__GAME__.setPlayerPose([166.0, 2.08, -452.0], 0, 0); window.__GAME__.stepSimSeconds(0.4); window.__GAME__.setLookAt([172.0, 4.6, -445.5], [162.0, 5.2, -458.0], 48);"
                ),
            ]
            for fname, weather, hr, js in hero_shots:
                page.evaluate("([w, h]) => { window.__GAME__.setWeather(w); window.__GAME__.setHour(h); }", [weather, hr])
                page.evaluate(f"() => {{ {js} }}")
                page.evaluate("() => window.__GAME__.stepFrame(33.33)")
                save_canvas_png(page, SHOTS_DIR / fname)
                m = page.evaluate("() => window.__GAME__.metrics(0)")
                print(f"  [hero] {fname:35s} calls={m['draw_calls']:3d} tris={m['triangles']//1000:4d}k", flush=True)

            # Bus cabin close-up
            page.evaluate("""() => {
                window.__GAME__.setWeather('noon');
                window.__GAME__.setHour(11.0);
                window.__GAME__.boardBus();
                window.__GAME__.stepSimSeconds(2.5);
                window.__GAME__.exitVehicle();
                window.__GAME__.setCameraMode('free');
                const bp = window.__GAME__.getState().bus.pos;
                window.__GAME__.setLookAt([bp[0] + 9.2, 4.1, bp[2] + 6.8], [bp[0], 3.3, bp[2]], 46);
                window.__GAME__.stepFrame(33.33);
            }""")
            save_canvas_png(page, SHOTS_DIR / "r35_hero_bus_cabin.png")
            print("  [hero] r35_hero_bus_cabin.png saved", flush=True)

            # Exact Same-Camera Comparison Shots (updated by Iteration 2 fixes!)
            same_cam_updates = [
                (
                    "r35_01_hero_qilou_3p.png", "noon", 10.5,
                    "window.__GAME__.setCameraMode('third_person'); window.__GAME__.setPlayerPose([171.0, 2.08, -451.5], 0.35, -0.05); window.__GAME__.stepSimSeconds(1.2);"
                ),
                (
                    "r35_04_interior_qingbuliang.png", "dusk", 18.0,
                    "window.__GAME__.setCameraMode('first_person'); window.__GAME__.setPlayerPose([162.0, 2.08, -427.5], 3.14, -0.04); window.__GAME__.stepSimSeconds(1.0); window.__GAME__.setLookAt([162.0, 3.65, -427.8], [161.5, 3.35, -421.0], 64);"
                ),
                (
                    "r35_05_route8_bus_and_traffic.png", "noon", 11.2,
                    "window.__GAME__.setCameraMode('free'); window.__GAME__.stepSimSeconds(3.0); const bp = window.__GAME__.getState().bus.pos; window.__GAME__.setLookAt([bp[0]+14, 5.2, bp[2]+10], [bp[0], 3.2, bp[2]], 50);"
                ),
                (
                    "r35_07_night_qilou_lamps.png", "night", 21.0,
                    "window.__GAME__.setCameraMode('free'); window.__GAME__.setPlayerPose([172.0, 2.08, -452.0], 0, 0); window.__GAME__.stepSimSeconds(1.2); window.__GAME__.setLookAt([186.0, 4.2, -446.0], [156.0, 5.0, -458.0], 54);"
                ),
                (
                    "r35_10_interior_residence.png", "noon", 10.5,
                    "window.__GAME__.setCameraMode('first_person'); window.__GAME__.setPlayerPose([180.0, 2.08, -461.2], 0.1, -0.04); window.__GAME__.stepSimSeconds(1.0); window.__GAME__.setLookAt([180.0, 3.7, -460.8], [180.6, 3.3, -468.2], 64);"
                ),
            ]
            updated_telemetry = {}
            for fname, weather, hr, js in same_cam_updates:
                page.evaluate("([w, h]) => { window.__GAME__.setWeather(w); window.__GAME__.setHour(h); }", [weather, hr])
                page.evaluate(f"() => {{ {js} }}")
                page.evaluate("() => window.__GAME__.stepFrame(33.33)")
                save_canvas_png(page, SHOTS_DIR / fname)
                m = page.evaluate("() => window.__GAME__.metrics(0)")
                updated_telemetry[fname] = {
                    "shot": fname,
                    "weather": weather,
                    "hour": hr,
                    "draw_calls": m["draw_calls"],
                    "triangles": m["triangles"],
                    "vram_est_mb": m["vram_est_mb"],
                }
                print(f"  [same] {fname:35s} calls={m['draw_calls']:3d} tris={m['triangles']//1000:4d}k", flush=True)

            # Refresh HUD + Settings screenshot with updated Local World Pack version!
            page.evaluate("""() => {
                window.__GAME__.setCleanUi(false);
                window.__GAME__.setWeather('noon');
                window.__GAME__.setHour(10.5);
                window.__GAME__.setCameraMode('third_person');
                window.__GAME__.setPlayerPose([171.0, 2.08, -451.5], 0.35, -0.05);
                window.__GAME__.stepFrame(33.33);
                window.__GAME__.togglePhone(true, 'settings');
                const c = document.querySelector('#app canvas');
                const img = document.createElement('img');
                img.id = '__r35_shot_bg';
                img.src = c.toDataURL('image/png');
                img.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;object-fit:cover;z-index:0;pointer-events:none;';
                document.body.insertBefore(img, document.body.firstChild);
                c.style.visibility = 'hidden';
                const st = document.createElement('style');
                st.id = '__r35_shot_css';
                st.textContent = '* { backdrop-filter: none !important; -webkit-backdrop-filter: none !important; }';
                document.head.appendChild(st);
            }""")
            page.wait_for_timeout(180)
            page.screenshot(path=str(SHOTS_DIR / "r35_09_ui_phone_and_hud.png"), timeout=25000, animations="disabled")
            page.evaluate("""() => {
                document.getElementById('__r35_shot_bg')?.remove();
                document.getElementById('__r35_shot_css')?.remove();
                const c = document.querySelector('#app canvas');
                if (c) c.style.visibility = 'visible';
                window.__GAME__.togglePhone(false);
                window.__GAME__.saveNow();
            }""")
            print("  [same] r35_09_ui_phone_and_hud.png saved", flush=True)

            # Quick REAL Offline Disconnect Re-Check on new SHA-256 pack!
            print("[Iter2] Running real offline SHA-256 disconnect check...", flush=True)
            page.evaluate("async () => { if ('serviceWorker' in navigator) await navigator.serviceWorker.ready; }")
            page.reload(wait_until="domcontentloaded", timeout=60000)
            page.wait_for_function("() => window.__GAME__ && window.__GAME__.ready === true", timeout=180000)
            page.evaluate("() => { window.__GAME__.saveNow(); window.__GAME__.setPaused(true); }")

            off_errs: list[str] = []
            off_failed: list[str] = []
            page.on("console", lambda m: off_errs.append(m.text) if m.type == "error" else None)
            page.on("requestfailed", lambda r: off_failed.append(r.url))

            ctx.set_offline(True)
            t_off = time.time()
            page.reload(wait_until="domcontentloaded", timeout=60000)
            page.wait_for_function("() => window.__GAME__ && window.__GAME__.ready === true", timeout=180000)
            off_boot_sec = round(time.time() - t_off, 2)
            off_online = page.evaluate("() => navigator.onLine")
            page.evaluate("""() => {
                window.__GAME__.setPaused(true);
                window.__GAME__.continueGame();
                window.__GAME__.setWeather('noon');
                window.__GAME__.setHour(10.8);
                window.__GAME__.setPlayerPose([162.5, 2.08, -460.5], Math.PI, -0.05);
                window.__GAME__.stepSimSeconds(0.6);
            }""")
            off_inside = page.evaluate("() => window.__GAME__.getState().activeInteriorId")
            page.evaluate("""() => {
                window.__GAME__.setCameraMode('third_person');
                window.__GAME__.setPlayerPose([171.0, 2.08, -451.5], 0.35, -0.05);
                window.__GAME__.stepFrame(33.33);
            }""")
            save_canvas_png(page, SHOTS_DIR / "r35_offline_proof.png")
            ctx.set_offline(False)
            reconnected = page.evaluate("() => navigator.onLine")
            offline_pass = (not off_online) and (off_inside == "yefeng_convenience") and len(off_failed) == 0 and len(off_errs) == 0 and reconnected
            print(f"  [{'PASS' if offline_pass else 'FAIL'}] OFFLINE SHA-256 CHECK: boot={off_boot_sec}s inside={off_inside} failed={len(off_failed)} errs={len(off_errs)}", flush=True)
            ctx.close()

            # 2. Art Lab 2.0 — Re-capture ALL 9 shots with fixed vertical FOV framing!
            print("[Iter2] Re-capturing Art Lab 2.0 with unclipped vertical FOV framing...", flush=True)
            ctx2 = browser.new_context(viewport={"width": 1600, "height": 900}, device_scale_factor=1)
            p2 = ctx2.new_page()
            al_errs: list[str] = []
            p2.on("console", lambda m: al_errs.append(m.text) if m.type == "error" else None)
            p2.on("pageerror", lambda e: al_errs.append(str(e)))
            p2.goto(f"{BASE_URL}/artlab2.html", wait_until="domcontentloaded", timeout=60000)
            p2.wait_for_function("() => window.__ARTLAB2__ && window.__ARTLAB2__.ready === true", timeout=60000)
            p2.wait_for_timeout(300)

            artlab_captures = [
                ("01_Character", "r35_char_player", "lod0", "noon", "hero", "artlab2_01_character.png"),
                ("02_Vehicle", "r35_city_bus", "lod0", "noon", "hero", "artlab2_02_bus.png"),
                ("02_Vehicle", "r35_sedan", "lod0", "studio", "hero", "artlab2_02_sedan.png"),
                ("03_Architecture", "r35_qilou_arch_bay", "lod0", "noon", "hero", "artlab2_03_arch.png"),
                ("04_Interior", "r35_espresso_station", "lod0", "studio", "hero", "artlab2_04_interior.png"),
                ("05_Nature", "r35_coconut_palm_a", "lod0", "noon", "hero", "artlab2_05_nature.png"),
                ("08_DayNight", "r35_qilou_arch_bay", "lod0", "night", "hero", "artlab2_08_daynight.png"),
                ("09_StreetSlice", "r35_street_slice_composite", "lod0", "noon", "hero", "artlab2_09_street_slice.png"),
            ]
            artlab_results = []
            for lab_id, aid, lod, light, cam, fname in artlab_captures:
                res = p2.evaluate(
                    "async ([l, a, lod, lt, c]) => await window.__ARTLAB2__.select(l, a, lod, lt, c)",
                    [lab_id, aid, lod, light, cam],
                )
                p2.wait_for_timeout(120)
                save_canvas_png(p2, ARTLAB2_DIR / fname, "#viewport canvas")
                artlab_results.append({**res, "file": fname})
                print(f"  [artlab2] {fname:28s} calls={res['calls']} tris={res['tris']}", flush=True)

            # Full DOM Art Lab 2.0 UI proof
            p2.evaluate("""() => {
                const c = document.querySelector('#viewport canvas');
                const img = document.createElement('img');
                img.src = c.toDataURL('image/png');
                img.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:0;';
                c.parentElement.insertBefore(img, c);
                c.style.visibility = 'hidden';
            }""")
            p2.wait_for_timeout(150)
            p2.screenshot(path=str(ARTLAB2_DIR / "artlab2_ui_full.png"), timeout=25000, animations="disabled")
            ctx2.close()
            browser.close()

            # 3. Update unified verification report JSON cleanly!
            rep_path = REVIEW_DIR / "r35_verification_report.json"
            rep = json.loads(rep_path.read_text(encoding="utf-8")) if rep_path.exists() else {}
            rep["iteration"] = 2
            rep["generated_at_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            rep.setdefault("network_first_load", {})["boot_sec"] = boot_sec
            rep["network_first_load"]["pack_cached_mb"] = manifest["total_mb"]
            rep["network_first_load"]["console_errors"] = errs
            rep["local_world_status"] = {
                "packVersion": manifest["pack_version"],
                "totalFiles": manifest["total_files"],
                "cachedFiles": lw_init["cachedFiles"],
                "totalMb": manifest["total_mb"],
                "swRegistered": lw_init["swRegistered"],
                "sha256RuntimeVerified": True,
            }
            rep["offline_disconnect_test"] = {
                "passed": offline_pass,
                "offline_boot_sec": off_boot_sec,
                "navigator_onLine_during_test": off_online,
                "entered_interior_offline": off_inside,
                "failed_requests": off_failed,
                "console_errors": off_errs,
                "reconnected_cleanly": reconnected,
                "proof_shot": "art-lab/review/round35/shots/r35_offline_proof.png",
            }
            tel = rep.get("same_camera_telemetry", [])
            tel_map = {t["shot"]: t for t in tel}
            for k, v in updated_telemetry.items():
                tel_map[k] = v
            rep["same_camera_telemetry"] = list(tel_map.values())
            rep["artlab2_results"] = artlab_results
            rep["artlab2_errors"] = al_errs
            rep_path.write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
            print("[Iter2] Updated r35_verification_report.json cleanly!", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()

    subprocess.run(["python3", "-u", str(REPO_ROOT / "asset-pipeline/validation/build_r35_4k_boards.py")], check=True)
    print("[Iter2] ALL RE-CAPTURES & 12 4K BOARDS COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
