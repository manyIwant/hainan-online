/**
 * Hainan Online — Real-Time WebGL Performance Telemetry & Automated Benchmark Probe.
 */
import * as THREE from "three";
import { ChunkManager } from "../core/ChunkManager";
import { CityCoordinateSystem } from "../core/CoordinateSystem";

export interface PerfSnapshot {
  fps: number;
  frameMs: number;
  drawCalls: number;
  triangles: number;
  geometries: number;
  textures: number;
  chunksLoaded: number;
  chunksTotal: number;
  lod0: number;
  lod1: number;
  lod2: number;
  instancedObjects: number;
  wgs84: { lon: number; lat: number; elev: number };
}

export class PerfMonitor {
  private frames = 0;
  private accumMs = 0;
  private lastFps = 0;
  private lastFrameMs = 0;
  private readonly el: HTMLElement | null;

  constructor(elementId = "perf") {
    this.el = document.getElementById(elementId);
  }

  public sample(
    dtMs: number,
    renderer: THREE.WebGLRenderer,
    chunks: ChunkManager,
    camera: THREE.Camera,
    crs: CityCoordinateSystem
  ): PerfSnapshot {
    this.frames++;
    this.accumMs += dtMs;
    if (this.accumMs >= 350) {
      this.lastFps = Math.round((this.frames * 1000) / this.accumMs);
      this.lastFrameMs = Number((this.accumMs / this.frames).toFixed(1));
      this.frames = 0;
      this.accumMs = 0;
    }

    const info = renderer.info;
    const wgs = crs.gltfToWgs84(camera.position.x, camera.position.y, camera.position.z);
    const snap: PerfSnapshot = {
      fps: this.lastFps,
      frameMs: this.lastFrameMs,
      drawCalls: info.render.calls,
      triangles: info.render.triangles,
      geometries: info.memory.geometries,
      textures: info.memory.textures,
      chunksLoaded: chunks.stats.chunksLoaded,
      chunksTotal: chunks.stats.chunksTotal,
      lod0: chunks.stats.lod0Count,
      lod1: chunks.stats.lod1Count,
      lod2: chunks.stats.lod2Count,
      instancedObjects: chunks.stats.instancedObjects,
      wgs84: {
        lon: Number(wgs.lon.toFixed(5)),
        lat: Number(wgs.lat.toFixed(5)),
        elev: Number(wgs.elev.toFixed(1)),
      },
    };

    if (this.el) {
      this.el.innerHTML = [
        `FPS: <b>${snap.fps}</b> (${snap.frameMs} ms)`,
        `Draw Calls: <b>${snap.drawCalls}</b> | Tris: <b>${(snap.triangles / 1000).toFixed(1)}k</b>`,
        `Chunks: <b>${snap.chunksLoaded}/${snap.chunksTotal}</b> (L0:${snap.lod0} L1:${snap.lod1} L2:${snap.lod2})`,
        `GPU Instances: <b>${snap.instancedObjects}</b> (${chunks.stats.instancedBatches} batches)`,
        `WGS84: ${snap.wgs84.lat}°N, ${snap.wgs84.lon}°E (${snap.wgs84.elev}m)`,
      ].join("<br/>");
    }
    return snap;
  }
}
