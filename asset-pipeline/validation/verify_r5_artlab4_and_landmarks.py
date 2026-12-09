#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 5 — Script A: Art Lab 4.0, Upgraded R5 Character/Vehicle & Sanya Landmarks Real WebGL2 Verification.
"""
from __future__ import annotations

import base64
import json
import socket
import subprocess
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
REALTIME_DIR = ROOT / "art-lab/realtime"
OUT_ROOT = ROOT / "art-lab/review/round5"
PORT = 5301
BASE = f"http://127.0.0.1:{PORT}"


def wait_port(port: int, timeout: float = 30.0) -> None:
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1.0):
                return
        except OSError:
            time.sleep(0.25)
    raise RuntimeError(f"Port {port} did not open")


def save_canvas(page, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    data_url = page.evaluate("() => document.querySelector('#canvas-host canvas').toDataURL('image/png')")
    _, b64 = data_url.split(",", 1)
    out_path.write_bytes(base64.b64decode(b64))


def main() -> None:
    proc = subprocess.Popen(
        ["npx", "vite", "preview", "--host", "127.0.0.1", "--port", str(PORT), "--strictPort"],
        cwd=str(REALTIME_DIR),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    wait_port(PORT)
    errs: list[str] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--disable-gpu-sandbox", "--no-sandbox"],
            )
            ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
            page = ctx.new_page()
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errs.append(str(e)))

            print("[R5-LAB4] Booting Art Lab 4.0...", flush=True)
            page.goto(f"{BASE}/artlab4.html", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_function("() => window.__ARTLAB4__ && window.__ARTLAB4__.ready === true", timeout=60000)
            page.wait_for_timeout(500)

            # 1. Capture 6 Iconic Landmarks across all 4 Districts (Studio 01)
            lm_shots = [
                (0, "lm_01_yazhou_ancient_gate.png"),
                (1, "lm_02_haitang_dutyfree.png"),
                (2, "lm_03_sanya_hsr_station.png"),
                (3, "lm_04_luhuitou_peak.png"),
                (4, "lm_05_phoenix_airport.png"),
                (5, "lm_06_dadonghai_plaza.png"),
            ]
            for idx, fname in lm_shots:
                page.evaluate("(i) => window.__ARTLAB4__.loadAssetIndex(i)", idx)
                page.wait_for_timeout(400)
                save_canvas(page, OUT_ROOT / "landmarks" / fname)
                print(f"[R5-LAB4] Captured landmark {fname}", flush=True)

            # 2. Capture Upgraded R5 Character (smooth hip/shoulder skinning) & Curved Sedan (Studio 02)
            page.evaluate("async () => { await window.__ARTLAB4__.selectStudioById('02'); }")
            page.wait_for_timeout(450)
            save_canvas(page, OUT_ROOT / "assets/r5_char_player_smooth.png")
            page.evaluate("() => window.__ARTLAB4__.setSkeletonVisible(true)")
            page.wait_for_timeout(250)
            save_canvas(page, OUT_ROOT / "assets/r5_char_player_skeleton.png")
            page.evaluate("async () => { window.__ARTLAB4__.setSkeletonVisible(false); await window.__ARTLAB4__.loadAssetIndex(2); }")
            page.wait_for_timeout(400)
            save_canvas(page, OUT_ROOT / "assets/r5_sedan_aerodynamic.png")
            page.evaluate("async () => { await window.__ARTLAB4__.loadAssetIndex(4); }")
            page.wait_for_timeout(400)
            save_canvas(page, OUT_ROOT / "assets/r5_city_bus.png")

            # 3. Capture Art Lab 4.0 Production Studios (03 Coverage, 04 Typology, 05 Roads, 08 Defect Atlas)
            for sid, fname in [
                ("03", "artlab4_studio03_coverage.png"),
                ("04", "artlab4_studio04_typology.png"),
                ("05", "artlab4_studio05_roads.png"),
                ("08", "artlab4_studio08_defect_atlas.png"),
            ]:
                page.evaluate("(s) => window.__ARTLAB4__.selectStudioById(s)", sid)
                page.wait_for_timeout(600)
                page.screenshot(path=str(OUT_ROOT / "assets" / fname), timeout=25000, animations="disabled")

            ctx.close()
            browser.close()

        (OUT_ROOT / "assets/r5_artlab4_report.json").write_text(
            json.dumps({"passed": len(errs) == 0, "console_errors": errs, "landmarks_captured": len(lm_shots)}, indent=2),
            encoding="utf-8",
        )
        print(f"[R5-LAB4] DONE! console_errors={len(errs)}", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
