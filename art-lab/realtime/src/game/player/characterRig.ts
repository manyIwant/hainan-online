import * as THREE from "three";
import type { PlayerActionState } from "../core/types";

export interface CharacterPalette {
  shirtColor: string;
  pantsColor: string;
  skinTone: string;
  hairColor?: string;
  hasHat?: boolean;
  umbrellaColor?: string;
  isPlayer?: boolean;
}

export interface ArticulatedCharacterRig {
  root: THREE.Group;
  hips: THREE.Group;
  torso: THREE.Group;
  head: THREE.Group;
  leftArm: THREE.Group;
  rightArm: THREE.Group;
  leftLeg: THREE.Group;
  rightLeg: THREE.Group;
  umbrella: THREE.Group;
  heldCamera: THREE.Mesh;
  setVisible: (v: boolean) => void;
  updateAnimation: (
    dtSec: number,
    state: PlayerActionState,
    speedNorm: number,
    holdingUmbrella: boolean
  ) => void;
}

// Shared lightweight unit geometries for zero per-character buffer duplication
let sharedGeos: {
  torso: THREE.BoxGeometry;
  pelvis: THREE.BoxGeometry;
  head: THREE.SphereGeometry;
  hair: THREE.SphereGeometry;
  limbArm: THREE.CapsuleGeometry;
  limbLeg: THREE.CapsuleGeometry;
  shoe: THREE.BoxGeometry;
  hatBrim: THREE.CylinderGeometry;
  hatCrown: THREE.CylinderGeometry;
  umbPole: THREE.CylinderGeometry;
  umbCanopy: THREE.ConeGeometry;
  camBox: THREE.BoxGeometry;
  sleeve: THREE.CylinderGeometry;
  pack: THREE.BoxGeometry;
} | null = null;

function getSharedGeos() {
  if (sharedGeos) return sharedGeos;
  sharedGeos = {
    torso: new THREE.BoxGeometry(0.38, 0.48, 0.21),
    pelvis: new THREE.BoxGeometry(0.35, 0.16, 0.20),
    head: new THREE.SphereGeometry(0.115, 10, 8),
    hair: new THREE.SphereGeometry(0.122, 10, 6, 0, Math.PI * 2, 0, Math.PI * 0.62),
    limbArm: new THREE.CapsuleGeometry(0.052, 0.42, 4, 6),
    limbLeg: new THREE.CapsuleGeometry(0.068, 0.56, 4, 6),
    shoe: new THREE.BoxGeometry(0.11, 0.08, 0.22),
    hatBrim: new THREE.CylinderGeometry(0.24, 0.25, 0.025, 12),
    hatCrown: new THREE.CylinderGeometry(0.12, 0.14, 0.10, 10),
    umbPole: new THREE.CylinderGeometry(0.012, 0.012, 0.85, 6),
    umbCanopy: new THREE.ConeGeometry(0.56, 0.24, 10),
    camBox: new THREE.BoxGeometry(0.14, 0.09, 0.08),
    sleeve: new THREE.CylinderGeometry(0.06, 0.056, 0.16, 7),
    pack: new THREE.BoxGeometry(0.28, 0.36, 0.13),
  };
  return sharedGeos;
}

export function createArticulatedCharacter(
  palette: CharacterPalette,
  csmSetup?: (m: THREE.Material) => void
): ArticulatedCharacterRig {
  const g = getSharedGeos();
  const mk = (hex: string, rough = 0.78, metal = 0.0) => {
    const m = new THREE.MeshStandardMaterial({ color: new THREE.Color(hex), roughness: rough, metalness: metal });
    if (csmSetup) csmSetup(m);
    return m;
  };

  const shirtMat = mk(palette.shirtColor, 0.80);
  const pantsMat = mk(palette.pantsColor, 0.82);
  const skinMat = mk(palette.skinTone, 0.68);
  const hairMat = mk(palette.hairColor || "#1c1917", 0.72);
  const shoeMat = mk("#2c3238", 0.75);
  const hatMat = mk("#e3cc98", 0.85);
  const umbMat = mk(palette.umbrellaColor || "#2d8ca8", 0.45);
  const camMat = mk("#1e242b", 0.35, 0.55);

  const root = new THREE.Group();
  const hips = new THREE.Group();
  hips.position.y = 0.84;
  root.add(hips);

  const pelvisMesh = new THREE.Mesh(g.pelvis, pantsMat);
  pelvisMesh.castShadow = true;
  hips.add(pelvisMesh);

  const torso = new THREE.Group();
  torso.position.y = 0.08;
  hips.add(torso);

  const chestMesh = new THREE.Mesh(g.torso, shirtMat);
  chestMesh.position.y = 0.24;
  chestMesh.castShadow = true;
  torso.add(chestMesh);

  // Subtle shoulder backpack for the player explorer!
  if (palette.isPlayer) {
    const pack = new THREE.Mesh(g.pack, mk("#2a4d5c", 0.75));
    pack.position.set(0, 0.25, -0.16);
    pack.castShadow = true;
    torso.add(pack);
  }

  // Head + hair + optional coastal sunhat
  const head = new THREE.Group();
  head.position.y = 0.58;
  torso.add(head);
  const headMesh = new THREE.Mesh(g.head, skinMat);
  headMesh.castShadow = true;
  head.add(headMesh);
  const hairMesh = new THREE.Mesh(g.hair, hairMat);
  hairMesh.position.y = 0.015;
  head.add(hairMesh);
  if (palette.hasHat) {
    const brim = new THREE.Mesh(g.hatBrim, hatMat);
    brim.position.y = 0.095;
    const crown = new THREE.Mesh(g.hatCrown, hatMat);
    crown.position.y = 0.145;
    head.add(brim, crown);
  }

  // Arms (pivoted at shoulder)
  const makeArm = (side: -1 | 1) => {
    const arm = new THREE.Group();
    arm.position.set(side * 0.245, 0.44, 0);
    const mesh = new THREE.Mesh(g.limbArm, skinMat);
    mesh.position.y = -0.24;
    mesh.castShadow = true;
    // Short tropical sleeve cap (shared geometry!)
    const sleeve = new THREE.Mesh(g.sleeve, shirtMat);
    sleeve.position.y = -0.06;
    arm.add(mesh, sleeve);
    torso.add(arm);
    return arm;
  };
  const leftArm = makeArm(-1);
  const rightArm = makeArm(1);

  // Handheld camera (visible in photo mode)
  const heldCamera = new THREE.Mesh(g.camBox, camMat);
  heldCamera.position.set(-0.08, -0.44, 0.12);
  heldCamera.visible = false;
  rightArm.add(heldCamera);

  // Tropical rain umbrella (visible when raining outdoors)
  const umbrella = new THREE.Group();
  umbrella.position.set(0, -0.40, 0.12);
  const uPole = new THREE.Mesh(g.umbPole, camMat);
  uPole.position.y = 0.42;
  const uCan = new THREE.Mesh(g.umbCanopy, umbMat);
  uCan.position.y = 0.82;
  umbrella.add(uPole, uCan);
  umbrella.visible = false;
  rightArm.add(umbrella);

  // Legs (pivoted at hip)
  const makeLeg = (side: -1 | 1) => {
    const leg = new THREE.Group();
    leg.position.set(side * 0.105, -0.04, 0);
    const mesh = new THREE.Mesh(g.limbLeg, pantsMat);
    mesh.position.y = -0.36;
    mesh.castShadow = true;
    const shoe = new THREE.Mesh(g.shoe, shoeMat);
    shoe.position.set(0, -0.74, 0.04);
    leg.add(mesh, shoe);
    hips.add(leg);
    return leg;
  };
  const leftLeg = makeLeg(-1);
  const rightLeg = makeLeg(1);

  let phase = Math.random() * Math.PI * 2;
  let interactTimer = 0;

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
    setVisible(v: boolean) {
      root.visible = v;
    },
    updateAnimation(
      dtSec: number,
      state: PlayerActionState,
      speedNorm: number,
      holdingUmbrella: boolean
    ) {
      const k = Math.min(1, dtSec * 10);
      const isMoving = state === "walk" || state === "jog";
      const rate = state === "jog" ? 11.2 : 6.8;
      phase += dtSec * (isMoving ? rate : 1.8);

      let targetHipY = 0.84;
      let targetTorsoX = 0;
      let targetLArmX = 0;
      let targetRArmX = 0;
      let targetLLegX = 0;
      let targetRLegX = 0;

      if (state === "sit" || state === "drive" || state === "bus_passenger" || state === "yacht_passenger") {
        targetHipY = 0.56;
        targetLLegX = -1.35;
        targetRLegX = -1.35;
        if (state === "drive") {
          targetLArmX = -0.95;
          targetRArmX = -0.95;
          targetTorsoX = 0.12;
        } else {
          targetLArmX = -0.35;
          targetRArmX = -0.35;
        }
      } else if (state === "photo") {
        targetLArmX = -1.35;
        targetRArmX = -1.42;
        targetTorsoX = 0.04;
      } else if (state === "interact") {
        interactTimer += dtSec * 8;
        targetRArmX = -0.95 + Math.sin(interactTimer) * 0.25;
      } else if (isMoving) {
        const amp = (state === "jog" ? 0.72 : 0.45) * Math.max(0.35, Math.min(1.2, speedNorm));
        targetLLegX = Math.sin(phase) * amp;
        targetRLegX = -Math.sin(phase) * amp;
        targetLArmX = -Math.sin(phase) * amp * 0.82;
        targetRArmX = Math.sin(phase) * amp * 0.82;
        targetHipY = 0.84 + Math.abs(Math.sin(phase)) * (state === "jog" ? 0.055 : 0.025);
        targetTorsoX = state === "jog" ? 0.10 : 0.03;
      } else {
        // Gentle idle breathing
        targetHipY = 0.84 + Math.sin(phase) * 0.008;
        targetLArmX = Math.sin(phase * 0.7) * 0.04;
        targetRArmX = -Math.sin(phase * 0.7) * 0.04;
      }

      if (holdingUmbrella && state !== "drive" && state !== "photo") {
        targetRArmX = -1.25;
      }

      hips.position.y = THREE.MathUtils.lerp(hips.position.y, targetHipY, k);
      torso.rotation.x = THREE.MathUtils.lerp(torso.rotation.x, targetTorsoX, k);
      leftArm.rotation.x = THREE.MathUtils.lerp(leftArm.rotation.x, targetLArmX, k);
      rightArm.rotation.x = THREE.MathUtils.lerp(rightArm.rotation.x, targetRArmX, k);
      leftLeg.rotation.x = THREE.MathUtils.lerp(leftLeg.rotation.x, targetLLegX, k);
      rightLeg.rotation.x = THREE.MathUtils.lerp(rightLeg.rotation.x, targetRLegX, k);

      umbrella.visible = holdingUmbrella && state !== "drive" && state !== "photo";
      heldCamera.visible = state === "photo";
    },
  };
}
