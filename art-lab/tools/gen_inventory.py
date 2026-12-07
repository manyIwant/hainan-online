#!/usr/bin/env python3
"""
Generate SHA-256 inventory and integrity report for Round 1 and Round 2 artifacts.
Outputs:
  - art-lab/out/round1/INVENTORY.json
  - art-lab/out/round1/INVENTORY.md
  - art-lab/out/round2/INVENTORY.json
  - art-lab/out/round2/INVENTORY.md
"""
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
ART_LAB = REPO_ROOT / "art-lab"
OUT_R1 = ART_LAB / "out" / "round1"
EXPERIMENTS = ART_LAB / "experiments"
OUT_R2 = ART_LAB / "out" / "round2"
ROUND2 = ART_LAB / "round2"
REVIEW_R2 = ART_LAB / "review" / "round2"

FFPROBE_BIN = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def check_png(path: Path) -> dict:
    try:
        with path.open("rb") as f:
            sig = f.read(8)
            if sig != b"\x89PNG\r\n\x1a\n":
                return {"ok": False, "error": "invalid PNG signature"}
            length_bytes = f.read(4)
            chunk_type = f.read(4)
            if chunk_type != b"IHDR":
                return {"ok": False, "error": "missing IHDR"}
            ihdr = f.read(13)
            w, h = struct.unpack(">II", ihdr[:8])
            return {"ok": w > 0 and h > 0, "width": w, "height": h}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def check_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {"ok": True, "type": type(data).__name__}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def check_glb(path: Path) -> dict:
    try:
        with path.open("rb") as f:
            header = f.read(12)
            if len(header) < 12:
                return {"ok": False, "error": "truncated header"}
            magic, version, total_len = struct.unpack("<4sII", header)
            if magic != b"glTF":
                return {"ok": False, "error": f"bad magic {magic!r}"}
            actual_size = path.stat().st_size
            return {"ok": total_len == actual_size, "gltf_version": version, "declared_bytes": total_len}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def check_webp(path: Path) -> dict:
    try:
        with path.open("rb") as f:
            header = f.read(12)
            if len(header) < 12 or header[:4] != b"RIFF" or header[8:12] != b"WEBP":
                return {"ok": False, "error": "invalid WEBP header"}
            return {"ok": True}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def check_blend(path: Path) -> dict:
    try:
        with path.open("rb") as f:
            head = f.read(7)
            if head == b"BLENDER" or head[:2] == b"\x1f\x8b" or head[:4] == b"\x28\xb5\x2f\xfd":
                return {"ok": True}
            return {"ok": False, "error": f"unrecognized blend header {head!r}"}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def check_mp4(path: Path) -> dict:
    if not Path(FFPROBE_BIN).exists():
        return {"ok": path.stat().st_size > 0, "note": "ffprobe not found"}
    try:
        res = subprocess.run(
            [
                FFPROBE_BIN,
                "-v", "error",
                "-select_streams", "v:0",
                "-show_entries", "stream=codec_name,width,height,duration",
                "-show_entries", "format=duration",
                "-of", "json",
                str(path),
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if res.returncode != 0:
            return {"ok": False, "error": res.stderr.strip() or f"ffprobe rc={res.returncode}"}
        info = json.loads(res.stdout)
        streams = info.get("streams", [])
        if not streams:
            return {"ok": False, "error": "no video stream"}
        st = streams[0]
        dur = float(st.get("duration") or info.get("format", {}).get("duration") or 0.0)
        return {
            "ok": dur > 0 and st.get("width", 0) > 0 and st.get("height", 0) > 0,
            "codec": st.get("codec_name"),
            "width": st.get("width"),
            "height": st.get("height"),
            "duration_sec": round(dur, 2),
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def inspect_file(path: Path) -> dict:
    stat = path.stat()
    ext = path.suffix.lower()
    rel = str(path.relative_to(ART_LAB)).replace("\\", "/")
    mtime = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()
    integrity = {"ok": stat.st_size > 0}
    if stat.st_size == 0:
        integrity = {"ok": False, "error": "zero-byte file"}
    elif ext == ".png":
        integrity = check_png(path)
    elif ext == ".json":
        integrity = check_json(path)
    elif ext == ".glb":
        integrity = check_glb(path)
    elif ext == ".webp":
        integrity = check_webp(path)
    elif ext == ".blend":
        integrity = check_blend(path)
    elif ext == ".mp4":
        integrity = check_mp4(path)

    return {
        "path": rel,
        "bytes": stat.st_size,
        "mtime_utc": mtime,
        "sha256": sha256_file(path),
        "ext": ext,
        "integrity": integrity,
    }


def scan_roots_records(scan_roots):
    records = []
    skip_names = {"INVENTORY.json", "INVENTORY.md", ".DS_Store"}
    for root in scan_roots:
        if not root.exists():
            continue
        for p in sorted(root.rglob("*")):
            if not p.is_file():
                continue
            if p.name in skip_names or "__pycache__" in p.parts or p.name.endswith(".blend1"):
                continue
            records.append(inspect_file(p))
    return records


def summarize_counts(items):
    counts = {"png": 0, "mp4": 0, "json": 0, "glb": 0, "webp": 0, "blend": 0, "md": 0, "other": 0, "bytes": 0}
    for it in items:
        counts["bytes"] += it["bytes"]
        e = it["ext"].lstrip(".")
        if e in counts:
            counts[e] += 1
        else:
            counts["other"] += 1
    return counts


def aggregate_records(records):
    by_ext = {}
    total_bytes = 0
    failed = []
    for r in records:
        total_bytes += r["bytes"]
        ext = r["ext"] or "(noext)"
        by_ext.setdefault(ext, {"count": 0, "bytes": 0})
        by_ext[ext]["count"] += 1
        by_ext[ext]["bytes"] += r["bytes"]
        if not r["integrity"].get("ok", False):
            failed.append(r)
    return by_ext, total_bytes, failed


def build_round1_inventory():
    records = scan_roots_records([OUT_R1, EXPERIMENTS])
    by_ext, total_bytes, failed = aggregate_records(records)

    out_r1_records = [r for r in records if r["path"].startswith("out/round1/")]
    exp_records = [r for r in records if r["path"].startswith("experiments/")]

    per_variant = {}
    for exp in ["A", "B", "C", "D", "E"]:
        exp_dir = OUT_R1 / exp
        if not exp_dir.exists():
            continue
        for vdir in sorted(exp_dir.iterdir()):
            if not vdir.is_dir():
                continue
            vkey = f"{exp}/{vdir.name}"
            v_out = [r for r in out_r1_records if r["path"].startswith(f"out/round1/{vkey}/")]
            v_exp = [r for r in exp_records if r["path"].startswith(f"experiments/{vkey}/")]
            per_variant[vkey] = {
                "out": summarize_counts(v_out),
                "experiments": summarize_counts(v_exp),
                "readme_present": any(r["path"] == f"experiments/{vkey}/README.md" for r in v_exp),
            }

    inventory = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_files": len(records),
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / (1024 * 1024), 2),
        "out_round1_summary": summarize_counts(out_r1_records),
        "experiments_summary": summarize_counts(exp_records),
        "by_extension": by_ext,
        "integrity_failures_count": len(failed),
        "integrity_failures": failed,
        "per_variant": per_variant,
        "files": records,
    }

    OUT_R1.mkdir(parents=True, exist_ok=True)
    inv_json = OUT_R1 / "INVENTORY.json"
    inv_json.write_text(json.dumps(inventory, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "# Round 1 Artifact Inventory & Integrity Report",
        "",
        f"- Generated (UTC): `{inventory['generated_at_utc']}`",
        f"- Total Files Scanned: `{inventory['total_files']}` (`{inventory['total_mb']:.2f} MB`)",
        f"- `out/round1/` Summary: PNG=`{inventory['out_round1_summary']['png']}`, MP4=`{inventory['out_round1_summary']['mp4']}`, JSON=`{inventory['out_round1_summary']['json']}`, Size=`{inventory['out_round1_summary']['bytes'] / (1024*1024):.2f} MB`",
        f"- `experiments/` Summary: GLB=`{inventory['experiments_summary']['glb']}`, PNG=`{inventory['experiments_summary']['png']}`, MD=`{inventory['experiments_summary']['md']}`, JSON=`{inventory['experiments_summary']['json']}`, Size=`{inventory['experiments_summary']['bytes'] / (1024*1024):.2f} MB`",
        f"- Integrity Failures: **`{len(failed)}`**",
        "",
        "## Per-Variant Summary",
        "",
        "| Variant | Out PNG | Out MP4 | Out JSON | Out MB | README | Exp MB |",
        "|---|---:|---:|---:|---:|---|---:|",
    ]
    for vk, info in per_variant.items():
        o = info["out"]
        ex = info["experiments"]
        lines.append(
            f"| `{vk}` | {o['png']} | {o['mp4']} | {o['json']} | {o['bytes']/(1024*1024):.2f} | {'YES' if info['readme_present'] else 'NO'} | {ex['bytes']/(1024*1024):.2f} |"
        )
    if failed:
        lines.extend(["", "## Integrity Failures", ""])
        for f in failed:
            lines.append(f"- `{f['path']}`: {f['integrity']}")

    lines.extend(["", "## Full File Manifest (SHA-256)", "", "| Path | Bytes | MTime (UTC) | Integrity | SHA-256 (prefix 16) |", "|---|---:|---|---|---|"])
    for r in records:
        ok = "OK" if r["integrity"].get("ok") else f"FAIL: {r['integrity'].get('error')}"
        lines.append(f"| `{r['path']}` | {r['bytes']} | {r['mtime_utc']} | {ok} | `{r['sha256'][:16]}` |")

    inv_md = OUT_R1 / "INVENTORY.md"
    inv_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[gen_inventory.py] Round 1 OK: {len(records)} files, {inventory['total_mb']} MB, failures={len(failed)}")
    return len(failed)


def build_round2_inventory():
    records = scan_roots_records([OUT_R2, ROUND2, REVIEW_R2])
    by_ext, total_bytes, failed = aggregate_records(records)

    out_r2_records = [r for r in records if r["path"].startswith("out/round2/")]
    r2_records = [r for r in records if r["path"].startswith("round2/")]
    review_r2_records = [r for r in records if r["path"].startswith("review/round2/")]

    inventory = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_files": len(records),
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / (1024 * 1024), 2),
        "out_round2_summary": summarize_counts(out_r2_records),
        "round2_assets_and_data_summary": summarize_counts(r2_records),
        "review_round2_summary": summarize_counts(review_r2_records),
        "by_extension": by_ext,
        "integrity_failures_count": len(failed),
        "integrity_failures": failed,
        "files": records,
    }

    OUT_R2.mkdir(parents=True, exist_ok=True)
    inv_json = OUT_R2 / "INVENTORY.json"
    inv_json.write_text(json.dumps(inventory, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "# Round 2 Artifact Inventory & Integrity Report",
        "",
        f"- Generated (UTC): `{inventory['generated_at_utc']}`",
        f"- Total Files Scanned: `{inventory['total_files']}` (`{inventory['total_mb']:.2f} MB`)",
        f"- `out/round2/` Summary (gitignored renders/videos/metrics): PNG=`{inventory['out_round2_summary']['png']}`, MP4=`{inventory['out_round2_summary']['mp4']}`, JSON=`{inventory['out_round2_summary']['json']}`, Size=`{inventory['out_round2_summary']['bytes'] / (1024*1024):.2f} MB`",
        f"- `round2/` Summary (Git-tracked assets/data/blend): GLB=`{inventory['round2_assets_and_data_summary']['glb']}`, PNG=`{inventory['round2_assets_and_data_summary']['png']}`, WEBP=`{inventory['round2_assets_and_data_summary']['webp']}`, BLEND=`{inventory['round2_assets_and_data_summary']['blend']}`, JSON=`{inventory['round2_assets_and_data_summary']['json']}`, Size=`{inventory['round2_assets_and_data_summary']['bytes'] / (1024*1024):.2f} MB`",
        f"- `review/round2/` Summary (Git-tracked boards & reports): PNG=`{inventory['review_round2_summary']['png']}`, MD=`{inventory['review_round2_summary']['md']}`, JSON=`{inventory['review_round2_summary']['json']}`, Size=`{inventory['review_round2_summary']['bytes'] / (1024*1024):.2f} MB`",
        f"- Integrity Failures: **`{len(failed)}`**",
        "",
    ]
    if failed:
        lines.extend(["## Integrity Failures", ""])
        for f in failed:
            lines.append(f"- `{f['path']}`: {f['integrity']}")
        lines.append("")

    lines.extend(["## Full File Manifest (SHA-256)", "", "| Path | Bytes | MTime (UTC) | Integrity | SHA-256 (prefix 16) |", "|---|---:|---|---|---|"])
    for r in records:
        ok = "OK" if r["integrity"].get("ok") else f"FAIL: {r['integrity'].get('error')}"
        lines.append(f"| `{r['path']}` | {r['bytes']} | {r['mtime_utc']} | {ok} | `{r['sha256'][:16]}` |")

    inv_md = OUT_R2 / "INVENTORY.md"
    inv_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[gen_inventory.py] Round 2 OK: {len(records)} files, {inventory['total_mb']} MB, failures={len(failed)}")
    return len(failed)


def main():
    round2_only = "--round2-only" in sys.argv
    f1 = 0 if round2_only else build_round1_inventory()
    f2 = build_round2_inventory()
    if f1 or f2:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
