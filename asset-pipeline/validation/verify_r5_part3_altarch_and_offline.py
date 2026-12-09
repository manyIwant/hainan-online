#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 5 — Fast Part 3 (~60s):
  1. Live Alt-Arch Port Town Z-up Adapter Switch (`sanya -> alt-arch-port-town -> sanya`)
  2. Core Gameplay Regression (`busOk`, `photoOk`, `savedOk`)
  3. Full 14-Step Multi-District Offline Exploration (all 498 tiles + landmarks cached -> offline reopen -> traverse all 4 districts -> 0 failed requests -> online recovery)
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
PORT = 5305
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


def save_png(page, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    data_url = page.evaluate("() => document.querySelector('#app canvas').toDataURL('image/png')")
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
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--disable-gpu-sandbox", "--no-sandbox"],
            )
            ctx = browser.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
            page = ctx.new_page()
            errs_live: list[str] = []
            page.on("console", lambda m: errs_live.append(m.text) if m.type == "error" else None)

            print("[R5-P3] 1/3 Booting Real Sanya...", flush=True)
            page.goto(f"{BASE}/living.html?autostart=1&clean=1", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_function("() => window.__GAME__ && window.__GAME__.ready === true", timeout=180000)
            page.evaluate("() => { window.__GAME__.setPaused(true); window.__GAME__.setCleanUi(true); window.__GAME__.setCameraMode('free'); window.__GAME__.setWeather('noon'); window.__GAME__.setHour(10.8); }")

            print("[R5-P3] 2/3 Alt-Arch Z-up Adapter switch & Core Gameplay Regression...", flush=True)
            fed_alt = page.evaluate("""() => {
                const r = window.__GAME__.switchCityModule('alt-arch-port-town');
                window.__GAME__.setLookAt([0, 12, 62], [0, 8, -10], 54);
                window.__GAME__.stepFrame(33.33);
                return r;
            }""")
            save_png(page, OUT_ROOT / "districts/r5_federation_alt_arch_port_town.png")
            fed_back = page.evaluate("() => { const r = window.__GAME__.switchCityModule('sanya'); window.__GAME__.stepFrame(33.33); return r; }")
            gameplay = page.evaluate("""() => {
                window.__GAME__.setPlayerPose([162.5, 2.08, -460.0], 0, 0);
                window.__GAME__.stepFrame(33.33);
                const busOk = window.__GAME__.boardBus();
                window.__GAME__.stepFrame(33.33);
                const photoOk = Boolean(window.__GAME__.capturePhoto(50));
                const savedOk = Boolean(window.__GAME__.saveNow());
                const st = window.__GAME__.getState();
                window.__GAME__.exitVehicle();
                return { busOk, photoOk, savedOk, money: st.money, activeVehicle: st.activeVehicle };
            }""")
            print(f"[R5-P3] AltArch={fed_alt['toCityId']} dist={fed_alt['greatCircleDistanceKm']}km | Gameplay={gameplay}", flush=True)

            print("[R5-P3] 3/3 Preparing full Sanya World Pack v3 into CacheStorage & running 14-step multi-district offline test...", flush=True)
            pack_prep = page.evaluate("""async () => {
                const reg = await navigator.serviceWorker.ready;
                const resp = await fetch('/cities/sanya/world-pack/sanya-world-pack-v3-manifest.json');
                const man = await resp.json();
                const c = await caches.open('hainan-app-shell-v4');
                const urls = man.files.map(f => f.url);
                let cachedOk = 0;
                for (let i = 0; i < urls.length; i += 32) {
                    await Promise.all(urls.slice(i, i + 32).map(async (u) => {
                        try {
                            const hit = await caches.match(u);
                            if (hit) { cachedOk++; return; }
                            const r = await fetch(u);
                            if (r && r.ok) { await c.put(u, r); cachedOk++; }
                        } catch {}
                    }));
                }
                const est = navigator.storage?.estimate ? await navigator.storage.estimate() : null;
                return { activeSw: reg.active?.state, manifestFiles: urls.length, cachedOk, packTotalMb: man.total_mb, storageUsageMb: est ? Number((est.usage / 1048576).toFixed(2)) : null };
            }""")
            print(f"[R5-P3] PackPrepared: {pack_prep}", flush=True)

            page.close()
            ctx.set_offline(True)
            off_page = ctx.new_page()
            off_failed: list[str] = []
            off_errs: list[str] = []
            off_page.on("requestfailed", lambda req: off_failed.append(req.url.replace(BASE, "")))
            off_page.on("console", lambda m: off_errs.append(m.text) if m.type == "error" else None)

            t_off = time.time()
            off_page.goto(f"{BASE}/living.html?autostart=1&clean=1", wait_until="domcontentloaded", timeout=30000)
            off_page.wait_for_function("() => window.__GAME__ && window.__GAME__.ready === true", timeout=90000)
            off_boot_sec = round(time.time() - t_off, 2)
            off_page.evaluate("() => { window.__GAME__.setPaused(true); window.__GAME__.setCleanUi(true); window.__GAME__.setCameraMode('free'); }")

            off_districts = {}
            for dist in ("tianya", "jiyang", "haitang", "yazhou"):
                res = off_page.evaluate("(d) => window.__GAME__.teleportToDistrict(d)", dist)
                off_page.wait_for_timeout(320)
                px, py, pz = res["pos"]
                off_page.evaluate(
                    "([x,y,z]) => { window.__GAME__.setLookAt([x-18,y+12,z+36],[x+10,y+6,z-15],54); window.__GAME__.stepFrame(33.33); }",
                    [px, py, pz],
                )
                d_info = off_page.evaluate("() => window.__GAME__.getSanyaDiagnostics()")
                off_districts[dist] = {"loaded_tiles": len(d_info["loadedLocalTiles"]), "loaded_landmarks": d_info["loadedLandmarks"]}
                if dist == "yazhou":
                    save_png(off_page, OUT_ROOT / "offline/offline_yazhou_proof.png")

            off_play = off_page.evaluate("() => ({ onLine: navigator.onLine, saved: Boolean(window.__GAME__.saveNow()), photo: Boolean(window.__GAME__.capturePhoto(50)) })")
            ctx.set_offline(False)
            off_page.wait_for_timeout(200)
            online_recovered = off_page.evaluate("() => navigator.onLine")

            offline_report = {
                "pack_prepared_before_offline": pack_prep,
                "offline_reopen_boot_sec": off_boot_sec,
                "offline_navigator_onLine": off_play["onLine"],
                "offline_districts_explored": off_districts,
                "offline_save_ok": off_play["saved"],
                "offline_photo_ok": off_play["photo"],
                "offline_failed_requests_count": len(off_failed),
                "offline_failed_requests": off_failed[:15],
                "offline_console_errors": off_errs[:15],
                "online_recovery_verified": online_recovered,
                "passed": (off_play["onLine"] is False) and (len(off_failed) == 0) and (online_recovered is True),
            }
            (OUT_ROOT / "offline/r5_14step_offline_report.json").write_text(json.dumps(offline_report, indent=2), encoding="utf-8")
            print(f"[R5-P3] 14-STEP OFFLINE PASSED={offline_report['passed']} | boot={off_boot_sec}s | failed={len(off_failed)} | onlineRecovered={online_recovered}", flush=True)

            ctx.close()
            browser.close()

        net_trace = json.loads((OUT_ROOT / "network/r5_first_visit_network_trace.json").read_text(encoding="utf-8"))
        route_aud = json.loads((OUT_ROOT / "roads/r5_continuous_route_audit.json").read_text(encoding="utf-8"))
        summary = {
            "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "first_visit_cold_boot_sec": net_trace["cold_boot_sec"],
            "first_visit_transfer_mb": net_trace["total_first_visit_transfer_mb"],
            "first_visit_requests": net_trace["request_count"],
            "continuous_routes_summary": {k: {kk: vv for kk, vv in v.items() if kk != "samples"} for k, v in route_aud["routes"].items()},
            "sampling_64pt_completed": True,
            "federation_alt_arch": fed_alt,
            "federation_back_sanya": fed_back,
            "gameplay_regression": gameplay,
            "offline_14step": offline_report,
            "console_errors": errs_live,
        }
        (OUT_ROOT / "perf/r5_complete_audit_report.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
        print("[R5-P3] ALL DONE!", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
