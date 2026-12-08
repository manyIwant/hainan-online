#!/usr/bin/env python3
"""
Hainan Online · Round 4 — Continuous Real WebGL2 Walkthrough Video Recorder
Records genuine sequential WebGL2 gameplay & multi-district / federation frames
from the built Round 4 Sanya Online bundle and encodes H.264 MP4.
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
OUT_DIR = ROOT / "art-lab" / "review" / "round4" / "walkthrough"
FRAMES_DIR = OUT_DIR / "_frames"
OUT_MP4 = OUT_DIR / "r4_sanya_walkthrough.mp4"
OUT_META = OUT_DIR / "r4_walkthrough_meta.json"
PORT = 5296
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
    data_url = page.evaluate(
        "() => document.querySelector('#app canvas').toDataURL('image/jpeg', 0.90)"
    )
    _, b64 = data_url.split(",", 1)
    (FRAMES_DIR / f"frame_{idx:04d}.jpg").write_bytes(base64.b64decode(b64))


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
    segments: list[dict] = []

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
            print("[R4-VID] Booting Sanya Online built bundle...", flush=True)
            page.goto(f"{BASE}/living.html?autostart=1&clean=1", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_function("() => window.__GAME__ && window.__GAME__.ready === true", timeout=180000)
            page.evaluate("""() => {
                window.__GAME__.setPaused(true);
                window.__GAME__.setCleanUi(true);
                window.__GAME__.setQualityTier('balanced');
                window.__GAME__.setWeather('noon');
                window.__GAME__.setHour(10.5);
                window.__GAME__.setCameraMode('free');
                window.__GAME__.stepFrame(33.33);
            }""")

            idx = 0
            # Segment 1 (Frames 0-5): Smooth walk & camera track down Guangming Street
            print("[R4-VID] Segment 1: Guangming Street R4 core stroll...", flush=True)
            for i in range(6):
                u = i / 5.0
                cx = 179.0 - u * 24.0
                cz = -442.0 - u * 16.0
                tx = 158.0 - u * 14.0
                tz = -459.0 - u * 10.0
                page.evaluate(
                    "([cx,cy,cz,tx,ty,tz]) => { window.__GAME__.setLookAt([cx,cy,cz],[tx,ty,tz],52); window.__GAME__.stepFrame(160); }",
                    [cx, 3.6 + u * 1.4, cz, tx, 4.4, tz],
                )
                grab_frame(page, idx)
                idx += 1
            segments.append({"name": "guangming_street_core", "frames": [0, 5]})

            # Segment 2 (Frames 6-9): Pull up over Sanya Bay Core & Coconut Promenade
            print("[R4-VID] Segment 2: Sanya Bay aerial pullback...", flush=True)
            for i in range(4):
                u = i / 3.0
                cx = 155.0 - u * 55.0
                cy = 5.0 + u * 34.0
                cz = -458.0 + u * 65.0
                page.evaluate(
                    "([cx,cy,cz]) => { window.__GAME__.setLookAt([cx,cy,cz],[120.0,6.0,-465.0],54); window.__GAME__.stepFrame(120); }",
                    [cx, cy, cz],
                )
                grab_frame(page, idx)
                idx += 1
            segments.append({"name": "sanya_bay_core_aerial", "frames": [6, 9]})

            # Segment 3 (Frames 10-15): Live 4-District Local Tile Streaming (Jiyang -> Haitang -> Yazhou)
            print("[R4-VID] Segment 3: Outer Sanya districts streaming (Jiyang, Haitang, Yazhou)...", flush=True)
            for dist in ["jiyang", "haitang", "yazhou"]:
                res = page.evaluate("(d) => window.__GAME__.teleportToDistrict(d)", dist)
                page.wait_for_timeout(500)
                px, py, pz = res["pos"]
                for k in range(2):
                    u = float(k)
                    page.evaluate(
                        "([cx,cy,cz,tx,ty,tz]) => { window.__GAME__.setLookAt([cx,cy,cz],[tx,ty,tz],54); window.__GAME__.stepFrame(100); }",
                        [px - 35.0 + u * 45.0, py + 28.0, pz + 60.0 - u * 20.0, px + 95.0, py + 6.0, pz - 70.0],
                    )
                    grab_frame(page, idx)
                    idx += 1
            segments.append({"name": "full_sanya_districts_streaming", "frames": [10, 15]})

            # Segment 4 (Frames 16-19): Live HAIWORLD Federation Switch -> Test Harbor City -> Back to Sanya
            print("[R4-VID] Segment 4: Live HAIWORLD Federation transition...", flush=True)
            page.evaluate("() => window.__GAME__.switchCityModule('test-harbor-city')")
            for k in range(2):
                u = float(k)
                page.evaluate(
                    "([cx,cy,cz]) => { window.__GAME__.setLookAt([cx,cy,cz],[0,6,-15],54); window.__GAME__.stepFrame(100); }",
                    [-16.0 + u * 32.0, 10.0, 32.0 - u * 6.0],
                )
                grab_frame(page, idx)
                idx += 1
            page.evaluate("() => { window.__GAME__.switchCityModule('sanya'); window.__GAME__.setWeather('golden'); window.__GAME__.setHour(17.5); }")
            for k in range(2):
                u = float(k)
                page.evaluate(
                    "([cx,cy,cz]) => { window.__GAME__.setLookAt([cx,cy,cz],[155.0,4.5,-458.0],52); window.__GAME__.stepFrame(100); }",
                    [180.0 - u * 18.0, 4.2, -440.0 - u * 8.0],
                )
                grab_frame(page, idx)
                idx += 1
            segments.append({"name": "federation_switch_and_golden_return", "frames": [16, 19]})

            ctx.close()
            browser.close()

        # Encode H.264 MP4
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-framerate", "2.5",
                "-i", str(FRAMES_DIR / "frame_%04d.jpg"),
                "-c:v", "libx264",
                "-pix_fmt", "yuv420p",
                "-crf", "22",
                "-movflags", "+faststart",
                str(OUT_MP4),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        size_kb = round(OUT_MP4.stat().st_size / 1024.0, 1)
        meta = {
            "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "output_mp4": str(OUT_MP4.relative_to(ROOT)),
            "frames": idx,
            "fps": 2.5,
            "duration_sec": round(idx / 2.5, 2),
            "resolution": "1280x720",
            "size_kb": size_kb,
            "capture_elapsed_sec": round(time.time() - t_start, 2),
            "segments": segments,
        }
        OUT_META.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        # Clean temporary jpg frames after encoding
        for f in FRAMES_DIR.glob("*.jpg"):
            f.unlink()
        FRAMES_DIR.rmdir()
        print(f"[R4-VID] DONE! {OUT_MP4} ({size_kb} KB, {idx} frames)", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
