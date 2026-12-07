import * as THREE from "three";
import type { CityAabb, CityBookmark, NavMode } from "./types";
import type { TerrainSystem } from "./terrain";

export interface PathSpec {
  speed_mps: number;
  eye_height_m?: number;
  points?: [number, number, number][];
  look_ahead_override_last?: [number, number, number];
  orbit?: {
    center: [number, number, number];
    radius: number;
    height: number;
    target_y: number;
  };
}

export interface CityController {
  mode: NavMode;
  speedMps: number;
  yaw: number;
  pitch: number;
  position: THREE.Vector3;
  activePathId: string | null;
  collisionCount: number;
  setMode: (mode: NavMode) => void;
  setCameraPose: (pos: [number, number, number], target: [number, number, number], fov?: number) => void;
  jumpBookmark: (bm: CityBookmark) => void;
  playPath: (pathId: string, spec: PathSpec, durationSec?: number) => void;
  stopPath: () => void;
  stepMoveTest: (forwardM: number, rightM?: number) => { collided: boolean; pos: [number, number, number] };
  update: (dtSec: number) => void;
  dispose: () => void;
}

export function createCityController(
  camera: THREE.PerspectiveCamera,
  domElement: HTMLElement,
  terrain: TerrainSystem,
  aabbs: CityAabb[],
  onModeChanged?: (mode: NavMode) => void
): CityController {
  let mode: NavMode = "walk";
  const pos = new THREE.Vector3(188, 3.7, -445);
  let yaw = 0; // radians, 0 = -Z
  let pitch = -0.02;
  let speedMps = 0;
  let steerAngle = 0;
  let collisionCount = 0;

  // Aerial orbit state
  const orbitTarget = new THREE.Vector3(60, 12, -385);
  let orbitRadius = 320;
  let orbitAzimuth = 0.82;
  let orbitPolar = 1.05;

  // Path playback state
  let activePathId: string | null = null;
  let activePathSpec: PathSpec | null = null;
  let activeCurve: THREE.CatmullRomCurve3 | null = null;
  let pathLength = 0;
  let pathElapsed = 0;
  let pathDuration = 16;

  // Keyboard & pointer state
  const keys = new Set<string>();
  let dragging = false;
  let lastX = 0;
  let lastY = 0;

  // World safe bounds (keeps explorer inside modeled Sanya Bay + core/outer city)
  const WORLD_BOUNDS = { minX: -1200, maxX: 900, minZ: -950, maxZ: 700 };

  function syncYawPitchFromLook(from: THREE.Vector3, target: THREE.Vector3) {
    const dir = target.clone().sub(from).normalize();
    yaw = Math.atan2(-dir.x, -dir.z);
    pitch = Math.asin(THREE.MathUtils.clamp(dir.y, -0.95, 0.95));
  }

  function applyCameraFromYawPitch(bankRad = 0) {
    camera.position.copy(pos);
    const euler = new THREE.Euler(pitch, yaw, bankRad, "YXZ");
    camera.quaternion.setFromEuler(euler);
  }

  function applyAerialCamera() {
    const sinP = Math.sin(orbitPolar);
    camera.position.set(
      orbitTarget.x + orbitRadius * sinP * Math.sin(orbitAzimuth),
      Math.max(18, orbitTarget.y + orbitRadius * Math.cos(orbitPolar)),
      orbitTarget.z + orbitRadius * sinP * Math.cos(orbitAzimuth)
    );
    camera.lookAt(orbitTarget);
    pos.copy(camera.position);
    syncYawPitchFromLook(camera.position, orbitTarget);
  }

  /**
   * Sample smooth walkable/drivable ground height (road/sidewalk/boardwalk/beach terrain).
   */
  function sampleSurfaceY(x: number, z: number): number {
    const h = terrain.sampleGroundHeight(x, z);
    const sdf = terrain.sampleCoastSdf(x, z);
    // Slight sidewalk/street elevation polish inside developed inland urban blocks
    if (sdf > 28) return Math.max(2.04, h);
    if (sdf > 14) return Math.max(1.18, h);
    return Math.max(0.05, h);
  }

  /**
   * Sliding 2D circle-vs-AABB building & coastline collision resolver.
   */
  function resolveCollisions(nextX: number, nextZ: number, radius: number): { x: number; z: number; hit: boolean } {
    let x = THREE.MathUtils.clamp(nextX, WORLD_BOUNDS.minX, WORLD_BOUNDS.maxX);
    let z = THREE.MathUtils.clamp(nextZ, WORLD_BOUNDS.minZ, WORLD_BOUNDS.maxZ);
    let hit = false;

    // 2 passes for clean corner sliding
    for (let pass = 0; pass < 2; pass++) {
      for (let i = 0; i < aabbs.length; i++) {
        const b = aabbs[i];
        const closestX = Math.max(b.min_x, Math.min(x, b.max_x));
        const closestZ = Math.max(b.min_z, Math.min(z, b.max_z));
        const dx = x - closestX;
        const dz = z - closestZ;
        const distSq = dx * dx + dz * dz;
        if (distSq < radius * radius) {
          hit = true;
          if (distSq > 1e-6) {
            const dist = Math.sqrt(distSq);
            const push = radius - dist;
            x += (dx / dist) * push;
            z += (dz / dist) * push;
          } else {
            // Inside AABB: push out along nearest edge
            const dl = Math.abs(x - b.min_x);
            const dr = Math.abs(b.max_x - x);
            const dt = Math.abs(z - b.min_z);
            const db = Math.abs(b.max_z - z);
            const m = Math.min(dl, dr, dt, db);
            if (m === dl) x = b.min_x - radius;
            else if (m === dr) x = b.max_x + radius;
            else if (m === dt) z = b.min_z - radius;
            else z = b.max_z + radius;
          }
        }
      }
    }

    // Prevent walking/driving deep into the ocean (allow ankle-deep wading to sdf = -1.8m in walk, stay dry sdf >= 2m in drive)
    const minSdf = mode === "drive" ? 2.5 : -1.8;
    const curSdf = terrain.sampleCoastSdf(x, z);
    if (curSdf < minSdf && x < 20) {
      hit = true;
      // Push gently landward (+X in Sanya Bay)
      x += Math.min(4.0, (minSdf - curSdf) * 0.95);
    }

    if (hit) collisionCount++;
    return { x, z, hit };
  }

  function setMode(next: NavMode) {
    stopPath();
    mode = next;
    speedMps = 0;
    steerAngle = 0;
    if (mode === "walk") {
      pos.y = sampleSurfaceY(pos.x, pos.z) + 1.7;
      camera.fov = 54;
      camera.updateProjectionMatrix();
      applyCameraFromYawPitch();
    } else if (mode === "drive") {
      pos.y = sampleSurfaceY(pos.x, pos.z) + 1.35;
      pitch = Math.max(-0.18, Math.min(0.18, pitch));
      camera.fov = 58;
      camera.updateProjectionMatrix();
      applyCameraFromYawPitch();
    } else if (mode === "free") {
      camera.fov = 54;
      camera.updateProjectionMatrix();
      applyCameraFromYawPitch();
    } else if (mode === "aerial") {
      orbitTarget.set(70, 12, -385);
      orbitRadius = 340;
      orbitAzimuth = 0.72;
      orbitPolar = 1.04;
      camera.fov = 48;
      camera.updateProjectionMatrix();
      applyAerialCamera();
    }
    onModeChanged?.(mode);
  }

  function setCameraPose(p: [number, number, number], t: [number, number, number], fov?: number) {
    stopPath();
    pos.set(p[0], p[1], p[2]);
    if (fov) {
      camera.fov = fov;
      camera.updateProjectionMatrix();
    }
    if (p[1] > 45) {
      orbitTarget.set(t[0], t[1], t[2]);
      const diff = pos.clone().sub(orbitTarget);
      orbitRadius = Math.max(40, diff.length());
      orbitPolar = THREE.MathUtils.clamp(Math.acos(diff.y / orbitRadius), 0.18, 1.48);
      orbitAzimuth = Math.atan2(diff.x, diff.z);
    }
    syncYawPitchFromLook(pos, new THREE.Vector3(t[0], t[1], t[2]));
    applyCameraFromYawPitch();
  }

  function jumpBookmark(bm: CityBookmark) {
    const isAerial = bm.pos[1] > 45;
    const isDrive = bm.id === "sanya_bay_rd" || bm.id === "drive_boulevard";
    mode = isAerial ? "aerial" : isDrive ? "drive" : "walk";
    setCameraPose(bm.pos, bm.target, isAerial ? 48 : isDrive ? 55 : 54);
    onModeChanged?.(mode);
  }

  function playPath(pathId: string, spec: PathSpec, durationSec?: number) {
    activePathId = pathId;
    activePathSpec = spec;
    pathElapsed = 0;
    if (spec.points && spec.points.length >= 2) {
      const pts = spec.points.map((p) => new THREE.Vector3(p[0], p[1], p[2]));
      activeCurve = new THREE.CatmullRomCurve3(pts, false, "catmullrom", 0.35);
      pathLength = activeCurve.getLength();
      pathDuration = durationSec ?? Math.max(8, pathLength / Math.max(1, spec.speed_mps));
    } else if (spec.orbit) {
      activeCurve = null;
      pathLength = Math.PI * 2 * spec.orbit.radius;
      pathDuration = durationSec ?? 16;
    }
    // Immediately sample t=0 so first frame is exact
    samplePathAt(0);
  }

  function stopPath() {
    activePathId = null;
    activePathSpec = null;
    activeCurve = null;
  }

  function samplePathAt(uNorm: number) {
    if (!activePathSpec) return;
    const t = THREE.MathUtils.clamp(uNorm, 0, 1);

    if (activeCurve) {
      const p = activeCurve.getPointAt(t);
      const lookT = Math.min(1, t + 0.04);
      const lookP = activeCurve.getPointAt(lookT);

      if (activePathSpec.look_ahead_override_last && t > 0.72) {
        const blend = THREE.MathUtils.smoothstep(t, 0.72, 0.98);
        const ov = new THREE.Vector3(...activePathSpec.look_ahead_override_last);
        lookP.lerp(ov, blend);
      }
      // Track smooth real surface elevation if eye height specified
      if (activePathSpec.eye_height_m) {
        p.y = sampleSurfaceY(p.x, p.z) + activePathSpec.eye_height_m;
      }
      pos.copy(p);
      syncYawPitchFromLook(p, lookP);
      applyCameraFromYawPitch();
    } else if (activePathSpec.orbit) {
      const o = activePathSpec.orbit;
      const ang = 0.65 + t * Math.PI * 1.45;
      const cx = o.center[0] + Math.cos(ang) * o.radius;
      const cz = o.center[2] + Math.sin(ang) * o.radius;
      pos.set(cx, o.height, cz);
      const tgt = new THREE.Vector3(o.center[0], o.target_y, o.center[2]);
      syncYawPitchFromLook(pos, tgt);
      applyCameraFromYawPitch();
    }
  }

  function stepMoveTest(forwardM: number, rightM = 0) {
    const fwdX = -Math.sin(yaw);
    const fwdZ = -Math.cos(yaw);
    const rightX = Math.cos(yaw);
    const rightZ = -Math.sin(yaw);
    const res = resolveCollisions(pos.x + fwdX * forwardM + rightX * rightM, pos.z + fwdZ * forwardM + rightZ * rightM, 0.55);
    pos.x = res.x;
    pos.z = res.z;
    if (mode === "walk" || mode === "drive") {
      pos.y = sampleSurfaceY(pos.x, pos.z) + (mode === "drive" ? 1.35 : 1.7);
    }
    applyCameraFromYawPitch();
    return { collided: res.hit, pos: [pos.x, pos.y, pos.z] as [number, number, number] };
  }

  // Event listeners
  const onKeyDown = (e: KeyboardEvent) => {
    if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
    keys.add(e.code);
    if (activePathId && ["KeyW", "KeyA", "KeyS", "KeyD", "ArrowUp", "ArrowDown"].includes(e.code)) {
      stopPath();
    }
  };
  const onKeyUp = (e: KeyboardEvent) => {
    keys.delete(e.code);
  };
  const onPointerDown = (e: PointerEvent) => {
    if (e.button !== 0) return;
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    if (activePathId) stopPath();
  };
  const onPointerMove = (e: PointerEvent) => {
    if (!dragging) return;
    const dx = e.clientX - lastX;
    const dy = e.clientY - lastY;
    lastX = e.clientX;
    lastY = e.clientY;
    if (mode === "aerial") {
      orbitAzimuth -= dx * 0.0055;
      orbitPolar = THREE.MathUtils.clamp(orbitPolar - dy * 0.0045, 0.22, 1.46);
    } else {
      yaw -= dx * 0.0036;
      pitch = THREE.MathUtils.clamp(pitch - dy * 0.0032, -1.32, 1.32);
    }
  };
  const onPointerUp = () => {
    dragging = false;
  };
  const onWheel = (e: WheelEvent) => {
    if (mode === "aerial") {
      e.preventDefault();
      orbitRadius = THREE.MathUtils.clamp(orbitRadius * (1 + e.deltaY * 0.0012), 45, 1100);
    }
  };

  window.addEventListener("keydown", onKeyDown);
  window.addEventListener("keyup", onKeyUp);
  domElement.addEventListener("pointerdown", onPointerDown);
  window.addEventListener("pointermove", onPointerMove);
  window.addEventListener("pointerup", onPointerUp);
  domElement.addEventListener("wheel", onWheel, { passive: false });

  function update(dtSec: number) {
    const dt = Math.min(0.1, Math.max(0.001, dtSec));

    if (activePathId && activePathSpec) {
      pathElapsed += dt;
      const u = (pathElapsed % pathDuration) / pathDuration;
      samplePathAt(u);
      return;
    }

    const fwdInput = (keys.has("KeyW") || keys.has("ArrowUp") ? 1 : 0) - (keys.has("KeyS") || keys.has("ArrowDown") ? 1 : 0);
    const sideInput = (keys.has("KeyD") || keys.has("ArrowRight") ? 1 : 0) - (keys.has("KeyA") || keys.has("ArrowLeft") ? 1 : 0);
    const boost = keys.has("ShiftLeft") || keys.has("ShiftRight");

    if (mode === "walk") {
      const targetSpd = boost ? 8.0 : 4.2;
      const fwdX = -Math.sin(yaw);
      const fwdZ = -Math.cos(yaw);
      const rightX = Math.cos(yaw);
      const rightZ = -Math.sin(yaw);

      let mx = fwdX * fwdInput + rightX * sideInput;
      let mz = fwdZ * fwdInput + rightZ * sideInput;
      const len = Math.hypot(mx, mz);
      if (len > 0.01) {
        mx = (mx / len) * targetSpd * dt;
        mz = (mz / len) * targetSpd * dt;
        const res = resolveCollisions(pos.x + mx, pos.z + mz, 0.55);
        pos.x = res.x;
        pos.z = res.z;
        speedMps = targetSpd;
      } else {
        speedMps = 0;
      }
      const targetY = sampleSurfaceY(pos.x, pos.z) + 1.7;
      pos.y = THREE.MathUtils.lerp(pos.y, targetY, Math.min(1, dt * 12));
      applyCameraFromYawPitch();
    } else if (mode === "drive") {
      const accel = fwdInput > 0 ? 11.5 : fwdInput < 0 ? -13.5 : 0;
      const maxFwd = boost ? 22.0 : 16.7;
      if (keys.has("Space")) {
        speedMps *= Math.exp(-dt * 8.0);
      } else if (accel !== 0) {
        speedMps = THREE.MathUtils.clamp(speedMps + accel * dt, -6.0, maxFwd);
      } else {
        speedMps *= Math.exp(-dt * 2.2);
        if (Math.abs(speedMps) < 0.08) speedMps = 0;
      }

      const steerRate = 1.65 * Math.min(1.0, Math.abs(speedMps) / 4.5);
      const targetSteer = -sideInput * steerRate * (speedMps >= 0 ? 1 : -1);
      steerAngle = THREE.MathUtils.lerp(steerAngle, targetSteer, Math.min(1, dt * 8));
      yaw += steerAngle * dt;

      const fwdX = -Math.sin(yaw);
      const fwdZ = -Math.cos(yaw);
      if (Math.abs(speedMps) > 0.05) {
        const res = resolveCollisions(pos.x + fwdX * speedMps * dt, pos.z + fwdZ * speedMps * dt, 1.15);
        pos.x = res.x;
        pos.z = res.z;
        if (res.hit) speedMps *= 0.35;
      }
      const targetY = sampleSurfaceY(pos.x, pos.z) + 1.35;
      pos.y = THREE.MathUtils.lerp(pos.y, targetY, Math.min(1, dt * 14));
      applyCameraFromYawPitch(THREE.MathUtils.clamp(-steerAngle * 0.035, -0.05, 0.05));
    } else if (mode === "free") {
      const spd = boost ? 55.0 : 20.0;
      const dir = new THREE.Vector3(0, 0, -1).applyEuler(new THREE.Euler(pitch, yaw, 0, "YXZ"));
      const right = new THREE.Vector3(1, 0, 0).applyEuler(new THREE.Euler(0, yaw, 0, "YXZ"));
      const upInput = (keys.has("KeyE") ? 1 : 0) - (keys.has("KeyQ") ? 1 : 0);
      pos.addScaledVector(dir, fwdInput * spd * dt);
      pos.addScaledVector(right, sideInput * spd * dt);
      pos.y = THREE.MathUtils.clamp(pos.y + upInput * spd * dt, 0.8, 650);
      speedMps = Math.hypot(fwdInput, sideInput, upInput) > 0 ? spd : 0;
      applyCameraFromYawPitch();
    } else if (mode === "aerial") {
      const panSpd = (boost ? 180 : 85) * dt;
      const sinA = Math.sin(orbitAzimuth);
      const cosA = Math.cos(orbitAzimuth);
      orbitTarget.x += (-sinA * fwdInput + cosA * sideInput) * panSpd;
      orbitTarget.z += (-cosA * fwdInput - sinA * sideInput) * panSpd;
      orbitTarget.x = THREE.MathUtils.clamp(orbitTarget.x, -900, 600);
      orbitTarget.z = THREE.MathUtils.clamp(orbitTarget.z, -800, 500);
      speedMps = Math.hypot(fwdInput, sideInput) > 0 ? panSpd / dt : 0;
      applyAerialCamera();
    }
  }

  return {
    get mode() { return mode; },
    get speedMps() { return speedMps; },
    get yaw() { return yaw; },
    get pitch() { return pitch; },
    position: pos,
    get activePathId() { return activePathId; },
    get collisionCount() { return collisionCount; },
    setMode,
    setCameraPose,
    jumpBookmark,
    playPath,
    stopPath,
    stepMoveTest,
    update,
    dispose() {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
      domElement.removeEventListener("pointerdown", onPointerDown);
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("pointerup", onPointerUp);
      domElement.removeEventListener("wheel", onWheel);
    },
  };
}
