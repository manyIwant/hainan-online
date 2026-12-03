/**
 * Sanya V2 Engine Lab — Procedural Facade Albedo + Normal + Roughness Generator.
 *
 * Generates crisp, realistic multi-layered architectural facade textures with:
 *  - Mullions, transoms, recessed window frames, interior room depth/curtain hints (NOT flat blue rectangles!)
 *  - Tropical weathering patina (coastal salt/rain streaks near sills & parapets)
 *  - Central-difference height-to-normal map generation for real-time PBR specular response
 */
import { SanyaFacadeStyle } from "./SanyaFacadeSpec";

export interface ProceduralFacadeResult {
  styleKey: string;
  size: number;
  rgba: Uint8Array;
  normal: Uint8Array;
  roughness: Uint8Array;
}

function clampByte(v: number): number {
  return v < 0 ? 0 : v > 255 ? 255 : v | 0;
}

function hash2d(x: number, y: number, seed: number): number {
  let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(seed, 1442695041);
  n = (n ^ (n >>> 13)) * 1274126177;
  return ((n ^ (n >>> 16)) >>> 0) / 4294967295;
}

export function generateProceduralFacade(
  style: SanyaFacadeStyle,
  size = 512,
  variant = 0
): ProceduralFacadeResult {
  const rgba = new Uint8Array(size * size * 4);
  const height = new Float32Array(size * size);
  const roughness = new Uint8Array(size * size);

  const pal = style.basePalette[variant % style.basePalette.length];
  const [wallR, wallG, wallB] = pal;
  const [trimR, trimG, trimB] = style.trimColor;
  const [glassR, glassG, glassB] = style.glassTint;

  const cellW = size / style.cols;
  const cellH = size / style.rows;

  for (let py = 0; py < size; py++) {
    const row = Math.floor(py / cellH);
    const ly = (py - row * cellH) / cellH; // 0 (top of floor) .. 1 (bottom of floor)

    for (let px = 0; px < size; px++) {
      const col = Math.floor(px / cellW);
      const lx = (px - col * cellW) / cellW; // 0 .. 1 within bay

      const idx = py * size + px;
      const idx4 = idx * 4;

      // Subtle plaster/tile micro-grain + tropical weathering streak
      const grain = (hash2d(px, py, variant + style.index * 17) - 0.5) * 14 * (0.4 + style.weathering);
      const rainStreak =
        style.weathering *
        16 *
        Math.max(0, Math.sin(px * 0.19 + variant * 2.1)) *
        (ly < 0.25 ? 1.0 - ly * 3.0 : 0.0);

      let r = wallR + grain - rainStreak;
      let g = wallG + grain - rainStreak * 0.95;
      let b = wallB + grain - rainStreak * 0.85;
      let hVal = 0.72;
      let roughVal = 205;

      // Horizontal floor slab / cornice band
      if (ly < 0.10 || ly > 0.93) {
        r = trimR + grain * 0.5;
        g = trimG + grain * 0.5;
        b = trimB + grain * 0.5;
        hVal = 0.88;
        roughVal = 190;
      } else {
        // Window opening region
        const winLeft = 0.18;
        const winRight = 0.82;
        const winTop = 0.20;
        const winBot = 0.78;

        const inFrame =
          lx >= winLeft - 0.04 &&
          lx <= winRight + 0.04 &&
          ly >= winTop - 0.04 &&
          ly <= winBot + 0.04;
        const inGlass = lx >= winLeft && lx <= winRight && ly >= winTop && ly <= winBot;

        if (inGlass) {
          // Mullion & transom dividers
          const isMullion = Math.abs(lx - 0.5) < 0.022 || Math.abs(ly - 0.48) < 0.02;
          if (isMullion) {
            r = trimR * 0.55;
            g = trimG * 0.55;
            b = trimB * 0.55;
            hVal = 0.42;
            roughVal = 110;
          } else {
            // Interior room depth hint: top sky reflection + subtle warm interior curtain/ceiling gradient
            const roomSeed = hash2d(col, row, style.index + variant * 31);
            const litRoom = roomSeed > 0.68 ? 1.0 : 0.0;
            const curtain = lx < 0.30 || lx > 0.70 ? 0.18 : 0.0;
            const skyGrad = (1.0 - (ly - winTop) / (winBot - winTop)) * 28;
            r = glassR + skyGrad * 0.7 + litRoom * 48 * (ly - winTop) + curtain * 35;
            g = glassG + skyGrad * 0.9 + litRoom * 38 * (ly - winTop) + curtain * 30;
            b = glassB + skyGrad * 1.1 + litRoom * 18 * (ly - winTop) + curtain * 25;
            hVal = 0.18;
            roughVal = 24; // Crisp reflective glass!
          }
        } else if (inFrame) {
          r = trimR * 0.85;
          g = trimG * 0.85;
          b = trimB * 0.85;
          hVal = 0.80;
          roughVal = 150;
        }
      }

      rgba[idx4] = clampByte(r);
      rgba[idx4 + 1] = clampByte(g);
      rgba[idx4 + 2] = clampByte(b);
      rgba[idx4 + 3] = 255;
      height[idx] = hVal;
      roughness[idx] = roughVal;
    }
  }

  // Central-difference height-to-normal map (OpenGL tangent space)
  const normal = new Uint8Array(size * size * 4);
  const strength = 3.2;
  for (let y = 0; y < size; y++) {
    const ym = y > 0 ? y - 1 : y;
    const yp = y < size - 1 ? y + 1 : y;
    for (let x = 0; x < size; x++) {
      const xm = x > 0 ? x - 1 : x;
      const xp = x < size - 1 ? x + 1 : x;
      const dx = (height[y * size + xp] - height[y * size + xm]) * strength;
      const dy = (height[yp * size + x] - height[ym * size + x]) * strength;
      const nz = 1.0;
      const invLen = 1.0 / Math.hypot(dx, dy, nz);
      const idx4 = (y * size + x) * 4;
      normal[idx4] = clampByte((-dx * invLen * 0.5 + 0.5) * 255);
      normal[idx4 + 1] = clampByte((-dy * invLen * 0.5 + 0.5) * 255);
      normal[idx4 + 2] = clampByte((nz * invLen * 0.5 + 0.5) * 255);
      normal[idx4 + 3] = 255;
    }
  }

  return { styleKey: style.key, size, rgba, normal, roughness };
}
