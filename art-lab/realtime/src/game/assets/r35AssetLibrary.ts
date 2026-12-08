/**
 * HAINAN ONLINE · ROUND 3.5 — Unified Sculpted Blender Asset Library
 *
 * Loads & caches Meshopt-compressed runtime GLBs from `/world-pack/runtime-assets/glb/lod0/`
 * (and `lod1/` when requested) with zero buffer duplication across clones.
 */
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";

export type R35CharacterArchetype =
  | "r35_char_player"
  | "r35_char_resident_m"
  | "r35_char_resident_f"
  | "r35_char_elder"
  | "r35_char_vendor"
  | "r35_char_courier"
  | "r35_char_tourist";

export type R35AssetId =
  | R35CharacterArchetype
  | "r35_sedan"
  | "r35_suv"
  | "r35_ev_taxi"
  | "r35_city_bus"
  | "r35_scooter"
  | "r35_bicycle"
  | "r35_yacht"
  | "r35_qilou_arch_bay"
  | "r35_window_louver"
  | "r35_balcony_unit"
  | "r35_ac_unit_hd"
  | "r35_shop_awning"
  | "r35_rooftop_kit"
  | "r35_cafe_table_set"
  | "r35_espresso_station"
  | "r35_store_gondola"
  | "r35_drink_cooler"
  | "r35_pos_counter"
  | "r35_dining_table_set"
  | "r35_lobby_sofa_set"
  | "r35_potted_monstera"
  | "r35_pendant_lamp"
  | "r35_hainan_lantern"
  | "r35_coconut_palm_a"
  | "r35_coconut_palm_b"
  | "r35_banyan_tree"
  | "r35_terminalia_tree"
  | "r35_street_bench"
  | "r35_street_lamp_hd"
  | "r35_traffic_signal_hd"
  | "r35_street_bin_bollard";

const sharedLoader = new GLTFLoader();
sharedLoader.setMeshoptDecoder(MeshoptDecoder);

const templateCache = new Map<string, Promise<THREE.Group>>();
const resolvedCache = new Map<string, THREE.Group>();

export function getR35GlbUrl(id: R35AssetId, lod: "lod0" | "lod1" = "lod0"): string {
  return `/world-pack/runtime-assets/glb/${lod}/${id}.glb`;
}

const NO_SHADOW_INTERIOR_IDS = new Set<string>([
  "r35_store_gondola",
  "r35_drink_cooler",
  "r35_espresso_station",
  "r35_pendant_lamp",
  "r35_hainan_lantern",
  "r35_potted_monstera",
  "r35_cafe_table_set",
  "r35_dining_table_set",
  "r35_pos_counter",
  "r35_lobby_sofa_set",
]);

/** Load & cache a Meshopt R3.5 GLB template cleanly (returns cloned Group ready for scene placement). */
export async function loadR35Template(
  id: R35AssetId,
  lod: "lod0" | "lod1" = "lod0",
  csmSetup?: (m: THREE.Material) => void
): Promise<THREE.Group> {
  const key = `${lod}:${id}`;
  let pending = templateCache.get(key);
  if (!pending) {
    pending = sharedLoader.loadAsync(getR35GlbUrl(id, lod)).then((gltf) => {
      const root = gltf.scene;
      root.name = `Tpl_${id}_${lod}`;
      const allowCast = !NO_SHADOW_INTERIOR_IDS.has(id);
      root.traverse((obj) => {
        if (!(obj as THREE.Mesh).isMesh) return;
        const m = obj as THREE.Mesh;
        m.castShadow = allowCast;
        m.receiveShadow = allowCast;
        const mats = Array.isArray(m.material) ? m.material : [m.material];
        for (const mat of mats) {
          if (mat instanceof THREE.MeshStandardMaterial) {
            if (csmSetup) csmSetup(mat);
          }
        }
      });
      resolvedCache.set(key, root);
      return root;
    });
    templateCache.set(key, pending);
  }
  return pending;
}

/** Synchronous cache lookup after preloading (used by NPC spawn & hot paths). */
export function getCachedR35Template(id: R35AssetId, lod: "lod0" | "lod1" = "lod0"): THREE.Group | null {
  return resolvedCache.get(`${lod}:${id}`) ?? null;
}

/** Clone a preloaded R3.5 template cleanly (reuses BufferGeometries & Materials unless cloned per-instance). */
export function cloneR35Asset(id: R35AssetId, lod: "lod0" | "lod1" = "lod0"): THREE.Group | null {
  const tpl = getCachedR35Template(id, lod);
  return tpl ? tpl.clone(true) : null;
}

/** Preload all 7 sculpted character archetypes in parallel before creating player/NPCs. */
export async function preloadAllR35Characters(csmSetup?: (m: THREE.Material) => void): Promise<void> {
  const chars: R35CharacterArchetype[] = [
    "r35_char_player",
    "r35_char_resident_m",
    "r35_char_resident_f",
    "r35_char_elder",
    "r35_char_vendor",
    "r35_char_courier",
    "r35_char_tourist",
  ];
  await Promise.all(chars.map((c) => loadR35Template(c, "lod0", csmSetup).catch((e) => console.warn("[r35Lib] char load failed:", c, e))));
}

/** Preload all 16 architectural + interior hero assets in parallel. */
export async function preloadAllR35ArchAndInteriors(csmSetup?: (m: THREE.Material) => void): Promise<void> {
  const ids: R35AssetId[] = [
    "r35_qilou_arch_bay",
    "r35_window_louver",
    "r35_balcony_unit",
    "r35_ac_unit_hd",
    "r35_shop_awning",
    "r35_rooftop_kit",
    "r35_cafe_table_set",
    "r35_espresso_station",
    "r35_store_gondola",
    "r35_drink_cooler",
    "r35_pos_counter",
    "r35_dining_table_set",
    "r35_lobby_sofa_set",
    "r35_potted_monstera",
    "r35_pendant_lamp",
    "r35_hainan_lantern",
  ];
  await Promise.all(ids.map((id) => loadR35Template(id, "lod0", csmSetup).catch((e) => console.warn("[r35Lib] arch/int load failed:", id, e))));
}

/** Preload all 8 tropical nature & street furniture assets in parallel. */
export async function preloadAllR35NatureAndStreet(csmSetup?: (m: THREE.Material) => void): Promise<void> {
  const ids: R35AssetId[] = [
    "r35_coconut_palm_a",
    "r35_coconut_palm_b",
    "r35_banyan_tree",
    "r35_terminalia_tree",
    "r35_street_bench",
    "r35_street_lamp_hd",
    "r35_traffic_signal_hd",
    "r35_street_bin_bollard",
  ];
  await Promise.all(ids.map((id) => loadR35Template(id, "lod0", csmSetup).catch((e) => console.warn("[r35Lib] nature/street load failed:", id, e))));
}
