import type * as THREE from "three";

export type LightPresetName = "noon" | "golden" | "overcast" | string;

export interface CameraPresetSpec {
  label?: string;
  position: [number, number, number];
  target: [number, number, number];
  fov_y_deg: number;
  near?: number;
  far?: number;
}

export interface PathSpec {
  speed_mps: number;
  eye_height_m?: number;
  points?: [number, number, number][];
  closed?: boolean;
  orbit?: {
    center: [number, number, number];
    radius: number;
    height: number;
    target_y?: number;
    angular_speed_rad?: number;
  };
}

export interface ExperimentCameraConfig {
  exp: string;
  aspect?: number;
  cameras: Record<string, CameraPresetSpec>;
  paths?: Record<string, PathSpec>;
}

export interface LabContext {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  renderer: THREE.WebGLRenderer;
  exp: string;
  variant: string;
  light: LightPresetName;
  cameraConfig: ExperimentCameraConfig;
}

export interface ExperimentHandle {
  setLight?: (light: LightPresetName) => Promise<void> | void;
  update?: (dtSec: number, elapsedSec: number) => void;
  dispose?: () => void;
}

export type ExperimentMountFn = (ctx: LabContext) => Promise<ExperimentHandle | void> | ExperimentHandle | void;

export interface PerfMetricsReport {
  exp: string;
  variant: string;
  camera: string;
  light: string;
  gpu_vendor: string;
  gpu_renderer: string;
  resolution: [number, number];
  dpr: number;
  sample_sec: number;
  sample_frames: number;
  fps: number;
  frame_ms_mean: number;
  frame_ms_p50: number;
  frame_ms_p95: number;
  uncapped_frame_ms_p50: number;
  uncapped_frame_ms_p95: number;
  gpu_ms_p50: number | null;
  gpu_ms_p95: number | null;
  gpu_timer_supported: boolean;
  vsync_capped: boolean;
  draw_calls: number;
  triangles: number;
  geometries: number;
  textures: number;
  js_heap_mb: number | null;
}
