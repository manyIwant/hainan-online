import * as THREE from "three";
import type { CityAabb } from "../../city/types";
import type { TerrainSystem } from "../../city/terrain";
import type { CameraMode, PlayerActionState, SurfaceMaterial } from "../core/types";
import { createArticulatedCharacter, type ArticulatedCharacterRig } from "./characterRig";

export interface CharacterController {
  avatar: ArticulatedCharacterRig;
  position: THREE.Vector3;
  yaw: number;
  pitch: number;
  cameraMode: CameraMode;
  actionState: PlayerActionState;
  speedMps: number;
  collisionCount: number;
  setCameraMode: (m: CameraMode) => void;
  cycleCameraMode: () => CameraMode;
  setPose: (pos: [number, number, number], yaw: number, pitch?: number) => void;
  setLookAt: (pos: [number, number, number], target: [number, number, number], fov?: number) => void;
  enterSeat: (seatPos: [number, number, number], seatYaw: number) => void;
  standUp: () => void;
  setVehicleOverride: (active: boolean, pos?: THREE.Vector3, yaw?: number, mode?: "drive" | "bus_passenger" | "yacht_passenger") => void;
  stepMoveTest: (forwardM: number, rightM?: number) => { collided: boolean; position: [number, number, number] };
  getSurfaceMaterial: () => SurfaceMaterial;
  triggerInteractAnim: () => void;
  update: (dtSec: number, isRainingOutdoors: boolean) => void;
  dispose: () => void;
}

export function createCharacterController(
  camera: THREE.PerspectiveCamera,
  domElement: HTMLElement,
  terrain: TerrainSystem,
  getAllAabbs: () => CityAabb[],
  isInsideInterior: (x: number, z: number) => boolean,
  csmSetup: (m: THREE.Material) => void
): CharacterController {
  const avatar = createArticulatedCharacter(
    {
      shirtColor: "#f2ece1",
      pantsColor: "#2d4354",
      skinTone: "#e0b38a",
      hairColor: "#1b1817",
      hasHat: false,
      umbrellaColor: "#1a809c",
      isPlayer: true,
    },
    csmSetup
  );

  // Spawn right outside Sanya Bay Seaview Residence on Guangming St North sidewalk!
  const position = new THREE.Vector3(180.0, 2.08, -456.8);
  let yaw = Math.PI; // looking South onto Guangming St
  let pitch = -0.06;
  let cameraMode: CameraMode = "third_person";
  let actionState: PlayerActionState = "idle";
  let speedMps = 0;
  let collisionCount = 0;

  let seated = false;
  let preSeatPos = new THREE.Vector3();
  let vehicleOverride = false;
  let vehicleState: "drive" | "bus_passenger" | "yacht_passenger" = "drive";
  let interactAnimRemain = 0;

  // Free-camera state (when user switches to free camera)
  const freeCamPos = new THREE.Vector3(180, 12, -445);

  const keys = new Set<string>();
  let dragging = false;
  let prevX = 0;
  let prevY = 0;

  const onKeyDown = (e: KeyboardEvent) => {
    const tag = (e.target as HTMLElement | null)?.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    const k = e.key.toLowerCase();
    keys.add(k);
    if (seated && (k === "w" || k === "a" || k === "s" || k === "d" || k === " ")) {
      ctrl.standUp();
    }
  };
  const onKeyUp = (e: KeyboardEvent) => keys.delete(e.key.toLowerCase());
  const onPointerDown = (e: PointerEvent) => {
    if (e.button !== 0) return;
    dragging = true;
    prevX = e.clientX;
    prevY = e.clientY;
  };
  const onPointerMove = (e: PointerEvent) => {
    if (!dragging && document.pointerLockElement !== domElement) return;
    const dx = document.pointerLockElement === domElement ? e.movementX : e.clientX - prevX;
    const dy = document.pointerLockElement === domElement ? e.movementY : e.clientY - prevY;
    prevX = e.clientX;
    prevY = e.clientY;
    yaw -= dx * 0.0042;
    pitch = Math.max(-1.15, Math.min(1.15, pitch - dy * 0.0036));
  };
  const onPointerUp = () => {
    dragging = false;
  };

  window.addEventListener("keydown", onKeyDown);
  window.addEventListener("keyup", onKeyUp);
  domElement.addEventListener("pointerdown", onPointerDown);
  window.addEventListener("pointermove", onPointerMove);
  window.addEventListener("pointerup", onPointerUp);

  function sampleWalkFloorY(x: number, z: number): number {
    if (isInsideInterior(x, z)) return 2.10;
    const g = terrain.sampleGroundHeight(x, z);
    const sdf = terrain.sampleCoastSdf(x, z);
    // Keep pier deck (-60..-36, -405..-392) walkable at 1.28m!
    if (x >= -60 && x <= -35 && z >= -405 && z <= -391) return 1.28;
    if (sdf > 28) return Math.max(2.08, g + 0.08);
    if (sdf > 12) return Math.max(1.22, g + 0.05);
    return Math.max(0.15, g);
  }

  function resolveSliding(nx: number, nz: number, radius = 0.42): { x: number; z: number; hit: boolean } {
    let x = nx;
    let z = nz;
    let hit = false;
    const boxes = getAllAabbs();
    for (let pass = 0; pass < 2; pass++) {
      for (const b of boxes) {
        if (position.y > b.max_y + 0.5) continue;
        const cx = Math.max(b.min_x, Math.min(x, b.max_x));
        const cz = Math.max(b.min_z, Math.min(z, b.max_z));
        const dx = x - cx;
        const dz = z - cz;
        const d2 = dx * dx + dz * dz;
        if (d2 < radius * radius) {
          hit = true;
          const d = Math.sqrt(d2);
          if (d > 1e-4) {
            const push = radius - d;
            x += (dx / d) * push;
            z += (dz / d) * push;
          } else {
            const dl = Math.abs(x - b.min_x);
            const dr = Math.abs(b.max_x - x);
            const db = Math.abs(z - b.min_z);
            const dt = Math.abs(b.max_z - z);
            const m = Math.min(dl, dr, db, dt);
            if (m === dl) x = b.min_x - radius;
            else if (m === dr) x = b.max_x + radius;
            else if (m === db) z = b.min_z - radius;
            else z = b.max_z + radius;
          }
        }
      }
    }
    // Keep player out of deep sea except when walking on the sightseeing pier!
    const onPier = x >= -60 && x <= -35 && z >= -405 && z <= -391;
    if (!onPier && terrain.sampleCoastSdf(x, z) < 0.8) {
      x = position.x;
      z = position.z;
      hit = true;
    }
    // World outer bounds (~1.1km² expansion envelope)
    x = Math.max(-78, Math.min(740, x));
    z = Math.max(-670, Math.min(200, z));
    return { x, z, hit };
  }

  /** Third-person camera wall-occlusion spring-arm sweep so camera never clips inside walls! */
  function computeOccludedCameraPos(anchor: THREE.Vector3, desired: THREE.Vector3): THREE.Vector3 {
    const boxes = getAllAabbs();
    const dir = desired.clone().sub(anchor);
    const totalLen = dir.length();
    if (totalLen < 0.1) return desired;
    const steps = 10;
    let safeT = 1.0;
    for (let s = 1; s <= steps; s++) {
      const t = s / steps;
      const px = anchor.x + dir.x * t;
      const py = anchor.y + dir.y * t;
      const pz = anchor.z + dir.z * t;
      let blocked = false;
      for (const b of boxes) {
        if (py < b.max_y && px >= b.min_x - 0.25 && px <= b.max_x + 0.25 && pz >= b.min_z - 0.25 && pz <= b.max_z + 0.25) {
          blocked = true;
          break;
        }
      }
      if (blocked) {
        safeT = Math.max(0.22, (s - 1) / steps);
        break;
      }
    }
    return anchor.clone().addScaledVector(dir, safeT);
  }

  function applyCameraTransform() {
    if (cameraMode === "free") {
      camera.position.copy(freeCamPos);
      const look = new THREE.Vector3(
        freeCamPos.x - Math.sin(yaw) * Math.cos(pitch),
        freeCamPos.y + Math.sin(pitch),
        freeCamPos.z - Math.cos(yaw) * Math.cos(pitch)
      );
      camera.lookAt(look);
      avatar.setVisible(true);
      return;
    }

    const fwdX = -Math.sin(yaw);
    const fwdZ = -Math.cos(yaw);
    const rightX = Math.cos(yaw);
    const rightZ = -Math.sin(yaw);

    if (cameraMode === "first_person" || cameraMode === "photo") {
      const eyeH = seated ? 1.24 : 1.62;
      camera.position.set(position.x, position.y + eyeH, position.z);
      camera.lookAt(
        position.x + fwdX * Math.cos(pitch) * 10,
        position.y + eyeH + Math.sin(pitch) * 10,
        position.z + fwdZ * Math.cos(pitch) * 10
      );
      avatar.setVisible(false);
    } else {
      // Smooth third-person over-the-shoulder camera with wall-occlusion pullback!
      const anchorY = vehicleOverride ? position.y + 1.9 : position.y + 1.52;
      const anchor = new THREE.Vector3(position.x, anchorY, position.z);
      const armDist = vehicleOverride ? (vehicleState === "bus_passenger" || vehicleState === "yacht_passenger" ? 9.5 : 6.2) : 3.6;
      const shoulder = vehicleOverride ? 0.0 : 0.42;
      const desired = new THREE.Vector3(
        anchor.x - fwdX * armDist * Math.cos(pitch) + rightX * shoulder,
        Math.max(position.y + 0.55, anchor.y - Math.sin(pitch) * armDist + (vehicleOverride ? 1.4 : 0.55)),
        anchor.z - fwdZ * armDist * Math.cos(pitch) + rightZ * shoulder
      );
      const safePos = computeOccludedCameraPos(anchor, desired);
      camera.position.copy(safePos);
      camera.lookAt(
        anchor.x + fwdX * 14,
        anchor.y + Math.sin(pitch) * 6,
        anchor.z + fwdZ * 14
      );
      avatar.setVisible(!vehicleOverride);
    }
  }

  const ctrl: CharacterController = {
    avatar,
    position,
    get yaw() {
      return yaw;
    },
    get pitch() {
      return pitch;
    },
    get cameraMode() {
      return cameraMode;
    },
    get actionState() {
      return actionState;
    },
    get speedMps() {
      return speedMps;
    },
    get collisionCount() {
      return collisionCount;
    },
    setCameraMode(m: CameraMode) {
      if (m === "free" && cameraMode !== "free") {
        freeCamPos.set(position.x, position.y + 4.5, position.z + 6);
      }
      cameraMode = m;
      applyCameraTransform();
    },
    cycleCameraMode() {
      const next: CameraMode =
        cameraMode === "third_person"
          ? "first_person"
          : cameraMode === "first_person"
            ? "free"
            : "third_person";
      ctrl.setCameraMode(next);
      return next;
    },
    setPose(pos: [number, number, number], newYaw: number, newPitch = -0.06) {
      position.set(pos[0], pos[1], pos[2]);
      yaw = newYaw;
      pitch = newPitch;
      avatar.root.position.copy(position);
      avatar.root.rotation.y = yaw + Math.PI;
      applyCameraTransform();
    },
    setLookAt(pos: [number, number, number], target: [number, number, number], fov = 54) {
      camera.fov = fov;
      camera.updateProjectionMatrix();
      const dx = target[0] - pos[0];
      const dy = target[1] - pos[1];
      const dz = target[2] - pos[2];
      yaw = Math.atan2(-dx, -dz);
      pitch = Math.atan2(dy, Math.max(0.01, Math.hypot(dx, dz)));
      if (cameraMode === "free") {
        freeCamPos.set(pos[0], pos[1], pos[2]);
      } else {
        position.set(pos[0], Math.max(0.15, pos[1] - 1.62), pos[2]);
        avatar.root.position.copy(position);
        avatar.root.rotation.y = yaw + Math.PI;
      }
      camera.position.set(pos[0], pos[1], pos[2]);
      camera.lookAt(target[0], target[1], target[2]);
    },
    enterSeat(seatPos: [number, number, number], seatYaw: number) {
      preSeatPos.copy(position);
      seated = true;
      position.set(seatPos[0], seatPos[1], seatPos[2]);
      yaw = seatYaw;
      actionState = "sit";
      avatar.root.position.copy(position);
      avatar.root.rotation.y = seatYaw;
      applyCameraTransform();
    },
    standUp() {
      if (!seated) return;
      seated = false;
      position.copy(preSeatPos);
      actionState = "idle";
      applyCameraTransform();
    },
    setVehicleOverride(active: boolean, pos?: THREE.Vector3, vYaw?: number, mode: "drive" | "bus_passenger" | "yacht_passenger" = "drive") {
      vehicleOverride = active;
      vehicleState = mode;
      if (active && pos) {
        position.copy(pos);
        if (vYaw !== undefined) yaw = vYaw + Math.PI;
        actionState = mode;
      } else if (!active) {
        actionState = "idle";
        position.y = sampleWalkFloorY(position.x, position.z);
      }
      avatar.root.position.copy(position);
      applyCameraTransform();
    },
    stepMoveTest(forwardM: number, rightM = 0) {
      const fwdX = -Math.sin(yaw);
      const fwdZ = -Math.cos(yaw);
      const rightX = Math.cos(yaw);
      const rightZ = -Math.sin(yaw);
      const nx = position.x + fwdX * forwardM + rightX * rightM;
      const nz = position.z + fwdZ * forwardM + rightZ * rightM;
      const res = resolveSliding(nx, nz, 0.42);
      if (res.hit) collisionCount++;
      position.x = res.x;
      position.z = res.z;
      position.y = sampleWalkFloorY(position.x, position.z);
      avatar.root.position.copy(position);
      avatar.root.rotation.y = yaw + Math.PI;
      applyCameraTransform();
      return { collided: res.hit, position: [Number(position.x.toFixed(2)), Number(position.y.toFixed(2)), Number(position.z.toFixed(2))] };
    },
    getSurfaceMaterial(): SurfaceMaterial {
      if (isInsideInterior(position.x, position.z)) return "interior_tile";
      const sdf = terrain.sampleCoastSdf(position.x, position.z);
      if (position.x >= -60 && position.x <= -35 && position.z >= -405 && position.z <= -391) return "wood";
      if (sdf < 15.0) return "sand";
      if (sdf < 28.0) return "wood";
      if (sdf < 38.0) return "grass";
      return "paver";
    },
    triggerInteractAnim() {
      interactAnimRemain = 0.55;
    },
    update(dtSec: number, isRainingOutdoors: boolean) {
      if (interactAnimRemain > 0) interactAnimRemain = Math.max(0, interactAnimRemain - dtSec);

      const uiBlocked = document.body.dataset.uiBlocked === "1";
      const fwd = uiBlocked ? 0 : (keys.has("w") || keys.has("arrowup") ? 1 : 0) - (keys.has("s") || keys.has("arrowdown") ? 1 : 0);
      const right = uiBlocked ? 0 : (keys.has("d") || keys.has("arrowright") ? 1 : 0) - (keys.has("a") || keys.has("arrowleft") ? 1 : 0);
      const jog = !uiBlocked && keys.has("shift");

      if (cameraMode === "free") {
        const flySpeed = jog ? 32 : 14;
        const fwdV = new THREE.Vector3(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch));
        const rightV = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw));
        freeCamPos.addScaledVector(fwdV, fwd * flySpeed * dtSec);
        freeCamPos.addScaledVector(rightV, right * flySpeed * dtSec);
        if (!uiBlocked && keys.has("q")) freeCamPos.y -= flySpeed * dtSec;
        if (!uiBlocked && keys.has("e")) freeCamPos.y += flySpeed * dtSec;
        freeCamPos.y = Math.max(1.2, Math.min(260, freeCamPos.y));
        applyCameraTransform();
        return;
      }

      if (vehicleOverride) {
        actionState = vehicleState;
        speedMps = 0;
        applyCameraTransform();
        return;
      }

      if (seated) {
        actionState = "sit";
        speedMps = 0;
      } else {
        const moveMag = Math.hypot(fwd, right);
        if (moveMag > 0.01) {
          const targetSpeed = cameraMode === "photo" ? 1.8 : jog ? 6.2 : 3.2;
          const fx = -Math.sin(yaw);
          const fz = -Math.cos(yaw);
          const rx = Math.cos(yaw);
          const rz = -Math.sin(yaw);
          const dirX = (fx * fwd + rx * right) / moveMag;
          const dirZ = (fz * fwd + rz * right) / moveMag;
          const nx = position.x + dirX * targetSpeed * dtSec;
          const nz = position.z + dirZ * targetSpeed * dtSec;
          const res = resolveSliding(nx, nz, 0.42);
          if (res.hit) collisionCount++;
          position.x = res.x;
          position.z = res.z;
          // Smooth vertical tracking across curbs/steps/ramps
          const targetY = sampleWalkFloorY(position.x, position.z);
          position.y = THREE.MathUtils.lerp(position.y, targetY, Math.min(1, dtSec * 14));
          speedMps = targetSpeed;
          actionState = cameraMode === "photo" ? "photo" : jog ? "jog" : "walk";
          // Smoothly face movement direction in 3rd-person
          const moveYaw = Math.atan2(dirX, dirZ);
          avatar.root.rotation.y = moveYaw;
        } else {
          speedMps = 0;
          actionState = interactAnimRemain > 0 ? "interact" : "idle";
          const targetY = sampleWalkFloorY(position.x, position.z);
          position.y = THREE.MathUtils.lerp(position.y, targetY, Math.min(1, dtSec * 12));
        }
      }

      avatar.root.position.copy(position);
      const holdUmbrella = isRainingOutdoors && !isInsideInterior(position.x, position.z) && !seated;
      avatar.updateAnimation(dtSec, actionState, speedMps / 3.4, holdUmbrella);
      applyCameraTransform();
    },
    dispose() {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
      domElement.removeEventListener("pointerdown", onPointerDown);
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("pointerup", onPointerUp);
    },
  };

  avatar.root.position.copy(position);
  avatar.root.rotation.y = yaw + Math.PI;
  applyCameraTransform();

  return ctrl;
}
