import * as THREE from "three";

export function createLabRenderer(container: HTMLElement): THREE.WebGLRenderer {
  const renderer = new THREE.WebGLRenderer({
    antialias: true,
    preserveDrawingBuffer: true,
    powerPreference: "high-performance",
  });
  renderer.setPixelRatio(1);
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.AgXToneMapping;
  // Calibrated uniformly across all variants to match Blender 5.2 OCIO AgX (look="None", exposure=0.0)
  renderer.toneMappingExposure = 0.9;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  container.appendChild(renderer.domElement);
  return renderer;
}

export function getGpuInfo(renderer: THREE.WebGLRenderer): { vendor: string; renderer: string } {
  const gl = renderer.getContext();
  const ext = gl.getExtension("WEBGL_debug_renderer_info");
  if (ext) {
    const vendor = String(gl.getParameter(ext.UNMASKED_VENDOR_WEBGL) || "Unknown");
    const gpuRenderer = String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) || "Unknown");
    return { vendor, renderer: gpuRenderer };
  }
  return {
    vendor: String(gl.getParameter(gl.VENDOR) || "Unknown"),
    renderer: String(gl.getParameter(gl.RENDERER) || "Unknown"),
  };
}
