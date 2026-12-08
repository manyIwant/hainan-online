#!/usr/bin/env python3
"""
Round 3 — Project Living Island Automated Playtest, Visual Capture & Video Verification Runner.
Modes:
  --mode playtest   Full 10-suite automated playtest (3 gameplay loops, 4 interiors, 6 vehicles,
                    NPC S0-S3 & rain shelter, save/reload persistence, ~1.1km² expansion,
                    30-minute simulated continuous day-night session & stability check).
  --mode shots      Capture 9 crisp 1600x900 visual verification screenshots covering Modeling 2.0,
                    3P avatar, 3 interiors, Route 8 bus/traffic, coastal dusk yacht/stall, night Qilou,
                    expanded ~1.1km² aerial, and live Game UI / Smartphone.
  --mode video      Record continuous gameplay walkthrough HD video(s) under art-lab/out/round3/videos/.
"""
import argparse
import base64
import json
import shutil
import subprocess
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
ART_LAB = REPO_ROOT / "art-lab"
OUT_R3 = ART_LAB / "out" / "round3"


def launch_browser(p):
    args = [
        "--enable-webgl",
        "--ignore-gpu-blocklist",
        "--disable-gpu-vsync",
        "--disable-frame-rate-limit",
        "--use-gl=angle",
        "--use-angle=swiftshader",
    ]
    exe = "/usr/bin/google-chrome" if Path("/usr/bin/google-chrome").exists() else None
    kwargs = {"headless": True, "args": args}
    if exe:
        kwargs["executable_path"] = exe
    return p.chromium.launch(**kwargs)


def open_living(browser, base_url: str, clean: bool = True, width: int = 1600, height: int = 900):
    ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
    page = ctx.new_page()

    console_errors = []
    failed_requests = []
    transfer_bytes = 0
    breakdown = {}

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
        ext = Path(resp.url.split("?")[0]).suffix.lower() or "other"
        breakdown[ext] = breakdown.get(ext, 0) + sz

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    page.on("requestfailed", on_req_failed)
    page.on("response", on_response)

    url = f"{base_url}/living.html?autostart=1" + ("&clean=1" if clean else "")
    t0 = time.time()
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => Boolean(window.__GAME__ && window.__GAME__.ready)", timeout=110000)
    page.evaluate("() => window.__GAME__.setPaused(true)")
    page.wait_for_load_state("networkidle", timeout=35000)
    page.evaluate("() => window.__GAME__.stepFrame(33.33)")
    boot_sec = round(time.time() - t0, 2)

    net = {
        "boot_sec": boot_sec,
        "console_errors": console_errors,
        "failed_requests": failed_requests,
        "transfer_mb": round(transfer_bytes / (1024 * 1024), 2),
        "asset_breakdown_mb": {k: round(v / (1024 * 1024), 3) for k, v in sorted(breakdown.items())},
    }
    return ctx, page, net


def save_canvas_png(page, out_png: Path):
    data_url = page.evaluate("() => document.querySelector('#app canvas').toDataURL('image/png')")
    out_png.write_bytes(base64.b64decode(data_url.split(",", 1)[1]))


def run_playtest(base_url: str, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {"tests": {}, "details": {}}

    with sync_playwright() as p:
        browser = launch_browser(p)
        ctx, page, net = open_living(browser, base_url, clean=True)
        report["network"] = net
        print(f"[playtest] booted in {net['boot_sec']}s | transfer={net['transfer_mb']}MB errs={len(net['console_errors'])} fails={len(net['failed_requests'])}", flush=True)

        # Test 1: Boot, Errors & Core Transfer Budget
        report["tests"]["zero_errors_and_budget"] = (
            len(net["console_errors"]) == 0
            and len(net["failed_requests"]) == 0
            and net["transfer_mb"] <= 25.0
        )

        # Test 2: 1P / 3P / Free-cam switching & building wall collision
        cam_res = page.evaluate("""() => {
            window.__GAME__.startNewGame();
            const modes = [];
            for (const m of ['third_person', 'first_person', 'free', 'third_person']) {
                window.__GAME__.setCameraMode(m);
                modes.push(window.__GAME__.getState().cameraMode);
            }
            // Walk straight into back wall of Yefeng Convenience Store to verify interior wall collision
            window.__GAME__.setPlayerPose([162.0, 2.08, -464.5], 0, 0); // facing -Z toward back wall at -465.8
            let hit = false;
            for (let i = 0; i < 8; i++) {
                const r = window.__GAME__.stepMoveTest(0.45, 0);
                if (r.collided) hit = true;
            }
            return { modes, hit, finalPos: window.__GAME__.getState().position };
        }""")
        report["tests"]["camera_modes_and_collision"] = (
            cam_res["modes"] == ["third_person", "first_person", "free", "third_person"] and bool(cam_res["hit"])
        )
        report["details"]["camera_collision"] = cam_res
        print(f"[playtest] 2/10 camera_modes_and_collision={report['tests']['camera_modes_and_collision']}", flush=True)

        # Test 3: All 4 Walk-In G4 Interiors + Interior Acoustic Muffle
        int_res = page.evaluate("""() => {
            const targets = [
                ['yefeng_convenience', [162.0, 2.08, -460.5]],
                ['residence_lobby',    [180.0, 2.08, -463.5]],
                ['qingbuliang_eatery', [162.0, 2.08, -425.5]],
                ['haifeng_cafe',       [56.0,  2.08, -444.5]],
            ];
            const visited = [];
            let muffleMax = 0;
            for (const [id, pos] of targets) {
                window.__GAME__.setPlayerPose(pos, 0, 0);
                window.__GAME__.stepSimSeconds(1.0);
                const st = window.__GAME__.getState();
                visited.push({ expected: id, actual: st.activeInteriorId, muffle: st.audio.interiorMuffle });
                muffleMax = Math.max(muffleMax, st.audio.interiorMuffle);
            }
            return { visited, muffleMax };
        }""")
        report["tests"]["four_walkin_interiors_and_acoustics"] = (
            all(v["expected"] == v["actual"] for v in int_res["visited"]) and int_res["muffleMax"] >= 0.6
        )
        report["details"]["interiors"] = int_res
        print(f"[playtest] 3/10 four_walkin_interiors={report['tests']['four_walkin_interiors_and_acoustics']}", flush=True)

        # Test 4: Loop B — Shop Purchase + Residence Rest & Save -> Reload -> Continue Persistence!
        loop_b = page.evaluate("""() => {
            window.__GAME__.startNewGame();
            const m0 = window.__GAME__.getState().money;
            const bought = window.__GAME__.buyItem('yefeng_convenience', 'hainan_breakfast_bun');
            const m1 = window.__GAME__.getState().money;
            const inv1 = window.__GAME__.getState().inventoryCount;
            window.__GAME__.setPlayerPose([180.0, 2.08, -463.5], 0.5, 0);
            const saved = window.__GAME__.restAndSave(true);
            return { m0, bought, m1, inv1, savedDay: saved.dayNumber, savedMoney: saved.money };
        }""")
        # Actually reload the page and call continueGame() to prove real persistence!
        page.reload(wait_until="domcontentloaded", timeout=60000)
        page.wait_for_function("() => Boolean(window.__GAME__ && window.__GAME__.ready)", timeout=110000)
        page.evaluate("() => window.__GAME__.setPaused(true)")
        reloaded = page.evaluate("""() => {
            const ok = window.__GAME__.continueGame();
            const st = window.__GAME__.getState();
            return { ok, day: st.day, money: st.money, inv: st.inventoryCount, pos: st.position };
        }""")
        report["tests"]["loop_b_shop_save_reload"] = (
            loop_b["bought"]
            and loop_b["m1"] < loop_b["m0"]
            and reloaded["ok"]
            and reloaded["day"] == loop_b["savedDay"]
            and reloaded["money"] == loop_b["savedMoney"]
            and reloaded["inv"] == loop_b["inv1"]
        )
        report["details"]["loop_b_save_reload"] = {"before": loop_b, "after_reload": reloaded}
        print(f"[playtest] 4/10 loop_b_shop_save_reload={report['tests']['loop_b_shop_save_reload']}", flush=True)

        # Test 5: Loop C — Multi-Step Delivery Commission with Rain Bonus + Tour Guide Steps
        loop_c = page.evaluate("""() => {
            window.__GAME__.setWeather('post_rain');
            window.__GAME__.stepSimSeconds(2.0);
            const moneyBefore = window.__GAME__.getState().money;
            // Step 1: Pick up Qingbuliang inside Apo Eatery
            window.__GAME__.setPlayerPose([162.0, 2.08, -425.0], 0, 0);
            window.__GAME__.buyItem('qingbuliang_eatery', 'coconut_qingbuliang');
            // Step 2: Deliver to Coconut Vendor at Sanya Bay Promenade during rain!
            window.__GAME__.setPlayerPose([6.0, 2.06, -412.0], 0, 0);
            window.__GAME__.triggerInteractable('interact_coconut_stall');
            window.__GAME__.closeModal();
            // Also check NPC rain-shelter reflex!
            window.__GAME__.stepSimSeconds(3.0);
            const st = window.__GAME__.getState();
            const deliv = st.quests.find(q => q.id === 'quest_delivery_qingbuliang');
            return { moneyBefore, moneyAfter: st.money, deliv, npcSheltering: st.npcSheltering, activeEvents: st.activeEvents };
        }""")
        report["tests"]["loop_c_delivery_and_rain_reflex"] = (
            loop_c["deliv"]["status"] == "completed"
            and loop_c["npcSheltering"] >= 10
            and "ev_tropical_rain" in loop_c["activeEvents"]
        )
        report["details"]["loop_c"] = loop_c
        print(f"[playtest] 5/10 loop_c_delivery_and_rain_reflex={report['tests']['loop_c_delivery_and_rain_reflex']} (sheltering={loop_c['npcSheltering']})", flush=True)

        # Test 6: Loop A — Coastal Exploration + In-Game Photography Mode + Photographer Commission
        loop_a = page.evaluate("""() => {
            window.__GAME__.setWeather('dusk');
            window.__GAME__.setPlayerPose([-35.0, 1.25, -408.0], 0.9, 0.04);
            window.__GAME__.setLookAt([-35.0, 2.8, -408.0], [-220.0, 18.0, -240.0], 39);
            window.__GAME__.stepSimSeconds(1.5);
            const photo = window.__GAME__.capturePhoto(50);
            const st = window.__GAME__.getState();
            const pq = st.quests.find(q => q.id === 'quest_photo_phoenix');
            return {
                photoTitle: photo.title,
                photoScore: photo.score,
                hasThumb: photo.dataUrl.startsWith('data:image/jpeg'),
                photoCount: st.photoCount,
                poisDiscovered: st.discoveredPois.length,
                photoQuest: pq,
                activeEvents: st.activeEvents,
            };
        }""")
        report["tests"]["loop_a_explore_and_photography"] = (
            loop_a["hasThumb"] and loop_a["photoScore"] >= 70 and loop_a["photoQuest"]["status"] == "completed"
        )
        report["details"]["loop_a"] = loop_a
        print(f"[playtest] 6/10 loop_a_explore_and_photography={report['tests']['loop_a_explore_and_photography']} (score={loop_a['photoScore']})", flush=True)

        # Test 7: 6-Type Vehicles & Public Transit (Sedan, SUV, Scooter, Bicycle, Route 8 Bus, Sightseeing Yacht)
        veh_res = page.evaluate("""() => {
            const tried = [];
            for (const vid of ['veh_player_sedan', 'veh_player_suv', 'veh_player_scooter', 'veh_player_bicycle']) {
                const ok = window.__GAME__.enterVehicle(vid);
                tried.push({ vid, ok, active: window.__GAME__.getState().activeVehicle });
                window.__GAME__.exitVehicle();
            }
            // Board Route 8 Coastal Bus and ride 8 seconds!
            window.__GAME__.boardBus();
            const busStart = window.__GAME__.getState().bus.pos;
            window.__GAME__.stepSimSeconds(8.0);
            const busEnd = window.__GAME__.getState().bus.pos;
            const busMoved = Math.hypot(busEnd[0] - busStart[0], busEnd[2] - busStart[2]);
            window.__GAME__.exitVehicle();

            // Board Sightseeing Yacht and cruise 6 seconds!
            window.__GAME__.boardYacht();
            const yStart = window.__GAME__.getState().position;
            window.__GAME__.stepSimSeconds(6.0);
            const yEnd = window.__GAME__.getState().position;
            const yachtMoved = Math.hypot(yEnd[0] - yStart[0], yEnd[2] - yStart[2]);
            window.__GAME__.exitVehicle();

            return { tried, busMoved: Number(busMoved.toFixed(1)), yachtMoved: Number(yachtMoved.toFixed(1)), traffic: window.__GAME__.getState().traffic };
        }""")
        report["tests"]["six_vehicles_bus_and_yacht"] = (
            all(t["ok"] for t in veh_res["tried"])
            and veh_res["busMoved"] > 5.0
            and veh_res["yachtMoved"] > 5.0
            and veh_res["traffic"]["activeAiVehicles"] >= 6
        )
        report["details"]["vehicles_transit"] = veh_res
        print(f"[playtest] 7/10 six_vehicles_bus_and_yacht={report['tests']['six_vehicles_bus_and_yacht']} (busMoved={veh_res['busMoved']}m yachtMoved={veh_res['yachtMoved']}m)", flush=True)

        # Test 8: ~1.11km² Continuous Expansion Streamer (Jiefang Rd & North Palm Belt)
        exp_res = page.evaluate("""() => {
            window.__GAME__.setPlayerPose([430.0, 2.1, -482.0], 0, 0);
            window.__GAME__.stepSimSeconds(1.0);
            const st = window.__GAME__.getState();
            return {
                expansion: st.expansion,
                jiefangDiscovered: st.discoveredPois.includes('poi_jiefang_expansion'),
                npcLod: st.npcLod,
            };
        }""")
        report["tests"]["expansion_1km2_streaming"] = (
            exp_res["expansion"]["explorableKm2"] >= 1.0
            and exp_res["expansion"]["activeSectors"] >= 3
            and exp_res["jiefangDiscovered"]
        )
        report["details"]["expansion"] = exp_res
        print(f"[playtest] 8/10 expansion_1km2_streaming={report['tests']['expansion_1km2_streaming']} (sectors={exp_res['expansion']['activeSectors']}/{exp_res['expansion']['totalSectors']})", flush=True)

        # Test 9: Stratified NPC S0-S3 Simulation LOD Distribution
        lod_res = page.evaluate("""() => {
            window.__GAME__.setPlayerPose([165.0, 2.08, -450.0], 0, 0);
            window.__GAME__.setWeather('noon');
            window.__GAME__.stepSimSeconds(2.0);
            return window.__GAME__.getState().npcLod;
        }""")
        total_npcs = sum(lod_res.values())
        report["tests"]["npc_s0_s3_stratified_lod"] = total_npcs >= 35 and lod_res["S0"] >= 6 and (lod_res["S1"] + lod_res["S2"] + lod_res["S3"]) >= 10
        report["details"]["npc_lod"] = lod_res
        print(f"[playtest] 9/10 npc_s0_s3_stratified_lod={report['tests']['npc_s0_s3_stratified_lod']} ({lod_res})", flush=True)

        # Test 10: 30-Minute Simulated Continuous Day-Night Playtest (1800s simulated world time across full 24h cycle!)
        print("[playtest] 10/10 Running 30-minute simulated continuous Living Island playtest (1800s sim time)...", flush=True)
        soak_samples = []
        route = [
            (180, -456, "noon", 8.5),
            (162, -460, "noon", 11.5),
            (56, -444, "post_rain", 14.5),
            (-26, -405, "dusk", 18.2),
            (162, -426, "night", 21.0),
            (430, -482, "noon", 9.0),
        ]
        # 1-frame GPU VBO warm-up across all route zones so Three.js uploads static buffers once before soak leak measurement
        for px, pz, w, hr in route:
            page.evaluate("([x, z, w, h]) => { window.__GAME__.setPlayerPose([x, 2.1, z], 0.4, 0); window.__GAME__.setWeather(w); window.__GAME__.setHour(h); window.__GAME__.stepFrame(33.33); }", [px, pz, w, hr])

        m0 = page.evaluate("() => window.__GAME__.metrics(0)")
        for idx, (px, pz, w, hr) in enumerate(route):
            page.evaluate("([x, z, w, h]) => { window.__GAME__.setPlayerPose([x, 2.1, z], 0.4, 0); window.__GAME__.setWeather(w); window.__GAME__.setHour(h); window.__GAME__.stepSimSeconds(300); window.__GAME__.stepFrame(33.33); }", [px, pz, w, hr])
            m = page.evaluate("() => window.__GAME__.metrics(0)")
            soak_samples.append({
                "sim_min": (idx + 1) * 5,
                "weather": w,
                "calls": m["draw_calls"],
                "tris": m["triangles"],
                "geoms": m["geometries"],
                "tex": m["textures"],
                "vram_mb": m["vram_est_mb"],
                "heap_mb": m["js_heap_mb"],
            })
            print(f"  [soak 30m] sim={((idx+1)*5):2d}min ({w:9s}) calls={m['draw_calls']:3d} tris={m['triangles']//1000:4d}k geoms={m['geometries']} tex={m['textures']} heap={m['js_heap_mb']}MB", flush=True)

        geoms = [s["geoms"] for s in soak_samples]
        texs = [s["tex"] for s in soak_samples]
        calls = [s["calls"] for s in soak_samples]
        tris = [s["tris"] for s in soak_samples]
        heaps = [s["heap_mb"] for s in soak_samples if s["heap_mb"] is not None]
        plateau_geoms = geoms[2:] if len(geoms) >= 4 else geoms
        report["tests"]["playtest_30min_simulated_stable"] = (
            len(net["console_errors"]) == 0
            and max(geoms) - min(geoms) <= 24
            and max(plateau_geoms) - min(plateau_geoms) <= 8
            and max(texs) - min(texs) <= 2
            and max(tris) <= 1650000
            and (not heaps or (max(heaps) - min(heaps)) <= 25.0)
        )
        report["details"]["soak_30min"] = {
            "simulated_minutes": 30,
            "samples": soak_samples,
            "calls_min_max": [min(calls), max(calls)],
            "tris_min_max": [min(tris), max(tris)],
            "geoms_min_max": [min(geoms), max(geoms)],
            "texs_min_max": [min(texs), max(texs)],
            "vram_mb": m0["vram_est_mb"],
            "console_errors": len(net["console_errors"]),
        }
        report["all_passed"] = all(report["tests"].values())

        out_json = out_dir / "r3_playtest_report.json"
        out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print("[playtest] ALL TESTS:", json.dumps(report["tests"], indent=2), flush=True)
        print(f"[playtest] ALL_PASSED={report['all_passed']} -> {out_json}", flush=True)
        ctx.close()
        browser.close()


def run_shots(base_url: str, out_dir: Path):
    shot_dir = out_dir / "shots"
    shot_dir.mkdir(parents=True, exist_ok=True)
    telemetry = []

    with sync_playwright() as p:
        browser = launch_browser(p)
        ctx, page, net = open_living(browser, base_url, clean=True)

        # (filename, weather, hour, setup_js)
        specs = [
            (
                "r3_01_hero_qilou_3p.png", "noon", 10.5,
                "window.__GAME__.setCameraMode('third_person'); window.__GAME__.setPlayerPose([171.0, 2.08, -451.5], 0.35, -0.05); window.__GAME__.stepSimSeconds(2.0);"
            ),
            (
                "r3_02_interior_yefeng.png", "noon", 10.5,
                "window.__GAME__.setCameraMode('first_person'); window.__GAME__.setPlayerPose([163.5, 2.08, -458.5], 0.1, -0.04); window.__GAME__.stepSimSeconds(1.2); window.__GAME__.setLookAt([163.6, 3.65, -457.8], [162.8, 3.25, -464.5], 62);"
            ),
            (
                "r3_03_interior_cafe_rain.png", "post_rain", 15.0,
                "window.__GAME__.setCameraMode('first_person'); window.__GAME__.setPlayerPose([56.2, 2.08, -442.5], 0.1, -0.04); window.__GAME__.stepSimSeconds(2.5); window.__GAME__.setLookAt([56.0, 3.65, -441.8], [56.5, 3.35, -448.8], 64);"
            ),
            (
                "r3_04_interior_qingbuliang.png", "dusk", 18.0,
                "window.__GAME__.setCameraMode('first_person'); window.__GAME__.setPlayerPose([162.0, 2.08, -427.5], 3.14, -0.04); window.__GAME__.stepSimSeconds(1.5); window.__GAME__.setLookAt([162.0, 3.65, -427.8], [161.5, 3.35, -421.0], 64);"
            ),
            (
                "r3_05_route8_bus_and_traffic.png", "noon", 11.2,
                "window.__GAME__.setCameraMode('free'); window.__GAME__.stepSimSeconds(4.0); const bp = window.__GAME__.getState().bus.pos; window.__GAME__.setLookAt([bp[0]+14, 5.2, bp[2]+10], [bp[0], 3.2, bp[2]], 50);"
            ),
            (
                "r3_06_coast_coconut_yacht_dusk.png", "dusk", 18.25,
                "window.__GAME__.setCameraMode('free'); window.__GAME__.stepSimSeconds(2.0); window.__GAME__.setLookAt([-18.0, 4.6, -418.0], [-68.0, 2.6, -385.0], 54);"
            ),
            (
                "r3_07_night_qilou_lamps.png", "night", 21.0,
                "window.__GAME__.setCameraMode('free'); window.__GAME__.stepSimSeconds(2.0); window.__GAME__.setLookAt([186.0, 4.2, -446.0], [156.0, 5.0, -458.0], 54);"
            ),
            (
                "r3_08_expansion_aerial.png", "noon", 11.5,
                "window.__GAME__.setCameraMode('free'); window.__GAME__.setPlayerPose([340.0, 2.1, -460.0], 0, 0); window.__GAME__.stepSimSeconds(1.5); window.__GAME__.setLookAt([520.0, 175.0, -180.0], [180.0, 10.0, -440.0], 50);"
            ),
            (
                "r3_10_interior_residence.png", "noon", 10.5,
                "window.__GAME__.setCameraMode('first_person'); window.__GAME__.setPlayerPose([180.0, 2.08, -461.2], 0.1, -0.04); window.__GAME__.stepSimSeconds(1.2); window.__GAME__.setLookAt([180.0, 3.7, -460.8], [180.6, 3.3, -468.2], 64);"
            ),
        ]

        for fname, weather, hr, js in specs:
            page.evaluate("([w, h]) => { window.__GAME__.setWeather(w); window.__GAME__.setHour(h); }", [weather, hr])
            page.evaluate(f"() => {{ {js} }}")
            page.evaluate("() => window.__GAME__.stepFrame(33.33)")
            out_p = shot_dir / fname
            save_canvas_png(page, out_p)
            m = page.evaluate("() => window.__GAME__.metrics(0)")
            rec = {
                "shot": fname,
                "weather": weather,
                "hour": hr,
                "draw_calls": m["draw_calls"],
                "triangles": m["triangles"],
                "vram_est_mb": m["vram_est_mb"],
                "geometries": m["geometries"],
                "textures": m["textures"],
                "npcLod": m["npcLod"],
                "expansion": m["expansion"],
            }
            telemetry.append(rec)
            print(f"[shot] {fname:34s} calls={m['draw_calls']:3d} tris={m['triangles']//1000:4d}k vram={m['vram_est_mb']:.0f}MB", flush=True)

        # Shot 9: Live Game UI + Minimap + 「椰岛通」Smartphone Overlay over live 3D frame (zero SwiftShader compositor stall!)
        page.evaluate("""() => {
            window.__GAME__.setCleanUi(false);
            window.__GAME__.setWeather('noon');
            window.__GAME__.setHour(10.5);
            window.__GAME__.setCameraMode('third_person');
            window.__GAME__.setPlayerPose([171.0, 2.08, -451.5], 0.35, -0.05);
            window.__GAME__.stepFrame(33.33);
            window.__GAME__.stepFrame(33.33);
            window.__GAME__.togglePhone(true, 'map');
            // Freeze WebGL canvas pixels into a backdrop <img> so Playwright DOM screenshot composites in <0.5s under SwiftShader!
            const c = document.querySelector('#app canvas');
            const img = document.createElement('img');
            img.id = '__r3_shot_bg';
            img.src = c.toDataURL('image/png');
            img.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;object-fit:cover;z-index:0;pointer-events:none;';
            document.body.insertBefore(img, document.body.firstChild);
            c.style.visibility = 'hidden';
            const st = document.createElement('style');
            st.id = '__r3_shot_css';
            st.textContent = '* { backdrop-filter: none !important; -webkit-backdrop-filter: none !important; }';
            document.head.appendChild(st);
        }""")
        page.wait_for_timeout(250)
        ui_png = shot_dir / "r3_09_ui_phone_and_hud.png"
        page.screenshot(path=str(ui_png), timeout=25000, animations="disabled")
        page.evaluate("""() => {
            document.getElementById('__r3_shot_bg')?.remove();
            document.getElementById('__r3_shot_css')?.remove();
            const c = document.querySelector('#app canvas');
            if (c) c.style.visibility = 'visible';
        }""")
        print(f"[shot] r3_09_ui_phone_and_hud.png saved (full DOM HUD + Smartphone + 3D backdrop)", flush=True)

        summary = {"network": net, "shots": telemetry}
        (out_dir / "r3_shots_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
        ctx.close()
        browser.close()


def run_video(base_url: str, out_dir: Path):
    vid_dir = out_dir / "videos"
    vid_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = out_dir / "_tmp_r3_vid"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # Continuous player behavior chain video:
    # Residence Qilou -> Walk into Yefeng Store -> Out onto Guangming St -> Coast & Yacht Pier at Golden Hour!
    keyframes = [
        # (pos, look, weather, hour)
        ([180.0, 3.7, -456.0], [162.0, 4.2, -460.0], "noon", 9.5),
        ([166.0, 3.7, -454.5], [162.0, 3.8, -461.0], "noon", 10.0),
        ([162.0, 3.6, -458.5], [162.5, 3.1, -464.0], "noon", 10.5),  # Inside Yefeng Store!
        ([162.0, 3.7, -452.0], [120.0, 4.5, -442.0], "noon", 11.2),  # Back out on Guangming St
        ([105.0, 3.8, -438.0], [56.0, 4.2, -444.0], "noon", 13.0),   # Approaching Haifeng Cafe
        ([56.0, 3.6, -442.8], [57.0, 3.1, -448.0], "post_rain", 15.0), # Sheltering inside Haifeng Cafe!
        ([20.0, 3.6, -420.0], [-25.0, 3.2, -406.0], "dusk", 18.0),   # Walking out to Sanya Bay Promenade
        ([-26.0, 3.2, -408.0], [-140.0, 12.0, -290.0], "dusk", 18.35), # Boardwalk, Yacht & Phoenix Sunset!
    ]
    n_frames = 28

    with sync_playwright() as p:
        browser = launch_browser(p)
        ctx, page, _ = open_living(browser, base_url, clean=True, width=1280, height=720)
        page.evaluate("() => window.__GAME__.setCameraMode('free')")
        prev_w = None

        for fi in range(n_frames):
            u = fi / max(1, n_frames - 1)
            seg = u * (len(keyframes) - 1)
            i = min(len(keyframes) - 2, int(seg))
            f = seg - i
            p0, l0, w0, h0 = keyframes[i]
            p1, l1, w1, h1 = keyframes[i + 1]
            pos = [p0[k] + (p1[k] - p0[k]) * f for k in range(3)]
            look = [l0[k] + (l1[k] - l0[k]) * f for k in range(3)]
            w = w0 if f < 0.5 else w1
            h = h0 + (h1 - h0) * f
            if w != prev_w:
                page.evaluate("(w) => window.__GAME__.setWeather(w)", w)
                prev_w = w
            page.evaluate("([h, p, l]) => { window.__GAME__.setHour(h); window.__GAME__.setPlayerPose([p[0], 2.08, p[2]], 0, 0); window.__GAME__.stepSimSeconds(0.5); window.__GAME__.setLookAt(p, l, 56); window.__GAME__.stepFrame(33.33); }", [h, pos, look])
            save_canvas_png(page, tmp_dir / f"f_{fi:04d}.png")
            if fi % 7 == 0 or fi == n_frames - 1:
                print(f"  [r3_video] frame {fi+1}/{n_frames} ({w} {h:.1f}h)", flush=True)

        out_mp4 = vid_dir / "r3_living_day_walkthrough.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-framerate", "5",
            "-i", str(tmp_dir / "f_%04d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", "-movflags", "+faststart",
            str(out_mp4),
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.rmtree(tmp_dir)
        print(f"[r3_video] Saved {out_mp4} ({out_mp4.stat().st_size / (1024*1024):.2f} MB)", flush=True)
        ctx.close()
        browser.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:5190")
    ap.add_argument("--mode", choices=["playtest", "shots", "video"], required=True)
    args = ap.parse_args()
    if args.mode == "playtest":
        run_playtest(args.url, OUT_R3)
    elif args.mode == "shots":
        run_shots(args.url, OUT_R3)
    elif args.mode == "video":
        run_video(args.url, OUT_R3)


if __name__ == "__main__":
    main()
