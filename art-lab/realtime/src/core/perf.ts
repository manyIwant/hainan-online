import * as THREE from "three";
import { getGpuInfo } from "./renderer";
import type { PerfMetricsReport } from "./types";

function percentile(sorted: number[], p: number): number {
  if (sorted.length === 0) return 0;
  const idx = Math.min(sorted.length - 1, Math.max(0, Math.ceil(sorted.length * p) - 1));
  return Number(sorted[idx].toFixed(3));
}

export class LabPerfSampler {
  private readonly renderer: THREE.WebGLRenderer;
  private readonly gpu: { vendor: string; renderer: string };
  private readonly rollingDeltas: number[] = [];
  private activeWindow: {
    deltas: number[];
    endTimeMs: number;
    durationSec: number;
    resolve: (report: PerfMetricsReport) => void;
    meta: { exp: string; variant: string; camera: string; light: string };
  } | null = null;

  constructor(renderer: THREE.WebGLRenderer) {
    this.renderer = renderer;
    this.gpu = getGpuInfo(renderer);
  }

  public get gpuInfo(): { vendor: string; renderer: string } {
    return this.gpu;
  }

  public recordFrame(dtMs: number, meta: { exp: string; variant: string; camera: string; light: string }): void {
    if (dtMs > 0 && dtMs < 500) {
      this.rollingDeltas.push(dtMs);
      if (this.rollingDeltas.length > 600) this.rollingDeltas.shift();
    }

    if (this.activeWindow) {
      this.activeWindow.deltas.push(dtMs);
      if (performance.now() >= this.activeWindow.endTimeMs) {
        const w = this.activeWindow;
        this.activeWindow = null;
        w.resolve(this.buildReport(w.deltas, w.durationSec, meta));
      }
    }
  }

  public sampleWindow(
    durationSec: number,
    meta: { exp: string; variant: string; camera: string; light: string }
  ): Promise<PerfMetricsReport> {
    if (durationSec <= 0) {
      return Promise.resolve(this.buildReport(this.rollingDeltas, 0, meta));
    }
    return new Promise((resolve) => {
      this.activeWindow = {
        deltas: [],
        endTimeMs: performance.now() + durationSec * 1000,
        durationSec,
        resolve,
        meta,
      };
    });
  }

  public snapshot(meta: { exp: string; variant: string; camera: string; light: string }): PerfMetricsReport {
    return this.buildReport(this.rollingDeltas, 0, meta);
  }

  private buildReport(
    deltas: number[],
    sampleSec: number,
    meta: { exp: string; variant: string; camera: string; light: string }
  ): PerfMetricsReport {
    const valid = deltas.filter((d) => Number.isFinite(d) && d > 0);
    const sorted = [...valid].sort((a, b) => a - b);
    const mean = valid.length ? valid.reduce((a, b) => a + b, 0) / valid.length : 0;
    const fps = mean > 0 ? 1000 / mean : 0;
    const info = this.renderer.info;
    const size = new THREE.Vector2();
    this.renderer.getSize(size);
    const perfMem = (performance as unknown as { memory?: { usedJSHeapSize: number } }).memory;

    return {
      exp: meta.exp,
      variant: meta.variant,
      camera: meta.camera,
      light: meta.light,
      gpu_vendor: this.gpu.vendor,
      gpu_renderer: this.gpu.renderer,
      resolution: [size.x, size.y],
      dpr: this.renderer.getPixelRatio(),
      sample_sec: sampleSec,
      sample_frames: valid.length,
      fps: Number(fps.toFixed(1)),
      frame_ms_mean: Number(mean.toFixed(3)),
      frame_ms_p50: percentile(sorted, 0.5),
      frame_ms_p95: percentile(sorted, 0.95),
      draw_calls: info.render.calls,
      triangles: info.render.triangles,
      geometries: info.memory.geometries,
      textures: info.memory.textures,
      js_heap_mb: perfMem ? Number((perfMem.usedJSHeapSize / (1024 * 1024)).toFixed(2)) : null,
    };
  }
}
