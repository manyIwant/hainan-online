import * as THREE from "three";
import { getGpuInfo } from "./renderer";
import type { PerfMetricsReport } from "./types";

function percentile(sorted: number[], p: number): number {
  if (sorted.length === 0) return 0;
  const idx = Math.min(sorted.length - 1, Math.max(0, Math.ceil(sorted.length * p) - 1));
  return Number(sorted[idx].toFixed(3));
}

interface DisjointTimerExt {
  TIME_ELAPSED_EXT: number;
  GPU_DISJOINT_EXT: number;
}

export class LabPerfSampler {
  private readonly renderer: THREE.WebGLRenderer;
  private readonly gl: WebGL2RenderingContext | null;
  private readonly timerExt: DisjointTimerExt | null;
  private readonly gpu: { vendor: string; renderer: string };
  private readonly rollingDeltas: number[] = [];
  private readonly rollingGpuMs: number[] = [];
  private readonly pendingQueries: WebGLQuery[] = [];
  private currentQuery: WebGLQuery | null = null;

  private activeWindow: {
    deltas: number[];
    gpuMs: number[];
    endTimeMs: number;
    durationSec: number;
    resolve: (report: PerfMetricsReport) => void;
    meta: { exp: string; variant: string; camera: string; light: string };
  } | null = null;

  constructor(renderer: THREE.WebGLRenderer) {
    this.renderer = renderer;
    this.gpu = getGpuInfo(renderer);
    const ctx = renderer.getContext();
    if (typeof WebGL2RenderingContext !== "undefined" && ctx instanceof WebGL2RenderingContext) {
      this.gl = ctx;
      this.timerExt = ctx.getExtension("EXT_disjoint_timer_query_webgl2") as DisjointTimerExt | null;
    } else {
      this.gl = null;
      this.timerExt = null;
    }
  }

  public get gpuInfo(): { vendor: string; renderer: string } {
    return this.gpu;
  }

  public beginGpuFrame(): void {
    if (!this.gl || !this.timerExt) return;
    this.pollGpuQueries();
    if (this.pendingQueries.length >= 6) return;
    try {
      const q = this.gl.createQuery();
      if (!q) return;
      this.gl.beginQuery(this.timerExt.TIME_ELAPSED_EXT, q);
      this.currentQuery = q;
    } catch {
      this.currentQuery = null;
    }
  }

  public endGpuFrame(): void {
    if (!this.gl || !this.timerExt || !this.currentQuery) return;
    try {
      this.gl.endQuery(this.timerExt.TIME_ELAPSED_EXT);
      this.pendingQueries.push(this.currentQuery);
    } catch {
      try {
        this.gl.deleteQuery(this.currentQuery);
      } catch {
        // ignore cleanup error
      }
    } finally {
      this.currentQuery = null;
    }
  }

  private pollGpuQueries(): void {
    if (!this.gl || !this.timerExt || this.pendingQueries.length === 0) return;
    let disjoint = false;
    try {
      disjoint = Boolean(this.gl.getParameter(this.timerExt.GPU_DISJOINT_EXT));
    } catch {
      disjoint = true;
    }

    while (this.pendingQueries.length > 0) {
      const q = this.pendingQueries[0];
      const available = Boolean(this.gl.getQueryParameter(q, this.gl.QUERY_RESULT_AVAILABLE));
      if (!available && !disjoint) break;
      this.pendingQueries.shift();
      if (!disjoint && available) {
        const ns = Number(this.gl.getQueryParameter(q, this.gl.QUERY_RESULT));
        if (Number.isFinite(ns) && ns > 0) {
          const ms = ns / 1e6;
          this.rollingGpuMs.push(ms);
          if (this.rollingGpuMs.length > 600) this.rollingGpuMs.shift();
          if (this.activeWindow) {
            this.activeWindow.gpuMs.push(ms);
          }
        }
      }
      this.gl.deleteQuery(q);
    }
  }

  public recordFrame(dtMs: number, meta: { exp: string; variant: string; camera: string; light: string }): void {
    if (dtMs > 0 && dtMs < 500) {
      this.rollingDeltas.push(dtMs);
      if (this.rollingDeltas.length > 600) this.rollingDeltas.shift();
    }

    if (this.activeWindow) {
      this.activeWindow.deltas.push(dtMs);
      if (performance.now() >= this.activeWindow.endTimeMs) {
        this.pollGpuQueries();
        const w = this.activeWindow;
        this.activeWindow = null;
        w.resolve(this.buildReport(w.deltas, w.gpuMs, w.durationSec, meta));
      }
    }
  }

  public sampleWindow(
    durationSec: number,
    meta: { exp: string; variant: string; camera: string; light: string }
  ): Promise<PerfMetricsReport> {
    if (durationSec <= 0) {
      return Promise.resolve(this.buildReport(this.rollingDeltas, this.rollingGpuMs, 0, meta));
    }
    return new Promise((resolve) => {
      this.activeWindow = {
        deltas: [],
        gpuMs: [],
        endTimeMs: performance.now() + durationSec * 1000,
        durationSec,
        resolve,
        meta,
      };
    });
  }

  public snapshot(meta: { exp: string; variant: string; camera: string; light: string }): PerfMetricsReport {
    return this.buildReport(this.rollingDeltas, this.rollingGpuMs, 0, meta);
  }

  private buildReport(
    deltas: number[],
    gpuSamples: number[],
    sampleSec: number,
    meta: { exp: string; variant: string; camera: string; light: string }
  ): PerfMetricsReport {
    const valid = deltas.filter((d) => Number.isFinite(d) && d > 0);
    const sorted = [...valid].sort((a, b) => a - b);
    const mean = valid.length ? valid.reduce((a, b) => a + b, 0) / valid.length : 0;
    const fps = mean > 0 ? 1000 / mean : 0;

    const validGpu = gpuSamples.filter((d) => Number.isFinite(d) && d > 0);
    const sortedGpu = [...validGpu].sort((a, b) => a - b);
    const gpuP50 = sortedGpu.length > 0 ? percentile(sortedGpu, 0.5) : null;
    const gpuP95 = sortedGpu.length > 0 ? percentile(sortedGpu, 0.95) : null;

    const p50 = percentile(sorted, 0.5);
    const p95 = percentile(sorted, 0.95);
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
      frame_ms_p50: p50,
      frame_ms_p95: p95,
      uncapped_frame_ms_p50: p50,
      uncapped_frame_ms_p95: p95,
      gpu_ms_p50: gpuP50,
      gpu_ms_p95: gpuP95,
      gpu_timer_supported: Boolean(this.timerExt),
      vsync_capped: false,
      draw_calls: info.render.calls,
      triangles: info.render.triangles,
      geometries: info.memory.geometries,
      textures: info.memory.textures,
      js_heap_mb: perfMem ? Number((perfMem.usedJSHeapSize / (1024 * 1024)).toFixed(2)) : null,
    };
  }
}
