/**
 * Sanya V2 Engine Lab — Hardware-Gated Quality Advisor.
 * Inspired by Nanning Online's QualityAdvisor: detects Apple Silicon (M1-M5), discrete GPUs,
 * or software WebGL (SwiftShader/llvmpipe) to assign texture resolution, LOD radii, and VRAM budgets.
 */

export type QualityTier = "lowest" | "low" | "medium" | "high";

export interface QualityProfile {
  tier: QualityTier;
  pixelRatioCap: number;
  shadowMapSize: number;
  lod0RadiusM: number;
  lod1RadiusM: number;
  lod2RadiusM: number;
  maxVramBudgetMb: number;
  facadeTexSize: 256 | 512 | 768;
}

export function recommendQuality(gpuRendererString: string): QualityProfile {
  const s = (gpuRendererString || "").toLowerCase();
  if (/swiftshader|llvmpipe|software|mesa/.test(s)) {
    return {
      tier: "lowest",
      pixelRatioCap: 1.0,
      shadowMapSize: 512,
      lod0RadiusM: 180,
      lod1RadiusM: 520,
      lod2RadiusM: 1800,
      maxVramBudgetMb: 256,
      facadeTexSize: 256,
    };
  }
  if (/apple m[345]|rtx|radeon rx [678]/.test(s)) {
    return {
      tier: "high",
      pixelRatioCap: 1.5,
      shadowMapSize: 2048,
      lod0RadiusM: 360,
      lod1RadiusM: 920,
      lod2RadiusM: 2600,
      maxVramBudgetMb: 1024,
      facadeTexSize: 768,
    };
  }
  if (/apple m[12]|intel iris|radeon|geforce/.test(s)) {
    return {
      tier: "medium",
      pixelRatioCap: 1.5,
      shadowMapSize: 1024,
      lod0RadiusM: 280,
      lod1RadiusM: 760,
      lod2RadiusM: 2400,
      maxVramBudgetMb: 512,
      facadeTexSize: 512,
    };
  }
  return {
    tier: "low",
    pixelRatioCap: 1.25,
    shadowMapSize: 1024,
    lod0RadiusM: 240,
    lod1RadiusM: 680,
    lod2RadiusM: 2200,
    maxVramBudgetMb: 384,
    facadeTexSize: 512,
  };
}
