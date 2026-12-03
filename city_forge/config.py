"""
CITY FORGE — Unified Configuration, Scale Standards, and Sanya Architectural Palette.
"""
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_PROC = REPO_ROOT / "data" / "processed"
DATA_RAW = REPO_ROOT / "data" / "raw"
TEX_DIR = REPO_ROOT / "assets" / "textures"
BLEND_DIR = REPO_ROOT / "assets" / "blend"
GLB_DIR = REPO_ROOT / "assets" / "glb"
RENDERS_DIR = REPO_ROOT / "renders"
WORLD_SANYA = REPO_ROOT / "world" / "cities" / "sanya"

for d in [BLEND_DIR, GLB_DIR, GLB_DIR / "chunks", GLB_DIR / "assets", GLB_DIR / "landmarks", GLB_DIR / "collision", RENDERS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE_M = 250.0

# Sanya realistic PBR color palettes (linear-friendly sRGB tuples)
PALETTES = {
    "seaview_apartment": [
        (0.92, 0.91, 0.87),  # Coastal pearl white
        (0.90, 0.86, 0.78),  # Warm sand stucco
        (0.86, 0.89, 0.90),  # Sea-mist light grey-white
    ],
    "resort_hotel": [
        (0.93, 0.89, 0.82),  # Resort limestone cream
        (0.88, 0.79, 0.68),  # Tropical sandstone
    ],
    "tropical_modern": [
        (0.89, 0.87, 0.83),  # Modern off-white
        (0.84, 0.82, 0.78),  # Warm concrete grey
        (0.91, 0.85, 0.76),  # Light ochre cream
    ],
    "old_town": [
        (0.82, 0.76, 0.66),  # Weathered warm cream tile
        (0.76, 0.78, 0.76),  # Aged coastal pale grey-green
        (0.83, 0.71, 0.62),  # Weathered pale terracotta/salmon
        (0.74, 0.79, 0.82),  # Faded Hainan pale blue tile
    ],
    "shophouse_commercial": [
        (0.88, 0.81, 0.69),  # Qilou ochre plaster
        (0.86, 0.75, 0.64),  # Warm coral-apricot
        (0.84, 0.85, 0.80),  # Historic pale celadon
    ],
    "commercial_complex": [
        (0.80, 0.82, 0.84),  # Aluminum composite silver-grey
        (0.86, 0.84, 0.80),  # Stone cladding
    ],
    "public_building": [
        (0.88, 0.87, 0.85),  # Civic stone white
        (0.82, 0.77, 0.70),  # Civic warm granite
    ],
}

SIGNBOARD_COLORS = [
    (0.78, 0.14, 0.12),  # Sanya seafood / restaurant red
    (0.08, 0.42, 0.48),  # Tropical teal
    (0.86, 0.56, 0.10),  # Warm mango / fruit amber
    (0.12, 0.28, 0.56),  # Classic cobalt street sign
    (0.16, 0.48, 0.26),  # Qingbuliang / coconut green
]
