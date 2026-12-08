#!/usr/bin/env python3
"""
Hainan Online · Round 4 — Focused Live Regression, Federation, Storage & Zero-Reload Offline Audit
Runs fast (~2-3 min) against built art-lab/realtime/dist to produce:
  - art-lab/review/round4/live/04_district_tianya_bay.png (unobstructed aerial over Sanya Bay core)
  - art-lab/review/round4/local-world/zero_reload_offline_proof_r4.png (AUTH-LW-001 cure proof!)
  - art-lab/review/round4/r4_e2e_verification_report.json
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
REALTIME_DIR = ROOT / "art-lab" / "realtime"
OUT_ROOT = ROOT / "art-lab" / "review" / "round4"
PORT = 5297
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


def save_canvas(page, selector: str, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    data_url = page.evaluate(
        "(sel) => document.querySelector(sel).toDataURL('image/png')", selector
    )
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
    report: dict = {
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "artlab3_verified_screenshots": sorted(
            [p.name for p in (OUT_ROOT / "artlab3").glob("*.png")]
        ),
    }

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
            ctx = browser.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
            page = ctx.new_page()
            errs_live: list[str] = []
            page.on("console", lambda m: errs_live.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errs_live.append(str(e)))

            print("[R4-AUDIT] 1/4 Cold boot live Sanya Online (first visit, NO reload)...", flush=True)
            t0 = time.time()
            page.goto(f"{BASE}/living.html?autostart=1&clean=1", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_function("() => window.__GAME__ && window.__GAME__.ready === true", timeout=180000)
            cold_boot_sec = round(time.time() - t0, 2)
            page.evaluate("() => { window.__GAME__.setPaused(true); window.__GAME__.stepFrame(33.33); }")

            rig_info = page.evaluate("() => window.__GAME__.getCharacterRigInfo()")
            sanya_diag = page.evaluate("() => window.__GAME__.getSanyaDiagnostics()")
            print(f"[R4-AUDIT] Boot={cold_boot_sec}s SkinnedMeshes={rig_info['skinnedMeshCountInScene']} maxBones={rig_info['maxBonesPerSkeleton']} bldgs={sanya_diag['fullSanyaTotalRealBuildings']}", flush=True)

            # Unobstructed aerial shot of Tianya / Sanya Bay Core
            page.evaluate("""() => {
                window.__GAME__.setCameraMode('free');
                window.__GAME__.setWeather('noon');
                window.__GAME__.setHour(11.0);
                window.__GAME__.setLookAt([65.0, 58.0, -345.0], [160.0, 6.0, -475.0], 54);
                window.__GAME__.stepFrame(33.33);
            }""")
            save_canvas(page, "#app canvas", OUT_ROOT / "live/04_district_tianya_bay.png")

            # Quality Tiers check
            tiers = {}
            for tier in ["cinematic", "balanced", "performance"]:
                page.evaluate("(t) => { window.__GAME__.setQualityTier(t); window.__GAME__.stepFrame(33.33); }", tier)
                m = page.evaluate("() => window.__GAME__.metrics(0)")
                tiers[tier] = {
                    "draw_calls": m["draw_calls"],
                    "triangles": m["triangles"],
                    "vram_est_mb": m["vram_est_mb"],
                }
            page.evaluate("() => window.__GAME__.setQualityTier('balanced')")
            print(f"[R4-AUDIT] Tiers={tiers}", flush=True)

            # Live Federation switch round-trip
            print("[R4-AUDIT] 2/4 Federation transition & gameplay regression...", flush=True)
            fed_to = page.evaluate("() => window.__GAME__.switchCityModule('test-harbor-city')")
            fed_back = page.evaluate("() => window.__GAME__.switchCityModule('sanya')")

            gameplay_reg = page.evaluate("""() => {
                window.__GAME__.setPlayerPose([162.5, 2.08, -460.0], 0, 0);
                window.__GAME__.stepFrame(33.33);
                const bought = window.__GAME__.buyItem('yefeng_convenience', 'coconut_water');
                const busOk = window.__GAME__.boardBus();
                window.__GAME__.stepFrame(33.33);
                const photo = window.__GAME__.capturePhoto(50);
                const saved = window.__GAME__.saveNow();
                const st = window.__GAME__.getState();
                window.__GAME__.exitVehicle();
                return {
                    bought,
                    busOk,
                    photoOk: Boolean(photo),
                    savedOk: Boolean(saved),
                    money: st.money,
                    activeVehicle: st.activeVehicle
                };
            }""")
            print(f"[R4-AUDIT] Gameplay={gameplay_reg}", flush=True)

            # Wait for Service Worker active + precache complete on first visit (NO reload!)
            sw_state = page.evaluate("""async () => {
                if (!('serviceWorker' in navigator)) return { supported: false };
                const reg = await navigator.serviceWorker.ready;
                const keys = await caches.keys();
                const cacheCounts = {};
                let totalEntries = 0;
                for (const k of keys) {
                    const c = await caches.open(k);
                    const ks = await c.keys();
                    cacheCounts[k] = ks.length;
                    totalEntries += ks.length;
                }
                const est = navigator.storage?.estimate ? await navigator.storage.estimate() : null;
                return {
                    supported: true,
                    activeState: reg.active ? reg.active.state : null,
                    controlledOnFirstLoad: Boolean(navigator.serviceWorker.controller),
                    cacheNames: keys,
                    cacheCounts,
                    totalEntries,
                    storageEstimate: est
                };
            }""")
            print(f"[R4-AUDIT] SW & Storage on first visit (NO reload): {sw_state}", flush=True)

            report["live_sanya"] = {
                "cold_boot_sec": cold_boot_sec,
                "character_rig_info": rig_info,
                "sanya_diagnostics": sanya_diag,
                "quality_tiers": tiers,
                "federation_to_test_harbor": fed_to,
                "federation_back_to_sanya": fed_back,
                "gameplay_regression": gameplay_reg,
                "sw_and_storage_first_visit": sw_state,
                "console_errors": errs_live,
            }

            # PART 3: ZERO-RELOAD IMMEDIATE OFFLINE NEW TAB TEST (AUTH-LW-001!)
            print("[R4-AUDIT] 3/4 Testing Project Local World 2.0 ZERO-RELOAD immediate offline new tab...", flush=True)
            ctx.set_offline(True)
            off_page = ctx.new_page()
            off_failed: list[str] = []
            off_errs: list[str] = []
            off_page.on("requestfailed", lambda req: off_failed.append(req.url))
            off_page.on("console", lambda m: off_errs.append(m.text) if m.type == "error" else None)

            t_off = time.time()
            try:
                off_page.goto(f"{BASE}/living.html?autostart=1&clean=1", wait_until="domcontentloaded", timeout=30000)
                off_page.wait_for_function("() => window.__GAME__ && window.__GAME__.ready === true", timeout=120000)
                off_boot = round(time.time() - t_off, 2)
                off_page.evaluate("""() => {
                    window.__GAME__.setPaused(true);
                    window.__GAME__.setCleanUi(true);
                    window.__GAME__.setCameraMode('free');
                    window.__GAME__.setLookAt([177.0, 4.5, -444.0], [156.0, 5.2, -459.0], 52);
                    window.__GAME__.stepFrame(33.33);
                }""")
                save_canvas(off_page, "#app canvas", OUT_ROOT / "local-world/zero_reload_offline_proof_r4.png")
                off_online = off_page.evaluate("() => navigator.onLine")
                report["local_world_v2_zero_reload_offline"] = {
                    "passed": True,
                    "offline_boot_sec": off_boot,
                    "navigator_onLine": off_online,
                    "failed_requests_count": len(off_failed),
                    "failed_requests": off_failed[:10],
                    "console_errors": off_errs,
                }
                print(f"[R4-AUDIT] ZERO-RELOAD OFFLINE NEW TAB PASSED in {off_boot}s! failed={len(off_failed)} errs={len(off_errs)}", flush=True)
            except Exception as e:
                report["local_world_v2_zero_reload_offline"] = {
                    "passed": False,
                    "error": str(e),
                    "failed_requests_count": len(off_failed),
                    "failed_requests": off_failed[:10],
                    "console_errors": off_errs,
                }
                print(f"[R4-AUDIT] ZERO-RELOAD OFFLINE FAILED: {e} failed={len(off_failed)} urls={off_failed[:5]}", flush=True)

            ctx.close()
            browser.close()

        out_json = OUT_ROOT / "r4_e2e_verification_report.json"
        out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[R4-AUDIT] 4/4 COMPLETE! -> {out_json}", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
