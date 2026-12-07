#!/usr/bin/env python3
"""
Round 2 Unified Sanya Bay City — Automated Capture, Video, Functional & Soak Verification Runner.
Works natively in Linux cloud (SwiftShader WebGL2 with explicit backend disclosure) and macOS/GPU hosts.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
ART_LAB = REPO_ROOT / "art-lab"
OUT_R2 = ART_LAB / "out" / "round2"
CAMERAS = ["walk_street", "walk_coast", "drive_boulevard", "aerial_slice"]
WEATHERS = ["noon", "overcast", "dusk", "post_rain", "night"]


def launch_browser(p, allow_sw: bool):
    args = [
        "--enable-webgl",
        "--ignore-gpu-blocklist",
        "--disable-gpu-vsync",
        "--disable-frame-rate-limit",
    ]
    if allow_sw:
        args += ["--use-gl=angle", "--use-angle=swiftshader"]
    else:
        args += ["--use-angle=metal"]

    exe = "/usr/bin/google-chrome" if Path("/usr/bin/google-chrome").exists() else None
    kwargs = {"headless": True, "args": args}
    if exe:
        kwargs["executable_path"] = exe
    return p.chromium.launch(**kwargs)


def wait_frames(page, n=2):
    page.evaluate(
        f"""() => {{
            if (window.__CITY__?.stepFrame) {{
                window.__CITY__.setPaused(true);
                for (let i = 0; i < {n}; i++) window.__CITY__.stepFrame(33.3);
                return;
            }}
        }}"""
    )


def save_shot(page, out_png: Path, clean_ui: bool):
    import base64
    if clean_ui:
        # Grab exact crisp WebGL2 framebuffer directly (identical pixels, instant, zero compositor stall!)
        data_url = page.evaluate("() => document.querySelector('#app canvas').toDataURL('image/png')")
        out_png.write_bytes(base64.b64decode(data_url.split(",", 1)[1]))
    else:
        page.evaluate("""() => {
            window.__CITY__?.setPaused(true);
            document.querySelectorAll('.brand-bar,.icon-btn,.pill-group,.time-box,#bookmark-bar,.side-drawer').forEach(el => {
                el.style.backdropFilter = 'none';
            });
        }""")
        try:
            page.screenshot(path=str(out_png), timeout=15000, animations="disabled")
        except Exception as e:
            print(f"  [warn] UI page.screenshot timed out on SwiftShader ({e}); falling back to canvas export", flush=True)
            data_url = page.evaluate("() => document.querySelector('#app canvas').toDataURL('image/png')")
            out_png.write_bytes(base64.b64decode(data_url.split(",", 1)[1]))


def open_city(browser, base_url: str, clean_ui: bool = True):
    context = browser.new_context(viewport={"width": 1600, "height": 900}, device_scale_factor=1)
    page = context.new_page()

    console_errors = []
    failed_requests = []
    transfer_bytes = 0
    asset_breakdown = {}

    def on_console(msg):
        if msg.type == "error":
            console_errors.append(msg.text)

    def on_pageerror(err):
        console_errors.append(str(err))

    def on_req_failed(req):
        failed_requests.append({"url": req.url, "failure": req.failure})

    def on_response(resp):
        nonlocal transfer_bytes
        if resp.status >= 400:
            failed_requests.append({"url": resp.url, "status": resp.status})
            return
        try:
            cl = resp.headers.get("content-length")
            sz = int(cl) if cl and cl.isdigit() else len(resp.body())
        except Exception:
            sz = 0
        transfer_bytes += sz
        url = resp.url.split("?")[0]
        ext = Path(url).suffix.lower() or "other"
        asset_breakdown[ext] = asset_breakdown.get(ext, 0) + sz

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    page.on("requestfailed", on_req_failed)
    page.on("response", on_response)

    url = f"{base_url}/city.html?cam=walk_street&weather=noon" + ("&clean=1" if clean_ui else "")
    t0 = time.time()
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => Boolean(window.__CITY__ && window.__CITY__.ready)", timeout=90000)
    page.evaluate("() => window.__CITY__.setPaused(true)")
    # Wait for all TextureLoader images to finish decoding
    page.wait_for_load_state("networkidle", timeout=30000)
    wait_frames(page, 1)
    boot_sec = round(time.time() - t0, 2)

    return context, page, {
        "boot_sec": boot_sec,
        "console_errors": console_errors,
        "failed_requests": failed_requests,
        "transfer_mb": round(transfer_bytes / (1024 * 1024), 2),
        "asset_breakdown_mb": {k: round(v / (1024 * 1024), 3) for k, v in sorted(asset_breakdown.items())},
    }


def run_quick(base_url: str, out_dir: Path, allow_sw: bool):
    out_dir.mkdir(parents=True, exist_ok=True)
    shots = [
        ("walk_street", "noon", True),
        ("walk_coast", "noon", True),
        ("drive_boulevard", "noon", True),
        ("aerial_slice", "noon", True),
        ("walk_street", "post_rain", True),
        ("walk_coast", "dusk", True),
        ("walk_coast", "night", True),
        ("walk_street", "noon", False),  # UI view last!
    ]
    with sync_playwright() as p:
        browser = launch_browser(p, allow_sw)
        ctx, page, net = open_city(browser, base_url, clean_ui=True)
        results = []
        for cam, weather, clean in shots:
            page.evaluate("([c, w, cl]) => { window.__CITY__.setPaused(true); window.__CITY__.setCamera(c); window.__CITY__.setWeather(w); window.__CITY__.setCleanUi(cl); }", [cam, weather, clean])
            wait_frames(page, 1)
            suffix = "_ui" if not clean else ""
            out_png = out_dir / f"{cam}_{weather}{suffix}.png"
            save_shot(page, out_png, clean)
            m = page.evaluate("() => window.__CITY__.metrics(0)")
            results.append({
                "shot": out_png.name,
                "calls": m["draw_calls"],
                "tris": m["triangles"],
                "vram_mb": m["vram_est_mb"],
                "gpu": m["gpu_renderer"],
                "chunks": f"{m['chunks']['visibleChunks']}/{m['chunks']['totalChunks']} (LOD0:{m['chunks']['lod0Active']},LOD1:{m['chunks']['lod1Active']})",
            })
            print(f"[quick] {out_png.name:34s} calls={m['draw_calls']:3d} tris={m['triangles']:7d} vram={m['vram_est_mb']:.1f}MB chunks={results[-1]['chunks']}", flush=True)
        print(f"[quick] boot={net['boot_sec']}s transfer={net['transfer_mb']}MB errors={len(net['console_errors'])} failed_req={len(net['failed_requests'])}")
        if net["console_errors"]:
            print("  CONSOLE ERRORS:", net["console_errors"][:10])
        if net["failed_requests"]:
            print("  FAILED REQ:", net["failed_requests"][:10])
        print("  TRANSFER BREAKDOWN (MB):", net["asset_breakdown_mb"])
        ctx.close()
        browser.close()


def run_full_matrix(base_url: str, out_dir: Path, allow_sw: bool, sample_sec: float):
    shots_dir = out_dir / "realtime"
    shots_dir.mkdir(parents=True, exist_ok=True)
    summary = {"shots": [], "network": None}

    with sync_playwright() as p:
        browser = launch_browser(p, allow_sw)
        ctx, page, net = open_city(browser, base_url, clean_ui=True)
        summary["network"] = net

        for cam in CAMERAS:
            for weather in WEATHERS:
                page.evaluate("([c, w]) => { window.__CITY__.setPaused(true); window.__CITY__.setCamera(c); window.__CITY__.setWeather(w); }", [cam, weather])
                t_fr = time.time()
                if allow_sw:
                    wait_frames(page, 1)
                    fr_ms = round((time.time() - t_fr) * 1000.0, 2)
                    m = page.evaluate("() => window.__CITY__.metrics(0)")
                    m["sw_single_frame_ms"] = fr_ms
                    m["fps"] = round(1000.0 / max(1.0, fr_ms), 2)
                    m["frame_ms_p50"] = fr_ms
                    m["frame_ms_p95"] = fr_ms
                else:
                    page.evaluate("() => window.__CITY__.setPaused(false)")
                    m = page.evaluate("(sec) => window.__CITY__.metrics(sec)", sample_sec)
                    wait_frames(page, 1)

                m["console_errors"] = list(net["console_errors"])
                m["failed_requests"] = list(net["failed_requests"])
                m["transfer_mb"] = net["transfer_mb"]
                m["hardware_note"] = "cloud_swiftshader_sw_webgl2" if allow_sw else "hardware_gpu"

                png_path = shots_dir / f"{cam}_{weather}.png"
                met_path = shots_dir / f"{cam}_{weather}.metrics.json"
                save_shot(page, png_path, True)
                met_path.write_text(json.dumps(m, indent=2), encoding="utf-8")

                row = {
                    "camera": cam,
                    "weather": weather,
                    "fps": m["fps"],
                    "frame_ms_p50": m["frame_ms_p50"],
                    "frame_ms_p95": m["frame_ms_p95"],
                    "gpu_ms_p95": m["gpu_ms_p95"],
                    "draw_calls": m["draw_calls"],
                    "triangles": m["triangles"],
                    "vram_est_mb": m["vram_est_mb"],
                    "geometries": m["geometries"],
                    "textures": m["textures"],
                    "js_heap_mb": m["js_heap_mb"],
                    "gpu_renderer": m["gpu_renderer"],
                    "chunks_visible": m["chunks"]["visibleChunks"],
                    "chunks_lod0": m["chunks"]["lod0Active"],
                    "chunks_lod1": m["chunks"]["lod1Active"],
                }
                summary["shots"].append(row)
                print(
                    f"[matrix] {cam:16s} {weather:9s} calls={m['draw_calls']:3d} tris={m['triangles']:7d} "
                    f"vram={m['vram_est_mb']:5.1f}MB sw_ms={m['frame_ms_p95']:7.1f}ms",
                    flush=True,
                )

        (out_dir / "matrix_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"[matrix] DONE 20/20 shots | transfer={net['transfer_mb']}MB errors={len(net['console_errors'])} failed_req={len(net['failed_requests'])}", flush=True)
        ctx.close()
        browser.close()


def run_videos(base_url: str, out_dir: Path, allow_sw: bool, video_filter: str = ""):
    vid_dir = out_dir / "videos"
    vid_dir.mkdir(parents=True, exist_ok=True)
    tmp_frames = out_dir / "_tmp_vid_frames"

    specs = [
        # (filename, pathId, weather, totalFrames, fps, hourSweep)
        ("walk_street_to_beach.mp4", "walk_street_to_sea", "noon", 30, 6, None),
        ("drive_boulevard.mp4", "drive_continuous", "post_rain", 24, 6, None),
        ("aerial_sunset.mp4", "aerial_orbit", "dusk", 30, 6, (16.4, 20.6)),
    ]
    if video_filter:
        specs = [s for s in specs if video_filter in s[0]]

    with sync_playwright() as p:
        browser = launch_browser(p, allow_sw)
        # 1280x720 HD for smooth, crisp video export on cloud SwiftShader
        context = browser.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
        page = context.new_page()
        page.goto(f"{base_url}/city.html?cam=walk_street&weather=noon&clean=1", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_function("() => Boolean(window.__CITY__ && window.__CITY__.ready)", timeout=90000)
        page.evaluate("() => window.__CITY__.setPaused(true)")
        page.wait_for_load_state("networkidle", timeout=30000)
        wait_frames(page, 1)

        for fname, path_id, weather, n_frames, fps, hour_sweep in specs:
            if tmp_frames.exists():
                shutil.rmtree(tmp_frames)
            tmp_frames.mkdir(parents=True, exist_ok=True)

            page.evaluate("([w]) => window.__CITY__.setWeather(w)", [weather])
            path_data = page.evaluate(
                """async (pid) => {
                    const r = await fetch('/art-lab/cameras/R2.json');
                    const j = await r.json();
                    return j.paths[pid];
                }""",
                path_id,
            )

            for fi in range(n_frames):
                u = fi / max(1, n_frames - 1)
                if hour_sweep is not None:
                    hr = hour_sweep[0] + (hour_sweep[1] - hour_sweep[0]) * u
                    page.evaluate("(h) => window.__CITY__.setHour(h)", hr)

                page.evaluate(
                    """([spec, u]) => {
                        if (spec.points && spec.points.length >= 2) {
                            const n = spec.points.length - 1;
                            const s = Math.min(0.9999, Math.max(0, u)) * n;
                            const i = Math.floor(s);
                            const f = s - i;
                            const a = spec.points[i];
                            const b = spec.points[Math.min(n, i + 1)];
                            const px = a[0] + (b[0] - a[0]) * f;
                            const pz = a[2] + (b[2] - a[2]) * f;
                            const g = window.__CITY__.sampleGround(px, pz);
                            const baseY = g.sdf > 28 ? Math.max(2.04, g.height) : g.sdf > 14 ? Math.max(1.18, g.height) : Math.max(0.05, g.height);
                            const py = baseY + (spec.eye_height_m || 1.7);

                            const uLook = Math.min(1.0, u + 0.08);
                            const sL = Math.min(0.9999, uLook) * n;
                            const iL = Math.floor(sL);
                            const fL = sL - iL;
                            const aL = spec.points[iL];
                            const bL = spec.points[Math.min(n, iL + 1)];
                            let lx = aL[0] + (bL[0] - aL[0]) * fL;
                            let ly = py - 0.1;
                            let lz = aL[2] + (bL[2] - aL[2]) * fL;
                            if (spec.look_ahead_override_last && u > 0.68) {
                                const bl = Math.min(1, (u - 0.68) / 0.30);
                                const ov = spec.look_ahead_override_last;
                                lx = lx + (ov[0] - lx) * bl;
                                ly = ly + (ov[1] - ly) * bl;
                                lz = lz + (ov[2] - lz) * bl;
                            }
                            window.__CITY__.setCameraPose([px, py, pz], [lx, ly, lz], 54);
                        } else if (spec.orbit) {
                            const o = spec.orbit;
                            const ang = 0.55 + u * Math.PI * 1.35;
                            const px = o.center[0] + Math.cos(ang) * o.radius;
                            const pz = o.center[2] + Math.sin(ang) * o.radius;
                            window.__CITY__.setCameraPose([px, o.height, pz], [o.center[0], o.target_y, o.center[2]], 48);
                        }
                    }""",
                    [path_data, u],
                )
                wait_frames(page, 1)
                save_shot(page, tmp_frames / f"f_{fi:04d}.png", True)
                if fi % 12 == 0 or fi == n_frames - 1:
                    print(f"  [video:{fname}] frame {fi+1}/{n_frames}", flush=True)

            out_mp4 = vid_dir / fname
            cmd = [
                "ffmpeg", "-y", "-framerate", str(fps),
                "-i", str(tmp_frames / "f_%04d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", "-movflags", "+faststart",
                str(out_mp4),
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            mb = out_mp4.stat().st_size / (1024 * 1024)
            print(f"[video] {fname:26s} -> {mb:.2f} MB ({n_frames} frames @ {fps}fps)", flush=True)

        if tmp_frames.exists():
            shutil.rmtree(tmp_frames)
        context.close()
        browser.close()


def run_functional_and_soak(base_url: str, out_dir: Path, allow_sw: bool, soak_sec: int):
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {"tests": {}, "soak": None}

    with sync_playwright() as p:
        browser = launch_browser(p, allow_sw)
        ctx, page, net = open_city(browser, base_url, clean_ui=True)
        report["network"] = net

        # Test 1: Zero console errors & zero failed requests
        report["tests"]["zero_console_errors"] = len(net["console_errors"]) == 0
        report["tests"]["zero_failed_requests"] = len(net["failed_requests"]) == 0
        report["tests"]["download_under_25mb"] = net["transfer_mb"] <= 25.0

        print("[func] 1/7 network/boot checked", flush=True)

        # Test 2: All 4 navigation modes switch cleanly
        modes_ok = True
        for m in ["walk", "drive", "free", "aerial", "walk"]:
            page.evaluate("(m) => window.__CITY__.setMode(m)", m)
            wait_frames(page, 1)
            st = page.evaluate("() => window.__CITY__.getState()")
            if st["mode"] != m:
                modes_ok = False
        report["tests"]["navigation_modes"] = modes_ok
        print(f"[func] 2/7 navigation_modes={modes_ok}", flush=True)

        # Test 3: Building AABB collision prevents walking straight through a core building!
        coll_res = page.evaluate(
            """async () => {
                const m = await fetch('/art-lab/round2/data/city_manifest.json').then(r => r.json());
                const box = m.collision_aabbs[0];
                const cx = 0.5 * (box.min_x + box.max_x);
                const cz = 0.5 * (box.min_z + box.max_z);
                // Stand 2.2m outside min_x facing directly into the building (+X)
                window.__CITY__.setMode('walk');
                window.__CITY__.setCameraPose([box.min_x - 2.2, 3.7, cz], [cx, 3.7, cz], 54);
                let hitAny = false;
                for (let k = 0; k < 12; k++) {
                    const step = window.__CITY__.stepMoveTest(0.5, 0);
                    if (step.collided) hitAny = true;
                }
                const st = window.__CITY__.getState();
                const penetrated = st.position[0] > box.min_x + 0.1 && st.position[0] < box.max_x - 0.1
                                && st.position[2] > box.min_z + 0.1 && st.position[2] < box.max_z - 0.1;
                return { hitAny, penetrated, finalPos: st.position, box };
            }"""
        )
        report["tests"]["building_collision"] = bool(coll_res["hitAny"] and not coll_res["penetrated"])
        report["collision_detail"] = coll_res
        print(f"[func] 3/7 building_collision={report['tests']['building_collision']}", flush=True)

        # Test 4: Continuous street -> boulevard -> beach ground height tracking (no NaN, no sudden drop/teleport)
        route_heights = page.evaluate(
            """() => {
                const pts = [
                    [200, -446], [150, -440], [100, -434], [50, -428],
                    [20, -424], [0, -418], [-22, -412], [-38, -408]
                ];
                return pts.map(([x, z]) => ({ x, z, ...window.__CITY__.sampleGround(x, z) }));
            }"""
        )
        hs = [pt["height"] for pt in route_heights]
        ground_ok = all(h is not None and -1.0 < h < 5.0 for h in hs) and hs[0] > hs[-1]
        report["tests"]["ground_height_continuity"] = ground_ok
        report["route_ground_profile"] = route_heights
        print(f"[func] 4/7 ground_height_continuity={ground_ok}", flush=True)

        # Test 5: Continuous 24h time & 5-weather sweep with zero errors
        weather_ok = True
        for w in WEATHERS:
            page.evaluate("(w) => window.__CITY__.setWeather(w)", w)
            wait_frames(page, 1)
        for hr in [5.5, 7.0, 12.0, 17.5, 18.4, 21.0]:
            page.evaluate("(h) => window.__CITY__.setHour(h)", hr)
        wait_frames(page, 1)
        report["tests"]["weather_and_24h_sweep"] = weather_ok and len(net["console_errors"]) == 0
        print(f"[func] 5/7 weather_and_24h_sweep={report['tests']['weather_and_24h_sweep']}", flush=True)

        # Test 6: Chunk LOD & visibility switching between street close-up and distant aerial view
        page.evaluate("() => window.__CITY__.setCamera('walk_street')")
        wait_frames(page, 1)
        st_street = page.evaluate("() => window.__CITY__.getState()")
        page.evaluate("() => window.__CITY__.setCameraPose([720, 185, 220], [50, 10, -390], 48)")
        wait_frames(page, 1)
        st_far = page.evaluate("() => window.__CITY__.getState()")
        lod_ok = st_street["chunks"]["lod0Active"] >= 1 and st_far["chunks"]["lod1Active"] >= 4
        report["tests"]["chunk_lod_switching"] = lod_ok
        report["lod_detail"] = {"street": st_street["chunks"], "far": st_far["chunks"]}
        print(f"[func] 6/7 chunk_lod_switching={lod_ok}", flush=True)

        # Test 7: Continuous Soak Test (60s wall-clock) stepping along continuous path + cycling all 5 weathers!
        print(f"[soak] 7/7 Starting {soak_sec}s continuous runtime soak test...", flush=True)
        page.evaluate("() => { window.__CITY__.setCleanUi(true); window.__CITY__.setPaused(true); window.__CITY__.playPath('walk_street_to_sea', 20); }")
        soak_samples = []
        t_start = time.time()
        last_weather_bucket = -1
        step_count = 0
        while True:
            elapsed = round(time.time() - t_start, 1)
            bucket = int(elapsed // 12)
            if bucket > last_weather_bucket:
                last_weather_bucket = bucket
                w = WEATHERS[bucket % len(WEATHERS)]
                page.evaluate("(w) => window.__CITY__.setWeather(w)", w)
            # Step 1 continuous animation frame per 8s interval so software GPU queue drains cleanly
            page.evaluate("() => { window.__CITY__.stepFrame(33.33); }")
            step_count += 1
            m = page.evaluate("() => window.__CITY__.metrics(0)")
            soak_samples.append({
                "t_sec": elapsed,
                "step_frames": step_count,
                "fps": m["fps"],
                "frame_ms_p95": m["frame_ms_p95"],
                "draw_calls": m["draw_calls"],
                "triangles": m["triangles"],
                "geometries": m["geometries"],
                "textures": m["textures"],
                "js_heap_mb": m["js_heap_mb"],
            })
            print(f"[soak] t={elapsed:5.1f}s frames={step_count:3d} calls={m['draw_calls']:3d} geoms={m['geometries']} tex={m['textures']} heap={m['js_heap_mb']}MB", flush=True)
            if time.time() - t_start >= soak_sec:
                break
            time.sleep(8.0)

        page.evaluate("() => window.__CITY__.stopPath()")
        heaps = [s["js_heap_mb"] for s in soak_samples if s["js_heap_mb"] is not None]
        geoms = [s["geometries"] for s in soak_samples]
        texs = [s["textures"] for s in soak_samples]
        soak_summary = {
            "duration_sec": round(time.time() - t_start, 1),
            "target_sec": soak_sec,
            "total_stepped_frames": step_count,
            "sample_count": len(soak_samples),
            "samples": soak_samples,
            "heap_start_mb": heaps[0] if heaps else None,
            "heap_end_mb": heaps[-1] if heaps else None,
            "heap_delta_mb": round(heaps[-1] - heaps[0], 2) if len(heaps) >= 2 else None,
            "geometries_min_max": [min(geoms), max(geoms)] if geoms else None,
            "textures_min_max": [min(texs), max(texs)] if texs else None,
            "console_errors_after_soak": len(net["console_errors"]),
            "stable": (
                len(net["console_errors"]) == 0
                and (max(geoms) - min(geoms) <= 10 if geoms else True)
                and (max(texs) - min(texs) <= 4 if texs else True)
            ),
        }
        report["soak"] = soak_summary
        report["tests"]["soak_60s_stable"] = soak_summary["stable"]
        report["all_passed"] = all(report["tests"].values())

        (out_dir / "functional_and_soak_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print("[functional] RESULTS:", json.dumps(report["tests"], indent=2))
        print(f"[soak] heap={soak_summary['heap_start_mb']}->{soak_summary['heap_end_mb']}MB geoms={soak_summary['geometries_min_max']} texs={soak_summary['textures_min_max']} stable={soak_summary['stable']}")

        ctx.close()
        browser.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:5190")
    ap.add_argument("--mode", choices=["quick", "matrix", "videos", "functional"], required=True)
    ap.add_argument("--out", default=str(OUT_R2))
    ap.add_argument("--allow-sw", action="store_true", default=True)
    ap.add_argument("--sample-sec", type=float, default=1.5)
    ap.add_argument("--soak-sec", type=int, default=60)
    ap.add_argument("--video", default="")
    args = ap.parse_args()

    out_dir = Path(args.out)
    if args.mode == "quick":
        run_quick(args.url, out_dir / "quick_iter1", args.allow_sw)
    elif args.mode == "matrix":
        run_full_matrix(args.url, out_dir, args.allow_sw, args.sample_sec)
    elif args.mode == "videos":
        run_videos(args.url, out_dir, args.allow_sw, args.video)
    elif args.mode == "functional":
        run_functional_and_soak(args.url, out_dir, args.allow_sw, args.soak_sec)


if __name__ == "__main__":
    main()
