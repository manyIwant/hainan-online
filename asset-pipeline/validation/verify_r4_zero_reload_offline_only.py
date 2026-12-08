#!/usr/bin/env python3
"""
Fast dedicated Project Local World 2.0 Zero-Reload Immediate Offline New Tab verifier.
Runs in ~45-60s by avoiding extra renders on Tab 1 and focusing strictly on:
  1. First-visit boot of living.html (NO reload!)
  2. Immediate ctx.set_offline(True) -> open new tab -> boot living.html 100% offline!
  3. Capture art-lab/review/round4/local-world/zero_reload_offline_proof_r4.png
  4. Update art-lab/review/round4/r4_e2e_verification_report.json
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
REPORT_PATH = OUT_ROOT / "r4_e2e_verification_report.json"
PORT = 5298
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


def main() -> None:
    proc = subprocess.Popen(
        ["npx", "vite", "preview", "--host", "127.0.0.1", "--port", str(PORT), "--strictPort"],
        cwd=str(REALTIME_DIR),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    wait_port(PORT)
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
            print("[LW2-TEST] 1/3 First visit boot (NO reload)...", flush=True)
            t0 = time.time()
            page.goto(f"{BASE}/living.html?autostart=1&clean=1", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_function("() => window.__GAME__ && window.__GAME__.ready === true", timeout=120000)
            cold_boot = round(time.time() - t0, 2)
            # Pause tab 1 immediately so SwiftShader isn't rendering tab 1 in background!
            page.evaluate("() => window.__GAME__.setPaused(true)")

            sw_state = page.evaluate("""async () => {
                const reg = await navigator.serviceWorker.ready;
                const keys = await caches.keys();
                const cacheCounts = {};
                let totalEntries = 0;
                for (const k of keys) {
                    const ks = await (await caches.open(k)).keys();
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
            print(f"[LW2-TEST] ColdBoot={cold_boot}s | SW={sw_state['activeState']} entries={sw_state['totalEntries']} usage={round((sw_state['storageEstimate']['usage'] or 0)/1048576,2)}MB", flush=True)

            # Close Tab 1 so Tab 2 gets 100% WebGL2 context & CPU!
            page.close()

            print("[LW2-TEST] 2/3 Going OFFLINE (ZERO reload!) and opening brand-new tab...", flush=True)
            ctx.set_offline(True)
            off_page = ctx.new_page()
            off_failed: list[str] = []
            off_errs: list[str] = []
            off_page.on("requestfailed", lambda req: off_failed.append(req.url))
            off_page.on("console", lambda m: off_errs.append(m.text) if m.type == "error" else None)

            t_off = time.time()
            try:
                off_page.goto(f"{BASE}/living.html?autostart=1&clean=1", wait_until="domcontentloaded", timeout=30000)
                off_page.wait_for_function("() => window.__GAME__ && window.__GAME__.ready === true", timeout=90000)
                off_boot = round(time.time() - t_off, 2)
                off_page.evaluate("""() => {
                    window.__GAME__.setPaused(true);
                    window.__GAME__.setCleanUi(true);
                    window.__GAME__.setCameraMode('free');
                    window.__GAME__.setLookAt([177.0, 4.5, -444.0], [156.0, 5.2, -459.0], 52);
                    window.__GAME__.stepFrame(33.33);
                }""")
                data_url = off_page.evaluate("() => document.querySelector('#app canvas').toDataURL('image/png')")
                _, b64 = data_url.split(",", 1)
                proof_path = OUT_ROOT / "local-world/zero_reload_offline_proof_r4.png"
                proof_path.parent.mkdir(parents=True, exist_ok=True)
                proof_path.write_bytes(base64.b64decode(b64))

                off_online = off_page.evaluate("() => navigator.onLine")
                off_rig = off_page.evaluate("() => window.__GAME__.getCharacterRigInfo()")
                lw_res = {
                    "passed": True,
                    "offline_boot_sec": off_boot,
                    "navigator_onLine": off_online,
                    "offline_skinned_meshes": off_rig["skinnedMeshCountInScene"],
                    "failed_requests_count": len(off_failed),
                    "failed_requests": off_failed[:10],
                    "console_errors": off_errs,
                }
                print(f"[LW2-TEST] 3/3 ZERO-RELOAD OFFLINE PASSED in {off_boot}s! skinnedMeshes={off_rig['skinnedMeshCountInScene']} failed={len(off_failed)} errs={len(off_errs)}", flush=True)
            except Exception as e:
                lw_res = {
                    "passed": False,
                    "error": str(e),
                    "failed_requests_count": len(off_failed),
                    "failed_requests": off_failed[:15],
                    "console_errors": off_errs[:15],
                }
                print(f"[LW2-TEST] ZERO-RELOAD OFFLINE FAILED: {e} failed={len(off_failed)} urls={off_failed[:8]} errs={off_errs[:5]}", flush=True)

            ctx.close()
            browser.close()

        report = json.loads(REPORT_PATH.read_text(encoding="utf-8")) if REPORT_PATH.exists() else {}
        report.setdefault("live_sanya", {})["sw_and_storage_first_visit"] = sw_state
        report["live_sanya"]["cold_boot_sec_latest"] = cold_boot
        report["local_world_v2_zero_reload_offline"] = lw_res
        REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[LW2-TEST] Updated {REPORT_PATH}", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
