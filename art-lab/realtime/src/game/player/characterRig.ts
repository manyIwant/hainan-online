/**
 * HAINAN ONLINE · ROUND 3.5 — Sculpted Blender Character Rig & 15-Pivot Animation System
 *
 * Replaces Round 3's Box/Sphere/Capsule prototype avatars with 7 sculpted Blender 4.0.2
 * anatomical character GLBs (`r35_char_*`), preserving full 15-node hierarchical articulation
 * (Hips, Spine, Chest, Neck, Head, UpperArm/Forearm L+R, Thigh/Shin/Foot L+R),
 * wardrobe/skin/hair material variation, handheld camera & umbrella props, and grounded contact AO.
 */
import * as THREE from "three";
import type { PlayerActionState } from "../core/types";
import { cloneR35Asset, type R35CharacterArchetype } from "../assets/r35AssetLibrary";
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
  setVisible: (v: boolean) => void;
  updateAnimation: (
    dtSec: number,
    state: PlayerActionState,
    speedNorm: number,
    holdingUmbrella: boolean
  ) => void;
}

// Lightweight shared prop geometries (rain umbrella + compact camera for Photo Mode)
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
  umbrella.position.set(0.02, -0.24, 0.06);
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
  heldCamera.position.set(-0.04, -0.24, 0.09);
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
  root.name = `R35_Char_${archetype}`;

  // Grounded soft contact AO shadow disc under feet (prevents floating look in noon & night!)
  const contactShadow = createContactShadowMesh(0.76, 0.76, 0.56, 0.025);
  root.add(contactShadow);

  const model = cloneR35Asset(archetype, "lod0");
  const { umbrella, heldCamera } = buildProps(palette, csmSetup);

  if (model) {
    // Blender +Y forward -> glTF -Z forward; rotate Y by PI so sculpted face & toes point +Z forward!
    model.rotation.y = Math.PI;

    // Apply per-citizen wardrobe, skin, and hair variation cleanly without cloning geometries!
    const shirtCol = new THREE.Color(palette.shirtColor);
    const pantsCol = new THREE.Color(palette.pantsColor);
    const skinCol = new THREE.Color(palette.skinTone);
    const hairCol = palette.hairColor ? new THREE.Color(palette.hairColor) : null;

    model.traverse((obj) => {
      if (!(obj as THREE.Mesh).isMesh) return;
      const mesh = obj as THREE.Mesh;
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      if (mesh.material instanceof THREE.MeshStandardMaterial) {
        const nm = mesh.material.name || "";
        // Clone only semantic recolorable materials so player & 38 citizens look distinct!
        if (/^(Shirt|Pants|Skin|Hair)$/i.test(nm)) {
          const mat = mesh.material.clone();
          if (/^Shirt$/i.test(nm) && !palette.isPlayer) {
            mat.color.copy(shirtCol);
          } else if (/^Pants$/i.test(nm) && !palette.isPlayer) {
            mat.color.copy(pantsCol);
          } else if (/^Skin$/i.test(nm)) {
            mat.color.copy(skinCol);
            mat.roughness = 0.62;
          } else if (/^Hair$/i.test(nm) && hairCol) {
            mat.color.copy(hairCol);
          }
          if (csmSetup) csmSetup(mat);
          mesh.material = mat;
        }
      }
    });

    root.add(model);

    // Retrieve all 15 sculpted hierarchical pivots from the Blender GLB!
    const find = (name: string): THREE.Object3D => model.getObjectByName(name) || new THREE.Group();
    const hips = find("Hips");
    const spine = find("Spine");
    const chest = find("Chest");
    const neck = find("Neck");
    const head = find("Head");
    const upperArmL = find("UpperArm_L");
    const forearmL = find("Forearm_L");
    const upperArmR = find("UpperArm_R");
    const forearmR = find("Forearm_R");
    const thighL = find("Thigh_L");
    const shinL = find("Shin_L");
    const footL = find("Foot_L");
    const thighR = find("Thigh_R");
    const shinR = find("Shin_R");
    const footR = find("Foot_R");

    // Mount handheld props onto right forearm so they follow arm motion naturally!
    forearmR.add(umbrella);
    forearmR.add(heldCamera);

    const restHipY = hips.position.y || 0.94;
    let phase = Math.random() * Math.PI * 2;
    let interactTimer = 0;

    return {
      root,
      hips,
      torso: spine,
      head,
      leftArm: upperArmL,
      rightArm: upperArmR,
      leftLeg: thighL,
      rightLeg: thighR,
      umbrella,
      heldCamera,
      archetype,
      setVisible(v: boolean) {
        root.visible = v;
      },
      updateAnimation(dtSec, state, speedNorm, holdingUmbrella) {
        const k = Math.min(1, dtSec * 11.5);
        const isMoving = state === "walk" || state === "jog";
        const rate = state === "jog" ? 10.6 : 6.4;
        phase += dtSec * (isMoving ? rate : 1.7);

        let targetHipY = restHipY;
        let targetSpineX = 0;
        let targetSpineY = 0;
        let targetChestX = 0;
        let targetHeadY = 0;
        let targetHeadX = 0;

        let targetLArmX = 0;
        let targetRArmX = 0;
        let targetLForeX = 0.08;
        let targetRForeX = 0.08;

        let targetLLegX = 0;
        let targetRLegX = 0;
        let targetLShinX = 0;
        let targetRShinX = 0;
        let targetLFootX = 0;
        let targetRFootX = 0;

        // NOTE: Because inner model is rotated Y=PI, local +X points left and local -Z points forward;
        // positive rotation.x swings limbs FORWARD cleanly in glTF-to-Three coordinates!
        if (state === "sit" || state === "drive" || state === "bus_passenger" || state === "yacht_passenger") {
          targetHipY = restHipY - 0.30;
          targetLLegX = 1.42;
          targetRLegX = 1.42;
          targetLShinX = -1.36;
          targetRShinX = -1.36;
          if (state === "drive") {
            targetLArmX = 0.88;
            targetRArmX = 0.88;
            targetLForeX = 0.45;
            targetRForeX = 0.45;
            targetSpineX = -0.10;
          } else {
            targetLArmX = 0.32;
            targetRArmX = 0.32;
            targetLForeX = 0.42;
            targetRForeX = 0.42;
          }
        } else if (state === "photo") {
          targetLArmX = 1.12;
          targetRArmX = 1.24;
          targetLForeX = 0.95;
          targetRForeX = 1.05;
          targetHeadX = 0.05;
        } else if (state === "interact") {
          interactTimer += dtSec * 7.5;
          targetRArmX = 0.88 + Math.sin(interactTimer) * 0.22;
          targetRForeX = 0.55;
        } else if (isMoving) {
          const amp = (state === "jog" ? 0.68 : 0.44) * Math.max(0.35, Math.min(1.15, speedNorm));
          const s = Math.sin(phase);
          const c = Math.cos(phase);

          // Natural stride with real knee bend on swing leg & counter-twist on spine!
          targetLLegX = s * amp;
          targetRLegX = -s * amp;
          targetLShinX = -Math.max(0, -c) * amp * 1.15 - 0.08;
          targetRShinX = -Math.max(0, c) * amp * 1.15 - 0.08;
          targetLFootX = Math.max(0, -s) * 0.22;
          targetRFootX = Math.max(0, s) * 0.22;

          targetLArmX = -s * amp * 0.78;
          targetRArmX = s * amp * 0.78;
          targetLForeX = (state === "jog" ? 0.95 : 0.28) + Math.max(0, -s) * 0.32;
          targetRForeX = (state === "jog" ? 0.95 : 0.28) + Math.max(0, s) * 0.32;

          targetHipY = restHipY + Math.abs(s) * (state === "jog" ? 0.048 : 0.022);
          targetSpineX = state === "jog" ? -0.10 : -0.03;
          targetSpineY = s * 0.09;
        } else {
          // Subtle living idle breathing + gentle head gaze curiosity
          targetHipY = restHipY + Math.sin(phase) * 0.005;
          targetChestX = Math.sin(phase) * 0.018;
          targetHeadY = Math.sin(phase * 0.37) * 0.14;
          targetLArmX = Math.sin(phase * 0.6) * 0.03;
          targetRArmX = -Math.sin(phase * 0.6) * 0.03;
          targetLForeX = 0.12;
          targetRForeX = 0.12;
        }

        if (holdingUmbrella && state !== "drive" && state !== "photo") {
          targetRArmX = 1.05;
          targetRForeX = 0.52;
        }

        hips.position.y = THREE.MathUtils.lerp(hips.position.y, targetHipY, k);
        spine.rotation.x = THREE.MathUtils.lerp(spine.rotation.x, targetSpineX, k);
        spine.rotation.y = THREE.MathUtils.lerp(spine.rotation.y, targetSpineY, k);
        chest.rotation.x = THREE.MathUtils.lerp(chest.rotation.x, targetChestX, k);
        neck.rotation.y = THREE.MathUtils.lerp(neck.rotation.y, targetHeadY * 0.4, k);
        head.rotation.y = THREE.MathUtils.lerp(head.rotation.y, targetHeadY * 0.6, k);
        head.rotation.x = THREE.MathUtils.lerp(head.rotation.x, targetHeadX, k);

        upperArmL.rotation.x = THREE.MathUtils.lerp(upperArmL.rotation.x, targetLArmX, k);
        upperArmR.rotation.x = THREE.MathUtils.lerp(upperArmR.rotation.x, targetRArmX, k);
        forearmL.rotation.x = THREE.MathUtils.lerp(forearmL.rotation.x, targetLForeX, k);
        forearmR.rotation.x = THREE.MathUtils.lerp(forearmR.rotation.x, targetRForeX, k);

        thighL.rotation.x = THREE.MathUtils.lerp(thighL.rotation.x, targetLLegX, k);
        thighR.rotation.x = THREE.MathUtils.lerp(thighR.rotation.x, targetRLegX, k);
        shinL.rotation.x = THREE.MathUtils.lerp(shinL.rotation.x, targetLShinX, k);
        shinR.rotation.x = THREE.MathUtils.lerp(shinR.rotation.x, targetRShinX, k);
        footL.rotation.x = THREE.MathUtils.lerp(footL.rotation.x, targetLFootX, k);
        footR.rotation.x = THREE.MathUtils.lerp(footR.rotation.x, targetRFootX, k);

        umbrella.visible = holdingUmbrella && state !== "drive" && state !== "photo";
        heldCamera.visible = state === "photo";
      },
    };
  }

  // Defensive fallback only if preloader was bypassed in a unit test
  const dummy = new THREE.Group();
  root.add(dummy);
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
    setVisible: (v) => { root.visible = v; },
    updateAnimation: () => {},
  };
}
