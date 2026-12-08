#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 3 — HD Review Board Builder
Generates 4 crisp, publication-grade 2x2 HD review boards (2480x1480) under art-lab/review/round3/:
  1. board_r3_living_hero.png            — Hero Qilou 3P, Route 8 Bus & Traffic, Dusk Coast/Yacht, Night Lamps
  2. board_r3_interiors.png              — 3 Walk-In G4 Interiors (Yefeng, Haifeng Cafe Rain, Qingbuliang) + Live HUD & Smartphone
  3. board_r3_before_after_r2_vs_r3.png  — Round 2 vs Round 3 direct streetscape & ~1.11km² aerial expansion comparison
  4. board_r3_gameplay_and_expansion.png — 3P Gameplay/UI, Dusk Coastal Photography, Autonomous Bus/Traffic, Expanded Aerial
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[2]
R3_SHOTS = REPO_ROOT / "art-lab/out/round3/shots"
R2_SHOTS = REPO_ROOT / "art-lab/out/round2/realtime"
OUT_DIR = REPO_ROOT / "art-lab/review/round3"
OUT_DIR.mkdir(parents=True, exist_ok=True)

FONT_BOLD_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
FONT_REG_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def load_font(candidates, size: int):
    for p in candidates:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def build_2x2_board(out_name: str, title: str, subtitle: str, panels: list[tuple[Path, str, str]]):
    W, H = 2480, 1500
    PAD = 36
    HDR_H = 112
    GAP = 26
    CAP_H = 54

    cell_w = (W - PAD * 2 - GAP) // 2
    cell_h = (H - HDR_H - PAD * 2 - GAP) // 2
    img_h = cell_h - CAP_H

    canvas = Image.new("RGB", (W, H), (14, 19, 26))
    draw = ImageDraw.Draw(canvas)

    f_title = load_font(FONT_BOLD_CANDIDATES, 38)
    f_sub = load_font(FONT_REG_CANDIDATES, 22)
    f_cap = load_font(FONT_BOLD_CANDIDATES, 23)
    f_meta = load_font(FONT_REG_CANDIDATES, 19)

    # Header bar
    draw.rectangle([0, 0, W, HDR_H], fill=(19, 27, 37))
    draw.rectangle([0, HDR_H - 3, W, HDR_H], fill=(42, 168, 178))
    draw.text((PAD, 20), title, fill=(246, 249, 252), font=f_title)
    draw.text((PAD, 70), subtitle, fill=(154, 186, 204), font=f_sub)

    for idx, (img_path, label, note) in enumerate(panels[:4]):
        col = idx % 2
        row = idx // 2
        x0 = PAD + col * (cell_w + GAP)
        y0 = HDR_H + PAD + row * (cell_h + GAP)

        # Card frame
        draw.rounded_rectangle([x0 - 2, y0 - 2, x0 + cell_w + 2, y0 + cell_h + 2], radius=10, fill=(24, 33, 45), outline=(49, 68, 86), width=2)

        if img_path.exists():
            im = Image.open(img_path).convert("RGB")
            # Cover-crop to exact (cell_w, img_h) preserving aspect ratio
            src_ratio = im.width / im.height
            dst_ratio = cell_w / img_h
            if src_ratio > dst_ratio:
                new_h = img_h
                new_w = int(round(img_h * src_ratio))
                im = im.resize((new_w, new_h), Image.Resampling.LANCZOS)
                left = (new_w - cell_w) // 2
                im = im.crop((left, 0, left + cell_w, img_h))
            else:
                new_w = cell_w
                new_h = int(round(cell_w / src_ratio))
                im = im.resize((new_w, new_h), Image.Resampling.LANCZOS)
                top = (new_h - img_h) // 2
                im = im.crop((0, top, cell_w, top + img_h))
            canvas.paste(im, (x0, y0))
        else:
            draw.rectangle([x0, y0, x0 + cell_w, y0 + img_h], fill=(40, 24, 24))
            draw.text((x0 + 24, y0 + 24), f"MISSING: {img_path.name}", fill=(255, 160, 160), font=f_cap)

        # Caption strip
        cy = y0 + img_h
        draw.rectangle([x0, cy, x0 + cell_w, y0 + cell_h], fill=(20, 28, 38))
        draw.text((x0 + 16, cy + 12), label, fill=(240, 247, 252), font=f_cap)
        bbox = draw.textbbox((0, 0), note, font=f_meta)
        nw = bbox[2] - bbox[0]
        draw.text((x0 + cell_w - nw - 16, cy + 15), note, fill=(140, 206, 214), font=f_meta)

    out_path = OUT_DIR / out_name
    canvas.save(out_path, optimize=True)
    print(f"[board] saved {out_path} ({out_path.stat().st_size // 1024} KB)")


def main():
    meta = {}
    summary_p = REPO_ROOT / "art-lab/out/round3/r3_shots_summary.json"
    if summary_p.exists():
        data = json.loads(summary_p.read_text(encoding="utf-8"))
        for row in data.get("shots", []):
            meta[row["shot"]] = f"Calls {row['draw_calls']} | Tris {row['triangles']//1000}k | VRAM {row['vram_est_mb']:.0f}MB"

    build_2x2_board(
        "board_r3_living_hero.png",
        "HAINAN ONLINE · ROUND 3 — PROJECT LIVING ISLAND HERO VIEWS",
        "Sanya Bay Open World · 4 Walk-In G4 Qilou Venues · Autonomous Route 8 Bus & Traffic · 38 Stratified Citizens · Cloud WebGL2 Preview",
        [
            (R3_SHOTS / "r3_01_hero_qilou_3p.png", "A · 骑楼老街第三人称漫游 (G4 椰风便利店)", meta.get("r3_01_hero_qilou_3p.png", "Noon · 3P Camera")),
            (R3_SHOTS / "r3_05_route8_bus_and_traffic.png", "B · 8路滨海公交与 GIS 自主车流", meta.get("r3_05_route8_bus_and_traffic.png", "Noon · Transit & Traffic")),
            (R3_SHOTS / "r3_06_coast_coconut_yacht_dusk.png", "C · 三亚湾日落椰林、游艇码头与凤凰岛", meta.get("r3_06_coast_coconut_yacht_dusk.png", "Dusk 18:15 · Coast")),
            (R3_SHOTS / "r3_07_night_qilou_lamps.png", "D · 夜间骑楼中文灯箱与路灯暖光池", meta.get("r3_07_night_qilou_lamps.png", "Night 21:00 · Qilou")),
        ],
    )

    build_2x2_board(
        "board_r3_interiors.png",
        "HAINAN ONLINE · ROUND 3 — ALL 4 WALK-IN G4 INTERIORS",
        "Zero-Loading Seamless Walk-In Interiors · Operable Glass Doors · Indoor Acoustic Isolation · Zero Shadow Acne",
        [
            (R3_SHOTS / "r3_02_interior_yefeng.png", "1 · 椰风便利店 24H (透明冰饮柜 / 货架 / 收银台)", meta.get("r3_02_interior_yefeng.png", "G4 Walk-In Shop")),
            (R3_SHOTS / "r3_03_interior_cafe_rain.png", "2 · 海风咖啡馆 (雨季避雨 / 手冲吧台 / 菜单黑板)", meta.get("r3_03_interior_cafe_rain.png", "Post-Rain · Acoustic Muffle")),
            (R3_SHOTS / "r3_04_interior_qingbuliang.png", "3 · 阿婆清补凉老店 (水磨石地面 / 红灯笼 / 菜牌)", meta.get("r3_04_interior_qingbuliang.png", "Dusk · Local Eatery")),
            (R3_SHOTS / "r3_10_interior_residence.png", "4 · 三亚湾海景公寓大堂 (前台 / 休息区 / 存档住所)", meta.get("r3_10_interior_residence.png", "G4 Residence Lobby")),
        ],
    )

    build_2x2_board(
        "board_r3_before_after_r2_vs_r3.png",
        "HAINAN ONLINE · ROUND 2 vs ROUND 3 — FROM STATIC CITY TO LIVING OPEN WORLD",
        "Left: Round 2 City Slice (400m×300m, Static Map)  |  Right: Round 3 Living Island (1.11km², G4 Qilou, Bus/Traffic, 38 NPCs, 3 Loops)",
        [
            (R2_SHOTS / "walk_street_noon.png", "BEFORE · Round 2 光明街静态街道切片", "R2 · Static 400×300m Slice"),
            (R3_SHOTS / "r3_05_route8_bus_and_traffic.png", "AFTER · Round 3 骑楼可进商铺 + 8路公交 + 市民与车流", meta.get("r3_05_route8_bus_and_traffic.png", "R3 Living Street")),
            (R2_SHOTS / "aerial_slice_noon.png", "BEFORE · Round 2 核心单切片航拍", "R2 · 0.12 km² Core Slice"),
            (R3_SHOTS / "r3_08_expansion_aerial.png", "AFTER · Round 3 连续城区扩展航拍 (~1.11 km² · 17 分区)", meta.get("r3_08_expansion_aerial.png", "R3 1.11 km² Expansion")),
        ],
    )

    build_2x2_board(
        "board_r3_gameplay_and_expansion.png",
        "HAINAN ONLINE · ROUND 3 — GAMEPLAY LOOPS, TRANSIT & 1.11 KM² EXPANSION",
        "Exploration & Photography Mode (P) · Shop/Residence Save Loop · 4 Original Careers · 6 Playable Vehicle/Transit Types · 17 Streamable Sectors",
        [
            (R3_SHOTS / "r3_09_ui_phone_and_hud.png", "Loop B & UI · 旅居生活 / 椰岛通地图 / 实时小地图", "Save & Reload Verified"),
            (R3_SHOTS / "r3_06_coast_coconut_yacht_dusk.png", "Loop A · 海岸探索 / 摄影模式取景 / 游艇观光码头", "Photo Scoring + 12 POIs"),
            (R3_SHOTS / "r3_05_route8_bus_and_traffic.png", "Transit · 6类载具 + 8路环线公交 + 路口红绿灯", "18 AI Traffic + Signal FSM"),
            (R3_SHOTS / "r3_08_expansion_aerial.png", "Expansion · 解放路老城 + 椰梦北段连续流式加载", "17 Sectors · 377 AABBs · 1.11 km²"),
        ],
    )


if __name__ == "__main__":
    main()
