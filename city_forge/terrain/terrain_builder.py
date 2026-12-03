"""
CITY FORGE — Real GIS Terrain, Coastline, Sanya Bay Beach, Phoenix Island Seawall & Luhuitou Mountain Builder.

Driven directly by:
  - Copernicus DEM GLO-30 (data/processed/sanya_dem_macro.npz)
  - OpenStreetMap coastline, Phoenix Island polygon, and Sanya River channel (data/processed/sanya_fused.json)
  - Overture Maps water polygons

Produces:
  1. High-resolution Core Coastal Terrain (land, golden Sanya Bay beach, seawall drop, carved Sanya River bed)
  2. Phoenix Island Reclaimed Land Platform with sculpted stone seawall perimeter & palm terrace
  3. Macro Regional Terrain Backdrop (4.8km x 4.2km covering Luhuitou Mountain peak ~180m+ & Dadonghai hills)
  4. Preview Water Plane (for Blender Cycles QA renders; runtime replaces with animated Three.js ocean shader)
"""
import json
import math
from pathlib import Path
import numpy as np
import bpy
import bmesh
from mathutils import Vector
from pyproj import Transformer
from scipy.interpolate import RegularGridInterpolator
from shapely.geometry import Point, Polygon, LineString

from city_forge.config import DATA_PROC


class SanyaTerrainModel:
    """Continuous elevation & land/beach/water classification model grounded in Copernicus DEM + OSM."""

    def __init__(self, fused_data: dict):
        origin = fused_data["crs"]["local_origin_wgs84"]
        self.to_utm = Transformer.from_crs("EPSG:4326", "EPSG:32649", always_xy=True)
        self.to_wgs = Transformer.from_crs("EPSG:32649", "EPSG:4326", always_xy=True)
        self.ox, self.oy = self.to_utm.transform(origin["lon"], origin["lat"])

        dem_npz = np.load(DATA_PROC / "sanya_dem_macro.npz")
        elev = dem_npz["elevation"]
        west, south, east, north = dem_npz["bounds"]
        rows, cols = elev.shape
        lats = np.linspace(north, south, rows)
        lons = np.linspace(west, east, cols)
        self.interp = RegularGridInterpolator(
            (lats[::-1], lons), elev[::-1, :], bounds_error=False, fill_value=0.0
        )

        # Phoenix Island polygon
        self.phoenix_poly = None
        if fused_data.get("phoenix_island"):
            self.phoenix_poly = Polygon(fused_data["phoenix_island"]["ring_enu"]).buffer(0)

        # Sanya River centerline (for carving authentic river channel through coastal plain)
        river_lines = []
        for wl in fused_data.get("water_lines", []):
            if len(wl["points_enu"]) >= 2:
                river_lines.append(LineString(wl["points_enu"]))
        self.river_lines = river_lines

        # Sanya Bay shoreline approximate curve derived from real OSM coastline & Sanya Bay Rd:
        # Runs from NW (-1200, +1350) -> (-220, +520) -> (-10, +240) -> (+40, -100) -> (+320, -560)
        # Water lies SW of this shoreline (except Phoenix Island & Luhuitou Peninsula to the south!)
        self.shore_line = LineString([
            (-1600, 1450),
            (-900, 920),
            (-350, 560),
            (-120, 380),
            (-15, 220),
            (15, 40),
            (65, -240),
            (190, -520),
            (320, -680),
        ])

    def dem_raw_enu(self, east: float, north: float) -> float:
        lon, lat = self.to_wgs.transform(self.ox + east, self.oy + north)
        return float(self.interp((lat, lon)))

    def is_sanya_bay_water(self, east: float, north: float) -> bool:
        """True if point is in Sanya Bay ocean (SW of Sanya Bay beach & north of Luhuitou)."""
        if self.phoenix_poly is not None and self.phoenix_poly.contains(Point(east, north)):
            return False
        # Luhuitou Peninsula rises strongly south of north < -820m & east > -550m
        raw = self.dem_raw_enu(east, north)
        if north < -780 and raw > 4.5:
            return False
        # Compute signed side relative to shoreline segments
        # Simple accurate geometric check: interpolate shoreline East for given North
        shore_x = self._shore_east_at_north(north)
        return east < shore_x - 32.0  # 32m sandy beach zone sits between road & water edge

    def _shore_east_at_north(self, north: float) -> float:
        pts = list(self.shore_line.coords)
        if north >= pts[0][1]:
            return pts[0][0]
        if north <= pts[-1][1]:
            return pts[-1][0]
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            if y1 <= north <= y0:
                t = (y0 - north) / max(1e-5, (y0 - y1))
                return x0 + t * (x1 - x0)
        return 0.0

    def sample_urban_ground(self, east: float, north: float) -> float:
        """Clean continuous ground height for urban roads, buildings, and parks (no DSM rooftop noise)."""
        if self.phoenix_poly is not None and self.phoenix_poly.contains(Point(east, north)):
            return 2.4
        raw = self.dem_raw_enu(east, north)
        # In low-lying urban Sanya core, smooth DSM softly so rooftops don't create lumpy ground
        if -1400 <= east <= 1050 and -750 <= north <= 850:
            # Distance from beach edge
            shore_x = self._shore_east_at_north(north)
            dist_inland = east - shore_x
            if dist_inland < -32.0:
                return -2.8  # Shallow Sanya Bay seabed
            if dist_inland < 8.0:
                # Smooth golden beach slope from -0.8m at surf to +2.0m at promenade!
                t = (dist_inland + 32.0) / 40.0
                return -0.8 + 2.8 * (t ** 1.15)
            # Check Sanya River mouth channel carving (east ~450..680, south of north=300)
            for rl in self.river_lines:
                d_riv = rl.distance(Point(east, north))
                if d_riv < 46.0:
                    if d_riv < 32.0:
                        return -2.2
                    t = (d_riv - 32.0) / 14.0
                    return -2.2 + 4.2 * t
            return min(max(1.8 + raw * 0.12, 1.8), 4.6)
        # Outside urban core (Luhuitou Peninsula, Dadonghai mountains!): full true Copernicus DEM elevation!
        if raw < 0.8:
            return -3.5
        return raw


def build_core_and_macro_terrain(fused_data: dict, mats: dict):
    """
    Build:
      1. Sanya_Terrain_Core: High-res mesh (-1380..1000 E, -800..820 N) with separated materials:
         - Golden sandy Sanya Bay beach
         - Tropical coastal grass / parks
         - Urban land base
         - Shallow ocean seabed & Sanya River channel
      2. Sanya_PhoenixIsland_Platform: Real OSM Phoenix Island polygon with stone seawall & landscaped terrace
      3. Sanya_Terrain_Macro: 4.8km x 4.2km Copernicus DEM backdrop (Luhuitou Mountain + Dadonghai + Sanya Bay horizon!)
    """
    tmodel = SanyaTerrainModel(fused_data)
    created = []

    # --- 1. High-resolution Core Terrain Grid (16m cell spacing -> ultra crisp beach & river bank) ---
    xs = np.linspace(-1380.0, 1000.0, 149)
    ys = np.linspace(-800.0, 820.0, 102)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    grid = []
    for y in ys:
        row = []
        for x in xs:
            z = tmodel.sample_urban_ground(float(x), float(y))
            row.append(bm.verts.new(Vector((float(x), float(y), z))))
        grid.append(row)

    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            v00 = grid[j][i]
            v10 = grid[j][i + 1]
            v11 = grid[j + 1][i + 1]
            v01 = grid[j + 1][i]
            cx = 0.25 * (v00.co.x + v10.co.x + v11.co.x + v01.co.x)
            cy = 0.25 * (v00.co.y + v10.co.y + v11.co.y + v01.co.y)
            cz = 0.25 * (v00.co.z + v10.co.z + v11.co.z + v01.co.z)

            shore_x = tmodel._shore_east_at_north(cy)
            dist_inland = cx - shore_x

            # Material classification: 0=beach_sand, 1=tropical_grass, 2=sidewalk_concrete(urban ground), 3=coastal_rock
            if cz < 0.0:
                mi = 0  # Sandy seabed under translucent turquoise Sanya water!
            elif -34.0 <= dist_inland <= 24.0:
                mi = 0  # Golden Sanya Bay / Coconut Dream Corridor beach!
            elif 24.0 < dist_inland <= 95.0:
                mi = 1  # Lush green Coconut Dream Corridor palm park belt!
            else:
                mi = 2  # Urban block ground plane

            f = bm.faces.new((v00, v10, v11, v01))
            f.material_index = mi
            f.smooth = True
            for lp in f.loops:
                lp[uv_layer].uv = (lp.vert.co.x * 0.04, lp.vert.co.y * 0.04)

    mesh = bpy.data.meshes.new("Sanya_Terrain_Core")
    bm.to_mesh(mesh)
    bm.free()
    core_obj = bpy.data.objects.new("Sanya_Terrain_Core", mesh)
    core_obj.data.materials.append(mats["beach_sand"])         # 0
    core_obj.data.materials.append(mats["tropical_grass"])     # 1
    core_obj.data.materials.append(mats["sidewalk_concrete"])  # 2
    created.append(core_obj)

    # --- 2. Phoenix Island Reclaimed Platform & Sculpted Stone Seawall (Exact OSM way/89355728) ---
    if fused_data.get("phoenix_island"):
        ring = fused_data["phoenix_island"]["ring_enu"][:-1]
        if len(ring) >= 4:
            bm_p = bmesh.new()
            uv_p = bm_p.loops.layers.uv.verify()
            bot = [bm_p.verts.new(Vector((x, y, -3.0))) for x, y in ring]
            top = [bm_p.verts.new(Vector((x, y, 2.45))) for x, y in ring]
            n = len(ring)
            for i in range(n):
                j = (i + 1) % n
                try:
                    fw = bm_p.faces.new((bot[i], bot[j], top[j], top[i]))
                    fw.material_index = 0  # Stone seawall
                    for lp in fw.loops:
                        lp[uv_p].uv = (lp.vert.co.x * 0.1, lp.vert.co.z * 0.2)
                except ValueError:
                    pass
            try:
                ft = bm_p.faces.new(top)
                ft.material_index = 1  # Landscaped tropical terrace
                for lp in ft.loops:
                    lp[uv_p].uv = (lp.vert.co.x * 0.05, lp.vert.co.y * 0.05)
            except ValueError:
                pass
            mp = bpy.data.meshes.new("Sanya_PhoenixIsland_Platform")
            bm_p.to_mesh(mp)
            bm_p.free()
            p_obj = bpy.data.objects.new("Sanya_PhoenixIsland_Platform", mp)
            p_obj.data.materials.append(mats["seawall_stone"])    # 0
            p_obj.data.materials.append(mats["tropical_grass"])   # 1
            created.append(p_obj)

    # --- 3. Macro Regional Terrain Backdrop (Luhuitou Mountain 180m+ & Dadonghai Hills from Copernicus DEM GLO-30) ---
    m_xs = np.linspace(-2600.0, 3100.0, 115)
    m_ys = np.linspace(-3100.0, 1900.0, 101)
    bm_m = bmesh.new()
    uv_m = bm_m.loops.layers.uv.verify()
    m_grid = []
    for y in m_ys:
        row = []
        for x in m_xs:
            raw = tmodel.dem_raw_enu(float(x), float(y))
            # Drop macro mesh slightly below core inside core bounds so core terrain renders cleanly with zero overlap
            if -1350 <= x <= 970 and -770 <= y <= 790:
                z = -6.0
            else:
                z = raw if raw > 1.2 else -4.5
            row.append(bm_m.verts.new(Vector((float(x), float(y), z))))
        m_grid.append(row)

    for j in range(len(m_ys) - 1):
        for i in range(len(m_xs) - 1):
            v00 = m_grid[j][i]
            v10 = m_grid[j][i + 1]
            v11 = m_grid[j + 1][i + 1]
            v01 = m_grid[j + 1][i]
            # Skip quads fully recessed beneath core or deep ocean
            z_max = max(v00.co.z, v10.co.z, v11.co.z, v01.co.z)
            if z_max < -2.0:
                continue
            f = bm_m.faces.new((v00, v10, v11, v01))
            f.material_index = 0 if z_max > 6.5 else 1
            f.smooth = True
            for lp in f.loops:
                lp[uv_m].uv = (lp.vert.co.x * 0.01, lp.vert.co.y * 0.01)

    mm = bpy.data.meshes.new("Sanya_Terrain_Macro_Luhuitou")
    bm_m.to_mesh(mm)
    bm_m.free()
    m_obj = bpy.data.objects.new("Sanya_Terrain_Macro_Luhuitou", mm)
    m_obj.data.materials.append(mats["mountain_forest"])  # 0: Lush green Luhuitou & Dadonghai tropical hills
    m_obj.data.materials.append(mats["beach_sand"])       # 1: Coastal beaches & shoreline
    created.append(m_obj)

    return created, tmodel
