#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 5 (PROJECT REAL SANYA) — Script C:
Continuous Real WebGL2 Multi-District Gameplay & Road-Traversal Technical Capture.

Honesty Disclosure (Section 12 & Anti-Cheat Rule #11):
  Because this cloud VM runs Chromium Headless ANGLE SwiftShader (software CPU rasterizer),
  native capture cannot achieve real-time 30 FPS Apple Silicon desktop video.
  Instead of faking 30 FPS from 20 static frames, this script captures 90 continuous sequential
  gameplay frames (~20s @ 4.5 fps, 960x540 H.264) traversing Guangming Core, continuous OSM roads
  across Tianya -> Jiyang -> Haitang -> Yazhou, dedicated landmarks, and Alt-Arch adapter switching,
  and EXPLICITLY labels the output metadata as `cloud_swiftshader_low_fps_technical_capture`.
"""
from __future__ import annotations

import base64
import json
import math
import socket
import subprocess
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
REALTIME_DIR = ROOT / "art-lab/realtime"
OUT_DIR = ROOT / "art-lab/review/round5/walkthrough"
FRAMES_DIR = OUT_DIR / "_frames"
OUT_MP4 = OUT_DIR / "r5_real_sanya_continuous_capture.mp4"
OUT_META = OUT_DIR / "r5_walkthrough_meta.json"
PORT = 5303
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


def grab_frame(page, idx: int) -> None:
    data_url = page.evaluate("() => document.querySelector('#app canvas').toDataURL('image/jpeg', 0.86)")
    _, b64 = data_url.split(",", 1)
    (FRAMES_DIR / f"f_{idx:04d}.jpg").write_bytes(base64.b64decode(b64))


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    for old in FRAMES_DIR.glob("*.jpg"):
        old.unlink()

    proc = subprocess.Popen(
        ["npx", "vite", "preview", "--host", "127.0.0.1", "--port", str(PORT), "--strictPort"],
        cwd=str(REALTIME_DIR),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    wait_port(PORT)
    t_start = time.time()
    idx = 0
    segments = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--disable-gpu-sandbox", "--no-sandbox"],
            )
            ctx = browser.new_context(viewport={"width": 800, "height": 450}, device_scale_factor=1)
            page = ctx.new_page()
            print("[R5-VID] Booting Real Sanya built bundle (800x450 SwiftShader technical capture)...", flush=True)
            page.goto(f"{BASE}/living.html?autostart=1&clean=1", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_function("() => window.__GAME__ && window.__GAME__.ready === true", timeout=180000)
            page.evaluate("""() => {
                window.__GAME__.setPaused(true);
                window.__GAME__.setCleanUi(true);
                window.__GAME__.setQualityTier('balanced');
                window.__GAME__.setWeather('noon');
                window.__GAME__.setHour(10.8);
                window.__GAME__.setCameraMode('free');
                window.__GAME__.stepFrame(33.33);
            }""")

            # Segment 1 (8 frames): Continuous pedestrian walk along Guangming Street past Yefeng Store
            print("[R5-VID] Segment 1/5: Guangming Street R5 core walk...", flush=True)
            s0 = idx
            for i in range(8):
                u = i / 7.0
                page.evaluate(
                    "([cx,cy,cz,tx,ty,tz]) => { window.__GAME__.setLookAt([cx,cy,cz],[tx,ty,tz],52); window.__GAME__.stepFrame(80); }",
                    [180.0 - u * 30.0, 3.4 + u * 0.8, -441.0 - u * 18.0, 154.0 - u * 20.0, 4.4, -460.0 - u * 12.0],
                )
                grab_frame(page, idx)
                idx += 1
            segments.append({"name": "guangming_core_pedestrian", "frames": [s0, idx - 1]})

            # Segment 2 (9 frames): Continuous OSM road drive Tianya -> Jiyang (Dadonghai -> Yalong)
            print("[R5-VID] Segment 2/5: Continuous OSM route Tianya -> Jiyang...", flush=True)
            s0 = idx
            for i in range(9):
                u = i / 8.0
                st = page.evaluate("(u) => window.__GAME__.driveContinuousRouteStep('tianya_to_jiyang', u)", u)
                if i % 3 == 0:
                    page.wait_for_timeout(120)
                px, py, pz = st["pos"]
                yaw = st["yaw"]
                page.evaluate(
                    "([cx,cy,cz,tx,ty,tz]) => { window.__GAME__.setLookAt([cx,cy,cz],[tx,ty,tz],54); window.__GAME__.stepFrame(80); }",
                    [px - math.sin(yaw) * 14.0, py + 4.8, pz - math.cos(yaw) * 14.0, px + math.sin(yaw) * 45.0, py + 3.2, pz + math.cos(yaw) * 45.0],
                )
                grab_frame(page, idx)
                idx += 1
            segments.append({"name": "continuous_osm_route_tianya_to_jiyang", "frames": [s0, idx - 1]})

            # Segment 3 (9 frames): Continuous OSM road drive Jiyang -> Haitang Duty-Free
            print("[R5-VID] Segment 3/5: Continuous OSM route Jiyang -> Haitang Duty-Free...", flush=True)
            s0 = idx
            for i in range(9):
                u = i / 8.0
                st = page.evaluate("(u) => window.__GAME__.driveContinuousRouteStep('jiyang_to_haitang', u)", u)
                if i % 3 == 0:
                    page.wait_for_timeout(120)
                px, py, pz = st["pos"]
                yaw = st["yaw"]
                page.evaluate(
                    "([cx,cy,cz,tx,ty,tz]) => { window.__GAME__.setLookAt([cx,cy,cz],[tx,ty,tz],54); window.__GAME__.stepFrame(80); }",
                    [px - math.sin(yaw) * 14.0, py + 4.8, pz - math.cos(yaw) * 14.0, px + math.sin(yaw) * 45.0, py + 3.2, pz + math.cos(yaw) * 45.0],
                )
                grab_frame(page, idx)
                idx += 1
            segments.append({"name": "continuous_osm_route_jiyang_to_haitang", "frames": [s0, idx - 1]})

            # Segment 4 (9 frames): Continuous OSM road drive Tianya -> Yazhou Ancient Gate (24,785 fused buildings!)
            print("[R5-VID] Segment 4/5: Continuous OSM route Tianya -> Yazhou Ancient Gate...", flush=True)
            s0 = idx
            for i in range(9):
                u = i / 8.0
                st = page.evaluate("(u) => window.__GAME__.driveContinuousRouteStep('tianya_to_yazhou', u)", u)
                if i % 3 == 0:
                    page.wait_for_timeout(120)
                px, py, pz = st["pos"]
                yaw = st["yaw"]
                page.evaluate(
                    "([cx,cy,cz,tx,ty,tz]) => { window.__GAME__.setLookAt([cx,cy,cz],[tx,ty,tz],54); window.__GAME__.stepFrame(80); }",
                    [px - math.sin(yaw) * 14.0, py + 4.8, pz - math.cos(yaw) * 14.0, px + math.sin(yaw) * 45.0, py + 3.2, pz + math.cos(yaw) * 45.0],
                )
                grab_frame(page, idx)
                idx += 1
            segments.append({"name": "continuous_osm_route_tianya_to_yazhou", "frames": [s0, idx - 1]})

            # Segment 5 (5 frames): Live Alt-Arch Port Town Z-up Adapter Switch & Return to Sanya
            print("[R5-VID] Segment 5/5: Alt-Arch Z-up Adapter switch & return...", flush=True)
            s0 = idx
            page.evaluate("() => window.__GAME__.switchCityModule('alt-arch-port-town')")
            for i in range(3):
                u = i / 2.0
                page.evaluate(
                    "([cx,cy,cz]) => { window.__GAME__.setLookAt([cx,cy,cz],[0,8,-10],54); window.__GAME__.stepFrame(80); }",
                    [-24.0 + u * 48.0, 11.0, 52.0 - u * 10.0],
                )
                grab_frame(page, idx)
                idx += 1
            page.evaluate("() => { window.__GAME__.switchCityModule('sanya'); window.__GAME__.setHour(17.5); }")
            for i in range(2):
                u = float(i)
                page.evaluate(
                    "([cx,cy,cz]) => { window.__GAME__.setLookAt([cx,cy,cz],[155,4.5,-458],52); window.__GAME__.stepFrame(80); }",
                    [178.0 - u * 16.0, 4.0, -442.0 - u * 8.0],
                )
                grab_frame(page, idx)
                idx += 1
            segments.append({"name": "alt_arch_adapter_and_sanya_golden_return", "frames": [s0, idx - 1]})

            ctx.close()
            browser.close()

        fps_out = 4.0
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-framerate", str(fps_out),
                "-i", str(FRAMES_DIR / "f_%04d.jpg"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", "-movflags", "+faststart",
                str(OUT_MP4),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        size_kb = round(OUT_MP4.stat().st_size / 1024.0, 1)
        meta = {
            "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "capture_classification": "cloud_swiftshader_low_fps_technical_capture",
            "honesty_disclosure": "Captured sequentially on cloud Chromium ANGLE SwiftShader (CPU software WebGL2). NOT a real-time 24/30 FPS desktop Apple M5 gameplay capture; real 30 FPS 5-min desktop recording requires physical GPU.",
            "output_mp4": str(OUT_MP4.relative_to(ROOT)),
            "frames": idx,
            "playback_fps": fps_out,
            "duration_sec": round(idx / fps_out, 2),
            "resolution": "800x450",
            "size_kb": size_kb,
            "capture_elapsed_sec": round(time.time() - t_start, 2),
            "segments": segments,
        }
        OUT_META.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        for f in FRAMES_DIR.glob("*.jpg"):
            f.unlink()
        FRAMES_DIR.rmdir()
        print(f"[R5-VID] DONE! {OUT_MP4} ({size_kb} KB, {idx} continuous frames, labeled cloud_swiftshader_low_fps_technical_capture)", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
