/**
 * Hainan Online — Dual-Mode Sanya Roam Controller (Free Fly / Eye-Level Street Walk).
 * Supports WASD/Arrows movement, Shift sprint, Q/E vertical fly, mouse drag look, and instant viewpoints.
 */
import * as THREE from "three";

export class RoamController {
  private readonly camera: THREE.PerspectiveCamera;
  private readonly dom: HTMLElement;
  private readonly keys = new Set<string>();
  private dragging = false;
  private lastX = 0;
  private lastY = 0;
  private yaw = 0;
  private pitch = 0;
  public walkMode = false;

  constructor(camera: THREE.PerspectiveCamera, dom: HTMLElement) {
    this.camera = camera;
    this.dom = dom;
    this.camera.rotation.order = "YXZ";

    window.addEventListener("keydown", (e) => this.keys.add(e.code));
    window.addEventListener("keyup", (e) => this.keys.delete(e.code));

    dom.addEventListener("mousedown", (e) => {
      this.dragging = true;
      this.lastX = e.clientX;
      this.lastY = e.clientY;
    });
    window.addEventListener("mouseup", () => {
      this.dragging = false;
    });
    window.addEventListener("mousemove", (e) => {
      if (!this.dragging) return;
      const dx = e.clientX - this.lastX;
      const dy = e.clientY - this.lastY;
      this.lastX = e.clientX;
      this.lastY = e.clientY;
      this.yaw -= dx * 0.0042;
      this.pitch = Math.max(-1.42, Math.min(1.42, this.pitch - dy * 0.0042));
      this.camera.rotation.set(this.pitch, this.yaw, 0, "YXZ");
    });

    dom.addEventListener(
      "wheel",
      (e) => {
        e.preventDefault();
        const fwd = new THREE.Vector3();
        this.camera.getWorldDirection(fwd);
        this.camera.position.addScaledVector(fwd, -e.deltaY * 0.14);
        if (this.walkMode) this.camera.position.y = Math.max(3.8, this.camera.position.y);
      },
      { passive: false }
    );
  }

  public setView(pos: [number, number, number], target: [number, number, number]) {
    this.camera.position.set(pos[0], pos[1], pos[2]);
    this.camera.lookAt(target[0], target[1], target[2]);
    const eul = new THREE.Euler().setFromQuaternion(this.camera.quaternion, "YXZ");
    this.yaw = eul.y;
    this.pitch = eul.x;
  }

  public update(dt: number) {
    const speed = (this.walkMode ? 12 : 68) * (this.keys.has("ShiftLeft") || this.keys.has("ShiftRight") ? 2.6 : 1.0);
    const fwd = new THREE.Vector3();
    this.camera.getWorldDirection(fwd);
    if (this.walkMode) {
      fwd.y = 0;
      fwd.normalize();
    }
    const right = new THREE.Vector3().crossVectors(fwd, THREE.Object3D.DEFAULT_UP).normalize();
    const move = new THREE.Vector3();

    if (this.keys.has("KeyW") || this.keys.has("ArrowUp")) move.add(fwd);
    if (this.keys.has("KeyS") || this.keys.has("ArrowDown")) move.sub(fwd);
    if (this.keys.has("KeyD") || this.keys.has("ArrowRight")) move.add(right);
    if (this.keys.has("KeyA") || this.keys.has("ArrowLeft")) move.sub(right);
    if (!this.walkMode) {
      if (this.keys.has("KeyE") || this.keys.has("Space")) move.y += 1;
      if (this.keys.has("KeyQ") || this.keys.has("ControlLeft")) move.y -= 1;
    }

    if (move.lengthSq() > 0) {
      move.normalize().multiplyScalar(speed * dt);
      this.camera.position.add(move);
    }
    if (this.walkMode) {
      // Eye-level Sanya street / promenade height (approx 1.75m above coastal ground ~2.1m)
      this.camera.position.y = 3.85;
    } else if (this.camera.position.y < 2.2) {
      this.camera.position.y = 2.2;
    }
  }
}
