import * as THREE from "three";
import type { PathSpec } from "./types";

const DEFAULT_PATH_PRESETS: Record<string, { speed_mps: number; eye_height_m: number }> = {
  walk: { speed_mps: 1.4, eye_height_m: 1.7 },
  drive: { speed_mps: 16.7, eye_height_m: 1.3 },
  aerial: { speed_mps: 20.0, eye_height_m: 300.0 },
};

export class PathPlayer {
  private readonly camera: THREE.PerspectiveCamera;
  private active = false;
  private mode: string | null = null;
  private curve: THREE.CatmullRomCurve3 | null = null;
  private curveLength = 1;
  private speedMps = 1.4;
  private eyeHeight: number | undefined;
  private orbit: PathSpec["orbit"] | null = null;
  private elapsed = 0;

  constructor(camera: THREE.PerspectiveCamera) {
    this.camera = camera;
  }

  public get isPlaying(): boolean {
    return this.active;
  }

  public stop(): void {
    this.active = false;
    this.mode = null;
    this.curve = null;
    this.orbit = null;
  }

  public play(name: string, spec?: PathSpec): void {
    const defaults = DEFAULT_PATH_PRESETS[name] ?? { speed_mps: 1.4, eye_height_m: 1.7 };
    this.mode = name;
    this.elapsed = 0;
    this.speedMps = spec?.speed_mps ?? defaults.speed_mps;
    this.eyeHeight = spec?.eye_height_m ?? defaults.eye_height_m;

    if (spec?.orbit) {
      this.orbit = spec.orbit;
      this.curve = null;
      this.active = true;
      this.update(0);
      return;
    }

    const pts = (spec?.points && spec.points.length >= 2)
      ? spec.points.map(([x, y, z]) => new THREE.Vector3(x, this.eyeHeight ?? y, z))
      : this.buildFallbackPoints(name, this.eyeHeight ?? 1.7);

    this.curve = new THREE.CatmullRomCurve3(pts, spec?.closed ?? false, "catmullrom", 0.5);
    this.curveLength = Math.max(0.001, this.curve.getLength());
    this.orbit = null;
    this.active = true;
    this.update(0);
  }

  public update(dtSec: number): void {
    if (!this.active) return;
    this.elapsed += dtSec;

    if (this.orbit) {
      const { center, radius, height, target_y = 0, angular_speed_rad } = this.orbit;
      const omega = angular_speed_rad ?? this.speedMps / Math.max(1, radius);
      const angle = this.elapsed * omega;
      const x = center[0] + Math.cos(angle) * radius;
      const z = center[2] + Math.sin(angle) * radius;
      this.camera.position.set(x, height, z);
      this.camera.lookAt(center[0], target_y, center[2]);
      this.camera.updateMatrixWorld();
      return;
    }

    if (this.curve) {
      const dist = (this.elapsed * this.speedMps) % this.curveLength;
      const u = THREE.MathUtils.clamp(dist / this.curveLength, 0, 0.999);
      const uAhead = Math.min(1, u + 0.01);
      const pos = this.curve.getPointAt(u);
      const look = this.curve.getPointAt(uAhead);
      this.camera.position.copy(pos);
      if (look.distanceToSquared(pos) > 1e-6) {
        this.camera.lookAt(look);
      }
      this.camera.updateMatrixWorld();
    }
  }

  private buildFallbackPoints(name: string, height: number): THREE.Vector3[] {
    if (name === "aerial") {
      return [
        new THREE.Vector3(-120, height, 120),
        new THREE.Vector3(120, height, 120),
        new THREE.Vector3(120, height, -120),
        new THREE.Vector3(-120, height, -120),
      ];
    }
    return [
      new THREE.Vector3(0, height, 12),
      new THREE.Vector3(0, height, 4),
      new THREE.Vector3(2, height, -4),
      new THREE.Vector3(0, height, -12),
    ];
  }
}
