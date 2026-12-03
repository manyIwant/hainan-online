#!/usr/bin/env python3
"""
Fetch licensed reference photos from Wikimedia Commons using iiurlwidth=2000.
Enforces >= 2.2s delay between API/download requests and writes PROVENANCE.json.
"""
import json
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent / "refs" / "photos"
OUT_DIR.mkdir(parents=True, exist_ok=True)
USER_AGENT = "HainanOnlineArtLab/0.1 (https://github.com/hainan-online; research reference fetcher)"

TARGETS = [
    # 凤凰岛
    ("phoenix_island_01.jpg", "File:Phoenix Island, Sanya Bay - 01.jpg", "CC0", "凤凰岛", "三亚凤凰岛实景参考"),
    ("phoenix_island_02.jpg", "File:Phoenix Island, Sanya Bay - 02.jpg", "CC0", "凤凰岛", "三亚凤凰岛实景参考"),
    ("phoenix_island_03.jpg", "File:Phoenix Island, Sanya Bay - 03.jpg", "CC0", "凤凰岛", "三亚凤凰岛实景参考"),
    ("phoenix_island_sanya.jpg", "File:Phoenix Island in Sanya.jpg", "CC BY-SA 3.0", "凤凰岛", "三亚凤凰岛实景参考"),
    ("sanya_bay_phoenix_2013.jpg", "File:Sanya Bay looking towards Phoenix Island 2013.jpg", "CC BY-SA 3.0", "凤凰岛", "三亚湾望向凤凰岛（2013）"),
    # 三亚湾
    ("sanya_bay_01.jpg", "File:Sanya Bay - 01.jpg", "CC0", "三亚湾", "三亚湾海滩与海水参考"),
    ("sanya_bay_02.jpg", "File:Sanya Bay - 02.jpg", "CC0", "三亚湾", "三亚湾海滩与海水参考"),
    ("beaches_sanya_12.jpg", "File:Beaches in Sanya, Hainan, China12.jpg", "CC0", "三亚湾", "三亚海滩参考"),
    ("coconut_dream_corridor.jpg", "File:椰夢長廊 Coconut Dream Corridor - panoramio.jpg", "CC BY 3.0", "三亚湾", "三亚湾椰梦长廊实景参考"),
    # 三亚河
    ("sanya_river_01.jpg", "File:Sanya river.jpg", "CC0", "三亚河", "三亚河岸线与水体参考"),
    ("sanya_river_panoramio.jpg", "File:三亞河 Sanya River - panoramio.jpg", "CC BY 3.0", "三亚河", "三亚河实景参考"),
    # 街道
    ("sanya_tram_jiefang.jpg", "File:三亚有轨电车（解放路站） 02.jpg", "CC BY-SA 4.0", "街道", "三亚解放路有轨电车站街道参考"),
    ("sanya_pedestrian_03.jpg", "File:Sanya Pedestrian Street 03.JPG", "CC BY 3.0", "街道", "三亚步行街建筑与招牌参考"),
    ("sanya_clock_tower_01.jpg", "File:Clock tower in Sanya - 01.jpg", "CC0", "街道", "三亚钟楼地标与街道参考"),
    # 骑楼类型参考（海口）
    ("qilou_haikou_zhongshan_02.jpg", "File:Restoration of Zhongshan Road buildings in Bo'ai Road area - 02.jpg", "CC0", "骑楼类型参考", "海口骑楼类型参考，非三亚实景"),
    ("qilou_haikou_zhongshan_07.jpg", "File:Restoration of Zhongshan Road buildings in Bo'ai Road area - 07.jpg", "CC0", "骑楼类型参考", "海口骑楼类型参考，非三亚实景"),
    ("qilou_haikou_snack_street.jpg", "File:Haikou Qilou Snack Street.jpg", "CC BY-SA 3.0", "骑楼类型参考", "海口骑楼类型参考，非三亚实景"),
    # 大东海
    ("dadonghai_15.jpg", "File:Dadonghai 15.JPG", "CC BY 3.0", "大东海", "三亚大东海海湾参考"),
]


def strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "").strip()


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def download_file(url: str, dest: Path) -> int:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
    dest.write_bytes(data)
    return len(data)


def main():
    provenance = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "api_method": "Wikimedia Commons API action=query&prop=imageinfo&iiurlwidth=2000",
        "items": [],
        "errors": [],
    }

    for idx, (local_name, wiki_title, expected_license, category, note) in enumerate(TARGETS):
        if idx > 0:
            time.sleep(2.2)
        params = urllib.parse.urlencode({
            "action": "query",
            "titles": wiki_title,
            "prop": "imageinfo",
            "iiprop": "url|user|extmetadata|mime|size",
            "iiurlwidth": "2000",
            "format": "json",
        })
        api_url = f"https://commons.wikimedia.org/w/api.php?{params}"
        print(f"[{idx+1}/{len(TARGETS)}] Querying {wiki_title}...")
        try:
            data = fetch_json(api_url)
            pages = data.get("query", {}).get("pages", {})
            page = next(iter(pages.values()))
            if "missing" in page or not page.get("imageinfo"):
                raise RuntimeError(f"Missing imageinfo for {wiki_title}")
            info = page["imageinfo"][0]
            thumb_url = info.get("thumburl") or info.get("url")
            description_url = info.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(wiki_title)}"
            meta = info.get("extmetadata", {})
            artist = strip_html(meta.get("Artist", {}).get("value", "")) or info.get("user", "Unknown")
            license_short = strip_html(meta.get("LicenseShortName", {}).get("value", "")) or expected_license
            license_url = meta.get("LicenseUrl", {}).get("value", "")

            time.sleep(2.2)
            dest = OUT_DIR / local_name
            size_bytes = download_file(thumb_url, dest)
            print(f"  -> Saved {local_name} ({size_bytes // 1024} KB, {info.get('thumbwidth', info.get('width'))}x{info.get('thumbheight', info.get('height'))})")
            provenance["items"].append({
                "file": local_name,
                "path": f"art-lab/refs/photos/{local_name}",
                "category": category,
                "wikimedia_title": wiki_title,
                "source_url": description_url,
                "thumb_url_2000": thumb_url,
                "author": artist,
                "license": license_short,
                "license_url": license_url,
                "width": info.get("thumbwidth") or info.get("width"),
                "height": info.get("thumbheight") or info.get("height"),
                "bytes": size_bytes,
                "note": note,
            })
        except Exception as exc:
            print(f"  [ERROR] {wiki_title}: {exc}")
            provenance["errors"].append({"file": local_name, "wikimedia_title": wiki_title, "error": str(exc)})

    prov_path = OUT_DIR / "PROVENANCE.json"
    prov_path.write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Done. Saved {len(provenance['items'])}/{len(TARGETS)} photos. Errors: {len(provenance['errors'])}")


if __name__ == "__main__":
    main()
