import * as THREE from "three";
import type { Interactable } from "../core/types";

export class InteractionSystem {
  private items: Interactable[] = [];
  private active: Interactable | null = null;

  public register(item: Interactable): void {
    this.items = this.items.filter((x) => x.id !== item.id);
    this.items.push(item);
  }

  public unregister(id: string): void {
    this.items = this.items.filter((x) => x.id !== id);
  }

  public updatePosition(id: string, pos: THREE.Vector3): void {
    const it = this.items.find((x) => x.id === id);
    if (it) it.pos.copy(pos);
  }

  public findBest(playerPos: THREE.Vector3, lookDir: THREE.Vector3): Interactable | null {
    let best: Interactable | null = null;
    let bestScore = Infinity;

    for (const it of this.items) {
      const dx = it.pos.x - playerPos.x;
      const dy = it.pos.y - playerPos.y;
      const dz = it.pos.z - playerPos.z;
      const dist = Math.hypot(dx, dz);
      if (dist > it.radius || Math.abs(dy) > 3.2) continue;

      const inv = 1 / Math.max(0.01, dist);
      const dot = (dx * lookDir.x + dz * lookDir.z) * inv;
      const score = dist - dot * 0.85 - (it.priority ?? 0) * 0.4;
      if (score < bestScore) {
        bestScore = score;
        best = it;
      }
    }
    this.active = best;
    return best;
  }

  public getActive(): Interactable | null {
    return this.active;
  }

  public triggerActive(): boolean {
    if (!this.active) return false;
    this.active.onInteract();
    return true;
  }

  public triggerById(id: string): boolean {
    const it = this.items.find((x) => x.id === id);
    if (!it) return false;
    it.onInteract();
    return true;
  }

  public listAll(): Interactable[] {
    return this.items;
  }
}
