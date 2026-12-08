/**
 * HAINAN ONLINE · ROUND 4 (PROJECT SANYA) — Unified Hainan Core & Sanya Asset Library
 *
 * Upgrades Round 3.5's rigid untextured library seamlessly to Round 4's verified professional assets:
 *   - Real SkinnedMesh + 21-bone Armature + 8 baked AnimationClip + CC0 PBR Characters (`/shared-assets/characters/`)
 *     cloned cleanly via `SkeletonUtils.clone()` so every NPC has an independent skeleton & AnimationMixer!
 *   - Real Industrial-Surface Vehicles with carved wheel arches, flat-floor Route 8 bus & seated drivers (`/shared-assets/vehicles/`)
 *   - Authentic Sanya Modular Architecture & Hero Residential with CC0 Poly Haven PBR (`/shared-assets/architecture/`)
 *   - Rebuilt Tropical Vegetation with Poly Haven bark & alpha-cutout foliage (`/shared-assets/nature/`)
 *   - Retains full backward compatibility with existing Round 3.5 asset IDs and interior props.
 */
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import * as SkeletonUtils from "three/examples/jsm/utils/SkeletonUtils.js";

export type R35CharacterArchetype =
  | "r35_char_player"
  | "r35_char_resident_m"
  | "r35_char_resident_f"
  | "r35_char_elder"
  | "r35_char_vendor"
  | "r35_char_courier"
  | "r35_char_tourist"
  | "r4_char_student"
  | "r4_char_bus_driver"
  | "r4_char_hotel_staff";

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
  | "r4_hero_sanya_residential"
  | "r4_arch_balcony_recessed"
  | "r4_arch_window_louver"
  | "r4_arch_ac_cage"
  | "r4_arch_antitheft_grille"
  | "r4_arch_shopfront_bay"
  | "r4_arch_rooftop_kit"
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

interface CachedAssetBundle {
  scene: THREE.Group;
  animations: THREE.AnimationClip[];
  hasSkin: boolean;
}

const sharedLoader = new GLTFLoader();
sharedLoader.setMeshoptDecoder(MeshoptDecoder);

const templateCache = new Map<string, Promise<CachedAssetBundle>>();
const resolvedCache = new Map<string, CachedAssetBundle>();

/** Maps legacy Round 3.5 IDs seamlessly onto Round 4 Hainan Core real PBR + SkinnedMesh GLBs! */
export function getR35GlbUrl(id: R35AssetId, lod: "lod0" | "lod1" = "lod0"): string {
  // 1. Real SkinnedMesh Characters (10 archetypes)
  const charMap: Record<string, string> = {
    r35_char_player: "r4_char_player",
    r35_char_resident_m: "r4_char_resident_m",
    r35_char_resident_f: "r4_char_resident_f",
    r35_char_elder: "r4_char_elder",
    r35_char_vendor: "r4_char_vendor",
    r35_char_courier: "r4_char_courier",
    r35_char_tourist: "r4_char_tourist",
    r4_char_student: "r4_char_student",
    r4_char_bus_driver: "r4_char_bus_driver",
    r4_char_hotel_staff: "r4_char_hotel_staff",
  };
  if (charMap[id]) return `/shared-assets/characters/${lod}/${charMap[id]}.glb`;

  // 2. Real Industrial-Surface Vehicles (7 classes)
  const vehMap: Record<string, string> = {
    r35_sedan: "r4_sedan",
    r35_suv: "r4_suv",
    r35_ev_taxi: "r4_ev_taxi",
    r35_city_bus: "r4_city_bus",
    r35_scooter: "r4_scooter",
    r35_bicycle: "r4_bicycle",
    r35_yacht: "r4_yacht",
  };
  if (vehMap[id]) return `/shared-assets/vehicles/${lod}/${vehMap[id]}.glb`;

  // 3. Real Sanya Modular Architecture + Hero Residential (CC0 PBR)
  const archMap: Record<string, string> = {
    r4_hero_sanya_residential: "r4_hero_sanya_residential",
    r4_arch_balcony_recessed: "r4_arch_balcony_recessed",
    r4_arch_window_louver: "r4_arch_window_louver",
    r4_arch_ac_cage: "r4_arch_ac_cage",
    r4_arch_antitheft_grille: "r4_arch_antitheft_grille",
    r4_arch_shopfront_bay: "r4_arch_shopfront_bay",
    r4_arch_rooftop_kit: "r4_arch_rooftop_kit",
    r35_balcony_unit: "r4_arch_balcony_recessed",
    r35_window_louver: "r4_arch_window_louver",
    r35_ac_unit_hd: "r4_arch_ac_cage",
    r35_rooftop_kit: "r4_arch_rooftop_kit",
  };
  if (archMap[id]) return `/shared-assets/architecture/${lod}/${archMap[id]}.glb`;

  // 4. Real Tropical Vegetation (CC0 Poly Haven Bark + Alpha Foliage)
  const natMap: Record<string, string> = {
    r35_coconut_palm_a: "r4_hero_coconut_palm",
    r35_coconut_palm_b: "r4_hero_coconut_palm",
    r35_banyan_tree: "r4_hero_banyan",
    r35_terminalia_tree: "r4_hero_terminalia",
  };
  if (natMap[id]) return `/shared-assets/nature/${lod}/${natMap[id]}.glb`;

  // 5. Fallback to existing Round 3.5 interior & street furniture pack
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
      let hasSkin = false;
      root.traverse((obj) => {
        if ((obj as THREE.SkinnedMesh).isSkinnedMesh) {
          hasSkin = true;
          (obj as THREE.SkinnedMesh).frustumCulled = false;
        }
        if (!(obj as THREE.Mesh).isMesh) return;
        const m = obj as THREE.Mesh;
        m.castShadow = allowCast;
        m.receiveShadow = allowCast;
        const mats = Array.isArray(m.material) ? m.material : [m.material];
        for (const mat of mats) {
          if (mat instanceof THREE.MeshStandardMaterial) {
            if (mat.alphaTest > 0) mat.side = THREE.DoubleSide;
            if (csmSetup) csmSetup(mat);
          }
        }
      });
      const bundle: CachedAssetBundle = {
        scene: root,
        animations: gltf.animations || [],
        hasSkin,
      };
      resolvedCache.set(key, bundle);
      return bundle;
    });
    templateCache.set(key, pending);
  }
  const b = await pending;
  return b.scene;
}

export function getCachedR35Template(id: R35AssetId, lod: "lod0" | "lod1" = "lod0"): THREE.Group | null {
  return resolvedCache.get(`${lod}:${id}`)?.scene ?? null;
}

export function getCachedR35Animations(id: R35AssetId, lod: "lod0" | "lod1" = "lod0"): THREE.AnimationClip[] {
  return resolvedCache.get(`${lod}:${id}`)?.animations ?? [];
}

/** Clones SkinnedMesh templates via SkeletonUtils.clone() so every character has an independent live skeleton! */
export function cloneR35Asset(id: R35AssetId, lod: "lod0" | "lod1" = "lod0"): THREE.Group | null {
  const bundle = resolvedCache.get(`${lod}:${id}`);
  if (!bundle) return null;
  if (bundle.hasSkin) {
    return SkeletonUtils.clone(bundle.scene) as THREE.Group;
  }
  return bundle.scene.clone(true);
}

export async function preloadAllR35Characters(csmSetup?: (m: THREE.Material) => void): Promise<void> {
  const chars: R35CharacterArchetype[] = [
    "r35_char_player",
    "r35_char_resident_m",
    "r35_char_resident_f",
    "r35_char_elder",
    "r35_char_vendor",
    "r35_char_courier",
    "r35_char_tourist",
    "r4_char_student",
    "r4_char_bus_driver",
    "r4_char_hotel_staff",
  ];
  await Promise.all(chars.map((c) => loadR35Template(c, "lod0", csmSetup).catch((e) => console.warn("[r4Lib] char load failed:", c, e))));
}

export async function preloadAllR35ArchAndInteriors(csmSetup?: (m: THREE.Material) => void): Promise<void> {
  const ids: R35AssetId[] = [
    "r4_hero_sanya_residential",
    "r4_arch_balcony_recessed",
    "r4_arch_window_louver",
    "r4_arch_ac_cage",
    "r4_arch_antitheft_grille",
    "r4_arch_shopfront_bay",
    "r4_arch_rooftop_kit",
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
  await Promise.all(ids.map((id) => loadR35Template(id, "lod0", csmSetup).catch((e) => console.warn("[r4Lib] arch/int load failed:", id, e))));
}

export async function preloadAllR35NatureAndStreet(csmSetup?: (m: THREE.Material) => void): Promise<void> {
  const ids: R35AssetId[] = [
    "r35_coconut_palm_a",
    "r35_banyan_tree",
    "r35_terminalia_tree",
    "r35_street_bench",
    "r35_street_lamp_hd",
    "r35_traffic_signal_hd",
    "r35_street_bin_bollard",
  ];
  await Promise.all(ids.map((id) => loadR35Template(id, "lod0", csmSetup).catch((e) => console.warn("[r4Lib] nature/street load failed:", id, e))));
}
