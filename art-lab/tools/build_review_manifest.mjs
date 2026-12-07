#!/usr/bin/env node
/**
 * Build art-lab/review/round1/manifest.json for the local browser review portal (/review.html).
 */
import fs from "node:fs";
import path from "node:path";
import { ALL_VARIANTS, collectAllPerfRows } from "./round1_board_helpers.mjs";

const ART_LAB = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const OUT_R1 = path.join(ART_LAB, "out", "round1");
const REVIEW_R1 = path.join(ART_LAB, "review", "round1");

const VARIANT_NOTES = {
  A1: {
    pros: ["真实 3.45m 骑楼廊道与凹窗防盗网阴影", "空调外机/落水管/电表箱/屋顶太阳能细节完整", "Blender 与 Three.js 材质色调一致"],
    cons: ["商铺招牌为纯色积木块，缺真实中文印刷质感", "人行道花箱植物为低模方块", "GLB 重复嵌图致下载达 26.56 MB，GPU p95 17.1–18.8ms"],
    defaultCam: "eye", defaultLight: "noon",
  },
  A2: {
    pros: ["整场仅 1,408 tris / 24–30 calls", "56m 驾驶视角 Interior Mapping 室内纵深可读"],
    cons: ["3.1m 近景阳台与防盗网完全拍扁", "9 张 2K 无损 PNG 致下载达 44.16 MB 超预算", "24F 塔楼烘焙反照率明显偏暗灰"],
    defaultCam: "drive", defaultLight: "noon",
  },
  A3: {
    pros: ["零照片纹理（0 MB VRAM / 0.69 MB 下载）", "倒角几何干练、9–11 Draw Calls"],
    cons: ["黏土体块模型感与写实海南城市方向冲突", "缺少真实生活材质与风化痕迹"],
    defaultCam: "drive", defaultLight: "noon",
  },
  B1: {
    pros: ["8 变体 3D 英雄椰树+涂白环纹干自然度高", "GPU p95 仅 2.66–3.50ms（470–534 fps）", "路面磨损 Decal、井盖、吹沙与盲道生活感极强"],
    cons: ["绿地灌木为粗糙低模多面体绿石头（第 2 轮必改）", "树干直接插地砖缺花岗岩树池"],
    defaultCam: "eye", defaultLight: "noon",
  },
  B2: {
    pros: ["远景可降低三角面密度"],
    cons: ["驾驶视角 Alpha Overdraw 致 GPU p95 46.36ms 崩溃", "近景出现明显点阵抖动噪点与穿帮树干"],
    defaultCam: "drive", defaultLight: "noon",
  },
  B3: {
    pros: ["多树种混植与路面 Shadow Cookie 树荫概念正确"],
    cons: ["榕树与榄仁为光面卡通绿坨+直杆假气根（红线违规）", "驾驶视角 GPU p95 达 30.76ms"],
    defaultCam: "eye", defaultLight: "noon",
  },
  C1: {
    pros: ["浅深物理吸收渐变与湿沙带最克制自然", "四视角 GPU p95 ≤ 11.48ms 稳过预算", "黄昏水路反射温暖柔和"],
    cons: ["航拍远景存在轻微波纹重复条纹", "远方 FogExp2 灰雾带截止较硬、近岸浪花偏柔"],
    defaultCam: "eye", defaultLight: "noon",
  },
  C2: {
    pros: ["近景 Gerstner 起伏与浅滩焦散非常生动", "礁石实时反射细腻"],
    cons: ["多 Pass 折射/反射致 GPU p95 12.2–17.9ms 超标", "航拍俯视出现规律网格状焦散方格"],
    defaultCam: "eye", defaultLight: "noon",
  },
  C3: {
    pros: ["无离屏 RT、VRAM 较低（70 MB）"],
    cons: ["卡通色带+短线高光与写实沙滩岩石严重混搭违和"],
    defaultCam: "eye", defaultLight: "noon",
  },
  D1: {
    pros: ["五塔照片匹配均值偏差仅 0.58%W（根治尖锥失真）", "全岛草坪压至 35.39%、补齐码头/泳池/广场/320椰树", "独立 CubeMap 反射细腻且 GPU p95 ≤ 4.94ms"],
    cons: ["三亚湾对岸 56 栋背景天际线仍为浅色方盒，第 2 轮需实景化"],
    defaultCam: "photo_match", defaultLight: "noon",
  },
  D2: {
    pros: ["56 栋天际线压至 224 tris / 3 calls，三段雾效色阶分明", "首屏下载仅 0.79 MB（-80%）、VRAM 22.7 MB（-58%）"],
    cons: ["去除了岛面 CC0 地面贴图导致主岛偏白模", "近岸 Layer 1 十字卡片在高空俯视显露无顶盖边缘"],
    defaultCam: "aerial", defaultLight: "noon",
  },
  D3: {
    pros: ["夜景五塔 UV 流动 LED 秀与青光大桥仅 2.47ms GPU", "夜间氛围极具三亚地标辨识度"],
    cons: ["日间未关闭 LED 着色器致 eye GPU p95 飙至 13.96ms", "three_night 桥下海面出现过曝扁平白青光带"],
    defaultCam: "night", defaultLight: "noon",
  },
  E1: {
    pros: ["唯一实装真骑楼 RainShelter 干湿遮蔽与高度衰减水洼反射", "3 级 CSM 全尺度阴影无锯齿、高度雾 Mie 散射自然", "post_rain_eye GPU p95 仅 3.84ms"],
    cons: ["晴天与阴天无云，天空略显空旷单调", "dusk_aerial GPU p95 14.30ms 需降 Cascade 1/2 分辨率"],
    defaultCam: "eye", defaultLight: "post_rain",
  },
  E2: {
    pros: ["实拍 HDRI 云景与金属球反射观感直观"],
    cons: ["离散 HDRI 无法连续昼夜插值，正午天空偏灰", "缺平面水洼与雨遮蔽、航拍单阴影锯齿", "11/12 视角 GPU p95 14.6–28.1ms 超标"],
    defaultCam: "eye", defaultLight: "dusk",
  },
  E3: {
    pros: ["3 采样程序化热带积云穹顶（<2ms）零外部 HDRI 补齐云天质感", "支持未来 24h 关键帧连续插值"],
    cons: ["黄昏暗部压暗发紫失真", "缺 CSM 级联阴影、RainShelter 与平面水洼反射"],
    defaultCam: "eye", defaultLight: "dusk",
  },
};

function scanVariantAssets(v) {
  const outDir = path.join(OUT_R1, v.exp, v.id);
  const files = fs.existsSync(outDir) ? fs.readdirSync(outDir).sort() : [];
  const images = [];
  const videos = [];
  const metrics = [];

  for (const f of files) {
    const webUrl = `/art-lab/out/round1/${v.exp}/${v.id}/${f}`;
    if (f.endsWith(".png")) {
      const engine = f.startsWith("blender_") ? "blender" : (f.startsWith("overlay_") ? "overlay" : "three");
      const mFile = f.replace(/\.png$/i, ".metrics.json");
      let mData = null;
      if (fs.existsSync(path.join(outDir, mFile))) {
        mData = JSON.parse(fs.readFileSync(path.join(outDir, mFile), "utf-8"));
      }
      images.push({
        name: f,
        label: f.replace(/\.png$/i, ""),
        engine,
        url: webUrl,
        metrics: mData,
      });
    } else if (f.endsWith(".mp4")) {
      const stat = fs.statSync(path.join(outDir, f));
      videos.push({
        name: f,
        label: f.replace(/\.mp4$/i, ""),
        url: webUrl,
        sizeMb: Number((stat.size / (1024 * 1024)).toFixed(2)),
      });
    } else if (f.endsWith(".metrics.json")) {
      const mData = JSON.parse(fs.readFileSync(path.join(outDir, f), "utf-8"));
      metrics.push({
        file: f,
        view: f.replace(/\.metrics\.json$/i, ""),
        ...mData,
      });
    }
  }

  const notes = VARIANT_NOTES[v.id] || { pros: [], cons: [], defaultCam: "eye", defaultLight: "noon" };
  return {
    ...v,
    ...notes,
    readmeUrl: `/art-lab/experiments/${v.exp}/${v.id}/README.md`,
    liveUrl: `/lab.html?exp=${v.exp}&v=${v.id}&cam=${notes.defaultCam}&light=${notes.defaultLight}`,
    images,
    videos,
    metrics,
  };
}

function main() {
  const perfRows = collectAllPerfRows(OUT_R1);
  const perfMap = new Map(perfRows.map((r) => [r.id, r]));

  const variants = ALL_VARIANTS.map((v) => {
    const scanned = scanVariantAssets(v);
    const p = perfMap.get(v.id);
    return {
      ...scanned,
      perfSummary: p || {},
      heroUrl: `/art-lab/out/round1/${v.heroImage}`,
    };
  });

  const boards = [
    { id: "board_master_15_overview", title: "15 套方案总览评审板 (AD H1)", desc: "五组实验十五套方案实机表现、AD 结论标签与性能成本速览", url: "/art-lab/review/round1/board_master_15_overview.png" },
    { id: "board_perf_cost_matrix", title: "性能与资源成本矩阵图", desc: "15 套方案最坏 Uncapped p95 / GPU p95 / Draw Calls / VRAM / 下载体积红线对照", url: "/art-lab/review/round1/board_perf_cost_matrix.png" },
    { id: "board_A_facades", title: "实验 A · 热带城市建筑立面对比板", desc: "A1 真实几何 Kit vs A2 烘焙视差 vs A3 零贴图风格化（Eye / Drive / Aerial）", url: "/art-lab/review/round1/board_A_facades.png" },
    { id: "board_B_corridor", title: "实验 B · 热带植被与街道对比板", desc: "B1 3D 英雄椰树 vs B2 3× Impostor vs B3 混种树荫（Eye / Drive / Aerial）", url: "/art-lab/review/round1/board_B_corridor.png" },
    { id: "board_C_coast", title: "实验 C · 热带海水与海岸过渡对比板", desc: "C1 深度吸收+SDF vs C2 Gerstner+焦散 vs C3 风格化分带（Eye / Dusk / Aerial）", url: "/art-lab/review/round1/board_C_coast.png" },
    { id: "board_D_phoenix", title: "实验 D · 凤凰岛地标与天际线对比板", desc: "D1 实测重建 vs D2 3层 Impostor vs D3 日间/黄昏/夜景 LED 秀", url: "/art-lab/review/round1/board_D_phoenix.png" },
    { id: "board_D_photomatch", title: "实验 D · 实景参考与照片轮廓匹配板", desc: "Wikimedia 实景照 vs D1/D2/D3 轮廓叠加误差（0.58%W / 0.62%W vs 3.0% 红线）", url: "/art-lab/review/round1/board_D_photomatch.png" },
    { id: "board_E_lighting", title: "实验 E · 四种天气与时段统一对照板", desc: "Noon / Dusk / Overcast / Post-Rain × E1 Blender / E1 / E2 / E3 同机位对照", url: "/art-lab/review/round1/board_E_lighting.png" },
    { id: "board_parity_cross_engine", title: "跨引擎一致性板 (Blender Cycles vs Three.js)", desc: "统一 AgX (exposure=0.90) 下 A–E 核心机位离线与实时双端一致度验证", url: "/art-lab/review/round1/board_parity_cross_engine.png" },
  ];

  const comparePresets = [
    {
      id: "A_eye", group: "Exp A · 建筑立面", title: "A1 vs A2 vs A3 · 近景步行 (Eye 3.1m)",
      items: [
        { label: "A1 Three Eye (ADOPT)", url: "/art-lab/out/round1/A/A1/three_eye.png" },
        { label: "A2 Three Eye (LOD1 Only)", url: "/art-lab/out/round1/A/A2/three_eye.png" },
        { label: "A3 Three Eye (REJECT)", url: "/art-lab/out/round1/A/A3/three_eye.png" },
        { label: "A1 Blender Eye (Ref)", url: "/art-lab/out/round1/A/A1/blender_eye.png" },
      ],
    },
    {
      id: "A_drive", group: "Exp A · 建筑立面", title: "A1 vs A2 vs A3 · 车行中景 (Drive 56m)",
      items: [
        { label: "A1 Three Drive", url: "/art-lab/out/round1/A/A1/three_drive.png" },
        { label: "A2 Three Drive", url: "/art-lab/out/round1/A/A2/three_drive.png" },
        { label: "A3 Three Drive", url: "/art-lab/out/round1/A/A3/three_drive.png" },
      ],
    },
    {
      id: "B_eye", group: "Exp B · 植被街道", title: "B1 vs B2 vs B3 · 步行树荫 (Eye 1.7m)",
      items: [
        { label: "B1 Three Eye (ADOPT)", url: "/art-lab/out/round1/B/B1/three_eye.png" },
        { label: "B2 Three Eye (REJECT)", url: "/art-lab/out/round1/B/B2/three_eye.png" },
        { label: "B3 Three Eye (REJECT)", url: "/art-lab/out/round1/B/B3/three_eye.png" },
        { label: "B1 Blender Eye (Ref)", url: "/art-lab/out/round1/B/B1/blender_eye.png" },
      ],
    },
    {
      id: "B_drive", group: "Exp B · 植被街道", title: "B1 vs B2 vs B3 · 驾驶视角 (Drive 1.3m)",
      items: [
        { label: "B1 Three Drive (3.5ms)", url: "/art-lab/out/round1/B/B1/three_drive.png" },
        { label: "B2 Three Drive (46.4ms)", url: "/art-lab/out/round1/B/B2/three_drive.png" },
        { label: "B3 Three Drive (30.8ms)", url: "/art-lab/out/round1/B/B3/three_drive.png" },
      ],
    },
    {
      id: "C_eye", group: "Exp C · 海水海岸", title: "C1 vs C2 vs C3 · 海岸近景 (Eye)",
      items: [
        { label: "C1 Three Eye (ADOPT)", url: "/art-lab/out/round1/C/C1/three_eye.png" },
        { label: "C2 Three Eye (PARTIAL)", url: "/art-lab/out/round1/C/C2/three_eye.png" },
        { label: "C3 Three Eye (REJECT)", url: "/art-lab/out/round1/C/C3/three_eye.png" },
        { label: "C1 Blender Eye (Ref)", url: "/art-lab/out/round1/C/C1/blender_eye.png" },
      ],
    },
    {
      id: "C_aerial", group: "Exp C · 海水海岸", title: "C1 vs C2 vs C3 · 航拍海湾 (Aerial)",
      items: [
        { label: "C1 Three Aerial", url: "/art-lab/out/round1/C/C1/three_aerial.png" },
        { label: "C2 Three Aerial (Caustic Grid)", url: "/art-lab/out/round1/C/C2/three_aerial.png" },
        { label: "C3 Three Aerial (Toon)", url: "/art-lab/out/round1/C/C3/three_aerial.png" },
      ],
    },
    {
      id: "D_photo", group: "Exp D · 凤凰岛", title: "实景照片 vs 轮廓叠加 vs Blender vs Three (D1)",
      items: [
        { label: "Real Photo (phoenix_island_01.jpg)", url: "/art-lab/refs/photos/phoenix_island_01.jpg" },
        { label: "D1 Contour Overlay (0.58%W)", url: "/art-lab/out/round1/D/D1/overlay_photo_match.png" },
        { label: "D1 Blender Photo-Match", url: "/art-lab/out/round1/D/D1/blender_photo_match.png" },
        { label: "D1 Three Photo-Match", url: "/art-lab/out/round1/D/D1/three_photo_match.png" },
      ],
    },
    {
      id: "D_aerial", group: "Exp D · 凤凰岛", title: "D1 vs D2 vs D3(Night) · 岛面与天际线",
      items: [
        { label: "D1 Three Aerial (CC0 Ground)", url: "/art-lab/out/round1/D/D1/three_aerial.png" },
        { label: "D2 Three Aerial (3-Layer Impostor)", url: "/art-lab/out/round1/D/D2/three_aerial.png" },
        { label: "D3 Three Night (LED Identity)", url: "/art-lab/out/round1/D/D3/three_night.png" },
        { label: "D3 Blender Night (Ref)", url: "/art-lab/out/round1/D/D3/blender_night.png" },
      ],
    },
    {
      id: "E_post_rain", group: "Exp E · 天气光照", title: "E1 vs E2 vs E3 · 雨后放晴与骑楼遮蔽 (Post-Rain Eye)",
      items: [
        { label: "E1 Blender Post-Rain (Ref)", url: "/art-lab/out/round1/E/E1/blender_post_rain_eye.png" },
        { label: "E1 Three Post-Rain (Shelter+Puddle)", url: "/art-lab/out/round1/E/E1/three_post_rain_eye.png" },
        { label: "E2 Three Post-Rain (HDRI)", url: "/art-lab/out/round1/E/E2/three_post_rain_eye.png" },
        { label: "E3 Three Post-Rain (Clouds)", url: "/art-lab/out/round1/E/E3/three_post_rain_eye.png" },
      ],
    },
    {
      id: "E_dusk", group: "Exp E · 天气光照", title: "E1 vs E2 vs E3 · 三亚湾日落 3° (Dusk Eye)",
      items: [
        { label: "E1 Blender Dusk (Ref)", url: "/art-lab/out/round1/E/E1/blender_dusk_eye.png" },
        { label: "E1 Three Dusk", url: "/art-lab/out/round1/E/E1/three_dusk_eye.png" },
        { label: "E2 Three Dusk", url: "/art-lab/out/round1/E/E2/three_dusk_eye.png" },
        { label: "E3 Three Dusk", url: "/art-lab/out/round1/E/E3/three_dusk_eye.png" },
      ],
    },
    {
      id: "E_noon", group: "Exp E · 天气光照", title: "E1 vs E2 vs E3 · 正午 70° (Noon Eye)",
      items: [
        { label: "E1 Blender Noon (Ref)", url: "/art-lab/out/round1/E/E1/blender_noon_eye.png" },
        { label: "E1 Three Noon", url: "/art-lab/out/round1/E/E1/three_noon_eye.png" },
        { label: "E2 Three Noon", url: "/art-lab/out/round1/E/E2/three_noon_eye.png" },
        { label: "E3 Three Noon (Cumulus)", url: "/art-lab/out/round1/E/E3/three_noon_eye.png" },
      ],
    },
    {
      id: "E_overcast", group: "Exp E · 天气光照", title: "E1 vs E2 vs E3 · 热带阴天 (Overcast Eye)",
      items: [
        { label: "E1 Blender Overcast (Ref)", url: "/art-lab/out/round1/E/E1/blender_overcast_eye.png" },
        { label: "E1 Three Overcast", url: "/art-lab/out/round1/E/E1/three_overcast_eye.png" },
        { label: "E2 Three Overcast", url: "/art-lab/out/round1/E/E2/three_overcast_eye.png" },
        { label: "E3 Three Overcast (Stratus)", url: "/art-lab/out/round1/E/E3/three_overcast_eye.png" },
      ],
    },
  ];

  const reports = [
    { id: "ad_review", title: "Round 1 独立艺术评审报告 (AD H1)", url: "/art-lab/review/round1/AD_REVIEW_REPORT.md" },
    { id: "unified_ad", title: "统一美术方向与 Round 2 验证方案", url: "/art-lab/review/round1/UNIFIED_ART_DIRECTION.md" },
    { id: "handover", title: "项目持久化交接文档 (HANDOVER.md)", url: "/art-lab/HANDOVER.md" },
    { id: "inventory", title: "Round 1 产物清单与校验 (INVENTORY.md)", url: "/art-lab/out/round1/INVENTORY.md" },
    { id: "brief", title: "Round 0 美术简报 (00_AD_BRIEF.md)", url: "/art-lab/docs/00_AD_BRIEF.md" },
  ];

  const manifest = {
    generatedAt: new Date().toISOString(),
    hardware: "ANGLE (Apple, ANGLE Metal Renderer: Apple M5, Unspecified Version) · 1600×900 DPR=1 Uncapped",
    boards,
    variants,
    comparePresets,
    reports,
  };

  const outPath = path.join(REVIEW_R1, "manifest.json");
  fs.writeFileSync(outPath, JSON.stringify(manifest, null, 2) + "\n", "utf-8");
  console.log(`[build_review_manifest] OK: ${outPath} (${variants.length} variants, ${boards.length} boards, ${comparePresets.length} presets)`);
}

main();
