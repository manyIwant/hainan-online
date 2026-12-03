import * as THREE from "three";
import type { CameraPresetSpec, ExperimentCameraConfig } from "./types";

export async function loadCameraConfig(exp: string): Promise<ExperimentCameraConfig> {
  const url = `/art-lab/cameras/${encodeURIComponent(exp)}.json`;
  const resp = await fetch(url);
  if (!resp.ok) {
    throw new Error(`Failed to load camera config ${url}: HTTP ${resp.status}`);
  }
  return (await resp.json()) as ExperimentCameraConfig;
}

export class LabCameraController {
  public readonly camera: THREE.PerspectiveCamera;
  private readonly domElement: HTMLElement;
  private yaw = 0;
  private pitch = 0;
  private readonly keys = new Set<string>();
  private dragging = false;
  private lastX = 0;
  private lastY = 0;
  public activePresetName = "";
  public freeRoamEnabled = true;

  constructor(camera: THREE.PerspectiveCamera, domElement: HTMLElement) {
    this.camera = camera;
    this.domElement = domElement;
    this.bindEvents();
  }

  public applyPreset(name: string, spec: CameraPresetSpec): void {
    this.activePresetName = name;
    this.camera.fov = spec.fov_y_deg;
    this.camera.near = spec.near ?? 0.1;
    this.camera.far = spec.far ?? 3000;
    this.camera.aspect = window.innerWidth / Math.max(1, window.innerHeight);
    this.camera.updateProjectionMatrix();

    this.camera.position.set(spec.position[0], spec.position[1], spec.position[2]);
    this.camera.lookAt(spec.target[0], spec.target[1], spec.target[2]);
    this.camera.updateMatrixWorld();

    const dir = new THREE.Vector3();
    this.camera.getWorldDirection(dir);
    this.yaw = Math.atan2(dir.x, dir.z);
    this.pitch = Math.asin(THREE.MathUtils.clamp(dir.y, -0.999, 0.999));
  }

  public update(dtSec: number): void {
    if (!this.freeRoamEnabled || this.keys.size === 0) return;
    const speed = this.keys.has("ShiftLeft") || this.keys.has("ShiftRight") ? 28 : 8;
    const forward = new THREE.Vector3(Math.sin(this.yaw) * Math.cos(this.pitch), Math.sin(this.pitch), Math.cos(this.yaw) * Math.cos(this.pitch)).normalize();
    const right = new THREE.Vector3().crossVectors(forward, new THREE.Vector3(0, 1, 0)).normalize();

    const move = new THREE.Vector3();
    if (this.keys.has("KeyW")) move.add(forward);
    if (this.keys.has("KeyS")) move.sub(forward);
    if (this.keys.has("KeyD")) move.add(right);
    if (this.keys.has("KeyA")) move.sub(right);
    if (this.keys.has("KeyE") || this.keys.has("Space")) move.y += 1;
    if (this.keys.has("KeyQ")) move.y -= 1;

    if (move.lengthSq() > 0) {
      move.normalize().multiplyScalar(speed * dtSec);
      this.camera.position.add(move);
      this.camera.updateMatrixWorld();
    }
  }

  private bindEvents(): void {
    window.addEventListener("keydown", (e) => this.keys.add(e.code));
    window.addEventListener("keyup", (e) => this.keys.delete(e.code));
    this.domElement.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      this.dragging = true;
      this.lastX = e.clientX;
      this.lastY = e.clientY;
    });
    window.addEventListener("pointerup", () => {
      this.dragging = false;
    });
    window.addEventListener("pointermove", (e) => {
      if (!this.dragging || !this.freeRoamEnabled) return;
      const dx = e.clientX - this.lastX;
      const dy = e.clientY - this.lastY;
      this.lastX = e.clientX;
      this.lastY = e.clientY;
      this.yaw -= dx * 0.0035;
      this.pitch = THREE.MathUtils.clamp(this.pitch - dy * 0.0035, -1.48, 1.48);
      const target = new THREE.Vector3(
        this.camera.position.x + Math.sin(this.yaw) * Math.cos(this.pitch),
        this.camera.position.y + Math.sin(this.pitch),
        this.camera.position.z + Math.cos(this.yaw) * Math.cos(this.pitch)
      );
      this.camera.lookAt(target);
      this.camera.updateMatrixWorld();
    });
  }
}
