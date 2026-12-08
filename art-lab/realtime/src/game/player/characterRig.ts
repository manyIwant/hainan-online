/**
 * HAINAN ONLINE · ROUND 4 — Real SkinnedMesh + AnimationMixer Character System
 *
 * Replaces Round 3.5's rigid-body Math.sin mannequin joints with genuine Blender 4.0.2
 * SkinnedMesh + 21-bone Armature + 8 cross-faded glTF AnimationClips
 * (Idle, Walk, Jog, Sit, Talk, Phone, Driving, Umbrella) and distance-friendly update throttling.
 */
import * as THREE from "three";
import type { PlayerActionState } from "../core/types";
import {
  cloneR35Asset,
  getCachedR35Animations,
  type R35CharacterArchetype,
} from "../assets/r35AssetLibrary";
import { createContactShadowMesh } from "../rendering/substanceLighting";

export interface CharacterPalette {
  shirtColor: string;
  pantsColor: string;
  skinTone: string;
  hairColor?: string;
  hasHat?: boolean;
  umbrellaColor?: string;
  isPlayer?: boolean;
  archetype?: R35CharacterArchetype;
}

export interface ArticulatedCharacterRig {
  root: THREE.Group;
  hips: THREE.Object3D;
  torso: THREE.Object3D;
  head: THREE.Object3D;
  leftArm: THREE.Object3D;
  rightArm: THREE.Object3D;
  leftLeg: THREE.Object3D;
  rightLeg: THREE.Object3D;
  umbrella: THREE.Group;
  heldCamera: THREE.Group;
  archetype: R35CharacterArchetype;
  isSkinnedMesh: boolean;
  boneCount: number;
  clipNames: string[];
  setVisible: (v: boolean) => void;
  updateAnimation: (
    dtSec: number,
    state: PlayerActionState,
    speedNorm: number,
    holdingUmbrella: boolean
  ) => void;
}

let propGeos: {
  umbPole: THREE.CylinderGeometry;
  umbCanopy: THREE.ConeGeometry;
  umbHandle: THREE.TorusGeometry;
  camBody: THREE.BoxGeometry;
  camLens: THREE.CylinderGeometry;
} | null = null;

function getPropGeos() {
  if (propGeos) return propGeos;
  propGeos = {
    umbPole: new THREE.CylinderGeometry(0.011, 0.011, 0.88, 8),
    umbCanopy: new THREE.ConeGeometry(0.58, 0.22, 12),
    umbHandle: new THREE.TorusGeometry(0.032, 0.009, 6, 10, Math.PI),
    camBody: new THREE.BoxGeometry(0.135, 0.085, 0.068),
    camLens: new THREE.CylinderGeometry(0.028, 0.032, 0.055, 10),
  };
  propGeos.camLens.rotateX(Math.PI * 0.5);
  return propGeos;
}

function buildProps(palette: CharacterPalette, csmSetup?: (m: THREE.Material) => void) {
  const g = getPropGeos();
  const mk = (hex: string, rough = 0.55, metal = 0.2) => {
    const m = new THREE.MeshStandardMaterial({ color: new THREE.Color(hex), roughness: rough, metalness: metal });
    if (csmSetup) csmSetup(m);
    return m;
  };
  const metalMat = mk("#1e242b", 0.32, 0.68);
  const umbMat = mk(palette.umbrellaColor || "#2d8ca8", 0.42, 0.05);

  const umbrella = new THREE.Group();
  umbrella.position.set(0.02, 0.06, 0.04);
  const pole = new THREE.Mesh(g.umbPole, metalMat);
  pole.position.y = 0.44;
  const canopy = new THREE.Mesh(g.umbCanopy, umbMat);
  canopy.position.y = 0.86;
  canopy.castShadow = true;
  const handle = new THREE.Mesh(g.umbHandle, metalMat);
  handle.position.set(0, -0.01, 0);
  handle.rotation.z = Math.PI;
  umbrella.add(pole, canopy, handle);
  umbrella.visible = false;

  const heldCamera = new THREE.Group();
  heldCamera.position.set(-0.04, 0.04, 0.09);
  const cBody = new THREE.Mesh(g.camBody, metalMat);
  const cLens = new THREE.Mesh(g.camLens, mk("#101418", 0.12, 0.85));
  cLens.position.z = 0.045;
  heldCamera.add(cBody, cLens);
  heldCamera.visible = false;

  return { umbrella, heldCamera };
}

function resolveArchetype(palette: CharacterPalette): R35CharacterArchetype {
  if (palette.archetype) return palette.archetype;
  if (palette.isPlayer) return "r35_char_player";
  if (palette.hasHat) return "r35_char_tourist";
  return "r35_char_resident_m";
}

export function createArticulatedCharacter(
  palette: CharacterPalette,
  csmSetup?: (m: THREE.Material) => void
): ArticulatedCharacterRig {
  const archetype = resolveArchetype(palette);
  const root = new THREE.Group();
  root.name = `R4_SkinnedChar_${archetype}`;

  const contactShadow = createContactShadowMesh(0.76, 0.76, 0.56, 0.025);
  root.add(contactShadow);

  const model = cloneR35Asset(archetype, "lod0");
  const clips = getCachedR35Animations(archetype, "lod0");
  const { umbrella, heldCamera } = buildProps(palette, csmSetup);

  if (model) {
    // Blender -Y forward -> glTF +Z forward! Face & toes already point +Z cleanly.
    let isSkinnedMesh = false;
    let boneCount = 0;

    model.traverse((obj) => {
      if ((obj as THREE.SkinnedMesh).isSkinnedMesh) {
        isSkinnedMesh = true;
        const sm = obj as THREE.SkinnedMesh;
        sm.frustumCulled = false;
        boneCount = Math.max(boneCount, sm.skeleton?.bones.length ?? 0);
      }
      if ((obj as THREE.Mesh).isMesh) {
        obj.castShadow = true;
        obj.receiveShadow = true;
      }
    });

    root.add(model);

    const findBone = (candidates: string[]): THREE.Object3D => {
      for (const n of candidates) {
        const hit = model.getObjectByName(n);
        if (hit) return hit;
      }
      return new THREE.Group();
    };

    const hips = findBone(["Hips"]);
    const torso = findBone(["Chest", "Spine"]);
    const head = findBone(["Head"]);
    const leftArm = findBone(["UpperArmL", "UpperArm.L", "UpperArm_L"]);
    const rightArm = findBone(["UpperArmR", "UpperArm.R", "UpperArm_R"]);
    const rightHand = findBone(["HandR", "Hand.R", "ForeArmR", "ForeArm.R", "Forearm_R"]);
    const leftLeg = findBone(["UpLegL", "UpLeg.L", "Thigh_L"]);
    const rightLeg = findBone(["UpLegR", "UpLeg.R", "Thigh_R"]);

    rightHand.add(umbrella);
    rightHand.add(heldCamera);

    // Real THREE.AnimationMixer bound to the independent cloned Skeleton!
    const mixer = new THREE.AnimationMixer(model);
    const actions = new Map<string, THREE.AnimationAction>();
    const clipNames: string[] = [];
    for (const clip of clips) {
      const base = clip.name.split(".")[0];
      if (!actions.has(base)) {
        const act = mixer.clipAction(clip);
        act.enabled = true;
        actions.set(base, act);
        clipNames.push(base);
      }
    }

    let currentClip = "";
    const switchClip = (targetName: string, timeScale = 1.0) => {
      const next = actions.get(targetName) || actions.get("Idle");
      if (!next) return;
      next.timeScale = timeScale;
      if (currentClip === targetName) return;
      const prev = actions.get(currentClip);
      next.reset().play();
      if (prev && prev !== next) {
        prev.crossFadeTo(next, 0.22, false);
      }
      currentClip = targetName;
    };

    // Start immediately in Idle clip with randomized phase offset so crowds don't breathe in unison
    if (actions.has("Idle")) {
      switchClip("Idle", 1.0);
      mixer.update(Math.random() * 1.8);
    }

    return {
      root,
      hips,
      torso,
      head,
      leftArm,
      rightArm,
      leftLeg,
      rightLeg,
      umbrella,
      heldCamera,
      archetype,
      isSkinnedMesh,
      boneCount,
      clipNames,
      setVisible(v: boolean) {
        root.visible = v;
      },
      updateAnimation(dtSec, state, speedNorm, holdingUmbrella) {
        umbrella.visible = holdingUmbrella;
        heldCamera.visible = state === "photo";

        if (state === "sit") {
          switchClip("Sit", 1.0);
        } else if (state === "drive" || state === "bus_passenger") {
          switchClip("Driving", 1.0);
        } else if (state === "interact") {
          switchClip("Talk", 1.0);
        } else if (state === "photo") {
          switchClip("Phone", 1.0);
        } else if (holdingUmbrella && speedNorm > 0.12) {
          switchClip("Umbrella", 0.85 + speedNorm * 0.45);
        } else if (state === "jog" || speedNorm > 0.72) {
          switchClip("Jog", 0.95 + speedNorm * 0.25);
        } else if (state === "walk" || speedNorm > 0.08) {
          switchClip("Walk", 0.85 + speedNorm * 0.55);
        } else {
          switchClip("Idle", 1.0);
        }

        mixer.update(Math.min(0.1, dtSec));
      },
    };
  }

  // Emergency minimal fallback if GLB failed to preload
  const dummy = new THREE.Group();
  return {
    root,
    hips: dummy,
    torso: dummy,
    head: dummy,
    leftArm: dummy,
    rightArm: dummy,
    leftLeg: dummy,
    rightLeg: dummy,
    umbrella,
    heldCamera,
    archetype,
    isSkinnedMesh: false,
    boneCount: 0,
    clipNames: [],
    setVisible(v: boolean) {
      root.visible = v;
    },
    updateAnimation() {},
  };
}
