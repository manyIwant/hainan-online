#!/usr/bin/env python3
"""
Build Round 2 High-Resolution Art Direction Review Boards (PIL):
  - art-lab/review/round2/board_r2_all_weather_matrix.png (4 cameras x 5 weathers = 20 views)
  - art-lab/review/round2/board_r2_hero_views.png (2x2 large HD showcase)
  - art-lab/review/round2/board_r2_before_after.png (Iteration 1 vs Iteration 2 remediation proof)
  - art-lab/review/round2/board_r2_night_and_rain.png (2x2 post_rain + night showcase)
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[2]
ART_LAB = REPO_ROOT / "art-lab"
OUT_RT = ART_LAB / "out" / "round2" / "realtime"
OUT_ITER1 = ART_LAB / "out" / "round2" / "quick_iter1"
REVIEW_R2 = ART_LAB / "review" / "round2"

CAMERAS = [
    ("walk_street", "Walk 1.7m · Guangming St"),
    ("walk_coast", "Walk 1.7m · Sanya Bay & Phoenix"),
    ("drive_boulevard", "Drive 1.3m · Coastal Blvd"),
    ("aerial_slice", "Aerial 165m · 400x300m Slice"),
]
WEATHERS = [
    ("noon", "NOON (11:30)"),
    ("overcast", "OVERCAST"),
    ("dusk", "DUSK (18:20)"),
    ("post_rain", "POST-RAIN"),
    ("night", "NIGHT (21:00)"),
]


def load_font(size: int):
    for p in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_label_pill(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, font, bg=(10, 16, 26, 220), fg=(235, 244, 255)):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 10, 5
    draw.rounded_rectangle([x, y, x + tw + pad_x * 2, y + th + pad_y * 2], radius=5, fill=bg)
    draw.text((x + pad_x, y + pad_y - 1), text, font=font, fill=fg)


def build_20_matrix_board(summary: dict):
    tw, th = 480, 270
    pad = 12
    head_h = 78
    col_h = 34
    row_lbl_w = 310
    W = row_lbl_w + len(WEATHERS) * (tw + pad) + pad
    H = head_h + col_h + len(CAMERAS) * (th + pad) + pad

    canvas = Image.new("RGB", (W, H), (12, 16, 22))
    draw = ImageDraw.Draw(canvas, "RGBA")
    f_title = load_font(26)
    f_sub = load_font(15)
    f_hdr = load_font(15)
    f_sm = load_font(12)

    net = summary.get("network") or {}
    draw.text((20, 14), "HAINAN ONLINE · ROUND 2 UNIFIED SANYA BAY CITY (400m x 300m) — 20-VIEW ALL-WEATHER MATRIX", font=f_title, fill=(240, 246, 255))
    draw.text(
        (20, 48),
        f"Three.js r170 WebGL2 (AgX @ 0.90) | Core Transfer: {net.get('transfer_mb', '?')} MB | Console Errors: {len(net.get('console_errors', []))} | Cloud Verification (SwiftShader)",
        font=f_sub,
        fill=(148, 174, 204),
    )

    shots_by_key = {(s["camera"], s["weather"]): s for s in summary.get("shots", [])}

    for ci, (wk, wlabel) in enumerate(WEATHERS):
        cx = row_lbl_w + ci * (tw + pad) + tw // 2
        bbox = draw.textbbox((0, 0), wlabel, font=f_hdr)
        draw.text((cx - (bbox[2] - bbox[0]) // 2, head_h + 6), wlabel, font=f_hdr, fill=(195, 220, 248))

    for ri, (ck, clabel) in enumerate(CAMERAS):
        y = head_h + col_h + ri * (th + pad)
        draw.text((16, y + th // 2 - 10), clabel, font=f_hdr, fill=(224, 234, 246))
        for ci, (wk, _) in enumerate(WEATHERS):
            x = row_lbl_w + ci * (tw + pad)
            img_p = OUT_RT / f"{ck}_{wk}.png"
            if img_p.exists():
                im = Image.open(img_p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
                canvas.paste(im, (x, y))
                s = shots_by_key.get((ck, wk))
                if s:
                    badge = f"{s['draw_calls']}c | {s['triangles']//1000}k tris | {s['vram_est_mb']:.0f}MB"
                    draw_label_pill(draw, x + 8, y + th - 28, badge, f_sm)
            draw.rectangle([x, y, x + tw - 1, y + th - 1], outline=(42, 54, 70), width=1)

    out_p = REVIEW_R2 / "board_r2_all_weather_matrix.png"
    canvas.save(out_p, optimize=True)
    print("[boards] Saved", out_p)


def build_2x2_board(title: str, subtitle: str, tiles: list, out_name: str):
    tw, th = 960, 540
    pad = 16
    head_h = 74
    W = pad + 2 * (tw + pad)
    H = head_h + 2 * (th + pad) + pad
    canvas = Image.new("RGB", (W, H), (12, 16, 22))
    draw = ImageDraw.Draw(canvas, "RGBA")
    f_title = load_font(24)
    f_sub = load_font(14)
    f_lbl = load_font(16)

    draw.text((20, 12), title, font=f_title, fill=(242, 247, 255))
    draw.text((20, 44), subtitle, font=f_sub, fill=(148, 174, 204))

    for idx, (img_path, label) in enumerate(tiles):
        r, c = idx // 2, idx % 2
        x = pad + c * (tw + pad)
        y = head_h + r * (th + pad)
        if img_path.exists():
            im = Image.open(img_path).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            canvas.paste(im, (x, y))
        draw.rectangle([x, y, x + tw - 1, y + th - 1], outline=(46, 60, 78), width=2)
        draw_label_pill(draw, x + 12, y + 12, label, f_lbl)

    out_p = REVIEW_R2 / out_name
    canvas.save(out_p, optimize=True)
    print("[boards] Saved", out_p)


def main():
    REVIEW_R2.mkdir(parents=True, exist_ok=True)
    sum_p = ART_LAB / "out" / "round2" / "matrix_summary.json"
    summary = json.loads(sum_p.read_text(encoding="utf-8")) if sum_p.exists() else {}

    build_20_matrix_board(summary)

    build_2x2_board(
        "HAINAN ONLINE · ROUND 2 HERO VIEWS (UNIFIED SANYA BAY VERTICAL SLICE)",
        "Street Qilou & Shops -> Coastal Boulevard -> Sanya Bay Boardwalk & Phoenix Island -> Full 400m x 300m Aerial",
        [
            (OUT_RT / "walk_street_noon.png", "1. Walk 1.7m · Guangming St Shops, Banyans & Palms (Noon)"),
            (OUT_RT / "walk_coast_dusk.png", "2. Walk 1.7m · Sanya Bay Boardwalk & Phoenix Island (Dusk)"),
            (OUT_RT / "drive_boulevard_post_rain.png", "3. Drive 1.3m · Sanya Bay Blvd Wet Reflections (Post-Rain)"),
            (OUT_RT / "aerial_slice_noon.png", "4. Aerial 165m · Full 400x300m Slice + Outer Context (Noon)"),
        ],
        "board_r2_hero_views.png",
    )

    build_2x2_board(
        "HAINAN ONLINE · ROUND 2 VISUAL REMEDIATION (BEFORE ITER 1 vs AFTER ITER 3)",
        "Left: Iteration 1 (blank podiums, boxy cars, hollow LOD1 roofs, slice edge) | Right: Iteration 3 (Chinese shops, sculpted sedans, paved aprons, solid roofs & horizon)",
        [
            (OUT_ITER1 / "walk_street_noon.png", "BEFORE (Iter 1) · Blank Podiums, Bare Dirt & Boxy Cars"),
            (OUT_RT / "walk_street_noon.png", "AFTER (Iter 3) · Chinese Shopfronts, Sculpted Sedans & Granite Aprons"),
            (OUT_ITER1 / "aerial_slice_noon.png", "BEFORE (Iter 1) · Inverted LOD1 Roofs & Ocean Slice Void"),
            (OUT_RT / "aerial_slice_noon.png", "AFTER (Iter 3) · Solid LOD1 Roofs, Paved Blocks & Continuous Horizon"),
        ],
        "board_r2_before_after.png",
    )

    build_2x2_board(
        "HAINAN ONLINE · ROUND 2 WEATHER & NIGHT IDENTITY (POST-RAIN & NIGHT)",
        "E1 RainShelter Wetness + Planar Puddle Reflections + Glowing Chinese Signboards + D3 Isolated Phoenix Island Night LEDs",
        [
            (OUT_RT / "walk_street_post_rain.png", "Walk · Guangming St Post-Rain Puddle Reflections"),
            (OUT_RT / "drive_boulevard_post_rain.png", "Drive · Sanya Bay Blvd Wet Asphalt & Cumulus Sky"),
            (OUT_RT / "walk_street_night.png", "Walk · Guangming St Night Chinese Lightboxes & Lamps"),
            (OUT_RT / "walk_coast_night.png", "Walk · Sanya Bay & Phoenix Island Multicolor Night LEDs"),
        ],
        "board_r2_night_and_rain.png",
    )


if __name__ == "__main__":
    main()
